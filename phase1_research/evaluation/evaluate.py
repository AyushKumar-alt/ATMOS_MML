"""Phase 14G Standalone Evaluation Pipeline.

Provides dedicated, reproducible, strictly read-only evaluation for:
- E1: Optical-Only U-Net (13 in -> 13 out)
- E2: Multimodal SAR-Optical Fusion U-Net (15 in -> 13 out)

Operates strictly on frozen checkpoints, computes per-ROI metrics, retains ROI identities,
computes paired statistical tests, macro & pooled aggregates, and exports visual comparisons.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib
matplotlib.use("Agg")  # Headless visualization backend
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from phase1_research.models import MultimodalFusionUNet, OpticalOnlyUNet, count_parameters
from phase1_research.training.config import compute_file_sha256
from phase1_research.data_pipeline import AllClearManifestDataset, MANDATORY_EXCLUSIONS
from phase1_research.training.engine import forward_model
from phase1_research.training.loss import compute_target_clear_l1
from phase1_research.training.metrics import compute_masked_psnr, compute_masked_ssim
from phase1_research.training.train import load_checkpoint

RGB_INDICES = [3, 2, 1]  # B04 (Red), B03 (Green), B02 (Blue)


# ==============================================================================
# 1. Checkpoint & Manifest Safety Helpers
# ==============================================================================

def verify_output_dir_safety(output_dir: Path | str, project_root: Path) -> Path:
    """Ensures output directory is not within checkpoints/ or logs/ to prevent data loss."""
    out_p = Path(output_dir).resolve()
    forbidden_dirs = [
        (project_root / "checkpoints").resolve(),
        (project_root / "logs").resolve(),
    ]
    for f_dir in forbidden_dirs:
        if out_p == f_dir or f_dir in out_p.parents:
            raise ValueError(
                f"Safety violation: Output directory '{out_p}' is inside forbidden directory '{f_dir}'. "
                "Evaluation outputs must never overwrite checkpoints or training logs."
            )
    out_p.mkdir(parents=True, exist_ok=True)
    return out_p


def load_evaluation_model(
    checkpoint_path: Path | str,
    model_type: str,
    expected_seed: int = 42,
    device: Optional[torch.device] = None,
) -> Tuple[nn.Module, Dict[str, Any], str]:
    """Loads and validates a frozen model checkpoint strictly for evaluation."""
    ckpt_p = Path(checkpoint_path).resolve()
    if not ckpt_p.is_file():
        raise FileNotFoundError(f"Checkpoint file not found: {ckpt_p}")

    ckpt_sha256 = compute_file_sha256(ckpt_p)

    if model_type == "E1":
        model = OpticalOnlyUNet(in_channels=13, out_channels=13)
    elif model_type == "E2":
        model = MultimodalFusionUNet(sar_channels=2, optical_channels=13, out_channels=13)
    else:
        raise ValueError(f"Unknown model_type '{model_type}'. Expected 'E1' or 'E2'.")

    # Load checkpoint with strict compatibility checks
    dev = device or torch.device("cpu")
    epoch, best_loss, history, raw_ckpt = load_checkpoint(
        checkpoint_path=ckpt_p,
        model=model,
        optimizer=None,
        expected_model_type=model_type,
        expected_seed=expected_seed,
        device=dev,
    )

    model.to(dev)
    model.eval()

    total_params = sum(p.numel() for p in model.parameters())

    # Disable gradient tracking on all parameters
    for p in model.parameters():
        p.requires_grad = False

    metadata = {
        "checkpoint_path": str(ckpt_p),
        "checkpoint_sha256": ckpt_sha256,
        "model_type": model_type,
        "epoch": epoch,
        "best_val_loss": best_loss,
        "seed": raw_ckpt.get("seed", expected_seed),
        "parameter_count": total_params,
        "early_stopping": raw_ckpt.get("early_stopping", {}),
    }

    return model, metadata, ckpt_sha256


def validate_evaluation_manifest(
    manifest_path: Path | str,
    split: str,
    project_root: Path,
) -> Dict[str, Any]:
    """Validates manifest integrity, record uniqueness, split consistency, and exclusions."""
    man_p = Path(manifest_path).resolve()
    if not man_p.is_file():
        raise FileNotFoundError(f"Manifest file not found: {man_p}")

    manifest_sha256 = compute_file_sha256(man_p)
    with man_p.open("r", encoding="utf-8") as f:
        data = json.load(f)

    records = data.get("records", [])
    if not records:
        raise ValueError(f"Manifest '{man_p}' contains zero records.")

    # Check unique ROI IDs
    roi_ids = [r["roi_id"] for r in records]
    if len(set(roi_ids)) != len(roi_ids):
        raise ValueError(f"Manifest '{man_p}' contains duplicate ROI IDs.")

    # Check quarantine exclusions
    quarantined = set(roi_ids) & MANDATORY_EXCLUSIONS
    if quarantined:
        raise ValueError(f"Quarantine violation: Manifest contains excluded ROIs: {quarantined}")

    # Check split consistency
    manifest_splits = {r.get("split") for r in records}
    expected_split = split.lower()
    if expected_split not in manifest_splits:
        raise ValueError(
            f"Split mismatch: Requested split '{expected_split}' not found in manifest splits {manifest_splits}."
        )

    # For test split: ensure complete disjointness from train and primary val cohorts
    if expected_split == "test":
        train_p = project_root / "phase1_research" / "manifests" / "train_manifest.json"
        prim_val_p = project_root / "phase1_research" / "manifests" / "primary_val_manifest.json"
        sec_val_p = project_root / "phase1_research" / "manifests" / "secondary_val_manifest.json"

        for p_chk, name in [(train_p, "train"), (prim_val_p, "primary val"), (sec_val_p, "secondary val")]:
            if p_chk.is_file():
                with p_chk.open("r", encoding="utf-8") as f:
                    chk_rois = {r["roi_id"] for r in json.load(f).get("records", [])}
                overlap = set(roi_ids) & chk_rois
                if overlap:
                    raise RuntimeError(f"CRITICAL TEST ISOLATION BREACH: Test manifest overlaps with {name}: {overlap}")

    return {
        "manifest_path": str(man_p),
        "manifest_sha256": manifest_sha256,
        "split": expected_split,
        "roi_count": len(records),
        "roi_ids": roi_ids,
    }


# ==============================================================================
# 2. Metric Computation & Statistical Helpers
# ==============================================================================

def compute_roi_metrics(
    pred: torch.Tensor,
    target: torch.Tensor,
    valid_mask: torch.Tensor,
    data_range: float = 1.0,
) -> Dict[str, float]:
    """Computes masked L1, MSE, PSNR, SSIM, and RGB sub-metrics for a single ROI.

    Args:
        pred: [1, 13, H, W]
        target: [1, 13, H, W]
        valid_mask: [1, 1, H, W]
    """
    valid_mask_bool = valid_mask > 0.5
    valid_pixel_count = int(valid_mask_bool.sum().item())
    total_pixels = pred.shape[2] * pred.shape[3]
    valid_pixel_fraction = float(valid_pixel_count) / float(total_pixels)

    if valid_pixel_count == 0:
        return {
            "valid_pixel_count": 0,
            "valid_pixel_fraction": 0.0,
            "masked_l1": float("nan"),
            "masked_mse": float("nan"),
            "masked_psnr": float("nan"),
            "masked_ssim": float("nan"),
            "rgb_psnr": float("nan"),
            "rgb_ssim": float("nan"),
        }

    # 1. Masked L1
    masked_l1 = float(compute_target_clear_l1(pred, target, valid_mask, reduction="mean").item())

    # 2. Masked MSE
    mask_expanded = valid_mask_bool.expand_as(target)
    diff = pred[mask_expanded] - target[mask_expanded]
    masked_mse = float(torch.mean(diff ** 2).item())

    # 3. Masked PSNR (all 13 bands)
    masked_psnr = float(compute_masked_psnr(pred, target, valid_mask, data_range=data_range))

    # 4. Masked SSIM (all 13 bands via Kornia)
    masked_ssim = float(compute_masked_ssim(pred, target, valid_mask, data_range=data_range, window_size=11))

    # 5. RGB sub-metrics (Bands B04, B03, B02)
    pred_rgb = pred[:, RGB_INDICES, :, :]
    target_rgb = target[:, RGB_INDICES, :, :]
    rgb_psnr = float(compute_masked_psnr(pred_rgb, target_rgb, valid_mask, data_range=data_range))
    rgb_ssim = float(compute_masked_ssim(pred_rgb, target_rgb, valid_mask, data_range=data_range, window_size=11))

    return {
        "valid_pixel_count": valid_pixel_count,
        "valid_pixel_fraction": valid_pixel_fraction,
        "masked_l1": masked_l1,
        "masked_mse": masked_mse,
        "masked_psnr": masked_psnr,
        "masked_ssim": masked_ssim,
        "rgb_psnr": rgb_psnr,
        "rgb_ssim": rgb_ssim,
    }


def compute_macro_statistics(values: List[float]) -> Dict[str, float]:
    """Computes standard macro summary statistics over valid observations."""
    clean = [v for v in values if v is not None and not math.isnan(v) and not math.isinf(v)]
    if not clean:
        return {
            "mean": float("nan"), "std": float("nan"), "median": float("nan"),
            "iqr": float("nan"), "min": float("nan"), "max": float("nan"), "count": 0
        }
    arr = np.asarray(clean, dtype=np.float64)
    q25, q75 = np.percentile(arr, [25, 75])
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0,
        "median": float(np.median(arr)),
        "iqr": float(q75 - q25),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "count": len(clean),
    }


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for regularized incomplete beta function (Lentz's method)."""
    MAXIT = 200
    EPS = 3.0e-15
    FPMIN = 1.0e-30
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        del_h = d * c
        h *= del_h
        if abs(del_h - 1.0) < EPS:
            break
    return h


def _ibeta(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(math.log(x) * a + math.log(1.0 - x) * b - lbeta)
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    else:
        return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def student_t_two_tailed_p(t_val: float, df: int) -> float:
    """Exact two-tailed p-value for Student's t-distribution with df degrees of freedom."""
    if abs(t_val) < 1e-15 or df < 1:
        return 1.0
    x = float(df) / (float(df) + t_val * t_val)
    return float(_ibeta(float(df) / 2.0, 0.5, x))


def compute_paired_statistics(
    e1_vals: List[float],
    e2_vals: List[float],
) -> Dict[str, Any]:
    """Computes paired statistical comparison (E2 - E1) including Wilcoxon signed-rank and exact Student's t-test."""
    pairs = [
        (v1, v2) for v1, v2 in zip(e1_vals, e2_vals)
        if v1 is not None and v2 is not None and not math.isnan(v1) and not math.isnan(v2)
    ]
    if not pairs:
        return {
            "mean_paired_difference": float("nan"),
            "median_paired_difference": float("nan"),
            "std_paired_difference": float("nan"),
            "ci_95_lower": float("nan"),
            "ci_95_upper": float("nan"),
            "wilcoxon_stat": None,
            "wilcoxon_p_value": None,
            "paired_t_stat": None,
            "paired_t_p_value": None,
            "n_pairs": 0,
        }

    diffs = np.array([v2 - v1 for v1, v2 in pairs], dtype=np.float64)
    n = len(diffs)
    mean_diff = float(np.mean(diffs))
    median_diff = float(np.median(diffs))
    std_diff = float(np.std(diffs, ddof=1)) if n > 1 else 0.0

    # 95% Confidence Interval using normal / t approximation
    se = std_diff / math.sqrt(n) if n > 0 else 0.0
    # For n >= 5, t critical ~ 2.0 - 2.5
    t_crit = 1.96 if n > 30 else 2.262 if n == 10 else 2.447 if n == 7 else 2.145 if n == 15 else 2.0
    ci_lower = mean_diff - t_crit * se
    ci_upper = mean_diff + t_crit * se

    # Paired t-test (exact Student's t distribution with df = n - 1)
    if se > 1e-12 and n > 1:
        t_stat = mean_diff / se
        df = n - 1
        p_t = student_t_two_tailed_p(abs(t_stat), df)
    else:
        t_stat = 0.0
        p_t = 1.0

    # Exact Wilcoxon signed-rank test (handles small sample sizes without scipy)
    nonzero = diffs[diffs != 0]
    n_nz = len(nonzero)
    if n_nz == 0:
        w_stat, p_wilcoxon = 0.0, 1.0
    else:
        abs_d = np.abs(nonzero)
        order = np.argsort(abs_d)
        ranks = np.empty(n_nz, dtype=np.float64)
        i = 0
        while i < n_nz:
            j = i
            while j < n_nz - 1 and abs_d[order[j]] == abs_d[order[j + 1]]:
                j += 1
            avg_rank = (i + 1 + j + 1) / 2.0
            for k in range(i, j + 1):
                ranks[order[k]] = avg_rank
            i = j + 1

        pos_ranks = float(np.sum(ranks[nonzero > 0]))
        neg_ranks = float(np.sum(ranks[nonzero < 0]))
        w_stat = min(pos_ranks, neg_ranks)

        if n_nz <= 20:
            import itertools
            possible_sums = []
            for signs in itertools.product([-1, 1], repeat=n_nz):
                s = sum(r for r, sign in zip(ranks, signs) if sign > 0)
                possible_sums.append(s)
            count = sum(1 for s in possible_sums if min(s, sum(ranks) - s) <= w_stat)
            p_wilcoxon = float(count / len(possible_sums))
        else:
            mean_w = n_nz * (n_nz + 1) / 4.0
            var_w = n_nz * (n_nz + 1) * (2 * n_nz + 1) / 24.0
            z = (w_stat - mean_w + 0.5) / math.sqrt(var_w)
            p_wilcoxon = float(2.0 * 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))

    return {
        "mean_paired_difference": mean_diff,
        "median_paired_difference": median_diff,
        "std_paired_difference": std_diff,
        "ci_95_lower": float(ci_lower),
        "ci_95_upper": float(ci_upper),
        "wilcoxon_stat": float(w_stat),
        "wilcoxon_p_value": float(min(1.0, p_wilcoxon)),
        "paired_t_stat": float(t_stat),
        "paired_t_p_value": float(min(1.0, p_t)),
        "n_pairs": n,
        "n_nonzero_pairs": n_nz,
    }


# ==============================================================================
# 3. Visualization Generator
# ==============================================================================

def to_rgb_display(tensor_c_h_w: np.ndarray, clip_max: float = 0.35) -> np.ndarray:
    """Extracts S2 RGB (B04, B03, B02) and normalizes for standard visual presentation."""
    rgb = tensor_c_h_w[RGB_INDICES, :, :].transpose(1, 2, 0)
    return np.clip(rgb / clip_max, 0.0, 1.0)


def generate_roi_visualization(
    roi_id: str,
    cloudy_s2: np.ndarray,
    sar: np.ndarray,
    target_s2: np.ndarray,
    pred_e1: np.ndarray,
    pred_e2: np.ndarray,
    valid_mask: np.ndarray,
    metrics_e1: Dict[str, float],
    metrics_e2: Dict[str, float],
    output_path: Path,
) -> Path:
    """Generates an 8-panel comparison figure for a single ROI.

    Panels:
    1. Cloudy Optical RGB Input
    2. SAR Backscatter (VV & VH Composite)
    3. Clear Target Optical RGB
    4. Target Clear Validity Mask
    5. E1 Reconstruction (Optical-Only)
    6. E2 Reconstruction (SAR-Optical Fusion)
    7. E1 Absolute Error Map
    8. E2 Absolute Error Map
    """
    fig, axes = plt.subplots(2, 4, figsize=(20, 10))
    fig.suptitle(
        f"Phase 14G Reconstruction Comparison: ROI {roi_id}\n"
        f"E1: L1={metrics_e1['masked_l1']:.4f}, PSNR={metrics_e1['masked_psnr']:.2f} dB, SSIM={metrics_e1['masked_ssim']:.4f} | "
        f"E2: L1={metrics_e2['masked_l1']:.4f}, PSNR={metrics_e2['masked_psnr']:.2f} dB, SSIM={metrics_e2['masked_ssim']:.4f}",
        fontsize=14,
        fontweight="bold",
    )

    # 1. Cloudy Optical RGB
    cld_rgb = to_rgb_display(cloudy_s2)
    axes[0, 0].imshow(cld_rgb)
    axes[0, 0].set_title("1. Cloudy Optical S2 (RGB)")
    axes[0, 0].axis("off")

    # 2. SAR Backscatter
    # VV (ch 0) in red/green, VH (ch 1) in blue
    vv = np.clip(sar[0], 0.0, 1.0)
    vh = np.clip(sar[1], 0.0, 1.0)
    ratio = np.clip(vv - vh, 0.0, 1.0)
    sar_rgb = np.stack([vv, vh, ratio], axis=-1)
    axes[0, 1].imshow(sar_rgb)
    axes[0, 1].set_title("2. SAR S1 (R:VV, G:VH, B:Ratio)")
    axes[0, 1].axis("off")

    # 3. Clear Target Optical RGB
    tar_rgb = to_rgb_display(target_s2)
    axes[0, 2].imshow(tar_rgb)
    axes[0, 2].set_title("3. Clear Target S2 (RGB)")
    axes[0, 2].axis("off")

    # 4. Target Valid Mask
    mask_2d = valid_mask[0]
    axes[0, 3].imshow(mask_2d, cmap="gray", vmin=0, vmax=1)
    valid_pct = float(mask_2d.mean()) * 100.0
    axes[0, 3].set_title(f"4. Target Clear Mask ({valid_pct:.1f}% valid)")
    axes[0, 3].axis("off")

    # 5. E1 Reconstruction
    e1_rgb = to_rgb_display(pred_e1)
    axes[1, 0].imshow(e1_rgb)
    axes[1, 0].set_title(f"5. E1 Optical-Only Pred\nPSNR: {metrics_e1['masked_psnr']:.2f} dB")
    axes[1, 0].axis("off")

    # 6. E2 Reconstruction
    e2_rgb = to_rgb_display(pred_e2)
    axes[1, 1].imshow(e2_rgb)
    axes[1, 1].set_title(f"6. E2 Multimodal Pred\nPSNR: {metrics_e2['masked_psnr']:.2f} dB")
    axes[1, 1].axis("off")

    # 7. E1 Absolute Error Map (RGB mean error masked)
    err_e1 = np.abs(pred_e1[RGB_INDICES] - target_s2[RGB_INDICES]).mean(axis=0) * mask_2d
    im_e1 = axes[1, 2].imshow(err_e1, cmap="hot", vmin=0.0, vmax=0.25)
    axes[1, 2].set_title(f"7. E1 RGB Absolute Error\nL1: {metrics_e1['masked_l1']:.4f}")
    axes[1, 2].axis("off")
    fig.colorbar(im_e1, ax=axes[1, 2], fraction=0.046, pad=0.04)

    # 8. E2 Absolute Error Map (RGB mean error masked)
    err_e2 = np.abs(pred_e2[RGB_INDICES] - target_s2[RGB_INDICES]).mean(axis=0) * mask_2d
    im_e2 = axes[1, 3].imshow(err_e2, cmap="hot", vmin=0.0, vmax=0.25)
    axes[1, 3].set_title(f"8. E2 RGB Absolute Error\nL1: {metrics_e2['masked_l1']:.4f}")
    axes[1, 3].axis("off")
    fig.colorbar(im_e2, ax=axes[1, 3], fraction=0.046, pad=0.04)

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path


# ==============================================================================
# 4. Standalone Evaluator Execution Engine
# ==============================================================================

def run_evaluation(
    checkpoint_e1_path: Path | str,
    checkpoint_e2_path: Path | str,
    manifest_path: Path | str,
    split: str,
    output_dir: Path | str,
    save_visualizations: bool = False,
    device_str: Optional[str] = None,
    project_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Executes full paired evaluation of E1 and E2 across an authoritative manifest."""
    root = project_root or Path(__file__).resolve().parents[3]
    eval_start_time = time.perf_counter()

    # 1. Output directory safety verification
    out_dir = verify_output_dir_safety(output_dir, root)
    vis_dir = out_dir / "visualizations"
    if save_visualizations:
        vis_dir.mkdir(parents=True, exist_ok=True)

    # 2. Manifest validation
    manifest_meta = validate_evaluation_manifest(manifest_path, split, root)

    # 3. Device resolution
    if device_str:
        device = torch.device(device_str)
    else:
        device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

    print(f"\n[Phase 14 Evaluation] Split: {split.upper()} | Manifest: {manifest_meta['manifest_path']}")
    print(f"[Phase 14 Evaluation] Device: {device} ({torch.cuda.get_device_name(device) if device.type == 'cuda' else 'CPU'})")

    # 4. Checkpoint Loading
    print(f"[Phase 14 Evaluation] Loading E1 Checkpoint: {checkpoint_e1_path}")
    model_e1, meta_e1, e1_sha256 = load_evaluation_model(checkpoint_e1_path, model_type="E1", device=device)

    print(f"[Phase 14 Evaluation] Loading E2 Checkpoint: {checkpoint_e2_path}")
    model_e2, meta_e2, e2_sha256 = load_evaluation_model(checkpoint_e2_path, model_type="E2", device=device)

    # 5. Dataset Loader Construction (batch_size=1 strictly enforced for per-ROI evaluation)
    dataset = AllClearManifestDataset(
        manifest_path=manifest_path,
        split=split,
        project_root=root,
    )
    dataloader = DataLoader(
        dataset,
        batch_size=1,
        shuffle=False,
        num_workers=0,
        pin_memory=(device.type == "cuda"),
    )

    print(f"[Phase 14 Evaluation] Cohort ready: {len(dataset)} ROIs to evaluate.")

    per_roi_rows: List[Dict[str, Any]] = []
    pooled_accum = {
        "e1_total_abs_err": 0.0,
        "e2_total_abs_err": 0.0,
        "e1_total_sq_err": 0.0,
        "e2_total_sq_err": 0.0,
        "total_valid_elements": 0,
    }

    # 6. Evaluation Loop
    with torch.no_grad():
        for idx, batch in enumerate(dataloader):
            roi_id = batch["roi_id"][0]
            cloud_cov = float(batch["input_cloud_coverage"][0])

            # Forward passes
            pred_e1, target, mask = forward_model(model_e1, batch, "E1", device)
            pred_e2, _, _ = forward_model(model_e2, batch, "E2", device)

            # Clamp predictions to valid [0, 1] range for metric evaluation
            pred_e1_clamped = torch.clamp(pred_e1, 0.0, 1.0)
            pred_e2_clamped = torch.clamp(pred_e2, 0.0, 1.0)

            # Metric computations
            m1 = compute_roi_metrics(pred_e1_clamped, target, mask, data_range=1.0)
            m2 = compute_roi_metrics(pred_e2_clamped, target, mask, data_range=1.0)

            # Delta definitions: strictly (E2 - E1)
            delta_l1 = m2["masked_l1"] - m1["masked_l1"]
            delta_mse = m2["masked_mse"] - m1["masked_mse"]
            delta_psnr = m2["masked_psnr"] - m1["masked_psnr"]
            delta_ssim = m2["masked_ssim"] - m1["masked_ssim"]
            delta_rgb_psnr = m2["rgb_psnr"] - m1["rgb_psnr"]
            delta_rgb_ssim = m2["rgb_ssim"] - m1["rgb_ssim"]

            row = {
                "roi_id": roi_id,
                "input_cloud_coverage": cloud_cov,
                "valid_pixel_count": m1["valid_pixel_count"],
                "valid_pixel_fraction": m1["valid_pixel_fraction"],
                "e1_masked_l1": m1["masked_l1"],
                "e2_masked_l1": m2["masked_l1"],
                "delta_masked_l1": delta_l1,
                "e1_masked_mse": m1["masked_mse"],
                "e2_masked_mse": m2["masked_mse"],
                "delta_masked_mse": delta_mse,
                "e1_masked_psnr": m1["masked_psnr"],
                "e2_masked_psnr": m2["masked_psnr"],
                "delta_masked_psnr": delta_psnr,
                "e1_masked_ssim": m1["masked_ssim"],
                "e2_masked_ssim": m2["masked_ssim"],
                "delta_masked_ssim": delta_ssim,
                "e1_rgb_psnr": m1["rgb_psnr"],
                "e2_rgb_psnr": m2["rgb_psnr"],
                "delta_rgb_psnr": delta_rgb_psnr,
                "e1_rgb_ssim": m1["rgb_ssim"],
                "e2_rgb_ssim": m2["rgb_ssim"],
                "delta_rgb_ssim": delta_rgb_ssim,
            }
            per_roi_rows.append(row)

            # Accumulate pooled metrics
            mask_bool = mask > 0.5
            n_val_elem = int(mask_bool.sum().item()) * target.shape[1]
            if n_val_elem > 0:
                mask_exp = mask_bool.expand_as(target)
                diff1 = (pred_e1_clamped[mask_exp] - target[mask_exp]).cpu().numpy()
                diff2 = (pred_e2_clamped[mask_exp] - target[mask_exp]).cpu().numpy()

                pooled_accum["e1_total_abs_err"] += float(np.sum(np.abs(diff1)))
                pooled_accum["e2_total_abs_err"] += float(np.sum(np.abs(diff2)))
                pooled_accum["e1_total_sq_err"] += float(np.sum(diff1 ** 2))
                pooled_accum["e2_total_sq_err"] += float(np.sum(diff2 ** 2))
                pooled_accum["total_valid_elements"] += n_val_elem

            # Visualizations
            if save_visualizations:
                vis_path = vis_dir / f"{roi_id}_comparison.png"
                cloudy_np = batch["cloudy"][0].cpu().numpy()
                sar_np = batch["sar"][0].cpu().numpy()
                target_np = batch["target"][0].cpu().numpy()
                pred_e1_np = pred_e1_clamped[0].cpu().numpy()
                pred_e2_np = pred_e2_clamped[0].cpu().numpy()
                mask_np = mask[0].cpu().numpy()

                generate_roi_visualization(
                    roi_id=roi_id,
                    cloudy_s2=cloudy_np,
                    sar=sar_np,
                    target_s2=target_np,
                    pred_e1=pred_e1_np,
                    pred_e2=pred_e2_np,
                    valid_mask=mask_np,
                    metrics_e1=m1,
                    metrics_e2=m2,
                    output_path=vis_path,
                )

            print(
                f"  [{idx + 1:2d}/{len(dataset):2d}] {roi_id} | "
                f"L1: E1={m1['masked_l1']:.4f}, E2={m2['masked_l1']:.4f} (Δ={delta_l1:+.4f}) | "
                f"PSNR: E1={m1['masked_psnr']:.2f}, E2={m2['masked_psnr']:.2f} (Δ={delta_psnr:+.2f} dB)"
            )

    # 7. Compute Macro & Pooled Aggregates
    macro_aggregates = {
        "e1_masked_l1": compute_macro_statistics([r["e1_masked_l1"] for r in per_roi_rows]),
        "e2_masked_l1": compute_macro_statistics([r["e2_masked_l1"] for r in per_roi_rows]),
        "delta_masked_l1": compute_macro_statistics([r["delta_masked_l1"] for r in per_roi_rows]),
        "e1_masked_mse": compute_macro_statistics([r["e1_masked_mse"] for r in per_roi_rows]),
        "e2_masked_mse": compute_macro_statistics([r["e2_masked_mse"] for r in per_roi_rows]),
        "delta_masked_mse": compute_macro_statistics([r["delta_masked_mse"] for r in per_roi_rows]),
        "e1_masked_psnr": compute_macro_statistics([r["e1_masked_psnr"] for r in per_roi_rows]),
        "e2_masked_psnr": compute_macro_statistics([r["e2_masked_psnr"] for r in per_roi_rows]),
        "delta_masked_psnr": compute_macro_statistics([r["delta_masked_psnr"] for r in per_roi_rows]),
        "e1_masked_ssim": compute_macro_statistics([r["e1_masked_ssim"] for r in per_roi_rows]),
        "e2_masked_ssim": compute_macro_statistics([r["e2_masked_ssim"] for r in per_roi_rows]),
        "delta_masked_ssim": compute_macro_statistics([r["delta_masked_ssim"] for r in per_roi_rows]),
        "e1_rgb_psnr": compute_macro_statistics([r["e1_rgb_psnr"] for r in per_roi_rows]),
        "e2_rgb_psnr": compute_macro_statistics([r["e2_rgb_psnr"] for r in per_roi_rows]),
        "delta_rgb_psnr": compute_macro_statistics([r["delta_rgb_psnr"] for r in per_roi_rows]),
        "e1_rgb_ssim": compute_macro_statistics([r["e1_rgb_ssim"] for r in per_roi_rows]),
        "e2_rgb_ssim": compute_macro_statistics([r["e2_rgb_ssim"] for r in per_roi_rows]),
        "delta_rgb_ssim": compute_macro_statistics([r["delta_rgb_ssim"] for r in per_roi_rows]),
    }

    # Pooled metrics across all valid pixels
    tot_elem = max(pooled_accum["total_valid_elements"], 1)
    pooled_e1_mse = pooled_accum["e1_total_sq_err"] / tot_elem
    pooled_e2_mse = pooled_accum["e2_total_sq_err"] / tot_elem
    pooled_e1_psnr = float(10.0 * math.log10(1.0 / pooled_e1_mse)) if pooled_e1_mse > 1e-12 else 100.0
    pooled_e2_psnr = float(10.0 * math.log10(1.0 / pooled_e2_mse)) if pooled_e2_mse > 1e-12 else 100.0

    pooled_aggregates = {
        "total_valid_pixel_elements": pooled_accum["total_valid_elements"],
        "e1_pooled_l1": float(pooled_accum["e1_total_abs_err"] / tot_elem),
        "e2_pooled_l1": float(pooled_accum["e2_total_abs_err"] / tot_elem),
        "delta_pooled_l1": float((pooled_accum["e2_total_abs_err"] - pooled_accum["e1_total_abs_err"]) / tot_elem),
        "e1_pooled_mse": float(pooled_e1_mse),
        "e2_pooled_mse": float(pooled_e2_mse),
        "delta_pooled_mse": float(pooled_e2_mse - pooled_e1_mse),
        "e1_pooled_psnr": float(pooled_e1_psnr),
        "e2_pooled_psnr": float(pooled_e2_psnr),
        "delta_pooled_psnr": float(pooled_e2_psnr - pooled_e1_psnr),
    }

    # Paired hypothesis testing
    paired_tests = {
        "masked_l1": compute_paired_statistics([r["e1_masked_l1"] for r in per_roi_rows], [r["e2_masked_l1"] for r in per_roi_rows]),
        "masked_mse": compute_paired_statistics([r["e1_masked_mse"] for r in per_roi_rows], [r["e2_masked_mse"] for r in per_roi_rows]),
        "masked_psnr": compute_paired_statistics([r["e1_masked_psnr"] for r in per_roi_rows], [r["e2_masked_psnr"] for r in per_roi_rows]),
        "masked_ssim": compute_paired_statistics([r["e1_masked_ssim"] for r in per_roi_rows], [r["e2_masked_ssim"] for r in per_roi_rows]),
        "rgb_psnr": compute_paired_statistics([r["e1_rgb_psnr"] for r in per_roi_rows], [r["e2_rgb_psnr"] for r in per_roi_rows]),
        "rgb_ssim": compute_paired_statistics([r["e1_rgb_ssim"] for r in per_roi_rows], [r["e2_rgb_ssim"] for r in per_roi_rows]),
    }

    total_eval_time = time.perf_counter() - eval_start_time

    # 8. Export per_roi_metrics.csv
    csv_path = out_dir / "per_roi_metrics.csv"
    import csv
    if per_roi_rows:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(per_roi_rows[0].keys()))
            writer.writeheader()
            writer.writerows(per_roi_rows)

    # 9. Export evaluation_summary.json
    summary_data = {
        "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
        "split": split,
        "manifest": manifest_meta,
        "checkpoint_e1": meta_e1,
        "checkpoint_e2": meta_e2,
        "evaluated_roi_count": len(per_roi_rows),
        "failed_roi_count": 0,
        "total_eval_time_seconds": total_eval_time,
        "macro_aggregates": macro_aggregates,
        "pooled_aggregates": pooled_aggregates,
        "paired_statistical_tests": paired_tests,
        "software_versions": {
            "python": sys.version,
            "torch": torch.__version__,
            "cuda": torch.version.cuda if torch.cuda.is_available() else "N/A",
        },
    }
    json_path = out_dir / "evaluation_summary.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)

    # 10. Export evaluation_report.md
    report_path = out_dir / "evaluation_report.md"
    generate_markdown_report(summary_data, per_roi_rows, report_path)

    print(f"\n[Phase 14 Evaluation] Evaluation complete. Results saved to: {out_dir}")
    print(f"[Phase 14 Evaluation] Summary JSON: {json_path}")
    print(f"[Phase 14 Evaluation] Per-ROI CSV:   {csv_path}")
    print(f"[Phase 14 Evaluation] Markdown:      {report_path}")

    return summary_data


def generate_markdown_report(
    summary: Dict[str, Any],
    per_roi_rows: List[Dict[str, Any]],
    output_path: Path,
) -> Path:
    """Generates structured markdown summary report."""
    def _fmt(v: Optional[float], spec: str = ".4f") -> str:
        if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
            return "N/A"
        return f"{v:{spec}}"

    m_agg = summary["macro_aggregates"]
    p_agg = summary["pooled_aggregates"]
    pt = summary["paired_statistical_tests"]
    split = summary["split"].upper()

    lines = [
        f"# Phase 14G Paired Evaluation Report: {split} Cohort",
        "",
        f"- **Evaluation Timestamp**: `{summary['evaluation_timestamp']}`",
        f"- **Split**: `{summary['split']}` ({summary['evaluated_roi_count']} ROIs)",
        f"- **Manifest**: `{summary['manifest']['manifest_path']}`",
        f"- **E1 Checkpoint**: `{summary['checkpoint_e1']['checkpoint_path']}` (Epoch {summary['checkpoint_e1']['epoch']})",
        f"- **E2 Checkpoint**: `{summary['checkpoint_e2']['checkpoint_path']}` (Epoch {summary['checkpoint_e2']['epoch']})",
        "",
        "---",
        "",
        "## 1. Macro-Average Results (Per-ROI Mean ± Std)",
        "",
        "| Metric | E1 (Optical-Only) | E2 (Multimodal Fusion) | Delta (E2 - E1) | Favoring Modality |",
        "|---|---:|---:|---:|:---:|",
        f"| **Masked L1 Loss** | {_fmt(m_agg['e1_masked_l1']['mean'])} ± {_fmt(m_agg['e1_masked_l1']['std'])} | {_fmt(m_agg['e2_masked_l1']['mean'])} ± {_fmt(m_agg['e2_masked_l1']['std'])} | {_fmt(m_agg['delta_masked_l1']['mean'], '+.4f')} | {'E2 (SAR+Opt)' if m_agg['delta_masked_l1']['mean'] < 0 else 'E1 (Optical)'} |",
        f"| **Masked MSE** | {_fmt(m_agg['e1_masked_mse']['mean'], '.6f')} ± {_fmt(m_agg['e1_masked_mse']['std'], '.6f')} | {_fmt(m_agg['e2_masked_mse']['mean'], '.6f')} ± {_fmt(m_agg['e2_masked_mse']['std'], '.6f')} | {_fmt(m_agg['delta_masked_mse']['mean'], '+.6f')} | {'E2 (SAR+Opt)' if m_agg['delta_masked_mse']['mean'] < 0 else 'E1 (Optical)'} |",
        f"| **Masked PSNR (dB)** | {_fmt(m_agg['e1_masked_psnr']['mean'], '.2f')} ± {_fmt(m_agg['e1_masked_psnr']['std'], '.2f')} | {_fmt(m_agg['e2_masked_psnr']['mean'], '.2f')} ± {_fmt(m_agg['e2_masked_psnr']['std'], '.2f')} | {_fmt(m_agg['delta_masked_psnr']['mean'], '+.2f')} dB | {'E2 (SAR+Opt)' if m_agg['delta_masked_psnr']['mean'] > 0 else 'E1 (Optical)'} |",
        f"| **Masked SSIM** | {_fmt(m_agg['e1_masked_ssim']['mean'])} ± {_fmt(m_agg['e1_masked_ssim']['std'])} | {_fmt(m_agg['e2_masked_ssim']['mean'])} ± {_fmt(m_agg['e2_masked_ssim']['std'])} | {_fmt(m_agg['delta_masked_ssim']['mean'], '+.4f')} | {'E2 (SAR+Opt)' if m_agg['delta_masked_ssim']['mean'] > 0 else 'E1 (Optical)'} |",
        f"| **RGB PSNR (dB)** | {_fmt(m_agg['e1_rgb_psnr']['mean'], '.2f')} ± {_fmt(m_agg['e1_rgb_psnr']['std'], '.2f')} | {_fmt(m_agg['e2_rgb_psnr']['mean'], '.2f')} ± {_fmt(m_agg['e2_rgb_psnr']['std'], '.2f')} | {_fmt(m_agg['delta_rgb_psnr']['mean'], '+.2f')} dB | {'E2 (SAR+Opt)' if m_agg['delta_rgb_psnr']['mean'] > 0 else 'E1 (Optical)'} |",
        f"| **RGB SSIM** | {_fmt(m_agg['e1_rgb_ssim']['mean'])} ± {_fmt(m_agg['e1_rgb_ssim']['std'])} | {_fmt(m_agg['e2_rgb_ssim']['mean'])} ± {_fmt(m_agg['e2_rgb_ssim']['std'])} | {_fmt(m_agg['delta_rgb_ssim']['mean'], '+.4f')} | {'E2 (SAR+Opt)' if m_agg['delta_rgb_ssim']['mean'] > 0 else 'E1 (Optical)'} |",
        "",
        "---",
        "",
        "## 2. Pooled Error Metrics (Across All Valid Elements)",
        "",
        "| Metric | E1 (Optical-Only) | E2 (Multimodal Fusion) | Delta (E2 - E1) |",
        "|---|---:|---:|---:|",
        f"| **Pooled L1** | {_fmt(p_agg['e1_pooled_l1'])} | {_fmt(p_agg['e2_pooled_l1'])} | {_fmt(p_agg['delta_pooled_l1'], '+.4f')} |",
        f"| **Pooled MSE** | {_fmt(p_agg['e1_pooled_mse'], '.6f')} | {_fmt(p_agg['e2_pooled_mse'], '.6f')} | {_fmt(p_agg['delta_pooled_mse'], '+.6f')} |",
        f"| **Pooled PSNR (dB)** | {_fmt(p_agg['e1_pooled_psnr'], '.2f')} | {_fmt(p_agg['e2_pooled_psnr'], '.2f')} | {_fmt(p_agg['delta_pooled_psnr'], '+.2f')} dB |",
        "",
        "---",
        "",
        "## 3. Paired Statistical Hypothesis Tests",
        "",
        "| Metric | Mean Paired Diff | 95% CI | Wilcoxon p-value | Paired t-test p-value |",
        "|---|---:|---:|---:|---:|",
        f"| **Masked L1** | {_fmt(pt['masked_l1']['mean_paired_difference'], '+.4f')} | [{_fmt(pt['masked_l1']['ci_95_lower'], '+.4f')}, {_fmt(pt['masked_l1']['ci_95_upper'], '+.4f')}] | {_fmt(pt['masked_l1']['wilcoxon_p_value'])} | {_fmt(pt['masked_l1']['paired_t_p_value'])} |",
        f"| **Masked PSNR** | {_fmt(pt['masked_psnr']['mean_paired_difference'], '+.2f')} dB | [{_fmt(pt['masked_psnr']['ci_95_lower'], '+.2f')}, {_fmt(pt['masked_psnr']['ci_95_upper'], '+.2f')}] | {_fmt(pt['masked_psnr']['wilcoxon_p_value'])} | {_fmt(pt['masked_psnr']['paired_t_p_value'])} |",
        f"| **Masked SSIM** | {_fmt(pt['masked_ssim']['mean_paired_difference'], '+.4f')} | [{_fmt(pt['masked_ssim']['ci_95_lower'], '+.4f')}, {_fmt(pt['masked_ssim']['ci_95_upper'], '+.4f')}] | {_fmt(pt['masked_ssim']['wilcoxon_p_value'])} | {_fmt(pt['masked_ssim']['paired_t_p_value'])} |",
        "",
        "---",
        "",
        "## 4. Per-ROI Results Summary",
        "",
        "| ROI ID | Cloud Cov | Valid % | E1 L1 | E2 L1 | Δ L1 | E1 PSNR | E2 PSNR | Δ PSNR | E1 SSIM | E2 SSIM | Δ SSIM |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for r in per_roi_rows:
        lines.append(
            f"| `{r['roi_id']}` | {r['input_cloud_coverage']*100:.1f}% | {r['valid_pixel_fraction']*100:.1f}% | "
            f"{r['e1_masked_l1']:.4f} | {r['e2_masked_l1']:.4f} | {r['delta_masked_l1']:+.4f} | "
            f"{r['e1_masked_psnr']:.2f} | {r['e2_masked_psnr']:.2f} | {r['delta_masked_psnr']:+.2f} | "
            f"{r['e1_masked_ssim']:.4f} | {r['e2_masked_ssim']:.4f} | {r['delta_masked_ssim']:+.4f} |"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return output_path


# ==============================================================================
# 5. CLI Entry Point
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Phase 14G Standalone Paired Evaluation Pipeline")
    parser.add_argument("--checkpoint-e1", type=str, required=True, help="Path to E1 checkpoint (.pt)")
    parser.add_argument("--checkpoint-e2", type=str, required=True, help="Path to E2 checkpoint (.pt)")
    parser.add_argument("--manifest", type=str, required=True, help="Path to manifest JSON (e.g. secondary val or test)")
    parser.add_argument("--split", type=str, required=True, choices=["val", "test"], help="Dataset split (val or test)")
    parser.add_argument("--output-dir", type=str, required=True, help="Directory to save evaluation results")
    parser.add_argument("--save-visualizations", action="store_true", help="Generate per-ROI comparison PNG figures")
    parser.add_argument("--device", type=str, default=None, help="Torch device (e.g. 'cuda:0' or 'cpu')")

    args = parser.parse_args()

    run_evaluation(
        checkpoint_e1_path=args.checkpoint_e1,
        checkpoint_e2_path=args.checkpoint_e2,
        manifest_path=args.manifest,
        split=args.split,
        output_dir=args.output_dir,
        save_visualizations=args.save_visualizations,
        device_str=args.device,
    )


if __name__ == "__main__":
    main()
