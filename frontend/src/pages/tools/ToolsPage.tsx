import React, { useEffect, useState } from 'react';
import { Trash2 } from 'lucide-react';
import { api } from '../../api/client';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const ToolsPage: React.FC = () => {
  const [tab, setTab] = useState<'ch' | 'meetings' | 'profitability' | 'fields'>('ch');
  const [chChanges, setChChanges] = useState<any[]>([]);
  const [meetings, setMeetings] = useState<any[]>([]);
  const [profit, setProfit] = useState<any[]>([]);
  const [fields, setFields] = useState<any[]>([]);
  const [mForm, setMForm] = useState({ title: '', meeting_at: new Date(Date.now() + 86400000).toISOString().slice(0, 16), phone_number: '' });
  const [fLabel, setFLabel] = useState('');

  const load = async () => {
    const [c, m, p, f] = await Promise.all([
      api.get('/tools/ch-changes'),
      api.get('/tools/meetings'),
      api.get('/profitability'),
      api.get('/tools/custom-fields'),
    ]);
    setChChanges(c); setMeetings(m); setProfit(p); setFields(f);
  };
  useEffect(() => { load(); }, []);

  return (
    <div className="space-y-5">
      <div><h2 className="text-xl font-bold">Practice Tools</h2><p className="text-sm text-slate-500">Approve CH Changes, SMS Meeting Reminders, Client Profitability, and Custom Fields</p></div>
      <div className="flex flex-wrap gap-2 border-b border-slate-200">
        {[
          { k: 'ch', l: 'Approve CH Changes' },
          { k: 'meetings', l: 'SMS Meeting Reminders' },
          { k: 'profitability', l: 'Client Profitability' },
          { k: 'fields', l: 'Manage Custom Fields' },
        ].map((t: any) => (
          <button key={t.k} onClick={() => setTab(t.k)} className={`px-4 py-2 text-xs font-medium border-b-2 ${tab === t.k ? 'border-brand-600 text-brand-600' : 'border-transparent text-slate-500'}`}>{t.l}</button>
        ))}
      </div>

      {tab === 'ch' && (
        <div className="card divide-y divide-slate-100">
          {chChanges.length === 0 ? <p className="p-5 text-sm text-slate-500">No pending Companies House changes.</p> : chChanges.map((ch) => (
            <div key={ch.id} className="p-4 flex justify-between items-center text-sm">
              <div><p className="font-semibold">{ch.field_name}</p><p className="text-xs text-slate-500">{ch.old_value} → <span className="text-slate-900 font-medium">{ch.new_value}</span></p></div>
              <div className="flex items-center gap-2">
                <StatusBadge status={ch.approval_status} />
                {ch.approval_status === 'pending' && (
                  <>
                    <button onClick={async () => { await api.patch(`/tools/ch-changes/${ch.id}?approval_status=approved`); load(); }} className="btn-secondary text-xs py-1 px-2">Approve</button>
                    <button onClick={async () => { await api.patch(`/tools/ch-changes/${ch.id}?approval_status=rejected`); load(); }} className="btn-danger text-xs py-1 px-2">Reject</button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'meetings' && (
        <div className="space-y-4">
          <form onSubmit={async (e) => { e.preventDefault(); await api.post('/tools/meetings', mForm); setMForm({ ...mForm, title: '', phone_number: '' }); load(); }} className="card p-4 flex flex-wrap gap-3">
            <input required value={mForm.title} onChange={(e) => setMForm({ ...mForm, title: e.target.value })} placeholder="Meeting title" className="input-field flex-1" />
            <input type="datetime-local" required value={mForm.meeting_at} onChange={(e) => setMForm({ ...mForm, meeting_at: e.target.value })} className="input-field w-52" />
            <input value={mForm.phone_number} onChange={(e) => setMForm({ ...mForm, phone_number: e.target.value })} placeholder="SMS Phone" className="input-field w-40" />
            <button type="submit" className="btn-primary">Schedule SMS</button>
          </form>
          <div className="card divide-y divide-slate-100">
            {meetings.map((m) => (
              <div key={m.id} className="p-4 flex justify-between text-sm"><div><p className="font-medium">{m.title}</p><p className="text-xs text-slate-500">{m.meeting_at} · {m.phone_number || '—'}</p></div><div className="flex items-center gap-2"><StatusBadge status={m.sms_status} /><button onClick={async () => { await api.del(`/tools/meetings/${m.id}`); load(); }} className="text-rose-600"><Trash2 className="h-4 w-4" /></button></div></div>
            ))}
          </div>
        </div>
      )}

      {tab === 'profitability' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-4 py-3">Client</th><th className="px-4 py-3 text-right">Hours</th><th className="px-4 py-3 text-right">Time Cost</th><th className="px-4 py-3 text-right">Invoiced</th><th className="px-4 py-3 text-right">Profit (£)</th></tr></thead>
            <tbody className="divide-y divide-slate-200">
              {profit.map((r) => (
                <tr key={r.client_id}><td className="px-4 py-3 font-medium">{r.company_name}</td><td className="px-4 py-3 text-right">{r.hours_logged}</td><td className="px-4 py-3 text-right">£{r.time_cost_gbp.toFixed(2)}</td><td className="px-4 py-3 text-right">£{r.invoiced_gbp.toFixed(2)}</td><td className={`px-4 py-3 text-right font-bold ${r.profit_gbp >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>£{r.profit_gbp.toFixed(2)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'fields' && (
        <div className="space-y-4">
          <form onSubmit={async (e) => { e.preventDefault(); await api.post(`/tools/custom-fields?field_label=${encodeURIComponent(fLabel)}`); setFLabel(''); load(); }} className="card p-4 flex gap-3">
            <input required value={fLabel} onChange={(e) => setFLabel(e.target.value)} placeholder="New custom field label (e.g. HMRC Agent Code)" className="input-field flex-1" />
            <button type="submit" className="btn-primary">Add Field</button>
          </form>
          <div className="card divide-y divide-slate-100">
            {fields.map((f) => <div key={f.id} className="p-4 flex justify-between text-sm"><span className="font-medium">{f.field_label}</span><span className="text-xs text-slate-500">{f.entity_type} · {f.field_type}</span></div>)}
          </div>
        </div>
      )}
    </div>
  );
};
