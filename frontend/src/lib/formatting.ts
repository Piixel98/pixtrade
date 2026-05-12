export function formatMoney(value: number | string, currency = "USD") {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(Number(value));
}

export function formatPercent(value: number | string) {
  return `${(Number(value) * 100).toFixed(2)}%`;
}

export function formatPips(value: number | string) {
  return `${Number(value).toFixed(1)} pips`;
}

