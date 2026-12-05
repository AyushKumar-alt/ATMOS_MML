import React from 'react';
import { RefreshCw } from 'lucide-react';
import { TabKey } from '../types/api';

interface TopBarProps {
  activeTab: TabKey;
  isConnected: boolean;
  isLoading: boolean;
  device?: string;
  onRefresh: () => void;
}

const titles: Record<TabKey, string> = {
  landing: 'ATMOS Research',
  overview: 'Evaluation Overview',
  lab: 'Cloud Removal Lab',
  evaluation: 'Evaluation Results',
  dataset: 'Dataset Explorer',
  about: 'About Research',
};

export const TopBar: React.FC<TopBarProps> = ({
  activeTab,
  isConnected,
  isLoading,
  device,
  onRefresh,
}) => (
  <header className="sticky top-0 z-10 flex min-h-14 items-center justify-between gap-4 border-b border-[#27272a] bg-[#09090b]/95 px-4 py-3 backdrop-blur md:px-7">
    <h1 className="truncate text-sm font-medium text-[#fafafa]">{titles[activeTab]}</h1>
    <div className="flex shrink-0 items-center gap-4 text-[11px]">
      {device && (
        <span className="hidden font-mono text-[#71717a] sm:inline" title="Device reported by the backend">
          {device}
        </span>
      )}
      <span className="inline-flex items-center gap-2 text-[#a1a1aa]" role="status">
        <span className={`h-1.5 w-1.5 rounded-full ${isConnected ? 'bg-[#10b981]' : 'bg-[#ef4444]'}`} />
        {isConnected ? 'API online' : 'API offline'}
      </span>
      <button
        type="button"
        onClick={onRefresh}
        disabled={isLoading}
        aria-label="Refresh research data"
        className="border border-[#27272a] p-1.5 text-[#a1a1aa] hover:bg-[#18181b] hover:text-[#fafafa] disabled:opacity-50"
      >
        <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`} />
      </button>
    </div>
  </header>
);
