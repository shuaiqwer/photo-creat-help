import json
from typing import Any


DEFAULT_PROCESSING_OPTIONS = {
    "detect_products": True,
    "remove_background": True,
    "upscale": True,
    "pad_to_square": True,
    "output_preset": "square_1000",
    "custom_output_width": 1000,
    "custom_output_height": 1000,
}


def _normalize_dimension(value: Any, fallback: int) -> int:
    try:
        numeric_value = int(value)
    except (TypeError, ValueError):
        return fallback

    return max(64, min(numeric_value, 8192))


def normalize_processing_options(raw: dict[str, Any] | None) -> dict[str, Any]:
    options = DEFAULT_PROCESSING_OPTIONS.copy()
    if not raw:
        return options

    for key in ("detect_products", "remove_background", "upscale", "pad_to_square"):
        if key in raw:
            options[key] = bool(raw[key])

    if isinstance(raw.get("output_preset"), str):
        options["output_preset"] = raw["output_preset"]

    options["custom_output_width"] = _normalize_dimension(raw.get("custom_output_width"), options["custom_output_width"])
    options["custom_output_height"] = _normalize_dimension(raw.get("custom_output_height"), options["custom_output_height"])

    return options


def parse_processing_options(raw: str | None) -> dict[str, Any]:
    if not raw:
        return DEFAULT_PROCESSING_OPTIONS.copy()

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return DEFAULT_PROCESSING_OPTIONS.copy()

    if not isinstance(parsed, dict):
        return DEFAULT_PROCESSING_OPTIONS.copy()

    return normalize_processing_options(parsed)