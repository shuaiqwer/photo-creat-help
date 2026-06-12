from dataclasses import dataclass, field
from typing import NamedTuple


class Region(NamedTuple):
    x: int
    y: int
    w: int
    h: int


@dataclass(slots=True)
class DetectionResult:
    image_width: int
    image_height: int
    regions: list[Region]
    detection_mode: str
    is_grid: bool
    grid_rows: int | None = None
    grid_cols: int | None = None
    vertical_split_positions: list[int] = field(default_factory=list)
    horizontal_split_positions: list[int] = field(default_factory=list)
    refine_crop_with_sam2: bool = False

    def to_preview_payload(self) -> dict:
        return {
            "total_images": len(self.regions),
            "mode": self.detection_mode,
            "is_grid": self.is_grid,
            "rows": self.grid_rows,
            "cols": self.grid_cols,
            "image_width": self.image_width,
            "image_height": self.image_height,
            "vertical_split_positions": self.vertical_split_positions,
            "horizontal_split_positions": self.horizontal_split_positions,
            "images": [
                {
                    "x": region.x,
                    "y": region.y,
                    "width": region.w,
                    "height": region.h,
                }
                for region in self.regions
            ],
        }