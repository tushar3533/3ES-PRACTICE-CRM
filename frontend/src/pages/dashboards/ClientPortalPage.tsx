import React, { useEffect, useState } from 'react';
import { Download, Pencil, Save, Upload, X } from 'lucide-react';
import { api, getToken } from '../../api/client';
import { StatCard } from '../../components/ui/StatCard';
import { StatusBadge } from '../../components/ui/StatusBadge';

const PORTAL_SECTIONS = [
  { key: 'company_details', label: 'Company details', fields: ['registered_address', 'trading_name', 'incorporation_date', 'director_names'] },
  { key: 'client_registration', label: 'Registration', fields: ['company_number', 'utr_number', 'vat_number', 'registration_date'] },
  { key: 'vat_details', label: 'VAT', fields: ['vat_number', 'registration_date', 'scheme', 'filing_frequency', 'next_return_due'] },
  { key: 'paye_details', label: 'PAYE', fields: ['paye_reference', 'accounts_office_reference', 'pay_frequency', 'employees_count'] },
  { key: 'account_and_return', label: 'Accounts and returns', fields: ['accounting_period_end', 'accounts_due_date', 'corporation_tax_due_date', 'return_status'] },
];

export const ClientPortalPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState<any>({});
  const [portalRecords, setPortalRecords] = useState<Record<string, any>>({});
  const [portalSection, setPortalSection] = useState(PORTAL_SECTIONS[0].key);
  const [portalData, setPortalData] = useState<Record<string, any>>({});
  const [portalStatus, setPortalStatus] = useState('draft');
  const [portalMessage, setPortalMessage] = useState('');
  const [uploadTitle, setUploadTitle] = useState('');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const load = () => api.get('/dashboards/client-portal').then(async (value) => { setData(value); setForm(value.client || {}); const sections = await api.get(`/clients/${value.client.id}/sections`); setPortalRecords(Object.fromEntries(sections.map((x: any) => [x.section_key, x]))); }).catch(() => {});
  useEffect(() => { load(); }, []);
  useEffect(() => { const record = portalRecords[portalSection]; setPortalData(record?.data || {}); setPortalStatus(record?.status || 'draft'); }, [portalRecords, portalSection]);
  if (!data) return <div className="text-sm text-slate-500">Loading Client Portal...</div>;

  const dl = async (id: number, name: string) => {
    const res = await fetch(`/api/v1/documents/${id}/download`, { headers: { Authorization: `Bearer ${getToken()}` } });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = name; a.click();
    URL.revokeObjectURL(url);
  };

  const saveDetails = async () => {
    setSaving(true); setError('');
    try {
      await api.patch('/dashboards/client-portal/company-details', {
        company_name: form.company_name,
        contact_name: form.contact_name,
        email: form.email,
        phone: form.phone || null,
        company_number: form.company_number || null,
        utr_number: form.utr_number || null,
        vat_number: form.vat_number || null,
      });
      await load(); setEditing(false);
    } catch (e: any) { setError(e.message || 'Unable to update company details'); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Client Portal — {data.client?.company_name || 'Overview'}</h2>
        <div className="flex flex-wrap items-center gap-3">
          <p className="text-sm text-slate-500">Company No: {data.client?.company_number || '—'} · UTR: {data.client?.utr_number || '—'} · VAT: {data.client?.vat_number || '—'}</p>
          {!editing && <button onClick={() => { setForm({ ...data.client }); setEditing(true); }} className="btn-secondary text-xs py-1.5 px-2.5"><Pencil className="h-3.5 w-3.5" /> Edit details</button>}
        </div>
      </div>
      {editing && <div className="card p-5 space-y-4">
        <div className="flex items-center justify-between"><h3 className="text-sm font-semibold">Company details</h3><button onClick={() => setEditing(false)} className="text-slate-400 hover:text-slate-700"><X className="h-4 w-4" /></button></div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {[['company_name', 'Company name'], ['contact_name', 'Primary contact'], ['email', 'Email'], ['phone', 'Phone'], ['company_number', 'Company number'], ['utr_number', 'UTR number'], ['vat_number', 'VAT number']].map(([key, label]) => <label key={key} className="text-xs font-medium text-slate-600">{label}<input value={form[key] || ''} onChange={(e) => setForm({ ...form, [key]: e.target.value })} className="input-field mt-1" /></label>)}
        </div>
        {error && <p className="text-sm text-rose-600">{error}</p>}
        <button disabled={saving} onClick={saveDetails} className="btn-primary text-sm"><Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save details'}</button>
      </div>}
      <section className="card p-5 space-y-4">
        <div><h3 className="font-semibold">Complete your CRM forms</h3><p className="text-xs text-slate-500 mt-1">Update registration and compliance details for your practice to review.</p></div>
        <div className="flex flex-wrap gap-2">{PORTAL_SECTIONS.map((item) => <button key={item.key} onClick={() => setPortalSection(item.key)} className={`rounded-lg px-3 py-2 text-xs font-medium ${portalSection === item.key ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600'}`}>{item.label}</button>)}</div>
        <div className="grid gap-3 md:grid-cols-2">{Array.from(new Set([...(PORTAL_SECTIONS.find((x) => x.key === portalSection)?.fields || []), ...Object.keys(portalData)])).map((key) => <label key={key} className="text-xs font-medium text-slate-600">{key.replace(/_/g, ' ')}<input className="input-field mt-1" value={String(portalData[key] ?? '')} onChange={(e) => setPortalData({ ...portalData, [key]: e.target.value })} /></label>)}</div>
        <div className="flex flex-wrap items-center justify-between gap-3"><button className="btn-secondary text-xs" onClick={() => { const key = window.prompt('Field name'); if (key?.trim()) setPortalData({ ...portalData, [key.trim()]: '' }); }}>Add detail</button><div className="flex items-center gap-2"><select className="input-field text-xs" value={portalStatus} onChange={(e) => setPortalStatus(e.target.value)}><option value="draft">Draft</option><option value="in_progress">In progress</option><option value="complete">Complete</option><option value="needs_review">Needs review</option></select><button className="btn-primary text-xs" onClick={async () => { try { await api.put(`/clients/${data.client.id}/sections/${portalSection}`, { data: portalData, status: portalStatus }); setPortalMessage('Details saved for practice review.'); await load(); } catch (e: any) { setPortalMessage(e.message); } }}>Save form</button></div></div>
        {portalMessage && <p role="status" className="text-xs text-slate-600">{portalMessage}</p>}
      </section>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="HMRC Deadlines" value={data.kpis.upcoming_deadlines} />
        <StatCard label="Tax Liabilities" value={`£${data.kpis.tax_liabilities_gbp.toLocaleString()}`} accent="bg-rose-50 text-rose-700" />
        <StatCard label="Invoices Due" value={`£${data.kpis.invoices_due_gbp.toLocaleString()}`} accent="bg-amber-50 text-amber-700" />
        <StatCard label="Shared Documents" value={data.kpis.shared_documents} accent="bg-emerald-50 text-emerald-700" />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200"><h3 className="text-sm font-semibold">Deadlines & Tax Liabilities</h3></div>
          <div className="divide-y divide-slate-100">
            {data.deadlines.map((d: any) => (
              <div key={d.id} className="px-5 py-3 flex justify-between text-sm">
                <div><p className="font-medium">{d.tax_type}</p><p className="text-xs text-slate-500">Due {d.due_date} · £{d.amount_due.toLocaleString()}</p></div>
                <StatusBadge status={d.filing_status} />
              </div>
            ))}
          </div>
        </div>
        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200"><h3 className="text-sm font-semibold">Documents & Terms</h3></div>
          <div className="divide-y divide-slate-100">
            {data.documents.map((doc: any) => (
              <div key={doc.id} className="px-5 py-3 flex justify-between items-center text-sm">
                <div><p className="font-medium">{doc.title}</p><p className="text-xs text-slate-500">{doc.doc_type} · {doc.is_signed ? 'Signed' : 'Unsigned'}</p></div>
                <button onClick={() => dl(doc.id, doc.file_name)} className="btn-secondary text-xs py-1 px-2.5"><Download className="h-3.5 w-3.5" /> Download</button>
              </div>
            ))}
          </div>
        </div>
      </div>
      <form onSubmit={async (e) => { e.preventDefault(); if (!uploadFile) return; const fd = new FormData(); fd.append('file', uploadFile); fd.append('title', uploadTitle); fd.append('doc_type', 'client_upload'); fd.append('is_portal_visible', 'true'); try { await api.post('/documents', fd); setUploadTitle(''); setUploadFile(null); await load(); setPortalMessage('Document uploaded to your practice.'); } catch (e: any) { setPortalMessage(e.message); } }} className="card p-5 flex flex-wrap items-center gap-3">
        <div className="mr-auto"><h3 className="font-semibold">Share a document with your practice</h3><p className="text-xs text-slate-500">Files are stored locally and visible to your authorised practice team.</p></div>
        <input required className="input-field max-w-xs" placeholder="Document title" value={uploadTitle} onChange={(e) => setUploadTitle(e.target.value)} />
        <input required type="file" onChange={(e) => setUploadFile(e.target.files?.[0] || null)} />
        <button className="btn-primary"><Upload className="h-4 w-4" />Upload</button>
      </form>
    </div>
  );
};
