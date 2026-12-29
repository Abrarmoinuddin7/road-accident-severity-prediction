import { lazy, Suspense } from 'react';
import type { Data, Layout } from 'plotly.js';
import { useTheme } from '../context/ThemeContext';
import { LoadingState } from './States';

const LazyPlot = lazy(() => import('react-plotly.js'));

export function PlotlyChart({
  data,
  layout,
  height = 320,
}: {
  data: Data[];
  layout?: Partial<Layout>;
  height?: number;
}) {
  const { theme } = useTheme();
  const isDark = theme === 'dark';

  const { xaxis, yaxis, ...restLayout } = layout ?? {};

  const mergedLayout: Partial<Layout> = {
    autosize: true,
    height,
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: {
      color: isDark ? '#e2e8f0' : '#17202a',
      family: 'Inter, system-ui, sans-serif',
      size: 12,
    },
    margin: { t: 40, r: 20, b: 48, l: 50 },
    ...restLayout,
    xaxis: {
      gridcolor: isDark ? '#334155' : '#e2e8f0',
      zerolinecolor: isDark ? '#475569' : '#cbd5e1',
      ...(xaxis ?? {}),
    },
    yaxis: {
      gridcolor: isDark ? '#334155' : '#e2e8f0',
      zerolinecolor: isDark ? '#475569' : '#cbd5e1',
      ...(yaxis ?? {}),
    },
  };

  return (
    <div style={{ width: '100%', minHeight: height }}>
      <Suspense fallback={<LoadingState message="Loading interactive chart…" />}>
        <LazyPlot
          data={data}
          layout={mergedLayout}
          config={{ responsive: true, displayModeBar: false }}
          style={{ width: '100%', height: '100%' }}
          useResizeHandler
        />
      </Suspense>
    </div>
  );
}
