"""Optical imagery preprocessing and validation for ATMOS inference."""

from __future__ import annotations

from typing import Tuple
import numpy as np
import torch

S2_BAND_COUNT = 13
S2_MIN_RAW = 0.0
S2_MAX_RAW = 10_000.0
S2_SCALE = 10_000.0

BAND_NAMES_13 = [
    "B01_Coastal", "B02_Blue", "B03_Green", "B04_Red",
    "B05_VRE1", "B06_VRE2", "B07_VRE3", "B08_NIR",
    "B8A_NarrowNIR", "B09_WaterVapour", "B10_SWIRCirrus",
    "B11_SWIR1", "B12_SWIR2"
]


def validate_and_normalize_optical(
    raw_s2: np.ndarray,
    nodata_value: float | None = None,
) -> Tuple[np.ndarray, dict]:
    """Validates raw Sentinel-2 array and normalizes to [0.0, 1.0].

    Args:
        raw_s2: Array of shape [13, H, W] in raw TOA reflectance units (0-10000 DN).
        nodata_value: Optional nodata value to replace with 0.0 before inference.

    Returns:
        norm_s2: Array of shape [13, H, W], dtype float32, in range [0.0, 1.0].
        stats: Dictionary of clipping and validation statistics.
    """
    if raw_s2.ndim != 3:
        raise ValueError(f"Optical input must be a 3D array [C, H, W], got shape {raw_s2.shape}.")

    c, h, w = raw_s2.shape
    if c != S2_BAND_COUNT:
        raise ValueError(
            f"Invalid optical band count: expected exactly {S2_BAND_COUNT} Sentinel-2 bands, got {c}. "
            "ATMOS requires all 13 Sentinel-2 L1C spectral bands. "
            "Synthesizing missing multispectral bands from RGB is strictly prohibited."
        )

    # Handle NoData if present
    data = raw_s2.astype(np.float32).copy()
    if nodata_value is not None:
        nodata_mask = (data == nodata_value) | np.isnan(data)
        data[nodata_mask] = 0.0
    else:
        if not np.isfinite(data).all():
            raise ValueError("Optical raster contains non-finite values (NaN / Inf).")

    total_pixels = data.size
    low_clipped = float((data < S2_MIN_RAW).sum()) / total_pixels
    high_clipped = float((data > S2_MAX_RAW).sum()) / total_pixels

    clipped = np.clip(data, S2_MIN_RAW, S2_MAX_RAW)
    normalized = (clipped / S2_SCALE).astype(np.float32)

    stats = {
        "band_count": c,
        "height": h,
        "width": w,
        "fraction_clipped_low": low_clipped,
        "fraction_clipped_high": high_clipped,
        "min_val": float(normalized.min()),
        "max_val": float(normalized.max()),
    }
    return normalized, stats


def denormalize_optical_to_dn(norm_s2: np.ndarray) -> np.ndarray:
    """Converts normalized optical reflectance [0.0, 1.0] back to Sentinel-2 DN [0, 10000]."""
    clipped = np.clip(norm_s2, 0.0, 1.0)
    dn = np.round(clipped * S2_SCALE).astype(np.uint16)
    return dn

