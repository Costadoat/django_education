import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En production Django sert le build sous /static/
// STATICFILES_DIRS = frontend/dist

export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/static/' : '/',

  plugins: [react()],

  server: {
    port: 5173,

    // Même origine qu'en production :
    // cookies de session et CSRF fonctionnent sans CORS
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/media': 'http://127.0.0.1:8000',
      '/legacy': 'http://127.0.0.1:8000',
      '/admin': 'http://127.0.0.1:8000',
      '/sitemap.xml': 'http://127.0.0.1:8000',
    },
  },

  build: {
    rolldownOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules')) {
            // Bibliothèque de graphiques
            if (id.includes('recharts')) {
              return 'charts'
            }

            // React et React Router
            if (
              id.includes('/react/') ||
              id.includes('/react-dom/') ||
              id.includes('/react-router/') ||
              id.includes('/react-router-dom/')
            ) {
              return 'vendor'
            }
          }
        },
      },
    },
  },

  test: {
    environment: 'node',
  },
}))
