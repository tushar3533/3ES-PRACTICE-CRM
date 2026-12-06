import React, { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { api, getToken } from '../../api/client';
import { StatCard } from '../../components/ui/StatCard';

export const ReportsPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => { api.get('/reports/summary').then(setData).catch(() => {}); }, []);

  const downloadCsv = async (endpoint: string, filename: string) => {
    const res = await fetch(`/api/v1${endpoint}`, { headers: { Authorization: `Bearer ${getToken()}` } });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename; a.click();
    URL.revokeObjectURL(url);
  };

  if (!data) return <div className="text-sm text-slate-500">Loading Reports & Analytics...</div>;

  const pct = data.kpis.compliance_rate_pct || 0;
  const collectedPct = data.kpis.total_invoiced_gbp > 0 ? Math.round((data.kpis.total_collected_gbp / data.kpis.total_invoiced_gbp) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap justify-between items-center gap-4">
        <div><h2 className="text-xl font-bold text-slate-900">Reports & Analytics</h2><p className="text-sm text-slate-500">Live practice KPIs, compliance health, and CSV exports</p></div>
        <div className="flex gap-2">
          <button onClick={() => downloadCsv('/reports/clients.csv', '3es_clients.csv')} className="btn-secondary"><Download className="h-4 w-4" /> Export Clients CSV</button>
          <button onClick={() => downloadCsv('/reports/invoices.csv', '3es_xero_invoices.csv')} className="btn-secondary"><Download className="h-4 w-4" /> Export Invoices CSV</button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Clients" value={data.kpis.total_clients} />
        <StatCard label="Compliance Rate" value={`${pct}%`} accent="bg-emerald-50 text-emerald-700" />
        <StatCard label="Total Invoiced" value={`£${data.kpis.total_invoiced_gbp.toLocaleString()}`} sublabel={`£${data.kpis.total_collected_gbp.toLocaleString()} collected (${collectedPct}%)`} accent="bg-amber-50 text-amber-700" />
        <StatCard label="Hours Logged" value={data.kpis.total_hours_logged} sublabel={`${data.kpis.total_tasks} tasks`} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {[
          { title: 'Tasks by Status', map: data.tasks_by_status, total: Math.max(1, data.kpis.total_tasks), bar: 'from-brand-600 to-blue-400' },
          { title: 'HMRC Filings by Status', map: data.hmrc_by_status, total: Math.max(1, Object.values(data.hmrc_by_status as Record<string, number>).reduce((a, b) => a + b, 0)), bar: 'from-emerald-600 to-teal-400' },
        ].map((grp) => (
          <div key={grp.title} className="card p-5 space-y-4">
            <h3 className="text-sm font-bold text-slate-900">{grp.title}</h3>
            {Object.keys(grp.map).length === 0 ? <p className="text-xs text-slate-500">No data yet.</p> : Object.entries(grp.map).map(([k, v]: any) => {
              const w = Math.min(100, Math.round((v / grp.total) * 100));
              return (
                <div key={k} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="capitalize font-medium text-slate-700">{k.replace(/_/g, ' ')}</span>
                    <span className="font-bold text-slate-900">{v} ({w}%)</span>
                  </div>
                  <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                    <div className={`h-full rounded-full bg-gradient-to-r ${grp.bar}`} style={{ width: `${w}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
};
