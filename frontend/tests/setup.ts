import "@testing-library/jest-dom/vitest";
import React from "react";
import { vi } from "vitest";

class ResizeObserverMock {
  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
}

vi.stubGlobal("ResizeObserver", ResizeObserverMock);

vi.mock("lightweight-charts", () => ({
  createChart: () => ({
    addCandlestickSeries: () => ({ setData: vi.fn() }),
    applyOptions: vi.fn(),
    timeScale: () => ({ fitContent: vi.fn() }),
    remove: vi.fn(),
  }),
}));

vi.mock("recharts", () => ({
  Area: () => null,
  AreaChart: () => React.createElement("div", null),
  Bar: () => null,
  BarChart: ({ children }: { children: React.ReactNode }) =>
    React.createElement("div", null, children),
  CartesianGrid: () => null,
  Cell: () => null,
  ComposedChart: ({ children }: { children: React.ReactNode }) =>
    React.createElement("div", null, children),
  Line: () => null,
  LineChart: ({ children }: { children: React.ReactNode }) =>
    React.createElement("div", null, children),
  Pie: ({ children }: { children: React.ReactNode }) =>
    React.createElement("div", null, children),
  PieChart: ({ children }: { children: React.ReactNode }) =>
    React.createElement("div", null, children),
  RadialBar: () => null,
  RadialBarChart: ({ children }: { children: React.ReactNode }) =>
    React.createElement("div", null, children),
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) =>
    React.createElement("div", null, children),
  Tooltip: () => null,
  XAxis: () => null,
  YAxis: () => null,
}));
