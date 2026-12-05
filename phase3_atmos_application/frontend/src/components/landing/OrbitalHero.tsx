import React from 'react';
import { TabKey } from '../../types/api';

interface OrbitalHeroProps {
  onNavigateTab: (tab: TabKey) => void;
  onExploreClick: () => void;
}

export const OrbitalHero: React.FC<OrbitalHeroProps> = ({
  onNavigateTab,
  onExploreClick,
}) => {
  return (
    <section className="relative h-screen w-full overflow-hidden bg-[#030407] select-none">
      {/* 
        Orbital Background Layer:
        Uses the authentic reference image, scaled and positioned so Earth's illuminated 
        atmospheric limb curves across the upper horizon, and deep space black fills the canvas.
        Subtle hardware-accelerated pan & scale drift with static fallback for reduced-motion.
      */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        <div
          className="absolute inset-0 bg-cover bg-center sm:bg-right-top transition-transform duration-1000 ease-out will-change-transform motion-safe:animate-orbital-drift"
          style={{
            backgroundImage: "url('/assets/orbital_reference.jpg')",
            backgroundSize: 'cover',
            backgroundPosition: 'center 20%',
          }}
        />

        {/* Deep space top/left gradient vignette to naturally blend with #030407 canvas */}
        <div className="absolute inset-0 bg-gradient-to-t from-[#030407] via-transparent to-[#030407]/60" />
        <div className="absolute inset-0 bg-gradient-to-r from-[#030407]/80 via-[#030407]/30 to-transparent" />
      </div>

      {/* Hero Content Container */}
      <div className="relative z-10 mx-auto flex h-full max-w-7xl flex-col justify-between px-4 pb-12 pt-24 sm:px-6 lg:px-8">
        {/* Top spacer to balance visual weight */}
        <div className="hidden sm:block" />

        {/* Core Hero Headline & Mission Copy */}
        <div className="max-w-2xl space-y-6">
          {/* Eyebrow Label */}
          <div className="inline-flex items-center gap-2 rounded-sm border border-[#27272a]/80 bg-[#080b10]/90 px-2.5 py-1 text-[11px] font-mono uppercase tracking-wider text-[#a1a1aa] backdrop-blur-sm">
            <span className="h-1.5 w-1.5 rounded-full bg-[#3b82f6] animate-pulse" />
            Earth Observation Research · Phase 14G
          </div>

          {/* Primary Headline */}
          <h1 className="text-4xl font-semibold tracking-tight text-[#fafafa] sm:text-5xl lg:text-6xl leading-[1.1]">
            See beyond <br />
            <span className="text-[#a1a1aa] font-normal">the clouds.</span>
          </h1>

          {/* Supporting Description */}
          <p className="max-w-xl text-sm sm:text-base leading-relaxed text-[#a1a1aa] font-normal">
            Multimodal SAR-optical research for reconstructing cloud-obscured Sentinel-2 satellite imagery. 
            Investigating complementary C-band microwave backscatter to restore compromised surface observations.
          </p>

          {/* Action CTAs */}
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="button"
              onClick={onExploreClick}
              className="inline-flex items-center justify-center rounded-sm bg-[#fafafa] px-5 py-2.5 text-xs font-medium text-[#09090b] transition-all hover:bg-[#e4e4e7] focus-visible:outline-none"
            >
              Explore Platform
            </button>
            <button
              type="button"
              onClick={() => onNavigateTab('lab')}
              className="inline-flex items-center justify-center gap-2 rounded-sm border border-[#27272a] bg-[#080b10]/80 px-5 py-2.5 text-xs font-medium text-[#fafafa] backdrop-blur-sm transition-all hover:bg-[#111114] hover:border-[#3f3f46] focus-visible:outline-none"
            >
              <span>Launch Lab</span>
              <span className="font-mono text-[11px] text-[#71717a]">&rarr;</span>
            </button>
          </div>
        </div>

        {/* Bottom Telemetry Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-t border-[#27272a]/60 pt-4 text-[11px] text-[#71717a] font-mono">
          <div className="flex items-center gap-6">
            <span>
              <span className="text-[#a1a1aa]">MODALITIES:</span> Sentinel-2 Optical (13B) + Sentinel-1 SAR (C-band)
            </span>
            <span className="hidden md:inline">
              <span className="text-[#a1a1aa]">TEST SET:</span> 15 Held-Out ROIs
            </span>
          </div>

          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={onExploreClick}
              className="inline-flex items-center gap-1.5 text-[#a1a1aa] hover:text-[#fafafa] transition-colors focus-visible:outline-none"
            >
              <span>Scroll to overview</span>
              <svg className="w-3.5 h-3.5 animate-bounce" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V3" />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </section>
  );
};

