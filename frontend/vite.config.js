import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import { createRequire } from 'node:module'

// Resolve package-relative files directly on Windows workspaces with limited ancestor-directory access.
const relativeDependencies = {
  name: 'resolve-relative-dependencies',
  setup(build) {
    build.onResolve({ filter: /^\.\.?\// }, ({ path, importer }) => {
      if (!/[\\/]node_modules[\\/]/.test(importer)) return
      try {
        return { path: createRequire(importer).resolve(path) }
      } catch {
        return undefined
      }
    })
  },
}

export default defineConfig({
  plugins: [react()],
  optimizeDeps: { esbuildOptions: { plugins: [relativeDependencies] } },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    watch: { ignored: ['**/.e2e-data/**', '**/test-results/**'] },
    proxy: {
      "/api": {
        target: process.env.MAHA_API_TARGET || "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  test: {
    globals: true,
    environment: "jsdom",
    include: ["tests/unit/**/*.test.{ts,tsx}"],
  },
});
