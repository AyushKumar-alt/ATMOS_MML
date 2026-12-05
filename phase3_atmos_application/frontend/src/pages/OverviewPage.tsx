import React from 'react';
import { AlertCircle, ArrowRight } from 'lucide-react';
import { MetricStrip } from '../components/MetricStrip';
import { VerticalMetricCard } from '../components/VerticalMetricCard';
import { RoiEvaluationTable } from '../components/tables/RoiEvaluationTable';
import { ResearchSummary, ROIListItem, TabKey } from '../types/api';

interface OverviewPageProps {
  summary: ResearchSummary | null;
  rois: ROIListItem[];
  isLoading: boolean;
  onNavigateTab: (tab: TabKey) => void;
  onSelectROI: (roiId: string) => void;
}

const specs = [
  {
    key: 'masked_l1',
    label: 'Masked L1',
    sublabel: 'Pixel-wise Absolute Error',
    unit: 'normalized error',
    digits: 4,
    lowerIsBetter: true,
  },
  {
    key: 'masked_mse',
    label: 'Masked MSE',
    sublabel: 'Squared Error Variance',
    unit: 'normalized error²',
    digits: 6,
    lowerIsBetter: true,
  },
  {
    key: 'masked_psnr',
    label: 'Masked PSNR',
    sublabel: 'Peak Signal-to-Noise Ratio',
    unit: 'dB',
    digits: 2,
    lowerIsBetter: false,
  },
  {
    key: 'masked_ssim',
    label: 'Masked SSIM',
    sublabel: 'Structural Similarity Index',
    unit: 'index [0–1]',
    digits: 4,
    lowerIsBetter: false,
  },
] as const;

export const OverviewPage: React.FC<OverviewPageProps> = ({
  summary,
  rois,
  isLoading,
  onNavigateTab,
  onSelectROI,
}) => {
  if (isLoading) {
    return <div className="py-24 text-center text-xs text-[#71717a]">Loading evaluation artifacts…</div>;
  }
  if (!summary) {
    return (
      <div className="flex items-center gap-3 border border-[#27272a] bg-[#111114] px-4 py-5 text-sm text-[#a1a1aa]">
        <AlertCircle className="h-4 w-4 text-[#ef4444]" />
        Evaluation summary unavailable. Verify that the FastAPI service and evaluation artifacts are accessible.
      </div>
    );
  }

  const macro = summary.macro_aggregates;
  const goToLab = (roiId: string) => {
    onSelectROI(roiId);
    onNavigateTab('lab');
  };

  return (
    <div className="page-stack">
      {/* Page Title & Navigation Trigger */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="text-[10px] uppercase tracking-[0.14em] text-[#71717a] font-mono">Phase 14G · held-out evaluation</div>
          <h2 className="mt-1 text-lg font-medium text-[#fafafa]">Evaluation Overview</h2>
          <p className="mt-1 max-w-3xl text-xs leading-relaxed text-[#a1a1aa]">
            Optical-Only baseline (E1) and SAR-Optical Early Fusion (E2), evaluated across {summary.evaluated_roi_count} fresh held-out test ROIs.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigateTab('evaluation')}
          className="inline-flex items-center gap-1.5 text-xs text-[#a1a1aa] hover:text-[#fafafa] font-mono transition-colors"
        >
          Statistical results <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Authoritative Metric Strip */}
      <MetricStrip summary={summary} />

      {/* Interactive Vertical Macro-Aggregate Comparison Charts */}
      <section className="section-surface px-5 py-5 border border-[#27272a] bg-[#0c0c0e] rounded-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#1c2331] pb-3">
          <div>
            <h2 className="text-sm font-medium text-[#fafafa]">Macro-aggregate comparison</h2>
            <p className="mt-0.5 text-[11px] text-[#71717a]">
              Vertical bar comparisons with independent physical scales, interactive tooltips, and delta calculations.
            </p>
          </div>
          <div className="flex items-center gap-3 text-[10px] font-mono text-[#71717a]">
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-xs bg-[#71717a]" />
              E1 Optical-Only
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-xs bg-[#3b82f6]" />
              E2 SAR-Optical
            </span>
            <span className="border-l border-[#27272a] pl-2 text-[#a1a1aa]">N = {summary.evaluated_roi_count}</span>
          </div>
        </div>

        {/* 4-Column Responsive Grid of Vertical Charts */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 pt-1">
          {specs.map((metric) => (
            <VerticalMetricCard
              key={metric.key}
              label={metric.label}
              sublabel={metric.sublabel}
              unit={metric.unit}
              digits={metric.digits}
              lowerIsBetter={metric.lowerIsBetter}
              e1={macro[`e1_${metric.key}`]?.mean ?? 0}
              e2={macro[`e2_${metric.key}`]?.mean ?? 0}
            />
          ))}
        </div>
      </section>

      {/* Model Specification Block */}
      <section className="section-surface px-4 py-4">
        <div className="section-heading">
          <div>
            <h2 className="text-sm font-medium text-[#fafafa]">Model specification</h2>
            <p className="mt-1 text-[11px] text-[#71717a]">Frozen Phase 14G checkpoints · primary validation selected</p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table min-w-[700px] text-xs">
            <thead>
              <tr><th>Experiment</th><th>Input</th><th>Output</th><th className="text-right">Parameters</th><th className="text-right">Best epoch</th><th className="text-right">Best primary val. loss</th></tr>
            </thead>
            <tbody className="tabular-nums">
              <tr>
                <td className="font-medium text-[#fafafa]">E1 · Optical-only</td>
                <td>13 Sentinel-2 bands</td><td>13 optical bands</td>
                <td className="mono-value text-right">{summary.checkpoint_e1.parameter_count.toLocaleString()}</td>
                <td className="mono-value text-right">{summary.checkpoint_e1.epoch}</td>
                <td className="mono-value text-right">{summary.checkpoint_e1.best_val_loss.toFixed(8)}</td>
              </tr>
              <tr>
                <td className="font-medium text-[#fafafa]">E2 · SAR-optical early fusion</td>
                <td>13 Sentinel-2 + 2 Sentinel-1 (15 total)</td><td>13 optical bands</td>
                <td className="mono-value text-right">{summary.checkpoint_e2.parameter_count.toLocaleString()}</td>
                <td className="mono-value text-right">{summary.checkpoint_e2.epoch}</td>
                <td className="mono-value text-right">{summary.checkpoint_e2.best_val_loss.toFixed(8)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* Per-ROI Interactive Evaluation Table */}
      <RoiEvaluationTable rois={rois} onInspect={goToLab} />
      <p className="text-[10px] leading-relaxed text-[#71717a] font-mono">
        The clear optical target is a temporally offset reference acquisition, not same-time ground truth. Positive estimated differences alone do not establish statistical significance.
      </p>
    </div>
  );
};
