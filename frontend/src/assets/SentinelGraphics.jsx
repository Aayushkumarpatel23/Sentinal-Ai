import React from 'react';

/**
 * Original Valorant Cypher-inspired tactical surveillance optics & geometric vector emblems.
 */
export function SentinelOpticLogo({ className = 'w-9 h-9' }) {
  return (
    <svg viewBox="0 0 64 64" fill="none" className={className} xmlns="http://www.w3.org/2000/svg">
      <polygon
        points="32,4 58,18 58,46 32,60 6,46 6,18"
        stroke="#22d3ee"
        strokeWidth="2"
        fill="rgba(14, 165, 233, 0.08)"
      />
      <polygon
        points="32,12 50,22 50,42 32,52 14,42 14,22"
        stroke="rgba(34,211,238,0.45)"
        strokeWidth="1.2"
        strokeDasharray="4 3"
      />
      <path
        d="M16 32C20.5 24 26 21 32 21C38 21 43.5 24 48 32C43.5 40 38 43 32 43C26 43 20.5 40 16 32Z"
        stroke="#22d3ee"
        strokeWidth="2"
        fill="rgba(34,211,238,0.12)"
      />
      <circle cx="32" cy="32" r="5.5" stroke="#38bdf8" strokeWidth="2" />
      <circle cx="32" cy="32" r="2" fill="#22d3ee" />
      <line x1="32" y1="2" x2="32" y2="10" stroke="#22d3ee" strokeWidth="1.5" />
      <line x1="32" y1="54" x2="32" y2="62" stroke="#22d3ee" strokeWidth="1.5" />
      <line x1="2" y1="32" x2="10" y2="32" stroke="#22d3ee" strokeWidth="1.5" />
      <line x1="54" y1="32" x2="62" y2="32" stroke="#22d3ee" strokeWidth="1.5" />
    </svg>
  );
}

export function CypherTripwireBackdrop() {
  return (
    <svg
      className="pointer-events-none absolute inset-0 h-full w-full opacity-20"
      viewBox="0 0 1200 800"
      fill="none"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <linearGradient id="tripCyan" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.5" />
          <stop offset="100%" stopColor="#0ea5e9" stopOpacity="0.05" />
        </linearGradient>
      </defs>
      <path d="M-40 210 L420 95 L790 340 L1240 160" stroke="url(#tripCyan)" strokeWidth="1.2" />
      <path d="M-20 580 L360 440 L720 620 L1220 480" stroke="url(#tripCyan)" strokeWidth="1" strokeDasharray="6 6" />
      <circle cx="420" cy="95" r="5" stroke="#22d3ee" strokeWidth="1.5" />
      <circle cx="790" cy="340" r="6" stroke="#22d3ee" strokeWidth="1.5" />
      <circle cx="360" cy="440" r="4" fill="#22d3ee" fillOpacity="0.6" />
      <circle cx="720" cy="620" r="5" stroke="#0ea5e9" strokeWidth="1.5" />
      <polygon points="960,120 1080,190 1080,330 960,400 840,330 840,190" stroke="rgba(34,211,238,0.18)" strokeWidth="1" />
    </svg>
  );
}
