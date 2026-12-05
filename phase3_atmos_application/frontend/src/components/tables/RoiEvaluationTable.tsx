import React, { useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import { ROIListItem } from '../../types/api';

type SortKey = 'coverage' | 'l1' | 'psnr' | 'ssim';

interface RoiEvaluationTableProps {
  rois: ROIListItem[];
  onInspect: (roiId: string) => void;
}

const sortFields: Record<SortKey, (roi: ROIListItem) => number> = {
  coverage: (roi) => roi.input_cloud_coverage,
  l1: (roi) => roi.delta_masked_l1,
  psnr: (roi) => roi.delta_masked_psnr,
  ssim: (roi) => roi.delta_masked_ssim,
};

export const RoiEvaluationTable: React.FC<RoiEvaluationTableProps> = ({ rois, onInspect }) => {
  const [query, setQuery] = useState('');
  const [sortKey, setSortKey] = useState<SortKey>('coverage');
  const [ascending, setAscending] = useState(true);

  const visibleROIs = useMemo(() => {
    const filtered = rois.filter((roi) => roi.roi_id.toLowerCase().includes(query.trim().toLowerCase()));
    return [...filtered].sort((a, b) => {
      const direction = ascending ? 1 : -1;
      return (sortFields[sortKey](a) - sortFields[sortKey](b)) * direction;
    });
  }, [rois, query, sortKey, ascending]);

  const chooseSort = (key: SortKey) => {
    if (sortKey === key) setAscending((value) => !value);
    else {
      setSortKey(key);
      setAscending(key === 'coverage' || key === 'l1');
    }
  };

  const header = (label: string, key?: SortKey, alignRight = false) => (
    <th key={label} className={alignRight ? 'text-right' : ''}>
      {key ? (
        <button type="button" onClick={() => chooseSort(key)} className="hover:text-[#fafafa]">
          {label}{sortKey === key ? (ascending ? ' ↑' : ' ↓') : ''}
        </button>
      ) : label}
    </th>
  );

  return (
    <section className="section-surface">
      <div className="section-heading mx-4 mt-4">
        <div>
          <h2 className="text-sm font-medium text-[#fafafa]">Held-out ROI results</h2>
          <p className="mt-1 text-[11px] text-[#71717a]">Corrected per-ROI evaluation metrics · 15 scenes</p>
        </div>
        <label className="flex items-center gap-2 border border-[#27272a] px-2.5 py-1.5 text-[#a1a1aa]">
          <Search className="h-3.5 w-3.5" aria-hidden="true" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search ROI"
            aria-label="Search ROI identifier"
            className="w-28 bg-transparent text-xs text-[#fafafa] outline-none placeholder:text-[#71717a]"
          />
        </label>
      </div>
      <div className="overflow-x-auto">
        <table className="data-table min-w-[980px] text-xs">
          <thead>
            <tr>
              {header('ROI ID')}
              {header('Cloud coverage', 'coverage', true)}
              {header('E1 L1', undefined, true)}
              {header('E2 L1', undefined, true)}
              {header('E1 PSNR', undefined, true)}
              {header('E2 PSNR', undefined, true)}
              {header('Δ PSNR', 'psnr', true)}
              {header('E1 SSIM', undefined, true)}
              {header('E2 SSIM', undefined, true)}
              {header('Δ SSIM', 'ssim', true)}
            </tr>
          </thead>
          <tbody>
            {visibleROIs.map((roi) => (
              <tr
                key={roi.roi_id}
                role="link"
                aria-label={`Inspect ${roi.roi_id} in the Cloud Removal Lab`}
                onClick={() => onInspect(roi.roi_id)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    onInspect(roi.roi_id);
                  }
                }}
                tabIndex={0}
                className="cursor-pointer"
                title={`Inspect ${roi.roi_id} in the Cloud Removal Lab`}
              >
                <td className="mono-value text-[#fafafa]">{roi.roi_id}</td>
                <td className="mono-value text-right">{roi.input_cloud_coverage_pct.toFixed(1)}%</td>
                <td className="mono-value text-right">{roi.e1_masked_l1.toFixed(4)}</td>
                <td className="mono-value text-right">{roi.e2_masked_l1.toFixed(4)}</td>
                <td className="mono-value text-right">{roi.e1_masked_psnr.toFixed(2)}</td>
                <td className="mono-value text-right">{roi.e2_masked_psnr.toFixed(2)}</td>
                <td className="mono-value text-right">{roi.delta_masked_psnr > 0 ? '+' : ''}{roi.delta_masked_psnr.toFixed(2)}</td>
                <td className="mono-value text-right">{roi.e1_masked_ssim.toFixed(4)}</td>
                <td className="mono-value text-right">{roi.e2_masked_ssim.toFixed(4)}</td>
                <td className="mono-value text-right">{roi.delta_masked_ssim > 0 ? '+' : ''}{roi.delta_masked_ssim.toFixed(4)}</td>
              </tr>
            ))}
            {visibleROIs.length === 0 && (
              <tr><td colSpan={10} className="py-8 text-center text-[#71717a]">No ROIs match this search.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="border-t border-[#27272a] px-4 py-2 text-[10px] text-[#71717a]">
        E2 − E1 delta for PSNR and SSIM. L1 values are shown from the corrected per-ROI CSV.
      </div>
    </section>
  );
};
