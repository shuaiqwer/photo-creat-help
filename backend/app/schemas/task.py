from datetime import datetime

from pydantic import BaseModel


class TaskResponse(BaseModel):
    id: int
    status: str
    input_files: str | None
    processing_options: str | None
    output_files: str | None
    result_zip: str | None
    points_cost: int
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None

    model_config = {"from_attributes": True}


class CreateCheckoutRequest(BaseModel):
    points: int
