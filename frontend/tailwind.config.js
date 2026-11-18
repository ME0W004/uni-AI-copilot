/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        sans: ['Vazirmatn', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      colors: {
        // High-end institutional neutral palette (Zinc / Slate heritage)
        paper: {
          50: '#fbfbfb',
          100: '#f7f7f8',
          200: '#ececed',
          300: '#dcdde0',
          800: '#1c1c1f',
          900: '#141416',
          950: '#0c0c0e',
        },
        ink: {
          50: '#f8fafc',
          100: '#f1f5f9',
          200: '#e2e8f0',
          300: '#cbd5e1',
          400: '#94a3b8',
          500: '#64748b',
          600: '#475569',
          700: '#334155',
          800: '#1e293b',
          900: '#0f172a',
          950: '#020617',
        },
        accent: {
          blue: '#2563eb',
          navy: '#1e3a8a',
          emerald: '#059669',
          amber: '#d97706',
        }
      },
      boxShadow: {
        'dock': '0 4px 24px -2px rgba(0, 0, 0, 0.06), 0 2px 6px -1px rgba(0, 0, 0, 0.04)',
        'drawer': '-8px 0 32px -4px rgba(0, 0, 0, 0.12)',
      }
    },
  },
  plugins: [],
}
