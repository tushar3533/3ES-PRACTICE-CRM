import React, { useEffect, useState } from 'react';
import { Archive, Eye, Plus, Search, Upload } from 'lucide-react';
import { api } from '../../api/client';
import { Modal } from '../../components/ui/Modal';
import { StatusBadge } from '../../components/ui/StatusBadge';

const VIEWS = [
  { key: 'all', label: 'Client List' },
  { key: 'prospects', label: 'Prospects' },
  { key: 'portal', label: 'People [Portal]' },
  { key: 'missing_data', label: 'Missing Data' },
  { key: 'urgent_notes', label: 'Urgent Notes' },
  { key: 'archived', label: 'No Longer Client' },
];

export const ClientsPage: React.FC = () => {
  const [viewMode, setViewMode] = useState('all');
  const [items, setItems] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [summaryData, setSummaryData] = useState<any>(null);
  const [summaryOpen, setSummaryOpen] = useState(false);
  const [form, setForm] = useState({
    client_code: '',
    company_name: '',
    contact_name: '',
    email: '',
    phone: '',
    client_type: 'private_limited_company',
    company_number: '',
    utr_number: '',
    status: 'active',
    missing_data_notes: '',
    urgent_notes: '',
    create_portal_user: false,
    portal_password: '',
  });

  const load = async () => {
    const qs = new URLSearchParams({ view_mode: viewMode });
    if (search) qs.set('search', search);
    const res = await api.get(`/clients?${qs.toString()}`);
    setItems(res.items || []);
  };

  useEffect(() => { load(); }, [viewMode]);

  const handleImportCsv = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    const fd = new FormData();
    fd.append('file', f);
    await api.post('/clients/import-csv', fd);
    load();
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/clients', form);
    setModalOpen(false);
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Clients & Prospects</h2>
          <p className="text-sm text-slate-500">UK entities, portal registration, missing data, urgent notes, and archived clients</p>
        </div>
        <div className="flex gap-2">
          <label className="btn-secondary cursor-pointer">
            <Upload className="h-4 w-4" /> Import CSV
            <input type="file" accept=".csv" className="hidden" onChange={handleImportCsv} />
          </label>
          <button onClick={() => setModalOpen(true)} className="btn-primary"><Plus className="h-4 w-4" /> New Client</button>
        </div>
      </div>

      <div className="flex flex-wrap gap-1 border-b border-slate-200">
        {VIEWS.map((v) => (
          <button key={v.key} onClick={() => setViewMode(v.key)} className={`px-3.5 py-2 text-xs font-medium border-b-2 ${viewMode === v.key ? 'border-brand-600 text-brand-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}>
            {v.label}
          </button>
        ))}
      </div>

      <div className="card p-3 flex gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 absolute left-3 top-2.5 text-slate-400" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && load()} placeholder="Search company, contact, code, email..." className="input-field pl-9" />
        </div>
        <button onClick={load} className="btn-secondary">Search</button>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Code</th><th className="px-4 py-3">Company / Contact</th><th className="px-4 py-3">Entity</th><th className="px-4 py-3">Co. No / UTR</th><th className="px-4 py-3">Status</th><th className="px-4 py-3 text-right">Actions</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {items.length === 0 ? <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-500">No clients in this view.</td></tr> : items.map((c) => (
              <tr key={c.id} className="hover:bg-slate-50">
                <td className="px-4 py-3 font-mono text-xs">{c.client_code}</td>
                <td className="px-4 py-3 cursor-pointer" onClick={async () => { setSummaryOpen(true); setSummaryData(await api.get(`/clients/${c.id}/summary`)); }}>
                  <p className="font-medium text-brand-700 hover:underline">{c.company_name}</p>
                  <p className="text-xs text-slate-500">{c.contact_name} · {c.email}</p>
                </td>
                <td className="px-4 py-3 capitalize text-xs">{c.client_type.replace(/_/g, ' ')}</td>
                <td className="px-4 py-3 font-mono text-xs">{c.company_number || '—'} / {c.utr_number || '—'}</td>
                <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                <td className="px-4 py-3 text-right space-x-2">
                  <button onClick={async () => { setSummaryOpen(true); setSummaryData(await api.get(`/clients/${c.id}/summary`)); }} className="text-slate-600 hover:text-brand-600"><Eye className="h-4 w-4 inline" /></button>
                  {c.status !== 'archived' && <button onClick={async () => { await api.del(`/clients/${c.id}`); load(); }} className="text-slate-500 hover:text-rose-600"><Archive className="h-4 w-4 inline" /></button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={summaryOpen} title={summaryData ? `Client 360° — ${summaryData.client.company_name}` : 'Loading...'} onClose={() => setSummaryOpen(false)}>
        {summaryData && (
          <div className="space-y-3 text-xs">
            <p><strong>Contact:</strong> {summaryData.client.contact_name} ({summaryData.client.email})</p>
            <p><strong>Workflows:</strong> {summaryData.workflows.length} | <strong>Tasks:</strong> {summaryData.tasks.length} | <strong>HMRC Deadlines:</strong> {summaryData.hmrc.length} | <strong>Xero Invoices:</strong> {summaryData.invoices.length}</p>
            {summaryData.client.missing_data_notes && <div className="p-2 bg-amber-50 border border-amber-200 rounded">Missing Data: {summaryData.client.missing_data_notes}</div>}
            {summaryData.client.urgent_notes && <div className="p-2 bg-rose-50 border border-rose-200 rounded">Urgent Note: {summaryData.client.urgent_notes}</div>}
          </div>
        )}
      </Modal>

      <Modal open={modalOpen} title="Create New Client" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input required value={form.client_code} onChange={(e) => setForm({ ...form, client_code: e.target.value })} className="input-field" placeholder="Code (e.g. CL-101)" />
            <select value={form.client_type} onChange={(e) => setForm({ ...form, client_type: e.target.value })} className="input-field">
              <option value="private_limited_company">Private Limited Company</option>
              <option value="sole_trader">Sole Trader</option>
              <option value="partnership">Partnership</option>
              <option value="charity">Charity</option>
              <option value="individual">Individual</option>
            </select>
          </div>
          <input required value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} className="input-field" placeholder="Company / Legal Name" />
          <div className="grid grid-cols-2 gap-3">
            <input required value={form.contact_name} onChange={(e) => setForm({ ...form, contact_name: e.target.value })} className="input-field" placeholder="Primary Contact" />
            <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="input-field" placeholder="Email" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <input value={form.company_number} onChange={(e) => setForm({ ...form, company_number: e.target.value })} className="input-field" placeholder="Companies House No." />
            <input value={form.utr_number} onChange={(e) => setForm({ ...form, utr_number: e.target.value })} className="input-field" placeholder="HMRC UTR" />
          </div>
          <label className="flex items-center gap-2 text-xs font-medium"><input type="checkbox" checked={form.create_portal_user} onChange={(e) => setForm({ ...form, create_portal_user: e.target.checked })} /> Provision Client Portal Login</label>
          {form.create_portal_user && <input type="password" required minLength={8} value={form.portal_password} onChange={(e) => setForm({ ...form, portal_password: e.target.value })} className="input-field" placeholder="Portal password (min 8 chars)" />}
          <div className="flex justify-end gap-2 pt-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Create Client</button></div>
        </form>
      </Modal>
    </div>
  );
};
