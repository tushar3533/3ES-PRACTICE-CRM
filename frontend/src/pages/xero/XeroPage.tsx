import React, { useEffect, useState } from 'react';
import { DollarSign, Plus } from 'lucide-react';
import { api } from '../../api/client';
import { Modal } from '../../components/ui/Modal';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const XeroPage: React.FC = () => {
  const [invoices, setInvoices] = useState<any[]>([]);
  const [clients, setClients] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ client_id: '', invoice_number: '', issue_date: new Date().toISOString().slice(0, 10), due_date: new Date(Date.now() + 30 * 86400000).toISOString().slice(0, 10), subtotal: 500, vat_rate: 20 });

  const load = async () => {
    const [inv, cl] = await Promise.all([api.get('/xero/invoices'), api.get('/clients?view_mode=all')]);
    setInvoices(inv); setClients(cl.items || []);
  };
  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/xero/invoices', { ...form, client_id: Number(form.client_id), subtotal: Number(form.subtotal), vat_rate: Number(form.vat_rate), currency: 'GBP' });
    setModalOpen(false);
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex justify-between items-center">
        <div><h2 className="text-xl font-bold">Xero Connect & Invoicing</h2><p className="text-sm text-slate-500">GBP invoicing, VAT calculation, and Xero sync status</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary"><Plus className="h-4 w-4" /> Create Xero Invoice</button>
      </div>
      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Invoice #</th><th className="px-4 py-3">Due</th><th className="px-4 py-3 text-right">Subtotal</th><th className="px-4 py-3 text-right">VAT</th><th className="px-4 py-3 text-right">Total</th><th className="px-4 py-3 text-right">Paid</th><th className="px-4 py-3">Status</th><th className="px-4 py-3 text-right">Action</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {invoices.map((i) => (
              <tr key={i.id}>
                <td className="px-4 py-3 font-mono text-xs">{i.invoice_number}</td>
                <td className="px-4 py-3">{i.due_date}</td>
                <td className="px-4 py-3 text-right">£{i.subtotal.toFixed(2)}</td>
                <td className="px-4 py-3 text-right">£{i.vat_amount.toFixed(2)}</td>
                <td className="px-4 py-3 text-right font-semibold">£{i.total_amount.toFixed(2)}</td>
                <td className="px-4 py-3 text-right">£{i.paid_amount.toFixed(2)}</td>
                <td className="px-4 py-3"><StatusBadge status={i.status} /></td>
                <td className="px-4 py-3 text-right">
                  {i.status !== 'PAID' && <button onClick={async () => { await api.patch(`/xero/invoices/${i.id}/pay?paid_amount=${i.total_amount}`); load(); }} className="btn-secondary text-xs py-1 px-2"><DollarSign className="h-3.5 w-3.5" /> Mark Paid</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal open={modalOpen} title="Create Xero Invoice (GBP)" onClose={() => setModalOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <select required value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="input-field"><option value="">Select Client...</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.company_name}</option>)}</select>
          <input required value={form.invoice_number} onChange={(e) => setForm({ ...form, invoice_number: e.target.value })} className="input-field" placeholder="INV-0002" />
          <div className="grid grid-cols-2 gap-3">
            <input type="number" required value={form.subtotal} onChange={(e) => setForm({ ...form, subtotal: Number(e.target.value) })} className="input-field" placeholder="Subtotal (£)" />
            <input type="number" required value={form.vat_rate} onChange={(e) => setForm({ ...form, vat_rate: Number(e.target.value) })} className="input-field" placeholder="VAT %" />
          </div>
          <div className="flex justify-end gap-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Create</button></div>
        </form>
      </Modal>
    </div>
  );
};
