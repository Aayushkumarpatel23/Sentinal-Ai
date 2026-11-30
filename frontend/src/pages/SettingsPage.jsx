import React, { useEffect, useState } from 'react';
import { Activity, BellRing, Lock, MessageSquare, Plus, Save, Send, Trash2, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [profileName, setProfileName] = useState(user?.full_name || '');
  const [profileEmail, setProfileEmail] = useState(user?.email || '');

  const [settings, setSettings] = useState(null);
  const [contacts, setContacts] = useState([]);
  const [smsLogs, setSmsLogs] = useState([]);
  const [smsStatus, setSmsStatus] = useState({ gateway_configured: false, mock_mode: true });
  const [health, setHealth] = useState(null);

  const [newContact, setNewContact] = useState({ name: '', country_code: '+91', mobile_number: '', role: 'Security Lead' });
  const [msg, setMsg] = useState('');

  const loadAll = async () => {
    const [sRes, cRes, lRes, hRes] = await Promise.all([
      api.get('/api/settings/detection'),
      api.get('/api/settings/contacts'),
      api.get('/api/settings/sms-logs'),
      api.get('/api/system/health'),
    ]);
    setSettings(sRes.data);
    setContacts(cRes.data || []);
    setSmsLogs(lRes.data?.logs || []);
    setSmsStatus({ gateway_configured: lRes.data?.gateway_configured, mock_mode: lRes.data?.mock_mode });
    setHealth(hRes.data);
  };

  useEffect(() => {
    loadAll().catch(console.error);
  }, []);

  const flash = (text) => {
    setMsg(text);
    setTimeout(() => setMsg(''), 4000);
  };

  const saveProfile = async (e) => {
    e.preventDefault();
    await api.put('/api/auth/me', { full_name: profileName, email: profileEmail });
    await refreshUser();
    flash('Operator profile updated.');
  };

  const saveSettings = async () => {
    const res = await api.put('/api/settings/detection', settings);
    setSettings(res.data);
    flash('Security, Privacy & SMS settings saved.');
  };

  const addContact = async (e) => {
    e.preventDefault();
    await api.post('/api/settings/contacts', newContact);
    setNewContact({ name: '', country_code: '+91', mobile_number: '', role: 'Security Lead' });
    await loadAll();
    flash('Emergency SMS contact added.');
  };

  const sendTestSms = async (contact) => {
    const res = await api.post('/api/settings/sms-test', null, {
      params: { country_code: contact.country_code, mobile_number: contact.mobile_number },
    });
    await loadAll();
    flash(`Test SMS ${res.data.status} via ${res.data.provider} to ${res.data.recipient}`);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-wide text-white">System Settings, SMS Alerts & Privacy</h1>
        <p className="text-xs font-mono text-slate-400">
          Configure Twilio SMS dispatch, emergency contacts, privacy mode, retention & system health
        </p>
      </div>

      {msg && (
        <div className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-xs font-mono text-cyan-200">
          {msg}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Operator Profile + Privacy Mode */}
        <div className="space-y-6 xl:col-span-5">
          <form onSubmit={saveProfile} className="tactical-panel space-y-3 rounded-xl p-5 text-xs">
            <div className="flex items-center gap-2 text-sm font-bold uppercase text-white">
              <User className="h-4 w-4 text-cyan-400" />
              <span>Operator Profile</span>
            </div>
            <div>
              <label className="mb-1 block font-mono text-slate-400">Full Name</label>
              <input
                value={profileName}
                onChange={(e) => setProfileName(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-slate-400">Mobile (Verified)</label>
              <input disabled value={user?.mobile_number || ''} className="w-full rounded-lg border border-slate-800 bg-[#090e16] px-3 py-2 font-mono text-slate-400" />
            </div>
            <div>
              <label className="mb-1 block font-mono text-slate-400">Email</label>
              <input
                value={profileEmail}
                onChange={(e) => setProfileEmail(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
              />
            </div>
            <button type="submit" className="rounded-lg bg-cyan-500 px-4 py-2 font-bold text-slate-950 hover:bg-cyan-400">
              Update Profile
            </button>
          </form>

          {settings && (
            <div className="tactical-panel space-y-4 rounded-xl p-5 text-xs">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm font-bold uppercase text-white">
                  <Lock className="h-4 w-4 text-cyan-400" />
                  <span>Privacy & Retention Policy</span>
                </div>
                <button
                  onClick={saveSettings}
                  className="flex items-center gap-1 rounded bg-cyan-500 px-3 py-1.5 font-bold text-slate-950"
                >
                  <Save className="h-3.5 w-3.5" /> Save
                </button>
              </div>

              <label className="flex cursor-pointer items-center justify-between rounded-lg border border-slate-800 bg-[#0b111b] p-3">
                <div>
                  <div className="font-semibold text-white">Privacy Mode</div>
                  <div className="text-[11px] text-slate-400">Suspend AI frame logging & evidence capture</div>
                </div>
                <input
                  type="checkbox"
                  checked={settings.privacy_mode}
                  onChange={(e) => setSettings({ ...settings, privacy_mode: e.target.checked })}
                  className="h-4 w-4 accent-amber-400"
                />
              </label>

              <label className="flex cursor-pointer items-center justify-between rounded-lg border border-slate-800 bg-[#0b111b] p-3">
                <div>
                  <div className="font-semibold text-white">Protect Sensitive Evidence</div>
                  <div className="text-[11px] text-slate-400">Mark newly captured evidence as access-restricted</div>
                </div>
                <input
                  type="checkbox"
                  checked={settings.restrict_sensitive_evidence}
                  onChange={(e) => setSettings({ ...settings, restrict_sensitive_evidence: e.target.checked })}
                  className="h-4 w-4 accent-cyan-400"
                />
              </label>

              <div>
                <label className="mb-1 block font-mono text-slate-400">Evidence Retention (Days)</label>
                <input
                  type="number"
                  min="1"
                  max="3650"
                  value={settings.evidence_retention_days}
                  onChange={(e) => setSettings({ ...settings, evidence_retention_days: Number(e.target.value) })}
                  className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 font-mono text-white"
                />
              </div>
            </div>
          )}

          {/* System Health Snapshot */}
          {health && (
            <div className="tactical-panel space-y-2 rounded-xl p-5 text-xs font-mono">
              <div className="mb-2 flex items-center gap-2 text-sm font-sans font-bold uppercase text-white">
                <Activity className="h-4 w-4 text-emerald-400" />
                <span>System Health Diagnostics</span>
              </div>
              <div className="flex justify-between text-slate-300">
                <span>CPU Utilization</span>
                <span className="text-cyan-300">{health.cpu_percent}%</span>
              </div>
              <div className="flex justify-between text-slate-300">
                <span>RAM Utilization</span>
                <span className="text-cyan-300">
                  {health.ram_used_gb} / {health.ram_total_gb} GB ({health.ram_percent}%)
                </span>
              </div>
              <div className="flex justify-between text-slate-300">
                <span>Compute Device</span>
                <span className="text-emerald-300">{health.ai_engine?.device?.toUpperCase()}</span>
              </div>
            </div>
          )}
        </div>

        {/* SMS Alert Categories, Emergency Contacts & Logs */}
        <div className="space-y-6 xl:col-span-7">
          {settings && (
            <div className="tactical-panel space-y-4 rounded-xl p-5 text-xs">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm font-bold uppercase text-white">
                  <BellRing className="h-4 w-4 text-cyan-400" />
                  <span>SMS Alert Triggers & Cooldown</span>
                </div>
                <span
                  className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                    smsStatus.gateway_configured
                      ? 'bg-emerald-500/20 text-emerald-300'
                      : 'bg-amber-500/20 text-amber-300'
                  }`}
                >
                  {smsStatus.gateway_configured ? 'TWILIO LIVE' : 'DEV MOCK SMS MODE'}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                {[
                  ['sms_on_intrusion', 'Unknown Person in Restricted Zone'],
                  ['sms_on_weapon', 'Weapon Detection (CRITICAL)'],
                  ['sms_on_suspicious_activity', 'Fighting / Fall / Suspicious Activity'],
                  ['sms_on_unauthorized', 'After-Hours / Unauthorized Access'],
                ].map(([field, label]) => (
                  <label key={field} className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-[#0b111b] p-2.5">
                    <input
                      type="checkbox"
                      checked={Boolean(settings[field])}
                      onChange={(e) => setSettings({ ...settings, [field]: e.target.checked })}
                      className="accent-cyan-400"
                    />
                    <span className="text-slate-200">{label}</span>
                  </label>
                ))}
              </div>

              <div className="flex items-end gap-3">
                <div className="flex-1">
                  <label className="mb-1 block font-mono text-slate-400">SMS Cooldown (Seconds per recipient/category)</label>
                  <input
                    type="number"
                    min="10"
                    max="3600"
                    value={settings.sms_cooldown_seconds}
                    onChange={(e) => setSettings({ ...settings, sms_cooldown_seconds: Number(e.target.value) })}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 font-mono text-white"
                  />
                </div>
                <button
                  onClick={saveSettings}
                  className="rounded-lg bg-cyan-500 px-4 py-2 font-bold text-slate-950 hover:bg-cyan-400"
                >
                  Save SMS Rules
                </button>
              </div>
            </div>
          )}

          {/* Emergency Contacts */}
          <div className="tactical-panel space-y-4 rounded-xl p-5 text-xs">
            <div className="flex items-center gap-2 text-sm font-bold uppercase text-white">
              <MessageSquare className="h-4 w-4 text-cyan-400" />
              <span>Emergency SMS Recipients</span>
            </div>

            <form onSubmit={addContact} className="grid grid-cols-1 gap-2 sm:grid-cols-12">
              <input
                required
                placeholder="Contact Name"
                value={newContact.name}
                onChange={(e) => setNewContact({ ...newContact, name: e.target.value })}
                className="rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white sm:col-span-4"
              />
              <input
                value={newContact.country_code}
                onChange={(e) => setNewContact({ ...newContact, country_code: e.target.value })}
                className="rounded-lg border border-slate-700 bg-[#0d1420] px-2.5 py-2 font-mono text-white sm:col-span-2"
              />
              <input
                required
                placeholder="Mobile Number"
                value={newContact.mobile_number}
                onChange={(e) => setNewContact({ ...newContact, mobile_number: e.target.value })}
                className="rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 font-mono text-white sm:col-span-4"
              />
              <button
                type="submit"
                className="flex items-center justify-center gap-1 rounded-lg bg-cyan-500 px-3 py-2 font-bold text-slate-950 sm:col-span-2"
              >
                <Plus className="h-3.5 w-3.5" /> Add
              </button>
            </form>

            <div className="space-y-2">
              {contacts.map((c) => (
                <div key={c.id} className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#0b111b] px-3 py-2">
                  <div>
                    <div className="font-semibold text-white">{c.name}</div>
                    <div className="font-mono text-[11px] text-slate-400">
                      {c.mobile_number} · {c.role}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => sendTestSms(c)}
                      className="flex items-center gap-1 rounded border border-cyan-500/30 bg-cyan-500/10 px-2 py-1 font-mono text-[11px] text-cyan-300"
                    >
                      <Send className="h-3 w-3" /> Test
                    </button>
                    <button
                      onClick={async () => {
                        await api.patch(`/api/settings/contacts/${c.id}/toggle`);
                        await loadAll();
                      }}
                      className={`rounded px-2 py-1 font-mono text-[10px] ${
                        c.is_active ? 'bg-emerald-500/20 text-emerald-300' : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {c.is_active ? 'ACTIVE' : 'MUTED'}
                    </button>
                    <button
                      onClick={async () => {
                        await api.delete(`/api/settings/contacts/${c.id}`);
                        await loadAll();
                      }}
                      className="text-slate-500 hover:text-red-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* SMS Delivery Logs */}
            <div className="pt-2">
              <h3 className="mb-2 font-mono text-[11px] uppercase text-slate-400">Recent SMS Delivery Logs</h3>
              <div className="max-h-48 space-y-1.5 overflow-y-auto font-mono text-[11px]">
                {smsLogs.length === 0 ? (
                  <p className="text-slate-500">No SMS transmissions logged yet.</p>
                ) : (
                  smsLogs.map((l) => (
                    <div key={l.id} className="rounded border border-slate-800 bg-[#080c13] px-3 py-2">
                      <div className="flex justify-between">
                        <span className="text-cyan-300">{l.recipient_number} ({l.category})</span>
                        <span className={l.status === 'FAILED' ? 'text-red-400' : 'text-emerald-400'}>{l.status}</span>
                      </div>
                      <p className="mt-1 text-slate-400">{l.message_body}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
