import { defineConfig, devices } from '@playwright/test'
import { existsSync } from 'node:fs'

const python = process.env.MAHA_TEST_PYTHON || (process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python')
const executablePath = process.env.MAHA_TEST_BROWSER
const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm'

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 45_000,
  workers: 1,
  use: {
    ...devices['Desktop Chrome'],
    baseURL: 'http://127.0.0.1:5174',
    trace: 'off',
    launchOptions: executablePath && existsSync(executablePath) ? { executablePath } : {},
  },
  webServer: process.env.MAHA_E2E_EXTERNAL_SERVERS === '1' ? undefined : [
    { command: `"${python}" tests/e2e/server.py`, url: 'http://127.0.0.1:8001/api/health', timeout: 60_000 },
    { command: `${npm} run build && ${npm} run preview -- --port 5174`, url: 'http://127.0.0.1:5174', env: { MAHA_API_TARGET: 'http://127.0.0.1:8001' }, timeout: 60_000 },
  ],
})
