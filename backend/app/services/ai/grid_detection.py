import cv2
import numpy as np

from app.services.ai.detection_types import DetectionResult, Region


class AxisSeparator:
    def __init__(self, start: int, end: int, score: float, method: str):
        self.start = start
        self.end = end
        self.score = score
        self.method = method

    @property
    def center(self) -> int:
        return (self.start + self.end) // 2


def _normalize(values: np.ndarray) -> np.ndarray:
    min_value = float(values.min())
    max_value = float(values.max())
    if max_value - min_value < 1e-6:
        return np.zeros_like(values, dtype=np.float32)

    return ((values - min_value) / (max_value - min_value)).astype(np.float32)


def _axis_profiles(gray: np.ndarray, edges: np.ndarray, axis: int) -> dict[str, np.ndarray]:
    brightness = gray.astype(np.float32)
    mean = brightness.mean(axis=axis)
    std = brightness.std(axis=axis)
    edge_density = (edges.astype(np.float32) / 255.0).mean(axis=axis)

    if axis == 0:
        diff = np.abs(np.diff(brightness, axis=1)).mean(axis=0)
    else:
        diff = np.abs(np.diff(brightness, axis=0)).mean(axis=1)

    diff = np.pad(diff, (0, 1), mode="edge")
    return {
        "mean": mean,
        "std": std,
        "edge": edge_density,
        "diff": diff,
    }


def _find_band_candidates(
    profiles: dict[str, np.ndarray],
    search_start: int,
    search_end: int,
    min_band_width: int,
) -> list[AxisSeparator]:
    mean = profiles["mean"][search_start:search_end]
    std = profiles["std"][search_start:search_end]
    edge = profiles["edge"][search_start:search_end]
    if mean.size == 0:
        return []

    norm_mean = _normalize(mean)
    norm_std = _normalize(std)
    norm_edge = _normalize(edge)

    low_texture = (1.0 - norm_std) * 0.55 + (1.0 - norm_edge) * 0.45
    bright_mask = (low_texture >= 0.62) & (norm_mean >= 0.55)
    dark_mask = (low_texture >= 0.62) & ((1.0 - norm_mean) >= 0.55)

    candidates: list[AxisSeparator] = []
    for mask, method in ((bright_mask, "band_bright"), (dark_mask, "band_dark")):
        run_start: int | None = None
        for offset, is_candidate in enumerate(mask.tolist() + [False]):
            if is_candidate:
                if run_start is None:
                    run_start = offset
                continue

            if run_start is None:
                continue

            run_end = offset - 1
            if run_end - run_start + 1 >= min_band_width:
                score = float(low_texture[run_start : run_end + 1].mean())
                candidates.append(
                    AxisSeparator(
                        start=search_start + run_start,
                        end=search_start + run_end,
                        score=score,
                        method=method,
                    )
                )
            run_start = None

    return candidates


def _find_boundary_candidate(
    profiles: dict[str, np.ndarray],
    search_start: int,
    search_end: int,
) -> AxisSeparator | None:
    diff = profiles["diff"][search_start:search_end]
    edge = profiles["edge"][search_start:search_end]
    std = profiles["std"][search_start:search_end]
    if diff.size == 0:
        return None

    boundary_signal = _normalize(diff) * 0.6 + _normalize(edge) * 0.25 + _normalize(std) * 0.15
    best_offset = int(boundary_signal.argmax())
    best_score = float(boundary_signal[best_offset])
    if best_score < 0.42:
        return None

    position = search_start + best_offset
    return AxisSeparator(start=position, end=position, score=best_score, method="boundary")


def _pick_separator(
    profiles: dict[str, np.ndarray],
    expected_position: int,
    axis_length: int,
    segment_count: int,
) -> AxisSeparator | None:
    half_window = max(10, int(axis_length / segment_count * 0.16))
    search_start = max(0, expected_position - half_window)
    search_end = min(axis_length, expected_position + half_window)
    min_band_width = max(2, axis_length // max(200, segment_count * 40))

    best_candidate: AxisSeparator | None = None

    for candidate in _find_band_candidates(profiles, search_start, search_end, min_band_width):
        distance_penalty = abs(candidate.center - expected_position) / max(1, half_window)
        adjusted_score = candidate.score - distance_penalty * 0.15
        if best_candidate is None or adjusted_score > best_candidate.score:
            best_candidate = AxisSeparator(candidate.start, candidate.end, adjusted_score, candidate.method)

    thin_band = max(1, axis_length // 800)
    if thin_band < min_band_width:
        for candidate in _find_band_candidates(profiles, search_start, search_end, thin_band):
            distance_penalty = abs(candidate.center - expected_position) / max(1, half_window)
            adjusted_score = candidate.score * 0.85 - distance_penalty * 0.15
            if best_candidate is None or adjusted_score > best_candidate.score:
                best_candidate = AxisSeparator(candidate.start, candidate.end, adjusted_score, "thin_" + candidate.method)

    boundary_candidate = _find_boundary_candidate(profiles, search_start, search_end)
    if boundary_candidate is not None:
        distance_penalty = abs(boundary_candidate.center - expected_position) / max(1, half_window)
        adjusted_score = boundary_candidate.score - distance_penalty * 0.18
        if best_candidate is None or adjusted_score > best_candidate.score:
            best_candidate = AxisSeparator(
                boundary_candidate.start,
                boundary_candidate.end,
                adjusted_score,
                boundary_candidate.method,
            )

    if best_candidate is None:
        mean = profiles["mean"][search_start:search_end]
        edge = profiles["edge"][search_start:search_end]
        if mean.size > 0:
            norm_edge = _normalize(edge)
            best_offset = int(norm_edge.argmax())
            if float(norm_edge[best_offset]) >= 0.35:
                position = search_start + best_offset
                best_candidate = AxisSeparator(position, position, float(norm_edge[best_offset]) * 0.6, "edge_peak")

    return best_candidate


def _solve_axis(
    axis_length: int,
    segment_count: int,
    profiles: dict[str, np.ndarray],
) -> tuple[list[int], list[int], float, list[AxisSeparator]] | None:
    if segment_count == 1:
        return [0, axis_length], [], 1.0, []

    separators: list[AxisSeparator] = []
    for divider_index in range(1, segment_count):
        expected_position = int(round(axis_length * divider_index / segment_count))
        separator = _pick_separator(profiles, expected_position, axis_length, segment_count)
        if separator is None:
            return None
        separators.append(separator)

    separators.sort(key=lambda item: item.center)
    centers = [separator.center for separator in separators]
    if len(set(centers)) != len(centers):
        return None

    boundaries = [0, *centers, axis_length]
    segment_sizes = np.diff(boundaries)
    if np.any(segment_sizes <= axis_length * 0.08):
        return None

    regularity = 1.0 - min(1.0, float(np.std(segment_sizes) / max(1.0, np.mean(segment_sizes))))
    separator_score = float(np.mean([separator.score for separator in separators]))
    return boundaries, centers, separator_score * 0.7 + regularity * 0.3, separators


def _refine_split_position(gray: np.ndarray, axis: str, rough_center: int, axis_length: int) -> int:
    window = min(20, axis_length // 40)
    search_start = max(1, rough_center - window)
    search_end = min(axis_length - 1, rough_center + window)

    if axis == "x":
        left_strip = gray[:, max(0, search_start - 3) : search_start].mean()
        right_strip = gray[:, search_end : min(axis_length, search_end + 3)].mean()
        window_data = gray[:, search_start:search_end]
        if window_data.size == 0:
            return rough_center

        profile = window_data.mean(axis=0).astype(np.float32)
        target = (float(left_strip) + float(right_strip)) / 2
        distances = np.abs(profile - target)
        best_offset = int(distances.argmax())
        return search_start + best_offset

    top_strip = gray[max(0, search_start - 3) : search_start, :].mean()
    bottom_strip = gray[search_end : min(axis_length, search_end + 3), :].mean()
    window_data = gray[search_start:search_end, :]
    if window_data.size == 0:
        return rough_center

    profile = window_data.mean(axis=1).astype(np.float32)
    target = (float(top_strip) + float(bottom_strip)) / 2
    distances = np.abs(profile - target)
    best_offset = int(distances.argmax())
    return search_start + best_offset


def _validate_grid(image: np.ndarray, regions: list[Region]) -> float:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edge_map = cv2.Canny(gray, 50, 150)

    texture_scores: list[float] = []
    for region in regions:
        crop_gray = gray[region.y : region.y + region.h, region.x : region.x + region.w]
        crop_edges = edge_map[region.y : region.y + region.h, region.x : region.x + region.w]
        if crop_gray.size == 0:
            return 0.0

        texture = float(crop_gray.std()) / 64.0
        edge_density = float((crop_edges > 0).mean()) * 6.0
        texture_scores.append(min(1.0, texture + edge_density))

    return float(np.mean(texture_scores)) if texture_scores else 0.0


def _separator_coverage(gray: np.ndarray, axis: str, separator: AxisSeparator) -> float:
    if axis == "x":
        band_start = max(0, separator.start - 2)
        band_end = min(gray.shape[1] - 1, separator.end + 2)

        strip = gray[:, band_start : band_end + 1]
        if strip.size == 0:
            return 0.0

        left = gray[:, max(0, band_start - 8) : band_start]
        right = gray[:, band_end + 1 : min(gray.shape[1], band_end + 9)]

        if left.size > 0 and right.size > 0:
            strip_mean = strip.mean(axis=1)
            neighbor_mean = np.hstack([left, right]).mean(axis=1)
            contrast = np.abs(strip_mean - neighbor_mean)
            return float(np.mean(contrast > 12.0))

        return float(np.mean(strip.std(axis=1) < 22.0))

    band_start = max(0, separator.start - 2)
    band_end = min(gray.shape[0] - 1, separator.end + 2)

    strip = gray[band_start : band_end + 1, :]
    if strip.size == 0:
        return 0.0

    top = gray[max(0, band_start - 8) : band_start, :]
    bottom = gray[band_end + 1 : min(gray.shape[0], band_end + 9), :]

    if top.size > 0 and bottom.size > 0:
        strip_mean = strip.mean(axis=0)
        neighbor_mean = np.vstack([top, bottom]).mean(axis=0)
        contrast = np.abs(strip_mean - neighbor_mean)
        return float(np.mean(contrast > 12.0))

    return float(np.mean(strip.std(axis=0) < 22.0))


def _merge_centers(centers: list[int], tolerance: int) -> list[int]:
    if not centers:
        return []

    groups: list[list[int]] = [[centers[0]]]
    for center in centers[1:]:
        if abs(center - groups[-1][-1]) <= tolerance:
            groups[-1].append(center)
        else:
            groups.append([center])

    return [sum(group) // len(group) for group in groups]


def _estimate_band_separator_count(gray: np.ndarray, profiles: dict[str, np.ndarray], axis: str, axis_length: int) -> int:
    min_band_width = max(1, axis_length // 800)
    candidates = _find_band_candidates(profiles, 0, axis_length, min_band_width)
    strong_centers = [
        candidate.center
        for candidate in candidates
        if candidate.score >= 0.58 and _separator_coverage(gray, axis, candidate) >= 0.65
    ]
    return len(_merge_centers(sorted(strong_centers), max(10, axis_length // 70)))


def _shape_bias(image_width: int, image_height: int, rows: int, cols: int) -> float:
    aspect = image_width / max(1, image_height)

    if rows == 1 and cols > 1:
        return 0.08 if aspect >= 1.2 else -0.06

    if cols == 1 and rows > 1:
        return 0.08 if aspect <= 0.84 else -0.06

    if rows == cols and rows > 1:
        if 0.85 <= aspect <= 1.18:
            return 0.06
        return -0.08

    return 0.0


def _complexity_bias(rows: int, cols: int) -> float:
    if rows == 1 and cols > 1:
        return min(0.12, (cols - 1) * 0.03)

    if cols == 1 and rows > 1:
        return min(0.12, (rows - 1) * 0.03)

    if rows == cols and rows > 1:
        return min(0.08, (rows - 1) * 0.02)

    return 0.0


def detect_grid(image: np.ndarray) -> DetectionResult | None:
    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 40, 160)
    vertical_profiles = _axis_profiles(gray, edges, axis=0)
    horizontal_profiles = _axis_profiles(gray, edges, axis=1)
    observed_vertical_count = _estimate_band_separator_count(gray, vertical_profiles, "x", width)
    observed_horizontal_count = _estimate_band_separator_count(gray, horizontal_profiles, "y", height)

    all_candidate_shapes = [
        (1, 4), (4, 1), (1, 3), (3, 1), (1, 2), (2, 1),
        (2, 2), (3, 3), (4, 4),
    ]

    matching_shapes = [
        (rows, cols) for (rows, cols) in all_candidate_shapes
        if cols - 1 == observed_vertical_count and rows - 1 == observed_horizontal_count
    ]

    candidate_shapes = matching_shapes if matching_shapes else all_candidate_shapes

    best_result: DetectionResult | None = None
    best_score = 0.0
    for rows, cols in candidate_shapes:
        solved_x = _solve_axis(width, cols, vertical_profiles)
        solved_y = _solve_axis(height, rows, horizontal_profiles)
        if solved_x is None or solved_y is None:
            continue

        x_bounds, vertical_positions, x_score, vertical_separators = solved_x
        y_bounds, horizontal_positions, y_score, horizontal_separators = solved_y

        for idx in range(len(vertical_positions)):
            vertical_positions[idx] = _refine_split_position(gray, "x", vertical_positions[idx], width)
        for idx in range(len(horizontal_positions)):
            horizontal_positions[idx] = _refine_split_position(gray, "y", horizontal_positions[idx], height)

        x_bounds = [0, *vertical_positions, width]
        y_bounds = [0, *horizontal_positions, height]

        regions = [
            Region(
                x=x_bounds[col_index],
                y=y_bounds[row_index],
                w=x_bounds[col_index + 1] - x_bounds[col_index],
                h=y_bounds[row_index + 1] - y_bounds[row_index],
            )
            for row_index in range(rows)
            for col_index in range(cols)
        ]
        if any(region.w <= 0 or region.h <= 0 for region in regions):
            continue

        content_score = _validate_grid(image, regions)
        if content_score < 0.18:
            continue

        coverage_scores = [
            _separator_coverage(gray, "x", separator) for separator in vertical_separators
        ] + [
            _separator_coverage(gray, "y", separator) for separator in horizontal_separators
        ]
        coverage_score = float(np.mean(coverage_scores)) if coverage_scores else 1.0
        if coverage_score < 0.38:
            continue

        total_score = x_score * 0.28 + y_score * 0.28 + content_score * 0.24 + coverage_score * 0.2
        total_score += _shape_bias(width, height, rows, cols) * 1.3
        total_score += _complexity_bias(rows, cols) * 0.9
        total_score -= (rows * cols) * 0.008

        if total_score <= best_score:
            continue

        best_score = total_score
        best_result = DetectionResult(
            image_width=width,
            image_height=height,
            regions=regions,
            detection_mode=f"grid_{rows}x{cols}",
            is_grid=True,
            grid_rows=rows,
            grid_cols=cols,
            vertical_split_positions=vertical_positions,
            horizontal_split_positions=horizontal_positions,
            refine_crop_with_sam2=False,
        )

    return best_result
