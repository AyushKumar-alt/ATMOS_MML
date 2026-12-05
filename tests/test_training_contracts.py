"""Tests for Phase 1 Training Contracts: losses, metrics, checkpoints, and cohort audits."""

from pathlib import Path
import pytest
import torch
import torch.nn as nn

from phase1_research.models import OpticalOnlyUNet
from phase1_research.training.loss import compute_target_clear_l1, MaskedL1Loss
from phase1_research.training.metrics import (
    compute_masked_psnr,
    compute_masked_ssim,
    evaluate_batch_metrics,
)
from phase1_research.training.config import TrainingConfig
from phase1_research.training.train import (
    audit_training_cohorts,
    save_checkpoint,
    load_checkpoint,
)


def test_masked_l1_mean_and_pooled():
    """Verify compute_target_clear_l1 for both mean and pooled reduction modes."""
    # Batch of 2 samples, 13 channels, 4x4 pixels
    pred = torch.zeros(2, 13, 4, 4)
    target = torch.ones(2, 13, 4, 4)

    # Sample 0 has 8 valid pixels; Sample 1 has 4 valid pixels
    valid_mask = torch.zeros(2, 1, 4, 4)
    valid_mask[0, 0, :2, :] = 1.0   # 8 pixels
    valid_mask[1, 0, 0, :] = 1.0    # 4 pixels

    # When target=1 and pred=0, per-pixel L1 is 1.0 everywhere
    loss_mean = compute_target_clear_l1(pred, target, valid_mask, reduction="mean")
    loss_pooled = compute_target_clear_l1(pred, target, valid_mask, reduction="pooled")

    assert torch.isclose(loss_mean, torch.tensor(1.0))
    assert torch.isclose(loss_pooled, torch.tensor(1.0))


def test_masked_l1_zero_valid_exception():
    """Verify compute_target_clear_l1 raises ValueError when valid mask has zero pixels."""
    pred = torch.zeros(1, 13, 4, 4)
    target = torch.ones(1, 13, 4, 4)
    empty_mask = torch.zeros(1, 1, 4, 4)

    with pytest.raises(ValueError, match="zero valid pixels"):
        compute_target_clear_l1(pred, target, empty_mask, reduction="mean")

    with pytest.raises(ValueError, match="zero valid pixels"):
        compute_target_clear_l1(pred, target, empty_mask, reduction="pooled")


def test_psnr_and_ssim_metrics():
    """Verify PSNR and SSIM metric calculation on known inputs."""
    target = torch.rand(1, 13, 32, 32)
    # Identical pred -> PSNR should hit numerical ceiling (100 dB), SSIM should be 1.0
    psnr_same = compute_masked_psnr(target, target)
    ssim_same = compute_masked_ssim(target, target)

    assert psnr_same == 100.0
    assert pytest.approx(ssim_same, abs=1e-3) == 1.0


def test_cohort_audit_disjointness():
    """Verify audit_training_cohorts validates non-overlapping splits."""
    train_recs = [{"roi_id": f"roi_train_{i}"} for i in range(50)]
    prim_val_recs = [{"roi_id": f"roi_prim_{i}"} for i in range(10)]
    sec_val_recs = [{"roi_id": f"roi_sec_{i}"} for i in range(7)]

    # Valid non-overlapping cohorts
    audit_res = audit_training_cohorts(train_recs, prim_val_recs, sec_val_recs)
    assert audit_res["total_active"] == 67

    # Overlapping cohort should raise ValueError
    bad_train_recs = list(train_recs)
    bad_train_recs[0] = {"roi_id": "roi_prim_0"}  # Leak!
    with pytest.raises(ValueError, match="Cohort contamination"):
        audit_training_cohorts(bad_train_recs, prim_val_recs, sec_val_recs)


def test_checkpoint_roundtrip(tmp_path):
    """Verify atomic checkpoint saving and loading preserves weights and metadata."""
    model = OpticalOnlyUNet()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
    config = TrainingConfig(experiment_id="test_exp", model_type="E1")

    ckpt_file = tmp_path / "test_ckpt.pt"
    history = [{"epoch": 1, "train_loss": 0.05, "val_loss": 0.04}]

    save_checkpoint(
        checkpoint_path=ckpt_file,
        model=model,
        optimizer=optimizer,
        epoch=1,
        best_val_loss=0.04,
        config=config,
        history=history,
    )

    new_model = OpticalOnlyUNet()
    new_opt = torch.optim.Adam(new_model.parameters(), lr=1e-4)

    ep, best_loss, hist, raw = load_checkpoint(
        checkpoint_path=ckpt_file,
        model=new_model,
        optimizer=new_opt,
        expected_model_type="E1",
    )

    assert ep == 1
    assert best_loss == 0.04
    assert len(hist) == 1
    # Check weight parity
    for p1, p2 in zip(model.parameters(), new_model.parameters()):
        assert torch.equal(p1, p2)

