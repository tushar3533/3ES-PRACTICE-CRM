import React, { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export const BootstrapPage: React.FC = () => {
  const { needsBootstrap, bootstrapAdmin } = useAuth();
  const navigate = useNavigate();
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  if (!needsBootstrap) return <Navigate to="/login" replace />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await bootstrapAdmin(firstName, lastName, email, password);
      navigate('/admin/home');
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-white">
      <div className="lg:col-span-5 flex flex-col justify-center px-8 sm:px-14 py-12">
        <div className="max-w-sm w-full mx-auto">
          <div className="flex items-center gap-3 mb-6">
            <div className="h-11 w-11 rounded-xl bg-brand-600 flex items-center justify-center text-white shadow-md"><ShieldCheck className="h-5 w-5" /></div>
            <div>
              <h1 className="text-xl font-bold text-slate-900">Initial Admin Setup</h1>
              <p className="text-xs text-slate-500">One-time secure administrator bootstrap</p>
            </div>
          </div>
          {error && <div className="mb-4 rounded-lg bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}
          <form onSubmit={submit} className="space-y-3.5">
            <div className="grid grid-cols-2 gap-3">
              <input required minLength={2} value={firstName} onChange={(e) => setFirstName(e.target.value)} className="input-field" placeholder="First Name" />
              <input value={lastName} onChange={(e) => setLastName(e.target.value)} className="input-field" placeholder="Last Name" />
            </div>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" placeholder="Admin Email (e.g. admin@3es.co.uk)" />
            <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="input-field" placeholder="Password (min 8 chars)" />
            <button type="submit" className="btn-primary w-full py-2.5">Create Admin & Launch CRM</button>
          </form>
        </div>
      </div>
      <div className="hidden lg:flex lg:col-span-7 bg-gradient-to-br from-[#0C2340] via-slate-900 to-blue-950 text-white p-14 flex-col justify-center">
        <h2 className="text-3xl font-bold">Welcome to 3ES Practice Intelligence</h2>
        <p className="mt-3 text-slate-300 max-w-lg">Create your primary administrator account to unlock the Admin Control Center, optional UK demo dataset, and all 17 practice management modules.</p>
      </div>
    </div>
  );
};
