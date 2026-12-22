import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  base: './', // every path stays relative, so the build runs from any folder or host
  plugins: [react()],
  // three.js changes rarely, so it gets its own file that browsers can keep
  build: { target: 'es2022', chunkSizeWarningLimit: 900, rolldownOptions: { output: { codeSplitting: { groups: [{ name: 'three', test: /node_modules[\\/]three[\\/]/ }] } } } },
  server: { port: 5317, strictPort: true },
  preview: { port: 5318, strictPort: true },
  test: { include: ['tests/unit/**/*.test.ts'] },
})
