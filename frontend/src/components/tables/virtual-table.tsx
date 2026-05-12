"use client";

import React, { useRef } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";

type Column<T> = {
  key: keyof T;
  header: string;
};

export function VirtualTable<T extends Record<string, string | number>>({
  rows,
  columns,
}: {
  rows: T[];
  columns: Column<T>[];
}) {
  const parentRef = useRef<HTMLDivElement | null>(null);
  const virtualizer = useVirtualizer({
    count: rows.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 42,
  });

  return (
    <div className="overflow-hidden rounded-lg border border-border">
      <div className="grid bg-muted px-3 py-2 text-xs uppercase text-muted-foreground" style={{ gridTemplateColumns: `repeat(${columns.length}, minmax(120px, 1fr))` }}>
        {columns.map((column) => (
          <span key={String(column.key)}>{column.header}</span>
        ))}
      </div>
      <div ref={parentRef} className="h-64 overflow-auto">
        <div className="relative" style={{ height: `${virtualizer.getTotalSize()}px` }}>
          {virtualizer.getVirtualItems().map((item) => {
            const row = rows[item.index];
            return (
              <div
                key={item.key}
                className="absolute left-0 grid w-full border-t border-border px-3 py-2 text-sm"
                style={{
                  transform: `translateY(${item.start}px)`,
                  gridTemplateColumns: `repeat(${columns.length}, minmax(120px, 1fr))`,
                }}
              >
                {columns.map((column) => (
                  <span key={String(column.key)}>{row[column.key]}</span>
                ))}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

