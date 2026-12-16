import { Menu, Radio, WifiOff, X } from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { useBackend } from '@/hooks/useBackend';
import Sidebar from './Sidebar';

interface AppShellProps { title: string; eyebrow: string; children: ReactNode; actions?: ReactNode; visualTheme?: 'purple'; }

export default function AppShell({ title, eyebrow, children, actions, visualTheme }: AppShellProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [time, setTime] = useState(new Date());
  const { connected, error } = useBackend();
  useEffect(() => { const timer = window.setInterval(() => setTime(new Date()), 1000); return () => window.clearInterval(timer); }, []);
  useEffect(() => {
    const applyTheme = () => document.documentElement.dataset.theme = localStorage.getItem('novocaine-theme') || 'dark';
    applyTheme();
    window.addEventListener('novocaine-theme-change', applyTheme);
    return () => window.removeEventListener('novocaine-theme-change', applyTheme);
  }, []);
  return <div className={`app-shell${visualTheme === 'purple' ? ' page-theme-purple' : ''}`}>
    <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} purple={visualTheme === 'purple'} />
    {menuOpen && <button className="sidebar-scrim" onClick={() => setMenuOpen(false)} aria-label="Close navigation" />}
    <div className="app-frame">
      <header className="topbar">
        <button className="icon-button mobile-menu" onClick={() => setMenuOpen(v => !v)} aria-label="Toggle navigation">{menuOpen ? <X size={19} /> : <Menu size={19} />}</button>
        <div className="page-heading"><span>{eyebrow}</span><h1>{title}</h1></div>
        <div className="topbar-meta">
          <div className={`connection-pill ${connected && !error ? 'online' : 'offline'}`}>{connected && !error ? <Radio size={14} /> : <WifiOff size={14} />}<span>{connected && !error ? 'Uplink live' : 'Offline'}</span></div>
          <time>{time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</time>{actions}
        </div>
      </header>
      <main className="page-content">{children}</main>
    </div>
  </div>;
}
