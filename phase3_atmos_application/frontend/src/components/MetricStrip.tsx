import React from 'react';
import { ResearchSummary } from '../types/api';

interface MetricStripProps {
  summary: ResearchSummary;
}

const metricSpecs = [
  { key: 'masked_l1', label: 'Masked L1', valueKey: 'masked_l1', digits: 4, lowerIsBetter: true },
  { key: 'masked_mse', label: 'Masked MSE', valueKey: 'masked_mse', digits: 6, lowerIsBetter: true },
  { key: 'masked_psnr', label: 'Masked PSNR', valueKey: 'masked_psnr', digits: 2, lowerIsBetter: false },
  { key: 'masked_ssim', label: 'Masked SSIM', valueKey: 'masked_ssim', digits: 4, lowerIsBetter: false },
] as const;

export const MetricStrip: React.FC<MetricStripProps> = ({ summary }) => {
  const macro = summary.macro_aggregates;
  const paired = summary.paired_statistical_tests;

  return (
    <div className="grid grid-cols-1 divide-y divide-[#27272a] border-y border-[#27272a] sm:grid-cols-2 sm:divide-x sm:divide-y-0 lg:grid-cols-4">
      {metricSpecs.map((metric) => {
        const e1 = macro[`e1_${metric.valueKey}`]?.mean;
        const e2 = macro[`e2_${metric.valueKey}`]?.mean;
        const delta = macro[`delta_${metric.valueKey}`]?.mean;
        const test = paired[metric.key];
        const isSignificant = metric.key === 'masked_ssim'
          && (test?.paired_t_p_value ?? 1) < 0.0125
          && (test?.wilcoxon_p_value ?? 1) < 0.0125;
        const sign = delta > 0 ? '+' : '';

        return (
          <section key={metric.key} className="min-w-0 px-4 py-4 first:pl-0 sm:px-4 lg:px-5">
            <div className="flex items-start justify-between gap-2">
              <h3 className="text-[11px] font-medium uppercase tracking-wide text-[#a1a1aa]">
                {metric.label}
              </h3>
              <span className={`mono-value whitespace-nowrap text-[10px] ${isSignificant ? 'text-[#10b981]' : 'text-[#71717a]'}`}>
                t {test?.paired_t_p_value.toPrecision(4) ?? 'N/A'} · W {test?.wilcoxon_p_value.toPrecision(4) ?? 'N/A'}
              </span>
            </div>
            <div className="mt-3 flex items-baseline justify-between gap-2">
              <span className="mono-value text-2xl font-medium text-[#fafafa] tabular-nums">
                {e2?.toFixed(metric.digits) ?? 'N/A'}
                {metric.key === 'masked_psnr' && <span className="ml-1 text-xs text-[#a1a1aa]">dB</span>}
              </span>
              <span className={`mono-value text-xs tabular-nums ${isSignificant ? 'text-[#10b981]' : 'text-[#a1a1aa]'}`}>
                {sign}{delta?.toFixed(metric.digits) ?? 'N/A'}
              </span>
            </div>
            <div className="mt-1 text-[11px] text-[#71717a]">
              E1 baseline <span className="mono-value ml-1 text-[#a1a1aa]">{e1?.toFixed(metric.digits) ?? 'N/A'}</span>
            </div>
            <div className="mt-2 text-[10px] text-[#71717a]">
              {isSignificant ? 'Significant under α = 0.0125' : 'Not statistically significant'}
            </div>
          </section>
        );
      })}
    </div>
  );
};
