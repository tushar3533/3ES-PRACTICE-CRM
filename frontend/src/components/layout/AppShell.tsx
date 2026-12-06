import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  BookOpen,
  Building2,
  Check,
  CheckSquare,
  Clock,
  FileSignature,
  FolderKanban,
  Landmark,
  LayoutDashboard,
  LogOut,
  Mail,
  Receipt,
  Search,
  Settings,
  UserCheck,
  Users,
  Wrench,
  Workflow,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../api/client';

const NAV = [
  { group: 'Overview', label: 'Admin Dashboard', to: '/admin/home', icon: <Building2 className="h-4 w-4" />, roles: ['admin'] },
  { group: 'Overview', label: 'Practice Dashboard', to: '/practice/home', icon: <LayoutDashboard className="h-4 w-4" />, roles: ['admin', 'practice'] },
  { group: 'Overview', label: 'Staff Workspace', to: '/staff/home', icon: <CheckSquare className="h-4 w-4" />, roles: ['staff', 'practice'] },
  { group: 'Overview', label: 'Client Portal', to: '/client/portal', icon: <UserCheck className="h-4 w-4" />, roles: ['client'] },
  { group: 'Operations', label: 'Workflows', to: '/practice/workflow', icon: <FolderKanban className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Operations', label: 'Tasks & Recurring', to: '/practice/tasks', icon: <CheckSquare className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Operations', label: 'Clients & Prospects', to: '/practice/clients', icon: <Users className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Operations', label: 'Client Dossier Forms', to: '/practice/client-dossier', icon: <FileSignature className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Operations', label: 'Client Service Allocation', to: '/practice/client-services', icon: <Wrench className="h-4 w-4" />, roles: ['admin', 'practice'] },
  { group: 'Operations', label: 'LOE & Documents', to: '/practice/documents', icon: <FileSignature className="h-4 w-4" />, roles: ['admin', 'practice', 'staff', 'client'] },
  { group: 'Finance & Tax', label: 'Xero Connect', to: '/practice/xero', icon: <Receipt className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Finance & Tax', label: 'HMRC & CH Deadlines', to: '/practice/hmrc', icon: <Landmark className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Finance & Tax', label: 'TimeLog & Live Team', to: '/practice/timelog', icon: <Clock className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Tools & Comms', label: 'Resources', to: '/practice/resources', icon: <BookOpen className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Tools & Comms', label: 'Tools (CH, SMS, Profit)', to: '/practice/tools', icon: <Wrench className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Tools & Comms', label: 'Email & Outgoing Queue', to: '/practice/emails', icon: <Mail className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Tools & Comms', label: 'Reports & CSV Export', to: '/practice/reports', icon: <BarChart3 className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Tools & Comms', label: 'Contacts, Timeline & Mailbox', to: '/practice/parity', icon: <Workflow className="h-4 w-4" />, roles: ['admin', 'practice', 'staff'] },
  { group: 'Admin', label: 'Manage Staff', to: '/practice/staff', icon: <UserCheck className="h-4 w-4" />, roles: ['admin', 'practice'] },
  { group: 'Admin', label: 'Settings & Admin', to: '/practice/settings', icon: <Settings className="h-4 w-4" />, roles: ['admin', 'practice'] },
];

export const AppShell: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [notifs, setNotifs] = useState<any[]>([]);
  const [bellOpen, setBellOpen] = useState(false);
  const [q, setQ] = useState('');
  const [searchRes, setSearchRes] = useState<any>(null);

  const loadNotifs = () => api.get<any[]>('/notifications').then((d) => setNotifs(d.filter((n) => !n.is_read))).catch(() => {});
  useEffect(() => { loadNotifs(); }, []);

  useEffect(() => {
    if (!q.trim() || user?.role === 'client') { setSearchRes(null); return; }
    const id = setTimeout(() => {
      api.get(`/search?q=${encodeURIComponent(q.trim())}`).then(setSearchRes).catch(() => {});
    }, 250);
    return () => clearTimeout(id);
  }, [q]);

  if (!user) return null;
  const visible = NAV.filter((n) => n.roles.includes(user.role));
  const groups = Array.from(new Set(visible.map((v) => v.group)));

  return (
    <div className="min-h-screen flex workspace-bg">
      {/* Light Executive Sidebar */}
      <aside className="w-64 bg-gradient-to-b from-[#091b33] via-[#0c2340] to-[#102f52] text-slate-200 border-r border-slate-800/80 flex flex-col shrink-0 shadow-[8px_0_30px_rgba(15,23,42,0.12)]">
        <div className="px-5 py-4 border-b border-white/10 flex items-center gap-2.5 bg-white/[0.03]">
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-blue-400 to-emerald-400 flex items-center justify-center font-bold text-white shadow-lg shadow-emerald-900/30">3E</div>
          <div>
            <p className="text-sm font-bold text-white">Practice Intelligence</p>
            <p className="text-[11px] font-medium text-emerald-300 uppercase tracking-wider">{user.role} Portal</p>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-4">
          {groups.map((grp) => (
            <div key={grp}>
              <p className="px-3 mb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">{grp}</p>
              <div className="space-y-0.5">
                {visible.filter((v) => v.group === grp).map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                        isActive ? 'bg-brand-600 text-white shadow-sm font-semibold' : 'text-slate-300 hover:bg-white/10 hover:text-white'
                      }`
                    }
                  >
                    {item.icon}
                    <span>{item.label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-white/10 p-4 bg-black/20">
          <p className="text-xs font-semibold text-white truncate">{user.first_name} {user.last_name}</p>
          <p className="text-[11px] text-slate-300 truncate mb-2.5">{user.email}</p>
          <button onClick={async () => { await logout(); navigate('/login'); }} className="w-full flex items-center justify-center gap-2 rounded-lg bg-white/10 border border-white/10 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/20">
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        {user.is_demo && (
          <div className="bg-amber-50 border-b border-amber-200 px-6 py-1.5 text-xs font-medium text-amber-800">
            DEMONSTRATION MODE — Isolated [DEMO] UK Practice Intelligence records.
          </div>
        )}
        <header className="workspace-header h-16 border-b border-slate-200/80 px-6 flex items-center justify-between gap-4 relative">
          {user.role !== 'client' ? (
            <div className="relative w-full max-w-md">
              <Search className="h-4 w-4 absolute left-3 top-2.5 text-slate-400" />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Quick search clients, tasks, HMRC filings..."
                className="w-full rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3 py-1.5 text-xs focus:bg-white focus:border-brand-600 focus:outline-none"
              />
              {searchRes && (
                <div className="absolute left-0 right-0 mt-1 rounded-xl bg-white shadow-xl border border-slate-200 z-50 p-3 text-xs space-y-2">
                  <div className="flex justify-between items-center text-slate-400"><span>Search Results</span><button onClick={() => { setQ(''); setSearchRes(null); }}>Close</button></div>
                  {searchRes.clients?.map((c: any) => <div key={`c-${c.id}`} onClick={() => { setQ(''); navigate('/practice/clients'); }} className="p-1.5 rounded hover:bg-brand-50 cursor-pointer font-medium">Client: {c.company_name}</div>)}
                  {searchRes.tasks?.map((t: any) => <div key={`t-${t.id}`} onClick={() => { setQ(''); navigate('/practice/tasks'); }} className="p-1.5 rounded hover:bg-brand-50 cursor-pointer">Task: {t.title}</div>)}
                  {searchRes.hmrc?.map((h: any) => <div key={`h-${h.id}`} onClick={() => { setQ(''); navigate('/practice/hmrc'); }} className="p-1.5 rounded hover:bg-brand-50 cursor-pointer">HMRC: {h.tax_type} ({h.due_date})</div>)}
                  {!searchRes.clients?.length && !searchRes.tasks?.length && !searchRes.hmrc?.length && <p className="text-slate-400">No matches found.</p>}
                </div>
              )}
            </div>
          ) : (
            <span className="text-sm font-semibold text-slate-800">Client Portal</span>
          )}

          <div className="relative">
            <button onClick={() => setBellOpen(!bellOpen)} className="relative rounded-lg p-2 text-slate-500 hover:bg-slate-100">
              <Bell className="h-4 w-4" />
              {notifs.length > 0 && <span className="absolute -top-0.5 -right-0.5 h-4 min-w-[16px] rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white flex items-center justify-center">{notifs.length}</span>}
            </button>
            {bellOpen && (
              <div className="absolute right-0 mt-2 w-80 rounded-xl bg-white shadow-xl border border-slate-200 z-50 overflow-hidden">
                <div className="px-4 py-2 border-b border-slate-100 text-xs font-semibold text-slate-700">Unread Notifications</div>
                <div className="max-h-60 overflow-y-auto divide-y divide-slate-100">
                  {notifs.length === 0 ? <p className="p-4 text-xs text-slate-500">No unread alerts.</p> : notifs.map((n) => (
                    <div key={n.id} className="p-3 text-xs flex justify-between gap-2">
                      <div><p className="font-semibold">{n.title}</p><p className="text-slate-500">{n.message}</p></div>
                      <button onClick={async () => { await api.patch(`/notifications/${n.id}/read`); loadNotifs(); }} className="text-brand-600 hover:underline shrink-0"><Check className="h-3 w-3 inline" /> Read</button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </header>
        <main className="flex-1 p-6 lg:p-8 overflow-y-auto">
          <div className="mx-auto max-w-[1600px]"><Outlet /></div>
        </main>
      </div>
    </div>
  );
};
