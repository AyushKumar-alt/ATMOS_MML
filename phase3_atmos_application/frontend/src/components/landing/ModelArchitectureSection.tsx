import React from 'react';

export const ModelArchitectureSection: React.FC = () => {
  return (
    <section id="architecture-section" className="relative border-t border-[#1c2331] bg-[#030407] py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 rounded-sm border border-[#27272a] bg-[#080b10] px-2.5 py-1 text-[11px] font-mono uppercase tracking-wider text-[#a1a1aa]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#3b82f6]" />
            Deep Learning Reconstruction Architecture
          </div>
          <h2 className="text-3xl font-medium tracking-tight text-[#fafafa] sm:text-4xl">
            Reconstructing what clouds conceal.
          </h2>
          <p className="text-sm sm:text-base leading-relaxed text-[#a1a1aa]">
            Two U-Net reconstruction models investigate whether complementary Sentinel-1 radar observations can 
            improve the reconstruction of cloud-obscured Sentinel-2 imagery. Both architectures operate under 
            near-identical parameter budgets to ensure rigorous comparative evaluation.
          </p>
        </div>

        {/* Dual Architecture Pipelines */}
        <div className="mt-16 space-y-12">
          {/* PIPELINE 1: MODEL E1 — Optical-Only Baseline */}
          <div className="border border-[#27272a] bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1c2331] pb-4">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-[#71717a]">Experiment 1</span>
                <h3 className="text-xl font-medium text-[#fafafa]">E1 — Optical-Only Baseline</h3>
              </div>
              <div className="flex items-center gap-2 text-xs font-mono text-[#a1a1aa]">
                <span className="bg-[#111114] border border-[#27272a] px-2.5 py-1 rounded-xs">
                  13 IN → 13 OUT
                </span>
                <span className="bg-[#111114] border border-[#27272a] px-2.5 py-1 rounded-xs">
                  1,960,845 PARAMS
                </span>
              </div>
            </div>

            {/* Architecture Flow: Desktop horizontal, Mobile stacked */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
              {/* Input: 13 Optical Channels */}
              <div className="lg:col-span-4 space-y-3">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-[#a1a1aa]">INPUT LAYER</span>
                  <span className="text-[#3b82f6]">13 S2 Bands</span>
                </div>
                <div className="relative aspect-square w-full max-w-[280px] mx-auto overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
                  <img
                    src="/assets/roi382594_cloudy_rgb.png"
                    alt="Sentinel-2 Input (Cloudy) for ROI 382594"
                    width={256}
                    height={256}
                    loading="lazy"
                    decoding="async"
                    className="h-full w-full object-cover"
                  />
                  <div className="absolute bottom-2 left-2 rounded-xs bg-[#030407]/90 px-2 py-0.5 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                    B01–B12 (13 channels)
                  </div>
                </div>
                <p className="text-[11px] text-[#71717a] text-center sm:text-left leading-normal">
                  Passive optical radiance contaminated by cloud cover and shadows.
                </p>
              </div>

              {/* Encoder-Decoder Backbone */}
              <div className="lg:col-span-4 flex flex-col items-center justify-center p-4 border border-[#1c2331] bg-[#030407]/60 rounded-sm space-y-3">
                <div className="flex items-center gap-2 text-xs font-mono text-[#fafafa]">
                  <span className="text-[#71717a]">&rarr;</span>
                  <span>U-Net Backbone</span>
                  <span className="text-[#71717a]">&rarr;</span>
                </div>
                <div className="w-full space-y-2 py-2">
                  <div className="flex items-center justify-between text-[11px] font-mono text-[#71717a] border-b border-[#1c2331] pb-1">
                    <span>Encoder</span>
                    <span>4 Contracting Stages</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] font-mono text-[#71717a] border-b border-[#1c2331] pb-1">
                    <span>Skip Connections</span>
                    <span>Concatenation</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] font-mono text-[#71717a] pb-1">
                    <span>Decoder</span>
                    <span>4 Expanding Stages</span>
                  </div>
                </div>
                <div className="text-[11px] font-mono text-[#71717a] text-center">
                  13 Optical Channels &rarr; U-Net &rarr; 13 Reconstructed Channels
                </div>
              </div>

              {/* Output: 13 Reconstructed Optical Channels */}
              <div className="lg:col-span-4 space-y-3">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-[#a1a1aa]">RECONSTRUCTED OUTPUT</span>
                  <span className="text-[#fafafa]">13 S2 Bands</span>
                </div>
                <div className="relative aspect-square w-full max-w-[280px] mx-auto overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
                  <img
                    src="/assets/roi382594_e1_rgb.png"
                    alt="E1 Optical-Only Reconstruction for ROI 382594"
                    width={256}
                    height={256}
                    loading="lazy"
                    decoding="async"
                    className="h-full w-full object-cover"
                  />
                  <div className="absolute bottom-2 left-2 rounded-xs bg-[#030407]/90 px-2 py-0.5 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                    E1 Output (RGB render)
                  </div>
                </div>
                <p className="text-[11px] text-[#71717a] text-center sm:text-left leading-normal">
                  Surface estimation inferred without structural radar guidance.
                </p>
              </div>
            </div>
          </div>

          {/* PIPELINE 2: MODEL E2 — SAR-Optical Early Fusion */}
          <div className="border border-[#3b82f6]/40 bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1c2331] pb-4">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-[#3b82f6]">Experiment 2</span>
                <h3 className="text-xl font-medium text-[#fafafa]">E2 — SAR-Optical Early Fusion</h3>
              </div>
              <div className="flex items-center gap-2 text-xs font-mono text-[#a1a1aa]">
                <span className="bg-[#111114] border border-[#3b82f6]/50 text-[#60a5fa] px-2.5 py-1 rounded-xs">
                  15 IN (13 S2 + 2 S1) &rarr; 13 OUT
                </span>
                <span className="bg-[#111114] border border-[#27272a] px-2.5 py-1 rounded-xs">
                  1,968,541 PARAMS
                </span>
              </div>
            </div>

            {/* Architecture Flow: Desktop horizontal, Mobile stacked */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
              {/* Input: 13 Optical + 2 SAR Channels */}
              <div className="lg:col-span-4 space-y-3">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-[#a1a1aa]">MULTIMODAL INPUT</span>
                  <span className="text-[#3b82f6]">15 Channels Total</span>
                </div>
                <div className="grid grid-cols-2 gap-2 max-w-[280px] mx-auto">
                  <div className="relative aspect-square overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
                    <img
                      src="/assets/roi382594_cloudy_rgb.png"
                      alt="Sentinel-2 Optical (13 channels) for ROI 382594"
                      width={256}
                      height={256}
                      loading="lazy"
                      decoding="async"
                      className="h-full w-full object-cover"
                    />
                    <div className="absolute bottom-1 left-1 rounded-xs bg-[#030407]/90 px-1.5 py-0.5 text-[9px] font-mono text-[#fafafa]">
                      S2 (13 ch)
                    </div>
                  </div>
                  <div className="relative aspect-square overflow-hidden rounded-sm border border-[#3b82f6]/50 bg-[#030407]">
                    <img
                      src="/assets/roi382594_sar_composite.png"
                      alt="Sentinel-1 SAR (VV + VH) for ROI 382594"
                      width={256}
                      height={256}
                      loading="lazy"
                      decoding="async"
                      className="h-full w-full object-cover"
                    />
                    <div className="absolute bottom-1 left-1 rounded-xs bg-[#030407]/90 px-1.5 py-0.5 text-[9px] font-mono text-[#60a5fa]">
                      S1 (VV+VH)
                    </div>
                  </div>
                </div>
                <p className="text-[11px] text-[#71717a] text-center sm:text-left leading-normal">
                  Stacked early-fusion tensor combining optical reflectance and penetrating C-band radar backscatter.
                </p>
              </div>

              {/* Encoder-Decoder Backbone */}
              <div className="lg:col-span-4 flex flex-col items-center justify-center p-4 border border-[#3b82f6]/30 bg-[#030407]/80 rounded-sm space-y-3">
                <div className="flex items-center gap-2 text-xs font-mono text-[#fafafa]">
                  <span className="text-[#3b82f6]">&rarr;</span>
                  <span>Early-Fusion U-Net</span>
                  <span className="text-[#3b82f6]">&rarr;</span>
                </div>
                <div className="w-full space-y-2 py-2">
                  <div className="flex items-center justify-between text-[11px] font-mono text-[#71717a] border-b border-[#1c2331] pb-1">
                    <span>Input Projection</span>
                    <span className="text-[#60a5fa]">15 &rarr; 64 Channels</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] font-mono text-[#71717a] border-b border-[#1c2331] pb-1">
                    <span>Backbone Capacity</span>
                    <span>1.97M Parameters (+0.39%)</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] font-mono text-[#71717a] pb-1">
                    <span>Target Reconstruction</span>
                    <span>13 Spectral Bands</span>
                  </div>
                </div>
                <div className="text-[11px] font-mono text-[#60a5fa] text-center">
                  13 Optical + 2 SAR Channels &rarr; U-Net &rarr; 13 Reconstructed Channels
                </div>
              </div>

              {/* Output: 13 Reconstructed Optical Channels */}
              <div className="lg:col-span-4 space-y-3">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-[#a1a1aa]">RECONSTRUCTED OUTPUT</span>
                  <span className="text-[#10b981]">13 S2 Bands</span>
                </div>
                <div className="relative aspect-square w-full max-w-[280px] mx-auto overflow-hidden rounded-sm border border-[#10b981]/50 bg-[#030407]">
                  <img
                    src="/assets/roi382594_e2_rgb.png"
                    alt="E2 Multimodal Reconstruction for ROI 382594"
                    width={256}
                    height={256}
                    loading="lazy"
                    decoding="async"
                    className="h-full w-full object-cover"
                  />
                  <div className="absolute bottom-2 left-2 rounded-xs bg-[#030407]/90 px-2 py-0.5 text-[10px] font-mono text-[#10b981] border border-[#10b981]/30">
                    E2 Output (SSIM: 0.801)
                  </div>
                </div>
                <p className="text-[11px] text-[#71717a] text-center sm:text-left leading-normal">
                  Reconstructed surface guided by invariant microwave boundary cues.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Compact Technical Parameter Specification */}
        <div className="mt-12 border border-[#27272a] bg-[#080b10] p-6 rounded-sm">
          <div className="text-xs font-mono uppercase tracking-wider text-[#a1a1aa] mb-4">
            Model Configuration & Parameter Specification
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs font-mono">
              <thead>
                <tr className="border-b border-[#1c2331] text-left text-[11px] text-[#71717a]">
                  <th className="py-2 pr-4 font-normal">PROPERTY</th>
                  <th className="py-2 px-4 font-normal text-right">E1 (OPTICAL-ONLY)</th>
                  <th className="py-2 pl-4 font-normal text-right text-[#60a5fa]">E2 (SAR-OPTICAL FUSION)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1c2331] text-[#fafafa] tabular-nums">
                <tr>
                  <td className="py-2.5 pr-4 text-[#a1a1aa]">Sentinel-2 Inputs</td>
                  <td className="py-2.5 px-4 text-right">13 channels</td>
                  <td className="py-2.5 pl-4 text-right">13 channels</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-[#a1a1aa]">Sentinel-1 SAR Inputs</td>
                  <td className="py-2.5 px-4 text-right text-[#71717a]">0</td>
                  <td className="py-2.5 pl-4 text-right text-[#60a5fa]">2 (VV, VH)</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-[#a1a1aa]">Total Input Channels</td>
                  <td className="py-2.5 px-4 text-right">13</td>
                  <td className="py-2.5 pl-4 text-right text-[#60a5fa]">15</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-[#a1a1aa]">Output Channels</td>
                  <td className="py-2.5 px-4 text-right">13</td>
                  <td className="py-2.5 pl-4 text-right">13</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-[#a1a1aa]">Architecture</td>
                  <td className="py-2.5 px-4 text-right">U-Net</td>
                  <td className="py-2.5 pl-4 text-right">U-Net</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-[#a1a1aa]">Fusion Strategy</td>
                  <td className="py-2.5 px-4 text-right text-[#71717a]">None</td>
                  <td className="py-2.5 pl-4 text-right text-[#60a5fa]">Early Fusion (Channel Concatenation)</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-4 text-[#a1a1aa]">Parameters</td>
                  <td className="py-2.5 px-4 text-right">1,960,845</td>
                  <td className="py-2.5 pl-4 text-right font-medium">1,968,541 (+0.39%)</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        {/* Scientific Caveat Footnote */}
        <div className="mt-6 border-l-2 border-[#3b82f6] bg-[#080b10] px-4 py-3 text-xs text-[#a1a1aa]">
          <span className="text-[#fafafa] font-medium">Methodological Distinction:</span> SAR provides complementary 
          backscatter information about surface properties (roughness, geometric structures, moisture). 
          It does not directly recover optical reflectance or colour. Furthermore, E2 is not a higher-capacity 
          model (differing by only 7,696 parameters in the first conv layer due to 2 additional input channels), 
          ensuring performance gains stem from complementary information rather than model size.
        </div>
      </div>
    </section>
  );
};

