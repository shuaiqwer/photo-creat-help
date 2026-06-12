import json
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.task import Task
from app.models.user import User
from app.services.credits import refund_points
from app.services.processing_options import parse_processing_options
from app.utils.zip_utils import make_zip


def _run_local_fallback(task_id: int) -> None:
    db = SessionLocal()
    task = db.get(Task, task_id)
    if not task:
        db.close()
        return

    try:
        task.status = "running"
        task.started_at = datetime.now(timezone.utc)
        db.add(task)
        db.commit()

        input_files = json.loads(task.input_files or "[]")
        processing_options = parse_processing_options(task.processing_options)

        try:
            from app.services.pipeline import process_batch

            result = process_batch(task.id, input_files, processing_options)
            output_files = result["files"]
            zip_path = result["zip"]
            fallback_message = "Local in-process pipeline used because queue worker was unavailable."
        except Exception:
            output_dir = Path(settings.output_dir) / str(task_id)
            output_dir.mkdir(parents=True, exist_ok=True)

            output_files: list[str] = []
            for index, input_path in enumerate(input_files):
                source = Path(input_path)
                ext = source.suffix or ".bin"
                copied_path = output_dir / f"{source.stem}_{index}{ext}"
                shutil.copy2(source, copied_path)
                output_files.append(str(copied_path))

            zip_path = str(output_dir / f"task_{task_id}.zip")
            make_zip(output_files, zip_path)
            fallback_message = "Local raw-file fallback used because queue or AI runtime was unavailable."

        task.output_files = json.dumps(output_files, ensure_ascii=False)
        task.result_zip = zip_path
        task.status = "finished"
        task.finished_at = datetime.now(timezone.utc)
        task.error_message = fallback_message
        db.add(task)
        db.commit()
    except Exception as exc:
        task.status = "failed"
        task.error_message = str(exc)
        task.finished_at = datetime.now(timezone.utc)
        user = db.get(User, task.user_id)
        if user and task.points_cost:
            refund_points(db, user, task.points_cost, f"refund_task:{task.id}")
        db.add(task)
        db.commit()
    finally:
        db.close()


def enqueue_process_task(task_id: int) -> None:
    try:
        from app.worker.tasks import process_task

        process_task.delay(task_id)
    except Exception:
        threading.Thread(target=_run_local_fallback, args=(task_id,), daemon=True).start()
