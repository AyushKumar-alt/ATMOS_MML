"""Sliding-window tiling, overlap handling, and blending for spatial inference."""

from __future__ import annotations

from typing import Callable, Generator, List, Tuple
import numpy as np
import torch


def generate_window_weights(tile_size: int, blend_mode: str) -> np.ndarray:
    """Generates a 2D weighting window of shape [tile_size, tile_size].

    Supported blend_mode:
    - 'hann': Cell-centered 2D Hann (cosine bell) window.
    - 'linear': Cell-centered 2D triangular (Bartlett) window.
    - 'none' / 'center-crop': Uniform weighting of 1.0.
    """
    mode = blend_mode.lower()
    if mode == "hann":
        w1d = np.sin((np.arange(tile_size) + 0.5) / tile_size * np.pi) ** 2
        w2d = np.outer(w1d, w1d)
        return w2d.astype(np.float32)

    elif mode == "linear":
        w1d = 1.0 - np.abs(np.arange(tile_size) + 0.5 - tile_size / 2.0) / (tile_size / 2.0)
        w2d = np.outer(w1d, w1d)
        return w2d.astype(np.float32)

    elif mode in ("none", "center-crop"):
        return np.ones((tile_size, tile_size), dtype=np.float32)

    else:
        raise ValueError(
            f"Unsupported blend mode '{blend_mode}'. Must be 'hann', 'linear', 'center-crop', or 'none'."
        )


class SlidingWindowTiler:
    """Manages sliding window tile extraction, prediction, and seamless reassembly."""

    def __init__(
        self,
        tile_size: int = 256,
        stride: int = 128,
        blend_mode: str = "hann",
    ) -> None:
        if tile_size <= 0:
            raise ValueError(f"tile_size must be positive, got {tile_size}")
        if stride <= 0 or stride > tile_size:
            raise ValueError(f"stride must be between 1 and tile_size ({tile_size}), got {stride}")

        self.tile_size = tile_size
        self.stride = stride
        self.blend_mode = blend_mode.lower()
        self.weights = generate_window_weights(tile_size, self.blend_mode)

    def compute_pad(self, h: int, w: int) -> Tuple[int, int, int, int]:
        """Computes top, bottom, left, right padding needed to fit tiles."""
        pad_h = 0
        if h < self.tile_size:
            pad_h = self.tile_size - h
        else:
            rem_h = (h - self.tile_size) % self.stride
            if rem_h != 0:
                pad_h = self.stride - rem_h

        pad_w = 0
        if w < self.tile_size:
            pad_w = self.tile_size - w
        else:
            rem_w = (w - self.tile_size) % self.stride
            if rem_w != 0:
                pad_w = self.stride - rem_w

        return 0, pad_h, 0, pad_w

    def predict_tiled(
        self,
        predict_fn: Callable[[np.ndarray, np.ndarray | None], np.ndarray],
        optical: np.ndarray,
        sar: np.ndarray | None = None,
    ) -> np.ndarray:
        """Executes tiled prediction over arbitrary-sized optical and optional SAR rasters.

        Args:
            predict_fn: Function that receives (opt_tile [13, 256, 256], sar_tile [2, 256, 256] or None)
                        and returns pred_tile [13, 256, 256].
            optical: Normalized optical array [13, H, W].
            sar: Optional normalized SAR array [2, H, W].

        Returns:
            Assembled prediction array [13, H, W] in [0.0, 1.0].
        """
        c_opt, orig_h, orig_w = optical.shape
        top, bottom, left, right = self.compute_pad(orig_h, orig_w)

        # Pad arrays if needed
        if bottom > 0 or right > 0:
            padded_opt = np.pad(optical, ((0, 0), (top, bottom), (left, right)), mode="reflect")
            padded_sar = (
                np.pad(sar, ((0, 0), (top, bottom), (left, right)), mode="reflect")
                if sar is not None
                else None
            )
        else:
            padded_opt = optical
            padded_sar = sar

        _, padded_h, padded_w = padded_opt.shape

        accum = np.zeros((c_opt, padded_h, padded_w), dtype=np.float64)
        weight_sum = np.zeros((padded_h, padded_w), dtype=np.float64)

        y_steps = list(range(0, padded_h - self.tile_size + 1, self.stride))
        x_steps = list(range(0, padded_w - self.tile_size + 1, self.stride))

        if y_steps[-1] + self.tile_size < padded_h:
            y_steps.append(padded_h - self.tile_size)
        if x_steps[-1] + self.tile_size < padded_w:
            x_steps.append(padded_w - self.tile_size)

        weights = self.weights.astype(np.float64)

        for y in y_steps:
            for x in x_steps:
                opt_tile = padded_opt[:, y : y + self.tile_size, x : x + self.tile_size]
                sar_tile = (
                    padded_sar[:, y : y + self.tile_size, x : x + self.tile_size]
                    if padded_sar is not None
                    else None
                )

                pred_tile = predict_fn(opt_tile, sar_tile).astype(np.float64)

                if self.blend_mode == "none":
                    accum[:, y : y + self.tile_size, x : x + self.tile_size] = pred_tile
                    weight_sum[y : y + self.tile_size, x : x + self.tile_size] = 1.0
                else:
                    for ch in range(c_opt):
                        accum[ch, y : y + self.tile_size, x : x + self.tile_size] += (
                            pred_tile[ch] * weights
                        )
                    weight_sum[y : y + self.tile_size, x : x + self.tile_size] += weights

        valid_weights = np.where(weight_sum > 0, weight_sum, 1.0)
        output = accum / valid_weights[np.newaxis, :, :]

        unpadded = output[:, :orig_h, :orig_w]
        return np.clip(unpadded, 0.0, 1.0).astype(np.float32)
