import { backtestSummarySchema } from "@/lib/api";

describe("api client schemas", () => {
  it("parses backtest summaries from backend decimals", () => {
    const parsed = backtestSummarySchema.parse({
      id: "run",
      strategy: "ema_atr_trend",
      symbol: "EUR_USD",
      total_return: "0.0123",
      number_of_trades: "4",
    });

    expect(parsed.symbol).toBe("EUR_USD");
  });
});

