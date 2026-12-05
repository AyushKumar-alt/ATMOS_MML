"""Core model inference engine for E1 and E2 architectures."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Literal, Optional, Tuple, Union
import numpy as np
import torch
import torch.nn as nn

from phase1_research.models import OpticalOnlyUNet, MultimodalFusionUNet
from phase2_inference.inference.tiler import SlidingWindowTiler


def load_model_from_checkpoint(
    checkpoint_path: Path | str,
    model_type: Literal["E1", "E2"],
    device: torch.device,
) -> Tuple[nn.Module, dict]:
    """Loads and returns an E1 or E2 model from a saved checkpoint."""
    p = Path(checkpoint_path).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Checkpoint file not found: {p}")

    ckpt = torch.load(p, map_location=device, weights_only=False)

    ckpt_type = ckpt.get("model_type")
    if ckpt_type and ckpt_type != model_type:
        raise ValueError(
            f"Checkpoint model_type mismatch: expected '{model_type}', but checkpoint contains '{ckpt_type}'"
        )

    if model_type == "E1":
        model = OpticalOnlyUNet(in_channels=13, out_channels=13)
    elif model_type == "E2":
        model = MultimodalFusionUNet(sar_channels=2, optical_channels=13, out_channels=13)
    else:
        raise ValueError(f"Unknown model_type '{model_type}'")

    state_dict = ckpt.get("model_state_dict", ckpt)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()

    metadata = {
        "epoch": ckpt.get("epoch"),
        "best_val_loss": ckpt.get("best_val_loss"),
        "seed": ckpt.get("seed"),
        "model_type": model_type,
    }
    return model, metadata


class CloudRemovalPredictor:
    """Predictor engine managing model inference and spatial tiling."""

    def __init__(
        self,
        checkpoint_e1: Optional[Path | str] = None,
        checkpoint_e2: Optional[Path | str] = None,
        device: Optional[Union[str, torch.device]] = None,
        tile_size: int = 256,
        stride: int = 128,
        blend_mode: str = "hann",
    ) -> None:
        if device is None or device == "auto":
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        self.model_e1: Optional[nn.Module] = None
        self.model_e2: Optional[nn.Module] = None
        self.meta_e1: Optional[dict] = None
        self.meta_e2: Optional[dict] = None

        if checkpoint_e1:
            self.model_e1, self.meta_e1 = load_model_from_checkpoint(checkpoint_e1, "E1", self.device)
        if checkpoint_e2:
            self.model_e2, self.meta_e2 = load_model_from_checkpoint(checkpoint_e2, "E2", self.device)

        self.tiler = SlidingWindowTiler(tile_size=tile_size, stride=stride, blend_mode=blend_mode)

    def predict_tile(
        self,
        optical_tile: np.ndarray,
        sar_tile: Optional[np.ndarray] = None,
        model_name: Literal["e1", "e2"] = "e1",
    ) -> np.ndarray:
        """Runs inference on a single [C, 256, 256] tile."""
        with torch.no_grad():
            opt_tensor = torch.from_numpy(optical_tile).unsqueeze(0).to(self.device, dtype=torch.float32)

            if model_name.lower() == "e1":
                if self.model_e1 is None:
                    raise RuntimeError("E1 model is not loaded in Predictor.")
                pred = self.model_e1(opt_tensor)
            elif model_name.lower() == "e2":
                if self.model_e2 is None:
                    raise RuntimeError("E2 model is not loaded in Predictor.")
                if sar_tile is None:
                    raise ValueError("SAR tile is required for E2 inference.")
                sar_tensor = torch.from_numpy(sar_tile).unsqueeze(0).to(self.device, dtype=torch.float32)
                pred = self.model_e2(opt_tensor, sar_tensor)
            else:
                raise ValueError(f"Unknown model_name '{model_name}'. Must be 'e1' or 'e2'.")

            return pred.squeeze(0).cpu().numpy().astype(np.float32)

    def predict_raster(
        self,
        optical: np.ndarray,
        sar: Optional[np.ndarray] = None,
        model_name: Literal["e1", "e2"] = "e1",
    ) -> np.ndarray:
        """Predicts full optical scene using sliding-window tiling and blending."""
        predict_fn = lambda o, s: self.predict_tile(o, s, model_name=model_name)
        return self.tiler.predict_tiled(predict_fn, optical, sar)

