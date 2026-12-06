import React from 'react';

export const StatCard: React.FC<{ label: string; value: string | number; sublabel?: string; icon?: React.ReactNode; accent?: string }> = ({
  label,
  value,
  sublabel,
  icon,
  accent = 'bg-blue-50 text-blue-600 ring-1 ring-blue-100',
}) => (
  <div className="card p-5 relative overflow-hidden group hover:-translate-y-1">
    <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-[#0C2340] via-brand-600 to-emerald-500 opacity-80" />
    <div className="flex items-start justify-between pt-1">
      <div>
        <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">{label}</p>
        <p className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900">{value}</p>
        {sublabel && <p className="mt-1.5 text-xs font-medium text-slate-500">{sublabel}</p>}
      </div>
      {icon && <div className={`rounded-xl p-3 shadow-sm group-hover:scale-110 transition-transform ${accent}`}>{icon}</div>}
    </div>
  </div>
);
