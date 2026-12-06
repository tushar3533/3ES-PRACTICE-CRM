import React, { useEffect, useState } from 'react';
import { Download, Upload } from 'lucide-react';
import { api, getToken } from '../../api/client';

export const ResourcesPage: React.FC = () => {
  const [docs, setDocs] = useState<any[]>([]);
  const [title, setTitle] = useState('');
  const [file, setFile] = useState<File | null>(null);

  const load = async () => setDocs(await api.get('/documents?doc_type=resource'));
  useEffect(() => { load(); }, []);

  const upload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file); fd.append('title', title); fd.append('doc_type', 'resource'); fd.append('is_portal_visible', 'false');
    await api.post('/documents', fd);
    setTitle(''); setFile(null); load();
  };

  return (
    <div className="space-y-5">
      <div><h2 className="text-xl font-bold">Practice Resources Library</h2><p className="text-sm text-slate-500">Internal SOPs, tax checklists, and staff templates</p></div>
      <form onSubmit={upload} className="card p-4 flex flex-wrap gap-3 items-center">
        <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Resource title..." className="input-field flex-1 min-w-[200px]" />
        <input type="file" required onChange={(e) => setFile(e.target.files?.[0] || null)} className="text-xs" />
        <button type="submit" className="btn-primary"><Upload className="h-4 w-4" /> Upload Resource</button>
      </form>
      <div className="card divide-y divide-slate-100">
        {docs.length === 0 ? <p className="p-6 text-sm text-slate-500">No practice resources uploaded yet.</p> : docs.map((d) => (
          <div key={d.id} className="px-5 py-3 flex justify-between items-center text-sm">
            <div><p className="font-medium">{d.title}</p><p className="text-xs text-slate-500">{d.file_name}</p></div>
            <button onClick={async () => { const r = await fetch(`/api/v1/documents/${d.id}/download`, { headers: { Authorization: `Bearer ${getToken()}` } }); const b = await r.blob(); const u = URL.createObjectURL(b); const a = document.createElement('a'); a.href = u; a.download = d.file_name; a.click(); }} className="btn-secondary text-xs py-1 px-2.5"><Download className="h-3.5 w-3.5" /> Download</button>
          </div>
        ))}
      </div>
    </div>
  );
};
