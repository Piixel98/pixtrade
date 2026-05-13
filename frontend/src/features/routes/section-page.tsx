"use client";

import React from "react";
import {
  Activity,
  Bell,
  BookOpenCheck,
  BriefcaseBusiness,
  CandlestickChart,
  FileClock,
  FlaskConical,
  Gauge,
  Landmark,
  LineChart,
  ListOrdered,
  LockKeyhole,
  Network,
  RadioTower,
  ScrollText,
  Settings,
  ShieldAlert,
  SlidersHorizontal,
  Users,
  WalletCards,
} from "lucide-react";

import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const pages = {
  dashboard: ["Dashboard", Gauge, "Configurable widgets, account equity, risk and system status"],
  market: ["Market", CandlestickChart, "Forex quotes, spreads, sessions and market data health"],
  charts: ["Charts", LineChart, "Candles, indicators, multi-timeframe context and execution marks"],
  watchlist: ["Watchlist", Activity, "Tracked symbols, favorite pairs and spread alerts"],
  strategies: ["Strategies", SlidersHorizontal, "Strategy templates, parameters and lifecycle state"],
  backtests: ["Backtests", FileClock, "Historical test runs, metrics, costs and replayable results"],
  lab: ["Lab", FlaskConical, "Isolated simulation controls with candle stepping and replay state"],
  optimization: ["Optimization", Network, "Grid, random and walk-forward optimization runs"],
  paper: ["Paper", BookOpenCheck, "Paper trading controls separated from live execution"],
  live: ["Live", RadioTower, "Guarded live controls with explicit confirmation requirements"],
  positions: ["Positions", Landmark, "Open exposure, stops, margin and unrealized PnL"],
  orders: ["Orders", ListOrdered, "Order ticket, open orders, cancellation and idempotency state"],
  trades: ["Trades", ScrollText, "Closed trades, costs, realized PnL and audit references"],
  portfolio: ["Portfolio", BriefcaseBusiness, "Currency exposure, balance history and allocation"],
  risk: ["Risk", ShieldAlert, "Policies, kill switch state, drawdown and margin protection"],
  brokers: ["Brokers", WalletCards, "Paper, OANDA, IBKR and MT5 adapter status"],
  "market-data": ["Market Data", CandlestickChart, "CSV, Parquet, broker and database providers"],
  alerts: ["Alerts", Bell, "Risk, broker, strategy and system notifications"],
  reports: ["Reports", ScrollText, "Exports for backtests, paper trading and live reconciliation"],
  audit: ["Audit", LockKeyhole, "Security, auth, trading and configuration audit trail"],
  "system-health": ["System Health", Activity, "API, DB, Redis, workers and websocket readiness"],
  users: ["Users", Users, "User administration and account lock state"],
  roles: ["Roles", LockKeyhole, "RBAC roles, permissions and route visibility"],
  settings: ["Settings", Settings, "Environment, broker, risk and dashboard preferences"],
} as const;

type SectionKey = keyof typeof pages;

export function SectionPage({ section }: { section: string }) {
  const key = section as SectionKey;
  const page = pages[key] ?? pages.dashboard;
  const [title, Icon, description] = page;

  return (
    <AppShell>
      <section className="space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-xl font-semibold">{title}</h2>
              <p className="max-w-3xl text-sm text-muted-foreground">{description}</p>
            </div>
          </div>
          <Badge tone={key === "live" ? "danger" : "neutral"}>{key === "live" ? "guarded" : "ready"}</Badge>
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          <section className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold">Primary workflow</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              This route is wired into the protected application shell and can be connected to its
              feature service without changing navigation.
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button type="button">Refresh</Button>
              <Button type="button">Export</Button>
            </div>
          </section>
          <section className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold">Permissions</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              Visibility is driven by the RBAC registry in the shell. Live and risk actions require
              backend validation even when controls are visible.
            </p>
          </section>
          <section className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold">State</h3>
            <div className="mt-3 grid gap-2 text-sm">
              <div className="flex justify-between"><span>API</span><Badge tone="good">ok</Badge></div>
              <div className="flex justify-between"><span>WebSocket</span><Badge tone="good">ok</Badge></div>
              <div className="flex justify-between"><span>Mode</span><Badge tone={key === "live" ? "danger" : "good"}>{key === "live" ? "live locked" : "non-live"}</Badge></div>
            </div>
          </section>
        </div>
      </section>
    </AppShell>
  );
}

