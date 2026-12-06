import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { api } from '../../api/client';
import { Modal } from '../../components/ui/Modal';

export const TimeLogPage: React.FC = () => {
  const [logs, setLogs] = useState<any[]>([]);
  const [staff, setStaff] = useState<any[]>([]);
  const [clients, setClients] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ staff_id: '', client_id: '', log_date: new Date().toISOString().slice(0, 10), hours: 1.5, hourly_rate: 85, notes: '' });

  const load = async () => {
    const [l, s, c] = await Promise.all([api.get('/timelogs'), api.get('/staff'), api.get('/clients?view_mode=all')]);
    setLogs(l); setStaff(s); setClients(c.items || []);
  };
  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/timelogs', { ...form, staff_id: Number(form.staff_id), client_id: form.client_id ? Number(form.client_id) : null, hours: Number(form.hours), hourly_rate: Number(form.hourly_rate) });
    setModalOpen(false);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div><h2 className="text-xl font-bold">TimeLog & Live Team View</h2><p className="text-sm text-slate-500">Live staff activity status and billable hours tracking</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary"><Plus className="h-4 w-4" /> Log Time</button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {staff.map((s) => (
          <div key={s.id} className="card p-4 flex items-center justify-between">
            <div>
              <p className="font-semibold text-sm">{s.full_name}</p>
              <p className="text-xs text-slate-500">{s.current_task_label || s.job_title}</p>
            </div>
            <button onClick={async () => { await api.patch(`/staff/${s.id}/live-status?is_clocked_in=${!s.is_clocked_in}`); load(); }} className={`text-xs px-2.5 py-1 rounded-full font-medium ${s.is_clocked_in ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>
              {s.is_clocked_in ? 'Clocked In' : 'Offline'}
            </button>
          </div>
        ))}
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Date</th><th className="px-4 py-3">Notes</th><th className="px-4 py-3 text-right">Hours</th><th className="px-4 py-3 text-right">Rate (£)</th><th className="px-4 py-3 text-right">Value</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {logs.map((l) => (
              <tr key={l.id}><td className="px-4 py-3">{l.log_date}</td><td className="px-4 py-3">{l.notes || '—'}</td><td className="px-4 py-3 text-right">{l.hours}</td><td className="px-4 py-3 text-right">£{l.hourly_rate}</td><td className="px-4 py-3 text-right font-semibold">£{(l.hours * l.hourly_rate).toFixed(2)}</td></tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={modalOpen} title="Log Time" onClose={() => setModalOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <select required value={form.staff_id} onChange={(e) => setForm({ ...form, staff_id: e.target.value })} className="input-field"><option value="">Select Staff...</option>{staff.map((s) => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select>
          <select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="input-field"><option value="">Internal / Non-client</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select>
          <div className="grid grid-cols-2 gap-3">
            <input type="number" step="0.25" required value={form.hours} onChange={(e) => setForm({ ...form, hours: Number(e.target.value) })} className="input-field" placeholder="Hours" />
            <input type="number" required value={form.hourly_rate} onChange={(e) => setForm({ ...form, hourly_rate: Number(e.target.value) })} className="input-field" placeholder="Rate (£)" />
          </div>
          <input value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="input-field" placeholder="Work notes..." />
          <div className="flex justify-end gap-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Save TimeLog</button></div>
        </form>
      </Modal>
    </div>
  );
};
