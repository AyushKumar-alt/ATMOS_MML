import React from 'react';
import { SplitCompareViewport } from './lab/SplitCompareViewport';

interface SwipeCompareProps {
  leftImage: string;
  rightImage: string;
  leftLabel: string;
  rightLabel: string;
  zoom: number;
  pan: { x: number; y: number };
}

export const SwipeCompare: React.FC<SwipeCompareProps> = (props) => (
  <SplitCompareViewport {...props} pixelated={false} />
);
