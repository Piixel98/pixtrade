import { create } from "zustand";

type TradingMode = "demo" | "paper" | "live";

type TradingState = {
  mode: TradingMode;
  symbol: string;
  timeframe: string;
  killSwitch: boolean;
  setSymbol: (symbol: string) => void;
  setTimeframe: (timeframe: string) => void;
  setMode: (mode: TradingMode) => void;
  setKillSwitch: (enabled: boolean) => void;
};

export const useTradingStore = create<TradingState>((set) => ({
  mode: "paper",
  symbol: "EUR_USD",
  timeframe: "M15",
  killSwitch: false,
  setSymbol: (symbol) => set({ symbol }),
  setTimeframe: (timeframe) => set({ timeframe }),
  setMode: (mode) => set({ mode }),
  setKillSwitch: (killSwitch) => set({ killSwitch }),
}));

