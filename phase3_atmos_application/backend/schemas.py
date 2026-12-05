"""Pydantic schemas for the ATMOS research API."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "ATMOS Research API"
    version: str = "1.0.0"
    phase: str = "Phase 14G"
    device: str
    eval_artifacts_ready: bool
    authoritative_roi_count: int


class MetricAggregate(BaseModel):
    mean: float
    std: float
    median: float
    iqr: float
    min: float
    max: float
    count: int


class PairedTestResult(BaseModel):
    mean_paired_difference: float
    median_paired_difference: float
    std_paired_difference: float
    ci_95_lower: float
    ci_95_upper: float
    wilcoxon_stat: float
    wilcoxon_p_value: float
    paired_t_stat: float
    paired_t_p_value: float
    n_pairs: int
    n_nonzero_pairs: int


class PooledAggregates(BaseModel):
    total_valid_pixel_elements: int
    e1_pooled_l1: float
    e2_pooled_l1: float
    delta_pooled_l1: float
    e1_pooled_mse: float
    e2_pooled_mse: float
    delta_pooled_mse: float
    e1_pooled_psnr: float
    e2_pooled_psnr: float
    delta_pooled_psnr: float


class CheckpointInfo(BaseModel):
    model_type: str
    epoch: int
    best_val_loss: float
    seed: int
    parameter_count: int
    checkpoint_sha256: Optional[str] = None


class ResearchSummary(BaseModel):
    evaluation_timestamp: str
    split: str
    evaluated_roi_count: int
    failed_roi_count: int
    total_eval_time_seconds: float
    checkpoint_e1: CheckpointInfo
    checkpoint_e2: CheckpointInfo
    macro_aggregates: Dict[str, MetricAggregate]
    pooled_aggregates: PooledAggregates
    paired_statistical_tests: Dict[str, PairedTestResult]
    software_versions: Dict[str, str]


class ROIListItem(BaseModel):
    roi_id: str
    input_cloud_coverage: float
    input_cloud_coverage_pct: float
    valid_pixel_count: int
    valid_pixel_fraction: float
    delta_masked_l1: float
    e1_masked_l1: float
    e2_masked_l1: float
    delta_masked_mse: float
    delta_masked_psnr: float
    e1_masked_psnr: float
    e2_masked_psnr: float
    delta_masked_ssim: float
    e1_masked_ssim: float
    e2_masked_ssim: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    sar_input_gap_hours: Optional[float] = None
    target_input_gap_days: Optional[float] = None
    visualization_available: bool = True


class DatasetROI(BaseModel):
    roi_id: str
    split: str
    split_label: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    input_cloud_coverage: Optional[float] = None
    input_cloud_coverage_pct: Optional[float] = None
    target_input_gap_days: Optional[float] = None
    sar_input_gap_hours: Optional[float] = None


class DatasetSplit(BaseModel):
    split: str
    label: str
    roi_count: int


class DatasetOverview(BaseModel):
    total_roi_count: int
    splits: List[DatasetSplit]
    rois: List[DatasetROI]


class ROIDetail(BaseModel):
    roi_id: str
    input_cloud_coverage: float
    input_cloud_coverage_pct: float
    valid_pixel_count: int
    valid_pixel_fraction: float
    
    # Masked metrics (authoritative primary family)
    e1_masked_l1: float
    e2_masked_l1: float
    delta_masked_l1: float
    
    e1_masked_mse: float
    e2_masked_mse: float
    delta_masked_mse: float
    
    e1_masked_psnr: float
    e2_masked_psnr: float
    delta_masked_psnr: float
    
    e1_masked_ssim: float
    e2_masked_ssim: float
    delta_masked_ssim: float
    
    # RGB metrics (secondary / exploratory family)
    e1_rgb_psnr: float
    e2_rgb_psnr: float
    delta_rgb_psnr: float
    
    e1_rgb_ssim: float
    e2_rgb_ssim: float
    delta_rgb_ssim: float
    
    # Geospatial and temporal metadata
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    sar_input_gap_hours: Optional[float] = None
    target_input_gap_days: Optional[float] = None
    input_optical_timestamp: Optional[str] = None
    target_optical_timestamp: Optional[str] = None
    sar_timestamp: Optional[str] = None
    
    visualization_url: str


class AvailableBands(BaseModel):
    s2: List[str]
    sar: List[str]


class ROIPanelsResponse(BaseModel):
    roi_id: str
    dimensions: Dict[str, int]
    panels: Dict[str, str]
    available_bands: AvailableBands
    sources: List[str]
    normalization: Dict[str, str]

