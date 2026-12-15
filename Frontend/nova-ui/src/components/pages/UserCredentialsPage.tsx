import { KeyRound, ShieldCheck, UserRound } from 'lucide-react';
import AppShell from '@/components/AppShell';

export default function UserCredentialsPage() { return <AppShell title="Access control" eyebrow="Platform / Operator identity">
  <section className="access-grid"><article className="panel profile-card"><div className="profile-avatar"><UserRound size={30}/></div><div><span className="section-kicker">Local operator</span><h2>Mission administrator</h2><p>Development session · Local workstation</p></div><span className="role-badge">ADMIN</span></article><article className="panel"><div className="panel-header"><div><span className="section-kicker">Security</span><h2>Authentication status</h2></div><ShieldCheck size={20}/></div><div className="empty-state tall"><KeyRound size={30}/><strong>Authentication not configured</strong><span>The current Flask backend exposes no login or authorization endpoints. Add server-side identity before deployment.</span></div></article></section>
  </AppShell>; }
