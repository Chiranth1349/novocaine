import { Bell, Camera, Moon, Save, SlidersHorizontal, Sun, Zap } from 'lucide-react';
import { useState } from 'react';
import AppShell from '@/components/AppShell';

export default function SetupPage() {
  const [confidence,setConfidence]=useState(40);
  const [mode,setMode]=useState('balanced');
  const [theme,setTheme]=useState(() => localStorage.getItem('novocaine-theme') || 'dark');
  const [saved,setSaved]=useState(false);
  const changeTheme=(value:string) => { localStorage.setItem('novocaine-theme',value); setTheme(value); window.dispatchEvent(new Event('novocaine-theme-change')); };
  return <AppShell title="Configuration" eyebrow="Platform / Local preferences" actions={<button className="button primary" onClick={() => { setSaved(true); setTimeout(() => setSaved(false),1800); }}><Save size={15}/>{saved?'Saved':'Save changes'}</button>}>
    <div className="settings-grid">
      <section className="panel settings-card"><div className="panel-header"><div><span className="section-kicker">Appearance</span><h2>Interface theme</h2></div>{theme==='dark'?<Moon size={19}/>:<Sun size={19}/>}</div><div className="theme-options"><button className={theme==='dark'?'active':''} onClick={() => changeTheme('dark')}><Moon size={18}/><strong>Dark</strong><span>Low-light operations</span></button><button className={theme==='light'?'active':''} onClick={() => changeTheme('light')}><Sun size={18}/><strong>Light</strong><span>Daylight workspace</span></button></div><p className="setting-hint">Appearance is stored locally and applied across the platform.</p></section>
      <section className="panel settings-card"><div className="panel-header"><div><span className="section-kicker">Input</span><h2>Camera</h2></div><Camera size={19}/></div><label className="field"><span>Video source</span><select defaultValue="0"><option value="0">Camera 0 - Default</option><option value="1">Camera 1</option></select></label><label className="field"><span>Resolution</span><select defaultValue="1280"><option value="1280">1280 x 720</option><option value="1920">1920 x 1080</option></select></label><p className="setting-hint">Camera changes require a backend restart.</p></section>
      <section className="panel settings-card"><div className="panel-header"><div><span className="section-kicker">Inference</span><h2>Detection</h2></div><SlidersHorizontal size={19}/></div><label className="field"><span>Confidence threshold <b>{confidence}%</b></span><input type="range" min="10" max="95" value={confidence} onChange={e=>setConfidence(Number(e.target.value))}/></label><label className="field"><span>Model profile</span><select defaultValue="nano"><option value="nano">YOLOv8 Nano - Fast</option><option value="large">YOLOv8 Large - Accurate</option></select></label><p className="setting-hint">Shown as a local preference until a backend configuration endpoint is added.</p></section>
      <section className="panel settings-card"><div className="panel-header"><div><span className="section-kicker">Compute</span><h2>Performance</h2></div><Zap size={19}/></div><div className="segmented">{['efficient','balanced','maximum'].map(value=><button className={mode===value?'active':''} onClick={()=>setMode(value)} key={value}>{value}</button>)}</div><label className="toggle-row"><div><strong>Detection alerts</strong><span>Notify when a target is acquired</span></div><Bell size={17}/><input type="checkbox" defaultChecked/></label></section>
    </div>
  </AppShell>;
}
