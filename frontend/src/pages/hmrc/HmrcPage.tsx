import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { api } from '../../api/client';
import { Modal } from '../../components/ui/Modal';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const HmrcPage: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const [clients, setClients] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ client_id: '', tax_type: 'CT600', reference_code: '', due_date: new Date(Date.now() + 20 * 86400000).toISOString().slice(0, 10), amount_due: 0 });

  const load = async () => {
    const [h, c] = await Promise.all([api.get('/hmrc/deadlines'), api.get('/clients?view_mode=all')]);
    setItems(h); setClients(c.items || []);
  };
  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/hmrc/deadlines', { ...form, client_id: Number(form.client_id), amount_due: Number(form.amount_due) });
    setModalOpen(false);
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex justify-between items-center">
        <div><h2 className="text-xl font-bold">HMRC & Companies House Deadlines</h2><p className="text-sm text-slate-500">CT600, VAT, PAYE, CIS, and Confirmation Statement (CS01) filings</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary"><Plus className="h-4 w-4" /> Add Deadline</button>
      </div>
      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Tax / Filing Type</th><th className="px-4 py-3">Reference</th><th className="px-4 py-3">Due Date</th><th className="px-4 py-3 text-right">Amount Due</th><th className="px-4 py-3">Status</th><th className="px-4 py-3">Update</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {items.map((h) => (
              <tr key={h.id}>
                <td className="px-4 py-3 font-medium">{h.tax_type}</td>
                <td className="px-4 py-3 font-mono text-xs">{h.reference_code || '—'}</td>
                <td className="px-4 py-3">{h.due_date}</td>
                <td className="px-4 py-3 text-right">£{h.amount_due.toFixed(2)}</td>
                <td className="px-4 py-3"><StatusBadge status={h.filing_status} /></td>
                <td className="px-4 py-3">
                  <select value={h.filing_status} onChange={async (e) => { await api.patch(`/hmrc/deadlines/${h.id}?filing_status=${e.target.value}`); load(); }} className="rounded border border-slate-300 px-2 py-1 text-xs">
                    <option value="pending">Pending</option><option value="records_requested">Records Requested</option><option value="in_review">In Review</option><option value="filed">Filed</option><option value="overdue">Overdue</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal open={modalOpen} title="Add HMRC / CH Deadline" onClose={() => setModalOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <select required value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="input-field"><option value="">Select Client...</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select>
          <select value={form.tax_type} onChange={(e) => setForm({ ...form, tax_type: e.target.value })} className="input-field"><option value="CT600">CT600</option><option value="VAT">VAT</option><option value="PAYE">PAYE</option><option value="CIS">CIS</option><option value="CS01">CS01 (Confirmation Statement)</option><option value="Accounts">Statutory Accounts</option></select>
          <input value={form.reference_code} onChange={(e) => setForm({ ...form, reference_code: e.target.value })} className="input-field" placeholder="Company No / UTR / VRN" />
          <div className="grid grid-cols-2 gap-3">
            <input type="date" required value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} className="input-field" />
            <input type="number" value={form.amount_due} onChange={(e) => setForm({ ...form, amount_due: Number(e.target.value) })} className="input-field" placeholder="Amount Due (£)" />
          </div>
          <div className="flex justify-end gap-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Save</button></div>
        </form>
      </Modal>
    </div>
  );
};
