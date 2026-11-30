import React from 'react';
import { motion } from 'framer-motion';

export default function StatCard({ title, value, subtitle, icon: Icon, accent = 'cyan', trend }) {
  const accentStyles = {
    cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/25',
    emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/25',
    amber: 'text-amber-400 bg-amber-500/10 border-amber-500/25',
    crimson: 'text-red-400 bg-red-500/10 border-red-500/25',
    blue: 'text-sky-400 bg-sky-500/10 border-sky-500/25',
  }[accent];

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="tactical-panel hud-corner-brackets rounded-xl p-4 transition-colors hover:border-cyan-500/30"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-mono uppercase tracking-widest text-slate-400">{title}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-slate-50 font-mono">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-400">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`flex h-10 w-10 items-center justify-center rounded-lg border ${accentStyles}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
      {trend && (
        <div className="mt-3 border-t border-slate-800/80 pt-2 text-[11px] font-mono text-slate-400">
          {trend}
        </div>
      )}
    </motion.div>
  );
}
