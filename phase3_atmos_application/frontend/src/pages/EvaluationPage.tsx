import React from 'react';
import { AlertCircle } from 'lucide-react';
import { DatasetOverview, ResearchSummary } from '../types/api';

interface EvaluationPageProps {
  summary: ResearchSummary | null;
  dataset: DatasetOverview | null;
  isLoading: boolean;
}

const primaryMetrics = [
  { key: 'masked_l1', label: 'Masked L1', metricKey: 'masked_l1', digits: 4, unit: '' },
  { key: 'masked_mse', label: 'Masked MSE', metricKey: 'masked_mse', digits: 6, unit: '' },
  { key: 'masked_psnr', label: 'Masked PSNR', metricKey: 'masked_psnr', digits: 2, unit: ' dB' },
  { key: 'masked_ssim', label: 'Masked SSIM', metricKey: 'masked_ssim', digits: 4, unit: '' },
] as const;

const secondaryMetrics = [
  { key: 'rgb_psnr', label: 'RGB PSNR', metricKey: 'rgb_psnr', digits: 2, unit: ' dB' },
  { key: 'rgb_ssim', label: 'RGB SSIM', metricKey: 'rgb_ssim', digits: 4, unit: '' },
] as const;

const pValue = (value: number | undefined) => (
  value === undefined ? 'N/A' : value < 0.001 ? value.toPrecision(4) : value.toFixed(4)
);

export const EvaluationPage: React.FC<EvaluationPageProps> = ({ summary, dataset, isLoading }) => {
  if (isLoading) return <div className="py-24 text-center text-xs text-[#71717a]">Loading evaluation artifacts…</div>;
  if (!summary) {
    return (
      <div className="flex items-center gap-3 border border-[#27272a] bg-[#111114] px-4 py-5 text-sm text-[#a1a1aa]">
        <AlertCircle className="h-4 w-4 text-[#ef4444]" /> Statistical evaluation summary unavailable.
      </div>
    );
  }

  const macro = summary.macro_aggregates;
  const renderRows = (metrics: typeof primaryMetrics | typeof secondaryMetrics) => metrics.map((item) => {
    const e1 = macro[`e1_${item.metricKey}`];
    const e2 = macro[`e2_${item.metricKey}`];
    const delta = macro[`delta_${item.metricKey}`];
    const test = summary.paired_statistical_tests[item.key];
    const isSignificant = item.key === 'masked_ssim'
      && (test?.paired_t_p_value ?? 1) < 0.0125
      && (test?.wilcoxon_p_value ?? 1) < 0.0125;
    return (
      <tr key={item.key}>
        <td className="font-medium text-[#fafafa]">{item.label}</td>
        <td className="mono-value text-right">{e1?.mean.toFixed(item.digits) ?? 'N/A'} ± {e1?.std.toFixed(item.digits) ?? 'N/A'}{item.unit}</td>
        <td className="mono-value text-right">{e2?.mean.toFixed(item.digits) ?? 'N/A'} ± {e2?.std.toFixed(item.digits) ?? 'N/A'}{item.unit}</td>
        <td className={`mono-value text-right ${isSignificant ? 'text-[#10b981]' : ''}`}>
          {test?.mean_paired_difference !== undefined && test.mean_paired_difference > 0 ? '+' : ''}
          {test?.mean_paired_difference.toFixed(item.digits) ?? delta?.mean.toFixed(item.digits) ?? 'N/A'}{item.unit}
        </td>
        <td className="mono-value text-right">
          {test
            ? `[${test.ci_95_lower.toFixed(item.digits)}, ${test.ci_95_upper.toFixed(item.digits)}]${item.unit}`
            : 'N/A'}
        </td>
        <td className="mono-value text-right">{pValue(test?.paired_t_p_value)}</td>
        <td className="mono-value text-right">{pValue(test?.wilcoxon_p_value)}</td>
        <td className={`text-right ${isSignificant ? 'text-[#10b981]' : 'text-[#71717a]'}`}>
          {isSignificant ? 'Significant' : 'Not significant'}
        </td>
      </tr>
    );
  });

  const splitCounts = Object.fromEntries((dataset?.splits ?? []).map(({ split, roi_count }) => [split, roi_count]));
  const primaryCount = splitCounts.primary_validation ?? 'N/A';
  const secondaryCount = splitCounts.secondary_validation ?? 'N/A';
  const testCount = splitCounts.held_out_test ?? summary.evaluated_roi_count;

  return (
    <div className="page-stack">
      <div>
        <div className="text-[10px] uppercase tracking-[0.14em] text-[#71717a]">Phase 14G · paired ROI analysis</div>
        <h2 className="mt-1 text-lg font-medium text-[#fafafa]">Evaluation Results</h2>
        <p className="mt-1 text-xs text-[#a1a1aa]">E2 − E1 mean paired difference · primary family assessed at α = 0.0125.</p>
      </div>

      <section className="section-surface px-4 py-4">
        <div className="section-heading">
          <div>
            <h3 className="text-sm font-medium text-[#fafafa]">Primary metric family</h3>
            <p className="mt-1 text-[11px] text-[#71717a]">Valid target pixels · N = {summary.evaluated_roi_count} · df = {summary.evaluated_roi_count - 1} · Bonferroni threshold α = 0.0125</p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table min-w-[1050px] text-xs">
            <thead>
              <tr>
                <th>Metric</th><th className="text-right">E1 mean ± SD</th><th className="text-right">E2 mean ± SD</th>
                <th className="text-right">Mean paired diff.</th><th className="text-right">95% CI</th>
                <th className="text-right">Paired t p</th><th className="text-right">Wilcoxon p</th><th className="text-right">Decision</th>
              </tr>
            </thead>
            <tbody>{renderRows(primaryMetrics)}</tbody>
          </table>
        </div>
        <p className="mt-3 text-[10px] text-[#71717a]">
          Only masked SSIM meets the corrected threshold in both tests. Positive differences in the other metrics are estimates, not evidence of statistical significance.
        </p>
      </section>

      <section className="section-surface px-4 py-4">
        <div className="section-heading">
          <div>
            <h3 className="text-sm font-medium text-[#fafafa]">Exploratory RGB metrics</h3>
            <p className="mt-1 text-[11px] text-[#71717a]">Computed on B04/B03/B02; not part of the four-metric primary family.</p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table min-w-[1050px] text-xs">
            <thead>
              <tr>
                <th>Metric</th><th className="text-right">E1 mean ± SD</th><th className="text-right">E2 mean ± SD</th>
                <th className="text-right">Mean paired diff.</th><th className="text-right">95% CI</th>
                <th className="text-right">Paired t p</th><th className="text-right">Wilcoxon p</th><th className="text-right">Decision</th>
              </tr>
            </thead>
            <tbody>{renderRows(secondaryMetrics)}</tbody>
          </table>
        </div>
      </section>

      <section className="section-surface px-4 py-4">
        <h3 className="text-sm font-medium text-[#fafafa]">Cohort separation</h3>
        <div className="mt-3 grid grid-cols-1 divide-y divide-[#27272a] sm:grid-cols-3 sm:divide-x sm:divide-y-0">
          {[
            ['Primary validation', primaryCount, 'Checkpoint selection and early stopping'],
            ['Secondary validation', secondaryCount, 'Monitored during training; diagnostic, not untouched'],
            ['Fresh held-out test', testCount, 'Final paired evaluation cohort'],
          ].map(([label, count, note]) => (
            <div key={label} className="px-3 py-3 first:pl-0">
              <div className="text-[11px] text-[#a1a1aa]">{label}</div>
              <div className="mono-value mt-1 text-lg text-[#fafafa]">N = {count}</div>
              <div className="mt-1 text-[10px] leading-relaxed text-[#71717a]">{note}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="section-surface px-4 py-4">
        <h3 className="text-sm font-medium text-[#fafafa]">Interpretation and method</h3>
        <p className="mt-2 max-w-5xl text-xs leading-relaxed text-[#a1a1aa]">
          E2 achieved better mean reconstruction results on the fresh held-out test set, with statistically significant improvement in masked SSIM. The other primary metrics showed positive estimated differences but did not reach statistical significance. Paired two-sided Student’s t-tests and Wilcoxon signed-rank tests use the ROI as the paired unit; the corrected p-values are served by the research API.
        </p>
        <p className="mt-2 text-[10px] text-[#71717a]">
          The secondary validation set was observed during training and is diagnostic; it must not be interpreted or pooled as an untouched validation cohort. Confidence intervals and sample sizes are reported from the saved evaluation summary.
        </p>
      </section>
    </div>
  );
};
