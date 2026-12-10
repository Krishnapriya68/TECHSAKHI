export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['Manrope', 'Segoe UI', 'sans-serif'], display: ['Plus Jakarta Sans', 'Manrope', 'sans-serif'] },
      colors: { plum: '#5b21b6', ink: '#251d33', blush: '#ec4899' },
      boxShadow: { soft: '0 12px 32px rgba(57, 38, 87, 0.08)' }
    }
  },
  plugins: []
}
