import React, { useEffect, useState } from 'react';
import { Bookmark, ListChecks, Plus } from 'lucide-react';
import { api } from '../../api/client';
import { Modal } from '../../components/ui/Modal';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const TasksPage: React.FC = () => {
  const [tab, setTab] = useState<'all' | 'recurring' | 'bookmarked'>('all');
  const [tasks, setTasks] = useState<any[]>([]);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [staff, setStaff] = useState<any[]>([]);
  const [clients, setClients] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ title: '', description: '', client_id: '', due_date: '', workflow_id: '', assigned_staff_id: '', priority: 'medium', is_recurring: false, recurrence_rule: 'monthly', not_on_weekends: true });

  const [detailOpen, setDetailOpen] = useState(false);
  const [detail, setDetail] = useState<any>(null);
  const [newSub, setNewSub] = useState('');
  const [newNote, setNewNote] = useState('');

  const load = async () => {
    const qs = tab === 'recurring' ? '?recurring_only=true' : tab === 'bookmarked' ? '?bookmarked_only=true' : '';
    const [t, w, s, c] = await Promise.all([api.get(`/tasks${qs}`), api.get('/workflows'), api.get('/staff'), api.get('/clients?page_size=100')]);
    setTasks(t); setWorkflows(w); setStaff(s); setClients(c.items || []);
  };
  useEffect(() => { load(); }, [tab]);

  const openDetails = async (taskId: number) => {
    setDetailOpen(true);
    setDetail(await api.get(`/tasks/${taskId}/details`));
  };

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/tasks', {
      ...form,
      client_id: form.client_id ? Number(form.client_id) : null,
      due_date: form.due_date || null,
      workflow_id: form.workflow_id ? Number(form.workflow_id) : null,
      assigned_staff_id: form.assigned_staff_id ? Number(form.assigned_staff_id) : null,
    });
    setModalOpen(false);
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex justify-between items-center">
        <div><h2 className="text-xl font-bold">Tasks &amp; Recurring Tasks</h2><p className="text-sm text-slate-500">Task list, sub-task checklists, staff notes, recurring schedules &amp; bookmarks</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary"><Plus className="h-4 w-4" /> New Task</button>
      </div>

      <div className="flex gap-2 border-b border-slate-200">
        {(['all', 'recurring', 'bookmarked'] as const).map((t) => (
          <button key={t} onClick={() => setTab(t)} className={`px-4 py-2 text-xs font-medium capitalize border-b-2 ${tab === t ? 'border-brand-600 text-brand-600' : 'border-transparent text-slate-500'}`}>
            {t === 'all' ? 'Task List' : t === 'recurring' ? 'Recurring Tasks' : 'Bookmarked'}
          </button>
        ))}
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Task</th><th className="px-4 py-3">Due date</th><th className="px-4 py-3">Priority</th><th className="px-4 py-3">Status</th><th className="px-4 py-3 text-right">Sub-Tasks &amp; Bookmark</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {tasks.map((t) => (
              <tr key={t.id} className="hover:bg-slate-50">
                <td className="px-4 py-3 font-medium cursor-pointer text-brand-700 hover:underline" onClick={() => openDetails(t.id)}>
                  {t.title} {t.is_recurring && <span className="ml-2 text-[10px] bg-indigo-50 text-indigo-700 px-1.5 py-0.5 rounded">{t.recurrence_rule}</span>}
                </td>
                <td className="px-4 py-3 text-xs">{t.due_date || '—'}</td>
                <td className="px-4 py-3"><StatusBadge status={t.priority} /></td>
                <td className="px-4 py-3">
                  <select value={t.task_status_label} onChange={async (e) => { await api.patch(`/tasks/${t.id}`, { task_status_label: e.target.value }); load(); }} className="rounded border border-slate-300 px-2 py-1 text-xs">
                    <option value="Records Requested">Records Requested</option>
                    <option value="Part Records Received">Part Records Received</option>
                    <option value="Records Received">Records Received</option>
                    <option value="No Progress">No Progress</option>
                    <option value="In Progress">In Progress</option>
                    <option value="Completed">Completed</option>
                  </select>
                </td>
                <td className="px-4 py-3 text-right space-x-3">
                  <button onClick={() => openDetails(t.id)} className="text-slate-600 hover:text-brand-600 text-xs font-medium"><ListChecks className="h-4 w-4 inline mr-1" />Checklist</button>
                  <button onClick={async () => { await api.patch(`/tasks/${t.id}`, { is_bookmarked: !t.is_bookmarked }); load(); }} className={t.is_bookmarked ? 'text-amber-500' : 'text-slate-300'}>
                    <Bookmark className="h-4 w-4 inline" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Sub-Tasks & Notes Modal */}
      <Modal open={detailOpen} title={detail ? `Task: ${detail.task.title}` : 'Loading...'} onClose={() => setDetailOpen(false)}>
        {detail && (
          <div className="space-y-5 text-sm">
            <div>
              <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">Sub-Tasks Checklist ({detail.subtasks.length})</h4>
              <form onSubmit={async (e) => { e.preventDefault(); await api.post(`/tasks/${detail.task.id}/subtasks?title=${encodeURIComponent(newSub)}`); setNewSub(''); openDetails(detail.task.id); }} className="flex gap-2 mb-2">
                <input required value={newSub} onChange={(e) => setNewSub(e.target.value)} placeholder="Add sub-task..." className="input-field text-xs" />
                <button type="submit" className="btn-primary text-xs px-3">Add</button>
              </form>
              <div className="space-y-1.5">
                {detail.subtasks.map((s: any) => (
                  <label key={s.id} className="flex items-center gap-2 text-xs p-2 rounded-lg bg-slate-50 border border-slate-200 cursor-pointer">
                    <input type="checkbox" checked={s.is_completed} onChange={async () => { await api.patch(`/subtasks/${s.id}?is_completed=${!s.is_completed}`); openDetails(detail.task.id); }} />
                    <span className={s.is_completed ? 'line-through text-slate-400' : 'text-slate-800 font-medium'}>{s.title}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="border-t border-slate-200 pt-4">
              <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">Staff Notes ({detail.notes.length})</h4>
              <form onSubmit={async (e) => { e.preventDefault(); await api.post(`/tasks/${detail.task.id}/notes?note_text=${encodeURIComponent(newNote)}`); setNewNote(''); openDetails(detail.task.id); }} className="flex gap-2 mb-2">
                <input required value={newNote} onChange={(e) => setNewNote(e.target.value)} placeholder="Write a task note..." className="input-field text-xs" />
                <button type="submit" className="btn-secondary text-xs px-3">Post</button>
              </form>
              <div className="space-y-2 max-h-40 overflow-y-auto">
                {detail.notes.map((n: any) => (
                  <div key={n.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                    <p className="font-semibold text-slate-800">{n.author_name}</p>
                    <p className="text-slate-600 mt-0.5">{n.note_text}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      <Modal open={modalOpen} title="New Task" onClose={() => setModalOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="input-field" placeholder="Task Title" />
          <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="input-field" placeholder="Task description" rows={2} />
          <div className="grid grid-cols-2 gap-3">
            <select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="input-field"><option value="">No client</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select>
            <input type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} className="input-field" />
            <select value={form.workflow_id} onChange={(e) => setForm({ ...form, workflow_id: e.target.value })} className="input-field"><option value="">No Workflow</option>{workflows.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}</select>
            <select value={form.assigned_staff_id} onChange={(e) => setForm({ ...form, assigned_staff_id: e.target.value })} className="input-field"><option value="">Unassigned</option>{staff.map((s) => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select>
          </div>
          <label className="flex items-center gap-2 text-xs font-medium"><input type="checkbox" checked={form.is_recurring} onChange={(e) => setForm({ ...form, is_recurring: e.target.checked })} /> Recurring Task</label>
          {form.is_recurring && <div className="grid grid-cols-2 gap-3"><select className="input-field" value={form.recurrence_rule} onChange={(e) => setForm({ ...form, recurrence_rule: e.target.value })}><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option><option value="quarterly">Quarterly</option><option value="annually">Annually</option></select><label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={form.not_on_weekends} onChange={(e) => setForm({ ...form, not_on_weekends: e.target.checked })} /> Move weekend due dates to Monday</label></div>}
          <div className="flex justify-end gap-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Create Task</button></div>
        </form>
      </Modal>
    </div>
  );
};
