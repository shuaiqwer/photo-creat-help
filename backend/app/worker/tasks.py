import json
from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.models.task import Task
from app.models.user import User
from app.services.processing_options import parse_processing_options
from app.services.credits import refund_points
from app.services.pipeline import process_batch
from app.worker.celery_app import celery


@celery.task(name="process_task")
def process_task(task_id: int) -> None:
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
        result = process_batch(task.id, input_files, processing_options)

        task.output_files = json.dumps(result["files"], ensure_ascii=False)
        task.result_zip = result["zip"]
        task.status = "finished"
        task.finished_at = datetime.now(timezone.utc)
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
        raise
    finally:
        db.close()
