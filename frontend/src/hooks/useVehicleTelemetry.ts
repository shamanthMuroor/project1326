/**
 * useVehicleTelemetry — React hook for WebSocket telemetry streaming.
 *
 * Connects to the AutoSense AI WebSocket endpoint and returns
 * the latest TelemetryFrame plus connection state.
 *
 * Implements automatic reconnection with exponential backoff.
 */

import { useEffect, useRef, useState, useCallback } from "react";
import type { TelemetryFrame } from "../types/vehicle";
import { getWsUrl } from "../services/api";

type ConnectionState = "connecting" | "connected" | "disconnected" | "error";

interface UseTelemetryResult {
  frame: TelemetryFrame | null;
  history: TelemetryFrame[];
  connectionState: ConnectionState;
  reconnect: () => void;
}

const MAX_HISTORY = 120; // ~12 seconds at 10Hz
const MAX_RETRY_DELAY_MS = 10_000;
const INITIAL_RETRY_DELAY_MS = 500;

export function useVehicleTelemetry(vehicleId: string): UseTelemetryResult {
  const [frame, setFrame] = useState<TelemetryFrame | null>(null);
  const [history, setHistory] = useState<TelemetryFrame[]>([]);
  const [connectionState, setConnectionState] =
    useState<ConnectionState>("connecting");

  const wsRef = useRef<WebSocket | null>(null);
  const retryDelay = useRef(INITIAL_RETRY_DELAY_MS);
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);

  const connect = useCallback(() => {
    if (!mountedRef.current) return;

    const url = getWsUrl(vehicleId);
    const ws = new WebSocket(url);
    wsRef.current = ws;
    setConnectionState("connecting");

    ws.onopen = () => {
      if (!mountedRef.current) return;
      setConnectionState("connected");
      retryDelay.current = INITIAL_RETRY_DELAY_MS;
    };

    ws.onmessage = (event: MessageEvent) => {
      if (!mountedRef.current) return;
      try {
        const data = JSON.parse(event.data as string) as TelemetryFrame;
        setFrame(data);
        setHistory((prev) => {
          const next = [...prev, data];
          return next.length > MAX_HISTORY ? next.slice(-MAX_HISTORY) : next;
        });
      } catch {
        // Ignore parse errors
      }
    };

    ws.onerror = () => {
      setConnectionState("error");
    };

    ws.onclose = () => {
      if (!mountedRef.current) return;
      setConnectionState("disconnected");
      // Exponential backoff reconnect
      retryTimer.current = setTimeout(() => {
        retryDelay.current = Math.min(
          retryDelay.current * 2,
          MAX_RETRY_DELAY_MS
        );
        connect();
      }, retryDelay.current);
    };
  }, [vehicleId]);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    return () => {
      mountedRef.current = false;
      if (retryTimer.current) clearTimeout(retryTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  const reconnect = useCallback(() => {
    if (retryTimer.current) clearTimeout(retryTimer.current);
    wsRef.current?.close();
    retryDelay.current = INITIAL_RETRY_DELAY_MS;
    connect();
  }, [connect]);

  return { frame, history, connectionState, reconnect };
}
