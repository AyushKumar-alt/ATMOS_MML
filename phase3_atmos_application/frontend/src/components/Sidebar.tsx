import React from 'react';
import {
  BarChart3,
  BookOpen,
  Database,
  Globe,
  LayoutDashboard,
  Layers,
} from 'lucide-react';
import { TabKey } from '../types/api';

interface SidebarProps {
  activeTab: TabKey;
  onSelectTab: (tab: TabKey) => void;
}

const navItems = [
  { key: 'landing', label: 'Home', icon: Globe },
  { key: 'overview', label: 'Overview', icon: LayoutDashboard },
  { key: 'lab', label: 'Cloud Removal Lab', icon: Layers },
  { key: 'evaluation', label: 'Evaluation Results', icon: BarChart3 },
  { key: 'dataset', label: 'Dataset Explorer', icon: Database },
  { key: 'about', label: 'About Research', icon: BookOpen },
] as const;

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, onSelectTab }) => (
  <aside className="flex min-h-0 w-full flex-col border-b border-[#27272a] bg-[#111114] md:min-h-screen md:w-[232px] md:flex-shrink-0 md:border-b-0 md:border-r">
    <div className="border-b border-[#27272a] px-5 py-5">
      <button
        type="button"
        onClick={() => onSelectTab('landing')}
        className="flex flex-col text-left transition-opacity hover:opacity-80 focus-visible:outline-none"
        title="Return to Landing Page"
      >
        <div className="text-sm font-semibold tracking-[0.16em] text-[#fafafa]">ATMOS</div>
        <div className="mt-1 text-[11px] text-[#71717a]">AI-Powered Earth Observation</div>
      </button>
    </div>

    <nav aria-label="Research sections" className="flex gap-1 overflow-x-auto p-2 md:flex-1 md:flex-col md:gap-0.5 md:p-3">
      {navItems.map(({ key, label, icon: Icon }) => {
        const isActive = activeTab === key;
        return (
          <button
            key={key}
            type="button"
            aria-current={isActive ? 'page' : undefined}
            onClick={() => onSelectTab(key)}
            className={`flex shrink-0 items-center gap-2.5 border-l-2 px-3 py-2 text-left text-xs transition-colors md:w-full ${
              isActive
                ? 'border-[#3b82f6] bg-[#18181b] text-[#fafafa]'
                : 'border-transparent text-[#a1a1aa] hover:bg-[#18181b] hover:text-[#fafafa]'
            }`}
          >
            <Icon aria-hidden="true" className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </button>
        );
      })}
    </nav>

    <div className="hidden border-t border-[#27272a] px-4 py-4 md:block">
      <div className="mb-2 text-[10px] uppercase tracking-[0.12em] text-[#71717a]">Research models</div>
      <div className="space-y-1.5 font-mono text-[10px] tabular-nums text-[#a1a1aa]">
        <div className="flex justify-between gap-3"><span>E1 Optical-Only</span><span>1.96M</span></div>
        <div className="flex justify-between gap-3"><span>E2 SAR-Optical</span><span>1.97M</span></div>
      </div>
    </div>
  </aside>
);
