"""Phase 1 Research Data Pipeline: Manifest-driven AllClear Dataset & Preprocessing.

Enforces:
1. Strict manifest-only loading: only loads accepted ROIs explicitly listed in the manifest.
2. Zero filesystem globbing: never discovers training samples from unverified directories.
3. Strict quarantine: actively rejects historical test ROIs, engineering exclusions, and failed candidates.
4. Published AllClear benchmark normalizations (NeurIPS 2024):
   - Sentinel-2: clip(raw, 0.0, 10000.0) / 10000.0 -> [0.0, 1.0]
   - Sentinel-1 VV: (clip(raw_vv, -25.0, 0.0) + 25.0) / 25.0 -> [0.0, 1.0]
   - Sentinel-1 VH: (clip(raw_vh, -32.5, 0.0) + 32.5) / 32.5 -> [0.0, 1.0]
5. Mask definitions:
   - Target valid: (clouds_30 == 0) & (shadows_thres_30 == 0) & isfinite(target)
   - Input cloud: (clouds_30 > 0)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import rasterio
import torch
from torch.utils.data import DataLoader, Dataset

# Quarantine lists
HISTORICAL_EVALUATED_TEST_ROIS = {"roi767522", "roi204577", "roi342768"}
ENGINEERING_EXCLUDED_ROIS = {"roi83528"}
PREVIOUSLY_FAILED_ROIS = {"roi32050"}
MANDATORY_EXCLUSIONS = (
    HISTORICAL_EVALUATED_TEST_ROIS
    | ENGINEERING_EXCLUDED_ROIS
    | PREVIOUSLY_FAILED_ROIS
)

# Benchmark normalization boundaries
S2_MIN_RAW = 0.0
S2_MAX_RAW = 10_000.0
S2_SCALE = 10_000.0

SAR_VV_MIN_DB = -25.0
SAR_VV_MAX_DB = 0.0
SAR_VV_SCALE = 25.0

SAR_VH_MIN_DB = -32.5
SAR_VH_MAX_DB = 0.0
SAR_VH_SCALE = 32.5


def preprocess_s2(raw_s2: np.ndarray) -> Tuple[torch.Tensor, float, float]:
    """Applies published S2 preprocessing: clip(raw, 0, 10000) / 10000.0.

    Args:
        raw_s2: Array of shape [13, H, W], raw TOA reflectance.

    Returns:
        Tensor of shape [13, H, W] in [0.0, 1.0], fraction clipped low, fraction clipped high.
    """
    total = raw_s2.size
    low_clipped = float((raw_s2 < S2_MIN_RAW).sum()) / total if total > 0 else 0.0
    high_clipped = float((raw_s2 > S2_MAX_RAW).sum()) / total if total > 0 else 0.0

    clipped = np.clip(raw_s2, S2_MIN_RAW, S2_MAX_RAW)
    norm = torch.from_numpy(clipped / S2_SCALE).to(torch.float32)
    return norm, low_clipped, high_clipped


def preprocess_sar(raw_sar: np.ndarray) -> Tuple[torch.Tensor, Dict[str, float]]:
    """Applies independent polarization SAR preprocessing:
    - VV (idx 0): (clip(raw_vv, -25.0, 0.0) + 25.0) / 25.0
    - VH (idx 1): (clip(raw_vh, -32.5, 0.0) + 32.5) / 32.5

    Args:
        raw_sar: Array of shape [2, H, W], backscatter in decibels.

    Returns:
        Tensor of shape [2, H, W] in [0.0, 1.0], clipping fractions dictionary.
    """
    raw_vv = raw_sar[0:1]  # [1, H, W]
    raw_vh = raw_sar[1:2]  # [1, H, W]

    vv_total = raw_vv.size
    vh_total = raw_vh.size

    vv_low = float((raw_vv < SAR_VV_MIN_DB).sum()) / vv_total if vv_total > 0 else 0.0
    vv_high = float((raw_vv > SAR_VV_MAX_DB).sum()) / vv_total if vv_total > 0 else 0.0

    vh_low = float((raw_vh < SAR_VH_MIN_DB).sum()) / vh_total if vh_total > 0 else 0.0
    vh_high = float((raw_vh > SAR_VH_MAX_DB).sum()) / vh_total if vh_total > 0 else 0.0

    norm_vv = (np.clip(raw_vv, SAR_VV_MIN_DB, SAR_VV_MAX_DB) - SAR_VV_MIN_DB) / SAR_VV_SCALE
    norm_vh = (np.clip(raw_vh, SAR_VH_MIN_DB, SAR_VH_MAX_DB) - SAR_VH_MIN_DB) / SAR_VH_SCALE

    norm_sar = torch.from_numpy(np.concatenate([norm_vv, norm_vh], axis=0)).to(torch.float32)

    clip_stats = {
        "vv_clipped_low": vv_low,
        "vv_clipped_high": vv_high,
        "vh_clipped_low": vh_low,
        "vh_clipped_high": vh_high,
    }
    return norm_sar, clip_stats


class AllClearManifestDataset(Dataset):
    """Manifest-driven PyTorch Dataset for AllClear Sentinel-2 and Sentinel-1 triplets."""

    def __init__(
        self,
        manifest_path: Path | str,
        split: Optional[str] = None,
        project_root: Optional[Path | str] = None,
    ) -> None:
        super().__init__()
        self.manifest_path = Path(manifest_path).resolve()
        self.split = split.lower() if split else None

        if project_root is None:
            # Repo root is 3 levels up from phase1_research/data_pipeline/dataset.py
            self.project_root = Path(__file__).resolve().parents[2]
        else:
            self.project_root = Path(project_root).resolve()

        if not self.manifest_path.is_file():
            raise FileNotFoundError(f"Manifest not found: {self.manifest_path}")

        with self.manifest_path.open("r", encoding="utf-8") as f:
            manifest_data = json.load(f)

        raw_records = manifest_data.get("records", [])

        # Strict filtering & quarantine verification
        self.records: List[Dict[str, Any]] = []
        for r in raw_records:
            roi_id = r["roi_id"]
            if roi_id in MANDATORY_EXCLUSIONS:
                raise ValueError(f"Quarantined/excluded ROI {roi_id} found in manifest records!")

            # Split check if split requested
            if self.split:
                rec_split = r.get("split", "").lower()
                split_matches = (
                    rec_split == self.split
                    or (self.split in ("val", "primary_val", "primary_validation") and rec_split in ("val", "primary_validation"))
                    or (self.split in ("sec_val", "secondary_val", "secondary_validation") and rec_split in ("sec_val", "secondary_validation"))
                )
                if not split_matches:
                    continue

            self.records.append(r)

        # Resolve paths for all records
        self.resolved_samples: List[Dict[str, Any]] = []
        for rec in self.records:
            fps = rec.get("file_paths", {})
            resolved_fps = {}
            for role in ["input_s2_path", "sar_path", "target_s2_path", "input_mask_path", "target_mask_path"]:
                rel_or_abs = fps.get(role)
                if rel_or_abs is None:
                    raise KeyError(f"Missing '{role}' in manifest record for ROI {rec.get('roi_id')}")
                p = Path(rel_or_abs)
                if not p.is_absolute():
                    p = self.project_root / p
                if not p.is_file():
                    raise FileNotFoundError(f"Resolved file does not exist: {p}")
                resolved_fps[role] = p

            resolved_fps["candidate"] = {
                "input_s2_timestamp": rec.get("input_optical_timestamp", ""),
                "sar_timestamp": rec.get("sar_timestamp", ""),
                "target_s2_timestamp": rec.get("target_optical_timestamp", ""),
            }

            self.resolved_samples.append({
                "record": rec,
                "triplet": resolved_fps,
            })

    def __len__(self) -> int:
        return len(self.resolved_samples)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        item = self.resolved_samples[idx]
        rec = item["record"]
        paths = item["triplet"]
        roi_id = rec["roi_id"]

        with rasterio.open(paths["input_s2_path"]) as src:
            raw_cloudy = src.read().astype(np.float32)
        with rasterio.open(paths["sar_path"]) as src:
            raw_sar = src.read().astype(np.float32)
        with rasterio.open(paths["target_s2_path"]) as src:
            raw_target = src.read().astype(np.float32)
        with rasterio.open(paths["input_mask_path"]) as src:
            raw_in_mask = src.read().astype(np.float32)
        with rasterio.open(paths["target_mask_path"]) as src:
            raw_tar_mask = src.read().astype(np.float32)

        # Finitude check
        if not np.isfinite(raw_cloudy).all():
            raise ValueError(f"Non-finite values detected in raw cloudy S2 for {roi_id}")
        if not np.isfinite(raw_sar).all():
            raise ValueError(f"Non-finite values detected in raw SAR for {roi_id}")
        if not np.isfinite(raw_target).all():
            raise ValueError(f"Non-finite values detected in raw target S2 for {roi_id}")

        # Dimension check
        if raw_cloudy.shape != (13, 256, 256):
            raise ValueError(f"Invalid cloudy S2 shape {raw_cloudy.shape} for {roi_id}")
        if raw_sar.shape != (2, 256, 256):
            raise ValueError(f"Invalid SAR shape {raw_sar.shape} for {roi_id}")
        if raw_target.shape != (13, 256, 256):
            raise ValueError(f"Invalid target S2 shape {raw_target.shape} for {roi_id}")

        # Standardized Preprocessing
        norm_cloudy, cld_clip_low, cld_clip_high = preprocess_s2(raw_cloudy)
        norm_target, tar_clip_low, tar_clip_high = preprocess_s2(raw_target)
        norm_sar, sar_clip_stats = preprocess_sar(raw_sar)

        # Range assertions: [0.0, 1.0]
        if norm_cloudy.min() < 0.0 or norm_cloudy.max() > 1.0:
            raise ValueError(f"Normalized cloudy S2 out of bounds [0, 1] for {roi_id}")
        if norm_target.min() < 0.0 or norm_target.max() > 1.0:
            raise ValueError(f"Normalized target S2 out of bounds [0, 1] for {roi_id}")
        if norm_sar.min() < 0.0 or norm_sar.max() > 1.0:
            raise ValueError(f"Normalized SAR out of bounds [0, 1] for {roi_id}")

        # Target clear validity mask: (clouds_30 == 0) & (shadows_thres_30 == 0) & isfinite(target)
        tar_clear = (raw_tar_mask[1:2] == 0) & (raw_tar_mask[4:5] == 0)
        target_valid_mask = torch.from_numpy(tar_clear).to(torch.float32)

        # Input cloud mask: clouds_30 > 0
        input_cloud = raw_in_mask[1:2] > 0
        input_cloud_mask = torch.from_numpy(input_cloud).to(torch.float32)

        input_cloud_coverage = float(input_cloud_mask.mean().item())
        target_clear_fraction = float(target_valid_mask.mean().item())

        cand = paths["candidate"]
        return {
            "roi_id": roi_id,
            "split": rec.get("split", "unknown"),
            "season": rec.get("season", "unknown"),
            "coords": [rec.get("latitude", 0.0), rec.get("longitude", 0.0)],
            "cloudy": norm_cloudy,                  # [13, 256, 256] in [0, 1]
            "sar": norm_sar,                        # [2, 256, 256] in [0, 1] (VV=idx 0, VH=idx 1)
            "target": norm_target,                  # [13, 256, 256] in [0, 1]
            "target_valid_mask": target_valid_mask, # [1, 256, 256] binary float
            "input_cloud_mask": input_cloud_mask,   # [1, 256, 256] binary float
            "raw_cloudy": torch.from_numpy(raw_cloudy),
            "raw_sar": torch.from_numpy(raw_sar),
            "raw_target": torch.from_numpy(raw_target),
            "input_cloud_coverage": input_cloud_coverage,
            "target_clear_fraction": target_clear_fraction,
            "input_to_sar_gap_hours": float(rec.get("sar_input_gap_hours", 0.0)),
            "input_to_target_gap_days": float(rec.get("abs_target_input_gap_days", 0.0)),
            "temporal_gap_category": rec.get("temporal_gap_category", "unknown"),
            "input_s2_timestamp": cand.get("input_s2_timestamp", ""),
            "sar_timestamp": cand.get("sar_timestamp", ""),
            "target_s2_timestamp": cand.get("target_s2_timestamp", ""),
            "clipping_stats": {
                "cloudy_low": cld_clip_low,
                "cloudy_high": cld_clip_high,
                "target_low": tar_clip_low,
                "target_high": tar_clip_high,
                **sar_clip_stats,
            },
        }


def create_allclear_dataloader(
    manifest_path: Path | str,
    split: Optional[str] = None,
    batch_size: int = 4,
    shuffle: bool = False,
    num_workers: int = 0,
    seed: Optional[int] = 42,
    project_root: Optional[Path | str] = None,
) -> DataLoader:
    """Creates a PyTorch DataLoader for the AllClear manifest-only dataset."""
    dataset = AllClearManifestDataset(
        manifest_path=manifest_path,
        split=split,
        project_root=project_root,
    )

    generator = None
    if seed is not None:
        generator = torch.Generator()
        generator.manual_seed(seed)

    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        generator=generator,
        pin_memory=torch.cuda.is_available(),
    )

