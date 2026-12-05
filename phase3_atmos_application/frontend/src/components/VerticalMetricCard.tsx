import React, { useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LabelList,
  CartesianGrid,
} from 'recharts';

interface VerticalMetricCardProps {
  label: string;
  sublabel: string;
  unit: string;
  digits: number;
  e1: number;
  e2: number;
  lowerIsBetter?: boolean;
}

function getDomainAndTicks(e1: number, e2: number, _lowerIsBetter: boolean, unit: string) {
  const minVal = Math.min(e1, e2);
  const maxVal = Math.max(e1, e2);

  if (unit === 'dB') {
    const min = Math.max(0, Math.floor(minVal - 1.5));
    const max = Math.ceil(maxVal + 1.5);
    const ticks: number[] = [];
    for (let t = min; t <= max; t += 2) ticks.push(t);
    return { domain: [min, max], ticks, tickFormatter: (v: number) => `${v}` };
  }
  if (unit.includes('index')) {
    const min = Math.max(0, Math.floor(minVal * 10) / 10 - 0.05);
    const max = Math.min(1, Math.ceil(maxVal * 10) / 10 + 0.05);
    const ticks: number[] = [];
    for (let t = min; t <= max + 0.001; t += 0.05) ticks.push(Number(t.toFixed(2)));
    return { domain: [min, max], ticks, tickFormatter: (v: number) => v.toFixed(2) };
  }
  if (unit.includes('²')) {
    const max = Number((Math.ceil(maxVal * 1000 + 0.5) / 1000).toFixed(4));
    const step = 0.001;
    const ticks: number[] = [];
    for (let t = 0; t <= max + 0.0001; t += step) ticks.push(Number(t.toFixed(3)));
    return { domain: [0, max], ticks, tickFormatter: (v: number) => v.toFixed(3) };
  }
  const max = Number((Math.ceil(maxVal * 100 + 0.5) / 100).toFixed(3));
  const step = 0.01;
  const ticks: number[] = [];
  for (let t = 0; t <= max + 0.001; t += step) ticks.push(Number(t.toFixed(2)));
  return { domain: [0, max], ticks, tickFormatter: (v: number) => v.toFixed(2) };
}

export const VerticalMetricCard: React.FC<VerticalMetricCardProps> = ({
  label,
  sublabel,
  unit,
  digits,
  e1,
  e2,
  lowerIsBetter = false,
}) => {
  const [hoveredBar, setHoveredBar] = useState<string | null>(null);

  const delta = e2 - e1;
  const isImproved = lowerIsBetter ? delta < 0 : delta > 0;
  const percentChange = e1 !== 0 ? ((delta / e1) * 100).toFixed(1) : '0';

  const chartData = [
    {
      name: 'E1 Baseline',
      shortName: 'E1',
      modelType: 'Optical-Only',
      value: e1,
    },
    {
      name: 'E2 Fusion',
      shortName: 'E2',
      modelType: 'SAR-Optical Early Fusion',
      value: e2,
    },
  ];

  const uniqueId = label.toLowerCase().replace(/[^a-z0-9]/g, '-');
  const { domain, ticks, tickFormatter } = getDomainAndTicks(e1, e2, lowerIsBetter, unit);

  return (
    <div className="group relative flex flex-col justify-between rounded-sm border border-[#27272a] bg-[#111114] p-4 transition-all duration-200 hover:border-[#3b82f6]/40 hover:shadow-lg hover:shadow-black/50">
      {/* Top Header */}
      <div>
        <div className="flex items-start justify-between gap-2">
          <div>
            <h3 className="text-xs font-semibold tracking-tight text-[#fafafa]">{label}</h3>
            <p className="mt-0.5 text-[10px] text-[#71717a] font-mono">{sublabel}</p>
          </div>
          <span className="shrink-0 rounded-xs border border-[#27272a] bg-[#18181b] px-1.5 py-0.5 text-[9px] font-mono text-[#a1a1aa]">
            {unit}
          </span>
        </div>

        {/* Delta Callout */}
        <div className="mt-2.5 flex items-center justify-between border-b border-[#1c2331] pb-2 text-[10px] font-mono">
          <span className="text-[#71717a]">
            {lowerIsBetter ? '↓ Lower is better' : '↑ Higher is better'}
          </span>
          <span
            className={`inline-flex items-center rounded-xs px-1.5 py-0.5 font-semibold tabular-nums border ${
              isImproved
                ? 'bg-[#10b981]/10 text-[#10b981] border-[#10b981]/25'
                : 'bg-[#71717a]/10 text-[#a1a1aa] border-[#71717a]/25'
            }`}
          >
            {delta > 0 ? `+${percentChange}%` : `${percentChange}%`} ({delta > 0 ? `+${delta.toFixed(digits)}` : delta.toFixed(digits)})
          </span>
        </div>
      </div>

      {/* Main Vertical Bar Chart Viewport with SVG Gradients & Interactive Labels */}
      <div className="my-3.5 h-48 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={chartData}
            margin={{ top: 22, right: 10, left: -22, bottom: 4 }}
            barCategoryGap="28%"
            onMouseMove={(state: any) => {
              if (state && state.activePayload && state.activePayload.length > 0) {
                setHoveredBar(state.activePayload[0].payload.shortName);
              }
            }}
            onMouseLeave={() => setHoveredBar(null)}
          >
            <defs>
              <linearGradient id={`grad-e1-${uniqueId}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#94a3b8" stopOpacity={0.9} />
                <stop offset="100%" stopColor="#475569" stopOpacity={0.5} />
              </linearGradient>
              <linearGradient id={`grad-e2-${uniqueId}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#60a5fa" stopOpacity={1} />
                <stop offset="100%" stopColor="#2563eb" stopOpacity={0.75} />
              </linearGradient>
              <linearGradient id={`grad-e1-hover-${uniqueId}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#cbd5e1" stopOpacity={1} />
                <stop offset="100%" stopColor="#64748b" stopOpacity={0.8} />
              </linearGradient>
              <linearGradient id={`grad-e2-hover-${uniqueId}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#93c5fd" stopOpacity={1} />
                <stop offset="100%" stopColor="#3b82f6" stopOpacity={0.95} />
              </linearGradient>
            </defs>

            <CartesianGrid strokeDasharray="3 3" stroke="#1f2430" vertical={false} opacity={0.6} />

            <XAxis
              dataKey="shortName"
              stroke="#52525b"
              fontSize={11}
              tickLine={false}
              axisLine={{ stroke: '#27272a' }}
              tick={{ fill: '#a1a1aa', fontFamily: 'IBM Plex Mono', fontWeight: 500 }}
            />
            <YAxis
              domain={domain}
              ticks={ticks}
              stroke="#52525b"
              fontSize={9}
              tickLine={false}
              axisLine={{ stroke: '#27272a' }}
              tickFormatter={tickFormatter}
              tick={{ fill: '#71717a', fontFamily: 'IBM Plex Mono' }}
            />
            <Tooltip
              cursor={{ fill: 'rgba(255, 255, 255, 0.03)' }}
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const data = payload[0].payload;
                  const isE2 = data.shortName === 'E2';
                  return (
                    <div className="rounded-sm border border-[#27272a] bg-[#09090b]/95 p-3 shadow-2xl backdrop-blur-md min-w-[210px]">
                      <div className="flex items-center justify-between gap-2 border-b border-[#1c2331] pb-1.5">
                        <span className="text-[10px] font-mono uppercase tracking-wider text-[#a1a1aa]">{data.modelType}</span>
                        <span className={`h-2 w-2 rounded-full ${isE2 ? 'bg-[#3b82f6]' : 'bg-[#94a3b8]'}`} />
                      </div>
                      <div className="mt-2 flex items-baseline justify-between font-mono">
                        <span className="text-xs text-[#71717a]">{data.name}:</span>
                        <span className="text-xs font-semibold tabular-nums" style={{ color: isE2 ? '#60a5fa' : '#fafafa' }}>
                          {Number(data.value).toFixed(digits)} {unit}
                        </span>
                      </div>
                      {isE2 && (
                        <div className="mt-2 pt-1.5 border-t border-[#1c2331]/80 flex items-center justify-between text-[10px] font-mono">
                          <span className="text-[#71717a]">Improvement:</span>
                          <span className={`font-semibold ${isImproved ? 'text-[#10b981]' : 'text-[#f87171]'}`}>
                            {delta > 0 ? `+${delta.toFixed(digits)}` : delta.toFixed(digits)} ({delta > 0 ? `+${percentChange}%` : `${percentChange}%`})
                          </span>
                        </div>
                      )}
                    </div>
                  );
                }
                return null;
              }}
            />
            <Bar
              dataKey="value"
              radius={[4, 4, 0, 0]}
              isAnimationActive={false}
            >
              <LabelList
                dataKey="value"
                position="top"
                content={(props: any) => {
                  const { x, y, width, value, index } = props;
                  if (x === undefined || y === undefined || width === undefined) return null;
                  const isE2 = index === 1;
                  const isHovered = (isE2 && hoveredBar === 'E2') || (!isE2 && hoveredBar === 'E1');
                  return (
                    <g>
                      <text
                        x={x + width / 2}
                        y={y - 8}
                        fill={isHovered ? (isE2 ? '#93c5fd' : '#ffffff') : (isE2 ? '#60a5fa' : '#a1a1aa')}
                        textAnchor="middle"
                        fontSize={10}
                        fontFamily="IBM Plex Mono"
                        fontWeight={isHovered ? 700 : 500}
                        className="transition-all duration-200"
                      >
                        {Number(value).toFixed(digits)}
                      </text>
                    </g>
                  );
                }}
              />
              {chartData.map((entry) => {
                const isHovered = hoveredBar === entry.shortName;
                const isOtherHovered = hoveredBar !== null && !isHovered;
                const gradId = entry.shortName === 'E1'
                  ? (isHovered ? `grad-e1-hover-${uniqueId}` : `grad-e1-${uniqueId}`)
                  : (isHovered ? `grad-e2-hover-${uniqueId}` : `grad-e2-${uniqueId}`);
                return (
                  <Cell
                    key={`cell-${entry.shortName}`}
                    fill={`url(#${gradId})`}
                    stroke={isHovered ? (entry.shortName === 'E2' ? '#93c5fd' : '#ffffff') : 'none'}
                    strokeWidth={isHovered ? 1 : 0}
                    opacity={isOtherHovered ? 0.45 : 1}
                    className="cursor-pointer transition-all duration-200"
                  />
                );
              })}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Numerical Footprint with Interactive Highlighting */}
      <div className="grid grid-cols-2 gap-2 border-t border-[#1c2331] pt-3 text-[11px] font-mono">
        <div
          onMouseEnter={() => setHoveredBar('E1')}
          onMouseLeave={() => setHoveredBar(null)}
          className={`cursor-pointer rounded-xs border p-2 transition-all duration-200 ${
            hoveredBar === 'E1'
              ? 'border-[#71717a] bg-[#1c1c20]'
              : 'border-transparent bg-[#141418] hover:border-[#27272a]'
          }`}
        >
          <div className="flex items-center gap-1.5 text-[#71717a]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#94a3b8]" />
            <span className="text-[11px] font-medium">E1 Optical</span>
          </div>
          <div className="mt-1 text-xs font-semibold tabular-nums text-[#fafafa]">
            {e1.toFixed(digits)}
          </div>
        </div>

        <div
          onMouseEnter={() => setHoveredBar('E2')}
          onMouseLeave={() => setHoveredBar(null)}
          className={`cursor-pointer rounded-xs border p-2 transition-all duration-200 ${
            hoveredBar === 'E2'
              ? 'border-[#3b82f6] bg-[#3b82f6]/10 shadow-[0_0_12px_rgba(59,130,246,0.15)]'
              : 'border-transparent bg-[#141418] hover:border-[#3b82f6]/30'
          }`}
        >
          <div className="flex items-center gap-1.5 text-[#60a5fa]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#3b82f6]" />
            <span className="text-[11px] font-medium">E2 Fusion</span>
          </div>
          <div className="mt-1 text-xs font-semibold tabular-nums text-[#60a5fa]">
            {e2.toFixed(digits)}
          </div>
        </div>
      </div>
    </div>
  );
};
