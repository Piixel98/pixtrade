import React from "react";

import { AppShell } from "@/components/layout/app-shell";

export default function Page() {
  return (
    <AppShell>
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {["Equity", "Balance", "Drawdown", "Risk"].map((label) => (
          <div key={label} className="rounded-lg border border-border bg-card p-4">
            <p className="text-sm text-muted-foreground">{label}</p>
            <p className="mt-2 text-2xl font-semibold">
              {label === "Drawdown" ? "-2.4%" : label === "Risk" ? "Normal" : "$100,080"}
            </p>
          </div>
        ))}
      </section>
    </AppShell>
  );
}
