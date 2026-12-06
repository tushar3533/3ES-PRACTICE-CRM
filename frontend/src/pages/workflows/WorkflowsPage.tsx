import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { api } from '../../api/client';
import { Modal } from '../../components/ui/Modal';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const WorkflowsPage: React.FC = () => {
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [clients, setClients] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ name: '', service_name: 'Accounts', client_id: '', target_days: 14 });
  const [stepsOpen, setStepsOpen] = useState(false);
  const [selectedWorkflow, setSelectedWorkflow] = useState<any>(null);
  const [steps, setSteps] = useState<any[]>([]);
  const [stepForm, setStepForm] = useState({ title: '', description: '', due_offset_days: 0, priority: 'medium', subtasks: '' });
  const [startClientId, setStartClientId] = useState('');
  const [message, setMessage] = useState('');

  const load = async () => {
    const [w, c] = await Promise.all([api.get('/workflows'), api.get('/clients?view_mode=all')]);
    setWorkflows(w);
    setClients(c.items || []);
  };
  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/workflows', { ...form, client_id: form.client_id ? Number(form.client_id) : null, target_days: Number(form.target_days) });
    setModalOpen(false);
    load();
  };

  const editSteps = async (workflow: any) => {
    setSelectedWorkflow(workflow); setStepsOpen(true); setMessage('');
    setSteps(await api.get(`/workflows/${workflow.id}/steps`));
  };

  const saveStep = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post(`/workflows/${selectedWorkflow.id}/steps`, { ...stepForm, due_offset_days: Number(stepForm.due_offset_days), subtasks: stepForm.subtasks.split('\n').map((x) => x.trim()).filter(Boolean), sort_order: steps.length });
    setStepForm({ title: '', description: '', due_offset_days: 0, priority: 'medium', subtasks: '' });
    setSteps(await api.get(`/workflows/${selectedWorkflow.id}/steps`));
  };

  const start = async (workflow: any) => {
    if (!startClientId) { setMessage('Select a client before starting a workflow.'); return; }
    try { const result = await api.post(`/workflows/${workflow.id}/start`, { client_id: Number(startClientId) }); setMessage(`Workflow started with ${result.tasks.length} tasks.`); await load(); }
    catch (e: any) { setMessage(e.message); }
  };

  return (
    <div className="space-y-5">
      <div className="flex justify-between items-center">
        <div><h2 className="text-xl font-bold">Workflows</h2><p className="text-sm text-slate-500">Service-linked engagement templates and progress tracking</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary"><Plus className="h-4 w-4" /> New Workflow</button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {workflows.map((w) => (
          <div key={w.id} className="card p-5 space-y-3">
            <div className="flex justify-between items-start"><div><p className="text-xs font-medium text-brand-600">{w.service_name}</p><h3 className="text-sm font-semibold">{w.name}</h3>{w.client_id && <p className="text-xs text-slate-500">Client workflow</p>}</div><StatusBadge status={w.status} /></div>
            <div className="w-full bg-slate-100 rounded-full h-2"><div className="bg-brand-600 h-2 rounded-full" style={{ width: `${w.progress_pct}%` }} /></div>
            <p className="text-xs text-slate-500">{w.progress_pct}% complete · Target: {w.target_days} days</p>
            {!w.client_id && <div className="flex gap-2"><button className="btn-secondary text-xs" onClick={() => editSteps(w)}>Edit template steps</button><button className="btn-primary text-xs" onClick={() => start(w)}>Start for client</button></div>}
          </div>
        ))}
      </div>
      <div className="card p-3 flex flex-wrap items-center gap-3"><label className="text-xs font-semibold text-slate-600">Client for workflow<select className="input-field mt-1 min-w-72" value={startClientId} onChange={(e) => setStartClientId(e.target.value)}><option value="">Select client</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select></label>{message && <p role="status" className="text-xs text-slate-600">{message}</p>}</div>
      <Modal open={modalOpen} title="New Workflow" onClose={() => setModalOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="input-field" placeholder="Workflow Name" />
          <input required value={form.service_name} onChange={(e) => setForm({ ...form, service_name: e.target.value })} className="input-field" placeholder="Service (Accounts, CT600 Return, VAT)" />
          <select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="input-field">
            <option value="">Template (All Clients)</option>
            {clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}
          </select>
          <div className="flex justify-end gap-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Create</button></div>
        </form>
      </Modal>
      <Modal open={stepsOpen} title={selectedWorkflow ? `Workflow template · ${selectedWorkflow.name}` : 'Workflow steps'} onClose={() => setStepsOpen(false)}>
        <div className="space-y-4">
          <div className="divide-y divide-slate-100">{steps.map((step) => <div key={step.id} className="py-3 flex items-start justify-between gap-3"><div><p className="font-semibold text-sm">{step.sort_order + 1}. {step.title}</p><p className="text-xs text-slate-500">Due after {step.due_offset_days} days · {step.priority}</p><p className="text-xs text-slate-500">Checklist: {step.subtasks.join(', ') || 'none'}</p></div><button className="text-xs text-rose-600" onClick={async () => { await api.del(`/workflows/${selectedWorkflow.id}/steps/${step.id}`); setSteps(await api.get(`/workflows/${selectedWorkflow.id}/steps`)); }}>Delete</button></div>)}</div>
          <form onSubmit={saveStep} className="border-t border-slate-200 pt-4 space-y-2"><h4 className="font-semibold text-sm">Add workflow task</h4><input required className="input-field" placeholder="Task title" value={stepForm.title} onChange={(e) => setStepForm({ ...stepForm, title: e.target.value })} /><textarea className="input-field" rows={2} placeholder="Description" value={stepForm.description} onChange={(e) => setStepForm({ ...stepForm, description: e.target.value })} /><div className="grid grid-cols-2 gap-2"><input type="number" min="0" className="input-field" placeholder="Due offset days" value={stepForm.due_offset_days} onChange={(e) => setStepForm({ ...stepForm, due_offset_days: Number(e.target.value) })} /><select className="input-field" value={stepForm.priority} onChange={(e) => setStepForm({ ...stepForm, priority: e.target.value })}><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option></select></div><textarea className="input-field" rows={3} placeholder="Checklist items, one per line" value={stepForm.subtasks} onChange={(e) => setStepForm({ ...stepForm, subtasks: e.target.value })} /><button className="btn-primary">Add step</button></form>
        </div>
      </Modal>
    </div>
  );
};
