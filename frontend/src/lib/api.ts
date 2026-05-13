import { z } from "zod";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export const backtestSummarySchema = z.object({
  id: z.string(),
  strategy: z.string(),
  symbol: z.string(),
  total_return: z.union([z.string(), z.number()]),
  number_of_trades: z.union([z.string(), z.number()]),
});

export type BacktestSummary = z.infer<typeof backtestSummarySchema>;

export async function apiGet<T>(path: string, schema: z.ZodType<T>): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`API ${path} failed with ${response.status}`);
  }
  return schema.parse(await response.json());
}

export async function runBacktest() {
  const response = await fetch(`${API_BASE_URL}/backtests`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ strategy: "baseline_buy_hold", symbol: "EUR_USD", timeframe: "M1" }),
  });
  if (!response.ok) {
    throw new Error("Backtest failed");
  }
  return response.json();
}

export async function login(username: string, password: string) {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) {
    throw new Error("Login failed");
  }
  return z
    .object({
      access_token: z.string(),
      refresh_token: z.string(),
      roles: z.string().array(),
      permissions: z.string().array(),
    })
    .parse(await response.json());
}

export const dashboardSnapshotSchema = z.object({
  equity: z.object({ amount: z.string().or(z.number()), currency: z.object({ code: z.string() }) }),
  balance: z.object({ amount: z.string().or(z.number()), currency: z.object({ code: z.string() }) }),
  margin_used: z.object({ amount: z.string().or(z.number()) }),
  margin_available: z.object({ amount: z.string().or(z.number()) }),
  open_trade_count: z.number(),
});

export type DashboardSnapshot = z.infer<typeof dashboardSnapshotSchema>;
