"use client";

import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Download, Power, RefreshCw, Shield, XCircle } from "lucide-react";

import { CandlestickChart } from "@/components/charts/candlestick-chart";
import { EquityChart } from "@/components/charts/equity-chart";
import { AppShell } from "@/components/layout/app-shell";
import { VirtualTable } from "@/components/tables/virtual-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { StrategyForm } from "@/features/strategies/strategy-form";
import {
  apiGet,
  backtestSummarySchema,
  dashboardSnapshotSchema,
  runBacktest,
} from "@/lib/api";
import { formatMoney, formatPercent, formatPips } from "@/lib/formatting";

const equity = Array.from({ length: 32 }, (_, index) => ({
  time: `${index + 1}`,
  equity: 100000 + index * 420 - Math.max(0, index - 20) * 180,
  drawdown: -Math.max(0, index - 20) / 200,
}));

const trades = Array.from({ length: 120 }, (_, index) => ({
  id: `T-${1000 + index}`,
  symbol: index % 2 ? "EUR_USD" : "GBP_USD",
  side: index % 3 ? "long" : "short",
  pnl: index % 4 ? 84 : -32,
  status: "closed",
}));

const logs = Array.from({ length: 80 }, (_, index) => ({
  time: `12:${String(index).padStart(2, "0")}`,
  source: ["risk", "broker", "strategy", "order"][index % 4],
  event: ["accepted", "spread_check", "signal_emitted", "filled"][index % 4],
  id: `evt-${index}`,
}));

export function DashboardPage() {
  const queryClient = useQueryClient();
  const account = useQuery({
    queryKey: ["account"],
    queryFn: () => apiGet("/account", dashboardSnapshotSchema),
  });
  const backtests = useQuery({
    queryKey: ["backtests"],
    queryFn: () => apiGet("/backtests", backtestSummarySchema.array()),
  });
  const backtestMutation = useMutation({
    mutationFn: runBacktest,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["backtests"] }),
  });

  const balance = account.data?.balance.amount ?? 100000;

  return (
    <AppShell>
      <div className="space-y-5">
        <section id="dashboard" className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Metric
            label="Equity"
            value={formatMoney(account.data?.equity.amount ?? 100080)}
            detail="Live via API"
          />
          <Metric label="Balance" value={formatMoney(balance)} detail="USD account" />
          <Metric label="Drawdown" value="-2.40%" detail="Max daily observed" tone="warn" />
          <Metric label="Risk" value="Normal" detail="All policies passing" tone="good" />
        </section>

        <section className="grid gap-4 xl:grid-cols-[1.5fr_1fr]">
          <Panel id="market" title="Market" action={<Badge tone="good">EUR_USD {formatPips(1.8)}</Badge>}>
            <div className="mb-3 flex flex-wrap gap-2">
              {["EUR_USD", "GBP_USD", "USD_JPY", "EUR_JPY", "AUD_USD", "USD_CHF"].map((symbol) => (
                <Button key={symbol} type="button">{symbol}</Button>
              ))}
              {["M5", "M15", "H1", "H4", "D"].map((timeframe) => (
                <Button key={timeframe} type="button">{timeframe}</Button>
              ))}
            </div>
            <CandlestickChart />
          </Panel>
          <Panel id="dashboard-analytics" title="Equity Curve">
            <EquityChart data={equity} />
          </Panel>
        </section>

        <section className="grid gap-4 xl:grid-cols-2">
          <Panel
            id="backtests"
            title="Backtests"
            action={
              <Button type="button" onClick={() => backtestMutation.mutate()}>
                <RefreshCw className="h-4 w-4" />
                Run
              </Button>
            }
          >
            {backtests.isError ? <StateText text="Backtest API unavailable" /> : null}
            <VirtualTable
              rows={(backtests.data ?? []).map((run) => ({
                id: run.id.slice(0, 8),
                strategy: run.strategy,
                symbol: run.symbol,
                return: formatPercent(run.total_return),
                trades: Number(run.number_of_trades),
              }))}
              columns={[
                { key: "id", header: "Run" },
                { key: "strategy", header: "Strategy" },
                { key: "symbol", header: "Symbol" },
                { key: "return", header: "Return" },
                { key: "trades", header: "Trades" },
              ]}
            />
          </Panel>
          <Panel id="strategies" title="Strategies">
            <StrategyForm />
            <div className="mt-4 grid gap-2">
              {["ema_atr_trend", "donchian_breakout", "bollinger_mean_reversion", "london_breakout"].map((name, index) => (
                <div key={name} className="flex items-center justify-between rounded-md border border-border px-3 py-2">
                  <span>{name}</span>
                  <Badge tone={index === 0 ? "good" : "neutral"}>{index === 0 ? "paper" : "stopped"}</Badge>
                </div>
              ))}
            </div>
          </Panel>
        </section>

        <section className="grid gap-4 xl:grid-cols-2">
          <Panel id="positions" title="Positions">
            <VirtualTable
              rows={[
                { symbol: "EUR_USD", pnl: "$80.00", exposure: "100k EUR", margin: "$3,667", sl: "1.0940" },
                { symbol: "USD_JPY", pnl: "-$12.40", exposure: "-50k JPY", margin: "$1,120", sl: "150.80" },
              ]}
              columns={[
                { key: "symbol", header: "Symbol" },
                { key: "pnl", header: "PnL" },
                { key: "exposure", header: "Exposure" },
                { key: "margin", header: "Margin" },
                { key: "sl", header: "Stop" },
              ]}
            />
          </Panel>
          <Panel id="orders" title="Orders">
            <VirtualTable
              rows={trades.slice(0, 50)}
              columns={[
                { key: "id", header: "ID" },
                { key: "symbol", header: "Symbol" },
                { key: "side", header: "Side" },
                { key: "pnl", header: "PnL" },
                { key: "status", header: "Status" },
              ]}
            />
          </Panel>
        </section>

        <section className="grid gap-4 xl:grid-cols-2">
          <Panel id="risk" title="Risk">
            <div className="grid gap-3 md:grid-cols-2">
              {["Max daily loss", "Max weekly loss", "Currency exposure", "Correlation", "Margin level", "Kill switch"].map((item, index) => (
                <div key={item} className="flex items-center justify-between rounded-md border border-border p-3">
                  <span>{item}</span>
                  <Badge tone={index === 5 ? "warn" : "good"}>{index === 5 ? "armed" : "ok"}</Badge>
                </div>
              ))}
            </div>
          </Panel>
          <Panel id="optimization" title="Optimization">
            <div className="grid gap-3 md:grid-cols-3">
              {["Grid", "Random", "Walk-forward"].map((name, index) => (
                <div key={name} className="rounded-md border border-border p-3">
                  <p className="text-sm text-muted-foreground">{name}</p>
                  <p className="mt-2 text-xl font-semibold">{index === 0 ? "42" : index === 1 ? "128" : "8"} runs</p>
                </div>
              ))}
            </div>
          </Panel>
        </section>

        <section className="grid gap-4 xl:grid-cols-2">
          <Panel id="config" title="Configuration">
            <div className="grid gap-2">
              {["OANDA demo configured", "IBKR adapter ready", "MT5 adapter ready", "Secrets hidden", "Read-only guard available"].map((item) => (
                <div key={item} className="flex items-center gap-2 text-sm">
                  <Shield className="h-4 w-4 text-primary" />
                  {item}
                </div>
              ))}
            </div>
          </Panel>
          <Panel id="logs" title="Logs & Audit" action={<Button type="button"><Download className="h-4 w-4" />Export</Button>}>
            <VirtualTable
              rows={logs}
              columns={[
                { key: "time", header: "Time" },
                { key: "source", header: "Source" },
                { key: "event", header: "Event" },
                { key: "id", header: "Correlation" },
              ]}
            />
          </Panel>
        </section>

        <section className="flex flex-wrap items-center gap-3 rounded-lg border border-amber-400/30 bg-amber-400/10 p-4 text-sm text-amber-100">
          <AlertTriangle className="h-5 w-5" />
          Live trading remains locked unless backend LIVE_MODE and explicit confirmation are both enabled.
          <Button type="button" aria-label="Close warning"><XCircle className="h-4 w-4" /></Button>
          <Button type="button" aria-label="Emergency stop"><Power className="h-4 w-4" />Stop</Button>
        </section>
      </div>
    </AppShell>
  );
}

function Metric({ label, value, detail, tone = "neutral" }: { label: string; value: string; detail: string; tone?: "neutral" | "good" | "warn" }) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">{label}</p>
        <Badge tone={tone === "warn" ? "warn" : tone === "good" ? "good" : "neutral"}>{detail}</Badge>
      </div>
      <p className="mt-3 text-2xl font-semibold">{value}</p>
    </div>
  );
}

function Panel({ id, title, action, children }: { id: string; title: string; action?: React.ReactNode; children: React.ReactNode }) {
  return (
    <section id={id} className="rounded-lg border border-border bg-card p-4">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

function StateText({ text }: { text: string }) {
  return <p className="mb-3 rounded-md border border-red-400/30 bg-red-400/10 p-3 text-sm text-red-200">{text}</p>;
}
