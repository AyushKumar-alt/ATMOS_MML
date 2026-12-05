"""Phase 1 Research Masked L1 Loss Implementation.

Implements:
1. Target-clear masked L1 reconstruction loss.
2. Supports both reduction strategies:
   - 'mean' (Default, recommended for batch training):
     Computes the masked L1 loss per sample independently, then averages across the batch.
   - 'pooled':
     Flattens all valid elements across the entire batch before computing L1.
3. Guards against zero valid pixels by raising ValueError.
4. Guards against non-finite loss values (NaN / Inf).
5. Automatic 3D [C, H, W] and 4D [B, C, H, W] broadcasting across all 13 channels.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def compute_target_clear_l1(
    pred: torch.Tensor,
    target: torch.Tensor,
    valid_mask: torch.Tensor,
    reduction: str = "mean",
    eps: float = 1e-7,
) -> torch.Tensor:
    """Computes target-clear masked L1 loss.

    Args:
        pred: Predicted optical tensor of shape [B, C, H, W] or [C, H, W].
        target: Ground truth optical tensor of shape [B, C, H, W] or [C, H, W].
        valid_mask: Binary or boolean mask of shape [B, 1, H, W] or [1, H, W].
        reduction: 'mean' (per-sample average) or 'pooled' (all-element pool).
        eps: Small epsilon for numerical stability.

    Returns:
        Scalar torch.Tensor loss.
    """
    if pred.ndim == 3:
        pred = pred.unsqueeze(0)
        target = target.unsqueeze(0)
        valid_mask = valid_mask.unsqueeze(0)

    if pred.shape != target.shape:
        raise ValueError(f"Shape mismatch between pred {pred.shape} and target {target.shape}")

    B, C, H, W = pred.shape
    if valid_mask.shape[1] != 1 or (valid_mask.shape[0] != B and valid_mask.shape[0] != 1):
        raise ValueError(f"Invalid valid_mask shape {valid_mask.shape} for pred {pred.shape}")

    if valid_mask.shape[0] == 1 and B > 1:
        valid_mask = valid_mask.expand(B, -1, -1, -1)

    mask_bool = valid_mask > 0.5

    if reduction == "pooled":
        expanded = mask_bool.expand_as(target)
        if not expanded.any():
            raise ValueError("Target clear mask has zero valid pixels in batch")
        loss = F.l1_loss(pred[expanded], target[expanded])
        if not torch.isfinite(loss):
            raise ValueError("Computed pooled masked L1 loss is non-finite")
        return loss

    elif reduction == "mean":
        sample_losses = []
        for b in range(B):
            s_mask = mask_bool[b, 0]  # [H, W]
            n_valid = int(s_mask.sum())
            if n_valid == 0:
                raise ValueError(f"Target clear mask has zero valid pixels for batch sample {b}")

            s_pred = pred[b]         # [C, H, W]
            s_target = target[b]     # [C, H, W]
            s_expanded = s_mask.unsqueeze(0).expand(C, H, W)

            loss_b = F.l1_loss(s_pred[s_expanded], s_target[s_expanded])
            if not torch.isfinite(loss_b):
                raise ValueError(f"Sample {b} masked L1 loss is non-finite")
            sample_losses.append(loss_b)

        return torch.stack(sample_losses).mean()

    else:
        raise ValueError(f"Invalid reduction '{reduction}'. Must be 'mean' or 'pooled'.")


class MaskedL1Loss(nn.Module):
    """PyTorch loss module wrapper for compute_target_clear_l1."""

    def __init__(self, reduction: str = "mean", eps: float = 1e-7):
        super().__init__()
        self.reduction = reduction
        self.eps = eps

    def forward(
        self, pred: torch.Tensor, target: torch.Tensor, valid_mask: torch.Tensor
    ) -> torch.Tensor:
        return compute_target_clear_l1(
            pred, target, valid_mask, reduction=self.reduction, eps=self.eps
        )

