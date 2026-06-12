from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models.user import User


router = APIRouter()


@router.get("/model-photo")
def model_photo_extension(current_user: User = Depends(get_current_user)) -> dict:
    return {
        "enabled": False,
        "message": "当前为预留扩展点，可接入 ComfyUI 工作流生成 AI 模特图。",
        "user_id": current_user.id,
    }
