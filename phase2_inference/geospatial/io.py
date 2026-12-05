"""Geospatial I/O utilities for reading and exporting raster data."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple
import matplotlib.pyplot as plt
import numpy as np
import rasterio

BAND_NAMES_13 = [
    "B01_Coastal", "B02_Blue", "B03_Green", "B04_Red",
    "B05_VRE1", "B06_VRE2", "B07_VRE3", "B08_NIR",
    "B8A_NarrowNIR", "B09_WaterVapour", "B10_SWIRCirrus",
    "B11_SWIR1", "B12_SWIR2"
]
RGB_INDICES = [3, 2, 1]  # B04, B03, B02


def read_geotiff(path: Path | str) -> Tuple[np.ndarray, dict]:
    """Reads a GeoTIFF raster file and returns [C, H, W] array and profile."""
    p = Path(path).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"GeoTIFF file not found: {p}")

    with rasterio.open(p) as src:
        data = src.read()
        profile = src.profile.copy()

    return data, profile


def write_geotiff(
    path: Path | str,
    data: np.ndarray,
    profile: dict,
    band_names: Optional[List[str]] = None,
    nodata: Optional[float] = None,
    dtype: Optional[np.dtype] = None,
) -> Path:
    """Writes an array [C, H, W] to a georeferenced GeoTIFF preserving CRS and transform.

    Args:
        path: Output file destination path.
        data: Raster array [C, H, W].
        profile: Base profile containing CRS, transform, etc.
        band_names: Optional list of names to assign to bands.
        nodata: Optional NoData value.
        dtype: Optional override dtype (default uses data.dtype).

    Returns:
        Resolved output Path.
    """
    p = Path(path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)

    c, h, w = data.shape
    out_profile = profile.copy()
    target_dtype = dtype or data.dtype

    out_profile.update({
        "driver": "GTiff",
        "count": c,
        "height": h,
        "width": w,
        "dtype": target_dtype,
        "compress": "deflate",
        "nodata": nodata,
    })

    with rasterio.open(p, "w", **out_profile) as dst:
        dst.write(data.astype(target_dtype))
        if band_names and len(band_names) == c:
            for idx, bname in enumerate(band_names, start=1):
                dst.set_band_description(idx, bname)

    return p


def export_rgb_preview(
    path: Path | str,
    multiband_optical: np.ndarray,
    clip_max: float = 0.35,
    title: Optional[str] = None,
) -> Path:
    """Exports an RGB visual rendering (bands 4, 3, 2) as PNG.

    Args:
        multiband_optical: Array of shape [13, H, W] with reflectance in [0.0, 1.0].
        clip_max: Maximum reflectance display stretch (default 0.35 for TOA).
        title: Optional title at top of PNG.

    Returns:
        Path to saved PNG.
    """
    p = Path(path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)

    rgb = multiband_optical[RGB_INDICES, :, :]  # [3, H, W]
    rgb_t = np.transpose(rgb, (1, 2, 0))        # [H, W, 3]

    # Contrast stretch for visualization
    rgb_vis = np.clip(rgb_t / clip_max, 0.0, 1.0)

    fig, ax = plt.subplots(figsize=(6, 6), dpi=150)
    ax.imshow(rgb_vis)
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=12, pad=10)

    plt.tight_layout()
    plt.savefig(p, bbox_inches="tight", dpi=150)
    plt.close(fig)
    return p

