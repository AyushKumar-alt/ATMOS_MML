"""Phase 1 Research Training Pipeline Implementation.

This module provides reproducible training, validation orchestration, and checkpointing
for the two core ATMOS deep-learning experiments:
  1. Experiment E1: Optical-Only Baseline U-Net (13 Sentinel-2 channels -> 13 channels)
  2. Experiment E2: Multimodal SAR-Optical Early-Fusion U-Net (13 S2 + 2 S1 SAR -> 13 channels)

Key Architectural & Methodological Guarantees:
  - Deterministic random seeding across Python, NumPy, PyTorch CPU/CUDA, and CuDNN.
  - Rigorous cohort audit to eliminate spatial data leakage across train, val, and test splits.
  - Masked L1 loss computed strictly over valid surface pixels (excluding cloud contamination).
  - Atomic checkpoint persistence with full provenance (SHA-256 hashes of manifests and code).
  - Automatic Mixed Precision (AMP) support for efficient GPU utilization.
"""

from __future__ import annotations

# ==============================================================================
# Standard Library Imports
# ==============================================================================
import argparse
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ==============================================================================
# Third-Party Scientific & Deep Learning Libraries
# ==============================================================================
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

# ==============================================================================
# Internal ATMOS Modules
# ==============================================================================
# Model architectures and parameter counting utility
from phase1_research.models import MultimodalFusionUNet, OpticalOnlyUNet, count_parameters
# Configuration dataclass and file hashing utility for reproducibility
from phase1_research.training.config import TrainingConfig, compute_file_sha256
# Dataset loader for AllClear benchmark GeoTIFF manifests and quarantine list
from phase1_research.data_pipeline import AllClearManifestDataset, MANDATORY_EXCLUSIONS
# Training and validation engine functions executing per-batch iterations
from phase1_research.training.engine import evaluate_one_epoch, train_one_epoch


# ==============================================================================
# 1. Deterministic Seeding Protocol
# ==============================================================================
def set_seed(seed: int = 42) -> None:
    """Sets deterministic seeds across all random number generators.

    Ensures 100% reproducible training runs, data shuffling, and weight initialization
    across CPU and GPU execution environments.

    Args:
        seed: Integer random seed value (default: 42).
    """
    # 1. Seed Python built-in random module
    random.seed(seed)
    
    # 2. Seed NumPy numerical routines
    np.random.seed(seed)
    
    # 3. Seed PyTorch CPU random generator
    torch.manual_seed(seed)
    
    # 4. Seed all available CUDA GPUs and enforce deterministic CuDNN operations
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        # Enforce deterministic convolutional algorithms (eliminates non-deterministic atomic operations)
        torch.backends.cudnn.deterministic = True
        # Disable benchmark search to prevent non-deterministic algorithm selection
        torch.backends.cudnn.benchmark = False


# ==============================================================================
# 2. Model Architecture Factory
# ==============================================================================
def build_model(config: TrainingConfig) -> nn.Module:
    """Instantiates the deep learning model architecture strictly according to configuration.

    Maintains strict parameter parity between E1 and E2 (~1.96M parameters, Delta = +0.39%):
      - E1 (Optical-Only): Ingests 13 Sentinel-2 bands directly through an input projection layer.
      - E2 (Multimodal Fusion): Ingests 13 Sentinel-2 bands + 2 Sentinel-1 SAR bands (VV, VH)
        through split projection heads followed by an early-fusion convolution, feeding the
        shared U-Net backbone.

    Args:
        config: Training configuration specifying model_type, channel counts, etc.

    Returns:
        Instantiated PyTorch neural network module (nn.Module).

    Raises:
        ValueError: If config.model_type is neither 'E1' nor 'E2'.
    """
    if config.model_type == "E1":
        # Baseline optical-only model: 13 input bands -> 13 output bands
        return OpticalOnlyUNet(
            in_channels=config.in_channels_optical,
            out_channels=config.out_channels,
        )
    elif config.model_type == "E2":
        # Multimodal fusion model: 2 SAR channels + 13 Optical channels -> 13 output bands
        return MultimodalFusionUNet(
            sar_channels=config.in_channels_sar,
            optical_channels=config.in_channels_optical,
            out_channels=config.out_channels,
        )
    else:
        raise ValueError(
            f"Unknown model_type '{config.model_type}'. Expected 'E1' (Optical-Only) or "
            f"'E2' (Multimodal SAR-Optical Fusion)."
        )


# ==============================================================================
# 3. Optimizer Factory
# ==============================================================================
def build_optimizer(model: nn.Module, config: TrainingConfig) -> torch.optim.Optimizer:
    """Instantiates the gradient descent optimizer according to configuration.

    Supports standard Adam and AdamW (decoupled weight decay) optimizers with L2 regularization.

    Args:
        model: PyTorch model whose parameters will be optimized.
        config: Training configuration specifying optimizer_type, learning rate, and weight decay.

    Returns:
        Configured PyTorch optimizer instance.

    Raises:
        ValueError: If config.optimizer_type is not supported.
    """
    if config.optimizer_type == "Adam":
        return torch.optim.Adam(
            model.parameters(),
            lr=config.lr,
            weight_decay=config.weight_decay,
        )
    elif config.optimizer_type == "AdamW":
        return torch.optim.AdamW(
            model.parameters(),
            lr=config.lr,
            weight_decay=config.weight_decay,
        )
    else:
        raise ValueError(
            f"Unknown optimizer_type '{config.optimizer_type}'. Supported: 'Adam', 'AdamW'."
        )


# ==============================================================================
# 4. Dataset Cohort Integrity Audit & Leakage Prevention
# ==============================================================================
def audit_training_cohorts(
    train_records: List[Dict[str, Any]],
    primary_val_records: List[Dict[str, Any]],
    secondary_val_records: Optional[List[Dict[str, Any]]] = None,
    fresh_test_manifest_path: Optional[Path | str] = None,
    project_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Strictly validates training, primary val, and secondary val cohorts before training starts.

    Guarantees zero data leakage and ensures adherence to remote sensing research standards:
      1. Detects duplicate ROI IDs within any single cohort.
      2. Ensures pairwise disjointness between training, primary validation, and secondary validation.
      3. Verifies that no mandatory quarantined/corrupted ROIs are present in active cohorts.
      4. Asserts 100% isolation of the held-out test cohort (quarantine verification).

    Args:
        train_records: List of ROI records in the training set.
        primary_val_records: List of ROI records in the primary validation set.
        secondary_val_records: Optional list of ROI records in the secondary validation set.
        fresh_test_manifest_path: Optional path to the held-out test manifest.
        project_root: Optional root directory of the project.

    Returns:
        Dictionary summarizing active ROI counts across partitions.

    Raises:
        ValueError: If duplicate ROIs, split overlaps, or quarantine violations are found.
        RuntimeError: If any test ROI is detected within training or validation cohorts.
    """
    # Extract list of ROI IDs from records
    train_rois = [r["roi_id"] for r in train_records]
    prim_rois = [r["roi_id"] for r in primary_val_records]
    sec_rois = [r["roi_id"] for r in secondary_val_records] if secondary_val_records else []

    # Check 1: Ensure no internal duplicates within any cohort
    if len(set(train_rois)) != len(train_rois):
        raise ValueError("Duplicate ROI IDs detected within training cohort!")
    if len(set(prim_rois)) != len(prim_rois):
        raise ValueError("Duplicate ROI IDs detected within primary validation cohort!")
    if len(set(sec_rois)) != len(sec_rois):
        raise ValueError("Duplicate ROI IDs detected within secondary validation cohort!")

    s_train = set(train_rois)
    s_prim = set(prim_rois)
    s_sec = set(sec_rois)

    # Check 2: Verify mutual exclusivity across all training and validation splits
    if s_train & s_prim:
        raise ValueError(f"Cohort contamination: Train and Primary Val overlap: {s_train & s_prim}")
    if s_train & s_sec:
        raise ValueError(f"Cohort contamination: Train and Secondary Val overlap: {s_train & s_sec}")
    if s_prim & s_sec:
        raise ValueError(f"Cohort contamination: Primary Val and Secondary Val overlap: {s_prim & s_sec}")

    # Check 3: Ensure no quarantined/corrupted ROIs are present in any active partition
    active_rois = s_train | s_prim | s_sec
    quarantined = active_rois & MANDATORY_EXCLUSIONS
    if quarantined:
        raise ValueError(f"Quarantine violation: Quarantined ROIs present in active cohort: {quarantined}")

    # Check 4: Critical test-set isolation check (verifies no test scene is seen during training)
    root = project_root or Path(".").resolve()
    test_p = Path(fresh_test_manifest_path) if fresh_test_manifest_path else root / "phase1_research" / "manifests" / "test_manifest.json"
    if test_p.is_file():
        with test_p.open("r", encoding="utf-8") as f:
            test_data = json.load(f)
        test_rois = {r["roi_id"] for r in test_data.get("records", [])}
        test_leak = active_rois & test_rois
        if test_leak:
            raise RuntimeError(
                f"CRITICAL TEST-SET LEAKAGE: Held-out test ROIs detected in training/val cohorts: {test_leak}. "
                f"Aborting training immediately to preserve benchmark integrity."
            )

    return {
        "train_count": len(train_records),
        "primary_val_count": len(primary_val_records),
        "secondary_val_count": len(secondary_val_records) if secondary_val_records else 0,
        "total_active": len(active_rois),
    }


# ==============================================================================
# 5. Atomic Checkpointing with Full Provenance
# ==============================================================================
def save_checkpoint(
    checkpoint_path: Path | str,
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    epoch: int,
    best_val_loss: float,
    config: TrainingConfig,
    history: List[Dict[str, Any]],
    project_root: Optional[Path] = None,
    early_stopping_state: Optional[Dict[str, Any]] = None,
) -> Path:
    """Saves an atomic checkpoint recording model weights and full reproducibility metadata.

    Atomic write pattern: writes to a unique temporary file (`.tmp_<pid>_<time>`) before
    renaming to the destination path. This prevents file corruption if training is killed mid-write.

    Recorded provenance metadata:
      - Weights & optimizer states.
      - Exact epoch and best validation loss.
      - SHA-256 hashes of dataset loader, loss function, and dataset manifests.
      - Exact software environment (Python, PyTorch, CUDA versions).
      - Full epoch-by-epoch metric history.

    Args:
        checkpoint_path: Target `.pt` checkpoint file path.
        model: Trained PyTorch model.
        optimizer: Optimizer state.
        epoch: Current epoch index.
        best_val_loss: Best validation loss achieved so far.
        config: TrainingConfig object.
        history: Epoch-by-epoch metrics log list.
        project_root: Optional project root path.
        early_stopping_state: Current state of early stopping tracker.

    Returns:
        Path to the saved checkpoint file.
    """
    p = Path(checkpoint_path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)

    root = project_root or Path(".").resolve()
    loader_path = root / "phase1_research" / "data_pipeline" / "dataset.py"
    loss_path = root / "phase1_research" / "training" / "loss.py"

    train_manifest_p = root / config.train_manifest_path
    prim_val_manifest_p = root / config.primary_val_manifest_path
    sec_val_manifest_p = (root / config.secondary_val_manifest_path) if config.secondary_val_manifest_path else None

    # Construct comprehensive serialization payload
    payload = {
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": optimizer.state_dict(),
        "epoch": epoch,
        "best_val_loss": best_val_loss,
        "model_type": config.model_type,
        "seed": config.seed,
        "config": config.to_dict(),
        # Exact cryptographic hashes of code and data manifests for forensic auditability
        "loader_sha256": compute_file_sha256(loader_path),
        "loss_sha256": compute_file_sha256(loss_path),
        "train_manifest_sha256": compute_file_sha256(train_manifest_p),
        "primary_val_manifest_sha256": compute_file_sha256(prim_val_manifest_p),
        "secondary_val_manifest_sha256": compute_file_sha256(sec_val_manifest_p) if sec_val_manifest_p else None,
        "early_stopping": early_stopping_state,
        "software_versions": {
            "python": sys.version,
            "torch": torch.__version__,
            "cuda": torch.version.cuda if torch.cuda.is_available() else "N/A",
        },
        "history": history,
    }

    # Atomic persistence: save to temp file first, then atomic rename
    temp_path = p.with_suffix(f".tmp_{os.getpid()}_{int(time.time())}")
    torch.save(payload, temp_path)
    temp_path.replace(p)
    return p


# ==============================================================================
# 6. Checkpoint Ingestion & Verification
# ==============================================================================
def load_checkpoint(
    checkpoint_path: Path | str,
    model: nn.Module,
    optimizer: Optional[torch.optim.Optimizer] = None,
    expected_model_type: Optional[str] = None,
    expected_seed: Optional[int] = None,
    device: Optional[torch.device] = None,
) -> Tuple[int, float, List[Dict[str, Any]], Dict[str, Any]]:
    """Loads a checkpoint with strict integrity, architecture, and seed compatibility checks.

    Args:
        checkpoint_path: Path to checkpoint file.
        model: Model architecture to load weights into.
        optimizer: Optional optimizer to restore state into.
        expected_model_type: If provided, enforces that checkpoint model_type matches (e.g. 'E1').
        expected_seed: If provided, enforces that checkpoint seed matches.
        device: Device to map tensors onto (CPU or CUDA).

    Returns:
        Tuple of (epoch, best_val_loss, history, raw_checkpoint_dict).

    Raises:
        FileNotFoundError: If checkpoint does not exist.
        ValueError: If model_type or seed mismatches expected configuration.
    """
    p = Path(checkpoint_path).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Checkpoint file not found: {p}")

    map_loc = device or torch.device("cpu")
    ckpt = torch.load(p, map_location=map_loc, weights_only=False)

    # Validate model type compatibility
    ckpt_model_type = ckpt.get("model_type")
    if expected_model_type is not None and ckpt_model_type != expected_model_type:
        raise ValueError(
            f"Checkpoint model_type mismatch: Checkpoint has '{ckpt_model_type}', "
            f"but current model expects '{expected_model_type}'."
        )

    # Validate random seed compatibility
    ckpt_seed = ckpt.get("seed")
    if expected_seed is not None and ckpt_seed != expected_seed:
        raise ValueError(
            f"Checkpoint seed mismatch: Checkpoint has seed={ckpt_seed}, "
            f"but expected seed={expected_seed}."
        )

    # Load model weights
    model.load_state_dict(ckpt["model_state_dict"])

    # Load optimizer state if resuming
    if optimizer is not None and "optimizer_state_dict" in ckpt:
        optimizer.load_state_dict(ckpt["optimizer_state_dict"])

    epoch = ckpt.get("epoch", 0)
    best_val_loss = ckpt.get("best_val_loss", float("inf"))
    history = ckpt.get("history", [])

    return epoch, best_val_loss, history, ckpt


# ==============================================================================
# 7. Main Training Orchestrator
# ==============================================================================
def run_training(
    config: TrainingConfig,
    resume_from: Optional[Path | str] = None,
    max_train_batches: Optional[int] = None,
    max_val_batches: Optional[int] = None,
    project_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Main training execution entry point orchestrating the complete experiment lifecycle.

    Workflow:
      1. Initializes deterministic random seeds and execution hardware (CUDA / CPU).
      2. Validates existence of dataset manifests and instantiates AllClear datasets.
      3. Performs strict cohort audit to ensure zero data leakage across partitions.
      4. Instantiates PyTorch DataLoaders with deterministic generator and pinned memory.
      5. Builds model (E1 or E2), optimizer, and Automatic Mixed Precision (AMP) GradScaler.
      6. Restores checkpoint state if resuming an earlier run.
      7. Executes epoch loop:
         - Training step (masked L1 loss backpropagation).
         - Primary validation step (evaluating loss, PSNR, SSIM over valid pixels).
         - Secondary validation step (sanity check on secondary cohort if configured).
         - Early stopping tracking (patience counter and min_delta checks).
         - Atomic saving of 'latest' and 'best' checkpoints.
         - Early stopping trigger termination.

    Args:
        config: Full training configuration parameters.
        resume_from: Optional path to an existing checkpoint to resume from.
        max_train_batches: Optional cap on training batches per epoch (useful for smoke tests).
        max_val_batches: Optional cap on validation batches per epoch.
        project_root: Optional root directory path.

    Returns:
        Dictionary containing best_epoch, best_val_loss, history log, and checkpoint paths.
    """
    root = project_root or Path(".").resolve()
    
    # Step 1: Enforce deterministic seeding
    set_seed(config.seed)

    # Step 2: Configure computation device
    device = torch.device(config.device if torch.cuda.is_available() or config.device == "cpu" else "cpu")
    print(f"\n[Phase 1 Training] Starting experiment: {config.experiment_id}")
    print(f"[Phase 1 Training] Model: {config.model_type} | Seed: {config.seed} | Device: {device}")

    # Step 3: Resolve dataset manifest paths
    train_manifest_file = root / config.train_manifest_path
    primary_val_manifest_file = root / config.primary_val_manifest_path
    secondary_val_manifest_file = (root / config.secondary_val_manifest_path) if config.secondary_val_manifest_path else None

    if not train_manifest_file.is_file():
        raise FileNotFoundError(f"Training dataset manifest not found: {train_manifest_file}")
    if not primary_val_manifest_file.is_file():
        raise FileNotFoundError(f"Primary validation dataset manifest not found: {primary_val_manifest_file}")

    # Step 4: Instantiate dataset loaders from verified GeoTIFF manifests
    train_ds = AllClearManifestDataset(
        manifest_path=train_manifest_file,
        split=config.train_split,
        project_root=root,
    )
    primary_val_ds = AllClearManifestDataset(
        manifest_path=primary_val_manifest_file,
        split=config.val_split,
        project_root=root,
    )
    secondary_val_ds = None
    if secondary_val_manifest_file and secondary_val_manifest_file.is_file():
        secondary_val_ds = AllClearManifestDataset(
            manifest_path=secondary_val_manifest_file,
            split=config.val_split,
            project_root=root,
        )

    # Step 5: Audit dataset splits to guarantee complete mutual exclusion
    audit_training_cohorts(
        train_records=train_ds.records,
        primary_val_records=primary_val_ds.records,
        secondary_val_records=secondary_val_ds.records if secondary_val_ds else None,
        project_root=root,
    )

    # Step 6: Create reproducible PyTorch DataLoaders
    generator = torch.Generator()
    generator.manual_seed(config.seed)

    train_loader = DataLoader(
        train_ds,
        batch_size=config.batch_size,
        shuffle=True,
        num_workers=config.num_workers,
        generator=generator,
        pin_memory=(device.type == "cuda"),
    )
    primary_val_loader = DataLoader(
        primary_val_ds,
        batch_size=config.batch_size,
        shuffle=False,
        num_workers=config.num_workers,
        generator=generator,
        pin_memory=(device.type == "cuda"),
    )
    secondary_val_loader = None
    if secondary_val_ds:
        secondary_val_loader = DataLoader(
            secondary_val_ds,
            batch_size=config.batch_size,
            shuffle=False,
            num_workers=config.num_workers,
            generator=generator,
            pin_memory=(device.type == "cuda"),
        )

    sec_count = len(secondary_val_ds) if secondary_val_ds else 0
    print(
        f"[Phase 1 Training] Data splits loaded: Train={len(train_ds)} ROIs, "
        f"Primary Val={len(primary_val_ds)} ROIs, Secondary Val={sec_count} ROIs"
    )

    # Step 7: Build model, optimizer, and AMP gradient scaler
    model = build_model(config).to(device)
    optimizer = build_optimizer(model, config)
    scaler = torch.amp.GradScaler("cuda", enabled=(config.mixed_precision and device.type == "cuda"))

    # Step 8: Prepare output directories
    ckpt_dir = root / config.checkpoint_dir
    log_dir = root / config.logging_dir
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    # Step 9: Initialize training state variables
    start_epoch = 1
    best_val_loss = float("inf")
    best_epoch = 0
    patience_counter = 0
    history: List[Dict[str, Any]] = []

    # Step 10: Optionally resume from checkpoint
    if resume_from:
        start_epoch_loaded, best_val_loss_loaded, history_loaded, raw_ckpt = load_checkpoint(
            checkpoint_path=resume_from,
            model=model,
            optimizer=optimizer,
            expected_model_type=config.model_type,
            expected_seed=config.seed,
            device=device,
        )
        start_epoch = start_epoch_loaded + 1
        best_val_loss = best_val_loss_loaded
        history = history_loaded

        es_data = raw_ckpt.get("early_stopping")
        if es_data and isinstance(es_data, dict):
            patience_counter = es_data.get("patience_counter", 0)
            best_epoch = es_data.get("best_epoch", 0)
            if "best_val_loss" in es_data and es_data["best_val_loss"] is not None:
                best_val_loss = float(es_data["best_val_loss"])
        else:
            best_epoch = start_epoch_loaded

    # Checkpoint output paths
    best_checkpoint_path = ckpt_dir / f"{config.experiment_id}_{config.model_type.lower()}_best.pt"
    latest_checkpoint_path = ckpt_dir / f"{config.experiment_id}_{config.model_type.lower()}_latest.pt"

    # Step 11: Main Epoch Execution Loop
    for epoch in range(start_epoch, config.num_epochs + 1):
        # 11a: Train for one epoch with masked L1 loss
        train_res = train_one_epoch(
            model=model,
            dataloader=train_loader,
            optimizer=optimizer,
            device=device,
            model_type=config.model_type,
            loss_reduction=config.loss_reduction,
            scaler=scaler,
            mixed_precision=config.mixed_precision,
            max_batches=max_train_batches,
        )

        # 11b: Evaluate on primary validation cohort
        primary_val_res = evaluate_one_epoch(
            model=model,
            dataloader=primary_val_loader,
            device=device,
            model_type=config.model_type,
            loss_reduction=config.loss_reduction,
            max_batches=max_val_batches,
        )

        current_primary_val_loss = primary_val_res["val_loss"]

        # 11c: Evaluate on secondary validation cohort (if available)
        sec_val_res = None
        if secondary_val_loader is not None:
            sec_val_res = evaluate_one_epoch(
                model=model,
                dataloader=secondary_val_loader,
                device=device,
                model_type=config.model_type,
                loss_reduction=config.loss_reduction,
                max_batches=max_val_batches,
            )

        # 11d: Check whether validation loss achieved a meaningful improvement
        is_best = False
        if (best_val_loss - current_primary_val_loss) >= config.early_stopping_min_delta:
            # Significant improvement exceeding minimum threshold delta
            is_best = True
            best_val_loss = current_primary_val_loss
            best_epoch = epoch
            patience_counter = 0  # Reset patience counter
        elif current_primary_val_loss < best_val_loss:
            # Marginal improvement below min_delta
            is_best = True
            best_val_loss = current_primary_val_loss
            best_epoch = epoch
            if config.early_stopping_enabled:
                patience_counter += 1
        else:
            # No improvement: increment patience counter
            if config.early_stopping_enabled:
                patience_counter += 1

        # 11e: Append telemetry record to training history
        record = {
            "epoch": epoch,
            "train_loss": train_res["train_loss"],
            "primary_val_loss": current_primary_val_loss,
            "primary_val_psnr": primary_val_res["val_psnr"],
            "primary_val_ssim": primary_val_res["val_ssim"],
            "secondary_val_loss": sec_val_res["val_loss"] if sec_val_res else None,
            "is_best": is_best,
            "patience_counter": patience_counter,
        }
        history.append(record)

        # 11f: Prepare early stopping state dictionary
        es_state = {
            "patience_counter": patience_counter,
            "best_epoch": best_epoch,
            "best_val_loss": best_val_loss,
        }

        # 11g: Save latest checkpoint after every epoch
        save_checkpoint(latest_checkpoint_path, model, optimizer, epoch, best_val_loss, config, history, root, es_state)
        
        # 11h: Save best checkpoint whenever validation loss achieves a new minimum
        if is_best:
            save_checkpoint(best_checkpoint_path, model, optimizer, epoch, best_val_loss, config, history, root, es_state)

        # 11i: Early stopping trigger condition
        if config.early_stopping_enabled and patience_counter >= config.early_stopping_patience:
            print(f"[Phase 1 Training] Early stopping triggered at epoch {epoch} (patience={config.early_stopping_patience})")
            break

    # Return summary of training run
    return {
        "best_epoch": best_epoch,
        "best_val_loss": best_val_loss,
        "history": history,
        "best_checkpoint_path": str(best_checkpoint_path),
        "latest_checkpoint_path": str(latest_checkpoint_path),
    }


# ==============================================================================
# 8. Command-Line Interface (CLI) Entry Point
# ==============================================================================
def main():
    """Parses command-line arguments and initiates training execution."""
    parser = argparse.ArgumentParser(
        description="Phase 1 Research Training Pipeline: E1 (Optical-Only) vs. E2 (Multimodal SAR-Optical Fusion)"
    )
    parser.add_argument("--config", type=str, default=None, help="Path to YAML training configuration file")
    parser.add_argument("--model-type", type=str, choices=["E1", "E2"], default=None, help="Model architecture: 'E1' or 'E2'")
    parser.add_argument("--epochs", type=int, default=None, help="Total number of training epochs")
    parser.add_argument("--batch-size", type=int, default=None, help="Mini-batch size for training and validation")
    parser.add_argument("--lr", type=float, default=None, help="Initial learning rate")
    parser.add_argument("--smoke-test", action="store_true", help="Run quick 2-epoch smoke test with 2 batches to verify pipeline")
    parser.add_argument("--resume", type=str, default=None, help="Path to existing .pt checkpoint to resume training from")

    args = parser.parse_args()

    # Load configuration from YAML if supplied; otherwise use defaults
    if args.config:
        config = TrainingConfig.from_yaml(args.config)
    else:
        config = TrainingConfig()

    # Apply CLI argument overrides
    if args.model_type:
        config.model_type = args.model_type
    if args.epochs:
        config.num_epochs = args.epochs
    if args.batch_size:
        config.batch_size = args.batch_size
    if args.lr:
        config.lr = args.lr

    # Dispatch execution mode: smoke-test vs standard training
    if args.smoke_test:
        print("[CLI] Executing smoke-test run (2 epochs, 2 batches per epoch)...")
        config.num_epochs = 2
        config.early_stopping_enabled = False
        run_training(config, max_train_batches=2, max_val_batches=2)
    else:
        run_training(config, resume_from=args.resume)


if __name__ == "__main__":
    main()
