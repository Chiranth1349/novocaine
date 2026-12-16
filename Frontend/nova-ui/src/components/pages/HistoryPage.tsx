import { CalendarDays, Clock3, Crosshair } from 'lucide-react';
import { useEffect, useState } from 'react';
import AppShell from '@/components/AppShell';
import { api, type HistoryRecord } from '@/api';

const available = (value: string) => value !== '' && Number.isFinite(Number(value));
const centre = (item: HistoryRecord) => available(item.center_x_px) && available(item.center_y_px)
  ? `Centre X: ${item.center_x_px} px · Centre Y: ${item.center_y_px} px`
  : 'Centre coordinates: Unavailable';
const box = (item: HistoryRecord) => { const x1=item.x1_px || item.bbox_x1_px, y1=item.y1_px || item.bbox_y1_px, x2=item.x2_px || item.bbox_x2_px, y2=item.y2_px || item.bbox_y2_px; return available(x1) && available(y1) && available(x2) && available(y2) ? `X1: ${x1} px · Y1: ${y1} px · X2: ${x2} px · Y2: ${y2} px` : 'Bounding-box coordinates: Unavailable'; };

export default function HistoryPage() {
  const [items, setItems] = useState<HistoryRecord[]>([]);
  const [total, setTotal] = useState(0);
  useEffect(() => { api.getHistory(100).then(data => { setItems(data.records); setTotal(data.total); }).catch(() => undefined); }, []);
  return <AppShell title="Detection history" eyebrow="Intelligence / Persistent timeline"><section className="panel timeline-panel"><div className="panel-header"><div><span className="section-kicker">Mission record</span><h2>{total} persisted events</h2></div><CalendarDays size={20}/></div>{items.length ? <div className="timeline">{items.map(item => <article key={item.detection_id}><div className="timeline-dot"><Crosshair size={14}/></div><div><time><Clock3 size={13}/>{new Date(item.timestamp).toLocaleString()}</time><h3>{item.object_class}{item.tracking_id ? ` #${item.tracking_id}` : ''}</h3><p>YOLO confidence: {Number(item.confidence).toFixed(1)}% · {centre(item)}</p><p>{box(item)}</p><p>Source frame: {available(item.frame_width_px) && available(item.frame_height_px) ? `${item.frame_width_px} × ${item.frame_height_px} px` : 'Unavailable'} · Origin: top-left</p><p>Relative inverse depth (unitless): {item.relative_inverse_depth || 'Unavailable'} · Reliability: {item.depth_reliability ? `${(Number(item.depth_reliability) * 100).toFixed(0)}%` : 'Unavailable'}</p><small>Session {item.session_id}</small></div></article>)}</div> : <div className="empty-state tall"><Clock3 size={30}/><strong>No persisted history</strong><span>Actual detection events will survive backend restarts and appear here.</span></div>}</section></AppShell>;
}
