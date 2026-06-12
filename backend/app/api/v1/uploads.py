import json
import os
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.credit_txn import CreditTransaction
from app.models.task import Task
from app.models.user import User
from app.services.ai.detector import detect_regions_from_bytes
from app.services.processing_options import normalize_processing_options
from app.services.queue import enqueue_process_task


router = APIRouter()


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


@router.post("")
async def upload_images(
    files: Annotated[list[UploadFile], File(...)],
    processing_options: Annotated[str | None, Form()] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    points_cost = len(files) * settings.points_per_image
    if current_user.points < points_cost:
        raise HTTPException(status_code=402, detail="Insufficient points")

    _ensure_dir(settings.upload_dir)
    stored_files: list[str] = []
    parsed_options = normalize_processing_options(json.loads(processing_options) if processing_options else None)

    for file in files:
        ext = os.path.splitext(file.filename or "")[1] or ".png"
        filename = f"{uuid.uuid4().hex}{ext}"
        target = os.path.join(settings.upload_dir, filename)
        with open(target, "wb") as output:
            output.write(await file.read())
        stored_files.append(target)

    task = Task(
        user_id=current_user.id,
        status="queued",
        input_files=json.dumps(stored_files, ensure_ascii=False),
        processing_options=json.dumps(parsed_options, ensure_ascii=False),
        points_cost=points_cost,
    )
    current_user.points -= points_cost
    db.add(task)
    db.add(current_user)
    db.flush()
    db.add(CreditTransaction(user_id=current_user.id, delta=-points_cost, reason=f"task:{task.id}"))
    db.commit()
    db.refresh(task)

    enqueue_process_task(task.id)

    return {"task_id": task.id, "status": task.status, "points_cost": points_cost}


@router.post("/preview")
async def preview_splits(
    file: Annotated[UploadFile, File(...)],
    current_user: User = Depends(get_current_user),
) -> dict:
    del current_user

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="No file uploaded")

    try:
        detection = detect_regions_from_bytes(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return detection.to_preview_payload()
