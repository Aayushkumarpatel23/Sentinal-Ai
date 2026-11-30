/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        sentinel: {
          bg: '#070a0f',
          panel: '#0c1119',
          card: '#111824',
          border: 'rgba(148, 163, 184, 0.14)',
          cyan: '#22d3ee',
          blue: '#0ea5e9',
          crimson: '#ef4444',
          amber: '#f59e0b',
          emerald: '#10b981',
        },
      },
      fontFamily: {
        sans: ['"Space Grotesk"', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        tactical: '0 0 0 1px rgba(34, 211, 238, 0.16), 0 12px 32px -12px rgba(0, 0, 0, 0.85)',
        alert: '0 0 0 1px rgba(239, 68, 68, 0.4), 0 0 24px -8px rgba(239, 68, 68, 0.45)',
      },
    },
  },
  plugins: [],
};
