"use client";

import React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { Play, Square } from "lucide-react";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { strategyFormSchema, type StrategyFormValues } from "@/lib/validators";

export function StrategyForm() {
  const {
    register,
    formState: { errors },
    handleSubmit,
  } = useForm<StrategyFormValues>({
    resolver: zodResolver(strategyFormSchema),
    defaultValues: {
      strategy: "ema_atr_trend",
      symbol: "EUR_USD",
      timeframe: "H1",
      riskFraction: 0.01,
      confirmLive: false,
    },
  });

  return (
    <form
      className="grid gap-3 md:grid-cols-5"
      onSubmit={handleSubmit(() => undefined)}
      aria-label="Strategy configuration"
    >
      <label className="grid gap-1 text-sm">
        Strategy
        <input className="rounded-md border border-border bg-background px-3 py-2" {...register("strategy")} />
      </label>
      <label className="grid gap-1 text-sm">
        Symbol
        <input className="rounded-md border border-border bg-background px-3 py-2" {...register("symbol")} />
        {errors.symbol ? <span className="text-xs text-red-300">{errors.symbol.message}</span> : null}
      </label>
      <label className="grid gap-1 text-sm">
        Timeframe
        <select className="rounded-md border border-border bg-background px-3 py-2" {...register("timeframe")}>
          {["M1", "M5", "M15", "M30", "H1", "H4", "D"].map((value) => (
            <option key={value}>{value}</option>
          ))}
        </select>
      </label>
      <label className="grid gap-1 text-sm">
        Risk
        <input className="rounded-md border border-border bg-background px-3 py-2" step="0.001" type="number" {...register("riskFraction")} />
      </label>
      <div className="flex items-end gap-2">
        <Button type="submit">
          <Play className="h-4 w-4" />
          Paper
        </Button>
        <Button type="button" aria-label="Stop strategy">
          <Square className="h-4 w-4" />
        </Button>
      </div>
    </form>
  );
}

