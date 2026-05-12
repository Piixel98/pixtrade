"use client";

import React, { useEffect, useMemo, useRef } from "react";
import { createChart, type IChartApi, type UTCTimestamp } from "lightweight-charts";

const candles = Array.from({ length: 70 }, (_, index) => {
  const base = 1.1 + index * 0.0002;
  return {
    time: (1704153600 + index * 3600) as UTCTimestamp,
    open: base,
    high: base + 0.001,
    low: base - 0.0008,
    close: base + (index % 2 === 0 ? 0.0005 : -0.0002),
  };
});

export function CandlestickChart() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const data = useMemo(() => candles, []);

  useEffect(() => {
    if (!containerRef.current) {
      return;
    }
    const chart = createChart(containerRef.current, {
      height: 360,
      layout: { background: { color: "#101620" }, textColor: "#cbd5e1" },
      grid: { vertLines: { color: "#1f2a37" }, horzLines: { color: "#1f2a37" } },
      rightPriceScale: { borderColor: "#334155" },
      timeScale: { borderColor: "#334155" },
    });
    chartRef.current = chart;
    const series = chart.addCandlestickSeries({
      upColor: "#2dd4bf",
      downColor: "#fb7185",
      borderVisible: false,
      wickUpColor: "#2dd4bf",
      wickDownColor: "#fb7185",
    });
    series.setData(data);
    chart.timeScale().fitContent();

    const resize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    resize();
    window.addEventListener("resize", resize);
    return () => {
      window.removeEventListener("resize", resize);
      chart.remove();
    };
  }, [data]);

  return <div ref={containerRef} className="h-[360px] w-full" data-testid="candlestick-chart" />;
}
