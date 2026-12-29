import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'
import { fileURLToPath, URL } from 'node:url'
import fs from 'node:fs'
import path from 'node:path'

function cleanStaleAssets() {
  return {
    name: 'clean-stale-assets',
    buildStart() {
      const currentDir = typeof import.meta.dirname !== 'undefined' ? import.meta.dirname : fileURLToPath(new URL('.', import.meta.url))
      const staticDir = path.resolve(currentDir, '../static')
      const assetsDir = path.join(staticDir, 'assets')
      // Remove stale assets bundle directory so deleted/re-hashed chunks don't accumulate
      if (fs.existsSync(assetsDir)) {
        fs.rmSync(assetsDir, { recursive: true, force: true })
      }
      // Remove stale workbox scripts in static directory
      if (fs.existsSync(staticDir)) {
        const files = fs.readdirSync(staticDir)
        for (const file of files) {
          if (file.startsWith('workbox-') && file.endsWith('.js')) {
            try {
              fs.unlinkSync(path.join(staticDir, file))
            } catch {
              // ignore
            }
          }
        }
      }
    }
  }
}


/**
 * Wrap every `:hover` rule in `@media (hover: hover) and (pointer: fine)` so
 * hover styles only apply on real mouse/trackpad devices. Prevents "sticky
 * hover" on touchscreens, where a tapped element keeps its hover state.
 */
function hoverOnlyOnPointerDevices() {
  const MEDIA = '(hover: hover) and (pointer: fine)'
  return {
    postcssPlugin: 'hover-only-on-pointer-devices',
    Rule(rule: any, { AtRule }: any) {
      if (rule.__hoverProcessed || !rule.selector?.includes(':hover')) return
      for (let p = rule.parent; p; p = p.parent) {
        if (p.type === 'atrule' && (p.name === 'keyframes' || p.params?.includes('hover: hover'))) return
      }
      const hoverSel = rule.selectors.filter((s: string) => s.includes(':hover'))
      const otherSel = rule.selectors.filter((s: string) => !s.includes(':hover'))
      const media = new AtRule({ name: 'media', params: MEDIA })
      const clone = rule.clone({ selectors: hoverSel })
      clone.__hoverProcessed = true
      media.append(clone)
      rule.after(media)
      if (otherSel.length) {
        rule.selectors = otherSel
        rule.__hoverProcessed = true
      } else {
        rule.remove()
      }
    }
  }
}
hoverOnlyOnPointerDevices.postcss = true

// https://vitejs.dev/config/
export default defineConfig({
  css: {
    postcss: {
      plugins: [hoverOnlyOnPointerDevices()]
    }
  },
  plugins: [
    cleanStaleAssets(),
    vue(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.ico', 'favicon.svg', 'apple-touch-icon.png', 'masked-icon.svg', 'pwa-192x192.png', 'pwa-512x512.png'],
      manifest: {
        name: 'Lunch Expense Tracker',
        short_name: 'LunchTrack',
        description: 'ติดตามค่าอาหารกลางวันรายวัน สำหรับนักเรียนไทย',
        theme_color: '#1B4D3E',
        background_color: '#FAF8F5',
        display: 'standalone',
        orientation: 'portrait-primary',
        scope: '/',
        start_url: '/',
        icons: [
          {
            src: '/pwa-192x192.png',
            sizes: '192x192',
            type: 'image/png'
          },
          {
            src: '/pwa-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any maskable'
          }
        ],
        categories: ['finance', 'productivity', 'education'],
        lang: 'th-TH',
        dir: 'ltr'
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        runtimeCaching: [
          {
            urlPattern: /(?:^|\/\/[^/]+)\/api\/(?!auth\/|profile|expenses\/export).*/i,
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              networkTimeoutSeconds: 4,
              expiration: {
                maxEntries: 100,
                maxAgeSeconds: 60 * 60 * 24 // 24 hours
              },
              cacheableResponse: {
                statuses: [200]
              }
            }
          }
        ]
      }
    })
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    host: true,
    allowedHosts: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        secure: false
      }
    }
  },
  build: {
    outDir: '../static',
    emptyOutDir: false,
    rolldownOptions: {
      output: {
        entryFileNames: `assets/[name]-[hash].js`,
        chunkFileNames: `assets/[name]-[hash].js`,
        assetFileNames: `assets/[name]-[hash].[ext]`,
        codeSplitting: {
          groups: [
            {
              name: 'vendor-vue',
              test: /[\\/]node_modules[\\/](?:vue|@vue|vue-router|pinia)[\\/]/,
              priority: 40
            },
            {
              name: 'vendor-primevue-theme',
              test: /[\\/]node_modules[\\/](?:@primevue[\\/]themes|@primeuix[\\/]themes|@primeuix[\\/]styles|@primeuix[\\/]styled)[\\/]/,
              priority: 35
            },
            {
              name: 'vendor-charts',
              test: /[\\/]node_modules[\\/](?:chart\.js|vue-chartjs|@kurkle[\\/]color)[\\/]/,
              priority: 30
            },
            {
              name: 'vendor-offline',
              test: /[\\/]node_modules[\\/](?:dexie|workbox-window|axios)[\\/]/,
              priority: 25
            },
            {
              name: 'vendor-primevue',
              test: /[\\/]node_modules[\\/](?:primevue|@primevue|@primeuix)[\\/]/,
              tags: ['$initial'],
              priority: 20
            }
          ]
        }
      }
    }
  }
})
