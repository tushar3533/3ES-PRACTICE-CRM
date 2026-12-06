import React, { useEffect, useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { api } from '../../api/client';

export const ClientServicesPage: React.FC = () => {
  const [clients, setClients] = useState<any[]>([]);
  const [services, setServices] = useState<any[]>([]);
  const [staff, setStaff] = useState<any[]>([]);
  const [allocations, setAllocations] = useState<any[]>([]);
  const [clientId, setClientId] = useState<number | ''>('');
  const [form, setForm] = useState({ service_id: '', assigned_staff_id: '', fee: '', frequency: 'annual', target_days: '', notes: '' });
  const [catalog, setCatalog] = useState({ name: '', slug: '', default_fee: '0' });
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const load = async () => {
    const [c, sv, st] = await Promise.all([api.get('/clients?page_size=100'), api.get('/services'), api.get('/staff')]);
    setClients(c.items || []); setServices(sv); setStaff(st);
    if (!clientId && c.items?.length) setClientId(c.items[0].id);
  };
  const loadAllocations = async () => { if (clientId) setAllocations(await api.get(`/clients/${clientId}/services?include_disabled=true`)); };
  useEffect(() => { load().catch((e) => setError(e.message)); }, []);
  useEffect(() => { loadAllocations().catch((e) => setError(e.message)); }, [clientId]);

  const addAllocation = async (e: React.FormEvent) => {
    e.preventDefault(); setError(''); setMessage('');
    try {
      await api.post(`/clients/${clientId}/services`, { service_id: Number(form.service_id), assigned_staff_id: form.assigned_staff_id ? Number(form.assigned_staff_id) : null, fee: Number(form.fee), frequency: form.frequency, target_days: form.target_days ? Number(form.target_days) : null, notes: form.notes || null, is_enabled: true });
      setMessage('Service allocated to the client.'); setForm({ service_id: '', assigned_staff_id: '', fee: '', frequency: 'annual', target_days: '', notes: '' }); await loadAllocations();
    } catch (e: any) { setError(e.message); }
  };

  const addService = async (e: React.FormEvent) => {
    e.preventDefault(); setError(''); setMessage('');
    try { await api.post('/services', { ...catalog, default_fee: Number(catalog.default_fee) }); setCatalog({ name: '', slug: '', default_fee: '0' }); setMessage('Service added to the catalogue.'); await load(); }
    catch (e: any) { setError(e.message); }
  };

  const updateAllocation = async (row: any, changes: Record<string, unknown>) => {
    try { await api.patch(`/clients/services/allocations/${row.id}`, { service_id: row.service_id, assigned_staff_id: row.assigned_staff_id, fee: row.fee, frequency: row.frequency, is_enabled: row.is_enabled, target_days: row.target_days, notes: row.notes, ...changes }); await loadAllocations(); }
    catch (e: any) { setError(e.message); }
  };

  return <div className="space-y-5">
    <div><h2 className="text-xl font-bold">Client services and allocation</h2><p className="text-sm text-slate-500">Allocate practice services, fees, frequency, target dates and responsible staff to each client.</p></div>
    <div className="card p-4"><label className="text-xs font-semibold text-slate-600">Client<select className="input-field mt-1 max-w-xl" value={clientId} onChange={(e) => setClientId(Number(e.target.value))}><option value="">Select client</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select></label></div>
    <form onSubmit={addAllocation} className="card p-5 grid gap-3 md:grid-cols-3">
      <h3 className="md:col-span-3 font-bold">Allocate a service</h3>
      <select required className="input-field" value={form.service_id} onChange={(e) => { const selected = services.find((s) => String(s.id) === e.target.value); setForm({ ...form, service_id: e.target.value, fee: selected ? String(selected.default_fee) : '' }); }}><option value="">Choose service</option>{services.map((s) => <option key={s.id} value={s.id}>{s.name} (default £{s.default_fee})</option>)}</select>
      <input required type="number" min="0" step="0.01" className="input-field" placeholder="Agreed fee (£)" value={form.fee} onChange={(e) => setForm({ ...form, fee: e.target.value })} />
      <select className="input-field" value={form.assigned_staff_id} onChange={(e) => setForm({ ...form, assigned_staff_id: e.target.value })}><option value="">No staff assigned</option>{staff.map((s) => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select>
      <select className="input-field" value={form.frequency} onChange={(e) => setForm({ ...form, frequency: e.target.value })}><option value="one_off">One off</option><option value="monthly">Monthly</option><option value="quarterly">Quarterly</option><option value="annual">Annual</option><option value="ad_hoc">Ad hoc</option></select>
      <input type="number" min="0" max="3650" className="input-field" placeholder="Target days" value={form.target_days} onChange={(e) => setForm({ ...form, target_days: e.target.value })} />
      <input className="input-field" placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
      <button disabled={!clientId} className="btn-primary md:col-span-3 justify-self-end"><Plus className="h-4 w-4" />Allocate service</button>
    </form>
    <div className="card overflow-hidden"><div className="px-5 py-4 border-b border-slate-100 font-bold">Allocated services</div><div className="divide-y divide-slate-100">{allocations.map((row) => <div key={row.id} className="p-4 flex flex-wrap items-center justify-between gap-3"><div><p className="font-semibold">{row.service_name}</p><p className="text-xs text-slate-500">£{Number(row.fee).toFixed(2)} · {row.frequency} · {row.assigned_staff_name || 'Unassigned'}{row.target_days != null ? ` · ${row.target_days} target days` : ''}</p>{row.notes && <p className="text-xs text-slate-500 mt-1">{row.notes}</p>}</div><div className="flex items-center gap-2"><button className={`rounded px-3 py-1.5 text-xs ${row.is_enabled ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`} onClick={() => updateAllocation(row, { is_enabled: !row.is_enabled })}>{row.is_enabled ? 'Enabled' : 'Disabled'}</button><button className="text-rose-600 p-2" aria-label="Delete allocation" onClick={async () => { await api.del(`/clients/services/allocations/${row.id}`); await loadAllocations(); }}><Trash2 className="h-4 w-4" /></button></div></div>)}{allocations.length === 0 && <p className="p-5 text-sm text-slate-500">No service allocations for this client.</p>}</div></div>
    <form onSubmit={addService} className="card p-5 grid gap-3 md:grid-cols-[2fr_1fr_1fr_auto]"><h3 className="md:col-span-4 font-bold">Add a practice service to the catalogue</h3><input required className="input-field" placeholder="Service name" value={catalog.name} onChange={(e) => setCatalog({ ...catalog, name: e.target.value })} /><input required className="input-field" placeholder="Service code" value={catalog.slug} onChange={(e) => setCatalog({ ...catalog, slug: e.target.value.toLowerCase().replace(/\s+/g, '-') })} /><input required type="number" min="0" step="0.01" className="input-field" placeholder="Default fee" value={catalog.default_fee} onChange={(e) => setCatalog({ ...catalog, default_fee: e.target.value })} /><button className="btn-secondary">Add service</button></form>
    {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}{message && <p role="status" className="text-sm text-emerald-700">{message}</p>}
  </div>;
};
