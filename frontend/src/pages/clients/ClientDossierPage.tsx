import React, { useEffect, useMemo, useState } from 'react';
import { Save, Trash2 } from 'lucide-react';
import { api } from '../../api/client';

const SECTIONS = [
  ['client_internal', 'Internal notes'], ['company_details', 'Company details'], ['income_details', 'Income details'],
  ['previous_accountant', 'Previous accountant'], ['other_details', 'Other details'], ['service_required', 'Services required'],
  ['client_registration', 'Client registration'], ['account_and_return', 'Accounts and returns'], ['confirmation_statement', 'Confirmation statement'],
  ['vat_details', 'VAT'], ['paye_details', 'PAYE'], ['staff_tasks', 'Staff allocation'], ['staff_tasks_monitor', 'Task monitoring'],
  ['agent_authorization', 'Agent authorisation'], ['management_account', 'Management accounts'], ['cis', 'CIS'],
  ['custom_fields', 'Custom fields'], ['missing_data', 'Missing data'], ['charity_account_and_return', 'Charity accounts and returns'],
  ['ct600_return', 'Corporation tax (CT600)'], ['business_details', 'Business details'], ['charity_details', 'Charity details'],
  ['custom_service_data', 'Custom service data'], ['custom_service_tasks', 'Custom service tasks'],
] as const;

type SectionRecord = { id: number; section_key: string; data: Record<string, unknown>; status: string };

export const ClientDossierPage: React.FC = () => {
  const [clients, setClients] = useState<any[]>([]);
  const [clientId, setClientId] = useState<number | ''>('');
  const [active, setActive] = useState<string>(SECTIONS[0][0]);
  const [records, setRecords] = useState<Record<string, SectionRecord>>({});
  const [fields, setFields] = useState<Array<{ key: string; value: string }>>([]);
  const [status, setStatus] = useState('draft');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const title = useMemo(() => SECTIONS.find(([key]) => key === active)?.[1] || active, [active]);

  useEffect(() => {
    api.get('/clients?page_size=100').then((res) => {
      setClients(res.items || []);
      if (res.items?.length) setClientId(res.items[0].id);
    }).catch((e) => setNotice(e.message));
  }, []);

  const load = async () => {
    if (!clientId) return;
    setBusy(true);
    try {
      const list: SectionRecord[] = await api.get(`/clients/${clientId}/sections`);
      const map = Object.fromEntries(list.map((r) => [r.section_key, r]));
      setRecords(map);
      const record = map[active];
      setFields(Object.entries(record?.data || {}).map(([key, value]) => ({ key, value: typeof value === 'string' ? value : JSON.stringify(value) })));
      setStatus(record?.status || 'draft');
      setNotice('');
    } catch (e: any) { setNotice(e.message); }
    finally { setBusy(false); }
  };

  useEffect(() => { load(); }, [clientId, active]);

  const save = async () => {
    if (!clientId) return;
    const data: Record<string, unknown> = {};
    for (const field of fields) {
      const key = field.key.trim();
      if (!key) continue;
      try { data[key] = JSON.parse(field.value); }
      catch { data[key] = field.value; }
    }
    setBusy(true);
    try {
      await api.put(`/clients/${clientId}/sections/${active}`, { data, status });
      setNotice(`${title} saved.`);
      await load();
    } catch (e: any) { setNotice(e.message); }
    finally { setBusy(false); }
  };

  const remove = async () => {
    if (!clientId || !records[active]) return;
    setBusy(true);
    try {
      await api.del(`/clients/${clientId}/sections/${active}`);
      setFields([]); setStatus('draft'); setNotice(`${title} removed.`); await load();
    } catch (e: any) { setNotice(e.message); }
    finally { setBusy(false); }
  };

  return <div className="space-y-5">
    <div><h2 className="text-xl font-bold text-slate-900">Client onboarding and compliance dossier</h2><p className="text-sm text-slate-500">Maintain the client form sections used across the original onboarding and statutory workflow.</p></div>
    <div className="card p-4 flex flex-wrap items-end gap-4">
      <label className="block text-xs font-semibold text-slate-600">Client<select className="input-field mt-1 min-w-72" value={clientId} onChange={(e) => setClientId(Number(e.target.value))}><option value="">Select client</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select></label>
      <label className="block text-xs font-semibold text-slate-600">Section status<select className="input-field mt-1" value={status} onChange={(e) => setStatus(e.target.value)}><option value="draft">Draft</option><option value="in_progress">In progress</option><option value="needs_review">Needs review</option><option value="complete">Complete</option></select></label>
      <div className="text-xs text-slate-500">{records[active] ? 'Saved record' : 'Not saved yet'}</div>
    </div>
    <div className="grid gap-5 xl:grid-cols-[250px_1fr]">
      <nav className="card p-2 grid grid-cols-2 gap-1 xl:block xl:space-y-1">{SECTIONS.map(([key, label]) => <button key={key} onClick={() => setActive(key)} className={`w-full rounded-lg px-3 py-2 text-left text-xs ${active === key ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'}`}>{label}{records[key] && <span className="float-right opacity-70">✓</span>}</button>)}</nav>
      <section className="card p-5 space-y-4">
        <div><h3 className="font-bold text-slate-900">{title}</h3><p className="text-xs text-slate-500 mt-1">Fields are stored against this client and section, with practice access controls and an audit entry.</p></div>
        {fields.length === 0 && <p className="rounded-lg bg-slate-50 p-4 text-sm text-slate-500">No saved fields in this section. Add fields to record source-specific details.</p>}
        {fields.map((field, index) => <div key={index} className="grid gap-2 sm:grid-cols-[minmax(160px,1fr)_2fr_auto]">
          <input aria-label="Field name" className="input-field" placeholder="Field name" value={field.key} onChange={(e) => setFields(fields.map((f, i) => i === index ? { ...f, key: e.target.value } : f))} />
          <textarea aria-label={`${field.key || 'Field'} value`} className="input-field min-h-10" rows={2} placeholder="Value" value={field.value} onChange={(e) => setFields(fields.map((f, i) => i === index ? { ...f, value: e.target.value } : f))} />
          <button aria-label="Remove field" className="btn-secondary self-start" onClick={() => setFields(fields.filter((_, i) => i !== index))}><Trash2 className="h-4 w-4" /></button>
        </div>)}
        <div className="flex flex-wrap justify-between gap-2 border-t border-slate-100 pt-4">
          <button className="btn-secondary" disabled={busy || !clientId} onClick={() => setFields([...fields, { key: '', value: '' }])}>Add field</button>
          <div className="flex gap-2"><button className="btn-secondary" disabled={busy || !records[active]} onClick={remove}>Delete section</button><button className="btn-primary" disabled={busy || !clientId} onClick={save}><Save className="h-4 w-4" />{busy ? 'Saving…' : 'Save section'}</button></div>
        </div>
        {notice && <p role="status" className="text-sm text-slate-600">{notice}</p>}
      </section>
    </div>
  </div>;
};
