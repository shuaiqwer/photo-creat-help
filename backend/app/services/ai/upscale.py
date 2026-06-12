import subprocess
from pathlib import Path

from PIL import Image

from app.core.config import settings


def upscale_x4(input_path: str, output_path: str) -> str:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    if settings.real_esrgan_cmd:
        try:
            subprocess.run(
                [settings.real_esrgan_cmd, "-i", input_path, "-o", output_path, "-s", "4"],
                check=True,
                timeout=180,
            )
            return output_path
        except Exception:
            pass

    image = Image.open(input_path)
    width, height = image.size
    image.resize((width * 4, height * 4), Image.LANCZOS).save(output_path)
    return output_path
