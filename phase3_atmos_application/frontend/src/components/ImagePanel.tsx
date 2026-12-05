import React, { useRef, useState, useCallback, useEffect } from 'react';
import { Maximize2 } from 'lucide-react';

interface ImagePanelProps {
  id?: string;
  className?: string;
  title: string;
  badge?: string;
  badgeColor?: 'cyan' | 'emerald' | 'amber' | 'rose' | 'slate';
  subtitle?: string;
  imageUrl: string;
  pixelated?: boolean;
  zoom: number;
  pan: { x: number; y: number };
  isSyncZoom: boolean;
  onPanChange?: (newPan: { x: number; y: number }) => void;
  onExpand?: (imageUrl: string, title: string) => void;
}

export const ImagePanel: React.FC<ImagePanelProps> = ({
  className,
  title,
  badge,
  badgeColor = 'slate',
  subtitle,
  imageUrl,
  pixelated = false,
  zoom,
  pan,
  isSyncZoom,
  onPanChange,
  onExpand,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [localPan, setLocalPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState<boolean>(false);
  const [imageFailed, setImageFailed] = useState<boolean>(false);
  const [imageLoading, setImageLoading] = useState<boolean>(true);
  const dragStart = useRef<{ x: number; y: number }>({ x: 0, y: 0 });

  const activePan = isSyncZoom ? pan : localPan;

  useEffect(() => {
    setImageFailed(false);
    setImageLoading(true);
  }, [imageUrl]);

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (zoom <= 1) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    setIsDragging(true);
    dragStart.current = { x: e.clientX - activePan.x, y: e.clientY - activePan.y };
  };

  const handlePointerMove = useCallback(
    (e: PointerEvent) => {
      if (!isDragging) return;
      const newX = e.clientX - dragStart.current.x;
      const newY = e.clientY - dragStart.current.y;
      if (isSyncZoom && onPanChange) {
        onPanChange({ x: newX, y: newY });
      } else {
        setLocalPan({ x: newX, y: newY });
      }
    },
    [isDragging, isSyncZoom, onPanChange]
  );

  const handlePointerUp = useCallback(() => {
    setIsDragging(false);
  }, []);

  useEffect(() => {
    if (isDragging) {
      window.addEventListener('pointermove', handlePointerMove);
      window.addEventListener('pointerup', handlePointerUp);
    }
    return () => {
      window.removeEventListener('pointermove', handlePointerMove);
      window.removeEventListener('pointerup', handlePointerUp);
    };
  }, [isDragging, handlePointerMove, handlePointerUp]);

  const badgeStyle = {
    cyan: 'bg-[#18181b] text-[#a1a1aa] border-[#27272a]',
    emerald: 'bg-[#18181b] text-[#a1a1aa] border-[#27272a]',
    amber: 'bg-[#18181b] text-[#a1a1aa] border-[#27272a]',
    rose: 'bg-[#18181b] text-[#a1a1aa] border-[#27272a]',
    slate: 'bg-[#18181b] text-[#a1a1aa] border-[#27272a]',
  }[badgeColor];

  return (
    <div className={`flex min-w-0 flex-col overflow-hidden border border-[#27272a] bg-[#111114] transition-colors hover:border-[#3f3f46] ${className ?? ''}`}>
      {/* Panel Header */}
      <div className="flex items-center justify-between border-b border-[#27272a] bg-[#111114] px-3 py-2.5">
        <div className="min-w-0 pr-2">
          <div className="flex items-center space-x-1.5">
            <span className="truncate text-xs font-medium text-[#d4d4d8]">{title}</span>
            {badge && (
              <span className={`flex-shrink-0 border px-1.5 py-0.5 font-mono text-[9px] ${badgeStyle}`}>
                {badge}
              </span>
            )}
          </div>
          {subtitle && <p className="truncate font-mono text-[10px] text-[#71717a]">{subtitle}</p>}
        </div>

        {onExpand && (
          <button
            onClick={() => onExpand(imageUrl, title)}
            className="flex-shrink-0 p-1 text-[#71717a] transition hover:bg-[#18181b] hover:text-[#fafafa]"
            title="Expand single panel"
          >
            <Maximize2 className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      {/* Image Canvas */}
      <div
        ref={containerRef}
        onPointerDown={handlePointerDown}
        className={`relative aspect-square w-full bg-black overflow-hidden flex items-center justify-center select-none ${
          zoom > 1 ? 'cursor-grab active:cursor-grabbing touch-none' : 'cursor-default'
        }`}
      >
        <div
          className="w-full h-full flex items-center justify-center"
          style={{
            transform: `scale(${zoom}) translate(${activePan.x / zoom}px, ${activePan.y / zoom}px)`,
            transformOrigin: 'center center',
            transition: isDragging ? 'none' : 'transform 0.1s ease-out',
          }}
        >
          {imageFailed ? (
            <div className="px-4 text-center text-xs font-mono text-rose-300">
              Image unavailable for this panel.
            </div>
          ) : (
            <>
              {imageLoading && <div className="absolute h-5 w-5 animate-spin rounded-full border border-[#52525b] border-t-[#d4d4d8]" />}
              <img
                src={imageUrl}
                alt={title}
                className={`h-full w-full object-contain pointer-events-none ${pixelated ? '[image-rendering:pixelated]' : ''}`}
                draggable={false}
                loading="lazy"
                onLoad={() => setImageLoading(false)}
                onError={() => {
                  setImageLoading(false);
                  setImageFailed(true);
                }}
              />
            </>
          )}
        </div>

        {/* Coordinates / Zoom Indicator */}
        <div className="pointer-events-none absolute bottom-1.5 right-1.5 bg-[#09090b]/85 px-1.5 py-0.5 font-mono text-[9px] text-[#a1a1aa]">
          {zoom.toFixed(1)}x
        </div>
      </div>
    </div>
  );
};
