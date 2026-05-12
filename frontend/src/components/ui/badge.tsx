import React, { type ReactNode } from "react";

import { cn } from "@/lib/utils";

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "good" | "warn" | "danger" }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-sm border px-2 py-1 text-xs font-medium",
        tone === "good" && "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
        tone === "warn" && "border-amber-400/30 bg-amber-400/10 text-amber-300",
        tone === "danger" && "border-red-400/30 bg-red-400/10 text-red-300",
        tone === "neutral" && "border-border bg-muted text-muted-foreground",
      )}
    >
      {children}
    </span>
  );
}

