import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createChart, ColorType, IChartApi, ISeriesApi, CandlestickData, CandlestickSeries, UTCTimestamp } from 'lightweight-charts';
import { useStore } from '../store/useStore';
import { fetchKlines } from '../services/api';

export const Chart: React.FC = () => {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candlestickSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  const {
    selectedAsset,
    interval,
    klineData,
    isKlineLoading,
    setKlineCacheEntry,
    setKlineData,
    setKlineLoading,
  } = useStore();

  // Initialize Chart
  useEffect(() => {
    if (!chartContainerRef.current) return;

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: '#0f172a' }, // slate-900
        textColor: '#cbd5e1', // slate-300
      },
      grid: {
        vertLines: { color: '#1e293b' }, // slate-800
        horzLines: { color: '#1e293b' },
      },
      width: chartContainerRef.current.clientWidth,
      height: chartContainerRef.current.clientHeight,
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
      },
    });

    const series = chart.addSeries(CandlestickSeries, {
      upColor: '#22c55e', // green-500
      downColor: '#ef4444', // red-500
      borderVisible: false,
      wickUpColor: '#22c55e',
      wickDownColor: '#ef4444',
    });

    chartRef.current = chart;
    candlestickSeriesRef.current = series;

    const ro = new ResizeObserver(() => {
      if (!chartContainerRef.current || !chartRef.current) return;
      chartRef.current.applyOptions({
        width: chartContainerRef.current.clientWidth,
        height: chartContainerRef.current.clientHeight,
      });
    });
    ro.observe(chartContainerRef.current);

    return () => {
      ro.disconnect();
      chart.remove();
    };
  }, []);

  // Fetch Data
  useEffect(() => {
    const key = `${selectedAsset.type}:${selectedAsset.name}:${interval}`;
    const cached = useStore.getState().klineCache[key];
    if (cached && cached.length > 0) {
      setKlineData(cached);
    } else {
      setKlineData([]);
    }

    const ctrl = new AbortController();
    const fetchData = async () => {
      if (!selectedAsset) return;
      
      setKlineLoading(true);
      setError(null);
      try {
        const data = await fetchKlines(selectedAsset.type, selectedAsset.name, interval, { signal: ctrl.signal });
        setKlineCacheEntry(key, data.klines);
        setKlineData(data.klines);
      } catch (err) {
        if (ctrl.signal.aborted) return;
        const msg = err instanceof Error ? err.message : 'K线获取失败';
        setError(msg);
        setKlineData([]);
      } finally {
        if (!ctrl.signal.aborted) setKlineLoading(false);
      }
    };

    fetchData();
    return () => ctrl.abort();
  }, [selectedAsset, interval, setKlineCacheEntry, setKlineData, setKlineLoading]);

  const uniqueData = useMemo(() => {
    if (klineData.length === 0) return [] as CandlestickData[];
    const chartData: CandlestickData[] = klineData
      .map((k) => ({
        time: (k.ts / 1000) as UTCTimestamp,
        open: k.open,
        high: k.high,
        low: k.low,
        close: k.close,
      }))
      .sort((a, b) => (a.time as number) - (b.time as number));
    return chartData.filter((v, i, a) => i === 0 || v.time !== a[i - 1].time);
  }, [klineData]);

  // Update Chart Data
  const lastKeyRef = useRef<string>('');
  useEffect(() => {
    if (candlestickSeriesRef.current) {
      if (uniqueData.length > 0) {
        candlestickSeriesRef.current.setData(uniqueData);
        const key = `${selectedAsset.type}:${selectedAsset.name}:${interval}`;
        if (key !== lastKeyRef.current) {
          lastKeyRef.current = key;
          chartRef.current?.timeScale().fitContent();
        }
      } else {
        candlestickSeriesRef.current.setData([]);
      }
    }
  }, [interval, selectedAsset, uniqueData]);

  return (
    <div className="relative w-full h-full">
      <div ref={chartContainerRef} className="w-full h-full" />
      {isKlineLoading && !error && (
        <div className="absolute top-3 right-3 z-10 text-xs text-slate-300 bg-slate-900/70 border border-slate-800 rounded-full px-3 py-1.5 backdrop-blur">
          加载中…
        </div>
      )}
      {error && (
        <div className="absolute inset-0 flex items-center justify-center bg-slate-950/50 text-slate-200 text-sm px-4 text-center">
          <div className="max-w-[520px]">
            <div className="font-semibold">K 线加载失败</div>
            <div className="mt-2 text-slate-300 break-words">{error}</div>
            <div className="mt-3 text-xs text-slate-400">
              建议先切换到 A 股（如 600519）验证数据链路，再尝试加密货币。
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
