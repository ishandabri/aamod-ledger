const { defineConfig, devices } = require('@playwright/test')

module.exports = defineConfig({
  testDir: './e2e',
  timeout: 30000,
  use: { baseURL: 'http://127.0.0.1:4173', headless: true },
  webServer: { command: 'npm run dev -- --host 127.0.0.1 --port 4173', url: 'http://127.0.0.1:4173', reuseExistingServer: true },
  projects: [
    { name: 'mobile-portrait', use: { ...devices['iPhone 13'] } },
    { name: 'mobile-landscape', use: { viewport: { width: 844, height: 390 }, deviceScaleFactor: 1, isMobile: true } },
    { name: 'tablet-portrait', use: { viewport: { width: 768, height: 1024 }, deviceScaleFactor: 1 } },
    { name: 'tablet-landscape', use: { viewport: { width: 1024, height: 768 }, deviceScaleFactor: 1 } }
  ]
})
