/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  // RUKO is light-theme only; no dark: utilities are used.
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#087F6D',
          strong: '#124C43',
        },
        surface: '#FFFFFF',
        background: '#F8FAFC',
        'text-primary': '#172B36',
        'text-secondary': '#526471',
        border: '#E2E8F0',
        success: '#15803D',
        warning: '#B45309',
        danger: '#DC2626',
      },
      fontFamily: {
        // System font stack — no external font dependency.
        sans: [
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'Roboto',
          '"Helvetica Neue"',
          'Arial',
          '"Noto Sans"',
          'sans-serif',
        ],
      },
    },
  },
  plugins: [],
}
