import { fileURLToPath, URL } from 'node:url';

import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],

  server: {
    // 0.0.0.0 → konteýnerden / başga enjamdan elýeterli
    host: true,
    port: 5173,
    strictPort: false,
    allowedHosts: true,
    proxy: {
      // All /University_system/v1/* requests are forwarded to the local backend.
      // This means clients on the network hit Vite
      // and Vite forwards to localhost:8000 — no IP mismatch, no CORS issue.
      '/University_system/v1': {
        target: process.env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },

  preview: {
    host: true,
    port: 4173,
    allowedHosts: true,
    proxy: {
      '/University_system/v1': {
        target: process.env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },

  build: {
    target: 'es2022',
    cssCodeSplit: true,
    sourcemap: false,
    reportCompressedSize: false,
    chunkSizeWarningLimit: 700,

    /* ── Vendor splitting (AUDIT F1/F28, issue #29) ───────────────
       Framework / HTTP / Firebase / ikonlar aýratyn chunk-larda: olar uzak
       möhletli keşde galýar, diňe üýtgän programma kody täzeden ýüklenýär.
       QR we sahypalar (`config/routes.jsx`-däki `lazy()`) awtomatiki bölünýär
       we diňe gerek sahypada ýüklenýär. Hemme zady tutýan `vendor` topary
       ýok: ol QR-y hem ilkinji ýüke çekýärdi.

       `strictExecutionOrder` hökmany. Öňki `manualChunks` bilen Rolldown
       runtime kömekçilerini (`__export`) `client` chunk-yna goýup
       client ↔ vendor-http aýlawyny döretdi: brauzer "e is not a function"
       berip loading-de galýardy. Rolldown-yň runtime-y nirä goýmak
       karary toparlaryň düzümine bagly (iki topar goşmak aýlawy gaýtardy);
       bu opsiýa chunk-laryň ýerine ýetiriliş tertibini kepillendirýär:
       https://rolldown.rs/in-depth/advanced-chunks
       `npm run check:chunks` CI-de aýlawly importy barlaýar. */
    rolldownOptions: {
      output: {
        strictExecutionOrder: true,
        codeSplitting: {
          groups: [
            { name: 'vendor-firebase', test: /[\\/]node_modules[\\/](firebase|@firebase|idb)[\\/]/, priority: 50 },
            { name: 'vendor-icons', test: /[\\/]node_modules[\\/]lucide-react[\\/]/, priority: 40 },
            { name: 'vendor-react', test: /[\\/]node_modules[\\/](react|react-dom|scheduler)[\\/]/, priority: 30 },
            { name: 'vendor-router', test: /[\\/]node_modules[\\/](react-router|react-router-dom)[\\/]/, priority: 20 },
            { name: 'vendor-http', test: /[\\/]node_modules[\\/](axios|jwt-decode)[\\/]/, priority: 10 },
          ],
        },
      },
    },
  },

  /* `@` → `src` (import ýollaryny gysgaltmak üçin) */
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
});
