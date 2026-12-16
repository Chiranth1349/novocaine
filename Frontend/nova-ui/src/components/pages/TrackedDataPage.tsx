import { Download, Search } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import AppShell from '@/components/AppShell';
import { api, type HistoryRecord } from '@/api';

const available = (value: string) => value !== '' && Number.isFinite(Number(value));
const centre = (row: HistoryRecord) => available(row.center_x_px) && available(row.center_y_px) ? `X ${row.center_x_px} px, Y ${row.center_y_px} px` : 'Unavailable';
const box = (row: HistoryRecord) => { const x1=row.x1_px || row.bbox_x1_px, y1=row.y1_px || row.bbox_y1_px, x2=row.x2_px || row.bbox_x2_px, y2=row.y2_px || row.bbox_y2_px; return available(x1) && available(y1) && available(x2) && available(y2) ? `X1 ${x1} px, Y1 ${y1} px, X2 ${x2} px, Y2 ${y2} px` : 'Unavailable'; };

export default function TrackedDataPage() {
  const [rows, setRows] = useState<HistoryRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [query, setQuery] = useState('');
  useEffect(() => { api.getHistory(500).then(data => { setRows(data.records); setTotal(data.total); }).catch(() => setRows([])); }, []);
  const filtered = useMemo(() => rows.filter(row => row.object_class.toLowerCase().includes(query.toLowerCase())), [rows, query]);
  const exportCsv = () => {
    const header: Array<keyof HistoryRecord> = ['timestamp','detection_id','object_class','confidence','tracking_id','center_x_px','center_y_px','x1_px','y1_px','x2_px','y2_px','bbox_x1_px','bbox_y1_px','bbox_x2_px','bbox_y2_px','frame_width_px','frame_height_px','coordinate_units','coordinate_origin','relative_inverse_depth','depth_reliability','fps','session_id'];
    const body = [header.join(','), ...filtered.map(row => header.map(key => row[key] ?? '').join(','))].join('\n');
    const url = URL.createObjectURL(new Blob([body], { type: 'text/csv' }));
    const anchor = document.createElement('a'); anchor.href = url; anchor.download = 'novocaine-detections.csv'; anchor.click(); URL.revokeObjectURL(url);
  };
  return <AppShell title="Tracked data" eyebrow="Intelligence / Persistent dataset" actions={<button className="button primary" onClick={exportCsv}><Download size={15}/>Export CSV</button>}>
    <section className="panel table-panel"><div className="table-tools"><div><span className="section-kicker">Detection dataset</span><h2>Showing {filtered.length} of {total} records</h2></div><label className="search-box"><Search size={16}/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search object class"/></label></div>
      <div className="table-wrap"><table><thead><tr><th>Object</th><th>Confidence</th><th>Tracking ID</th><th>Centre (pixels)</th><th>Bounding box (pixels)</th><th>Source frame</th><th>Relative inverse depth</th><th>Reliability</th><th>FPS</th><th>Timestamp</th></tr></thead>
        <tbody>{filtered.map(row => <tr key={row.detection_id}><td><strong>{row.object_class}</strong></td><td><span className="confidence">{Number(row.confidence).toFixed(1)}%</span></td><td>{row.tracking_id || 'Unavailable'}</td><td>{centre(row)}</td><td>{box(row)}</td><td>{available(row.frame_width_px) && available(row.frame_height_px) ? `${row.frame_width_px} × ${row.frame_height_px} px` : 'Unavailable'}</td><td>{row.relative_inverse_depth || 'Unavailable'} <small>(unitless)</small></td><td>{row.depth_reliability ? `${(Number(row.depth_reliability) * 100).toFixed(0)}%` : 'Unavailable'}</td><td>{row.fps || 'Unavailable'}</td><td>{new Date(row.timestamp).toLocaleString()}</td></tr>)}</tbody>
      </table>{!filtered.length && <div className="empty-table">No persisted detection records yet.</div>}</div>
    </section>
  </AppShell>;
}
