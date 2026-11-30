import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { SocketProvider } from './context/SocketContext';
import DashboardLayout from './layouts/DashboardLayout';

const AiDetectionPage = lazy(() => import('./pages/AiDetectionPage'));
const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage'));
const EvidenceGalleryPage = lazy(() => import('./pages/EvidenceGalleryPage'));
const KnownPersonsPage = lazy(() => import('./pages/KnownPersonsPage'));
const LiveSurveillancePage = lazy(() => import('./pages/LiveSurveillancePage'));
const LoginPage = lazy(() => import('./pages/LoginPage'));
const OverviewPage = lazy(() => import('./pages/OverviewPage'));
const SecurityEventsPage = lazy(() => import('./pages/SecurityEventsPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));

function PageLoader() {
  return (
    <div className="flex h-64 w-full items-center justify-center font-mono text-xs tracking-wider text-cyan-400">
      <div className="flex items-center space-x-3">
        <div className="h-4 w-4 animate-spin rounded-full border-2 border-cyan-400 border-t-transparent" />
        <span className="uppercase">Loading Sentinel Module...</span>
      </div>
    </div>
  );
}

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#070a0f] font-mono text-sm text-cyan-400">
        INITIALIZING SENTINEL AI CONSOLE...
      </div>
    );
  }
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <SocketProvider>
        <BrowserRouter>
          <Suspense fallback={<PageLoader />}>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <DashboardLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<OverviewPage />} />
                <Route path="surveillance" element={<LiveSurveillancePage />} />
                <Route path="known-persons" element={<KnownPersonsPage />} />
                <Route path="events" element={<SecurityEventsPage />} />
                <Route path="evidence" element={<EvidenceGalleryPage />} />
                <Route path="ai-detection" element={<AiDetectionPage />} />
                <Route path="analytics" element={<AnalyticsPage />} />
                <Route path="settings" element={<SettingsPage />} />
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </SocketProvider>
    </AuthProvider>
  );
}
