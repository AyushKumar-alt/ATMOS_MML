import React, { useRef } from 'react';
import { LandingNav } from '../components/landing/LandingNav';
import { OrbitalHero } from '../components/landing/OrbitalHero';
import { ProblemSection } from '../components/landing/ProblemSection';
import { ApproachSection } from '../components/landing/ApproachSection';
import { ModelArchitectureSection } from '../components/landing/ModelArchitectureSection';
import { CapabilitiesSection } from '../components/landing/CapabilitiesSection';
import { FindingsSection } from '../components/landing/FindingsSection';
import { LandingFooter } from '../components/landing/LandingFooter';
import { TabKey } from '../types/api';

interface LandingPageProps {
  onNavigateTab: (tab: TabKey) => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({ onNavigateTab }) => {
  const problemRef = useRef<HTMLDivElement>(null);
  const approachRef = useRef<HTMLDivElement>(null);
  const architectureRef = useRef<HTMLDivElement>(null);
  const capabilitiesRef = useRef<HTMLDivElement>(null);
  const findingsRef = useRef<HTMLDivElement>(null);

  const scrollToProblem = () => {
    problemRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToApproach = () => {
    approachRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToArchitecture = () => {
    architectureRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToCapabilities = () => {
    capabilitiesRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToFindings = () => {
    findingsRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <div className="min-h-screen bg-[#030407] text-[#fafafa] selection:bg-[#3b82f6]/30">
      {/* Persistent Minimal Landing Navigation */}
      <LandingNav
        onNavigateTab={onNavigateTab}
        onExploreClick={scrollToProblem}
        onProblemClick={scrollToProblem}
        onApproachClick={scrollToApproach}
        onArchitectureClick={scrollToArchitecture}
        onCapabilitiesClick={scrollToCapabilities}
        onResearchClick={scrollToFindings}
      />

      {/* 01. Cinematic Orbital Hero */}
      <OrbitalHero
        onNavigateTab={onNavigateTab}
        onExploreClick={scrollToProblem}
      />

      {/* 02. The Cloud Obstruction Problem */}
      <div ref={problemRef}>
        <ProblemSection />
      </div>

      {/* 03. Two Satellite Perspectives: Sentinel-2 and Sentinel-1 */}
      <div ref={approachRef}>
        <ApproachSection />
      </div>

      {/* 04. Multimodal Fusion & Model Architecture */}
      <div ref={architectureRef}>
        <ModelArchitectureSection />
      </div>

      {/* 05. Interactive Research Capabilities */}
      <div ref={capabilitiesRef}>
        <CapabilitiesSection />
      </div>

      {/* 06. Quantitative Results & Statistical Audit */}
      <div ref={findingsRef}>
        <FindingsSection />
      </div>

      {/* Transitional Console Launch Banner */}
      <section className="border-t border-[#1c2331] bg-[#030407] py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="border border-[#27272a] bg-[#080b10] p-8 sm:p-12 rounded-sm flex flex-col md:flex-row md:items-center md:justify-between gap-6">
            <div className="space-y-2 max-w-xl">
              <span className="text-[11px] font-mono uppercase tracking-widest text-[#3b82f6]">
                Interactive Research Workspace
              </span>
              <h3 className="text-xl sm:text-2xl font-medium text-[#fafafa]">
                Inspect all 15 held-out test scenes in the Lab.
              </h3>
              <p className="text-xs sm:text-sm text-[#a1a1aa] leading-relaxed">
                Directly compare optical baseline (E1) against multimodal SAR-optical fusion (E2) 
                with full-resolution spectral band inspection and absolute error heatmaps.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => onNavigateTab('lab')}
                className="inline-flex items-center gap-2 rounded-sm bg-[#fafafa] px-5 py-2.5 text-xs font-medium text-[#09090b] transition-all hover:bg-[#e4e4e7] focus-visible:outline-none"
              >
                <span>Launch Interactive Lab</span>
                <span className="font-mono text-[11px]">&rarr;</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigateTab('evaluation')}
                className="inline-flex items-center gap-2 rounded-sm border border-[#27272a] bg-[#111114] px-5 py-2.5 text-xs font-medium text-[#fafafa] transition-all hover:bg-[#18181b] focus-visible:outline-none"
              >
                Evaluation Audit
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* 07. Landing Footer */}
      <LandingFooter onNavigateTab={onNavigateTab} />
    </div>
  );
};
