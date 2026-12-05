import React from 'react';
import { TabKey } from '../../types/api';

interface LandingFooterProps {
  onNavigateTab: (tab: TabKey) => void;
}

export const LandingFooter: React.FC<LandingFooterProps> = ({ onNavigateTab }) => {
  return (
    <footer className="border-t border-[#1c2331] bg-[#020305] py-16 text-xs text-[#71717a]">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-12">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
          {/* Brand Info */}
          <div className="md:col-span-5 space-y-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-6 w-6 items-center justify-center rounded-sm bg-[#111114] border border-[#27272a] text-[11px] font-medium text-[#fafafa]">
                AT
              </span>
              <span className="text-sm font-medium tracking-wide text-[#fafafa]">
                ATMOS
              </span>
            </div>
            <p className="max-w-sm text-[#a1a1aa] leading-relaxed">
              Multimodal Earth observation research platform investigating SAR-optical early fusion 
              for cloud-obscured Sentinel-2 satellite imagery reconstruction.
            </p>
            <div className="font-mono text-[11px] text-[#71717a]">
              Phase 14G Academic Milestone · Held-Out Test Set (N=15)
            </div>
          </div>

          {/* Quick Links: Platform */}
          <div className="md:col-span-3 space-y-3">
            <div className="font-mono text-[11px] uppercase tracking-wider text-[#fafafa]">
              Research Workspace
            </div>
            <ul className="space-y-2">
              <li>
                <button
                  type="button"
                  onClick={() => onNavigateTab('lab')}
                  className="hover:text-[#fafafa] transition-colors focus-visible:outline-none"
                >
                  Cloud Removal Lab
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => onNavigateTab('overview')}
                  className="hover:text-[#fafafa] transition-colors focus-visible:outline-none"
                >
                  Macro Evaluation Overview
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => onNavigateTab('evaluation')}
                  className="hover:text-[#fafafa] transition-colors focus-visible:outline-none"
                >
                  Statistical Hypothesis Testing
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => onNavigateTab('dataset')}
                  className="hover:text-[#fafafa] transition-colors focus-visible:outline-none"
                >
                  Manifest & ROI Explorer
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => onNavigateTab('about')}
                  className="hover:text-[#fafafa] transition-colors focus-visible:outline-none"
                >
                  Methodology & Limitations
                </button>
              </li>
            </ul>
          </div>

          {/* Research Specifications */}
          <div className="md:col-span-4 space-y-3">
            <div className="font-mono text-[11px] uppercase tracking-wider text-[#fafafa]">
              Sensor & Model Specifications
            </div>
            <ul className="space-y-1.5 font-mono text-[11px]">
              <li>
                <span className="text-[#a1a1aa]">Optical Sensor:</span> Sentinel-2 MSI (13 Spectral Bands)
              </li>
              <li>
                <span className="text-[#a1a1aa]">Radar Sensor:</span> Sentinel-1 C-Band SAR (VV, VH)
              </li>
              <li>
                <span className="text-[#a1a1aa]">Baseline (E1):</span> 1.96M Parameters (13 In &rarr; 13 Out)
              </li>
              <li>
                <span className="text-[#a1a1aa]">Fusion (E2):</span> 1.97M Parameters (15 In &rarr; 13 Out)
              </li>
              <li>
                <span className="text-[#a1a1aa]">Target Reference:</span> Temporally distinct revisits
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom Hairline & Disclaimer */}
        <div className="border-t border-[#1c2331] pt-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 text-[11px]">
          <div>
            &copy; {new Date().getFullYear()} ATMOS Research Platform. Academic & Research Handover.
          </div>
          <div className="flex items-center gap-4 text-[#71717a]">
            <span>Inter-modality Earth Observation</span>
            <span>&bull;</span>
            <span>Non-commercial Research Pilot</span>
          </div>
        </div>
      </div>
    </footer>
  );
};

