"""Service for generating, caching, and serving multi-panel research imagery and spectral bands."""

import io
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.cm as cm
import numpy as np
from PIL import Image
import torch

from .config import (
    ALLOWED_IMAGE_TYPES,
    AUTHORITATIVE_TEST_ROIS,
    E1_CHECKPOINT_PATH,
    E2_CHECKPOINT_PATH,
    PANELS_CACHE_DIR,
    REPO_ROOT,
    S2_BAND_NAMES,
    SAR_BAND_NAMES,
    TEST_MANIFEST_PATH,
)
from phase1_research.data_pipeline import AllClearManifestDataset
from phase1_research.evaluation.evaluate import RGB_INDICES, load_evaluation_model, to_rgb_display

PANEL_CACHE_VERSION = "2"


class PanelService:
    """Manages generation and caching of 5-panel research imagery and spectral bands."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._dataset: Optional[AllClearManifestDataset] = None
        self._roi_index_map: Optional[Dict[str, int]] = None
        self._model_e1: Optional[torch.nn.Module] = None
        self._model_e2: Optional[torch.nn.Module] = None

    def _ensure_dataset(self) -> AllClearManifestDataset:
        """Lazy load the authoritative fresh-test dataset."""
        if self._dataset is None:
            if not TEST_MANIFEST_PATH.is_file():
                raise FileNotFoundError(f"Missing test manifest: {TEST_MANIFEST_PATH}")
            self._dataset = AllClearManifestDataset(
                manifest_path=str(TEST_MANIFEST_PATH),
                split="test",
                project_root=str(REPO_ROOT),
            )
            self._roi_index_map = {
                str(sample["record"]["roi_id"]): index
                for index, sample in enumerate(self._dataset.resolved_samples)
            }
        return self._dataset

    def _ensure_models(self) -> Tuple[torch.nn.Module, torch.nn.Module]:
        """Lazy load and freeze E1 and E2 models for evaluation inference."""
        if self._model_e1 is None or self._model_e2 is None:
            m1, _, _ = load_evaluation_model(
                checkpoint_path=str(E1_CHECKPOINT_PATH),
                model_type="E1",
                device=self._device,
            )
            m2, _, _ = load_evaluation_model(
                checkpoint_path=str(E2_CHECKPOINT_PATH),
                model_type="E2",
                device=self._device,
            )
            m1.eval()
            m2.eval()
            self._model_e1 = m1
            self._model_e2 = m2
        return self._model_e1, self._model_e2

    def ensure_roi_panels(self, roi_id: str) -> Path:
        """Generate and cache all image panels for an authoritative ROI if not already cached."""
        if roi_id not in AUTHORITATIVE_TEST_ROIS:
            raise ValueError(f"Unknown ROI '{roi_id}'")

        roi_cache_dir = PANELS_CACHE_DIR / roi_id
        roi_cache_dir.mkdir(parents=True, exist_ok=True)
        cached_panels = [
            "cloudy_rgb.png",
            "sar_composite.png",
            "sar_vv.png",
            "sar_vh.png",
            "target_rgb.png",
            "e1_rgb.png",
            "e2_rgb.png",
            "valid_mask.png",
            "e1_error.png",
            "e2_error.png",
            "diff_error.png",
        ]
        cached_panels.extend(
            f"{source}_{band}.png"
            for source in ("cloudy", "target", "e1", "e2")
            for band in S2_BAND_NAMES
        )
        cache_version_path = roi_cache_dir / "cache_version.txt"
        cache_is_current = (
            cache_version_path.is_file()
            and cache_version_path.read_text(encoding="utf-8").strip() == PANEL_CACHE_VERSION
            and all((roi_cache_dir / panel).is_file() for panel in cached_panels)
        )
        if cache_is_current:
            return roi_cache_dir

        with self._lock:
            # Recheck after acquiring lock
            cache_is_current = (
                cache_version_path.is_file()
                and cache_version_path.read_text(encoding="utf-8").strip() == PANEL_CACHE_VERSION
                and all((roi_cache_dir / panel).is_file() for panel in cached_panels)
            )
            if cache_is_current:
                return roi_cache_dir

            ds = self._ensure_dataset()
            idx = self._roi_index_map.get(roi_id)
            if idx is None:
                raise ValueError(f"ROI '{roi_id}' not found in manifest dataset")

            sample = ds[idx]
            cloudy_tensor = sample["cloudy"]  # [13, 256, 256]
            sar_tensor = sample["sar"]        # [2, 256, 256]
            target_tensor = sample["target"]  # [13, 256, 256]
            mask_2d = sample["target_valid_mask"].numpy()[0]  # [256, 256]

            # Run inference through frozen models
            m1, m2 = self._ensure_models()
            with torch.inference_mode():
                c_in = cloudy_tensor.unsqueeze(0).to(self._device)
                s_in = sar_tensor.unsqueeze(0).to(self._device)
                p1_tensor = m1(c_in).squeeze(0).cpu()
                p2_tensor = m2(c_in, s_in).squeeze(0).cpu()

            cloudy_np = cloudy_tensor.numpy()
            sar_np = sar_tensor.numpy()
            target_np = target_tensor.numpy()
            p1_np = np.clip(p1_tensor.numpy(), 0.0, 1.0)
            p2_np = np.clip(p2_tensor.numpy(), 0.0, 1.0)

            # 1. Cloudy Optical RGB (clip / 0.35)
            cld_rgb = (to_rgb_display(cloudy_np) * 255).astype(np.uint8)
            Image.fromarray(cld_rgb).save(roi_cache_dir / "cloudy_rgb.png", format="PNG")

            # 2. SAR Composite (R: VV, G: VH, B: normalized VV-VH difference)
            vv = np.clip(sar_np[0], 0.0, 1.0)
            vh = np.clip(sar_np[1], 0.0, 1.0)
            ratio = np.clip(vv - vh, 0.0, 1.0)
            sar_rgb = (np.stack([vv, vh, ratio], axis=-1) * 255).astype(np.uint8)
            Image.fromarray(sar_rgb).save(roi_cache_dir / "sar_composite.png", format="PNG")

            # 3. SAR Individual Channels
            Image.fromarray((vv * 255).astype(np.uint8)).save(
                roi_cache_dir / "sar_vv.png", format="PNG"
            )
            Image.fromarray((vh * 255).astype(np.uint8)).save(
                roi_cache_dir / "sar_vh.png", format="PNG"
            )

            # 4. Clear Reference Target RGB
            tar_rgb = (to_rgb_display(target_np) * 255).astype(np.uint8)
            Image.fromarray(tar_rgb).save(roi_cache_dir / "target_rgb.png", format="PNG")

            # 5. E1 Optical-Only Prediction RGB
            e1_rgb = (to_rgb_display(p1_np) * 255).astype(np.uint8)
            Image.fromarray(e1_rgb).save(roi_cache_dir / "e1_rgb.png", format="PNG")

            # 6. E2 Multimodal Prediction RGB
            e2_rgb = (to_rgb_display(p2_np) * 255).astype(np.uint8)
            Image.fromarray(e2_rgb).save(roi_cache_dir / "e2_rgb.png", format="PNG")

            # 7. Target Clear Valid Mask
            mask_img = (mask_2d * 255).astype(np.uint8)
            Image.fromarray(mask_img).save(roi_cache_dir / "valid_mask.png", format="PNG")

            # 8. E1 Absolute Error Map (RGB mean error masked)
            err_e1 = np.abs(p1_np[RGB_INDICES] - target_np[RGB_INDICES]).mean(axis=0) * mask_2d
            colored_e1 = (cm.hot(np.clip(err_e1 / 0.25, 0, 1))[:, :, :3] * 255).astype(np.uint8)
            Image.fromarray(colored_e1).save(roi_cache_dir / "e1_error.png", format="PNG")

            # 9. E2 Absolute Error Map (RGB mean error masked)
            err_e2 = np.abs(p2_np[RGB_INDICES] - target_np[RGB_INDICES]).mean(axis=0) * mask_2d
            colored_e2 = (cm.hot(np.clip(err_e2 / 0.25, 0, 1))[:, :, :3] * 255).astype(np.uint8)
            Image.fromarray(colored_e2).save(roi_cache_dir / "e2_error.png", format="PNG")

            # 10. Difference Error Map (E1 error - E2 error):
            # Positive = E2 error is lower (red); negative = E1 error is lower (blue).
            diff = (err_e1 - err_e2) * mask_2d
            # Normalize to [-0.1, +0.1]
            diff_norm = np.clip((diff + 0.1) / 0.2, 0.0, 1.0)
            diff_colored = (cm.coolwarm(diff_norm)[:, :, :3] * 255).astype(np.uint8)
            Image.fromarray(diff_colored).save(roi_cache_dir / "diff_error.png", format="PNG")

            # 11. Individual Spectral Bands (Cached on demand or pre-cached)
            for b_idx, b_name in enumerate(S2_BAND_NAMES):
                # S2 single bands: normalize by 0.35 or 0.5 for NIR
                scale = 0.5 if b_idx in [7, 8] else 0.35
                
                # Cloudy band
                b_cld = np.clip(cloudy_np[b_idx] / scale, 0.0, 1.0)
                Image.fromarray((b_cld * 255).astype(np.uint8)).save(
                    roi_cache_dir / f"cloudy_{b_name}.png", format="PNG"
                )

                # Target band
                b_tar = np.clip(target_np[b_idx] / scale, 0.0, 1.0)
                Image.fromarray((b_tar * 255).astype(np.uint8)).save(
                    roi_cache_dir / f"target_{b_name}.png", format="PNG"
                )

                # E1 band
                b_e1 = np.clip(p1_np[b_idx] / scale, 0.0, 1.0)
                Image.fromarray((b_e1 * 255).astype(np.uint8)).save(
                    roi_cache_dir / f"e1_{b_name}.png", format="PNG"
                )

                # E2 band
                b_e2 = np.clip(p2_np[b_idx] / scale, 0.0, 1.0)
                Image.fromarray((b_e2 * 255).astype(np.uint8)).save(
                    roi_cache_dir / f"e2_{b_name}.png", format="PNG"
                )

            cache_version_path.write_text(f"{PANEL_CACHE_VERSION}\n", encoding="utf-8")
            return roi_cache_dir

    def get_panel_image_path(self, roi_id: str, image_type: str) -> Optional[Path]:
        """Return the filesystem path to a rendered panel PNG, generating it if needed."""
        if roi_id not in AUTHORITATIVE_TEST_ROIS:
            return None
        if image_type not in ALLOWED_IMAGE_TYPES:
            return None

        roi_dir = self.ensure_roi_panels(roi_id)
        img_path = roi_dir / f"{image_type}.png"
        return img_path if img_path.is_file() else None

    def get_band_image_path(self, roi_id: str, source: str, band_name: str) -> Optional[Path]:
        """Return the path to an individual spectral band PNG."""
        if roi_id not in AUTHORITATIVE_TEST_ROIS:
            return None

        source_lower = source.lower()
        band_upper = band_name.upper()

        if source_lower == "sar":
            if band_upper not in SAR_BAND_NAMES:
                return None
            roi_dir = self.ensure_roi_panels(roi_id)
            img_path = roi_dir / f"sar_{band_upper.lower()}.png"
            return img_path if img_path.is_file() else None

        if source_lower in ["cloudy", "target", "e1", "e2"]:
            if band_upper not in S2_BAND_NAMES:
                return None
            roi_dir = self.ensure_roi_panels(roi_id)
            img_path = roi_dir / f"{source_lower}_{band_upper}.png"
            return img_path if img_path.is_file() else None

        return None

    def get_panels_metadata(self, roi_id: str) -> Dict[str, Any]:
        """Return metadata and panel endpoints for the interactive viewer."""
        if roi_id not in AUTHORITATIVE_TEST_ROIS:
            raise ValueError(f"Unknown ROI '{roi_id}'")

        # Ensure panels are generated and ready
        self.ensure_roi_panels(roi_id)

        base_url = f"/api/research/roi/{roi_id}"

        return {
            "roi_id": roi_id,
            "dimensions": {"width": 256, "height": 256},
            "panels": {
                "cloudy_rgb": f"{base_url}/image/cloudy_rgb",
                "sar_composite": f"{base_url}/image/sar_composite",
                "sar_vv": f"{base_url}/image/sar_vv",
                "sar_vh": f"{base_url}/image/sar_vh",
                "target_rgb": f"{base_url}/image/target_rgb",
                "e1_rgb": f"{base_url}/image/e1_rgb",
                "e2_rgb": f"{base_url}/image/e2_rgb",
                "valid_mask": f"{base_url}/image/valid_mask",
                "e1_error": f"{base_url}/image/e1_error",
                "e2_error": f"{base_url}/image/e2_error",
                "diff_error": f"{base_url}/image/diff_error",
            },
            "available_bands": {
                "s2": list(S2_BAND_NAMES),
                "sar": list(SAR_BAND_NAMES),
            },
            "sources": ["cloudy", "target", "e1", "e2", "sar"],
            "normalization": {
                "s2_rgb": "Sentinel-2 bands B04 (Red), B03 (Green), B02 (Blue), normalized by clip(band / 0.35, 0.0, 1.0)",
                "sar_composite": "Sentinel-1 false-color visualization composite (R: VV, G: VH, B: normalized VV-VH difference; visualization only; E2 input takes two SAR channels: VV and VH)",
                "error_maps": "RGB-averaged mean absolute error (|Prediction - Target|) masked by clear validity mask, colormap: hot (0.0 to 0.25)",
                    "difference_map": "Difference between E1 error and E2 error (|E1 - Target| - |E2 - Target|), colormap: coolwarm. Red = E2 error lower, Blue = E1 error lower",
            },
        }

    def precache_all_authoritative_rois(self) -> None:
        """Pre-generate panels for all 15 authoritative test ROIs."""
        for roi_id in AUTHORITATIVE_TEST_ROIS:
            self.ensure_roi_panels(roi_id)


# Global singleton instance
panel_service = PanelService()
