/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // Dark "ML experiment dashboard" palette.
        bg: '#080b12',
        surface: '#0f1420',
        panel: '#141b2b',
        'panel-hi': '#1b2436',
        border: '#222c40',
        'border-hi': '#2e3a52',
        // Accents for live metrics.
        accent: '#22d3ee', // electric cyan
        'accent-soft': '#0e7490',
        success: '#34d399', // green
        warning: '#fbbf24',
        danger: '#f87171',
        muted: '#8a97b0',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(0,0,0,0.4), 0 8px 24px rgba(0,0,0,0.25)',
        glow: '0 0 0 1px rgba(34,211,238,0.25), 0 0 24px rgba(34,211,238,0.15)',
      },
      borderRadius: {
        xl: '0.9rem',
        '2xl': '1.1rem',
      },
    },
  },
  plugins: [],
};
