import { Activity, ArrowRight, BrainCircuit, Camera, Cpu, Crosshair, Database, MemoryStick, Radar } from 'lucide-react';
import { Link } from 'react-router-dom';
import AppShell from '@/components/AppShell';
import { useBackend } from '@/hooks/useBackend';
import { videoFeedUrl } from '@/api';
import DetectionCoordinates from '@/components/DetectionCoordinates';

function Metric({ label, value, icon: Icon, tone = 'cyan' }: { label: string; value: string; icon: typeof Activity; tone?: string }) {
  return <article className="metric-card"><div className={`metric-icon ${tone}`}><Icon size={18} /></div><div><span>{label}</span><strong>{value}</strong></div></article>;
}

export default function HomePage() {
  const { telemetry, detection, events, error } = useBackend();
  const targets = detection?.detections ?? [];
  return <AppShell title="Mission overview" eyebrow="Operations / Node 01" visualTheme="purple">
    {error && <div className="notice warning">Backend is offline. Start the Flask service on port 5000 to enable live telemetry.</div>}
    <section className="metric-grid">
      <Metric label="NOVOCAINE v3.3 · Inference rate" value={`${telemetry?.fps ?? 0} FPS`} icon={Activity} />
      <Metric label="Active targets" value={String(targets.length).padStart(2, '0')} icon={Crosshair} tone="green" />
      <Metric label="CPU load" value={`${telemetry?.cpu_load ?? 0}%`} icon={Cpu} tone="violet" />
      <Metric label="Memory" value={`${telemetry?.ram_usage ?? 0}%`} icon={MemoryStick} tone="amber" />
    </section>
    <section className="dashboard-grid">
      <article className="panel feed-panel">
        <div className="panel-header"><div><span className="section-kicker">Optical payload</span><h2>Live observation</h2></div><Link className="text-link" to="/live-feed">Open feed <ArrowRight size={15} /></Link></div>
        <div className="video-frame"><img src={videoFeedUrl} alt="YOLO-annotated live camera stream" /><div className="feed-label"><i /> CAM-01 · YOLO LIVE</div><div className="feed-status">{detection?.status ?? 'WAITING'}</div></div>
      </article>
      <aside className="panel target-panel">
        <div className="panel-header"><div><span className="section-kicker">Neural engine</span><h2>Target acquisition</h2></div><Radar size={20} /></div>
        {targets.length ? <div className="target-list">{targets.slice(0, 4).map((target, index) => <div className="target-row" key={`${target.timestamp}-${target.tracking_id ?? index}`}><div className="target-index">{String(index + 1).padStart(2, '0')}</div><div><strong>{target.label}{target.tracking_id != null ? ` #${target.tracking_id}` : ''}</strong><DetectionCoordinates target={target}/><span>Relative inverse depth (unitless): {target.relative_inverse_depth?.toFixed(3) ?? 'Unavailable'} · Reliability {Math.round((target.depth_reliability ?? 0) * 100)}%</span></div><b>{target.confidence}%</b></div>)}</div> : <div className="empty-state"><Crosshair size={28} /><strong>No target lock</strong><span>The model is scanning the current frame.</span></div>}
      </aside>
      <article className="panel operations-panel">
        <div className="panel-header"><div><span className="section-kicker">Platform</span><h2>Operational readiness</h2></div></div>
        <div className="readiness-list">{[['Vision model', detection?.model ?? 'YOLOv8-TRK', BrainCircuit], ['Telemetry API', error ? 'Unavailable' : 'Operational', Database], ['Camera stream', error ? 'Awaiting node' : 'Connected', Camera]].map(([name, status, Icon]) => { const Component = Icon as typeof Camera; return <div className="readiness-row" key={String(name)}><Component size={18} /><div><span>{String(name)}</span><strong>{String(status)}</strong></div><i className={error && name !== 'Vision model' ? 'bad' : ''} /></div>; })}</div>
      </article>
      <article className="panel events-panel">
        <div className="panel-header"><div><span className="section-kicker">Event stream</span><h2>Recent activity</h2></div></div>
        <div className="event-list">{events.length ? events.slice(0, 4).map((event, index) => <div className="event-row" key={`${event.timestamp}-${index}`}><span>{event.timestamp}</span><p>{event.message}</p></div>) : <div className="empty-inline">No detection events in this session.</div>}</div>
      </article>
    </section>
  </AppShell>;
}
