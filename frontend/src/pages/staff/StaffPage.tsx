import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { api } from '../../api/client';
import { Modal } from '../../components/ui/Modal';
import { StatusBadge } from '../../components/ui/StatusBadge';

export const StaffPage: React.FC = () => {
  const [staff, setStaff] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ employee_code: '', full_name: '', email: '', job_title: '', department: 'Accounts & Tax', hourly_rate: 85, create_user_account: false, password: '' });

  const load = async () => setStaff(await api.get('/staff'));
  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/staff', { ...form, hourly_rate: Number(form.hourly_rate) });
    setModalOpen(false);
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex justify-between items-center">
        <div><h2 className="text-xl font-bold">Manage Staff</h2><p className="text-sm text-slate-500">Staff directory, hourly rates, and portal logins</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary"><Plus className="h-4 w-4" /> Add Staff</button>
      </div>
      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-4 py-3">Code</th><th className="px-4 py-3">Name</th><th className="px-4 py-3">Job Title</th><th className="px-4 py-3">Department</th><th className="px-4 py-3 text-right">Rate (£)</th><th className="px-4 py-3">Status</th></tr></thead>
          <tbody className="divide-y divide-slate-200">
            {staff.map((s) => (
              <tr key={s.id}><td className="px-4 py-3 font-mono text-xs">{s.employee_code}</td><td className="px-4 py-3 font-medium">{s.full_name}<p className="text-xs text-slate-500">{s.email}</p></td><td className="px-4 py-3">{s.job_title}</td><td className="px-4 py-3">{s.department}</td><td className="px-4 py-3 text-right">£{s.hourly_rate}/hr</td><td className="px-4 py-3"><StatusBadge status={s.status} /></td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal open={modalOpen} title="Add Staff Member" onClose={() => setModalOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <input required value={form.employee_code} onChange={(e) => setForm({ ...form, employee_code: e.target.value })} className="input-field" placeholder="Employee Code (STF-01)" />
          <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="input-field" placeholder="Full Name" />
          <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="input-field" placeholder="Email" />
          <input required value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} className="input-field" placeholder="Job Title" />
          <label className="flex items-center gap-2 text-xs font-medium"><input type="checkbox" checked={form.create_user_account} onChange={(e) => setForm({ ...form, create_user_account: e.target.checked })} /> Create Staff Login</label>
          {form.create_user_account && <input type="password" required minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="input-field" placeholder="Password (min 8 chars)" />}
          <div className="flex justify-end gap-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Save</button></div>
        </form>
      </Modal>
    </div>
  );
};
