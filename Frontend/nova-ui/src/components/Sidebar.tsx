import { Activity, BrainCircuit, Camera, Database, Gauge, History, LayoutDashboard, Settings, ShieldCheck, UserRound } from 'lucide-react';
import { NavLink } from 'react-router-dom';

const primary = [
  { to: '/', label: 'Overview', icon: LayoutDashboard }, { to: '/live-feed', label: 'Live feed', icon: Camera },
  { to: '/tracked-data', label: 'Tracked data', icon: Database }, { to: '/history', label: 'History', icon: History },
  { to: '/ai-analytics', label: 'AI analytics', icon: BrainCircuit },
];
const system = [
  { to: '/system-health', label: 'System health', icon: Activity }, { to: '/flight-controls', label: 'Flight controls', icon: Gauge },
  { to: '/setup', label: 'Configuration', icon: Settings }, { to: '/user-credentials', label: 'Technical console', icon: UserRound },
];

export default function Sidebar({ open = false, onClose, purple = false }: { open?: boolean; onClose?: () => void; purple?: boolean }) {
  const renderLink = ({ to, label, icon: Icon }: typeof primary[number]) => <NavLink key={to} to={to} onClick={onClose} className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}><Icon size={18} strokeWidth={1.8} /><span>{label}</span></NavLink>;
  return <aside className={`sidebar ${open ? 'open' : ''}`}>
    <div className="brand"><div className="brand-mark">{purple ? <img src="/favicon.svg" alt="" /> : <ShieldCheck size={22} />}</div><div><strong>NOVOCAINE <em>v3.3</em></strong><span>UAV intelligence platform</span></div></div>
    <nav><p className="nav-label">Mission</p>{primary.map(renderLink)}<p className="nav-label">Platform</p>{system.map(renderLink)}</nav>
    <div className="sidebar-footer"><span className="status-dot" /><div><strong>Edge node 01</strong><span>Local processing</span></div></div>
  </aside>;
}
