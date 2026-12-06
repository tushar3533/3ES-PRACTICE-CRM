import React, { useEffect, useState } from 'react';
import { Mail, Pause, Send, Trash2 } from 'lucide-react';
import { api } from '../../api/client';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const EmailsPage: React.FC = () => {
  const [queue, setQueue] = useState<any[]>([]);
  const [templates, setTemplates] = useState<any[]>([]);
  const [form, setForm] = useState({ recipient_email: '', subject: '', body: '', queue_status: 'queued' });
  const [templateForm, setTemplateForm] = useState({ name: '', subject: '', body_html: '', category: 'latest_action' });

  const load = async () => {
    const [q, t] = await Promise.all([api.get('/emails/queue'), api.get('/emails/templates')]);
    setQueue(q); setTemplates(t);
  };
  useEffect(() => { load(); }, []);

  return (
    <div className="space-y-6">
      <div><h2 className="text-xl font-bold">Email Manager & Outgoing Queue</h2><p className="text-sm text-slate-500">Compose, queue, dispatch, and manage email templates</p></div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={async (e) => { e.preventDefault(); await api.post('/emails/send', form); setForm({ recipient_email: '', subject: '', body: '', queue_status: 'queued' }); load(); }} className="card p-5 space-y-3">
          <h3 className="text-sm font-semibold">Compose / Queue Email</h3>
          <input type="email" required value={form.recipient_email} onChange={(e) => setForm({ ...form, recipient_email: e.target.value })} placeholder="Recipient email" className="input-field" />
          <input required value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} placeholder="Subject" className="input-field" />
          <textarea required rows={4} value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} placeholder="Body..." className="input-field" />
          <button type="submit" className="btn-primary"><Mail className="h-4 w-4" /> Add to Outgoing Queue</button>
        </form>
        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200"><h3 className="text-sm font-semibold">Email Templates</h3></div>
          <form onSubmit={async (e) => { e.preventDefault(); await api.post(`/emails/templates?name=${encodeURIComponent(templateForm.name)}&subject=${encodeURIComponent(templateForm.subject)}&body_html=${encodeURIComponent(templateForm.body_html)}&category=${encodeURIComponent(templateForm.category)}`); setTemplateForm({ name: '', subject: '', body_html: '', category: 'latest_action' }); load(); }} className="p-4 space-y-2 border-b border-slate-200">
            <input required value={templateForm.name} onChange={(e) => setTemplateForm({ ...templateForm, name: e.target.value })} placeholder="Template name" className="input-field" />
            <input required value={templateForm.subject} onChange={(e) => setTemplateForm({ ...templateForm, subject: e.target.value })} placeholder="Subject" className="input-field" />
            <textarea required value={templateForm.body_html} onChange={(e) => setTemplateForm({ ...templateForm, body_html: e.target.value })} placeholder="Template body" className="input-field" rows={2} />
            <button className="btn-secondary text-xs">Save Template</button>
          </form>
          <div className="divide-y divide-slate-100 max-h-72 overflow-y-auto">
            {templates.map((t) => (
              <div key={t.id} className="p-4 text-xs flex justify-between items-center">
                <div><p className="font-semibold text-sm">{t.name}</p><p className="text-slate-500">{t.subject}</p></div>
                <button type="button" onClick={() => setForm({ ...form, subject: t.subject, body: t.body_html.replace(/<[^>]+>/g, '') })} className="btn-secondary text-xs py-1 px-2">Use</button>
              </div>
            ))}
          </div>
        </div>
      </div>
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200"><h3 className="text-sm font-semibold">Outgoing Queue</h3></div>
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-4 py-3">Recipient</th><th className="px-4 py-3">Subject</th><th className="px-4 py-3">Status</th><th className="px-4 py-3 text-right">Dispatch</th></tr></thead>
          <tbody className="divide-y divide-slate-200">
            {queue.map((e) => (
              <tr key={e.id}>
                <td className="px-4 py-3">{e.recipient_email}</td><td className="px-4 py-3 font-medium">{e.subject}</td><td className="px-4 py-3"><StatusBadge status={e.queue_status} /></td>
                <td className="px-4 py-3 text-right space-x-1">
                  {(e.queue_status === 'queued' || e.queue_status === 'paused') && <button onClick={async () => { await api.patch(`/emails/queue/${e.id}/status?queue_status=${e.queue_status === 'queued' ? 'paused' : 'queued'}`); load(); }} className="btn-secondary text-xs py-1 px-2"><Pause className="h-3.5 w-3.5" /> {e.queue_status === 'queued' ? 'Pause' : 'Resume'}</button>}
                  {e.queue_status === 'queued' && <button onClick={async () => { await api.patch(`/emails/queue/${e.id}/dispatch`); load(); }} className="btn-secondary text-xs py-1 px-2"><Send className="h-3.5 w-3.5" /> Dispatch</button>}
                  <button onClick={async () => { await api.del(`/emails/queue/${e.id}`); load(); }} className="text-rose-600 text-xs py-1 px-2"><Trash2 className="h-3.5 w-3.5 inline" /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
