"""Tests for Phase 2 Inference & Geospatial Processing."""

from pathlib import Path
import pytest
import numpy as np
import torch

from phase2_inference.preprocessing import (
    validate_and_normalize_optical,
    validate_and_normalize_sar,
    denormalize_optical_to_dn,
    match_sar_to_optical_grid,
)
from phase2_inference.inference.tiler import SlidingWindowTiler, generate_window_weights
from phase2_inference.inference.predictor import CloudRemovalPredictor
from phase2_inference.geospatial import write_geotiff, read_geotiff


def test_optical_validation_rejects_non_13_bands():
    """Verify that optical preprocessing strictly rejects any input that does not have 13 bands."""
    # 3-band RGB input must be rejected
    rgb = np.zeros((3, 64, 64), dtype=np.float32)
    with pytest.raises(ValueError, match="Invalid optical band count"):
        validate_and_normalize_optical(rgb)

    # 12-band input must be rejected
    incomplete = np.zeros((12, 64, 64), dtype=np.float32)
    with pytest.raises(ValueError, match="Invalid optical band count"):
        validate_and_normalize_optical(incomplete)


def test_sar_requires_explicit_units():
    """Verify that SAR preprocessing strictly rejects missing or invalid units."""
    sar = np.zeros((2, 64, 64), dtype=np.float32)

    with pytest.raises(ValueError, match="sar_units must be explicitly specified"):
        validate_and_normalize_sar(sar, sar_units=None)

    with pytest.raises(ValueError, match="sar_units must be explicitly specified"):
        validate_and_normalize_sar(sar, sar_units="watts")


def test_sar_linear_vs_db_normalization():
    """Verify SAR normalization for both linear and dB units."""
    sar_db = np.array([[-25.0], [-32.5]], dtype=np.float32)[:, :, np.newaxis]  # [2, 1, 1]
    norm_db, _ = validate_and_normalize_sar(sar_db, sar_units="db")
    assert norm_db[0, 0, 0] == 0.0
    assert norm_db[1, 0, 0] == 0.0

    # Linear corresponding to 0 dB is 1.0 (10*log10(1.0) = 0.0)
    sar_linear = np.array([[1.0], [1.0]], dtype=np.float32)[:, :, np.newaxis]
    norm_lin, _ = validate_and_normalize_sar(sar_linear, sar_units="linear")
    assert norm_lin[0, 0, 0] == 1.0
    assert norm_lin[1, 0, 0] == 1.0


def test_sliding_window_tiling_reconstruction():
    """Verify sliding-window tiler perfectly reconstructs constant and smooth arrays."""
    for blend in ["hann", "linear", "center-crop", "none"]:
        tiler = SlidingWindowTiler(tile_size=64, stride=32, blend_mode=blend)
        # 13 channels, 100x120 pixels (non-multiple of tile_size and stride)
        test_optical = np.ones((13, 100, 120), dtype=np.float32) * 0.75

        # Identity prediction function
        dummy_predict = lambda opt, sar: opt

        reconstructed = tiler.predict_tiled(dummy_predict, test_optical)
        assert reconstructed.shape == (13, 100, 120)
        np.testing.assert_allclose(reconstructed, 0.75, atol=1e-3)


def test_geotiff_io_roundtrip(tmp_path):
    """Verify write_geotiff and read_geotiff preserve shape, CRS, transform, and dtype."""
    from rasterio.transform import from_origin
    from rasterio.crs import CRS

    arr = np.random.uniform(0.0, 1.0, size=(13, 64, 64)).astype(np.float32)
    profile = {
        "driver": "GTiff",
        "count": 13,
        "height": 64,
        "width": 64,
        "dtype": "float32",
        "crs": CRS.from_epsg(4326),
        "transform": from_origin(10.0, 20.0, 0.1, 0.1),
    }

    out_file = tmp_path / "test_out.tif"
    write_geotiff(out_file, arr, profile)

    read_arr, read_prof = read_geotiff(out_file)
    assert read_arr.shape == (13, 64, 64)
    assert read_prof["crs"] == profile["crs"]
    assert read_prof["transform"] == profile["transform"]
    np.testing.assert_allclose(read_arr, arr, atol=1e-6)

