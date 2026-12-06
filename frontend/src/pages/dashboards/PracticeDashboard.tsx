import React, { useEffect, useState } from 'react';
import { AlertTriangle, Clock, FileWarning, Landmark, Mail, Receipt, Users } from 'lucide-react';
import { api } from '../../api/client';
import { StatCard } from '../../components/ui/StatCard';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const PracticeDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => { api.get('/dashboards/practice').then(setData).catch(() => {}); }, []);
  if (!data) return <div className="text-sm text-slate-500">Loading Practice Dashboard...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Practice Dashboard</h2>
        <p className="text-sm text-slate-500">Clients, missing data, unsigned LOEs, HMRC/CH deadlines, Xero A/R, and outgoing queue</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Active Clients" value={data.kpis.active_clients} sublabel={`${data.kpis.prospects} prospects`} icon={<Users className="h-5 w-5" />} />
        <StatCard label="Missing Data / Unsigned LOE" value={`${data.kpis.missing_data_clients} / ${data.kpis.unsigned_loes}`} sublabel={`${data.kpis.pending_ch_approvals} CH approvals pending`} icon={<FileWarning className="h-5 w-5" />} accent="bg-amber-50 text-amber-700" />
        <StatCard label="Xero Outstanding" value={`£${data.kpis.xero_outstanding_gbp.toLocaleString()}`} sublabel={`${data.kpis.billable_hours} billable hrs`} icon={<Receipt className="h-5 w-5" />} accent="bg-emerald-50 text-emerald-700" />
        <StatCard label="Queued Emails" value={data.kpis.queued_emails} sublabel={`${data.kpis.total_tasks} active tasks`} icon={<Mail className="h-5 w-5" />} accent="bg-rose-50 text-rose-700" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2"><Landmark className="h-4 w-4 text-brand-600" /><h3 className="text-sm font-semibold">Upcoming HMRC & Companies House Deadlines</h3></div>
          <div className="divide-y divide-slate-100">
            {data.upcoming_hmrc.length === 0 ? <p className="p-4 text-sm text-slate-500">No upcoming deadlines.</p> : data.upcoming_hmrc.map((h: any) => (
              <div key={h.id} className="px-5 py-3 flex items-center justify-between text-sm">
                <div><p className="font-medium">{h.tax_type} ({h.reference_code || '—'})</p><p className="text-xs text-slate-500">Due {h.due_date} · £{h.amount_due.toLocaleString()}</p></div>
                <StatusBadge status={h.filing_status} />
              </div>
            ))}
          </div>
        </div>

        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2"><AlertTriangle className="h-4 w-4 text-rose-600" /><h3 className="text-sm font-semibold">Urgent Client Notes & Task Breakdown</h3></div>
          <div className="p-5 space-y-4">
            {data.urgent_clients.map((c: any) => (
              <div key={c.id} className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-xs text-rose-900">
                <p className="font-semibold">{c.company_name}</p>
                <p>{c.urgent_notes}</p>
              </div>
            ))}
            <div className="space-y-1.5 pt-2">
              {Object.entries(data.task_by_status || {}).map(([k, v]: any) => (
                <div key={k} className="flex justify-between text-xs border-b border-slate-100 pb-1">
                  <span className="text-slate-600">{k}</span>
                  <span className="font-semibold">{v}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
