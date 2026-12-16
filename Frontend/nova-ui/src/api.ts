export const BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000').replace(/\/$/, '');

export interface TelemetryResponse { fps: number; gpu_usage: number | null; cpu_load: number; ram_usage: number; status: string; }
export interface SystemInfo { application_version: string; backend_version: string; frontend_version: string; python_version: string; operating_system: string; uptime_seconds: number; cpu_usage: number; ram_usage: number; camera_status: string; api_status: string; yolo_status: string; yolo_model: string; yolo_model_present: boolean; midas_status: string; detection_status: string; fps: number; storage_path: string; storage_status: string; historical_detection_count: number; current_session_detection_count: number; latest_detection_timestamp: string | null; training_dataset_config: string; training_dataset_config_present: boolean; training_script: string; training_script_present: boolean; hardware: Record<string,string>; dependencies: Record<string,string>; }
export interface TrackedDetection { detection_id?: string; session_id?: string; label: string; class_name?: string; confidence: number; x?: number; y?: number; center_x_px?: number; center_y_px?: number; x1_px?: number; y1_px?: number; x2_px?: number; y2_px?: number; bbox_x1_px?: number; bbox_y1_px?: number; bbox_x2_px?: number; bbox_y2_px?: number; frame_width_px?: number; frame_height_px?: number; coordinate_units?: 'pixels'; coordinate_origin?: 'top-left'; z: number | null; z_units?: null; relative_inverse_depth?: number | null; depth_type?: 'relative_inverse_depth'; depth_units?: 'unitless'; depth_reliability?: number; tracking_id?: number | null; bbox?: [number, number, number, number]; bbox_pixels?: [number, number, number, number]; timestamp?: string; }
export interface DetectionResponse { confidence: number; detections: TrackedDetection[]; model: string; status: string; frame_width_px: number | null; frame_height_px: number | null; coordinate_system: { units: 'pixels'; origin: 'top-left'; bbox_order: ['x1','y1','x2','y2']; resizing: string }; }
export interface HistoryRecord { timestamp: string; detection_id: string; object_class: string; class_name?: string; confidence: string; tracking_id: string; x: string; y: string; center_x_px: string; center_y_px: string; x1_px?: string; y1_px?: string; x2_px?: string; y2_px?: string; bbox_x1_px: string; bbox_y1_px: string; bbox_x2_px: string; bbox_y2_px: string; frame_width_px: string; frame_height_px: string; coordinate_units: string; coordinate_origin: string; relative_inverse_depth: string; depth_reliability: string; fps: string; session_id: string; }
export interface HistoryResponse { records: HistoryRecord[]; total: number; limit: number; offset: number; }
export interface MatrixData { columns: string[]; values: Array<Array<number | null>>; }
export interface AnalyticsSummary { total: number; current_session: number; latest_timestamp: string | null; class_distribution: Record<string, number>; statistics: Record<string, { count: number; mean: number | null; median: number | null; variance: number | null; std_dev: number | null; min: number | null; max: number | null; missing: number }>; confidence_histogram: Array<{ start: number; end: number; count: number }>; fps_trend: Array<{ time: string; value: number }>; frequency: Array<{ time: string; count: number }>; correlation: MatrixData; covariance: MatrixData; }
export interface Experiment { experiment_id: string; timestamp: string; dataset_rows: number; train_rows?: number; test_rows?: number; features: string[]; target: string; task: string; algorithm: string; metrics: Record<string, number | number[][] | string[] | null | { fpr: number[]; tpr: number[]; thresholds: Array<number | null> }>; sample_predictions: Array<{ actual: number | string; predicted: number | string }>; artifact: string; }
export interface ClusterResult { method: string; features: string[]; clusters: number; silhouette_score: number | null; explained_variance: number[]; points: Array<{ x: number; y: number; cluster: number }>; statistics: Array<{ cluster: number; count: number; means: Record<string, number>; scaled_centroid: number[] }>; dendrogram_linkage: number[][]; dendrogram: { x: number[][]; y: number[][] }; }
export interface AdvancedResult { rows: number; missing: Record<string, number>; outliers: Record<string, { sample_size: number; iqr: number | null; z_score: number | null }>; pca: null | { features: string[]; explained_variance: number[]; components: number[][] }; tests: Array<{ name: string; valid: boolean; sample_size?: number; assumptions?: string; interpretation?: string; statistic?: number; p_value?: number; reason?: string }>; }

async function request<T>(path: string, init?: RequestInit, timeoutMs = 4000): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${BASE_URL}${path}`, { ...init, headers: { 'Content-Type': 'application/json', ...init?.headers }, signal: controller.signal });
    if (!response.ok) {
      const body = await response.json().catch(() => null) as { error?: string } | null;
      throw new Error(body?.error ?? `Request failed (${response.status})`);
    }
    return await response.json() as T;
  } finally { window.clearTimeout(timeout); }
}

export const api = {
  getTelemetry: () => request<TelemetryResponse>('/api/telemetry'),
  getSystemInfo: () => request<SystemInfo>('/api/system-info'),
  getDetection: () => request<DetectionResponse>('/api/detection'),
  getTrackedData: () => request<TrackedDetection[]>('/api/tracked-data'),
  getHistory: (limit = 200, offset = 0) => request<HistoryResponse>(`/api/history?limit=${limit}&offset=${offset}`),
  getAnalyticsSummary: () => request<AnalyticsSummary>('/api/analytics/summary'),
  trainModel: (config: Record<string, unknown>) => request<Experiment>('/api/analytics/train', { method: 'POST', body: JSON.stringify(config) }),
  getExperiments: () => request<Experiment[]>('/api/analytics/experiments'),
  runClustering: (config: Record<string, unknown>) => request<ClusterResult>('/api/analytics/clustering', { method: 'POST', body: JSON.stringify(config) }),
  getAdvancedAnalysis: () => request<AdvancedResult>('/api/analytics/advanced'),
  askAnalyticsAssistant: (question: string) => request<{ answer?: string; error?: string }>('/api/analytics/assistant', { method: 'POST', body: JSON.stringify({ question }) }, 25000),
  getAssistantStatus: () => request<{ configured: boolean }>('/api/analytics/assistant/status'),
  setMode: (mode: string) => request<{ success: boolean; mode: string }>('/api/mode', { method: 'POST', body: JSON.stringify({ mode }) }),
};

export const videoFeedUrl = `${BASE_URL}/video_feed`;
export const rawVideoFeedUrl = `${BASE_URL}/raw_video_feed`;
export const depthFeedUrl = `${BASE_URL}/depth_feed`;
