"""Configuration and path management for ATMOS research platform backend."""

from pathlib import Path
import os
import sys
from typing import Final

# Repository Root (default: grandparent of phase3_atmos_application/backend, overridable via ATMOS_REPO_ROOT)
REPO_ROOT: Final[Path] = Path(
    os.getenv("ATMOS_REPO_ROOT", str(Path(__file__).resolve().parents[2]))
).resolve()

# Ensure repository root is in sys.path regardless of execution directory
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Evaluation directories and artifacts
EVAL_DIR: Final[Path] = Path(
    os.getenv("ATMOS_EVAL_DIR", str(REPO_ROOT / "artifacts" / "evaluation_results"))
)
SUMMARY_JSON_PATH: Final[Path] = EVAL_DIR / "evaluation_summary.json"
PER_ROI_CSV_PATH: Final[Path] = EVAL_DIR / "per_roi_metrics.csv"
VISUALIZATIONS_DIR: Final[Path] = Path(
    os.getenv("ATMOS_VISUALIZATIONS_DIR", str(REPO_ROOT / "artifacts" / "visualizations"))
)
MANIFESTS_DIR: Final[Path] = Path(
    os.getenv("ATMOS_MANIFESTS_DIR", str(REPO_ROOT / "phase1_research" / "manifests"))
)
TEST_MANIFEST_PATH: Final[Path] = MANIFESTS_DIR / "test_manifest.json"
DATASET_MANIFESTS: Final[dict[str, tuple[str, Path]]] = {
    "train": ("Training", MANIFESTS_DIR / "train_manifest.json"),
    "primary_validation": (
        "Primary validation",
        MANIFESTS_DIR / "primary_val_manifest.json",
    ),
    "secondary_validation": (
        "Secondary validation",
        MANIFESTS_DIR / "secondary_val_manifest.json",
    ),
    "held_out_test": ("Held-out test", TEST_MANIFEST_PATH),
}

# Checkpoint paths (loaded strictly in eval mode)
CHECKPOINTS_DIR: Final[Path] = Path(
    os.getenv("ATMOS_CHECKPOINTS_DIR", str(REPO_ROOT / "artifacts" / "checkpoints"))
)
E1_CHECKPOINT_PATH: Final[Path] = (
    CHECKPOINTS_DIR / "phase14g_e1_optical_only_e1_best.pt"
)
E2_CHECKPOINT_PATH: Final[Path] = (
    CHECKPOINTS_DIR / "phase14g_e2_multimodal_fusion_e2_best.pt"
)

# Authoritative 15 Fresh-Test ROI IDs
AUTHORITATIVE_TEST_ROIS: Final[tuple[str, ...]] = (
    "roi206315",
    "roi527310",
    "roi620183",
    "roi14584",
    "roi808758",
    "roi382594",
    "roi778680",
    "roi816908",
    "roi597035",
    "roi142547",
    "roi228824",
    "roi442376",
    "roi793483",
    "roi355334",
    "roi732083",
)

# Authoritative statistical test results (Phase 14G exact df=14 Student's t and Wilcoxon)
AUTHORITATIVE_EXACT_T_P_VALUES: Final[dict[str, float]] = {
    "masked_l1": 0.2229,
    "masked_mse": 0.1840,
    "masked_psnr": 0.1034,
    "masked_ssim": 0.002101,
    "rgb_psnr": 0.3586,
    "rgb_ssim": 0.6361,
}

AUTHORITATIVE_WILCOXON_P_VALUES: Final[dict[str, float]] = {
    "masked_l1": 0.3028,
    "masked_mse": 0.3028,
    "masked_psnr": 0.0833,
    "masked_ssim": 0.001526,
    "rgb_psnr": 0.4887,
    "rgb_ssim": 0.4543,
}

# Image panel cache directory
PANELS_CACHE_DIR: Final[Path] = Path(
    os.getenv(
        "ATMOS_PANELS_CACHE_DIR",
        str(REPO_ROOT / "phase3_atmos_application" / "backend" / "cache" / "panels"),
    )
)

# Band names for Sentinel-2 optical bands (indices 0..12)
S2_BAND_NAMES: Final[tuple[str, ...]] = (
    "B01",
    "B02",
    "B03",
    "B04",
    "B05",
    "B06",
    "B07",
    "B08",
    "B8A",
    "B09",
    "B10",
    "B11",
    "B12",
)

# Band names for Sentinel-1 SAR (indices 0..1)
SAR_BAND_NAMES: Final[tuple[str, ...]] = (
    "VV",
    "VH",
)

# Allowlisted image panel types
ALLOWED_IMAGE_TYPES: Final[tuple[str, ...]] = (
    "cloudy_rgb",
    "sar_composite",
    "sar_vv",
    "sar_vh",
    "target_rgb",
    "e1_rgb",
    "e2_rgb",
    "valid_mask",
    "e1_error",
    "e2_error",
    "diff_error",
)
