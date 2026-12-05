"""Phase 1 Research Training and Evaluation Engine.

Provides unified forward execution, single-epoch training, validation evaluation,
and gradient finitude assertions for E1 (Optical-only) and E2 (Multimodal Fusion) models.
"""

from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from phase1_research.training.loss import compute_target_clear_l1
from phase1_research.training.metrics import evaluate_batch_metrics


def forward_model(
    model: nn.Module,
    batch: Dict[str, Any],
    model_type: str,
    device: torch.device,
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Prepares device inputs and runs model forward pass based on model_type.
    
    Returns:
        pred: Predicted optical tensor [B, 13, 256, 256]
        target: Target clear optical tensor [B, 13, 256, 256]
        mask: Target valid mask [B, 1, 256, 256]
    """
    cloudy = batch["cloudy"].to(device, non_blocking=True)
    target = batch["target"].to(device, non_blocking=True)
    mask = batch["target_valid_mask"].to(device, non_blocking=True)

    if model_type == "E1":
        pred = model(cloudy)
    elif model_type == "E2":
        sar = batch["sar"].to(device, non_blocking=True)
        pred = model(cloudy, sar)
    else:
        raise ValueError(f"Unsupported model_type '{model_type}'. Expected 'E1' or 'E2'.")

    return pred, target, mask


def check_and_compute_grad_norm(model: nn.Module) -> float:
    """Verifies that all parameter gradients are finite and calculates total L2 norm."""
    total_norm_sq = 0.0
    for name, param in model.named_parameters():
        if param.grad is not None:
            if not torch.isfinite(param.grad).all():
                raise ValueError(f"Non-finite gradient detected in parameter '{name}'")
            total_norm_sq += float(param.grad.norm(2).item() ** 2)
    return float(total_norm_sq ** 0.5)


def train_one_epoch(
    model: nn.Module,
    dataloader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    model_type: str,
    loss_reduction: str = "mean",
    scaler: Optional[torch.amp.GradScaler] = None,
    mixed_precision: bool = False,
    max_grad_norm: Optional[float] = 1.0,
    max_batches: Optional[int] = None,
) -> Dict[str, Any]:
    """Executes one full training epoch across the dataset."""
    model.train()
    t0 = time.perf_counter()

    batch_losses = []
    grad_norms = []
    num_steps = 0

    use_amp = mixed_precision and (device.type == "cuda")

    for step_idx, batch in enumerate(dataloader):
        if max_batches is not None and step_idx >= max_batches:
            break

        optimizer.zero_grad(set_to_none=True)

        with torch.amp.autocast(device_type=device.type, enabled=use_amp):
            pred, target, mask = forward_model(model, batch, model_type, device)
            loss = compute_target_clear_l1(pred, target, mask, reduction=loss_reduction)

        if not torch.isfinite(loss):
            raise ValueError(f"Non-finite loss detected at step {step_idx}: {loss.item()}")

        if scaler is not None and use_amp:
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            gnorm = check_and_compute_grad_norm(model)
            if max_grad_norm is not None and max_grad_norm > 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_grad_norm)
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            gnorm = check_and_compute_grad_norm(model)
            if max_grad_norm is not None and max_grad_norm > 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_grad_norm)
            optimizer.step()

        batch_losses.append(loss.item())
        grad_norms.append(gnorm)
        num_steps += 1

    epoch_time = time.perf_counter() - t0
    avg_loss = sum(batch_losses) / max(len(batch_losses), 1)
    avg_gnorm = sum(grad_norms) / max(len(grad_norms), 1)

    return {
        "train_loss": avg_loss,
        "mean_grad_norm": avg_gnorm,
        "num_steps": num_steps,
        "epoch_time_seconds": epoch_time,
    }


def evaluate_one_epoch(
    model: nn.Module,
    dataloader: DataLoader,
    device: torch.device,
    model_type: str,
    loss_reduction: str = "mean",
    max_batches: Optional[int] = None,
) -> Dict[str, Any]:
    """Evaluates model performance across validation split."""
    model.eval()
    t0 = time.perf_counter()

    losses = []
    psnrs = []
    ssims = []
    rgb_psnrs = []
    rgb_ssims = []
    num_samples = 0

    with torch.no_grad():
        for step_idx, batch in enumerate(dataloader):
            if max_batches is not None and step_idx >= max_batches:
                break

            pred, target, mask = forward_model(model, batch, model_type, device)
            loss = compute_target_clear_l1(pred, target, mask, reduction=loss_reduction)

            if not torch.isfinite(loss):
                raise ValueError(f"Non-finite validation loss detected at step {step_idx}: {loss.item()}")

            metrics = evaluate_batch_metrics(pred, target, mask)

            losses.append(loss.item())
            if not math.isnan(metrics["psnr"]):
                psnrs.append(metrics["psnr"])
            if not math.isnan(metrics["ssim"]):
                ssims.append(metrics["ssim"])
            if not math.isnan(metrics["rgb_psnr"]):
                rgb_psnrs.append(metrics["rgb_psnr"])
            if not math.isnan(metrics["rgb_ssim"]):
                rgb_ssims.append(metrics["rgb_ssim"])

            num_samples += pred.shape[0]

    eval_time = time.perf_counter() - t0

    return {
        "val_loss": sum(losses) / max(len(losses), 1),
        "val_psnr": sum(psnrs) / max(len(psnrs), 1) if psnrs else 0.0,
        "val_ssim": sum(ssims) / max(len(ssims), 1) if ssims else 0.0,
        "val_rgb_psnr": sum(rgb_psnrs) / max(len(rgb_psnrs), 1) if rgb_psnrs else 0.0,
        "val_rgb_ssim": sum(rgb_ssims) / max(len(rgb_ssims), 1) if rgb_ssims else 0.0,
        "eval_samples": num_samples,
        "eval_time_seconds": eval_time,
    }

