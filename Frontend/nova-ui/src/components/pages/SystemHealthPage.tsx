import { Activity, Camera, Cpu, Database, MemoryStick, Server } from 'lucide-react';
import { useEffect, useState } from 'react';
import AppShell from '@/components/AppShell';
import { api, type SystemInfo } from '@/api';
import { useBackend } from '@/hooks/useBackend';

function Resource({ label, value, icon: Icon }: { label: string; value: number | null; icon: typeof Cpu }) { const level = value != null && value > 85 ? 'critical' : value != null && value > 65 ? 'warn' : ''; return <div className="resource"><div><Icon size={18} /><span>{label}</span><strong>{value == null ? 'Unavailable' : `${value}%`}</strong></div><div className="progress"><i className={level} style={{ width: `${value ?? 0}%` }} /></div></div>; }
export default function SystemHealthPage() {
  const { telemetry, connected, error } = useBackend();
  const [info,setInfo]=useState<SystemInfo|null>(null);
  useEffect(()=>{let active=true;const refresh=()=>api.getSystemInfo().then(next=>{if(active)setInfo(next)}).catch(()=>{if(active)setInfo(null)});refresh();const timer=window.setInterval(refresh,5000);return()=>{active=false;window.clearInterval(timer)}},[]);
  const services: Array<[typeof Camera,string,string]> = [[Camera,'Camera pipeline',info?.camera_status??'Unavailable'],[Database,'Detection storage',info?.storage_status??'Unavailable'],[Activity,'Socket uplink',connected?'Connected':'Disconnected'],[Cpu,'Detection model',info?.yolo_status??'Unavailable'],[Activity,'MiDaS',info?.midas_status??'Unavailable']];
  return <AppShell title="System health" eyebrow="Platform / Diagnostics">
    <section className="health-grid"><article className="panel health-main"><div className="panel-header"><div><span className="section-kicker">Compute node</span><h2>Resource utilization</h2></div><Activity size={20}/></div><div className="resource-list"><Resource label="CPU load" value={telemetry?.cpu_load??null} icon={Cpu}/><Resource label="GPU load" value={telemetry?.gpu_usage??null} icon={Activity}/><Resource label="Memory usage" value={telemetry?.ram_usage??null} icon={MemoryStick}/></div></article>
    <article className="panel"><div className="panel-header"><div><span className="section-kicker">Services</span><h2>Component status</h2></div><Server size={20}/></div><div className="service-list">{services.map(([Icon,name,status])=><div key={name}><Icon size={17}/><span>{name}</span><strong className={/operational|connected|ready|loaded/i.test(status)?'status-good':'status-bad'}>{status}</strong></div>)}</div></article></section>
    <section className="panel diagnostic-note"><div><span className="section-kicker">Runtime</span><h2>{error?'Backend unavailable':'Live diagnostic status'}</h2><p>{error??`Camera: ${info?.camera_status??'Unavailable'}; detection: ${info?.detection_status??'Unavailable'}; reported FPS: ${telemetry?.fps??'Unavailable'}.`}</p></div><div className={`health-orb ${error?'bad':''}`}><Activity size={30}/></div></section>
  </AppShell>;
}
