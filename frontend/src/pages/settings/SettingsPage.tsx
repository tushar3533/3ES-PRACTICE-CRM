import React, { useEffect, useState } from 'react';
import { api } from '../../api/client';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const SettingsPage: React.FC = () => {
  const [tab, setTab] = useState<'permissions' | 'automation' | 'integrations' | 'statuses' | 'users' | 'audits'>('permissions');
  const [automation, setAutomation] = useState<any[]>([]);
  const [automationExecutions, setAutomationExecutions] = useState<any[]>([]);
  const [automationMessage, setAutomationMessage] = useState('');
  const [integrations, setIntegrations] = useState<any[]>([]);
  const [statuses, setStatuses] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [audits, setAudits] = useState<any[]>([]);
  const [newStatus, setNewStatus] = useState('');

  const [selectedUserId, setSelectedUserId] = useState<string>('');
  const [perms, setPerms] = useState<any[]>([]);
  const [permMsg, setPermMsg] = useState('');

  const load = async () => {
    const [a, i, s, u, au, ax] = await Promise.all([api.get('/automation'), api.get('/integrations'), api.get('/task-statuses'), api.get('/users'), api.get('/audit-logs'), api.get('/automation/executions')]);
    setAutomation(a); setIntegrations(i); setStatuses(s); setUsers(u); setAudits(au); setAutomationExecutions(ax);
    if (u.length > 0 && !selectedUserId) {
      const firstId = String(u[0].id);
      setSelectedUserId(firstId);
      setPerms(await api.get(`/permissions/${firstId}`));
    }
  };
  useEffect(() => { load(); }, []);

  const handleUserChange = async (uid: string) => {
    setSelectedUserId(uid);
    setPermMsg('');
    if (uid) setPerms(await api.get(`/permissions/${uid}`));
  };

  const togglePerm = (idx: number, field: 'can_view' | 'can_edit' | 'can_delete') => {
    const next = [...perms];
    next[idx] = { ...next[idx], [field]: !next[idx][field] };
    setPerms(next);
  };

  return (
    <div className="space-y-5">
      <div><h2 className="text-xl font-bold">Practice Settings &amp; Administration</h2><p className="text-sm text-slate-500">Staff Permissions Matrix, Automation, Integrations, Task Statuses, Users &amp; Audit Logs</p></div>
      <div className="flex flex-wrap gap-2 border-b border-slate-200">
        {(['permissions', 'automation', 'integrations', 'statuses', 'users', 'audits'] as const).map((t) => (
          <button key={t} onClick={() => setTab(t)} className={`px-4 py-2 text-xs font-medium capitalize border-b-2 ${tab === t ? 'border-brand-600 text-brand-600' : 'border-transparent text-slate-500'}`}>
            {t === 'permissions' ? 'Permissions Matrix' : t}
          </button>
        ))}
      </div>

      {tab === 'permissions' && (
        <div className="card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <select value={selectedUserId} onChange={(e) => handleUserChange(e.target.value)} className="input-field max-w-xs">
              {users.map((u) => <option key={u.id} value={u.id}>{u.first_name} {u.last_name} ({u.role}) — {u.email}</option>)}
            </select>
            <button onClick={async () => { await api.put(`/permissions/${selectedUserId}`, perms); setPermMsg('Permissions saved!'); }} className="btn-primary text-xs">Save Permissions</button>
          </div>
          {permMsg && <div className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-2.5">{permMsg}</div>}
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr><th className="px-4 py-2.5">Module</th><th className="px-4 py-2.5 text-center">Can View</th><th className="px-4 py-2.5 text-center">Can Edit</th><th className="px-4 py-2.5 text-center">Can Delete</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {perms.map((p, idx) => (
                <tr key={p.module_key}>
                  <td className="px-4 py-2.5 font-medium capitalize">{p.module_key}</td>
                  <td className="px-4 py-2.5 text-center"><input type="checkbox" checked={p.can_view} onChange={() => togglePerm(idx, 'can_view')} /></td>
                  <td className="px-4 py-2.5 text-center"><input type="checkbox" checked={p.can_edit} onChange={() => togglePerm(idx, 'can_edit')} /></td>
                  <td className="px-4 py-2.5 text-center"><input type="checkbox" checked={p.can_delete} onChange={() => togglePerm(idx, 'can_delete')} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'automation' && (
        <div className="space-y-4">
          <div className="card divide-y divide-slate-100">
            <div className="p-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100"><div><p className="font-semibold">Local reminder automation</p><p className="text-xs text-slate-500">Creates in-app reminders. No external mail or SMS is sent.</p></div><button className="btn-primary" onClick={async () => { const result = await api.post('/automation/run'); setAutomationMessage(`${result.notifications_created} reminders created; ${result.duplicates_skipped} duplicates skipped.`); load(); }}>Run reminders now</button></div>
          {automation.map((r) => (
            <div key={r.id} className="p-4 flex justify-between items-center text-sm">
              <div><p className="font-medium">{r.rule_label}</p><p className="text-xs text-slate-500">{r.days_before} days before deadline</p></div>
              <button onClick={async () => { await api.patch(`/automation/${r.id}?is_enabled=${!r.is_enabled}`); load(); }} className={`px-3 py-1 rounded text-xs font-medium ${r.is_enabled ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>{r.is_enabled ? 'Enabled' : 'Disabled'}</button>
            </div>
          ))}
          </div>
          {automationMessage && <p role="status" className="text-sm text-emerald-700">{automationMessage}</p>}
          <div className="card overflow-hidden"><div className="px-4 py-3 border-b border-slate-100 font-semibold text-sm">Recent reminder executions</div><div className="divide-y divide-slate-100">{automationExecutions.map((x) => <div key={x.id} className="p-3 text-xs flex justify-between"><span>{x.rule_key} · {x.entity_type} #{x.entity_id} · user #{x.user_id}</span><span>{x.run_date} · {x.result}</span></div>)}{automationExecutions.length === 0 && <p className="p-4 text-sm text-slate-500">No reminders have run yet.</p>}</div></div>
        </div>
      )}

      {tab === 'integrations' && (
        <div className="card divide-y divide-slate-100">
          {integrations.map((i) => (
            <div key={i.id} className="p-4 flex justify-between items-center text-sm">
              <div><p className="font-medium">{i.display_name}</p><p className="text-xs font-mono text-slate-500">{i.provider}</p></div>
              <StatusBadge status={i.status} />
            </div>
          ))}
        </div>
      )}

      {tab === 'statuses' && (
        <div className="space-y-4">
          <form onSubmit={async (e) => { e.preventDefault(); await api.post(`/task-statuses?name=${encodeURIComponent(newStatus)}`); setNewStatus(''); load(); }} className="card p-4 flex gap-3">
            <input required value={newStatus} onChange={(e) => setNewStatus(e.target.value)} placeholder="New Task Status (e.g. Partner Review)" className="input-field flex-1" />
            <button type="submit" className="btn-primary">Add Status</button>
          </form>
          <div className="card divide-y divide-slate-100">{statuses.map((s) => <div key={s.id} className="p-3.5 text-sm font-medium">{s.name}</div>)}</div>
        </div>
      )}

      {tab === 'users' && (
        <div className="card divide-y divide-slate-100">
          {users.map((u) => <div key={u.id} className="p-4 flex justify-between text-sm"><div><p className="font-medium">{u.first_name} {u.last_name}</p><p className="text-xs text-slate-500">{u.email}</p></div><span className="text-xs font-mono bg-slate-100 px-2 py-0.5 rounded">{u.role}</span></div>)}
        </div>
      )}

      {tab === 'audits' && (
        <div className="card overflow-hidden">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 uppercase text-slate-500"><tr><th className="p-3">Action</th><th className="p-3">Entity</th><th className="p-3">Timestamp</th></tr></thead>
            <tbody className="divide-y divide-slate-200">{audits.map((a) => <tr key={a.id}><td className="p-3 font-semibold">{a.action}</td><td className="p-3">{a.entity_type} #{a.entity_id || '—'}</td><td className="p-3 text-slate-500">{a.created_at}</td></tr>)}</tbody>
          </table>
        </div>
      )}
    </div>
  );
};
