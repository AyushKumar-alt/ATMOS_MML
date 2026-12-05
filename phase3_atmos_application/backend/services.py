"""Research artifact loading, validation, and retrieval services."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

from .config import (
    AUTHORITATIVE_EXACT_T_P_VALUES,
    AUTHORITATIVE_TEST_ROIS,
    AUTHORITATIVE_WILCOXON_P_VALUES,
    DATASET_MANIFESTS,
    PER_ROI_CSV_PATH,
    SUMMARY_JSON_PATH,
    TEST_MANIFEST_PATH,
    VISUALIZATIONS_DIR,
)
from .schemas import (
    CheckpointInfo,
    DatasetOverview,
    DatasetROI,
    DatasetSplit,
    HealthResponse,
    MetricAggregate,
    PairedTestResult,
    PooledAggregates,
    ResearchSummary,
    ROIDetail,
    ROIListItem,
)


class EvaluationDataService:
    """Service for loading and querying Phase 14G evaluation artifacts."""

    def __init__(self) -> None:
        self._summary_cache: Optional[Dict[str, Any]] = None
        self._df_cache: Optional[pd.DataFrame] = None
        self._manifest_cache: Optional[Dict[str, Dict[str, Any]]] = None

    def check_artifacts_ready(self) -> bool:
        """Verify that all authoritative evaluation artifacts exist."""
        return (
            SUMMARY_JSON_PATH.is_file()
            and PER_ROI_CSV_PATH.is_file()
            and TEST_MANIFEST_PATH.is_file()
            and VISUALIZATIONS_DIR.is_dir()
        )

    def load_summary(self) -> Dict[str, Any]:
        """Load and cache the evaluation summary JSON."""
        if self._summary_cache is None:
            if not SUMMARY_JSON_PATH.is_file():
                raise FileNotFoundError(f"Missing summary JSON: {SUMMARY_JSON_PATH}")
            with open(SUMMARY_JSON_PATH, "r", encoding="utf-8") as f:
                self._summary_cache = json.load(f)
        return self._summary_cache

    def load_per_roi_df(self) -> pd.DataFrame:
        """Load and cache the per-ROI metrics CSV."""
        if self._df_cache is None:
            if not PER_ROI_CSV_PATH.is_file():
                raise FileNotFoundError(f"Missing per-ROI CSV: {PER_ROI_CSV_PATH}")
            df = pd.read_csv(PER_ROI_CSV_PATH)
            # Ensure string roi_id
            df["roi_id"] = df["roi_id"].astype(str)
            self._df_cache = df
        return self._df_cache

    def load_manifest_records(self) -> Dict[str, Dict[str, Any]]:
        """Load and index the test manifest records by ROI ID."""
        if self._manifest_cache is None:
            records_map: Dict[str, Dict[str, Any]] = {}
            if TEST_MANIFEST_PATH.is_file():
                with open(TEST_MANIFEST_PATH, "r", encoding="utf-8") as f:
                    manifest = json.load(f)
                    for rec in manifest.get("records", []):
                        records_map[str(rec.get("roi_id"))] = rec
            self._manifest_cache = records_map
        return self._manifest_cache

    def get_research_summary(self) -> ResearchSummary:
        """Return the validated research summary Pydantic model."""
        raw = self.load_summary()

        macro_aggs: Dict[str, MetricAggregate] = {}
        for metric_name, agg_dict in raw.get("macro_aggregates", {}).items():
            macro_aggs[metric_name] = MetricAggregate(**agg_dict)

        paired_tests: Dict[str, PairedTestResult] = {}
        for metric_name, test_dict in raw.get("paired_statistical_tests", {}).items():
            parsed_dict = dict(test_dict)
            # Use exact authoritative Student's t and Wilcoxon p-values
            if metric_name in AUTHORITATIVE_EXACT_T_P_VALUES:
                parsed_dict["paired_t_p_value"] = AUTHORITATIVE_EXACT_T_P_VALUES[metric_name]
            if metric_name in AUTHORITATIVE_WILCOXON_P_VALUES:
                parsed_dict["wilcoxon_p_value"] = AUTHORITATIVE_WILCOXON_P_VALUES[metric_name]
            paired_tests[metric_name] = PairedTestResult(**parsed_dict)

        pooled_raw = raw.get("pooled_aggregates", {})
        pooled = PooledAggregates(
            total_valid_pixel_elements=int(pooled_raw.get("total_valid_pixel_elements", 0)),
            e1_pooled_l1=float(pooled_raw.get("e1_pooled_l1", 0.0)),
            e2_pooled_l1=float(pooled_raw.get("e2_pooled_l1", 0.0)),
            delta_pooled_l1=float(pooled_raw.get("delta_pooled_l1", 0.0)),
            e1_pooled_mse=float(pooled_raw.get("e1_pooled_mse", 0.0)),
            e2_pooled_mse=float(pooled_raw.get("e2_pooled_mse", 0.0)),
            delta_pooled_mse=float(pooled_raw.get("delta_pooled_mse", 0.0)),
            e1_pooled_psnr=float(pooled_raw.get("e1_pooled_psnr", 0.0)),
            e2_pooled_psnr=float(pooled_raw.get("e2_pooled_psnr", 0.0)),
            delta_pooled_psnr=float(pooled_raw.get("delta_pooled_psnr", 0.0)),
        )

        cp_e1_raw = raw.get("checkpoint_e1", {})
        checkpoint_e1 = CheckpointInfo(
            model_type=str(cp_e1_raw.get("model_type", "optical_unet")),
            epoch=int(cp_e1_raw.get("epoch", 0)),
            best_val_loss=float(cp_e1_raw.get("best_val_loss", 0.0)),
            seed=int(cp_e1_raw.get("seed", 42)),
            parameter_count=int(cp_e1_raw.get("parameter_count", 0)),
            checkpoint_sha256=cp_e1_raw.get("checkpoint_sha256"),
        )

        cp_e2_raw = raw.get("checkpoint_e2", {})
        checkpoint_e2 = CheckpointInfo(
            model_type=str(cp_e2_raw.get("model_type", "sar_optical_fusion_unet")),
            epoch=int(cp_e2_raw.get("epoch", 0)),
            best_val_loss=float(cp_e2_raw.get("best_val_loss", 0.0)),
            seed=int(cp_e2_raw.get("seed", 42)),
            parameter_count=int(cp_e2_raw.get("parameter_count", 0)),
            checkpoint_sha256=cp_e2_raw.get("checkpoint_sha256"),
        )

        return ResearchSummary(
            evaluation_timestamp=str(raw.get("evaluation_timestamp", "")),
            split=str(raw.get("split", "test")),
            evaluated_roi_count=int(raw.get("evaluated_roi_count", 15)),
            failed_roi_count=int(raw.get("failed_roi_count", 0)),
            total_eval_time_seconds=float(raw.get("total_eval_time_seconds", 0.0)),
            checkpoint_e1=checkpoint_e1,
            checkpoint_e2=checkpoint_e2,
            macro_aggregates=macro_aggs,
            pooled_aggregates=pooled,
            paired_statistical_tests=paired_tests,
            software_versions=raw.get("software_versions", {}),
        )

    def get_roi_list(self) -> List[ROIListItem]:
        """Return the authoritative 15 ROIs with coverage and key delta metrics."""
        df = self.load_per_roi_df()
        manifest_records = self.load_manifest_records()

        items: List[ROIListItem] = []
        for roi_id in AUTHORITATIVE_TEST_ROIS:
            roi_row = df[df["roi_id"] == roi_id]
            if roi_row.empty:
                continue
            row = roi_row.iloc[0]

            cov = float(row["input_cloud_coverage"])
            rec = manifest_records.get(roi_id, {})
            vis_file = VISUALIZATIONS_DIR / f"{roi_id}_comparison.png"

            item = ROIListItem(
                roi_id=roi_id,
                input_cloud_coverage=cov,
                input_cloud_coverage_pct=round(cov * 100.0, 2),
                valid_pixel_count=int(row["valid_pixel_count"]),
                valid_pixel_fraction=float(row["valid_pixel_fraction"]),
                e1_masked_l1=float(row["e1_masked_l1"]),
                e2_masked_l1=float(row["e2_masked_l1"]),
                delta_masked_l1=float(row["delta_masked_l1"]),
                delta_masked_mse=float(row["delta_masked_mse"]),
                e1_masked_psnr=float(row["e1_masked_psnr"]),
                e2_masked_psnr=float(row["e2_masked_psnr"]),
                delta_masked_psnr=float(row["delta_masked_psnr"]),
                e1_masked_ssim=float(row["e1_masked_ssim"]),
                e2_masked_ssim=float(row["e2_masked_ssim"]),
                delta_masked_ssim=float(row["delta_masked_ssim"]),
                latitude=rec.get("latitude"),
                longitude=rec.get("longitude"),
                sar_input_gap_hours=rec.get("sar_input_gap_hours"),
                target_input_gap_days=rec.get("signed_target_input_gap_days"),
                visualization_available=vis_file.is_file(),
            )
            items.append(item)

        return items

    def get_dataset_overview(self) -> DatasetOverview:
        """Return safe split counts and location/temporal metadata from fixed manifests."""
        test_coverage = {
            item.roi_id: (item.input_cloud_coverage, item.input_cloud_coverage_pct)
            for item in self.get_roi_list()
        }
        split_summaries: List[DatasetSplit] = []
        roi_items: List[DatasetROI] = []

        for split_key, (label, manifest_path) in DATASET_MANIFESTS.items():
            if not manifest_path.is_file():
                raise FileNotFoundError(f"Missing {label.lower()} manifest: {manifest_path}")
            with manifest_path.open("r", encoding="utf-8") as file:
                manifest = json.load(file)
            records = manifest.get("records", [])
            split_summaries.append(
                DatasetSplit(split=split_key, label=label, roi_count=len(records))
            )
            for record in records:
                roi_id = str(record["roi_id"])
                coverage, coverage_pct = test_coverage.get(roi_id, (None, None))
                roi_items.append(
                    DatasetROI(
                        roi_id=roi_id,
                        split=split_key,
                        split_label=label,
                        latitude=record.get("latitude"),
                        longitude=record.get("longitude"),
                        input_cloud_coverage=coverage,
                        input_cloud_coverage_pct=coverage_pct,
                        target_input_gap_days=record.get("signed_target_input_gap_days"),
                        sar_input_gap_hours=record.get("sar_input_gap_hours"),
                    )
                )

        return DatasetOverview(
            total_roi_count=sum(split.roi_count for split in split_summaries),
            splits=split_summaries,
            rois=roi_items,
        )

    def get_roi_detail(self, roi_id: str) -> Optional[ROIDetail]:
        """Return full metrics and metadata for a single authoritative ROI."""
        if roi_id not in AUTHORITATIVE_TEST_ROIS:
            return None

        df = self.load_per_roi_df()
        roi_row = df[df["roi_id"] == roi_id]
        if roi_row.empty:
            return None

        row = roi_row.iloc[0]
        manifest_records = self.load_manifest_records()
        rec = manifest_records.get(roi_id, {})

        cov = float(row["input_cloud_coverage"])

        return ROIDetail(
            roi_id=roi_id,
            input_cloud_coverage=cov,
            input_cloud_coverage_pct=round(cov * 100.0, 2),
            valid_pixel_count=int(row["valid_pixel_count"]),
            valid_pixel_fraction=float(row["valid_pixel_fraction"]),
            e1_masked_l1=float(row["e1_masked_l1"]),
            e2_masked_l1=float(row["e2_masked_l1"]),
            delta_masked_l1=float(row["delta_masked_l1"]),
            e1_masked_mse=float(row["e1_masked_mse"]),
            e2_masked_mse=float(row["e2_masked_mse"]),
            delta_masked_mse=float(row["delta_masked_mse"]),
            e1_masked_psnr=float(row["e1_masked_psnr"]),
            e2_masked_psnr=float(row["e2_masked_psnr"]),
            delta_masked_psnr=float(row["delta_masked_psnr"]),
            e1_masked_ssim=float(row["e1_masked_ssim"]),
            e2_masked_ssim=float(row["e2_masked_ssim"]),
            delta_masked_ssim=float(row["delta_masked_ssim"]),
            e1_rgb_psnr=float(row["e1_rgb_psnr"]),
            e2_rgb_psnr=float(row["e2_rgb_psnr"]),
            delta_rgb_psnr=float(row["delta_rgb_psnr"]),
            e1_rgb_ssim=float(row["e1_rgb_ssim"]),
            e2_rgb_ssim=float(row["e2_rgb_ssim"]),
            delta_rgb_ssim=float(row["delta_rgb_ssim"]),
            latitude=rec.get("latitude"),
            longitude=rec.get("longitude"),
            sar_input_gap_hours=rec.get("sar_input_gap_hours"),
            target_input_gap_days=rec.get("signed_target_input_gap_days"),
            input_optical_timestamp=rec.get("input_optical_timestamp"),
            target_optical_timestamp=rec.get("target_optical_timestamp"),
            sar_timestamp=rec.get("sar_timestamp"),
            visualization_url=f"/api/visualizations/{roi_id}_comparison.png",
        )


# Global singleton service instance
data_service = EvaluationDataService()
