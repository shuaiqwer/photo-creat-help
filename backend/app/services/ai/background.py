from functools import lru_cache
from pathlib import Path

from PIL import Image
from rembg import new_session, remove

from app.core.config import settings


@lru_cache(maxsize=1)
def _get_session():
    return new_session(settings.rembg_model)


def remove_background(input_path: str, output_path: str) -> str:
    image = Image.open(input_path)
    result = remove(image, session=_get_session())
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    result.save(output_path)
    return output_path
