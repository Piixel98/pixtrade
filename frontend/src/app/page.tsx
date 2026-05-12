import React from "react";

export default function Page() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6">
      <section className="w-full max-w-5xl">
        <p className="text-sm uppercase tracking-[0.2em] text-primary">Pixtrade</p>
        <h1 className="mt-3 text-4xl font-semibold">Forex trading operations console</h1>
        <p className="mt-4 max-w-2xl text-muted-foreground">
          Research, backtest, monitor risk, and operate paper or explicitly confirmed live Forex
          strategies from one production-oriented workspace.
        </p>
      </section>
    </main>
  );
}
