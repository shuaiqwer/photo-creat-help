import json
import shutil
from pathlib import Path

from app.core.config import settings
from app.services.ai.background import remove_background
from app.services.ai.compose import get_canvas_preset, pad_to_preset
from app.services.ai.detector import detect_image_regions
from app.services.ai.segment import crop_region, crop_with_optional_sam2
from app.services.ai.upscale import upscale_x4
from app.services.processing_options import normalize_processing_options
from app.utils.zip_utils import make_zip


def process_batch(task_id: int, input_files: list[str], processing_options: dict | None = None) -> dict:
    output_dir = Path(settings.output_dir) / str(task_id)
    output_dir.mkdir(parents=True, exist_ok=True)
    options = normalize_processing_options(processing_options)
    preset = get_canvas_preset(
        options.get("output_preset"),
        options.get("custom_output_width"),
        options.get("custom_output_height"),
    )
    preset_suffix = f"{preset['width']}x{preset['height']}"

    final_files: list[str] = []
    for input_path in input_files:
        base_name = Path(input_path).stem

        if options["detect_products"]:
            stage_inputs: list[tuple[int, str]] = []
            detection_result = detect_image_regions(input_path)
            for index, region in enumerate(detection_result.regions):
                cropped_path = str(output_dir / f"{base_name}_{index}_crop.png")
                if detection_result.refine_crop_with_sam2:
                    cropped_result = crop_with_optional_sam2(input_path, region, cropped_path)
                else:
                    cropped_result = crop_region(input_path, region, cropped_path)
                stage_inputs.append((index, cropped_result))
        else:
            stage_inputs = [(0, input_path)]

        for index, stage_path in stage_inputs:
            current_path = stage_path

            if options["remove_background"]:
                transparent_path = str(output_dir / f"{base_name}_{index}_fg.png")
                remove_background(current_path, transparent_path)
                current_path = transparent_path

            if options["upscale"]:
                upscaled_path = str(output_dir / f"{base_name}_{index}_4x.png")
                upscale_x4(current_path, upscaled_path)
                current_path = upscaled_path

            if options["pad_to_square"]:
                final_path = str(output_dir / f"{base_name}_{index}_{preset_suffix}.png")
                pad_to_preset(
                    current_path,
                    final_path,
                    options.get("output_preset"),
                    options.get("custom_output_width"),
                    options.get("custom_output_height"),
                )
                current_path = final_path

            if current_path == input_path:
                copied_path = output_dir / f"{base_name}_{index}{Path(input_path).suffix or '.png'}"
                shutil.copy2(input_path, copied_path)
                current_path = str(copied_path)

            final_files.append(current_path)

    zip_path = str(output_dir / f"task_{task_id}.zip")
    make_zip(final_files, zip_path)
    return {"files": final_files, "zip": zip_path}
