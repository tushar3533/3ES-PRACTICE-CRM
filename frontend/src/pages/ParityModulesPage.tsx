import React, { useEffect, useState } from 'react';
import { BriefcaseBusiness, Clock3, FileSignature, Mail, Plus } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';

type Tab = 'contacts' | 'timeline' | 'loe' | 'mailbox';

export const ParityModulesPage: React.FC = () => {
  const { user } = useAuth();
  const [tab, setTab] = useState<Tab>('contacts');
  const [clients, setClients] = useState<any[]>([]);
  const [clientId, setClientId] = useState<number | ''>('');
  const [items, setItems] = useState<any[]>([]);
  const [message, setMessage] = useState('');
  const [contact, setContact] = useState({ full_name: '', role: 'Primary contact', email: '', phone: '', notes: '' });
  const [mailboxFolder, setMailboxFolder] = useState('inbox');
  const [mailForm, setMailForm] = useState({ to_email: '', subject: '', body: '', cc: '' });
  const [mailAction, setMailAction] = useState<{ kind: 'reply' | 'forward'; id: number } | null>(null);

  const load = async () => {
    if (tab === 'contacts' || tab === 'timeline') {
      if (!clientId) return setItems([]);
      setItems(await api.get(`/clients/${clientId}/${tab}`));
    } else setItems(await api.get(tab === 'loe' ? '/loe-workflows' : `/mailbox/messages?folder=${mailboxFolder}`));
  };

  useEffect(() => { api.get('/clients?page_size=200').then((r) => { setClients(r.items || []); if (!clientId && r.items?.[0]) setClientId(r.items[0].id); }); }, []);
  useEffect(() => { load().catch((e) => setMessage(e.message)); }, [tab, clientId, mailboxFolder]);

  const addContact = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!clientId) return;
    await api.post(`/clients/${clientId}/contacts`, contact);
    setContact({ full_name: '', role: 'Primary contact', email: '', phone: '', notes: '' });
    setMessage('Contact saved.');
    load();
  };

  const tabs = [['contacts', 'Client Contacts', BriefcaseBusiness], ['timeline', 'Client Timeline', Clock3], ['loe', 'LOE Workflows', FileSignature], ['mailbox', 'Mailbox Threads', Mail]] as const;

  return <div className="space-y-6">
    <div><h2 className="text-2xl font-extrabold text-slate-900">Client Contacts, Timeline & Mailbox</h2><p className="text-sm text-slate-500 mt-1">Manage client relationships, engagement letters and local mailbox drafts.</p></div>
    <div className="card p-2 flex flex-wrap gap-2">{tabs.map(([key, label, Icon]) => <button key={key} onClick={() => setTab(key)} className={`inline-flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold ${tab === key ? 'bg-brand-600 text-white shadow-md' : 'text-slate-600 hover:bg-slate-100'}`}><Icon className="h-4 w-4" />{label}</button>)}</div>
    {(tab === 'contacts' || tab === 'timeline') && <div className="card p-5"><label className="text-xs font-bold uppercase tracking-wide text-slate-500">Client</label><select value={clientId} onChange={(e) => setClientId(Number(e.target.value))} className="input-field mt-2 max-w-xl">{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select></div>}
    {tab === 'contacts' && <div className="grid gap-5 lg:grid-cols-[1fr_2fr]"><form onSubmit={addContact} className="card p-5 space-y-3"><h3 className="font-bold text-slate-900 flex items-center gap-2"><Plus className="h-4 w-4" />Add contact</h3><input required value={contact.full_name} onChange={(e) => setContact({ ...contact, full_name: e.target.value })} className="input-field" placeholder="Full name" /><input value={contact.role} onChange={(e) => setContact({ ...contact, role: e.target.value })} className="input-field" placeholder="Role" /><input type="email" value={contact.email} onChange={(e) => setContact({ ...contact, email: e.target.value })} className="input-field" placeholder="Email" /><input value={contact.phone} onChange={(e) => setContact({ ...contact, phone: e.target.value })} className="input-field" placeholder="Phone" /><textarea value={contact.notes} onChange={(e) => setContact({ ...contact, notes: e.target.value })} className="input-field" placeholder="Notes" /><button className="btn-primary w-full">Save contact</button></form><div className="card overflow-hidden"><div className="px-5 py-4 border-b border-slate-200 font-bold">Contacts</div>{items.length ? <div className="divide-y divide-slate-100">{items.map((x) => <div key={x.id} className="p-4 flex justify-between"><div><p className="font-semibold">{x.full_name}</p><p className="text-xs text-slate-500">{x.role} · {x.email || 'No email'}</p></div><span className="text-xs text-slate-500">{x.phone || ''}</span></div>)}</div> : <p className="p-5 text-sm text-slate-500">No contacts yet.</p>}</div></div>}
    {tab === 'timeline' && <div className="card overflow-hidden"><div className="px-5 py-4 border-b border-slate-200 font-bold">Client activity timeline</div>{items.length ? <div className="divide-y divide-slate-100">{items.map((x) => <div key={x.id} className="p-5"><p className="font-semibold">{x.title}</p><p className="text-sm text-slate-600 mt-1">{x.body}</p><p className="text-xs text-slate-400 mt-2">{x.event_type} · {x.created_by}</p></div>)}</div> : <p className="p-5 text-sm text-slate-500">No timeline events yet.</p>}</div>}
    {tab === 'loe' && <div className="card overflow-hidden"><div className="px-5 py-4 border-b border-slate-200 font-bold">Letter of Engagement workflows</div>{items.length ? <div className="divide-y divide-slate-100">{items.map((x) => <div key={x.id} className="p-5 flex items-center justify-between"><div><p className="font-semibold">{x.title}</p><p className="text-xs text-slate-500">{x.service_name} · £{Number(x.fee).toLocaleString()}</p></div><span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700">{x.status}</span></div>)}</div> : <p className="p-5 text-sm text-slate-500">No LOE workflows yet.</p>}</div>}
    {tab === 'mailbox' && <div className="space-y-4">
      <form onSubmit={async (e) => { e.preventDefault(); const payload = { to_email: mailForm.to_email, subject: mailForm.subject, body: mailForm.body, cc: mailForm.cc.split(',').map((x) => x.trim()).filter(Boolean) }; if (mailAction?.kind === 'reply') await api.post(`/mailbox/messages/${mailAction.id}/reply`, payload); else if (mailAction?.kind === 'forward') await api.post(`/mailbox/messages/${mailAction.id}/forward`, payload); else await api.post('/mailbox/messages', { direction: 'outbound', from_email: user?.email || '', ...payload, status: 'draft' }); setMailForm({ to_email: '', subject: '', body: '', cc: '' }); setMailAction(null); setMailboxFolder('drafts'); setMessage('Draft saved in the local mailbox.'); }} className="card p-5 grid gap-3 md:grid-cols-2">
        <h3 className="md:col-span-2 font-bold">{mailAction ? `${mailAction.kind === 'reply' ? 'Reply' : 'Forward'} as local draft` : 'Compose local draft'}</h3>
        <input required type="email" className="input-field" placeholder="To" value={mailForm.to_email} onChange={(e) => setMailForm({ ...mailForm, to_email: e.target.value })} />
        <input className="input-field" placeholder="CC addresses, separated by commas" value={mailForm.cc} onChange={(e) => setMailForm({ ...mailForm, cc: e.target.value })} />
        <input required className="input-field md:col-span-2" placeholder="Subject" value={mailForm.subject} onChange={(e) => setMailForm({ ...mailForm, subject: e.target.value })} />
        <textarea required rows={3} className="input-field md:col-span-2" placeholder="Message" value={mailForm.body} onChange={(e) => setMailForm({ ...mailForm, body: e.target.value })} />
        <div className="md:col-span-2 flex justify-end gap-2">{mailAction && <button type="button" className="btn-secondary" onClick={() => setMailAction(null)}>Cancel reply</button>}<button className="btn-primary">Save draft</button></div>
      </form>
      <div className="card overflow-hidden"><div className="px-5 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3"><span className="font-bold">Local mailbox</span><div className="flex flex-wrap gap-1">{['inbox', 'sent', 'drafts', 'archive', 'trash'].map((folder) => <button key={folder} onClick={() => setMailboxFolder(folder)} className={`rounded px-3 py-1.5 text-xs capitalize ${mailboxFolder === folder ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600'}`}>{folder}</button>)}</div></div>{items.length ? <div className="divide-y divide-slate-100">{items.map((x) => <div key={x.id} className="p-5 flex flex-wrap items-start justify-between gap-3"><div className="min-w-0"><p className={`font-semibold ${!x.is_read ? 'text-slate-900' : 'text-slate-600'}`}>{x.subject}</p><p className="text-xs text-slate-500">{x.from_email} → {x.to_email} · {x.status}{x.cc?.length ? ` · CC: ${x.cc.join(', ')}` : ''}</p><p className="text-sm text-slate-600 mt-2 whitespace-pre-wrap">{x.body}</p><div className="mt-2 flex flex-wrap gap-2">{x.attachments?.map((a: any) => <button key={a.id} className="text-xs text-brand-700 hover:underline" onClick={async () => { const response = await api.get(`/mailbox/attachments/${a.id}/download`); const blob = await (response as any).blob(); const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = a.file_name; anchor.click(); URL.revokeObjectURL(url); }}>📎 {a.file_name}</button>)}</div><label className="mt-2 inline-flex cursor-pointer items-center text-xs text-brand-700 hover:underline">Add attachment<input type="file" className="hidden" onChange={async (e) => { const file = e.target.files?.[0]; if (!file) return; const data = new FormData(); data.append('file', file); await api.post(`/mailbox/messages/${x.id}/attachments`, data); load(); e.currentTarget.value = ''; }} /></label></div><div className="flex flex-wrap gap-2"><button className="btn-secondary text-xs" onClick={async () => { await api.patch(`/mailbox/messages/${x.id}`, { is_read: !x.is_read }); load(); }}>{x.is_read ? 'Mark unread' : 'Mark read'}</button><button className="btn-secondary text-xs" onClick={() => { setMailForm({ to_email: x.from_email, subject: `Re: ${x.subject}`, body: '', cc: '' }); setMailAction({ kind: 'reply', id: x.id }); setMailboxFolder('drafts'); }}>Reply</button><button className="btn-secondary text-xs" onClick={() => { setMailForm({ to_email: '', subject: `Fwd: ${x.subject}`, body: `\n\n---------- Forwarded message ----------\nFrom: ${x.from_email}\nSubject: ${x.subject}\n\n${x.body}`, cc: '' }); setMailAction({ kind: 'forward', id: x.id }); setMailboxFolder('drafts'); }}>Forward</button><button className="btn-secondary text-xs" onClick={async () => { await api.patch(`/mailbox/messages/${x.id}`, { folder: mailboxFolder === 'trash' ? 'inbox' : 'trash' }); load(); }}>{mailboxFolder === 'trash' ? 'Restore' : 'Trash'}</button>{mailboxFolder !== 'archive' && mailboxFolder !== 'trash' && <button className="btn-secondary text-xs" onClick={async () => { await api.patch(`/mailbox/messages/${x.id}`, { folder: 'archive' }); load(); }}>Archive</button>}</div></div>)}</div> : <p className="p-5 text-sm text-slate-500">No messages in {mailboxFolder}.</p>}</div>
    </div>}
    {message && <p className="text-sm text-emerald-700">{message}</p>}
  </div>;
};
