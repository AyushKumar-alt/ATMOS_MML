/** TypeScript interfaces for ATMOS API responses. */

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  phase: string;
  device: string;
  eval_artifacts_ready: boolean;
  authoritative_roi_count: number;
}

export interface MetricAggregate {
  mean: number;
  std: number;
  median: number;
  iqr: number;
  min: number;
  max: number;
  count: number;
}

export interface PairedTestResult {
  mean_paired_difference: number;
  median_paired_difference: number;
  std_paired_difference: number;
  ci_95_lower: number;
  ci_95_upper: number;
  wilcoxon_stat: number;
  wilcoxon_p_value: number;
  paired_t_stat: number;
  paired_t_p_value: number;
  n_pairs: number;
  n_nonzero_pairs: number;
}

export interface PooledAggregates {
  total_valid_pixel_elements: number;
  e1_pooled_l1: number;
  e2_pooled_l1: number;
  delta_pooled_l1: number;
  e1_pooled_mse: number;
  e2_pooled_mse: number;
  delta_pooled_mse: number;
  e1_pooled_psnr: number;
  e2_pooled_psnr: number;
  delta_pooled_psnr: number;
}

export interface CheckpointInfo {
  model_type: string;
  epoch: number;
  best_val_loss: number;
  seed: number;
  parameter_count: number;
  checkpoint_sha256?: string;
}

export interface ResearchSummary {
  evaluation_timestamp: string;
  split: string;
  evaluated_roi_count: number;
  failed_roi_count: number;
  total_eval_time_seconds: number;
  checkpoint_e1: CheckpointInfo;
  checkpoint_e2: CheckpointInfo;
  macro_aggregates: Record<string, MetricAggregate>;
  pooled_aggregates: PooledAggregates;
  paired_statistical_tests: Record<string, PairedTestResult>;
  software_versions: Record<string, string>;
}

export interface ROIListItem {
  roi_id: string;
  input_cloud_coverage: number;
  input_cloud_coverage_pct: number;
  valid_pixel_count: number;
  valid_pixel_fraction: number;
  e1_masked_l1: number;
  e2_masked_l1: number;
  delta_masked_l1: number;
  delta_masked_mse: number;
  e1_masked_psnr: number;
  e2_masked_psnr: number;
  delta_masked_psnr: number;
  e1_masked_ssim: number;
  e2_masked_ssim: number;
  delta_masked_ssim: number;
  latitude?: number | null;
  longitude?: number | null;
  sar_input_gap_hours?: number | null;
  target_input_gap_days?: number | null;
  visualization_available: boolean;
}

export interface DatasetROI {
  roi_id: string;
  split: string;
  split_label: string;
  latitude?: number | null;
  longitude?: number | null;
  input_cloud_coverage?: number | null;
  input_cloud_coverage_pct?: number | null;
  target_input_gap_days?: number | null;
  sar_input_gap_hours?: number | null;
}

export interface DatasetSplit {
  split: string;
  label: string;
  roi_count: number;
}

export interface DatasetOverview {
  total_roi_count: number;
  splits: DatasetSplit[];
  rois: DatasetROI[];
}

export interface ROIDetail {
  roi_id: string;
  input_cloud_coverage: number;
  input_cloud_coverage_pct: number;
  valid_pixel_count: number;
  valid_pixel_fraction: number;
  e1_masked_l1: number;
  e2_masked_l1: number;
  delta_masked_l1: number;
  e1_masked_mse: number;
  e2_masked_mse: number;
  delta_masked_mse: number;
  e1_masked_psnr: number;
  e2_masked_psnr: number;
  delta_masked_psnr: number;
  e1_masked_ssim: number;
  e2_masked_ssim: number;
  delta_masked_ssim: number;
  e1_rgb_psnr: number;
  e2_rgb_psnr: number;
  delta_rgb_psnr: number;
  e1_rgb_ssim: number;
  e2_rgb_ssim: number;
  delta_rgb_ssim: number;
  latitude?: number | null;
  longitude?: number | null;
  sar_input_gap_hours?: number | null;
  target_input_gap_days?: number | null;
  input_optical_timestamp?: string | null;
  target_optical_timestamp?: string | null;
  sar_timestamp?: string | null;
  visualization_url: string;
}

export interface ROIPanelsResponse {
  roi_id: string;
  dimensions: { width: number; height: number };
  panels: Record<string, string>;
  available_bands: {
    s2: string[];
    sar: string[];
  };
  sources: string[];
  normalization: Record<string, string>;
}

export type TabKey = 'landing' | 'overview' | 'lab' | 'evaluation' | 'dataset' | 'about';


