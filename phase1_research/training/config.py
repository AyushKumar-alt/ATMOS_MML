"""Phase 1 Research Training Configuration Module.

Provides configuration dataclasses and YAML parsing for reproducible E1 and E2
training pipelines.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


def compute_file_sha256(path: Path | str) -> str:
    """Computes SHA256 checksum for a file if it exists."""
    p = Path(path)
    if not p.is_file():
        return "FILE_NOT_FOUND"
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class TrainingConfig:
    """Authoritative Configuration for Phase 1 Training Pipelines."""

    experiment_id: str = "phase1_research_e1"
    model_type: str = "E1"  # "E1" (Optical-only) or "E2" (SAR-Optical Fusion)
    train_manifest_path: str = "phase1_research/manifests/train_manifest.json"
    primary_val_manifest_path: str = "phase1_research/manifests/primary_val_manifest.json"
    secondary_val_manifest_path: Optional[str] = "phase1_research/manifests/secondary_val_manifest.json"
    train_split: str = "train"
    val_split: str = "primary_validation"
    batch_size: int = 4
    num_epochs: int = 200
    lr: float = 1e-4
    weight_decay: float = 1e-4
    optimizer_type: str = "Adam"  # "Adam" or "AdamW"
    seed: int = 42
    num_workers: int = 0
    checkpoint_dir: str = "artifacts/checkpoints/e1_optical_only"
    logging_dir: str = "logs/e1_optical_only"
    device: str = "cuda:0"
    mixed_precision: bool = False
    loss_reduction: str = "mean"

    # Early stopping settings
    early_stopping_enabled: bool = True
    early_stopping_patience: int = 25
    early_stopping_min_delta: float = 0.0001
    early_stopping_monitor: str = "primary_val_loss"
    early_stopping_mode: str = "min"

    # Architectural metadata
    in_channels_optical: int = 13
    in_channels_sar: int = 2
    out_channels: int = 13
    image_size: int = 256

    def __post_init__(self):
        if self.model_type not in ("E1", "E2"):
            raise ValueError(f"Invalid model_type '{self.model_type}'. Expected 'E1' or 'E2'.")
        if self.loss_reduction not in ("mean", "pooled"):
            raise ValueError(f"Invalid loss_reduction '{self.loss_reduction}'. Expected 'mean' or 'pooled'.")
        if self.optimizer_type not in ("Adam", "AdamW"):
            raise ValueError(f"Invalid optimizer_type '{self.optimizer_type}'. Expected 'Adam' or 'AdamW'.")
        if self.train_split != "train":
            raise ValueError(f"Invalid train_split '{self.train_split}'. Training on non-training split is strictly forbidden.")

        # Fresh test-set isolation check
        for p_name, p_val in [
            ("train_manifest_path", self.train_manifest_path),
            ("primary_val_manifest_path", self.primary_val_manifest_path),
            ("secondary_val_manifest_path", self.secondary_val_manifest_path),
        ]:
            if p_val and ("fresh_test" in Path(p_val).name.lower() or "test_manifest" in Path(p_val).name.lower()):
                raise ValueError(
                    f"Test-set isolation violation: {p_name} points to test manifest '{p_val}'! "
                    "Test data must never be accessed during training or validation."
                )

    def to_dict(self) -> Dict[str, Any]:
        """Converts configuration to standard dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> TrainingConfig:
        """Instantiates TrainingConfig from a dictionary, ignoring extraneous keys."""
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)

    @classmethod
    def from_yaml(cls, yaml_path: Path | str) -> TrainingConfig:
        """Loads configuration from YAML file."""
        p = Path(yaml_path)
        if not p.is_file():
            raise FileNotFoundError(f"Configuration file not found: {p}")
        with p.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls.from_dict(data)

    def to_yaml(self, yaml_path: Path | str) -> None:
        """Writes configuration to YAML file."""
        p = Path(yaml_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as f:
            yaml.safe_dump(self.to_dict(), f, sort_keys=False)

