import { AlertTriangle, Compass, Gamepad2, Navigation } from 'lucide-react';
import AppShell from '@/components/AppShell';

export default function FlightControlsPage() { return <AppShell title="Flight controls" eyebrow="Vehicle / Command interface">
  <div className="notice warning"><AlertTriangle size={17}/> Flight commands are not connected to a vehicle. Controls are intentionally disabled.</div><section className="controls-grid"><article className="panel disabled-panel"><div className="panel-header"><div><span className="section-kicker">Attitude</span><h2>Manual control</h2></div><Gamepad2 size={20}/></div><div className="control-pad"><button disabled>↑</button><div><button disabled>←</button><button disabled>●</button><button disabled>→</button></div><button disabled>↓</button></div></article><article className="panel"><div className="panel-header"><div><span className="section-kicker">Navigation</span><h2>Vehicle state</h2></div><Navigation size={20}/></div><div className="empty-state tall"><Compass size={34}/><strong>No flight controller</strong><span>Add a secure command API before enabling this interface.</span></div></article></section>
  </AppShell>; }
