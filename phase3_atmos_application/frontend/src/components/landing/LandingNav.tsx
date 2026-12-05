import React, { useState } from 'react';
import { TabKey } from '../../types/api';

interface LandingNavProps {
  onNavigateTab: (tab: TabKey) => void;
  onExploreClick: () => void;
  onProblemClick: () => void;
  onApproachClick: () => void;
  onArchitectureClick: () => void;
  onCapabilitiesClick: () => void;
  onResearchClick: () => void;
}

export const LandingNav: React.FC<LandingNavProps> = ({
  onNavigateTab,
  onExploreClick: _onExploreClick,
  onProblemClick,
  onApproachClick,
  onArchitectureClick,
  onCapabilitiesClick,
  onResearchClick,
}) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <header className="fixed top-0 left-0 right-0 z-50 border-b border-[#27272a]/60 bg-[#030407]/80 backdrop-blur-md transition-colors duration-200">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
            className="flex items-center gap-2.5 text-left focus-visible:outline-none"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-sm bg-[#111114] border border-[#27272a] text-xs font-medium text-[#fafafa] tracking-wider">
              AT
            </span>
            <div className="flex flex-col">
              <span className="text-sm font-medium tracking-wide text-[#fafafa]">
                ATMOS
              </span>
              <span className="text-[10px] tracking-wider uppercase text-[#71717a] font-mono">
                Earth Observation Research
              </span>
            </div>
          </button>
        </div>

        {/* Desktop Navigation Links */}
        <nav className="hidden md:flex items-center gap-7 text-xs font-medium text-[#a1a1aa]">
          <button
            type="button"
            onClick={onProblemClick}
            className="transition-colors hover:text-[#fafafa] focus-visible:outline-none"
          >
            The Problem
          </button>
          <button
            type="button"
            onClick={onApproachClick}
            className="transition-colors hover:text-[#fafafa] focus-visible:outline-none"
          >
            Approach
          </button>
          <button
            type="button"
            onClick={onArchitectureClick}
            className="transition-colors hover:text-[#fafafa] focus-visible:outline-none"
          >
            Architecture
          </button>
          <button
            type="button"
            onClick={onCapabilitiesClick}
            className="transition-colors hover:text-[#fafafa] focus-visible:outline-none"
          >
            Capabilities
          </button>
          <button
            type="button"
            onClick={onResearchClick}
            className="transition-colors hover:text-[#fafafa] focus-visible:outline-none"
          >
            Research
          </button>
        </nav>

        {/* Direct Workspace Launcher */}
        <div className="hidden sm:flex items-center gap-3">
          <button
            type="button"
            onClick={() => onNavigateTab('lab')}
            className="inline-flex items-center gap-1.5 rounded-sm border border-[#27272a] bg-[#111114] px-3 py-1.5 text-xs font-medium text-[#fafafa] transition-all hover:bg-[#18181b] hover:border-[#3f3f46] focus-visible:outline-none"
          >
            <span>Open Research Console</span>
            <span className="text-[#a1a1aa] font-mono text-[11px]">&rarr;</span>
          </button>
        </div>

        {/* Mobile menu trigger */}
        <div className="flex md:hidden">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="inline-flex items-center justify-center p-2 rounded-sm text-[#a1a1aa] hover:text-[#fafafa] hover:bg-[#111114] focus-visible:outline-none"
            aria-label="Toggle navigation menu"
          >
            <svg
              className="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              {mobileMenuOpen ? (
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M6 18L18 6M6 6l12 12"
                />
              ) : (
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M4 6h16M4 12h16M4 18h16"
                />
              )}
            </svg>
          </button>
        </div>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-[#27272a] bg-[#030407] px-4 pt-2 pb-4 space-y-1">
          <button
            type="button"
            onClick={() => {
              setMobileMenuOpen(false);
              onProblemClick();
            }}
            className="block w-full text-left px-3 py-2 text-xs font-medium text-[#a1a1aa] hover:text-[#fafafa] hover:bg-[#111114] rounded-sm"
          >
            The Problem
          </button>
          <button
            type="button"
            onClick={() => {
              setMobileMenuOpen(false);
              onApproachClick();
            }}
            className="block w-full text-left px-3 py-2 text-xs font-medium text-[#a1a1aa] hover:text-[#fafafa] hover:bg-[#111114] rounded-sm"
          >
            Approach
          </button>
          <button
            type="button"
            onClick={() => {
              setMobileMenuOpen(false);
              onArchitectureClick();
            }}
            className="block w-full text-left px-3 py-2 text-xs font-medium text-[#a1a1aa] hover:text-[#fafafa] hover:bg-[#111114] rounded-sm"
          >
            Architecture
          </button>
          <button
            type="button"
            onClick={() => {
              setMobileMenuOpen(false);
              onCapabilitiesClick();
            }}
            className="block w-full text-left px-3 py-2 text-xs font-medium text-[#a1a1aa] hover:text-[#fafafa] hover:bg-[#111114] rounded-sm"
          >
            Capabilities
          </button>
          <button
            type="button"
            onClick={() => {
              setMobileMenuOpen(false);
              onResearchClick();
            }}
            className="block w-full text-left px-3 py-2 text-xs font-medium text-[#a1a1aa] hover:text-[#fafafa] hover:bg-[#111114] rounded-sm"
          >
            Research
          </button>
          <div className="pt-2 border-t border-[#27272a]/60">
            <button
              type="button"
              onClick={() => {
                setMobileMenuOpen(false);
                onNavigateTab('lab');
              }}
              className="w-full text-center rounded-sm border border-[#27272a] bg-[#111114] px-3 py-2 text-xs font-medium text-[#fafafa] hover:bg-[#18181b]"
            >
              Open Research Console &rarr;
            </button>
          </div>
        </div>
      )}
    </header>
  );
};
