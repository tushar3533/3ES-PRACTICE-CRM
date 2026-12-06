import React, { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { Briefcase, Eye, EyeOff, Globe, Lock, Shield, ShieldCheck, TrendingUp, UserCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const DEMO_ROLES = [
  { key: 'admin', label: 'Admin', email: 'admin@3es.co.uk', password: 'Admin@3ESCRM2026!', icon: Shield },
  { key: 'practice', label: 'Practice', email: 'prac@3es.co.uk', password: 'PartnerPassword123!', icon: Briefcase },
  { key: 'staff', label: 'Staff', email: 'amelia@3es.co.uk', password: 'StaffPassword123!', icon: UserCheck },
  { key: 'client', label: 'Client', email: 'rajesh@canon.co.uk', password: 'ClientPassword123!', icon: Globe },
] as const;

export const LoginPage: React.FC = () => {
  const { user, needsBootstrap, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [selectedRole, setSelectedRole] = useState<string | null>(null);
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');

  if (needsBootstrap) return <Navigate to="/bootstrap" replace />;
  if (user) {
    const dest = user.role === 'admin' ? '/admin/home' : user.role === 'practice' ? '/practice/home' : user.role === 'staff' ? '/staff/home' : '/client/portal';
    return <Navigate to={dest} replace />;
  }

  const selectDemo = (role: (typeof DEMO_ROLES)[number]) => {
    setSelectedRole(role.key);
    setEmail(role.email);
    setPassword(role.password);
    setError('');
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      const u = await login(email, password);
      navigate(u.role === 'admin' ? '/admin/home' : u.role === 'practice' ? '/practice/home' : u.role === 'staff' ? '/staff/home' : '/client/portal');
    } catch (err: any) {
      setError(err.message || 'Invalid credentials');
    }
  };

  const activeLabel = DEMO_ROLES.find((r) => r.key === selectedRole)?.label;

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-white">
      {/* Left Sign-In Form */}
      <div className="lg:col-span-5 flex flex-col justify-center px-8 sm:px-14 py-12 bg-white">
        <div className="max-w-sm w-full mx-auto">
          <div className="flex items-center gap-3 mb-8">
            <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-[#0C2340] to-blue-600 flex items-center justify-center text-white font-bold text-lg shadow-lg shadow-blue-900/20">
              3E
            </div>
            <div>
              <h1 className="text-xl font-extrabold text-slate-900 tracking-tight">3ES Practice CRM</h1>
              <p className="text-xs font-medium text-slate-500">3E&apos;s Accountants · Practice Intelligence</p>
            </div>
          </div>

          <h2 className="text-2xl font-bold text-slate-900 mb-1">Sign in to your workspace</h2>
          <p className="text-sm text-slate-500 mb-5">Select a role below for quick demo login</p>

          {/* 3 Small Demo Role Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-5">
            {DEMO_ROLES.map((r) => {
              const Icon = r.icon;
              const isActive = selectedRole === r.key;
              return (
                <button
                  key={r.key}
                  type="button"
                  onClick={() => selectDemo(r)}
                  className={`flex flex-col items-center justify-center gap-1.5 rounded-xl border py-2.5 px-2 transition-all ${
                    isActive
                      ? 'border-blue-600 bg-blue-50/70 text-blue-700 ring-2 ring-blue-600/20 shadow-sm'
                      : 'border-slate-200 bg-slate-50/60 text-slate-700 hover:border-blue-300 hover:bg-white'
                  }`}
                >
                  <Icon className={`h-4 w-4 ${isActive ? 'text-blue-600' : 'text-slate-500'}`} />
                  <span className="text-xs font-bold">{r.label}</span>
                </button>
              );
            })}
          </div>

          {error && <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}

          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => { setEmail(e.target.value); setSelectedRole(null); }}
                className="input-field"
                placeholder="name@3esaccountants.co.uk"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Password</label>
              <div className="relative">
                <input
                  type={showPw ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => { setPassword(e.target.value); setSelectedRole(null); }}
                  className="input-field pr-10"
                  placeholder="Enter your password"
                />
                <button type="button" onClick={() => setShowPw(!showPw)} className="absolute right-3 top-3 text-slate-400 hover:text-slate-600">
                  {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>
            <button type="submit" className="btn-primary w-full py-3">
              <Lock className="h-4 w-4" /> {activeLabel ? `Sign In as ${activeLabel}` : 'Sign In to 3ES CRM'}
            </button>
          </form>
        </div>
      </div>

      {/* Right 3D Interactive Glass Showcase */}
      <div className="hidden lg:flex lg:col-span-7 relative overflow-hidden bg-gradient-to-br from-[#071526] via-[#0C2340] to-[#0F2F56] text-white p-12 flex-col justify-between">
        <div className="orb-glow absolute -top-24 -right-24 h-96 w-96 rounded-full bg-blue-500/20 blur-3xl pointer-events-none" />
        <div className="orb-glow absolute -bottom-24 -left-16 h-80 w-80 rounded-full bg-emerald-500/20 blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1 text-xs font-medium text-emerald-300 border border-white/15 backdrop-blur-md">
            <ShieldCheck className="h-3.5 w-3.5" /> 3E&apos;s Accountants · UK Practice Intelligence
          </span>
          <h2 className="mt-4 text-3xl font-extrabold leading-tight tracking-tight">
            One Command Center for Every UK Client, Filing &amp; Fee.
          </h2>
        </div>

        <div className="scene-3d relative z-10 my-6 flex items-center justify-center">
          <div className="card-3d-tilt w-full max-w-xl rounded-2xl border border-white/20 bg-white/10 backdrop-blur-xl p-6 shadow-[0_30px_80px_rgba(0,0,0,0.45)]">
            <div className="flex items-center justify-between border-b border-white/15 pb-3 mb-4">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-400" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                <span className="ml-2 text-xs font-semibold text-slate-200">3ES Live Practice Overview</span>
              </div>
              <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-300 border border-emerald-400/30">
                HMRC &amp; Xero Synced
              </span>
            </div>

            <div className="grid grid-cols-3 gap-3 mb-4">
              <div className="float-3d rounded-xl bg-white/10 border border-white/15 p-3">
                <p className="text-[10px] uppercase text-slate-300">UK Clients</p>
                <p className="text-xl font-bold text-white mt-1">18+</p>
                <p className="text-[10px] text-emerald-300">Portal Active</p>
              </div>
              <div className="float-3d rounded-xl bg-white/10 border border-white/15 p-3">
                <p className="text-[10px] uppercase text-slate-300">HMRC Filings</p>
                <p className="text-xl font-bold text-white mt-1">CT600 / VAT</p>
                <p className="text-[10px] text-blue-300">Auto-Tracked</p>
              </div>
              <div className="float-3d rounded-xl bg-white/10 border border-white/15 p-3">
                <p className="text-[10px] uppercase text-slate-300">Xero Billing</p>
                <p className="text-xl font-bold text-emerald-300 mt-1 flex items-center gap-1">£14.8k <TrendingUp className="h-3.5 w-3.5" /></p>
                <p className="text-[10px] text-slate-300">GBP Invoicing</p>
              </div>
            </div>

            <div className="rounded-xl bg-black/25 border border-white/10 p-3.5">
              <div className="flex justify-between text-[11px] text-slate-300 mb-2">
                <span>Monthly Practice Velocity</span>
                <span className="text-emerald-300 font-semibold">94% On-Time</span>
              </div>
              <div className="flex items-end gap-2 h-14">
                {[42, 65, 58, 78, 72, 90, 96].map((h, i) => (
                  <div key={i} className="flex-1 rounded-t-md bg-gradient-to-t from-blue-600 to-emerald-400" style={{ height: `${h}%` }} />
                ))}
              </div>
            </div>
          </div>
        </div>

        <p className="relative z-10 text-xs text-slate-400">
          3E&apos;s Accountants · Harrow · Hitchin · Milton Keynes · Stoke-on-Trent · Birmingham (Co. No. 07085187)
        </p>
      </div>
    </div>
  );
};
