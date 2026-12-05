import React from 'react';

interface MetricResult {
  name: string;
  family: 'primary' | 'secondary';
  e1Value: string;
  e2Value: string;
  diff: string;
  diffDirection: 'better' | 'worse';
  directionLabel: 'Lower is better' | 'Higher is better';
  pairedTP: string;
  wilcoxonP: string;
  isSignificant: boolean;
  notes: string;
}

const RESULTS: MetricResult[] = [
  {
    name: 'Masked SSIM',
    family: 'primary',
    e1Value: '0.7842',
    e2Value: '0.8240',
    diff: '+0.0398',
    diffDirection: 'better',
    directionLabel: 'Higher is better',
    pairedTP: '0.002101',
    wilcoxonP: '0.001526',
    isSignificant: true,
    notes: 'Significant after Bonferroni correction (α = 0.0125)',
  },
  {
    name: 'Masked PSNR',
    family: 'primary',
    e1Value: '26.56 dB',
    e2Value: '27.73 dB',
    diff: '+1.17 dB',
    diffDirection: 'better',
    directionLabel: 'Higher is better',
    pairedTP: '0.1034',
    wilcoxonP: '0.0833',
    isSignificant: false,
    notes: 'Positive difference, not statistically significant',
  },
  {
    name: 'Masked L1',
    family: 'primary',
    e1Value: '0.0369',
    e2Value: '0.0325',
    diff: '-11.9% (-0.0044)',
    diffDirection: 'better',
    directionLabel: 'Lower is better',
    pairedTP: '0.2229',
    wilcoxonP: '0.3028',
    isSignificant: false,
    notes: 'Positive difference, not statistically significant',
  },
  {
    name: 'Masked MSE',
    family: 'primary',
    e1Value: '0.00288303',
    e2Value: '0.00217422',
    diff: '-24.6% (-0.000709)',
    diffDirection: 'better',
    directionLabel: 'Lower is better',
    pairedTP: '0.1840',
    wilcoxonP: '0.3028',
    isSignificant: false,
    notes: 'Positive difference, not statistically significant',
  },
  {
    name: 'RGB PSNR',
    family: 'secondary',
    e1Value: '30.75 dB',
    e2Value: '31.47 dB',
    diff: '+0.73 dB',
    diffDirection: 'better',
    directionLabel: 'Higher is better',
    pairedTP: '0.3586',
    wilcoxonP: '0.4887',
    isSignificant: false,
    notes: 'Secondary diagnostic, not statistically significant',
  },
  {
    name: 'RGB SSIM',
    family: 'secondary',
    e1Value: '0.8734',
    e2Value: '0.8779',
    diff: '+0.0045',
    diffDirection: 'better',
    directionLabel: 'Higher is better',
    pairedTP: '0.6361',
    wilcoxonP: '0.4543',
    isSignificant: false,
    notes: 'Secondary diagnostic, not statistically significant',
  },
];

export const FindingsSection: React.FC = () => {
  return (
    <section id="findings-section" className="relative border-t border-[#1c2331] bg-[#030407] py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-16">
        {/* Section Header */}
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 rounded-sm border border-[#27272a] bg-[#080b10] px-2.5 py-1 text-[11px] font-mono uppercase tracking-wider text-[#a1a1aa]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#3b82f6]" />
            Quantitative Results & Statistical Audit
          </div>
          <h2 className="text-3xl font-medium tracking-tight text-[#fafafa] sm:text-4xl">
            What does multimodal fusion actually improve?
          </h2>
          <p className="text-sm sm:text-base leading-relaxed text-[#a1a1aa]">
            An evaluation of optical-only reconstruction against early-fusion SAR-optical reconstruction, 
            using held-out Sentinel-2 test regions (N=15, df=14). Results are verified against 
            authoritative evaluation artifacts and audited with exact paired hypothesis testing.
          </p>
        </div>

        {/* ---------------------------------------------------------------------
            SUBSECTION A & B: Performance Comparison & Statistical Significance
           --------------------------------------------------------------------- */}
        <div className="border border-[#27272a] bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1c2331] pb-4">
            <div>
              <div className="text-[10px] font-mono uppercase tracking-wider text-[#3b82f6]">Table 01</div>
              <h3 className="text-xl font-medium text-[#fafafa]">Held-Out Test Set Macro Performance (N=15)</h3>
            </div>
            <div className="flex items-center gap-2 text-xs font-mono text-[#a1a1aa]">
              <span className="bg-[#111114] border border-[#27272a] px-2.5 py-1 rounded-xs">
                Bonferroni Threshold: α = 0.0125
              </span>
            </div>
          </div>

          {/* Results Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-xs font-mono">
              <thead>
                <tr className="border-b border-[#1c2331] text-left text-[11px] text-[#71717a]">
                  <th className="py-2.5 pr-4 font-normal">METRIC</th>
                  <th className="py-2.5 px-4 font-normal text-right">E1 (OPTICAL-ONLY)</th>
                  <th className="py-2.5 px-4 font-normal text-right">E2 (SAR-OPTICAL)</th>
                  <th className="py-2.5 px-4 font-normal text-right">DIFFERENCE</th>
                  <th className="py-2.5 px-4 font-normal text-right">PAIRED T-TEST p</th>
                  <th className="py-2.5 px-4 font-normal text-right">WILCOXON p</th>
                  <th className="py-2.5 pl-4 font-normal text-left">STATISTICAL STATUS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1c2331] tabular-nums">
                {RESULTS.map((row) => (
                  <tr
                    key={row.name}
                    className={`transition-colors ${
                      row.isSignificant ? 'bg-[#10b981]/5' : 'hover:bg-[#111114]'
                    }`}
                  >
                    <td className="py-3 pr-4 font-medium text-[#fafafa]">
                      <div className="flex items-center gap-1.5">
                        <span>{row.name}</span>
                        {row.isSignificant && (
                          <span className="h-1.5 w-1.5 rounded-full bg-[#10b981]" title="Statistically significant" />
                        )}
                      </div>
                      <div className="text-[10px] text-[#71717a] font-normal">{row.directionLabel}</div>
                    </td>
                    <td className="py-3 px-4 text-right text-[#a1a1aa]">{row.e1Value}</td>
                    <td className="py-3 px-4 text-right font-medium text-[#fafafa]">{row.e2Value}</td>
                    <td className="py-3 px-4 text-right font-medium">
                      <span className={row.isSignificant ? 'text-[#10b981]' : 'text-[#fafafa]'}>
                        {row.diff}
                      </span>
                    </td>
                    <td className={`py-3 px-4 text-right ${row.isSignificant ? 'text-[#10b981] font-medium' : 'text-[#a1a1aa]'}`}>
                      {row.pairedTP}
                    </td>
                    <td className={`py-3 px-4 text-right ${row.isSignificant ? 'text-[#10b981] font-medium' : 'text-[#a1a1aa]'}`}>
                      {row.wilcoxonP}
                    </td>
                    <td className="py-3 pl-4 text-left text-[11px]">
                      {row.isSignificant ? (
                        <span className="text-[#10b981] font-medium">Significant (p &lt; 0.0125)</span>
                      ) : (
                        <span className="text-[#71717a]">Not statistically significant</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pt-2 text-[11px] text-[#71717a] font-mono leading-relaxed">
            * Note on percentage differences: L1 reduction of -11.9% is calculated as (0.0325 - 0.0369) / 0.0369. 
            MSE reduction of -24.6% is calculated as (0.002174 - 0.002883) / 0.002883. Primary metric family encompasses 
            Masked L1, MSE, PSNR, and SSIM with Bonferroni-corrected threshold α = 0.05 / 4 = 0.0125.
          </div>
        </div>

        {/* ---------------------------------------------------------------------
            SUBSECTION C: SSIM Confidence Interval Visualization
           --------------------------------------------------------------------- */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-7 border border-[#27272a] bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-6">
            <div className="border-b border-[#1c2331] pb-3">
              <div className="text-[10px] font-mono uppercase tracking-wider text-[#10b981]">Statistically Significant Result</div>
              <h3 className="text-xl font-medium text-[#fafafa]">Masked SSIM: Paired Difference & 95% Confidence Interval</h3>
            </div>

            {/* Custom Scientific Forest-Plot Style CI Graphic */}
            <div className="p-6 border border-[#1c2331] bg-[#030407] rounded-sm space-y-6">
              <div className="text-xs font-mono text-[#a1a1aa] flex justify-between">
                <span>Metric: Δ Masked SSIM (E2 − E1)</span>
                <span className="text-[#10b981]">N = 15 Pairs (df = 14)</span>
              </div>

              {/* Graphical axis & CI bar */}
              <div className="relative pt-6 pb-4">
                {/* Scale Axis Line: from -0.02 to +0.08 */}
                <div className="relative h-1 w-full bg-[#1c2331] rounded-full">
                  {/* Zero Reference Line at x = 20% (-0.02 to +0.08 range, zero is at 0.02 / 0.10 = 20%) */}
                  <div className="absolute top-[-14px] bottom-[-14px] left-[20%] w-[1px] bg-[#ef4444]/60" />
                  <div className="absolute top-[-26px] left-[20%] -translate-x-1/2 text-[10px] font-mono text-[#ef4444]">
                    Zero (0.0)
                  </div>

                  {/* 95% CI Range Bar: from +0.0171 (37.1%) to +0.0625 (82.5%) */}
                  <div className="absolute top-[-3px] left-[37.1%] right-[17.5%] h-2.5 bg-[#10b981]/30 border-y border-[#10b981] rounded-xs" />

                  {/* Left bound tick (+0.0171) */}
                  <div className="absolute top-[-8px] left-[37.1%] w-[2px] h-4 bg-[#10b981]" />
                  <div className="absolute top-4 left-[37.1%] -translate-x-1/2 text-[10px] font-mono text-[#a1a1aa]">
                    +0.0171
                  </div>

                  {/* Center Mean Point (+0.0398 at 59.8%) */}
                  <div className="absolute top-[-6px] left-[59.8%] -translate-x-1/2 w-4 h-4 rounded-full bg-[#10b981] border-2 border-[#030407]" />
                  <div className="absolute top-[-26px] left-[59.8%] -translate-x-1/2 text-xs font-mono font-medium text-[#10b981]">
                    +0.0398
                  </div>

                  {/* Right bound tick (+0.0625) */}
                  <div className="absolute top-[-8px] right-[17.5%] w-[2px] h-4 bg-[#10b981]" />
                  <div className="absolute top-4 right-[17.5%] -translate-x-1/2 text-[10px] font-mono text-[#a1a1aa]">
                    +0.0625
                  </div>
                </div>
              </div>

              {/* Statistical Details Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-4 border-t border-[#1c2331] text-[11px] font-mono">
                <div>
                  <div className="text-[#71717a]">Mean Delta</div>
                  <div className="text-[#10b981] font-medium">+0.0398</div>
                </div>
                <div>
                  <div className="text-[#71717a]">95% CI</div>
                  <div className="text-[#fafafa]">[+0.0171, +0.0625]</div>
                </div>
                <div>
                  <div className="text-[#71717a]">Paired t-test</div>
                  <div className="text-[#10b981] font-medium">p = 0.002101</div>
                </div>
                <div>
                  <div className="text-[#71717a]">Wilcoxon W</div>
                  <div className="text-[#10b981] font-medium">p = 0.001526</div>
                </div>
              </div>

              <p className="text-[11px] text-[#71717a] font-mono leading-relaxed">
                Because the entire 95% confidence interval strictly excludes zero and both parametric and non-parametric 
                p-values remain well below the Bonferroni-corrected threshold (α = 0.0125), structural similarity improvement 
                is statistically verified.
              </p>
            </div>
          </div>

          {/* ---------------------------------------------------------------------
              SUBSECTION D & E: Scientific Interpretation & Research Limitations
             --------------------------------------------------------------------- */}
          <div className="lg:col-span-5 space-y-6">
            {/* Experimental Interpretation */}
            <div className="border border-[#27272a] bg-[#080b10] p-6 rounded-sm space-y-3">
              <div className="text-xs font-mono uppercase tracking-wider text-[#a1a1aa]">
                Authoritative Scientific Interpretation
              </div>
              <p className="text-xs sm:text-sm text-[#fafafa] leading-relaxed font-normal">
                "Across the fresh held-out test cohort, E2 showed better aggregate values across all six reported metrics. 
                However, after applying the Bonferroni correction to the four primary metrics, only masked SSIM showed 
                statistically significant improvement. These results provide evidence of improved structural similarity, 
                but do not establish statistically significant improvement across every reconstruction metric."
              </p>
            </div>

            {/* Research Limitations Box */}
            <div className="border border-[#27272a] bg-[#080b10] p-6 rounded-sm space-y-3">
              <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-[#f59e0b]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#f59e0b]" />
                Research Caveats & Scope Limitations
              </div>
              <ul className="space-y-2 text-xs text-[#a1a1aa] leading-relaxed list-disc list-inside">
                <li>
                  <strong className="text-[#fafafa]">Pilot-Scale Evaluation Cohort:</strong> Evaluated on 15 held-out test ROIs (N=15, df=14), 
                  which provides limited sample size for detecting subtle pixel-level L1 and MSE differences across diverse global biomes.
                </li>
                <li>
                  <strong className="text-[#fafafa]">Temporally Distinct Reference Acquisitions:</strong> Clear reference targets represent 
                  temporally distinct acquisitions separated by multi-day revisit intervals, rather than concurrent same-second ground truth.
                </li>
                <li>
                  <strong className="text-[#fafafa]">Not a State-of-the-Art Claim:</strong> Architectures represent standard baseline 
                  models (~1.96M parameters) designed specifically for a controlled modality comparison, not benchmark maximization.
                </li>
                <li>
                  <strong className="text-[#fafafa]">Complementary Physical Roles:</strong> C-band SAR backscatter is influenced by 
                  surface roughness, dielectric properties, moisture, and imaging geometry. It provides complementary structural and surface information, 
                  not direct optical observations or color beneath clouds.
                </li>
                <li>
                  <strong className="text-[#fafafa]">Geographic Independence:</strong> Non-overlapping scene footprints alone do not 
                  establish geographic independence without comprehensive spatial cross-validation across macro climate regimes.
                </li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
