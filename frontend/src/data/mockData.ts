export type Pair = "EUR_USD" | "GBP_USD" | "USD_JPY" | "EUR_JPY" | "AUD_USD" | "USD_CHF";
export type Timeframe = "M5" | "M15" | "H1" | "H4" | "D";
export type Side = "BUY" | "SELL";

export type Candle = {
  index: number;
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  bodyLow: number;
  bodyHigh: number;
  wick: [number, number];
  direction: "up" | "down";
};

export type Position = {
  ticket: string;
  pair: Pair;
  type: Side;
  lots: number;
  openPrice: number;
  current: number;
  pnl: number;
  duration: string;
  sl: number;
  tp: number;
  spark: number[];
};

export const pairs: Pair[] = ["EUR_USD", "GBP_USD", "USD_JPY", "EUR_JPY", "AUD_USD", "USD_CHF"];
export const timeframes: Timeframe[] = ["M5", "M15", "H1", "H4", "D"];

const round = (value: number, digits = 5) => Number(value.toFixed(digits));

export const candles: Candle[] = Array.from({ length: 72 }, (_, index) => {
  const trend = index * 0.00014;
  const wave = Math.sin(index / 4) * 0.00055;
  const open = 1.1002 + trend + wave;
  const close = open + (index % 5 === 0 ? -0.00022 : 0.00018 + Math.cos(index / 6) * 0.00008);
  const high = Math.max(open, close) + 0.00032 + (index % 3) * 0.00003;
  const low = Math.min(open, close) - 0.00028 - (index % 4) * 0.00002;
  return {
    index: index + 1,
    time: `${String(8 + Math.floor(index / 6)).padStart(2, "0")}:${String((index % 6) * 10).padStart(2, "0")}`,
    open: round(open),
    high: round(high),
    low: round(low),
    close: round(close),
    bodyLow: round(Math.min(open, close)),
    bodyHigh: round(Math.max(open, close)),
    wick: [round(low), round(high)],
    direction: close >= open ? "up" : "down",
  };
});

export const equityCurve = Array.from({ length: 32 }, (_, index) => ({
  trade: index + 1,
  equity: Math.round(90000 + index * 790 + Math.sin(index / 2) * 900 + Math.max(0, index - 18) * 110),
  drawdown: -Math.max(0, Math.sin(index / 3) * 2.4 + (index > 22 ? 1.2 : 0)),
}));

export const positions: Position[] = [
  { ticket: "PX-10241", pair: "EUR_USD", type: "BUY", lots: 1.2, openPrice: 1.1042, current: 1.1108, pnl: 792, duration: "3h 24m", sl: 1.098, tp: 1.116, spark: [4, 7, 6, 9, 12, 14, 18] },
  { ticket: "PX-10242", pair: "GBP_USD", type: "SELL", lots: 0.8, openPrice: 1.274, current: 1.2691, pnl: 392, duration: "1h 52m", sl: 1.281, tp: 1.263, spark: [12, 10, 8, 7, 5, 4, 3] },
  { ticket: "PX-10243", pair: "USD_JPY", type: "BUY", lots: 0.6, openPrice: 151.22, current: 151.41, pnl: 114, duration: "48m", sl: 150.7, tp: 152.1, spark: [2, 4, 3, 6, 8, 7, 11] },
];

export const closedPositions = Array.from({ length: 14 }, (_, index) => ({
  ticket: `PX-10${180 + index}`,
  pair: pairs[index % pairs.length],
  type: index % 2 === 0 ? "BUY" : "SELL",
  lots: [0.4, 0.8, 1.1, 1.5][index % 4],
  pnl: Math.round((index % 3 === 0 ? -1 : 1) * (120 + index * 37)),
  closed: `2026-05-${String(1 + index).padStart(2, "0")}`,
}));

export const brokerConnections = [
  { name: "Broker A", status: "Connected", latency: 18 },
  { name: "Broker B", status: "Connected", latency: 27 },
  { name: "Broker C", status: "Standby", latency: 46 },
];

export const activityBars = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day, index) => ({
  day,
  trades: [18, 24, 16, 31, 28, 6, 4][index],
}));

export const recentActivity = [
  { time: "14:32", pair: "EUR_USD", action: "BUY", pnl: 318 },
  { time: "13:58", pair: "USD_JPY", action: "BUY", pnl: 92 },
  { time: "12:41", pair: "GBP_USD", action: "SELL", pnl: 214 },
  { time: "11:07", pair: "AUD_USD", action: "SELL", pnl: -86 },
  { time: "09:44", pair: "EUR_JPY", action: "BUY", pnl: 141 },
];

export const tickers = pairs.map((pair, index) => ({
  pair,
  bid: round([1.1108, 1.2691, 151.41, 168.22, 0.6648, 0.8834][index], pair.includes("JPY") ? 3 : 5),
  ask: round([1.111, 1.2693, 151.43, 168.25, 0.665, 0.8836][index], pair.includes("JPY") ? 3 : 5),
  spread: [1.8, 2.1, 1.6, 2.4, 1.5, 1.9][index],
}));

export const depthRows = Array.from({ length: 10 }, (_, index) => ({
  level: index + 1,
  bid: round(1.1108 - index * 0.00008),
  bidSize: 1200 - index * 74,
  ask: round(1.111 + index * 0.00008),
  askSize: 980 + index * 63,
}));

export const backtests = Array.from({ length: 9 }, (_, index) => ({
  id: `BT-${2400 + index}`,
  strategy: ["EMA ATR Trend", "London Breakout", "Donchian Breakout"][index % 3],
  pair: pairs[index % pairs.length],
  period: "2024-2026",
  trades: 140 + index * 17,
  win: 58 + index,
  pnl: Math.round(9400 + index * 1530),
  sharpe: Number((1.12 + index * 0.09).toFixed(2)),
  status: index % 4 === 0 ? "Running" : "Complete",
}));

export const monthlyReturns = Array.from({ length: 12 }, (_, index) => ({
  month: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][index],
  value: Math.round((Math.sin(index / 1.7) + 1.2) * 2800 - (index % 5 === 0 ? 1200 : 0)),
}));

export const strategies = Array.from({ length: 8 }, (_, index) => ({
  name: ["EMA ATR Trend", "London Breakout", "Bollinger Mean", "Carry Trend", "Vol Breakout", "Ensemble FX", "Donchian H1", "Session Fade"][index],
  pair: pairs[index % pairs.length],
  timeframe: timeframes[index % timeframes.length],
  status: ["Active", "Paused", "Testing"][index % 3],
  winRate: 54 + index * 3,
  pnl: [2, 3, 4, 5, 4, 7, 8].map((value) => value + index),
  enabled: index % 3 !== 1,
}));

export const orders = Array.from({ length: 8 }, (_, index) => ({
  ticket: `ORD-${8800 + index}`,
  pair: pairs[index % pairs.length],
  type: ["Buy Limit", "Sell Stop", "Buy Stop"][index % 3],
  lots: [0.5, 1, 1.5][index % 3],
  price: round(1.101 + index * 0.0012, index % 3 === 2 ? 3 : 5),
  sl: round(1.096 + index * 0.001, 5),
  tp: round(1.116 + index * 0.001, 5),
  expiry: "GTC",
}));

export const riskRules = [
  { name: "Daily Loss Limit", current: 1240, limit: 5000, status: "Healthy" },
  { name: "Max Drawdown", current: 2.4, limit: 8, status: "Watch" },
  { name: "Max Positions", current: 3, limit: 8, status: "Healthy" },
  { name: "Leverage Cap", current: 11, limit: 30, status: "Healthy" },
];

export const drawdown = Array.from({ length: 32 }, (_, index) => ({
  trade: index + 1,
  drawdown: -Math.abs(Math.sin(index / 3) * 3.2 + (index % 8 === 0 ? 1 : 0)),
}));

export const optimizationGrid = Array.from({ length: 36 }, (_, index) => ({
  fast: 5 + (index % 6) * 5,
  slow: 25 + Math.floor(index / 6) * 10,
  sharpe: Number((0.8 + Math.sin(index / 4) * 0.4 + index / 60).toFixed(2)),
}));

export const auditRows = Array.from({ length: 38 }, (_, index) => ({
  timestamp: `2026-05-${String(1 + (index % 13)).padStart(2, "0")} ${String(8 + (index % 10)).padStart(2, "0")}:15`,
  user: ["admin", "trader", "risk.manager"][index % 3],
  action: ["LOGIN", "ORDER_CREATE", "RISK_UPDATE", "BACKTEST_RUN"][index % 4],
  entity: ["Auth", "Order", "RiskPolicy", "Backtest"][index % 4],
  details: `correlation_id=px-${5000 + index}`,
  ip: `10.0.0.${20 + index}`,
}));

export const reportCalendar = Array.from({ length: 35 }, (_, index) => ({
  day: index + 1,
  pnl: Math.round((Math.sin(index / 3) + 0.6) * 900),
}));

export const hourlyDistribution = Array.from({ length: 24 }, (_, hour) => ({
  hour: `${hour}:00`,
  trades: Math.round(4 + Math.sin(hour / 3) * 3 + (hour > 7 && hour < 17 ? 8 : 1)),
}));
