import React, { useEffect, useState } from 'react';
import { api } from '../../api/client';
import { StatCard } from '../../components/ui/StatCard';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const StaffDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const load = () => api.get('/dashboards/staff').then(setData).catch(() => {});
  useEffect(() => { load(); }, []);

  if (!data) return <div className="text-sm text-slate-500">Loading Staff Workspace...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Staff Workspace</h2>
        <p className="text-sm text-slate-500">{data.staff ? `${data.staff.full_name} — ${data.staff.job_title}` : 'My assigned tasks & time logs'}</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Assigned Tasks" value={data.kpis.assigned_tasks} />
        <StatCard label="Recurring Tasks" value={data.kpis.recurring_tasks} />
        <StatCard label="Logged Hours" value={data.kpis.logged_hours} />
      </div>
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200"><h3 className="text-sm font-semibold">My Tasks</h3></div>
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Task</th><th className="px-4 py-3">Priority</th><th className="px-4 py-3">Due</th><th className="px-4 py-3">Status</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {data.tasks.map((t: any) => (
              <tr key={t.id}>
                <td className="px-4 py-3 font-medium">{t.title}</td>
                <td className="px-4 py-3"><StatusBadge status={t.priority} /></td>
                <td className="px-4 py-3">{t.due_date || '—'}</td>
                <td className="px-4 py-3">
                  <select value={t.task_status_label} onChange={async (e) => { await api.patch(`/tasks/${t.id}`, { task_status_label: e.target.value }); load(); }} className="rounded border border-slate-300 px-2 py-1 text-xs">
                    <option value="Records Requested">Records Requested</option>
                    <option value="Part Records Received">Part Records Received</option>
                    <option value="Records Received">Records Received</option>
                    <option value="In Progress">In Progress</option>
                    <option value="Completed">Completed</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
