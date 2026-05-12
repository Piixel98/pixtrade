"use client";

import { useEffect, useState } from "react";

import { websocketUrl, type StreamName } from "@/lib/websocket";

export function useLiveStream<T>(stream: StreamName, fallback: T) {
  const [message, setMessage] = useState<T>(fallback);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const socket = new WebSocket(websocketUrl(stream));
    socket.onopen = () => setConnected(true);
    socket.onmessage = (event) => setMessage(JSON.parse(event.data) as T);
    socket.onclose = () => setConnected(false);
    socket.onerror = () => setConnected(false);
    return () => socket.close();
  }, [stream]);

  return { message, connected };
}

