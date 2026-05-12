"use client";

import React from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type EquityPoint = { time: string; equity: number; drawdown?: number };

export function EquityChart({ data }: { data: EquityPoint[] }) {
  return (
    <div className="h-72 w-full" data-testid="equity-chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ left: 8, right: 8, top: 12, bottom: 0 }}>
          <defs>
            <linearGradient id="equity" x1="0" x2="0" y1="0" y2="1">
              <stop offset="5%" stopColor="#2dd4bf" stopOpacity={0.5} />
              <stop offset="95%" stopColor="#2dd4bf" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#253141" vertical={false} />
          <XAxis dataKey="time" stroke="#94a3b8" tickLine={false} axisLine={false} />
          <YAxis stroke="#94a3b8" tickLine={false} axisLine={false} width={72} />
          <Tooltip contentStyle={{ background: "#111827", border: "1px solid #253141" }} />
          <Area
            type="monotone"
            dataKey="equity"
            stroke="#2dd4bf"
            fill="url(#equity)"
            strokeWidth={2}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

