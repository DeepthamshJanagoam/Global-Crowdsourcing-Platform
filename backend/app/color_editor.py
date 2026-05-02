from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np
from PIL import Image, ImageOps


SUPPORTED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


def edit_motif_color(image_path: Path, target_color: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    image = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")
    original_size = image.size

    # Process at bounded size for stable segmentation, then upsample mask.
    work_image = image.copy()
    work_image.thumbnail((1400, 1400), Image.Resampling.LANCZOS)

    rgb = np.array(work_image)
    mask = segment_foreground_motifs(rgb)
    recolored = apply_color_preserving_luminance(rgb, mask, target_color)

    result = Image.fromarray(recolored)
    if result.size != original_size:
        result = result.resize(original_size, Image.Resampling.LANCZOS)

    filename = f"{image_path.stem}_{safe_color_name(target_color)}_{uuid4().hex[:8]}.png"
    output_path = output_dir / filename
    result.save(output_path)
    return output_path


def batch_edit_dataset(dataset_path: Path, target_color: str, output_path: Path) -> list[Path]:
    output_path.mkdir(parents=True, exist_ok=True)
    results: list[Path] = []

    for image_path in dataset_path.rglob("*"):
        if not image_path.is_file() or image_path.suffix.lower() not in SUPPORTED_IMAGE_SUFFIXES:
            continue
        relative_parent = image_path.relative_to(dataset_path).parent
        target_dir = output_path / relative_parent
        result = edit_motif_color(image_path, target_color, target_dir)
        final_name = f"{image_path.stem}_{safe_color_name(target_color)}.png"
        final_path = result.with_name(final_name)
        if final_path.exists():
            final_path = result.with_name(f"{image_path.stem}_{safe_color_name(target_color)}_{uuid4().hex[:6]}.png")
        result.rename(final_path)
        results.append(final_path)

    return results


def segment_foreground_motifs(rgb: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    lab_float = lab.astype(np.float32)

    border = np.concatenate([lab[0, :, :], lab[-1, :, :], lab[:, 0, :], lab[:, -1, :]], axis=0)
    border_background = np.median(border, axis=0).astype(np.float32)
    dominant_background = estimate_dominant_background(lab_float)

    border_distance = np.linalg.norm(lab_float - border_background, axis=2)
    dominant_distance = np.linalg.norm(lab_float - dominant_background, axis=2)
    distance = np.minimum(border_distance, dominant_distance)
    distance_u8 = cv2.normalize(distance, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

    otsu_threshold, _ = cv2.threshold(distance_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    threshold = max(float(otsu_threshold) * 0.72, 18.0)
    mask = (distance_u8 > threshold).astype(np.uint8) * 255

    coverage = float(np.count_nonzero(mask)) / float(mask.size)
    if coverage < 0.015:
        mask = (distance_u8 > max(threshold * 0.55, 10.0)).astype(np.uint8) * 255
    elif coverage > 0.72:
        mask = (distance_u8 > min(threshold * 1.35, 210.0)).astype(np.uint8) * 255

    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.GaussianBlur(mask, (0, 0), sigmaX=1.2)
    return np.clip(mask.astype(np.float32) / 255.0, 0.0, 1.0)


def estimate_dominant_background(lab_float: np.ndarray) -> np.ndarray:
    pixels = lab_float.reshape(-1, 3)
    if len(pixels) > 120_000:
        step = max(1, len(pixels) // 120_000)
        pixels = pixels[::step]

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1.0)
    compactness, labels, centers = cv2.kmeans(
        pixels.astype(np.float32),
        4,
        None,
        criteria,
        3,
        cv2.KMEANS_PP_CENTERS,
    )
    counts = np.bincount(labels.flatten(), minlength=len(centers))
    return centers[int(np.argmax(counts))].astype(np.float32)


def apply_color_preserving_luminance(rgb: np.ndarray, mask: np.ndarray, target_color: str) -> np.ndarray:
    target_rgb = np.array(hex_to_rgb(target_color), dtype=np.uint8)
    target_lab = cv2.cvtColor(target_rgb.reshape(1, 1, 3), cv2.COLOR_RGB2LAB)[0, 0]

    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    recolor_lab = lab.copy()
    recolor_lab[:, :, 1] = target_lab[1]
    recolor_lab[:, :, 2] = target_lab[2]

    recolored_rgb = cv2.cvtColor(np.clip(recolor_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    original = rgb.astype(np.float32)
    alpha = mask[:, :, None]
    blended = (recolored_rgb * alpha) + (original * (1.0 - alpha))
    return np.clip(blended, 0, 255).astype(np.uint8)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError("targetColor must be a 6-digit hex color like #FF0000.")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def safe_color_name(hex_color: str) -> str:
    return hex_color.strip().lstrip("#").lower() or "color"
