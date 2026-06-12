from pathlib import Path

import cv2
import requests

from app.core.config import settings
from app.services.ai.detection_types import Region


def crop_region(image_path: str, region: Region, output_path: str) -> str:
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"Cannot open image: {image_path}")

    x, y, w, h = region
    cropped = image[y : y + h, x : x + w]
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(output_path, cropped)
    return output_path


def crop_with_optional_sam2(image_path: str, region: Region, output_path: str) -> str:
    crop_region(image_path, region, output_path)

    if not settings.sam2_url:
        return output_path

    try:
        with open(output_path, "rb") as file_handle:
            response = requests.post(
                f"{settings.sam2_url.rstrip('/')}/segment",
                files={"image": file_handle},
                timeout=60,
            )
        if response.ok:
            with open(output_path, "wb") as output:
                output.write(response.content)
    except Exception:
        return output_path

    return output_path
