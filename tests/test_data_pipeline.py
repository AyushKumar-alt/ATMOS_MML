"""Tests for Phase 1 Data Pipeline: manifests, dataset loader, and preprocessing."""

from pathlib import Path
import pytest
import torch
import numpy as np

from phase1_research.data_pipeline import (
    AllClearManifestDataset,
    create_allclear_dataloader,
    preprocess_s2,
    preprocess_sar,
    MANDATORY_EXCLUSIONS,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_manifest_existence_and_counts():
    """Verify that all four consolidated manifests exist and have exact expected ROI counts."""
    manifests = {
        "train": (REPO_ROOT / "phase1_research/manifests/train_manifest.json", 50),
        "primary_val": (REPO_ROOT / "phase1_research/manifests/primary_val_manifest.json", 10),
        "secondary_val": (REPO_ROOT / "phase1_research/manifests/secondary_val_manifest.json", 7),
        "test": (REPO_ROOT / "phase1_research/manifests/test_manifest.json", 15),
    }

    total_rois = 0
    all_rois = set()

    for name, (path, expected_count) in manifests.items():
        assert path.is_file(), f"Manifest {name} not found at {path}"
        ds = AllClearManifestDataset(manifest_path=path)
        assert len(ds) == expected_count, f"{name}: expected {expected_count}, got {len(ds)}"

        rois = [r["roi_id"] for r in ds.records]
        assert len(rois) == len(set(rois)), f"{name} contains duplicate ROIs"

        # Check quarantine exclusions
        quarantined = set(rois) & MANDATORY_EXCLUSIONS
        assert len(quarantined) == 0, f"{name} contains quarantined ROIs: {quarantined}"

        # Check disjointness
        assert len(all_rois & set(rois)) == 0, f"{name} overlaps with previous splits: {all_rois & set(rois)}"
        all_rois.update(rois)
        total_rois += len(ds)

    assert total_rois == 82, f"Total ROIs across 4 splits must be exactly 82, got {total_rois}"


def test_dataset_sample_contracts():
    """Verify tensor shapes, types, and value bounds on test split sample."""
    manifest_path = REPO_ROOT / "phase1_research/manifests/test_manifest.json"
    ds = AllClearManifestDataset(manifest_path=manifest_path)
    sample = ds[0]

    # Required keys
    required_keys = [
        "roi_id", "split", "cloudy", "sar", "target",
        "target_valid_mask", "input_cloud_mask", "coords"
    ]
    for k in required_keys:
        assert k in sample, f"Missing required key '{k}' in sample"

    # Shape contracts
    assert sample["cloudy"].shape == (13, 256, 256)
    assert sample["sar"].shape == (2, 256, 256)
    assert sample["target"].shape == (13, 256, 256)
    assert sample["target_valid_mask"].shape == (1, 256, 256)
    assert sample["input_cloud_mask"].shape == (1, 256, 256)

    # Range contracts: [0.0, 1.0]
    assert 0.0 <= sample["cloudy"].min().item()
    assert sample["cloudy"].max().item() <= 1.0
    assert 0.0 <= sample["sar"].min().item()
    assert sample["sar"].max().item() <= 1.0
    assert 0.0 <= sample["target"].min().item()
    assert sample["target"].max().item() <= 1.0

    # Binary mask contracts
    assert set(sample["target_valid_mask"].unique().tolist()).issubset({0.0, 1.0})
    assert set(sample["input_cloud_mask"].unique().tolist()).issubset({0.0, 1.0})


def test_optical_preprocessing():
    """Verify S2 clipping and normalization to [0.0, 1.0]."""
    raw = np.array([[-500.0, 0.0], [5000.0, 15000.0]], dtype=np.float32)
    raw = np.repeat(raw[np.newaxis, :, :], 13, axis=0)  # [13, 2, 2]

    norm, low_c, high_c = preprocess_s2(raw)
    assert isinstance(norm, torch.Tensor)
    assert norm.shape == (13, 2, 2)
    assert norm.min().item() >= 0.0
    assert norm.max().item() <= 1.0
    assert norm[0, 0, 0].item() == 0.0       # clipped from -500
    assert norm[0, 1, 0].item() == 0.5       # 5000 / 10000
    assert norm[0, 1, 1].item() == 1.0       # clipped from 15000
    assert low_c > 0.0
    assert high_c > 0.0


def test_sar_preprocessing():
    """Verify SAR independent VV and VH clipping and normalization."""
    # VV: min=-25, max=0; VH: min=-32.5, max=0
    raw_vv = np.array([[-30.0, -25.0], [-12.5, 5.0]], dtype=np.float32)
    raw_vh = np.array([[-40.0, -32.5], [-16.25, 5.0]], dtype=np.float32)
    raw_sar = np.stack([raw_vv, raw_vh], axis=0)  # [2, 2, 2]

    norm, stats = preprocess_sar(raw_sar)
    assert isinstance(norm, torch.Tensor)
    assert norm.shape == (2, 2, 2)
    assert norm[0, 0, 0].item() == 0.0       # VV clipped from -30
    assert norm[0, 0, 1].item() == 0.0       # VV exactly -25
    assert norm[0, 1, 0].item() == 0.5       # VV (-12.5 - (-25))/25 = 0.5
    assert norm[0, 1, 1].item() == 1.0       # VV clipped from 5
    assert norm[1, 0, 0].item() == 0.0       # VH clipped from -40
    assert norm[1, 1, 0].item() == 0.5       # VH (-16.25 - (-32.5))/32.5 = 0.5
    assert norm[1, 1, 1].item() == 1.0       # VH clipped from 5


def test_quarantine_enforcement(tmp_path):
    """Verify that attempting to load a quarantined ROI raises a ValueError."""
    fake_manifest = tmp_path / "fake_manifest.json"
    fake_data = {
        "dataset_name": "TestAllClear",
        "records": [
            {
                "roi_id": "roi767522",  # Quarantined test ROI
                "split": "train",
                "file_paths": {
                    "input_s2_path": "dummy.tif",
                    "sar_path": "dummy.tif",
                    "target_s2_path": "dummy.tif",
                    "input_mask_path": "dummy.tif",
                    "target_mask_path": "dummy.tif",
                }
            }
        ]
    }
    import json
    with open(fake_manifest, "w") as f:
        json.dump(fake_data, f)

    with pytest.raises(ValueError, match="Quarantined/excluded ROI"):
        AllClearManifestDataset(manifest_path=fake_manifest)

