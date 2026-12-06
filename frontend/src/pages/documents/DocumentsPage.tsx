import React, { useEffect, useState } from 'react';
import { CheckCircle, Download, Upload } from 'lucide-react';
import { api, getToken } from '../../api/client';
import { Modal } from '../../components/ui/Modal';

export const DocumentsPage: React.FC = () => {
  const [tab, setTab] = useState<'all' | 'signed' | 'unsigned'>('all');
  const [docs, setDocs] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [docType, setDocType] = useState('loe');
  const [file, setFile] = useState<File | null>(null);

  const load = async () => {
    const qs = tab === 'signed' ? '?is_signed=true' : tab === 'unsigned' ? '?is_signed=false' : '';
    setDocs(await api.get(`/documents${qs}`));
  };
  useEffect(() => { load(); }, [tab]);

  const upload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    fd.append('title', title);
    fd.append('doc_type', docType);
    await api.post('/documents', fd);
    setModalOpen(false);
    setTitle('');
    setFile(null);
    load();
  };

  const dl = async (id: number, name: string) => {
    const res = await fetch(`/api/v1/documents/${id}/download`, { headers: { Authorization: `Bearer ${getToken()}` } });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = name; a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="flex justify-between items-center">
        <div><h2 className="text-xl font-bold">LOE & Client Documents</h2><p className="text-sm text-slate-500">Signed Documents, Unsigned Documents, and Client Portal files</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary"><Upload className="h-4 w-4" /> Upload Document</button>
      </div>
      <div className="flex gap-2 border-b border-slate-200">
        {(['all', 'signed', 'unsigned'] as const).map((t) => (
          <button key={t} onClick={() => setTab(t)} className={`px-4 py-2 text-xs font-medium capitalize border-b-2 ${tab === t ? 'border-brand-600 text-brand-600' : 'border-transparent text-slate-500'}`}>
            {t === 'all' ? 'All Documents' : t === 'signed' ? 'Signed Documents' : 'Unsigned Documents'}
          </button>
        ))}
      </div>
      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
            <tr><th className="px-4 py-3">Title</th><th className="px-4 py-3">Type</th><th className="px-4 py-3">Status</th><th className="px-4 py-3 text-right">Actions</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {docs.map((d) => (
              <tr key={d.id}>
                <td className="px-4 py-3 font-medium">{d.title}</td>
                <td className="px-4 py-3 uppercase text-xs">{d.doc_type}</td>
                <td className="px-4 py-3">{d.is_signed ? 'Signed' : 'Unsigned'}</td>
                <td className="px-4 py-3 text-right space-x-2">
                  {!d.is_signed && <button onClick={async () => { await api.patch(`/documents/${d.id}/sign`); load(); }} className="text-emerald-600 text-xs hover:underline"><CheckCircle className="h-3.5 w-3.5 inline" /> Mark Signed</button>}
                  <button onClick={() => dl(d.id, d.file_name)} className="btn-secondary text-xs py-1 px-2"><Download className="h-3.5 w-3.5" /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal open={modalOpen} title="Upload Document / LOE" onClose={() => setModalOpen(false)}>
        <form onSubmit={upload} className="space-y-3">
          <input required value={title} onChange={(e) => setTitle(e.target.value)} className="input-field" placeholder="Document Title" />
          <select value={docType} onChange={(e) => setDocType(e.target.value)} className="input-field"><option value="loe">Letter of Engagement (LOE)</option><option value="tax_return">Tax Return</option><option value="accounts">Statutory Accounts</option><option value="resource">Practice Resource</option></select>
          <input type="file" required onChange={(e) => setFile(e.target.files?.[0] || null)} className="text-sm" />
          <div className="flex justify-end gap-2"><button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button><button type="submit" className="btn-primary">Upload</button></div>
        </form>
      </Modal>
    </div>
  );
};
