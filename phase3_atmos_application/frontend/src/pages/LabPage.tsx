import React, { useState, useEffect, useRef } from 'react';
import {
  Layers,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  SlidersHorizontal,
  Grid3X3,
  Columns,
  Eye,
  Flame,
  Info,
  Link,
  Unlink,
} from 'lucide-react';
import { ROIDetail, ROIListItem, ROIPanelsResponse } from '../types/api';
import { api } from '../services/api';
import {
  formatCoordinates,
  formatSarGapHours,
  formatTargetGapDays,
} from '../utils/formatters';
import { ImagePanel } from '../components/ImagePanel';
import { SwipeCompare } from '../components/SwipeCompare';

interface LabPageProps {
  rois: ROIListItem[];
  selectedROIId: string;
  onSelectROI: (roiId: string) => void;
}

type ViewerMode = 'grid' | 'swipe' | 'dual' | 'bands' | 'errors';

export const LabPage: React.FC<LabPageProps> = ({
  rois,
  selectedROIId,
  onSelectROI,
}) => {
  const [detail, setDetail] = useState<ROIDetail | null>(null);
  const [panels, setPanels] = useState<ROIPanelsResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState<number>(0);

  // Viewer Navigation & Interaction States
  const [viewerMode, setViewerMode] = useState<ViewerMode>('grid');
  const [zoom, setZoom] = useState<number>(1.0);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [isSyncZoom, setIsSyncZoom] = useState<boolean>(true);
  const [fullscreenImage, setFullscreenImage] = useState<{ url: string; title: string } | null>(null);
  const [isFullscreenDragging, setIsFullscreenDragging] = useState<boolean>(false);
  const fullscreenDragStart = useRef<{ x: number; y: number }>({ x: 0, y: 0 });

  // Swipe Mode Selection
  const [swipeLeft, setSwipeLeft] = useState<string>('e1_rgb');
  const [swipeRight, setSwipeRight] = useState<string>('e2_rgb');

  // Dual Comparison Selection
  const [dualLeft, setDualLeft] = useState<string>('e1_rgb');
  const [dualRight, setDualRight] = useState<string>('e2_rgb');

  // Spectral Band Inspector States
  const [spectralSource, setSpectralSource] = useState<'cloudy' | 'target' | 'e1' | 'e2' | 'sar'>('cloudy');
  const [spectralBand, setSpectralBand] = useState<string>('B04');

  useEffect(() => {
    if (!fullscreenImage) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setFullscreenImage(null);
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [fullscreenImage]);

  useEffect(() => {
    if (!isFullscreenDragging) return;
    const move = (event: MouseEvent) => {
      setPan({
        x: event.clientX - fullscreenDragStart.current.x,
        y: event.clientY - fullscreenDragStart.current.y,
      });
    };
    const stop = () => setIsFullscreenDragging(false);
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', stop);
    return () => {
      window.removeEventListener('mousemove', move);
      window.removeEventListener('mouseup', stop);
    };
  }, [isFullscreenDragging]);

  // Ensure default ROI is selected
  useEffect(() => {
    if (!selectedROIId && rois.length > 0) {
      onSelectROI(rois[0].roi_id);
    }
  }, [selectedROIId, rois, onSelectROI]);

  // Load ROI Detail and Multi-Panel endpoints
  useEffect(() => {
    if (!selectedROIId) return;

    let isMounted = true;
    setIsLoading(true);
    setLoadError(null);
    setDetail(null);
    setPanels(null);

    Promise.all([
      api.getROIDetail(selectedROIId),
      api.getROIPanels(selectedROIId),
    ])
      .then(([detailData, panelsData]) => {
        if (isMounted) {
          setDetail(detailData);
          setPanels(panelsData);
        }
      })
      .catch((err) => {
        console.error('Failed to load ROI panels or detail:', err);
        if (isMounted) {
          setLoadError('Unable to load this ROI’s metrics and imagery. Check the API connection and retry.');
        }
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedROIId, reloadKey]);

  // Zoom / Pan handlers
  const handleZoomIn = () => setZoom((z) => Math.min(5.0, +(z + 0.5).toFixed(1)));
  const handleZoomOut = () => setZoom((z) => Math.max(1.0, +(z - 0.5).toFixed(1)));
  const handleResetZoom = () => {
    setZoom(1.0);
    setPan({ x: 0, y: 0 });
  };

  useEffect(() => {
    setZoom(1.0);
    setPan({ x: 0, y: 0 });
  }, [selectedROIId]);

  const panelOptions = [
    { key: 'cloudy_rgb', label: '1. Cloudy Optical S2' },
    { key: 'sar_composite', label: '2. Sentinel-1 SAR (VV/VH)' },
    { key: 'target_rgb', label: '3. Reference Target S2' },
    { key: 'e1_rgb', label: '4. E1 Optical Reconstruction' },
    { key: 'e2_rgb', label: '5. E2 Multimodal Reconstruction' },
    { key: 'e1_error', label: 'E1 Absolute Error Map' },
    { key: 'e2_error', label: 'E2 Absolute Error Map' },
    { key: 'diff_error', label: 'Difference Error Map (E1 - E2)' },
  ];

  return (
    <div className="space-y-6">
      {/* Top Controls Toolbar */}
      <div className="p-4 rounded-xl bg-[#111827] border border-slate-800 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        {/* ROI Selector */}
        <div className="flex items-center space-x-3">
          <div className="w-9 h-9 rounded-lg bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400 flex-shrink-0">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <label className="text-xs text-slate-400 font-mono">Select ROI:</label>
              <select
                value={selectedROIId}
                onChange={(e) => {
                  onSelectROI(e.target.value);
                  handleResetZoom();
                }}
                className="bg-slate-900 border border-slate-700 text-slate-100 text-xs font-mono rounded-lg px-2.5 py-1 focus:outline-none focus:border-cyan-500"
              >
                {rois.map((roi) => (
                  <option key={roi.roi_id} value={roi.roi_id}>
                    {roi.roi_id} (Cloud: {roi.input_cloud_coverage_pct.toFixed(0)}%)
                  </option>
                ))}
              </select>
            </div>
            <p className="text-[11px] text-slate-500 font-mono mt-0.5">
              15 authoritative fresh-test scenes
            </p>
          </div>
        </div>

        {/* Viewer Mode Switcher */}
        <div className="flex items-center space-x-1 bg-slate-900/80 p-1 rounded-lg border border-slate-800 text-xs font-medium">
          <button
            onClick={() => setViewerMode('grid')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded transition ${viewerMode === 'grid'
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
              : 'text-slate-400 hover:text-slate-200'
              }`}
            title="5-Panel Synchronized View"
          >
            <Grid3X3 className="w-3.5 h-3.5" />
            <span>5-Panel Grid</span>
          </button>



          <button
            onClick={() => setViewerMode('swipe')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded transition ${viewerMode === 'swipe'
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
              : 'text-slate-400 hover:text-slate-200'
              }`}
            title="Draggable Swipe Split Comparison"
          >
            <SlidersHorizontal className="w-3.5 h-3.5" />
            <span>Swipe Slider</span>
          </button>

          <button
            onClick={() => setViewerMode('dual')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded transition ${viewerMode === 'dual'
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
              : 'text-slate-400 hover:text-slate-200'
              }`}
            title="Side-by-side Dual Comparison"
          >
            <Columns className="w-3.5 h-3.5" />
            <span>Dual Compare</span>
          </button>

          <button
            onClick={() => setViewerMode('bands')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded transition ${viewerMode === 'bands'
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
              : 'text-slate-400 hover:text-slate-200'
              }`}
            title="Individual Spectral Bands"
          >
            <Eye className="w-3.5 h-3.5" />
            <span>Spectral Bands</span>
          </button>

          <button
            onClick={() => setViewerMode('errors')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded transition ${viewerMode === 'errors'
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
              : 'text-slate-400 hover:text-slate-200'
              }`}
            title="Error Heatmap Residuals"
          >
            <Flame className="w-3.5 h-3.5" />
            <span>Error Maps</span>
          </button>
        </div>

        {/* Zoom & Pan Controls */}
        <div className="flex items-center space-x-2">
          <div className="flex items-center bg-slate-900 border border-slate-700/80 rounded-lg p-0.5 text-xs text-slate-300">
            <button
              onClick={handleZoomOut}
              disabled={zoom <= 1.0}
              className="p-1.5 hover:bg-slate-800 rounded disabled:opacity-40"
              title="Zoom Out"
            >
              <ZoomOut className="w-3.5 h-3.5" />
            </button>
            <span className="px-2 font-mono text-[11px] font-semibold text-cyan-300 min-w-[36px] text-center">
              {zoom.toFixed(1)}x
            </span>
            <button
              onClick={handleZoomIn}
              disabled={zoom >= 5.0}
              className="p-1.5 hover:bg-slate-800 rounded disabled:opacity-40"
              title="Zoom In"
            >
              <ZoomIn className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={handleResetZoom}
              className="p-1.5 hover:bg-slate-800 rounded border-l border-slate-800 text-slate-400 hover:text-slate-200"
              title="Reset Zoom (1.0x)"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Sync Zoom Toggle */}
          <button
            onClick={() => setIsSyncZoom((s) => !s)}
            className={`flex items-center space-x-1 px-2.5 py-1.5 rounded-lg border text-xs font-mono transition ${isSyncZoom
              ? 'bg-cyan-950/40 text-cyan-300 border-cyan-700/60'
              : 'bg-slate-900 text-slate-400 border-slate-800'
              }`}
            title="Synchronize zoom and pan across panels"
          >
            {isSyncZoom ? <Link className="w-3 h-3 mr-1" /> : <Unlink className="w-3 h-3 mr-1 text-slate-500" />}
            <span>Sync</span>
          </button>
        </div>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-96 bg-[#111827] rounded-xl border border-slate-800">
          <div className="text-center space-y-2">
            <div className="w-8 h-8 border-3 border-cyan-500/30 border-t-cyan-400 rounded-full animate-spin mx-auto" />
            <p className="text-xs font-mono text-slate-400">Loading research imagery & predictions...</p>
          </div>
        </div>
      ) : loadError || !panels || !detail ? (
        <div className="flex min-h-72 items-center justify-center rounded-xl border border-rose-900/60 bg-[#111827] p-6 text-center">
          <div className="space-y-3">
            <p className="text-sm text-rose-200">{loadError || 'Failed to load research imagery & predictions.'}</p>
            <button
              onClick={() => setReloadKey((key) => key + 1)}
              className="rounded border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-mono text-slate-200 hover:border-cyan-700"
            >
              Retry
            </button>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6">
          {/* Main Visualizer Area */}
          <div className="space-y-4">
            {/* MODE 1: Five-Panel Synchronized Grid */}
            {viewerMode === 'grid' && (
              <div className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
                  <ImagePanel
                    id="cloudy"
                    className="md:col-span-1 xl:col-span-2"
                    title="1. Cloudy Optical S2"
                    badge="Input (13 Bands)"
                    badgeColor="amber"
                    subtitle="RGB (B04, B03, B02)"
                    imageUrl={panels.panels.cloudy_rgb}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />

                  <ImagePanel
                    id="sar"
                    className="md:col-span-1 xl:col-span-2"
                    title="2. Sentinel-1 SAR"
                    badge="SAR (VV, VH)"
                    badgeColor="cyan"
                    subtitle="R:VV, G:VH, B:Ratio composite"
                    imageUrl={panels.panels.sar_composite}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />

                  <ImagePanel
                    id="target"
                    className="md:col-span-1 xl:col-span-2"
                    title="3. Reference Target S2"
                    badge="Reference Target"
                    badgeColor="emerald"
                    subtitle="Clear temporal reference target"
                    imageUrl={panels.panels.target_rgb}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />

                  <ImagePanel
                    id="e1"
                    className="md:col-span-1 xl:col-span-3"
                    title="4. E1 Optical Pred"
                    badge="Baseline (Opt-Only)"
                    badgeColor="slate"
                    subtitle={`PSNR: ${detail.e1_masked_psnr.toFixed(2)} dB`}
                    imageUrl={panels.panels.e1_rgb}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />

                  <ImagePanel
                    id="e2"
                    className="md:col-span-1 xl:col-span-3"
                    title="5. E2 Multimodal Pred"
                    badge="SAR-Optical Fusion"
                    badgeColor="cyan"
                    subtitle={`PSNR: ${detail.e2_masked_psnr.toFixed(2)} dB`}
                    imageUrl={panels.panels.e2_rgb}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />
                </div>

                {/* Explanatory Caption */}
                <div className="p-3.5 rounded-lg bg-slate-900/60 border border-slate-800/80 text-xs text-slate-400 space-y-1">
                  <div className="flex items-center space-x-1.5 text-slate-200 font-semibold text-[11px]">
                    <Info className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Scientific Normalization & Sensor Conventions</span>
                  </div>
                  <p className="leading-relaxed text-[11px]">
                    <strong>Sentinel-2 Optical:</strong> Bands B04 (Red), B03 (Green), and B02 (Blue) normalized via <code className="text-cyan-400 font-mono">np.clip(pixel / 0.35, 0.0, 1.0)</code>.<br />
                    <strong>Sentinel-1 SAR:</strong> Dual-polarization C-band backscatter. The composite panel displays a false-color composite (R: VV, G: VH, B: VV-VH ratio) strictly for visual inspection; the E2 neural network input strictly takes 2 SAR channels (VV and VH).<br />
                    <strong>Reference Optical Target:</strong> Clear optical acquisition acquired with a {formatTargetGapDays(detail.target_input_gap_days)} gap. Note that this serves as an empirical reference target, not a concurrent ground truth.
                  </p>
                </div>
              </div>
            )}

            {/* MODE 2: Draggable Swipe Comparison */}
            {viewerMode === 'swipe' && (
              <div className="space-y-4">
                {/* Swipe Selectors */}
                <div className="flex flex-wrap items-center justify-between gap-3 p-3 bg-slate-900/60 border border-slate-800 rounded-lg text-xs font-mono">
                  <div className="flex items-center space-x-2">
                    <span className="text-cyan-300">Left Layer:</span>
                    <select
                      value={swipeLeft}
                      onChange={(e) => setSwipeLeft(e.target.value)}
                      className="bg-slate-800 border border-slate-700 text-slate-100 rounded px-2 py-1 text-xs"
                    >
                      {panelOptions.map((opt) => (
                        <option key={opt.key} value={opt.key}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex items-center space-x-2">
                    <span className="text-emerald-300">Right Layer:</span>
                    <select
                      value={swipeRight}
                      onChange={(e) => setSwipeRight(e.target.value)}
                      className="bg-slate-800 border border-slate-700 text-slate-100 rounded px-2 py-1 text-xs"
                    >
                      {panelOptions.map((opt) => (
                        <option key={opt.key} value={opt.key}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {/* Swipe Canvas */}
                <SwipeCompare
                  leftImage={panels.panels[swipeLeft]}
                  rightImage={panels.panels[swipeRight]}
                  leftLabel={panelOptions.find((p) => p.key === swipeLeft)?.label || 'Left'}
                  rightLabel={panelOptions.find((p) => p.key === swipeRight)?.label || 'Right'}
                  zoom={zoom}
                  pan={pan}
                />
              </div>
            )}

            {/* MODE 3: Dual Side-by-Side Comparison */}
            {viewerMode === 'dual' && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 p-3 bg-slate-900/60 border border-slate-800 rounded-lg text-xs font-mono">
                  <div className="flex items-center space-x-2">
                    <span className="text-cyan-300">Left Panel:</span>
                    <select
                      value={dualLeft}
                      onChange={(e) => setDualLeft(e.target.value)}
                      className="bg-slate-800 border border-slate-700 text-slate-100 rounded px-2 py-1 text-xs"
                    >
                      {panelOptions.map((opt) => (
                        <option key={opt.key} value={opt.key}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex items-center space-x-2">
                    <span className="text-emerald-300">Right Panel:</span>
                    <select
                      value={dualRight}
                      onChange={(e) => setDualRight(e.target.value)}
                      className="bg-slate-800 border border-slate-700 text-slate-100 rounded px-2 py-1 text-xs"
                    >
                      {panelOptions.map((opt) => (
                        <option key={opt.key} value={opt.key}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <ImagePanel
                    id="dual-left"
                    title={panelOptions.find((p) => p.key === dualLeft)?.label || 'Left'}
                    imageUrl={panels.panels[dualLeft]}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />

                  <ImagePanel
                    id="dual-right"
                    title={panelOptions.find((p) => p.key === dualRight)?.label || 'Right'}
                    imageUrl={panels.panels[dualRight]}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />
                </div>
              </div>
            )}

            {/* MODE 4: Spectral Band Inspector */}
            {viewerMode === 'bands' && (
              <div className="space-y-4">
                {/* Source & Band Selector Bar */}
                <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-slate-400">Modality / Source:</span>
                      <div className="flex items-center space-x-1 bg-slate-800/80 p-0.5 rounded border border-slate-700">
                        {(['cloudy', 'target', 'e1', 'e2', 'sar'] as const).map((s) => (
                          <button
                            key={s}
                            onClick={() => {
                              setSpectralSource(s);
                              if (s === 'sar') setSpectralBand('VV');
                              else if (!panels.available_bands.s2.includes(spectralBand)) setSpectralBand('B04');
                            }}
                            className={`px-2 py-1 rounded text-xs capitalize font-mono transition ${spectralSource === s
                              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
                              : 'text-slate-400 hover:text-slate-200'
                              }`}
                          >
                            {s === 'cloudy' ? 'Cloudy S2' : s === 'target' ? 'Reference S2' : s === 'e1' ? 'E1 Pred' : s === 'e2' ? 'E2 Pred' : 'SAR S1'}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-slate-400">Spectral Band:</span>
                      <select
                        value={spectralBand}
                        onChange={(e) => setSpectralBand(e.target.value)}
                        className="bg-slate-800 border border-slate-700 text-slate-100 rounded px-2.5 py-1 text-xs font-mono"
                      >
                        {spectralSource === 'sar'
                          ? panels.available_bands.sar.map((b) => (
                            <option key={b} value={b}>
                              {b} (C-band {b === 'VV' ? 'Co-polarized' : 'Cross-polarized'})
                            </option>
                          ))
                          : panels.available_bands.s2.map((b) => (
                            <option key={b} value={b}>
                              {b} {b === 'B02' && '(Blue 490nm)'}
                              {b === 'B03' && '(Green 560nm)'}
                              {b === 'B04' && '(Red 665nm)'}
                              {b === 'B08' && '(NIR 842nm)'}
                              {b === 'B11' && '(SWIR-1 1610nm)'}
                              {b === 'B12' && '(SWIR-2 2190nm)'}
                            </option>
                          ))}
                      </select>
                    </div>
                  </div>

                  {/* Spectral Description */}
                  <p className="text-[11px] text-slate-400 font-mono">
                    Single-band grayscale representation for {spectralSource.toUpperCase()} — {spectralBand}.
                    {spectralSource === 'sar'
                      ? ' Calibrated backscatter amplitude normalized in [0, 1].'
                      : ' Optical reflectance normalized in [0, 1] relative to reflectance ceiling (0.35/0.50).'}
                  </p>
                </div>

                {/* Band Image Canvas */}
                <div className="max-w-[500px] mx-auto">
                  <ImagePanel
                    id="single-band"
                    title={`${spectralSource.toUpperCase()} — Band ${spectralBand}`}
                    subtitle="Single-Band Sensor Channel"
                    imageUrl={api.getBandImageUrl(selectedROIId, spectralSource, spectralBand)}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />
                </div>
              </div>
            )}

            {/* MODE 5: Error Heatmaps */}
            {viewerMode === 'errors' && (
              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <ImagePanel
                    id="e1-err"
                    title="E1 RGB Absolute Error"
                    badge="Hot Colormap (0 - 0.25)"
                    badgeColor="amber"
                    subtitle={`L1: ${detail.e1_masked_l1.toFixed(4)}`}
                    imageUrl={panels.panels.e1_error}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />

                  <ImagePanel
                    id="e2-err"
                    title="E2 RGB Absolute Error"
                    badge="Hot Colormap (0 - 0.25)"
                    badgeColor="cyan"
                    subtitle={`L1: ${detail.e2_masked_l1.toFixed(4)}`}
                    imageUrl={panels.panels.e2_error}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />

                  <ImagePanel
                    id="diff-err"
                    title="Error Difference (E1 - E2)"
                    badge="Coolwarm Colormap"
                    badgeColor="emerald"
                    subtitle="Red: E2 lower error, Blue: E1 lower error"
                    imageUrl={panels.panels.diff_error}
                    zoom={zoom}
                    pan={pan}
                    isSyncZoom={isSyncZoom}
                    onPanChange={setPan}
                    onExpand={(url, t) => setFullscreenImage({ url, title: t })}
                  />
                </div>

                <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg text-xs text-slate-400 space-y-1">
                  <span className="font-semibold text-slate-300">Error Map Formulation:</span>
                  <p className="text-[11px] leading-relaxed">
                    Absolute error is computed pixel-wise as <code className="text-cyan-400">|Prediction - Target|</code> averaged over the RGB channels (B04, B03, B02) and masked by the clear target valid pixel mask (<code className="text-cyan-400 font-mono">M_valid</code>). Values are mapped to the <code className="font-mono text-amber-300">hot</code> colormap from 0.0 (black) to 0.25+ (white/yellow). The difference map shows E1 RGB error minus E2 RGB error: red indicates lower E2 error; blue indicates lower E1 error. This compares model errors and does not by itself establish SAR causality.
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* Sidebar Metadata & Metrics (1 col) */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
            {/* Metadata Card */}
            <div className="p-4 rounded-xl bg-[#111827] border border-slate-800 space-y-3">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono">
                Scene Metadata
              </h3>
              <div className="space-y-2 text-xs font-mono">
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-500">ROI Identifier:</span>
                  <span className="text-cyan-300 font-semibold">{detail.roi_id}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-500">Cloud Mask:</span>
                  <span className="text-slate-200 font-semibold">
                    {detail.input_cloud_coverage_pct.toFixed(2)}%
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-500">Valid Pixels:</span>
                  <span className="text-slate-200">
                    {(detail.valid_pixel_fraction * 100).toFixed(1)}% ({detail.valid_pixel_count.toLocaleString()})
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-500">Coordinates:</span>
                  <span className="text-slate-300 text-[11px]">
                    {formatCoordinates(detail.latitude, detail.longitude)}
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-500">Target Revisit:</span>
                  <span className="text-slate-300 text-[11px]">
                    {formatTargetGapDays(detail.target_input_gap_days)}
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-500">SAR Co-reg:</span>
                  <span className="text-slate-300 text-[11px]">
                    {formatSarGapHours(detail.sar_input_gap_hours)}
                  </span>
                </div>
              </div>
            </div>

            {/* Performance Comparison for this ROI */}
            <div className="p-4 rounded-xl bg-[#111827] border border-slate-800 space-y-3">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono">
                Evaluation Metrics (ROI)
              </h3>

              <div className="space-y-3 text-xs">
                {/* L1 */}
                <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">Masked L1:</span>
                    <span className={detail.delta_masked_l1 < 0 ? 'text-emerald-400 font-semibold' : 'text-slate-300'}>
                      Δ {detail.delta_masked_l1.toFixed(4)}
                    </span>
                  </div>
                  <div className="flex justify-between text-[11px] font-mono text-slate-500">
                    <span>E1: {detail.e1_masked_l1.toFixed(4)}</span>
                    <span className="text-slate-300">E2: {detail.e2_masked_l1.toFixed(4)}</span>
                  </div>
                </div>

                {/* MSE */}
                <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">Masked MSE:</span>
                    <span className={detail.delta_masked_mse < 0 ? 'text-emerald-400 font-semibold' : 'text-slate-300'}>
                      Δ {detail.delta_masked_mse.toFixed(5)}
                    </span>
                  </div>
                  <div className="flex justify-between text-[11px] font-mono text-slate-500">
                    <span>E1: {detail.e1_masked_mse.toFixed(5)}</span>
                    <span className="text-slate-300">E2: {detail.e2_masked_mse.toFixed(5)}</span>
                  </div>
                </div>

                {/* PSNR */}
                <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">Masked PSNR:</span>
                    <span className={detail.delta_masked_psnr > 0 ? 'text-emerald-400 font-semibold' : 'text-slate-300'}>
                      {detail.delta_masked_psnr > 0 ? '+' : ''}
                      {detail.delta_masked_psnr.toFixed(2)} dB
                    </span>
                  </div>
                  <div className="flex justify-between text-[11px] font-mono text-slate-500">
                    <span>E1: {detail.e1_masked_psnr.toFixed(2)} dB</span>
                    <span className="text-slate-300">E2: {detail.e2_masked_psnr.toFixed(2)} dB</span>
                  </div>
                </div>

                {/* SSIM */}
                <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">Masked SSIM:</span>
                    <span className={detail.delta_masked_ssim > 0 ? 'text-emerald-400 font-semibold' : 'text-slate-300'}>
                      {detail.delta_masked_ssim > 0 ? '+' : ''}
                      {detail.delta_masked_ssim.toFixed(4)}
                    </span>
                  </div>
                  <div className="flex justify-between text-[11px] font-mono text-slate-500">
                    <span>E1: {detail.e1_masked_ssim.toFixed(4)}</span>
                    <span className="text-slate-300">E2: {detail.e2_masked_ssim.toFixed(4)}</span>
                  </div>
                </div>

                {/* RGB Metrics */}
                <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">RGB PSNR:</span>
                    <span className="text-cyan-400 font-semibold">
                      {detail.delta_rgb_psnr > 0 ? '+' : ''}
                      {detail.delta_rgb_psnr.toFixed(2)} dB
                    </span>
                  </div>
                  <div className="flex justify-between text-[11px] font-mono text-slate-500">
                    <span>E1: {detail.e1_rgb_psnr.toFixed(2)} dB</span>
                    <span className="text-slate-300">E2: {detail.e2_rgb_psnr.toFixed(2)} dB</span>
                  </div>
                </div>

                <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">RGB SSIM:</span>
                    <span className="text-cyan-400 font-semibold">
                      {detail.delta_rgb_ssim > 0 ? '+' : ''}
                      {detail.delta_rgb_ssim.toFixed(4)}
                    </span>
                  </div>
                  <div className="flex justify-between text-[11px] font-mono text-slate-500">
                    <span>E1: {detail.e1_rgb_ssim.toFixed(4)}</span>
                    <span className="text-slate-300">E2: {detail.e2_rgb_ssim.toFixed(4)}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Fullscreen Single Image Modal */}
      {fullscreenImage && (
        <div className="fixed inset-0 z-50 bg-black/90 backdrop-blur-sm p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-200 p-2">
            <span className="font-mono text-sm font-semibold">{fullscreenImage.title}</span>
            <div className="flex items-center gap-2">
              <button onClick={handleZoomOut} disabled={zoom <= 1} className="rounded bg-slate-800 p-2 text-slate-200 disabled:opacity-40" aria-label="Zoom out">
                <ZoomOut className="h-4 w-4" />
              </button>
              <span className="min-w-12 text-center font-mono text-xs text-cyan-300">{zoom.toFixed(1)}x</span>
              <button onClick={handleZoomIn} disabled={zoom >= 5} className="rounded bg-slate-800 p-2 text-slate-200 disabled:opacity-40" aria-label="Zoom in">
                <ZoomIn className="h-4 w-4" />
              </button>
              <button onClick={handleResetZoom} className="rounded bg-slate-800 p-2 text-slate-200" aria-label="Reset zoom">
                <RotateCcw className="h-4 w-4" />
              </button>
              <button
                onClick={() => setFullscreenImage(null)}
                className="px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs font-mono"
              >
                Close [ESC]
              </button>
            </div>
          </div>
          <div className="flex-1 flex items-center justify-center p-2 overflow-auto">
            <img
              src={fullscreenImage.url}
              alt={fullscreenImage.title}
              onMouseDown={(event) => {
                if (zoom <= 1) return;
                setIsFullscreenDragging(true);
                fullscreenDragStart.current = {
                  x: event.clientX - pan.x,
                  y: event.clientY - pan.y,
                };
              }}
              className={`h-[min(80vh,1200px)] w-[min(90vw,1200px)] object-contain [image-rendering:pixelated] ${zoom > 1 ? 'cursor-grab active:cursor-grabbing' : ''
                }`}
              style={{
                transform: `scale(${zoom}) translate(${pan.x / zoom}px, ${pan.y / zoom}px)`,
                transformOrigin: 'center center',
                transition: isFullscreenDragging ? 'none' : 'transform 0.1s ease-out',
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
};
