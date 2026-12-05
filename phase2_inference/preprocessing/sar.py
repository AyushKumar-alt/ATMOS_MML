"""SAR imagery preprocessing and validation for ATMOS inference."""

from __future__ import annotations

from typing import Tuple
import numpy as np

SAR_BAND_COUNT = 2
SAR_VV_MIN_DB = -25.0
SAR_VV_MAX_DB = 0.0
SAR_VV_SCALE = 25.0

SAR_VH_MIN_DB = -32.5
SAR_VH_MAX_DB = 0.0
SAR_VH_SCALE = 32.5


def validate_and_normalize_sar(
    raw_sar: np.ndarray,
    sar_units: str,
    nodata_value: float | None = None,
) -> Tuple[np.ndarray, dict]:
    """Validates raw Sentinel-1 SAR array and normalizes to [0.0, 1.0].

    Args:
        raw_sar: Array of shape [2, H, W] representing [VV, VH] backscatter.
        sar_units: Explicit unit format: must be 'linear' or 'db'.
        nodata_value: Optional nodata value to replace before normalization.

    Returns:
        norm_sar: Array of shape [2, H, W], dtype float32, in range [0.0, 1.0].
        stats: Dictionary of conversion and clipping statistics.
    """
    if sar_units is None or sar_units.lower() not in ("linear", "db"):
        raise ValueError(
            f"Invalid sar_units '{sar_units}'. sar_units must be explicitly specified as 'linear' or 'db'. "
            "Silently guessing or assuming SAR radiometric units is scientifically prohibited."
        )

    units = sar_units.lower()

    if raw_sar.ndim != 3:
        raise ValueError(f"SAR input must be a 3D array [2, H, W], got shape {raw_sar.shape}.")

    c, h, w = raw_sar.shape
    if c != SAR_BAND_COUNT:
        raise ValueError(
            f"Invalid SAR band count: expected exactly {SAR_BAND_COUNT} bands [VV, VH], got {c}."
        )

    data = raw_sar.astype(np.float32).copy()

    # Handle NoData if specified
    if nodata_value is not None:
        nodata_mask = (data == nodata_value) | np.isnan(data)
        fill_val = 1e-5 if units == "linear" else -50.0
        data[nodata_mask] = fill_val
    else:
        if not np.isfinite(data).all():
            raise ValueError("SAR raster contains non-finite values (NaN / Inf).")

    # Unit conversion if linear backscatter: dB = 10 * log10(max(sigma0, 1e-7))
    if units == "linear":
        data = 10.0 * np.log10(np.maximum(data, 1e-7))

    raw_vv = data[0:1]  # [1, H, W]
    raw_vh = data[1:2]  # [1, H, W]

    vv_total = raw_vv.size
    vh_total = raw_vh.size

    vv_low = float((raw_vv < SAR_VV_MIN_DB).sum()) / vv_total if vv_total > 0 else 0.0
    vv_high = float((raw_vv > SAR_VV_MAX_DB).sum()) / vv_total if vv_total > 0 else 0.0

    vh_low = float((raw_vh < SAR_VH_MIN_DB).sum()) / vh_total if vh_total > 0 else 0.0
    vh_high = float((raw_vh > SAR_VH_MAX_DB).sum()) / vh_total if vh_total > 0 else 0.0

    norm_vv = (np.clip(raw_vv, SAR_VV_MIN_DB, SAR_VV_MAX_DB) - SAR_VV_MIN_DB) / SAR_VV_SCALE
    norm_vh = (np.clip(raw_vh, SAR_VH_MIN_DB, SAR_VH_MAX_DB) - SAR_VH_MIN_DB) / SAR_VH_SCALE

    norm_sar = np.concatenate([norm_vv, norm_vh], axis=0).astype(np.float32)

    stats = {
        "band_count": c,
        "height": h,
        "width": w,
        "input_units": units,
        "vv_clipped_low": vv_low,
        "vv_clipped_high": vv_high,
        "vh_clipped_low": vh_low,
        "vh_clipped_high": vh_high,
        "norm_vv_min": float(norm_vv.min()),
        "norm_vv_max": float(norm_vv.max()),
        "norm_vh_min": float(norm_vh.min()),
        "norm_vh_max": float(norm_vh.max()),
    }
    return norm_sar, stats

