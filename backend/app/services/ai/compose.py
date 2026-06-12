from pathlib import Path

from PIL import Image


CANVAS_PRESETS = {
    "square_1000": {"width": 1000, "height": 1000, "label": "1000x1000 方图"},
    "square_1200": {"width": 1200, "height": 1200, "label": "1200x1200 高清方图"},
    "square_800": {"width": 800, "height": 800, "label": "800x800 轻量方图"},
    "portrait_800_1200": {"width": 800, "height": 1200, "label": "800x1200 竖版"},
    "portrait_1200_1500": {"width": 1200, "height": 1500, "label": "1200x1500 主图竖版"},
    "portrait_750_1000": {"width": 750, "height": 1000, "label": "750x1000 详情竖版"},
    "landscape_2560_1440": {"width": 2560, "height": 1440, "label": "2560x1440 2K 横版"},
    "landscape_3840_2160": {"width": 3840, "height": 2160, "label": "3840x2160 4K 横版"},
    "square_2160": {"width": 2160, "height": 2160, "label": "2160x2160 4K 方图"},
}


def _normalize_dimension(value: int | None, fallback: int) -> int:
    if not isinstance(value, int):
        return fallback

    return max(64, min(value, 8192))


def get_canvas_preset(
    preset_name: str | None,
    custom_width: int | None = None,
    custom_height: int | None = None,
) -> dict[str, int | str]:
    if preset_name == "custom":
        width = _normalize_dimension(custom_width, 1000)
        height = _normalize_dimension(custom_height, 1000)
        return {"width": width, "height": height, "label": f"{width}x{height} 自定义"}

    if preset_name and preset_name in CANVAS_PRESETS:
        return CANVAS_PRESETS[preset_name]

    return CANVAS_PRESETS["square_1000"]


def pad_to_canvas(input_path: str, output_path: str, width: int, height: int) -> str:
    image = Image.open(input_path).convert("RGBA")
    image_width, image_height = image.size
    scale = min(width / image_width, height / image_height)
    resized = image.resize((int(image_width * scale), int(image_height * scale)), Image.LANCZOS)

    canvas = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    offset_x = (width - resized.size[0]) // 2
    offset_y = (height - resized.size[1]) // 2
    canvas.paste(resized, (offset_x, offset_y), resized)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path)
    return output_path


def pad_to_square_1000(input_path: str, output_path: str) -> str:
    return pad_to_canvas(input_path, output_path, 1000, 1000)


def pad_to_preset(
    input_path: str,
    output_path: str,
    preset_name: str | None,
    custom_width: int | None = None,
    custom_height: int | None = None,
) -> str:
    preset = get_canvas_preset(preset_name, custom_width, custom_height)
    return pad_to_canvas(input_path, output_path, int(preset["width"]), int(preset["height"]))
