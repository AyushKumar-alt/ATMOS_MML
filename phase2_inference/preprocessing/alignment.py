"""Spatial alignment and reprojection between SAR and Optical rasters."""

from __future__ import annotations

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject


def match_sar_to_optical_grid(
    sar_data: np.ndarray,
    sar_profile: dict,
    optical_profile: dict,
    resampling_method: Resampling = Resampling.bilinear,
) -> Tuple[np.ndarray, dict]:
    """Reprojects and resamples SAR raster to match Optical raster grid exactly.

    If CRS, transform, and dimensions already match, returns the original SAR array.

    Args:
        sar_data: Array of shape [C, H_sar, W_sar]
        sar_profile: Rasterio profile of SAR image
        optical_profile: Rasterio profile of Sentinel-2 optical reference image
        resampling_method: Rasterio Resampling enum (default: bilinear)

    Returns:
        aligned_sar: Array of shape [C, H_opt, W_opt] matching optical dimensions
        aligned_profile: Updated profile for aligned SAR
    """
    opt_crs = optical_profile["crs"]
    opt_transform = optical_profile["transform"]
    opt_height = optical_profile["height"]
    opt_width = optical_profile["width"]

    sar_crs = sar_profile["crs"]
    sar_transform = sar_profile["transform"]
    sar_height = sar_profile["height"]
    sar_width = sar_profile["width"]

    # Check if alignment is already exact
    if (
        opt_crs == sar_crs
        and opt_transform == sar_transform
        and opt_height == sar_height
        and opt_width == sar_width
    ):
        return sar_data, sar_profile.copy()

    c = sar_data.shape[0]
    aligned_sar = np.zeros((c, opt_height, opt_width), dtype=np.float32)

    for band_idx in range(c):
        reproject(
            source=sar_data[band_idx],
            destination=aligned_sar[band_idx],
            src_transform=sar_transform,
            src_crs=sar_crs,
            dst_transform=opt_transform,
            dst_crs=opt_crs,
            resampling=resampling_method,
        )

    aligned_profile = sar_profile.copy()
    aligned_profile.update({
        "crs": opt_crs,
        "transform": opt_transform,
        "height": opt_height,
        "width": opt_width,
    })

    return aligned_sar, aligned_profile

