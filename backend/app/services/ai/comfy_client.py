import requests

from app.core.config import settings


def submit_comfyui_workflow(prompt: dict) -> dict:
    response = requests.post(f"{settings.comfyui_url.rstrip('/')}/prompt", json=prompt, timeout=60)
    response.raise_for_status()
    return response.json()
