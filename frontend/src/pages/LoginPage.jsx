import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowRight, KeyRound, Lock, Phone, ShieldCheck, Smartphone, UserPlus } from 'lucide-react';
import { CypherTripwireBackdrop, SentinelOpticLogo } from '../assets/SentinelGraphics';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

const COUNTRY_CODES = [
  { code: '+91', label: 'India (+91)' },
  { code: '+1', label: 'USA / Canada (+1)' },
  { code: '+44', label: 'UK (+44)' },
  { code: '+971', label: 'UAE (+971)' },
  { code: '+65', label: 'Singapore (+65)' },
  { code: '+61', label: 'Australia (+61)' },
];

export default function LoginPage() {
  const { saveSession } = useAuth();
  const navigate = useNavigate();

  // mode: 'otp_login' | 'password_login' | 'register' | 'recovery'
  const [mode, setMode] = useState('otp_login');
  const [step, setStep] = useState('input'); // 'input' | 'verify_otp'

  const [countryCode, setCountryCode] = useState('+91');
  const [mobileNumber, setMobileNumber] = useState('');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [otp, setOtp] = useState('');

  const [devMockOtp, setDevMockOtp] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');

  const resetMessages = () => {
    setError('');
    setInfo('');
  };

  const handleSendOtp = async (purpose) => {
    resetMessages();
    setLoading(true);
    try {
      const res = await api.post('/api/auth/send-otp', {
        country_code: countryCode,
        mobile_number: mobileNumber,
        purpose,
      });
      setStep('verify_otp');
      if (res.data.mock_otp_mode && res.data.dev_mock_otp) {
        setDevMockOtp(res.data.dev_mock_otp);
        setInfo('Development Mock OTP Mode active (Twilio not configured).');
      } else {
        setDevMockOtp('');
        setInfo(`Verification OTP sent via SMS to ${res.data.mobile_number}.`);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to dispatch OTP.');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtpLogin = async (e) => {
    e.preventDefault();
    resetMessages();
    setLoading(true);
    try {
      const res = await api.post('/api/auth/verify-otp', {
        country_code: countryCode,
        mobile_number: mobileNumber,
        otp,
        purpose: 'login',
      });
      saveSession(res.data.access_token, res.data.user);
      navigate('/');
    } catch (err) {
      setError(err?.response?.data?.detail || 'OTP verification failed.');
    } finally {
      setLoading(false);
    }
  };

  const handlePasswordLogin = async (e) => {
    e.preventDefault();
    resetMessages();
    setLoading(true);
    try {
      const res = await api.post('/api/auth/login', {
        country_code: countryCode,
        mobile_number: mobileNumber,
        password,
      });
      saveSession(res.data.access_token, res.data.user);
      navigate('/');
    } catch (err) {
      setError(err?.response?.data?.detail || 'Invalid credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    resetMessages();
    setLoading(true);
    try {
      const res = await api.post('/api/auth/register', {
        full_name: fullName,
        country_code: countryCode,
        mobile_number: mobileNumber,
        email: email || null,
        password,
        otp: otp || null,
      });
      saveSession(res.data.access_token, res.data.user);
      navigate('/');
    } catch (err) {
      setError(err?.response?.data?.detail || 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    resetMessages();
    setLoading(true);
    try {
      await api.post('/api/auth/reset-password', {
        country_code: countryCode,
        mobile_number: mobileNumber,
        otp,
        new_password: password,
      });
      setMode('password_login');
      setStep('input');
      setOtp('');
      setPassword('');
      setInfo('Password reset complete. Sign in with your new credentials.');
    } catch (err) {
      setError(err?.response?.data?.detail || 'Password recovery failed.');
    } finally {
      setLoading(false);
    }
  };

  const fillDemoAccount = () => {
    setCountryCode('+91');
    setMobileNumber('9999999999');
    setPassword('Sentinel@2026');
    setMode('password_login');
    setStep('input');
    resetMessages();
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#06090e] px-4 py-10 tactical-grid-bg">
      <CypherTripwireBackdrop />

      <div className="relative z-10 grid w-full max-w-5xl grid-cols-1 overflow-hidden rounded-2xl border border-cyan-500/20 bg-[#0b1018]/95 shadow-2xl lg:grid-cols-12">
        {/* Left Tactical Briefing Column */}
        <div className="flex flex-col justify-between border-b border-slate-800/80 bg-gradient-to-br from-[#0e1726] via-[#0a101b] to-[#070a10] p-8 lg:col-span-5 lg:border-b-0 lg:border-r">
          <div>
            <div className="flex items-center gap-3">
              <SentinelOpticLogo className="h-11 w-11" />
              <div>
                <h1 className="text-xl font-bold tracking-[0.2em] text-cyan-300">SENTINEL AI</h1>
                <p className="text-[11px] font-mono uppercase tracking-widest text-slate-400">
                  Autonomous Threat Intelligence
                </p>
              </div>
            </div>

            <h2 className="mt-8 text-2xl font-bold leading-tight text-white">
              Intelligent Optical Surveillance & Real-Time Threat Response
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              Multi-stage computer vision command center powered by YOLOv8 object & weapon inference, InsightFace biometric
              matching, ByteTrack tracking, and pose-based anomaly analysis.
            </p>

            <div className="mt-8 space-y-3 text-xs font-mono text-slate-300">
              <div className="flex items-center gap-2.5 rounded-lg border border-slate-800 bg-[#0d1420]/70 p-3">
                <ShieldCheck className="h-4 w-4 text-cyan-400 shrink-0" />
                <span>Real-time Weapon & Restricted Zone Intrusion Alerts</span>
              </div>
              <div className="flex items-center gap-2.5 rounded-lg border border-slate-800 bg-[#0d1420]/70 p-3">
                <Smartphone className="h-4 w-4 text-cyan-400 shrink-0" />
                <span>SMS OTP Authentication & Emergency Dispatch</span>
              </div>
            </div>
          </div>

          <div className="mt-8 border-t border-slate-800/80 pt-4">
            <button
              type="button"
              onClick={fillDemoAccount}
              className="w-full rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-2 text-xs font-mono text-cyan-300 transition hover:bg-cyan-500/20"
            >
              Use Default Operator (+91 9999999999 / Sentinel@2026)
            </button>
          </div>
        </div>

        {/* Right Authentication Form Column */}
        <div className="p-8 lg:col-span-7">
          {/* Mode Tabs */}
          <div className="mb-6 flex flex-wrap gap-2 border-b border-slate-800 pb-4">
            {[
              { id: 'otp_login', label: 'OTP Login' },
              { id: 'password_login', label: 'Password' },
              { id: 'register', label: 'Register' },
              { id: 'recovery', label: 'Recover' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setMode(tab.id);
                  setStep('input');
                  setDevMockOtp('');
                  resetMessages();
                }}
                className={`rounded-lg px-3.5 py-1.5 text-xs font-mono uppercase tracking-wider transition ${
                  mode === tab.id
                    ? 'border border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                    : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {error && (
            <div className="mb-4 rounded-lg border border-red-500/40 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-300">
              {error}
            </div>
          )}
          {info && (
            <div className="mb-4 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3.5 py-2.5 text-xs text-cyan-200">
              {info}
            </div>
          )}
          {devMockOtp && (
            <div className="mb-4 flex items-center justify-between rounded-lg border border-amber-500/40 bg-amber-500/10 px-3.5 py-2.5 text-xs font-mono text-amber-200">
              <span>DEV MOCK OTP: <strong className="text-sm text-white">{devMockOtp}</strong></span>
              <button
                type="button"
                onClick={() => setOtp(devMockOtp)}
                className="rounded bg-amber-500/20 px-2 py-0.5 text-[11px] text-amber-200 hover:bg-amber-500/30"
              >
                Autofill
              </button>
            </div>
          )}

          {/* Shared Mobile Number Input */}
          <div className="space-y-4">
            {mode === 'register' && (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">Operator Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Aayush Sharma"
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">Email (Optional)</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="operator@domain.com"
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">Mobile Number</label>
              <div className="flex gap-2">
                <select
                  value={countryCode}
                  onChange={(e) => setCountryCode(e.target.value)}
                  className="w-36 rounded-lg border border-slate-700 bg-[#0d1420] px-2.5 py-2.5 text-sm text-slate-200 outline-none focus:border-cyan-400"
                >
                  {COUNTRY_CODES.map((c) => (
                    <option key={c.code} value={c.code}>
                      {c.label}
                    </option>
                  ))}
                </select>
                <div className="relative flex-1">
                  <Phone className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
                  <input
                    type="tel"
                    required
                    value={mobileNumber}
                    onChange={(e) => setMobileNumber(e.target.value)}
                    placeholder="9876543210"
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] py-2.5 pl-9 pr-3.5 text-sm font-mono text-white outline-none focus:border-cyan-400"
                  />
                </div>
              </div>
            </div>

            {/* OTP LOGIN FLOW */}
            {mode === 'otp_login' && step === 'input' && (
              <button
                type="button"
                disabled={loading || !mobileNumber}
                onClick={() => handleSendOtp('login')}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-bold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50"
              >
                <span>{loading ? 'Sending OTP...' : 'Send Verification OTP'}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            )}

            {mode === 'otp_login' && step === 'verify_otp' && (
              <form onSubmit={handleVerifyOtpLogin} className="space-y-4">
                <div>
                  <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">Enter 6-Digit OTP</label>
                  <div className="relative">
                    <KeyRound className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
                    <input
                      type="text"
                      required
                      maxLength={6}
                      value={otp}
                      onChange={(e) => setOtp(e.target.value)}
                      placeholder="123456"
                      className="w-full rounded-lg border border-slate-700 bg-[#0d1420] py-2.5 pl-9 pr-3.5 text-center text-lg font-mono tracking-[0.4em] text-white outline-none focus:border-cyan-400"
                    />
                  </div>
                </div>
                <div className="flex gap-3">
                  <button
                    type="button"
                    onClick={() => handleSendOtp('login')}
                    className="rounded-lg border border-slate-700 px-4 py-2.5 text-xs font-mono text-slate-300 hover:bg-slate-800"
                  >
                    Resend
                  </button>
                  <button
                    type="submit"
                    disabled={loading}
                    className="flex flex-1 items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
                  >
                    <span>{loading ? 'Verifying...' : 'Verify & Access Console'}</span>
                  </button>
                </div>
              </form>
            )}

            {/* PASSWORD LOGIN FLOW */}
            {mode === 'password_login' && (
              <form onSubmit={handlePasswordLogin} className="space-y-4">
                <div>
                  <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">Password</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
                    <input
                      type="password"
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••"
                      className="w-full rounded-lg border border-slate-700 bg-[#0d1420] py-2.5 pl-9 pr-3.5 text-sm text-white outline-none focus:border-cyan-400"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-bold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50"
                >
                  <span>{loading ? 'Authenticating...' : 'Sign In to Command Center'}</span>
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>
            )}

            {/* REGISTER FLOW */}
            {mode === 'register' && (
              <form onSubmit={handleRegister} className="space-y-4">
                <div>
                  <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">Password</label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
                  />
                </div>
                <div className="flex items-end gap-2">
                  <div className="flex-1">
                    <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">
                      SMS OTP (Optional verification)
                    </label>
                    <input
                      type="text"
                      maxLength={6}
                      value={otp}
                      onChange={(e) => setOtp(e.target.value)}
                      placeholder="6-digit code"
                      className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3.5 py-2.5 text-sm font-mono text-white outline-none focus:border-cyan-400"
                    />
                  </div>
                  <button
                    type="button"
                    disabled={loading || !mobileNumber}
                    onClick={() => handleSendOtp('register')}
                    className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-4 py-2.5 text-xs font-mono text-cyan-300 hover:bg-cyan-500/20 disabled:opacity-50"
                  >
                    Send OTP
                  </button>
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
                >
                  <UserPlus className="h-4 w-4" />
                  <span>{loading ? 'Creating Operator...' : 'Register Operator Account'}</span>
                </button>
              </form>
            )}

            {/* ACCOUNT RECOVERY FLOW */}
            {mode === 'recovery' && step === 'input' && (
              <button
                type="button"
                disabled={loading || !mobileNumber}
                onClick={() => handleSendOtp('recovery')}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
              >
                <span>{loading ? 'Sending Recovery OTP...' : 'Send Account Recovery OTP'}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            )}

            {mode === 'recovery' && step === 'verify_otp' && (
              <form onSubmit={handleResetPassword} className="space-y-4">
                <div>
                  <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">Recovery OTP</label>
                  <input
                    type="text"
                    required
                    value={otp}
                    onChange={(e) => setOtp(e.target.value)}
                    placeholder="123456"
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3.5 py-2.5 text-sm font-mono text-white outline-none focus:border-cyan-400"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-mono uppercase text-slate-400">New Password</label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="New secure password"
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
                >
                  {loading ? 'Updating Password...' : 'Reset Password'}
                </button>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
