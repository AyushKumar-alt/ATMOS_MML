import React, { useEffect, useRef, useState } from 'react';

interface SplitCompareViewportProps {
  leftImage: string;
  rightImage: string;
  leftLabel: string;
  rightLabel: string;
  zoom: number;
  pan: { x: number; y: number };
  pixelated: boolean;
}

export const SplitCompareViewport: React.FC<SplitCompareViewportProps> = ({
  leftImage,
  rightImage,
  leftLabel,
  rightLabel,
  zoom,
  pan,
  pixelated,
}) => {
  const [position, setPosition] = useState(50);
  const [failed, setFailed] = useState(false);
  const sliderRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setFailed(false);
  }, [leftImage, rightImage]);

  const updatePosition = (clientX: number) => {
    const bounds = sliderRef.current?.parentElement?.getBoundingClientRect();
    if (!bounds || bounds.width <= 0) return;
    setPosition(Math.max(0, Math.min(100, ((clientX - bounds.left) / bounds.width) * 100)));
  };

  return (
    <div className="relative mx-auto aspect-square w-full max-w-[min(74vh,1100px)] overflow-hidden border border-[#27272a] bg-[#09090b]">
      {failed ? (
        <div className="absolute inset-0 flex items-center justify-center px-6 text-center text-xs text-[#ef4444]">
          Comparison imagery is unavailable for this ROI.
        </div>
      ) : (
        <>
          <div
            className="absolute inset-0"
            style={{ transform: `scale(${zoom}) translate(${pan.x / zoom}px, ${pan.y / zoom}px)`, transformOrigin: 'center' }}
          >
            <img
              src={rightImage}
              alt={rightLabel}
              className={`h-full w-full object-contain ${pixelated ? '[image-rendering:pixelated]' : ''}`}
              draggable={false}
              onError={() => setFailed(true)}
            />
          </div>
          <div
            className="absolute inset-0 overflow-hidden"
            style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}
          >
            <div
              className="absolute inset-0"
              style={{ transform: `scale(${zoom}) translate(${pan.x / zoom}px, ${pan.y / zoom}px)`, transformOrigin: 'center' }}
            >
              <img
                src={leftImage}
                alt={leftLabel}
                className={`h-full w-full object-contain ${pixelated ? '[image-rendering:pixelated]' : ''}`}
                draggable={false}
                onError={() => setFailed(true)}
              />
            </div>
          </div>

          <div className="pointer-events-none absolute inset-x-0 top-0 flex justify-between p-3">
            <span className="max-w-[45%] truncate bg-[#09090b]/85 px-2 py-1 text-[10px] text-[#fafafa]">{leftLabel}</span>
            <span className="max-w-[45%] truncate bg-[#09090b]/85 px-2 py-1 text-[10px] text-[#fafafa]">{rightLabel}</span>
          </div>
          <div
            ref={sliderRef}
            role="slider"
            aria-label="Comparison divider"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(position)}
            tabIndex={0}
            onPointerDown={(event) => {
              event.currentTarget.setPointerCapture(event.pointerId);
              updatePosition(event.clientX);
            }}
            onPointerMove={(event) => {
              if (event.buttons > 0) updatePosition(event.clientX);
            }}
            onKeyDown={(event) => {
              if (event.key === 'ArrowLeft') setPosition((value) => Math.max(0, value - (event.shiftKey ? 5 : 1)));
              if (event.key === 'ArrowRight') setPosition((value) => Math.min(100, value + (event.shiftKey ? 5 : 1)));
              if (event.key === 'Home') setPosition(0);
              if (event.key === 'End') setPosition(100);
            }}
            className="absolute inset-y-0 z-10 w-8 -translate-x-1/2 cursor-col-resize touch-none outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#3b82f6]"
            style={{ left: `${position}%` }}
          >
            <span className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-white" />
            <span className="absolute left-1/2 top-1/2 flex h-9 w-7 -translate-x-1/2 -translate-y-1/2 items-center justify-center border border-white bg-[#09090b] text-[10px] text-white">↔</span>
          </div>
          <div className="absolute bottom-3 right-3 z-20 flex gap-2">
            <button type="button" onClick={() => setPosition(50)} className="border border-[#3f3f46] bg-[#09090b]/90 px-2 py-1 text-[10px] text-[#d4d4d8] hover:text-white">
              Reset split
            </button>
          </div>
        </>
      )}
    </div>
  );
};
