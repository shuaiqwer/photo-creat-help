import json

import cv2
import numpy as np
import requests

from app.core.config import settings
from app.services.ai.detection_types import DetectionResult, Region
from app.services.ai.grid_detection import detect_grid


ALLOWED_AI_LABELS = {"product", "package", "bottle", "supplement", "box"}


def _region_area(region: Region) -> int:
    return region.w * region.h


def _intersection_area(left: Region, right: Region) -> int:
    overlap_x1 = max(left.x, right.x)
    overlap_y1 = max(left.y, right.y)
    overlap_x2 = min(left.x + left.w, right.x + right.w)
    overlap_y2 = min(left.y + left.h, right.y + right.h)
    if overlap_x2 <= overlap_x1 or overlap_y2 <= overlap_y1:
        return 0

    return (overlap_x2 - overlap_x1) * (overlap_y2 - overlap_y1)


def _decode_image(image_bytes: bytes) -> np.ndarray | None:
    buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    return cv2.imdecode(buffer, cv2.IMREAD_COLOR)


def _encode_image(image: np.ndarray) -> bytes:
    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise ValueError("Failed to encode image")

    return encoded.tobytes()


def _filter_duplicate_regions(regions: list[Region]) -> list[Region]:
    filtered: list[Region] = []
    for region in sorted(regions, key=_region_area, reverse=True):
        is_duplicate = False
        for kept_region in filtered:
            overlap = _intersection_area(region, kept_region)
            if overlap / max(1, _region_area(region)) >= 0.8:
                is_duplicate = True
                break

        if not is_duplicate:
            filtered.append(region)

    return sorted(filtered, key=lambda region: (region.y, region.x))


def _looks_like_annotation(region: Region, image_width: int, image_height: int) -> bool:
    area_ratio = _region_area(region) / max(1, image_width * image_height)
    aspect_ratio = region.w / max(1, region.h)

    if area_ratio < 0.012:
        return True
    if region.h < image_height * 0.09 and region.w > image_width * 0.18:
        return True
    if region.w < image_width * 0.08 and region.h < image_height * 0.08:
        return True
    if aspect_ratio > 5.5 or aspect_ratio < 0.18:
        return True

    return False


def _filter_regions(regions: list[Region], image_width: int, image_height: int) -> list[Region]:
    filtered = [region for region in regions if not _looks_like_annotation(region, image_width, image_height)]
    return _filter_duplicate_regions(filtered)


def _parse_box(candidate: dict) -> tuple[str | None, Region | None]:
    label = str(candidate.get("label") or candidate.get("class") or "").strip().lower() or None
    if "bbox" in candidate and isinstance(candidate["bbox"], list) and len(candidate["bbox"]) == 4:
        x1, y1, x2, y2 = [int(round(float(value))) for value in candidate["bbox"]]
        return label, Region(x1, y1, max(1, x2 - x1), max(1, y2 - y1))

    if all(key in candidate for key in ("x", "y", "width", "height")):
        return label, Region(
            int(round(float(candidate["x"]))),
            int(round(float(candidate["y"]))),
            max(1, int(round(float(candidate["width"])))),
            max(1, int(round(float(candidate["height"])))),
        )

    return label, None


def _try_detect_boxes_with_ai(image: np.ndarray) -> list[Region]:
    if not settings.sam2_url:
        return []

    image_bytes = _encode_image(image)
    for endpoint in ("/detect-regions", "/detect", "/grounded-detect"):
        try:
            response = requests.post(
                f"{settings.sam2_url.rstrip('/')}{endpoint}",
                files={"image": ("image.png", image_bytes, "image/png")},
                data={"labels": json.dumps(sorted(ALLOWED_AI_LABELS), ensure_ascii=False)},
                timeout=90,
            )
        except Exception:
            continue

        if not response.ok or "application/json" not in (response.headers.get("content-type") or ""):
            continue

        try:
            payload = response.json()
        except ValueError:
            continue

        candidates = payload.get("boxes") or payload.get("regions") or payload.get("detections") or []
        if not isinstance(candidates, list):
            continue

        regions: list[Region] = []
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            label, region = _parse_box(candidate)
            if region is None:
                continue
            if label and label not in ALLOWED_AI_LABELS:
                continue
            regions.append(region)

        if regions:
            return regions

    return []


def _extract_regions_from_segmented_image(image: np.ndarray) -> list[Region]:
    if not settings.sam2_url:
        return []

    try:
        response = requests.post(
            f"{settings.sam2_url.rstrip('/')}/segment",
            files={"image": ("image.png", _encode_image(image), "image/png")},
            timeout=120,
        )
    except Exception:
        return []

    if not response.ok:
        return []

    decoded = cv2.imdecode(np.frombuffer(response.content, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if decoded is None or len(decoded.shape) != 3 or decoded.shape[2] < 4:
        return []

    alpha = decoded[:, :, 3]
    _, mask = cv2.threshold(alpha, 10, 255, cv2.THRESH_BINARY)
    component_count, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)

    regions: list[Region] = []
    image_area = image.shape[0] * image.shape[1]
    for index in range(1, component_count):
        x, y, width, height, area = stats[index]
        if area < max(4000, int(image_area * 0.01)):
            continue
        regions.append(Region(int(x), int(y), int(width), int(height)))

    return regions


def _detect_regions_with_ai(image: np.ndarray) -> list[Region]:
    boxed_regions = _try_detect_boxes_with_ai(image)
    if boxed_regions:
        return boxed_regions

    return _extract_regions_from_segmented_image(image)


def _detect_regions_with_contours(image: np.ndarray, min_area: int) -> list[Region]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 30, 120)
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((5, 5), dtype=np.uint8))
    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    regions: list[Region] = []
    for contour in contours:
        if cv2.contourArea(contour) < min_area:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        regions.append(Region(x, y, w, h))

    return regions


def detect_regions_from_image(image: np.ndarray, min_area: int = 4000) -> DetectionResult:
    height, width = image.shape[:2]

    grid_result = detect_grid(image)
    if grid_result is not None:
        image_area = width * height
        size_filter = max(min_area, int(image_area * 0.03))
        grid_result.regions = [r for r in grid_result.regions if r.w * r.h >= size_filter]
        if len(grid_result.regions) >= 2:
            return grid_result

    ai_regions = _filter_regions(_detect_regions_with_ai(image), width, height)
    if ai_regions:
        return DetectionResult(
            image_width=width,
            image_height=height,
            regions=ai_regions,
            detection_mode="sam2_regions",
            is_grid=False,
            refine_crop_with_sam2=False,
        )

    contour_regions = _filter_regions(_detect_regions_with_contours(image, min_area), width, height)
    if contour_regions:
        return DetectionResult(
            image_width=width,
            image_height=height,
            regions=contour_regions,
            detection_mode="contour_fallback",
            is_grid=False,
            refine_crop_with_sam2=bool(settings.sam2_url),
        )

    return DetectionResult(
        image_width=width,
        image_height=height,
        regions=[Region(0, 0, width, height)],
        detection_mode="full_image",
        is_grid=False,
        refine_crop_with_sam2=False,
    )


def detect_regions_from_bytes(image_bytes: bytes, min_area: int = 4000) -> DetectionResult:
    image = _decode_image(image_bytes)
    if image is None:
        raise ValueError("Cannot decode image")

    return detect_regions_from_image(image, min_area=min_area)


def detect_image_regions(image_path: str, min_area: int = 4000) -> DetectionResult:
    image = cv2.imread(image_path)
    if image is None:
        return DetectionResult(
            image_width=0,
            image_height=0,
            regions=[],
            detection_mode="invalid_image",
            is_grid=False,
        )

    return detect_regions_from_image(image, min_area=min_area)


def detect_product_regions(image_path: str, min_area: int = 4000) -> list[Region]:
    return detect_image_regions(image_path, min_area=min_area).regions
