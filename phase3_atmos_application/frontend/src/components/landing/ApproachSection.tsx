import React, { useState } from 'react';

export const ApproachSection: React.FC = () => {
  const [sarMode, setSarMode] = useState<'composite' | 'vv' | 'vh'>('composite');

  return (
    <section id="approach-section" className="relative border-t border-[#1c2331] bg-[#030407] py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="max-w-2xl space-y-4">
          <div className="inline-flex items-center gap-2 rounded-sm border border-[#27272a] bg-[#080b10] px-2.5 py-1 text-[11px] font-mono uppercase tracking-wider text-[#a1a1aa]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#3b82f6]" />
            Dual-Modality Remote Sensing
          </div>
          <h2 className="text-3xl font-semibold tracking-tight text-[#fafafa] sm:text-4xl">
            Two sensors. Complementary information.
          </h2>
          <p className="text-sm sm:text-base leading-relaxed text-[#a1a1aa]">
            Passive optical reflection and active microwave backscatter observe fundamentally different physical properties of the Earth's surface. 
            By uniting both modalities, ATMOS leverages all-weather microwave structure to guide the reconstruction of compromised optical reflectance.
          </p>
        </div>

        {/* Dual Sensor Comparison Grid */}
        <div className="mt-12 grid grid-cols-1 gap-8 md:grid-cols-2">
          {/* Panel 1: Sentinel-2 Multispectral */}
          <div className="border border-[#27272a] bg-[#080b10] p-6 space-y-5 rounded-sm">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-[#3b82f6]">Passive Optical</span>
                <h3 className="text-lg font-medium text-[#fafafa]">Sentinel-2 Multispectral</h3>
              </div>
              <span className="font-mono text-xs text-[#71717a]">13 Spectral Bands</span>
            </div>

            {/* Optical Image Viewport */}
            <div className="relative aspect-square w-full overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
              <img
                src="/assets/roi382594_cloudy_rgb.png"
                alt="Sentinel-2 Optical Multispectral RGB for ROI 382594"
                width={256}
                height={256}
                loading="lazy"
                decoding="async"
                className="h-full w-full object-cover"
              />
              <div className="absolute bottom-3 left-3 rounded-sm bg-[#030407]/90 px-2 py-1 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                BANDS B04 (R), B03 (G), B02 (B)
              </div>
            </div>

            {/* Specifications & Scientific Role */}
            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2 border-y border-[#1c2331] py-3 text-[11px] font-mono">
                <div>
                  <span className="text-[#71717a]">WAVELENGTH:</span>
                  <div className="text-[#fafafa]">443 nm – 2190 nm</div>
                </div>
                <div>
                  <span className="text-[#71717a]">PHYSICAL PROPERTY:</span>
                  <div className="text-[#fafafa]">Solar Surface Reflectance</div>
                </div>
              </div>

              <p className="text-[#a1a1aa] leading-relaxed">
                Sentinel-2 measures solar radiance reflected from vegetation, soil, and water across 13 spectral channels, 
                including critical Red-Edge and SWIR bands. While spectrally rich, clouds and cloud shadows 
                substantially compromise or completely contaminate affected pixels.
              </p>
            </div>
          </div>

          {/* Panel 2: Sentinel-1 C-Band SAR */}
          <div className="border border-[#27272a] bg-[#080b10] p-6 space-y-5 rounded-sm">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-[#10b981]">Active Microwave Radar</span>
                <h3 className="text-lg font-medium text-[#fafafa]">Sentinel-1 C-Band SAR</h3>
              </div>
              
              {/* Polarization Selector */}
              <div className="flex items-center gap-1 rounded-sm border border-[#27272a] bg-[#030407] p-0.5 text-[10px] font-mono">
                <button
                  type="button"
                  onClick={() => setSarMode('composite')}
                  className={`px-2 py-0.5 rounded-xs transition-colors ${
                    sarMode === 'composite' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                  }`}
                >
                  RGB Comp
                </button>
                <button
                  type="button"
                  onClick={() => setSarMode('vv')}
                  className={`px-2 py-0.5 rounded-xs transition-colors ${
                    sarMode === 'vv' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                  }`}
                >
                  VV
                </button>
                <button
                  type="button"
                  onClick={() => setSarMode('vh')}
                  className={`px-2 py-0.5 rounded-xs transition-colors ${
                    sarMode === 'vh' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                  }`}
                >
                  VH
                </button>
              </div>
            </div>

            {/* SAR Image Viewport */}
            <div className="relative aspect-square w-full overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
              <img
                src={
                  sarMode === 'composite'
                    ? '/assets/roi382594_sar_composite.png'
                    : sarMode === 'vv'
                    ? '/assets/roi382594_sar_vv.png'
                    : '/assets/roi382594_sar_vh.png'
                }
                alt={`Sentinel-1 SAR C-band radar visualization (${sarMode}) for ROI 382594`}
                width={256}
                height={256}
                loading="lazy"
                decoding="async"
                className="h-full w-full object-cover"
              />
              <div className="absolute bottom-3 left-3 rounded-sm bg-[#030407]/90 px-2 py-1 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                {sarMode === 'composite'
                  ? 'COMPOSITE: R=VV, G=VH, B=VV/VH'
                  : `POLARIZATION: ${sarMode.toUpperCase()}`}
              </div>
            </div>

            {/* Specifications & Scientific Role */}
            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2 border-y border-[#1c2331] py-3 text-[11px] font-mono">
                <div>
                  <span className="text-[#71717a]">FREQUENCY:</span>
                  <div className="text-[#fafafa]">5.405 GHz (C-band, λ ≈ 5.6 cm)</div>
                </div>
                <div>
                  <span className="text-[#71717a]">PHYSICAL PROPERTY:</span>
                  <div className="text-[#fafafa]">Roughness & Dielectric Backscatter</div>
                </div>
              </div>

              <p className="text-[#a1a1aa] leading-relaxed">
                Sentinel-1 emits active microwave pulses that propagate through non-precipitating clouds with minimal attenuation. 
                SAR measures surface roughness, geometric structures, and moisture-dependent dielectric permittivity. 
                While SAR contains no optical color information, it provides invariant structural boundary cues beneath clouds.
              </p>
            </div>
          </div>
        </div>

        {/* Scientific Footnote */}
        <div className="mt-8 border border-[#27272a]/60 bg-[#080b10]/60 p-4 rounded-sm text-[11px] text-[#71717a] space-y-1">
          <div className="font-mono text-[#a1a1aa] uppercase tracking-wider text-[10px]">Methodological Clarification</div>
          <p>
            Co-registered imagery represents the same geographic ROI (ROI 382594), acquired at different revisit times where applicable. 
            Sentinel-1 and Sentinel-2 acquisitions are not strictly simultaneous. Furthermore, SAR does not directly observe optical colors; 
            our early-fusion model (E2) investigates whether complementary microwave structural boundaries reduce reconstruction ambiguity under cloud cover.
          </p>
        </div>
      </div>
    </section>
  );
};

