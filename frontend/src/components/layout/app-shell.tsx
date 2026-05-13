"use client";

import React, { type ReactNode } from "react";
import {
  Activity,
  BarChart3,
  BookOpenCheck,
  CandlestickChart,
  Gauge,
  History,
  Landmark,
  ListOrdered,
  Network,
  Settings,
  ShieldAlert,
  SlidersHorizontal,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useTradingStore } from "@/stores/trading-store";

const navigation = [
  ["Dashboard", "/dashboard", Gauge],
  ["Market", "/market", CandlestickChart],
  ["Backtests", "/backtests", BarChart3],
  ["Strategies", "/strategies", SlidersHorizontal],
  ["Positions", "/positions", Landmark],
  ["Orders", "/orders", ListOrdered],
  ["Risk", "/risk", ShieldAlert],
  ["Optimization", "/optimization", Network],
  ["Settings", "/settings", Settings],
  ["Audit", "/audit", History],
  ["Reports", "/reports", BookOpenCheck],
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const { mode, killSwitch, setKillSwitch } = useTradingStore();

  return (
    <div className="min-h-screen bg-background text-foreground">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-border bg-card/80 px-4 py-5 backdrop-blur lg:block">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold">Pixtrade</p>
            <p className="text-xs text-muted-foreground">Forex Ops</p>
          </div>
        </div>
        <nav className="mt-8 space-y-1">
          {navigation.map(([label, href, Icon]) => (
            <a
              key={label}
              href={href}
              className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-muted-foreground transition hover:bg-muted hover:text-foreground"
            >
              <Icon className="h-4 w-4" />
              {label}
            </a>
          ))}
        </nav>
      </aside>
      <div className="lg:pl-64">
        <header className="sticky top-0 z-10 border-b border-border bg-background/90 px-4 py-3 backdrop-blur md:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-xl font-semibold">Trading Operations</h1>
              <p className="text-sm text-muted-foreground">Multi-broker Forex research and execution</p>
            </div>
            <div className="flex items-center gap-2">
              <Badge tone={mode === "live" ? "danger" : "good"}>{mode.toUpperCase()}</Badge>
              <Button
                aria-label="Toggle global kill switch"
                className={killSwitch ? "border-red-400 text-red-300" : ""}
                onClick={() => setKillSwitch(!killSwitch)}
              >
                <ShieldAlert className="h-4 w-4" />
                Kill
              </Button>
            </div>
          </div>
        </header>
        <main className="px-4 py-5 md:px-6">{children}</main>
      </div>
    </div>
  );
}

