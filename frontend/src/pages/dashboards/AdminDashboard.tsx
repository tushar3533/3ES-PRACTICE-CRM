import React, { useEffect, useState } from 'react';
import { Building2, Database, Receipt, Users } from 'lucide-react';
import { api } from '../../api/client';
import { StatCard } from '../../components/ui/StatCard';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const AdminDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [demoResult, setDemoResult] = useState<any>(null);
  const [importResult, setImportResult] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  const load = () => api.get('/dashboards/admin').then(setData).catch(() => {});
  useEffect(() => { load(); }, []);

  if (!data) return <div className="text-sm text-slate-500">Loading Admin Dashboard...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Admin Control Center</h2>
          <p className="text-sm text-slate-500">Multi-practice directory, billing (£ GBP), legacy SQL import &amp; demo controls</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            disabled={busy}
            onClick={async () => { setBusy(true); setImportResult(await api.post('/admin/import-legacy-sql')); setBusy(false); load(); }}
            className="btn-secondary"
          >
            <Database className="h-4 w-4" /> Import Legacy Laravel SQL
          </button>
          {!data.demo_mode_active ? (
            <button disabled={busy} onClick={async () => { setBusy(true); setDemoResult(await api.post('/admin/demo-seed')); setBusy(false); load(); }} className="btn-primary">
              Load UK Demo Data
            </button>
          ) : (
            <button disabled={busy} onClick={async () => { setBusy(true); await api.del('/admin/demo-seed'); setDemoResult(null); setBusy(false); load(); }} className="btn-danger">
              Clear Demo Data
            </button>
          )}
        </div>
      </div>

      {importResult && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-900">
          <p className="font-semibold mb-1">Legacy Laravel SQL Import Result ({importResult.status}):</p>
          <p>Clients: {importResult.imported_counts?.clients ?? 0} | Services: {importResult.imported_counts?.services ?? 0} | Task Statuses: {importResult.imported_counts?.task_statuses ?? 0} | Email Templates: {importResult.imported_counts?.email_templates ?? 0}</p>
        </div>
      )}

      {demoResult?.generated_accounts?.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <p className="font-semibold mb-1.5">Generated UK Presentation Accounts:</p>
          <ul className="space-y-1 font-mono text-xs">
            {demoResult.generated_accounts.map((a: any) => (
              <li key={a.email}>[{a.role}] {a.email} — Password: <span className="font-bold">{a.password}</span></li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Active Practices" value={`${data.kpis.active_practices} / ${data.kpis.total_practices}`} icon={<Building2 className="h-5 w-5" />} />
        <StatCard label="Total Clients" value={data.kpis.total_clients} sublabel={`${data.kpis.total_users} platform users`} icon={<Users className="h-5 w-5" />} accent="bg-emerald-50 text-emerald-700" />
        <StatCard label="Total Xero Invoiced" value={`£${data.kpis.total_invoiced_gbp.toLocaleString()}`} icon={<Receipt className="h-5 w-5" />} accent="bg-amber-50 text-amber-700" />
      </div>

      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200"><h3 className="text-sm font-semibold">Practices</h3></div>
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Practice</th><th className="px-4 py-3">Code</th><th className="px-4 py-3">Clients</th><th className="px-4 py-3">Status</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {data.practices.map((p: any) => (
              <tr key={p.id}><td className="px-4 py-3 font-medium">{p.name}</td><td className="px-4 py-3 font-mono text-xs">{p.code}</td><td className="px-4 py-3">{p.client_count}</td><td className="px-4 py-3"><StatusBadge status={p.status} /></td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
