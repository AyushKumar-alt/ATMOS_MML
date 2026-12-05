import React, { useState } from 'react';

export const ProblemSection: React.FC = () => {
  const [showMask, setShowMask] = useState(false);

  return (
    <section id="problem-section" className="relative border-t border-[#1c2331] bg-[#030407] py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="max-w-2xl space-y-4">
          <div className="inline-flex items-center gap-2 rounded-sm border border-[#27272a] bg-[#080b10] px-2.5 py-1 text-[11px] font-mono uppercase tracking-wider text-[#a1a1aa]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#f59e0b]" />
            The Remote Sensing Challenge
          </div>
          <h2 className="text-3xl font-semibold tracking-tight text-[#fafafa] sm:text-4xl">
            When clouds obscure the signal.
          </h2>
          <p className="text-sm sm:text-base leading-relaxed text-[#a1a1aa]">
            Clouds and cloud shadows can substantially obscure or contaminate optical observations, 
            making surface reflectance unreliable or unavailable in affected pixels. In tropical, temperate, 
            and coastal biomes, prolonged cloud decks create persistent observational voids that disrupt 
            time-critical agricultural, ecological, and disaster monitoring.
          </p>
        </div>

        {/* Visual Inspection Panel */}
        <div className="mt-12 grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
          {/* Imagery Showcase (7 cols) */}
          <div className="lg:col-span-7 space-y-4">
            <div className="relative aspect-square w-full max-w-[560px] overflow-hidden rounded-sm border border-[#27272a] bg-[#080b10]">
              {/* Underlying Cloudy RGB Acquisition */}
              <img
                src="/assets/roi382594_cloudy_rgb.png"
                alt="Sentinel-2 Optical RGB acquisition for ROI 382594 with 31.1% cloud contamination"
                width={256}
                height={256}
                loading="lazy"
                decoding="async"
                className="h-full w-full object-cover"
              />

              {/* Cloud Mask Overlay */}
              {showMask && (
                <div className="absolute inset-0 bg-[#f59e0b]/25 mix-blend-screen pointer-events-none">
                  <img
                    src="/assets/roi382594_cloud_mask.png"
                    alt="Authoritative binary cloud mask overlay for ROI 382594"
                    width={256}
                    height={256}
                    loading="lazy"
                    decoding="async"
                    className="h-full w-full object-cover opacity-80 filter invert"
                  />
                </div>
              )}

              {/* Metadata Badges Overlay */}
              <div className="absolute top-3 left-3 flex items-center gap-2">
                <span className="rounded-sm bg-[#030407]/90 px-2 py-1 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                  ROI 382594 · SENTINEL-2
                </span>
                <span className="rounded-sm bg-[#080b10]/90 px-2 py-1 text-[10px] font-mono text-[#f59e0b] border border-[#27272a]">
                  31.1% CLOUD COVERAGE
                </span>
              </div>

              {/* Interactive Layer Toggle Overlay */}
              <div className="absolute bottom-3 right-3">
                <button
                  type="button"
                  onClick={() => setShowMask(!showMask)}
                  className="inline-flex items-center gap-2 rounded-sm border border-[#27272a] bg-[#080b10]/95 px-3 py-1.5 text-[11px] font-mono text-[#fafafa] backdrop-blur-sm transition-all hover:bg-[#111114] hover:border-[#3f3f46] focus-visible:outline-none"
                >
                  <span
                    className={`h-2 w-2 rounded-full transition-colors ${
                      showMask ? 'bg-[#f59e0b]' : 'bg-[#71717a]'
                    }`}
                  />
                  <span>{showMask ? 'Hide Cloud Mask' : 'Overlay Cloud Mask'}</span>
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-[11px] text-[#71717a] font-mono max-w-[560px]">
              <span>Real Sentinel-2 acquisition (Held-out test set)</span>
              <span>256 × 256 px · 10m Ground Sample Dist.</span>
            </div>
          </div>

          {/* Technical Narrative & Breakdown (5 cols) */}
          <div className="lg:col-span-5 space-y-6">
            <div className="border border-[#27272a] bg-[#080b10] p-6 space-y-4 rounded-sm">
              <h3 className="text-xs font-mono uppercase tracking-wider text-[#a1a1aa]">
                Atmospheric Interference Breakdown
              </h3>
              
              <div className="space-y-4 divide-y divide-[#1c2331] text-xs">
                <div className="pt-2 first:pt-0 space-y-1">
                  <div className="font-medium text-[#fafafa]">Optical Scattering & Absorption</div>
                  <p className="text-[#a1a1aa] leading-relaxed">
                    Condensed water droplets and ice particles scatter solar irradiance across visible, 
                    near-infrared (NIR), and shortwave infrared (SWIR) wavelengths, substituting ground signals with cloud albedo.
                  </p>
                </div>

                <div className="pt-4 space-y-1">
                  <div className="font-medium text-[#fafafa]">Cloud Shadow Contamination</div>
                  <p className="text-[#a1a1aa] leading-relaxed">
                    Oblique solar angles cast deep terrain shadows that severely depress surface radiance, 
                    causing non-linear spectral distortion across vegetation and soil indices.
                  </p>
                </div>

                <div className="pt-4 space-y-1">
                  <div className="font-medium text-[#fafafa]">Observation Voids in Single-Modality Workflows</div>
                  <p className="text-[#a1a1aa] leading-relaxed">
                    Traditional optical-only reconstruction models (E1 baseline) must guess missing landcover 
                    solely from contextual spatial boundaries, leading to blurry, low-fidelity structural approximations.
                  </p>
                </div>
              </div>
            </div>

            {/* Diagnostic Metric Callout */}
            <div className="border-l-2 border-[#f59e0b] bg-[#080b10] px-4 py-3 text-xs text-[#a1a1aa]">
              <span className="text-[#fafafa] font-medium">Demonstrated Impact:</span> In ROI 382594, 
              optical-only baseline reconstruction yields an SSIM of <span className="font-mono text-[#fafafa]">0.701</span>. 
              Multimodal fusion with C-band radar elevates structural fidelity to <span className="font-mono text-[#10b981]">0.801 (+0.100)</span>.
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

