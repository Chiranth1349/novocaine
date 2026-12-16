import { BatteryCharging, Crosshair, Eye, Gauge, Layers3, Maximize, Radio, ScanLine, VideoOff } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import AppShell from '@/components/AppShell';
import { useBackend } from '@/hooks/useBackend';
import { api, depthFeedUrl, rawVideoFeedUrl, videoFeedUrl } from '@/api';
import DetectionCoordinates from '@/components/DetectionCoordinates';

const modes = [
  { id:'novocaine', label:'Novocaine mode', icon:Crosshair, description:'Detection and relative depth' },
  { id:'live_feed', label:'Live feed', icon:Eye, description:'Raw optical camera stream' },
  { id:'midas_depth', label:'MiDaS depth', icon:Layers3, description:'Relative inverse-depth visualization' },
  { id:'efficiency', label:'Efficiency', icon:BatteryCharging, description:'Events without continuous rendering' },
];

export default function LiveFeedPage() {
  const { telemetry,detection,connected,events }=useBackend();
  const [mode,setMode]=useState('novocaine');
  const [imageError,setImageError]=useState(false);
  const stageRef=useRef<HTMLDivElement>(null);
  const targets=detection?.detections ?? [];
  useEffect(()=>{ api.setMode(mode).catch(()=>undefined); },[mode]);
  const selectMode=(nextMode:string)=>{setImageError(false);setMode(nextMode)};
  const source=mode==='live_feed'?rawVideoFeedUrl:mode==='midas_depth'?depthFeedUrl:videoFeedUrl;
  return <AppShell title="Live feed" eyebrow="Payload / Optical camera" visualTheme="purple">
    <div className="mode-selector">{modes.map(item=>{const Icon=item.icon;return <button key={item.id} className={mode===item.id?'active':''} onClick={()=>selectMode(item.id)}><Icon size={17}/><span><strong>{item.label}</strong><small>{item.description}</small></span></button>;})}</div>
    <div className="live-layout">
      <section className="panel live-stage-panel">
        <div className="live-toolbar"><div className="live-indicator"><i/>{connected?'LIVE SIGNAL':'AWAITING SIGNAL'}</div><div><span className="mode-badge">{modes.find(item=>item.id===mode)?.label}</span>{mode!=='efficiency'&&<button className="icon-button" onClick={()=>stageRef.current?.requestFullscreen()} aria-label="Fullscreen"><Maximize size={17}/></button>}</div></div>
        {mode==='efficiency'?<div className="efficiency-stage"><BatteryCharging size={38}/><h2>Continuous rendering paused</h2><p>Camera capture and inference remain active. Detection events appear below to reduce display overhead.</p><div className="efficiency-events">{events.slice(0,6).map((event,index)=><div key={`${event.timestamp}-${index}`}><time>{event.timestamp}</time><span>{event.message}</span></div>)}{!events.length&&<span>No detection events in this session.</span>}</div></div>:
        <div ref={stageRef} className="live-stage">{imageError?<div className="camera-offline"><VideoOff size={36}/><strong>Camera stream unavailable</strong><span>Check the Flask backend and camera connection.</span><button className="button" onClick={()=>setImageError(false)}>Retry stream</button></div>:<img src={source} onError={()=>setImageError(true)} alt={`${mode} camera stream`}/>} {mode==='midas_depth'&&<div className="depth-legend"><span>Near / higher inverse depth</span><i/><span>Far / lower inverse depth</span><small>Relative scale - not metres</small></div>}<div className="frame-data">CAM-01<br/>{telemetry?.fps??0} FPS<br/>{detection?.model??'MODEL -'}</div></div>}
      </section>
      <aside className="live-sidebar"><section className="panel compact"><div className="panel-header"><div><span className="section-kicker">Signal</span><h2>Stream health</h2></div><Radio size={18}/></div><div className="data-list"><div><span>Frame rate</span><strong>{telemetry?.fps??0} FPS</strong></div><div><span>Model status</span><strong>{detection?.status??'Waiting'}</strong></div><div><span>Targets</span><strong>{targets.length}</strong></div></div></section>
      <section className="panel compact"><div className="panel-header"><div><span className="section-kicker">Object depth / detection details</span><h2>Tracked measurements</h2></div><Gauge size={18}/></div>{targets.length?<div className="coordinate-list">{targets.map((target,index)=><div className="depth-object" key={target.tracking_id??index}><b>{target.label}{target.tracking_id!=null?` #${target.tracking_id}`:''}</b><span>YOLO confidence: {target.confidence}%</span><DetectionCoordinates target={target}/><span>Relative inverse depth (unitless): {target.relative_inverse_depth?.toFixed(3)??'Unavailable'}</span><span>Depth reliability: {Math.round((target.depth_reliability??0)*100)}%</span></div>)}</div>:<div className="empty-state small"><ScanLine size={24}/><strong>Scanning frame</strong><span>No target detected.</span></div>}</section></aside>
    </div>
  </AppShell>;
}
