import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import { io } from 'socket.io-client';
import api from '../services/api';
import { useAuth } from './AuthContext';

const SocketContext = createContext(null);

export function SocketProvider({ children }) {
  const { isAuthenticated } = useAuth();
  const socketRef = useRef(null);
  const [connected, setConnected] = useState(false);
  const [framesByCamera, setFramesByCamera] = useState({});
  const [alerts, setAlerts] = useState([]);
  const [toastAlert, setToastAlert] = useState(null);

  const loadRecentAlerts = async () => {
    try {
      const res = await api.get('/api/events/alerts/recent?limit=30');
      setAlerts(res.data || []);
    } catch {
      // ignore if offline
    }
  };

  useEffect(() => {
    if (!isAuthenticated) {
      if (socketRef.current) {
        socketRef.current.disconnect();
        socketRef.current = null;
      }
      setConnected(false);
      return;
    }

    loadRecentAlerts();

    const socket = io('/', {
      path: '/socket.io',
      transports: ['websocket', 'polling'],
      reconnectionAttempts: Infinity,
      reconnectionDelay: 1500,
    });
    socketRef.current = socket;

    socket.on('connect', () => setConnected(true));
    socket.on('disconnect', () => setConnected(false));

    socket.on('camera_frame', (payload) => {
      setFramesByCamera((prev) => ({
        ...prev,
        [payload.camera_id]: payload,
      }));
    });

    socket.on('security_alert', (payload) => {
      setAlerts((prev) => [
        {
          id: payload.id,
          event_id: payload.event_id,
          event_uid: payload.event_uid,
          event_type: payload.event_type,
          title: `${payload.severity}: ${payload.label}`,
          message: payload.description,
          severity: payload.severity,
          is_acknowledged: false,
          sms_dispatched: payload.sms_dispatched,
          evidence_url: payload.evidence_url,
          created_at: payload.created_at,
        },
        ...prev.slice(0, 39),
      ]);
      setToastAlert(payload);
      setTimeout(() => {
        setToastAlert((cur) => (cur?.event_uid === payload.event_uid ? null : cur));
      }, 6500);
    });

    return () => {
      socket.disconnect();
    };
  }, [isAuthenticated]);

  const acknowledgeAlert = async (alertId) => {
    await api.post(`/api/events/alerts/${alertId}/acknowledge`);
    setAlerts((prev) => prev.map((a) => (a.id === alertId ? { ...a, is_acknowledged: true } : a)));
  };

  const acknowledgeAll = async () => {
    await api.post('/api/events/alerts/acknowledge-all');
    setAlerts((prev) => prev.map((a) => ({ ...a, is_acknowledged: true })));
  };

  const unreadCount = alerts.filter((a) => !a.is_acknowledged).length;

  return (
    <SocketContext.Provider
      value={{
        connected,
        framesByCamera,
        alerts,
        unreadCount,
        toastAlert,
        dismissToast: () => setToastAlert(null),
        acknowledgeAlert,
        acknowledgeAll,
        refreshAlerts: loadRecentAlerts,
      }}
    >
      {children}
    </SocketContext.Provider>
  );
}

export function useSocket() {
  return useContext(SocketContext);
}
