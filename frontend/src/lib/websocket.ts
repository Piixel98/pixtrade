export type StreamName = "market" | "events" | "equity";

export function websocketUrl(stream: StreamName) {
  const base = import.meta.env.VITE_WS_BASE_URL ?? "ws://localhost:8000";
  return `${base}/ws/${stream}`;
}

