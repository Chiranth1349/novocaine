
import { useEffect, useRef, useState } from 'react';
import { io, type Socket } from 'socket.io-client';
import { api, BASE_URL, type DetectionResponse, type TelemetryResponse, type TrackedDetection } from '@/api';

export type Telemetry = TelemetryResponse;
export type Detection = TrackedDetection;
export type DetectionState = DetectionResponse;

export interface BackendEvent {
  message: string;
  timestamp: string;
  type: string;
}

export function useBackend() {
  const [telemetry, setTelemetry] = useState<Telemetry | null>(null);
  const [detection, setDetection] = useState<DetectionState | null>(null);
  const [events, setEvents] = useState<BackendEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const socketRef = useRef<Socket | null>(null);

  useEffect(() => {
    const poll = () => api.getTelemetry().then((value) => { setTelemetry(value); setError(null); }).catch(() => setError('Backend unavailable'));
    poll();
    const id = setInterval(poll, 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    const poll = () => api.getDetection().then(setDetection).catch(() => undefined);
    poll();
    const id = setInterval(poll, 500);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    socketRef.current = io(BASE_URL);
    socketRef.current.on('connect', () => setConnected(true));
    socketRef.current.on('disconnect', () => setConnected(false));
    socketRef.current.on('event', (e: BackendEvent) => {
      setEvents(prev => [e, ...prev].slice(0, 50));
    });
    return () => { socketRef.current?.disconnect(); };
  }, []);

  return { telemetry, detection, events, connected, error };
}
