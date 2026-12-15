export const BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000').replace(/\/$/, '');

export interface TelemetryResponse { fps: number; gpu_usage: number; cpu_load: number; ram_usage: number; status: string; }
export interface TrackedDetection { label: string; confidence: number; x?: number; y?: number; center_x_px?: number; center_y_px?: number; bbox_x1_px?: number; bbox_y1_px?: number; bbox_x2_px?: number; bbox_y2_px?: number; frame_width_px?: number; frame_height_px?: number; coordinate_units?: 'pixels'; coordinate_origin?: 'top-left'; z: number | null; relative_inverse_depth?: number | null; depth_reliability?: number; tracking_id?: number | null; bbox?: [number, number, number, number]; bbox_pixels?: [number, number, number, number]; timestamp?: string; }
export interface DetectionResponse { confidence: number; detections: TrackedDetection[]; model: string; status: string; frame_width_px: number | null; frame_height_px: number | null; coordinate_system: { units: 'pixels'; origin: 'top-left'; bbox_order: ['x1','y1','x2','y2']; resizing: string }; }
export interface HistoryRecord { timestamp: string; detection_id: string; object_class: string; confidence: string; tracking_id: string; x: string; y: string; center_x_px: string; center_y_px: string; bbox_x1_px: string; bbox_y1_px: string; bbox_x2_px: string; bbox_y2_px: string; frame_width_px: string; frame_height_px: string; coordinate_units: string; coordinate_origin: string; relative_inverse_depth: string; depth_reliability: string; fps: string; session_id: string; }
export interface HistoryResponse { records: HistoryRecord[]; total: number; limit: number; offset: number; }
export interface MatrixData { columns: string[]; values: Array<Array<number | null>>; }
export interface AnalyticsSummary { total: number; current_session: number; latest_timestamp: string | null; class_distribution: Record<string, number>; statistics: Record<string, { mean: number; median: number; variance: number; std_dev: number; min: number; max: number; missing: number }>; confidence_histogram: Array<{ start: number; end: number; count: number }>; fps_trend: Array<{ time: string; value: number }>; frequency: Array<{ time: string; count: number }>; correlation: MatrixData; covariance: MatrixData; }
export interface Experiment { experiment_id: string; timestamp: string; dataset_rows: number; features: string[]; target: string; task: string; algorithm: string; metrics: Record<string, number | number[][] | string[]>; sample_predictions: Array<{ actual: number | string; predicted: number | string }>; artifact: string; }
export interface ClusterResult { method: string; features: string[]; clusters: number; points: Array<{ x: number; y: number; cluster: number }>; statistics: Array<{ cluster: number; count: number; means: Record<string, number> }>; dendrogram_linkage: number[][]; dendrogram: { x: number[][]; y: number[][] }; }
export interface AdvancedResult { rows: number; missing: Record<string, number>; outliers: Record<string, { iqr: number; z_score: number }>; pca: null | { features: string[]; explained_variance: number[]; components: number[][] }; tests: Array<{ name: string; valid: boolean; statistic?: number; p_value?: number; reason?: string }>; }

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 4000);
  try {
    const response = await fetch(`${BASE_URL}${path}`, { ...init, headers: { 'Content-Type': 'application/json', ...init?.headers }, signal: controller.signal });
    if (!response.ok) throw new Error(`Request failed (${response.status})`);
    return await response.json() as T;
  } finally { window.clearTimeout(timeout); }
}

export const api = {
  getTelemetry: () => request<TelemetryResponse>('/api/telemetry'),
  getDetection: () => request<DetectionResponse>('/api/detection'),
  getTrackedData: () => request<TrackedDetection[]>('/api/tracked-data'),
  getHistory: (limit = 200, offset = 0) => request<HistoryResponse>(`/api/history?limit=${limit}&offset=${offset}`),
  getAnalyticsSummary: () => request<AnalyticsSummary>('/api/analytics/summary'),
  trainModel: (config: Record<string, unknown>) => request<Experiment>('/api/analytics/train', { method: 'POST', body: JSON.stringify(config) }),
  getExperiments: () => request<Experiment[]>('/api/analytics/experiments'),
  runClustering: (config: Record<string, unknown>) => request<ClusterResult>('/api/analytics/clustering', { method: 'POST', body: JSON.stringify(config) }),
  getAdvancedAnalysis: () => request<AdvancedResult>('/api/analytics/advanced'),
  setMode: (mode: string) => request<{ success: boolean; mode: string }>('/api/mode', { method: 'POST', body: JSON.stringify({ mode }) }),
};

export const videoFeedUrl = `${BASE_URL}/video_feed`;
export const rawVideoFeedUrl = `${BASE_URL}/raw_video_feed`;
export const depthFeedUrl = `${BASE_URL}/depth_feed`;
