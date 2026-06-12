import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", ".env.local"), extra="ignore")

    secret_key: str = "change-me"
    database_url: str = "sqlite:///./storage/app.db"
    redis_url: str = "redis://redis:6379/0"
    stripe_api_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_id: str = ""
    frontend_url: str = "http://localhost:3000"
    upload_dir: str = "storage/uploads"
    output_dir: str = "storage/outputs"
    comfyui_url: str = "http://comfyui:8188"
    sam2_url: str = ""
    real_esrgan_cmd: str = ""
    rembg_model: str = "u2net"
    points_per_image: int = 2
    free_signup_points: int = 20
    celery_concurrency: int = 2
    celery_pool: str = "solo" if os.name == "nt" else "prefork"


settings = Settings()
