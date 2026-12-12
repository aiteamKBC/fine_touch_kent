import type { Config } from 'tailwindcss'

const v = (name: string) => `var(--${name})`

// Design tokens live in src/styles/tokens.css (spec §6); Tailwind only maps to them.
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: ['selector', '[data-theme="dark"]'],
  theme: {
    screens: {
      xs: '375px',
      sm: '640px',
      md: '768px',
      lg: '1024px',
      xl: '1280px',
      '2xl': '1440px',
    },
    extend: {
      colors: {
        bg: v('bg'),
        surface: v('surface'),
        'surface-2': v('surface-2'),
        tile: v('kent-product-media-bg'),
        fg: v('fg'),
        'fg-muted': v('fg-muted'),
        line: v('line'),
        'line-strong': v('line-strong'),
        gold: v('gold'),
        'gold-soft': v('gold-soft'),
        'gold-text': v('gold-text'),
        walnut: v('walnut'),
        danger: v('danger'),
        success: v('success'),
      },
      fontFamily: {
        sans: v('font-body'),
        serif: v('font-body'),
        display: v('font-display'),
        body: v('font-body'),
      },
      // Type system (styles/typography.css): rem so text follows the browser's size setting.
      fontSize: {
        xs: ['0.875rem', { lineHeight: '1.6' }],
        sm: ['1rem', { lineHeight: '1.6' }],
        base: ['1.0625rem', { lineHeight: '1.8' }],
      },
      borderRadius: { btn: '2px', tile: '4px' },
      boxShadow: { modal: v('shadow-modal') },
      transitionTimingFunction: { lux: 'cubic-bezier(.2,.7,.2,1)' },
      transitionDuration: { 900: '900ms' },
    },
  },
  plugins: [],
} satisfies Config
