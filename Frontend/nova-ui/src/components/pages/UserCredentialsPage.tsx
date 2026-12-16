import { Activity, Camera, Cpu, Database, HardDrive, Microchip, RefreshCw, Server } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import AppShell from '@/components/AppShell';
import { api, type SystemInfo } from '@/api';

const prettyUptime = (seconds: number) => `${Math.floor(seconds / 3600)}h ${Math.floor(seconds % 3600 / 60)}m ${seconds % 60}s`;

export default function UserCredentialsPage() {
  const [info, setInfo] = useState<SystemInfo | null>(null);
  const [error, setError] = useState('');
  const refresh = useCallback(() => api.getSystemInfo().then(value => { setInfo(value); setError(''); }).catch(() => {setInfo(null);setError('System information is unavailable while the backend is offline.');}), []);
  useEffect(() => { void refresh(); const timer = window.setInterval(refresh, 5000); return () => window.clearInterval(timer); }, [refresh]);
  const rows = info ? [
    ['Application', `NOVOCAINE v${info.application_version}`, 'Frontend v' + info.frontend_version + ' · Backend v' + info.backend_version],
    ['Frontend', 'Loaded in this browser', `React app v${info.frontend_version}`],
    ['Backend API', info.api_status, `Flask service v${info.backend_version}`],
    ['Runtime', `Python ${info.python_version}`, info.operating_system],
    ['Uptime', prettyUptime(info.uptime_seconds), 'Backend process'],
    ['Camera', info.camera_status, `${info.fps} FPS`],
    ['YOLO detector', info.yolo_status, info.yolo_model_present ? info.yolo_model : `${info.yolo_model} · model file missing`],
    ['MiDaS Small', info.midas_status, 'Relative inverse depth (unitless)'],
    ['Detection engine', info.detection_status, 'Live inference pipeline'],
    ['CSV storage', info.storage_status, info.storage_path],
    ['Detection records', String(info.historical_detection_count), `Current session: ${info.current_session_detection_count}`],
    ['Latest detection', info.latest_detection_timestamp ? new Date(info.latest_detection_timestamp).toLocaleString() : 'No records', 'Persisted history'],
    ['Training config', info.training_dataset_config_present ? 'Available locally' : 'Unavailable', info.training_dataset_config],
    ['Training script', info.training_script_present ? 'Available locally' : 'Unavailable', info.training_script],
  ] : [];
  return <AppShell title="System information & technical console" eyebrow="Platform / Runtime diagnostics" actions={<button className="icon-button" onClick={() => void refresh()} aria-label="Refresh system information"><RefreshCw size={16}/></button>}>
    {error && <div className="notice warning">{error}</div>}
    {info ? <>
      <section className="metric-grid three"><article className="metric-card"><Cpu size={20}/><div><span>CPU</span><strong>{info.cpu_usage}%</strong></div></article><article className="metric-card"><Activity size={20}/><div><span>RAM</span><strong>{info.ram_usage}%</strong></div></article><article className="metric-card"><Database size={20}/><div><span>Stored detections</span><strong>{info.historical_detection_count}</strong></div></article></section>
      <section className="panel"><div className="panel-header"><div><span className="section-kicker">Live node report</span><h2>Application and inference services</h2></div><Server size={19}/></div><div className="technical-grid">{rows.map(([name,value,detail]) => <article key={name}><span>{name}</span><strong>{value}</strong><small>{detail}</small></article>)}</div></section>
      <section className="panel"><div className="panel-header"><div><span className="section-kicker">Installed software</span><h2>Dependency versions</h2></div><HardDrive size={19}/></div><div className="technical-grid">{Object.entries(info.dependencies).map(([name,version])=><article key={name}><span>{name}</span><strong>{version}</strong></article>)}</div></section>
      <section className="panel technical-hardware"><div className="panel-header"><div><span className="section-kicker">Hardware integrations</span><h2>Connection status</h2></div><Microchip size={19}/></div><div className="service-list">{Object.entries(info.hardware).map(([name,status])=><div key={name}><Camera size={16}/><span>{name}</span><strong>{status}</strong></div>)}</div></section>
    </> : <div className="panel empty-state tall"><Server size={30}/><strong>Waiting for backend diagnostics</strong><span>Start the backend to load live software, model, storage and hardware status.</span></div>}
  </AppShell>;
}
