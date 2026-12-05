"""Phase 1 Research Evaluation Metrics Module.

Implements pure PyTorch evaluation metrics:
1. Target-Clear Masked L1 Loss.
2. Target-Clear Masked PSNR (Peak Signal-to-Noise Ratio).
3. SSIM (Structural Similarity Index Measure via Kornia).
4. RGB-specific perceptual metrics (Bands B04, B03, B02).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import kornia.metrics as km
import torch
import torch.nn.functional as F

from phase1_research.training.loss import compute_target_clear_l1

BAND_NAMES_13 = [
    "B01_Coastal", "B02_Blue", "B03_Green", "B04_Red",
    "B05_VRE1", "B06_VRE2", "B07_VRE3", "B08_NIR",
    "B8A_NarrowNIR", "B09_WaterVapour", "B10_SWIRCirrus",
    "B11_SWIR1", "B12_SWIR2"
]
RGB_INDICES = [3, 2, 1]  # [Red: B04, Green: B03, Blue: B02]


def require_finite_tensors(*tensors: torch.Tensor, names: Optional[List[str]] = None) -> None:
    """Verifies that all supplied tensors contain only finite numbers."""
    for idx, t in enumerate(tensors):
        name = names[idx] if names and idx < len(names) else f"tensor_{idx}"
        if not torch.isfinite(t).all():
            raise ValueError(f"Non-finite (NaN or Inf) values detected in {name}")


def compute_masked_psnr(
    pred: torch.Tensor,
    target: torch.Tensor,
    mask: Optional[torch.Tensor] = None,
    data_range: float = 1.0,
) -> float:
    """Computes Peak Signal-to-Noise Ratio strictly on valid clear pixels."""
    require_finite_tensors(pred, target, names=["pred", "target"])

    if mask is not None:
        if mask.shape[1] == 1 and pred.shape[1] > 1:
            mask_expanded = (mask > 0.5).expand_as(target)
        else:
            mask_expanded = mask > 0.5

        if not mask_expanded.any():
            return float("nan")

        mse = torch.mean((pred[mask_expanded] - target[mask_expanded]) ** 2).item()
    else:
        mse = torch.mean((pred - target) ** 2).item()

    if mse <= 1e-12:
        return 100.0
    return float(10.0 * math.log10((data_range ** 2) / mse))


def compute_masked_ssim(
    pred: torch.Tensor,
    target: torch.Tensor,
    mask: Optional[torch.Tensor] = None,
    data_range: float = 1.0,
    window_size: int = 11,
) -> float:
    """Computes SSIM over valid pixels using Kornia."""
    require_finite_tensors(pred, target, names=["pred", "target"])

    p = torch.clamp(pred, 0.0, data_range)
    t = torch.clamp(target, 0.0, data_range)

    if p.ndim == 3:
        p = p.unsqueeze(0)
        t = t.unsqueeze(0)
        if mask is not None and mask.ndim == 3:
            mask = mask.unsqueeze(0)

    ssim_map = km.ssim(p, t, window_size=window_size, max_val=data_range)

    if mask is not None:
        if mask.shape[1] == 1 and ssim_map.shape[1] > 1:
            mask_expanded = (mask > 0.5).expand_as(ssim_map)
        else:
            mask_expanded = mask > 0.5

        if not mask_expanded.any():
            return float("nan")
        return float(ssim_map[mask_expanded].mean().item())

    return float(ssim_map.mean().item())


def evaluate_batch_metrics(
    pred: torch.Tensor,
    target: torch.Tensor,
    mask: torch.Tensor,
    data_range: float = 1.0,
) -> Dict[str, float]:
    """Calculates comprehensive evaluation metrics for a batch."""
    masked_l1 = compute_target_clear_l1(pred, target, mask, reduction="mean").item()
    masked_psnr = compute_masked_psnr(pred, target, mask, data_range=data_range)
    masked_ssim = compute_masked_ssim(pred, target, mask, data_range=data_range)

    pred_rgb = pred[:, RGB_INDICES, :, :]
    target_rgb = target[:, RGB_INDICES, :, :]
    rgb_psnr = compute_masked_psnr(pred_rgb, target_rgb, mask, data_range=data_range)
    rgb_ssim = compute_masked_ssim(pred_rgb, target_rgb, mask, data_range=data_range)

    return {
        "masked_l1": masked_l1,
        "psnr": masked_psnr,
        "ssim": masked_ssim,
        "rgb_psnr": rgb_psnr,
        "rgb_ssim": rgb_ssim,
    }

