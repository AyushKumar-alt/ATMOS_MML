import React, { useState } from 'react';
import { SplitCompareViewport } from '../lab/SplitCompareViewport';

interface BandInfo {
  id: string;
  name: string;
  wavelength: string;
  resolution: string;
  role: string;
}

const S2_BANDS: BandInfo[] = [
  { id: 'B01', name: 'Coastal aerosol', wavelength: '443 nm', resolution: '60m', role: 'Atmospheric correction' },
  { id: 'B02', name: 'Blue', wavelength: '490 nm', resolution: '10m', role: 'Visible reflectance' },
  { id: 'B03', name: 'Green', wavelength: '560 nm', resolution: '10m', role: 'Visible reflectance' },
  { id: 'B04', name: 'Red', wavelength: '665 nm', resolution: '10m', role: 'Chlorophyll absorption' },
  { id: 'B05', name: 'Red edge 1', wavelength: '705 nm', resolution: '20m', role: 'Vegetation classification' },
  { id: 'B06', name: 'Red edge 2', wavelength: '740 nm', resolution: '20m', role: 'Leaf chlorophyll' },
  { id: 'B07', name: 'Red edge 3', wavelength: '783 nm', resolution: '20m', role: 'Canopy biomass' },
  { id: 'B08', name: 'NIR', wavelength: '842 nm', resolution: '10m', role: 'Biomass & water boundaries' },
  { id: 'B8A', name: 'Narrow NIR', wavelength: '865 nm', resolution: '20m', role: 'Vegetation indices' },
  { id: 'B09', name: 'Water vapour', wavelength: '945 nm', resolution: '60m', role: 'Atmospheric water' },
  { id: 'B10', name: 'SWIR - Cirrus', wavelength: '1375 nm', resolution: '60m', role: 'High-altitude cloud detection' },
  { id: 'B11', name: 'SWIR 1', wavelength: '1610 nm', resolution: '20m', role: 'Snow/ice/cloud discrimination' },
  { id: 'B12', name: 'SWIR 2', wavelength: '2190 nm', resolution: '20m', role: 'Soil & geology characterization' },
];

export const CapabilitiesSection: React.FC = () => {
  // 1 & 2: Split comparison mode
  const [compareMode, setCompareMode] = useState<'cloudy_vs_e2' | 'e1_vs_e2' | 'target_vs_e2'>('cloudy_vs_e2');

  // 3: Spectral band inspector
  const [selectedBand, setSelectedBand] = useState<string>('B04');

  // 4: SAR mode
  const [sarMode, setSarMode] = useState<'composite' | 'vv' | 'vh'>('composite');

  // 5: Error analysis mode
  const [errorMode, setErrorMode] = useState<'e1' | 'e2' | 'diff'>('diff');

  const selectedBandMeta = S2_BANDS.find((b) => b.id === selectedBand) || S2_BANDS[3];

  return (
    <section id="capabilities-section" className="relative border-t border-[#1c2331] bg-[#030407] py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-20">
        {/* Section Header */}
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 rounded-sm border border-[#27272a] bg-[#080b10] px-2.5 py-1 text-[11px] font-mono uppercase tracking-wider text-[#a1a1aa]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#10b981]" />
            Research Instrument Preview
          </div>
          <h2 className="text-3xl font-medium tracking-tight text-[#fafafa] sm:text-4xl">
            Explore the reconstruction, pixel by pixel.
          </h2>
          <p className="text-sm sm:text-base leading-relaxed text-[#a1a1aa]">
            Move beyond visual reconstruction. Inspect spectral information, compare model predictions, 
            and investigate where multimodal fusion changes the result using authentic held-out test data (ROI 382594).
          </p>
        </div>

        {/* ---------------------------------------------------------------------
            CAPABILITY A & B: Cloud Removal & Interactive Draggable Comparison
           --------------------------------------------------------------------- */}
        <div className="border border-[#27272a] bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1c2331] pb-4">
            <div>
              <div className="text-[10px] font-mono uppercase tracking-wider text-[#3b82f6]">Capability 01 & 02</div>
              <h3 className="text-xl font-medium text-[#fafafa]">Interactive Image Comparison & Reconstruction</h3>
            </div>
            
            {/* Layer Selection Pill */}
            <div className="flex flex-wrap items-center gap-1 rounded-sm border border-[#27272a] bg-[#030407] p-1 text-[11px] font-mono">
              <button
                type="button"
                onClick={() => setCompareMode('cloudy_vs_e2')}
                className={`px-3 py-1 rounded-xs transition-colors ${
                  compareMode === 'cloudy_vs_e2' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                }`}
              >
                Cloudy S2 vs E2
              </button>
              <button
                type="button"
                onClick={() => setCompareMode('e1_vs_e2')}
                className={`px-3 py-1 rounded-xs transition-colors ${
                  compareMode === 'e1_vs_e2' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                }`}
              >
                E1 Baseline vs E2 Fusion
              </button>
              <button
                type="button"
                onClick={() => setCompareMode('target_vs_e2')}
                className={`px-3 py-1 rounded-xs transition-colors ${
                  compareMode === 'target_vs_e2' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                }`}
              >
                Clear Target vs E2
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            {/* Interactive Draggable Split Viewport */}
            <div className="lg:col-span-8">
              <SplitCompareViewport
                leftImage={
                  compareMode === 'cloudy_vs_e2'
                    ? '/assets/roi382594_cloudy_rgb.png'
                    : compareMode === 'e1_vs_e2'
                    ? '/assets/roi382594_e1_rgb.png'
                    : '/assets/roi382594_target_rgb.png'
                }
                rightImage="/assets/roi382594_e2_rgb.png"
                leftLabel={
                  compareMode === 'cloudy_vs_e2'
                    ? 'Cloudy S2 Input (31.1% Cloud)'
                    : compareMode === 'e1_vs_e2'
                    ? 'E1 Optical Baseline (SSIM 0.701)'
                    : 'Clear Temporal Target'
                }
                rightLabel="E2 Multimodal Fusion (SSIM 0.801)"
                zoom={1.0}
                pan={{ x: 0, y: 0 }}
                pixelated={false}
              />
              <div className="mt-2 text-center text-[11px] font-mono text-[#71717a]">
                Drag divider horizontally to inspect reconstruction fidelity across cloud boundaries.
              </div>
            </div>

            {/* Observation Notes */}
            <div className="lg:col-span-4 space-y-4 text-xs">
              <div className="p-4 border border-[#1c2331] bg-[#030407] rounded-sm space-y-2">
                <span className="font-mono text-[#a1a1aa] uppercase text-[10px]">Comparative Finding</span>
                <p className="text-[#d4d4d8] leading-relaxed">
                  In cloud-contaminated regions, the E1 optical baseline produces smooth, desaturated approximations. 
                  E2 SAR-optical fusion restores high-frequency boundaries and land-cover geometry informed by radar backscatter.
                </p>
              </div>

              <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
                <div className="p-3 border border-[#1c2331] bg-[#030407] rounded-sm">
                  <div className="text-[#71717a]">E1 SSIM</div>
                  <div className="text-lg text-[#fafafa] font-medium">0.701</div>
                </div>
                <div className="p-3 border border-[#10b981]/30 bg-[#030407] rounded-sm">
                  <div className="text-[#10b981]">E2 SSIM</div>
                  <div className="text-lg text-[#10b981] font-medium">0.801 <span className="text-xs">(+0.100)</span></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* ---------------------------------------------------------------------
            CAPABILITY C: Spectral Band Inspection
           --------------------------------------------------------------------- */}
        <div className="border border-[#27272a] bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1c2331] pb-4">
            <div>
              <div className="text-[10px] font-mono uppercase tracking-wider text-[#3b82f6]">Capability 03</div>
              <h3 className="text-xl font-medium text-[#fafafa]">Multispectral Band Inspection</h3>
            </div>
            <span className="font-mono text-xs text-[#71717a]">13 Native Sentinel-2 Spectral Channels</span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            {/* Band Image Viewer */}
            <div className="lg:col-span-5 space-y-3">
              <div className="relative aspect-square w-full max-w-[380px] mx-auto overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
                <img
                  src={`/assets/roi382594_cloudy_${selectedBand}.png`}
                  alt={`Sentinel-2 Single Band ${selectedBand} (${selectedBandMeta.wavelength}) surface reflectance`}
                  width={256}
                  height={256}
                  loading="lazy"
                  decoding="async"
                  className="h-full w-full object-cover"
                />
                <div className="absolute bottom-2 left-2 rounded-xs bg-[#030407]/90 px-2 py-0.5 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                  BAND {selectedBand} · {selectedBandMeta.wavelength}
                </div>
              </div>
              <div className="text-center text-[11px] font-mono text-[#71717a]">
                Native single-band surface reflectance (percentile stretched for visualization).
              </div>
            </div>

            {/* Band Selector & Technical Telemetry */}
            <div className="lg:col-span-7 space-y-4">
              <div className="text-xs text-[#a1a1aa]">
                Select any of the 13 Sentinel-2 channels processed by the U-Net models:
              </div>

              {/* Band Pill Grid */}
              <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-1.5">
                {S2_BANDS.map((b) => (
                  <button
                    key={b.id}
                    type="button"
                    onClick={() => setSelectedBand(b.id)}
                    className={`p-2 text-left rounded-xs border text-[11px] font-mono transition-all ${
                      selectedBand === b.id
                        ? 'border-[#3b82f6] bg-[#3b82f6]/10 text-[#fafafa]'
                        : 'border-[#1c2331] bg-[#030407] text-[#71717a] hover:text-[#a1a1aa] hover:border-[#27272a]'
                    }`}
                  >
                    <div className="font-medium text-[#fafafa]">{b.id}</div>
                    <div className="text-[10px] text-[#71717a] truncate">{b.wavelength}</div>
                  </button>
                ))}
              </div>

              {/* Selected Band Spec Sheet */}
              <div className="p-4 border border-[#1c2331] bg-[#030407] rounded-sm space-y-2 text-xs font-mono">
                <div className="flex items-center justify-between border-b border-[#1c2331] pb-2">
                  <span className="text-[#a1a1aa]">Band Designation:</span>
                  <span className="text-[#fafafa] font-medium">{selectedBandMeta.id} — {selectedBandMeta.name}</span>
                </div>
                <div className="flex items-center justify-between border-b border-[#1c2331] pb-2">
                  <span className="text-[#a1a1aa]">Central Wavelength:</span>
                  <span className="text-[#fafafa]">{selectedBandMeta.wavelength}</span>
                </div>
                <div className="flex items-center justify-between border-b border-[#1c2331] pb-2">
                  <span className="text-[#a1a1aa]">Native Spatial Resolution:</span>
                  <span className="text-[#fafafa]">{selectedBandMeta.resolution}</span>
                </div>
                <div className="flex items-center justify-between pt-1">
                  <span className="text-[#a1a1aa]">Remote Sensing Role:</span>
                  <span className="text-[#3b82f6]">{selectedBandMeta.role}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* ---------------------------------------------------------------------
            CAPABILITY D & E: SAR Inspection & Reconstruction Error Analysis
           --------------------------------------------------------------------- */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Capability D: SAR Polarization Inspection */}
          <div className="border border-[#27272a] bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-5">
            <div className="flex items-center justify-between border-b border-[#1c2331] pb-3">
              <div>
                <div className="text-[10px] font-mono uppercase tracking-wider text-[#10b981]">Capability 04</div>
                <h3 className="text-lg font-medium text-[#fafafa]">Sentinel-1 SAR Polarization</h3>
              </div>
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

            <div className="relative aspect-square w-full max-w-[340px] mx-auto overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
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
              <div className="absolute bottom-2 left-2 rounded-xs bg-[#030407]/90 px-2 py-0.5 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                {sarMode === 'composite' ? 'RGB: R=VV, G=VH, B=Ratio' : `POLARIZATION: ${sarMode.toUpperCase()}`}
              </div>
            </div>

            <p className="text-xs text-[#a1a1aa] leading-relaxed">
              C-band microwave radar pulses (5.405 GHz) interact with ground texture and soil moisture. 
              Because radar is comparatively insensitive to non-precipitating clouds, it supplies invariant geometric 
              constraints for the E2 early-fusion pipeline.
            </p>
          </div>

          {/* Capability E: Reconstruction Error Heatmaps */}
          <div className="border border-[#27272a] bg-[#080b10] p-6 sm:p-8 rounded-sm space-y-5">
            <div className="flex items-center justify-between border-b border-[#1c2331] pb-3">
              <div>
                <div className="text-[10px] font-mono uppercase tracking-wider text-[#ef4444]">Capability 05</div>
                <h3 className="text-lg font-medium text-[#fafafa]">Reconstruction Error Analysis</h3>
              </div>
              <div className="flex items-center gap-1 rounded-sm border border-[#27272a] bg-[#030407] p-0.5 text-[10px] font-mono">
                <button
                  type="button"
                  onClick={() => setErrorMode('e1')}
                  className={`px-2 py-0.5 rounded-xs transition-colors ${
                    errorMode === 'e1' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                  }`}
                >
                  E1 Error
                </button>
                <button
                  type="button"
                  onClick={() => setErrorMode('e2')}
                  className={`px-2 py-0.5 rounded-xs transition-colors ${
                    errorMode === 'e2' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                  }`}
                >
                  E2 Error
                </button>
                <button
                  type="button"
                  onClick={() => setErrorMode('diff')}
                  className={`px-2 py-0.5 rounded-xs transition-colors ${
                    errorMode === 'diff' ? 'bg-[#18181b] text-[#fafafa]' : 'text-[#71717a] hover:text-[#a1a1aa]'
                  }`}
                >
                  Difference Map
                </button>
              </div>
            </div>

            <div className="relative aspect-square w-full max-w-[340px] mx-auto overflow-hidden rounded-sm border border-[#27272a] bg-[#030407]">
              <img
                src={
                  errorMode === 'e1'
                    ? '/assets/roi382594_e1_error.png'
                    : errorMode === 'e2'
                    ? '/assets/roi382594_e2_error.png'
                    : '/assets/roi382594_diff_error.png'
                }
                alt={`Spatial reconstruction error map (${errorMode}) for ROI 382594`}
                width={256}
                height={256}
                loading="lazy"
                decoding="async"
                className="h-full w-full object-cover"
              />
              <div className="absolute bottom-2 left-2 rounded-xs bg-[#030407]/90 px-2 py-0.5 text-[10px] font-mono text-[#fafafa] border border-[#27272a]">
                {errorMode === 'diff'
                  ? 'DIFF: E1 ERROR - E2 ERROR (RED=E2 BETTER)'
                  : `${errorMode.toUpperCase()} ABSOLUTE ERROR (|PRED - TARGET|)`}
              </div>
            </div>

            <div className="space-y-2 text-xs text-[#a1a1aa] leading-relaxed">
              <p>
                Calculated pixel-wise as <code className="font-mono text-[#fafafa]">|Prediction - Target|</code> across optical RGB channels. 
                In the difference map, red regions indicate spatial clusters where E2 multimodal fusion achieved lower reconstruction error than E1.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

