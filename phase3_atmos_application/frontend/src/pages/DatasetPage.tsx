import React, { useMemo, useState } from 'react';
import { AlertCircle, Search } from 'lucide-react';
import { DatasetOverview, DatasetROI, TabKey } from '../types/api';
import { formatCoordinates, formatSarGapHours, formatTargetGapDays } from '../utils/formatters';

interface DatasetPageProps {
  dataset: DatasetOverview | null;
  isLoading: boolean;
  onSelectROI: (roiId: string) => void;
  onNavigateTab: (tab: TabKey) => void;
}

type CoverageFilter = 'all' | 'clear' | 'partial' | 'fully-masked' | 'unknown';

function matchesCoverage(roi: DatasetROI, filter: CoverageFilter): boolean {
  if (filter === 'all') return true;
  if (roi.input_cloud_coverage == null) return filter === 'unknown';
  if (filter === 'clear') return roi.input_cloud_coverage === 0;
  if (filter === 'partial') return roi.input_cloud_coverage > 0 && roi.input_cloud_coverage < 1;
  if (filter === 'fully-masked') return roi.input_cloud_coverage === 1;
  return false;
}

export const DatasetPage: React.FC<DatasetPageProps> = ({
  dataset,
  isLoading,
  onSelectROI,
  onNavigateTab,
}) => {
  const [query, setQuery] = useState('');
  const [split, setSplit] = useState('all');
  const [coverage, setCoverage] = useState<CoverageFilter>('all');
  const [sortAscending, setSortAscending] = useState(true);

  const displayedROIs = useMemo(() => {
    const items = (dataset?.rois ?? []).filter((roi) => (
      roi.roi_id.toLowerCase().includes(query.trim().toLowerCase())
      && (split === 'all' || roi.split === split)
      && matchesCoverage(roi, coverage)
    ));
    return items.sort((a, b) => sortAscending
      ? a.roi_id.localeCompare(b.roi_id, undefined, { numeric: true })
      : b.roi_id.localeCompare(a.roi_id, undefined, { numeric: true }));
  }, [dataset, query, split, coverage, sortAscending]);

  if (isLoading) return <div className="py-24 text-center text-xs text-[#71717a]">Loading dataset manifests…</div>;
  if (!dataset) {
    return (
      <div className="flex items-center gap-3 border border-[#27272a] bg-[#111114] px-4 py-5 text-sm text-[#a1a1aa]">
        <AlertCircle className="h-4 w-4 text-[#ef4444]" /> Dataset manifests unavailable.
      </div>
    );
  }

  const filters: { value: CoverageFilter; label: string }[] = [
    { value: 'all', label: 'All coverage' },
    { value: 'clear', label: 'Clear · 0%' },
    { value: 'partial', label: 'Partial · 0–100%' },
    { value: 'fully-masked', label: 'Fully cloud-masked · 100%' },
    { value: 'unknown', label: 'Not reported' },
  ];

  return (
    <div className="page-stack">
      <div>
        <div className="text-[10px] uppercase tracking-[0.14em] text-[#71717a]">Phase 14G · manifest inventory</div>
        <h2 className="mt-1 text-lg font-medium text-[#fafafa]">Dataset Explorer</h2>
        <p className="mt-1 text-xs text-[#a1a1aa]">Split counts and ROI metadata read from the frozen Phase 14G manifests.</p>
      </div>

      <section className="section-surface">
        <div className="grid grid-cols-2 divide-x divide-[#27272a] md:grid-cols-4">
          {dataset.splits.map((item) => (
            <div key={item.split} className="px-4 py-3">
              <div className="text-[11px] text-[#a1a1aa]">{item.label}</div>
              <div className="mono-value mt-1 text-xl text-[#fafafa]">{item.roi_count}</div>
              <div className="mt-0.5 text-[10px] text-[#71717a]">ROIs</div>
            </div>
          ))}
        </div>
        <div className="border-t border-[#27272a] px-4 py-2 text-[10px] text-[#71717a]">
          {dataset.total_roi_count} ROIs across the training, validation and fresh held-out test manifests.
        </div>
      </section>

      <section className="section-surface">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#27272a] p-3">
          <label className="flex items-center gap-2 border border-[#27272a] px-2.5 py-1.5 text-[#a1a1aa]">
            <Search className="h-3.5 w-3.5" aria-hidden="true" />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search ROI ID"
              aria-label="Search ROI identifier"
              className="w-32 bg-transparent text-xs text-[#fafafa] outline-none placeholder:text-[#71717a]"
            />
          </label>
          <div className="flex flex-wrap gap-2">
            <select
              value={split}
              onChange={(event) => setSplit(event.target.value)}
              aria-label="Filter by dataset split"
              className="border border-[#27272a] bg-[#09090b] px-2.5 py-1.5 text-xs text-[#d4d4d8]"
            >
              <option value="all">All splits</option>
              {dataset.splits.map((item) => <option key={item.split} value={item.split}>{item.label}</option>)}
            </select>
            <select
              value={coverage}
              onChange={(event) => setCoverage(event.target.value as CoverageFilter)}
              aria-label="Filter by cloud mask coverage"
              className="border border-[#27272a] bg-[#09090b] px-2.5 py-1.5 text-xs text-[#d4d4d8]"
            >
              {filters.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="data-table min-w-[900px] text-xs">
            <thead>
              <tr>
                <th>
                  <button type="button" onClick={() => setSortAscending((value) => !value)} className="hover:text-[#fafafa]">
                    ROI ID {sortAscending ? '↑' : '↓'}
                  </button>
                </th>
                <th>Split</th><th className="text-right">Cloud mask coverage</th>
                <th>Coordinates</th><th className="text-right">Target gap</th><th className="text-right">SAR gap</th><th className="text-right">Inspection</th>
              </tr>
            </thead>
            <tbody>
              {displayedROIs.map((roi) => {
                const canInspect = roi.split === 'held_out_test';
                return (
                  <tr key={`${roi.split}-${roi.roi_id}`}>
                    <td className="mono-value text-[#fafafa]">{roi.roi_id}</td>
                    <td className="text-[#a1a1aa]">{roi.split_label}</td>
                    <td className="mono-value text-right">
                      {roi.input_cloud_coverage_pct == null ? '—' : `${roi.input_cloud_coverage_pct.toFixed(1)}%`}
                    </td>
                    <td className="mono-value">{formatCoordinates(roi.latitude, roi.longitude)}</td>
                    <td className="text-right text-[#a1a1aa]">{formatTargetGapDays(roi.target_input_gap_days)}</td>
                    <td className="text-right text-[#a1a1aa]">{formatSarGapHours(roi.sar_input_gap_hours)}</td>
                    <td className="text-right">
                      {canInspect ? (
                        <button
                          type="button"
                          onClick={() => {
                            onSelectROI(roi.roi_id);
                            onNavigateTab('lab');
                          }}
                          className="text-[#a1a1aa] underline decoration-[#52525b] underline-offset-2 hover:text-[#fafafa]"
                        >
                          Open Lab
                        </button>
                      ) : <span className="text-[10px] text-[#52525b]">Test set only</span>}
                    </td>
                  </tr>
                );
              })}
              {displayedROIs.length === 0 && (
                <tr><td colSpan={7} className="py-8 text-center text-[#71717a]">No ROIs match the selected filters.</td></tr>
              )}
            </tbody>
          </table>
        </div>
        <div className="border-t border-[#27272a] px-4 py-2 text-[10px] leading-relaxed text-[#71717a]">
          Cloud coverage is reported only for the held-out test cohort, from the corrected evaluation CSV. “Fully cloud-masked” means 100% binary cloud-mask occupancy; it does not imply physical opacity. Coordinates and temporal gaps come from the manifests.
        </div>
      </section>
    </div>
  );
};
