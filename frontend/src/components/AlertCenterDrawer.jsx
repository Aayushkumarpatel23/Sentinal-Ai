import React from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Bell, CheckCheck, MessageSquare, ShieldAlert, X } from 'lucide-react';
import { useSocket } from '../context/SocketContext';

const severityBadge = {
  CRITICAL: 'bg-red-500/20 text-red-300 border-red-500/40',
  HIGH: 'bg-orange-500/20 text-orange-300 border-orange-500/40',
  MEDIUM: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
  LOW: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30',
};

export default function AlertCenterDrawer({ open, onClose }) {
  const { alerts, acknowledgeAlert, acknowledgeAll, unreadCount } = useSocket();

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm"
          />
          <motion.aside
            initial={{ x: 400 }}
            animate={{ x: 0 }}
            exit={{ x: 400 }}
            transition={{ type: 'spring', damping: 28, stiffness: 280 }}
            className="fixed right-0 top-0 z-50 flex h-full w-full max-w-md flex-col border-l border-cyan-500/20 bg-[#0b1018] shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
              <div className="flex items-center gap-2.5">
                <Bell className="h-5 w-5 text-cyan-400" />
                <div>
                  <h2 className="text-sm font-bold tracking-wide text-slate-100 uppercase">Smart Alert Center</h2>
                  <p className="text-[11px] font-mono text-slate-400">{unreadCount} unacknowledged alerts</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {unreadCount > 0 && (
                  <button
                    onClick={acknowledgeAll}
                    className="flex items-center gap-1 rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20"
                  >
                    <CheckCheck className="h-3.5 w-3.5" />
                    Ack All
                  </button>
                )}
                <button onClick={onClose} className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white">
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>

            <div className="flex-1 space-y-3 overflow-y-auto p-4">
              {alerts.length === 0 ? (
                <div className="flex h-48 flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 text-center text-slate-500">
                  <ShieldAlert className="mb-2 h-8 w-8 opacity-40" />
                  <p className="text-sm">Perimeter clear. No security alerts recorded.</p>
                </div>
              ) : (
                alerts.map((alert) => (
                  <div
                    key={alert.id}
                    className={`rounded-xl border p-3.5 transition ${
                      alert.is_acknowledged
                        ? 'border-slate-800/80 bg-slate-900/40 opacity-75'
                        : 'border-cyan-500/25 bg-[#101826]'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span
                        className={`rounded border px-1.5 py-0.5 text-[10px] font-mono font-semibold ${
                          severityBadge[alert.severity] || severityBadge.MEDIUM
                        }`}
                      >
                        {alert.severity}
                      </span>
                      <span className="text-[11px] font-mono text-slate-500">
                        {new Date(alert.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                    <h4 className="mt-2 text-sm font-semibold text-slate-100">{alert.title}</h4>
                    <p className="mt-1 text-xs leading-relaxed text-slate-400">{alert.message}</p>
                    {alert.evidence_url && (
                      <img
                        src={alert.evidence_url}
                        alt="Evidence"
                        className="mt-2.5 h-28 w-full rounded-lg border border-slate-800 object-cover"
                      />
                    )}
                    <div className="mt-3 flex items-center justify-between text-[11px]">
                      <span className="flex items-center gap-1 font-mono text-slate-400">
                        <MessageSquare className="h-3 w-3 text-cyan-400" />
                        {alert.sms_dispatched ? 'SMS Dispatched' : 'Dashboard Only'}
                      </span>
                      {!alert.is_acknowledged && (
                        <button
                          onClick={() => acknowledgeAlert(alert.id)}
                          className="rounded bg-cyan-500/15 px-2.5 py-1 font-mono text-cyan-300 hover:bg-cyan-500/25"
                        >
                          Acknowledge
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}
