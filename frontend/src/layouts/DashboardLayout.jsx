import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Activity,
  BarChart3,
  Bell,
  Camera,
  Cpu,
  Image as ImageIcon,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldAlert,
  UserCheck,
  Users,
  X,
} from 'lucide-react';
import { SentinelOpticLogo } from '../assets/SentinelGraphics';
import AlertCenterDrawer from '../components/AlertCenterDrawer';
import { useAuth } from '../context/AuthContext';
import { useSocket } from '../context/SocketContext';
import api from '../services/api';

const navItems = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/surveillance', label: 'Live Surveillance', icon: Camera },
  { to: '/known-persons', label: 'Known Persons', icon: Users },
  { to: '/events', label: 'Security Events', icon: ShieldAlert },
  { to: '/evidence', label: 'Evidence Gallery', icon: ImageIcon },
  { to: '/ai-detection', label: 'AI Detection', icon: Cpu },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const { connected, framesByCamera, unreadCount, toastAlert, dismissToast } = useSocket();
  const navigate = useNavigate();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [cameraOnlineCount, setCameraOnlineCount] = useState(0);

  useEffect(() => {
    const activeFromFrames = Object.values(framesByCamera).filter((f) => f.status === 'ONLINE').length;
    if (activeFromFrames > 0) {
      setCameraOnlineCount(activeFromFrames);
    } else {
      api
        .get('/api/cameras')
        .then((res) => {
          setCameraOnlineCount((res.data || []).filter((c) => c.is_active).length);
        })
        .catch(() => {});
    }
  }, [framesByCamera]);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="flex min-h-screen bg-[#070a0f] text-slate-100 tactical-grid-bg">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-800/80 bg-[#090d14]/95 lg:flex">
        <div className="flex items-center gap-3 border-b border-slate-800/80 px-5 py-4">
          <SentinelOpticLogo className="h-9 w-9 shrink-0" />
          <div>
            <div className="text-sm font-bold tracking-[0.18em] text-cyan-300">SENTINEL AI</div>
            <div className="text-[10px] font-mono uppercase tracking-widest text-slate-500">Tactical SOC v1.0</div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? 'border border-cyan-500/30 bg-cyan-500/10 text-cyan-300 shadow-[inset_2px_0_0_#22d3ee]'
                    : 'border border-transparent text-slate-400 hover:bg-slate-800/40 hover:text-slate-100'
                }`
              }
            >
              <item.icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-800/80 p-4">
          <div className="rounded-lg border border-slate-800 bg-[#0c121d] p-3">
            <div className="flex items-center justify-between text-[11px] font-mono">
              <span className="text-slate-400">SOCKET TELEMETRY</span>
              <span className={connected ? 'text-emerald-400' : 'text-amber-400'}>
                {connected ? '● LIVE' : '○ RETRY'}
              </span>
            </div>
            <div className="mt-2 flex items-center justify-between text-[11px] font-mono">
              <span className="text-slate-400">OPTICAL SENSORS</span>
              <span className={cameraOnlineCount > 0 ? 'text-cyan-300' : 'text-slate-500'}>
                {cameraOnlineCount} ACTIVE
              </span>
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile Sidebar Drawer */}
      <AnimatePresence>
        {mobileMenu && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileMenu(false)}
              className="fixed inset-0 z-40 bg-black/70 lg:hidden"
            />
            <motion.aside
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              className="fixed left-0 top-0 z-50 flex h-full w-64 flex-col border-r border-slate-800 bg-[#090d14] lg:hidden"
            >
              <div className="flex items-center justify-between border-b border-slate-800 px-4 py-4">
                <div className="flex items-center gap-2.5">
                  <SentinelOpticLogo className="h-8 w-8" />
                  <span className="text-sm font-bold tracking-widest text-cyan-300">SENTINEL AI</span>
                </div>
                <button onClick={() => setMobileMenu(false)} className="text-slate-400 hover:text-white">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="flex-1 space-y-1 p-3">
                {navItems.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    onClick={() => setMobileMenu(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium ${
                        isActive ? 'bg-cyan-500/15 text-cyan-300' : 'text-slate-400 hover:bg-slate-800/50'
                      }`
                    }
                  >
                    <item.icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </NavLink>
                ))}
              </nav>
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main Content Shell */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-800/80 bg-[#080c12]/90 px-4 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenu(true)}
              className="rounded-lg border border-slate-800 p-2 text-slate-300 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2.5 lg:hidden">
              <SentinelOpticLogo className="h-7 w-7" />
              <span className="text-sm font-bold tracking-widest text-cyan-300">SENTINEL AI</span>
            </div>
            <div className="hidden items-center gap-4 lg:flex">
              <div className="flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-mono text-emerald-300">
                <Activity className="h-3.5 w-3.5" />
                <span>SYSTEM ARMED</span>
              </div>
              <div
                className={`flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-mono ${
                  cameraOnlineCount > 0
                    ? 'border-cyan-500/30 bg-cyan-500/10 text-cyan-300'
                    : 'border-slate-700 bg-slate-900 text-slate-400'
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${cameraOnlineCount > 0 ? 'animate-pulse bg-cyan-400' : 'bg-slate-500'}`} />
                <span>{cameraOnlineCount > 0 ? `CAMERA ONLINE (${cameraOnlineCount})` : 'CAMERA STANDBY'}</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => setDrawerOpen(true)}
              className="relative rounded-lg border border-slate-800 bg-[#0d1420] p-2 text-slate-300 transition hover:border-cyan-500/40 hover:text-cyan-300"
              title="Smart Alert Center"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">
                  {unreadCount > 99 ? '99+' : unreadCount}
                </span>
              )}
            </button>

            <div className="hidden items-center gap-2.5 rounded-lg border border-slate-800 bg-[#0d1420] px-3 py-1.5 sm:flex">
              <UserCheck className="h-4 w-4 text-cyan-400" />
              <div className="text-left">
                <div className="text-xs font-semibold text-slate-100">{user?.full_name || 'Operator'}</div>
                <div className="text-[10px] font-mono text-slate-400">{user?.mobile_number}</div>
              </div>
            </div>

            <button
              onClick={handleLogout}
              className="flex items-center gap-1.5 rounded-lg border border-slate-800 bg-[#0d1420] px-3 py-2 text-xs font-medium text-slate-300 transition hover:border-red-500/40 hover:text-red-300"
              title="Secure Logout"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 lg:p-6">
          <Outlet />
        </main>
      </div>

      {/* Real-time Security Alert Toast */}
      <AnimatePresence>
        {toastAlert && (
          <motion.div
            initial={{ opacity: 0, y: 20, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.96 }}
            className="fixed bottom-5 right-5 z-50 w-80 rounded-xl border border-red-500/50 bg-[#120b10]/95 p-4 shadow-alert backdrop-blur-md"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2 text-red-400">
                <ShieldAlert className="h-4 w-4 shrink-0" />
                <span className="text-xs font-mono font-bold uppercase">{toastAlert.severity} ALERT</span>
              </div>
              <button onClick={dismissToast} className="text-slate-400 hover:text-white">
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-1.5 text-sm font-semibold text-white">{toastAlert.label}</p>
            <p className="mt-1 text-xs text-slate-300">{toastAlert.description}</p>
            <div className="mt-3 flex items-center justify-between">
              <button
                onClick={() => {
                  dismissToast();
                  navigate('/events');
                }}
                className="text-xs font-mono text-cyan-300 hover:underline"
              >
                Inspect Event →
              </button>
              {toastAlert.sms_dispatched && (
                <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-mono text-emerald-300">
                  SMS Sent
                </span>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <AlertCenterDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />
    </div>
  );
}
