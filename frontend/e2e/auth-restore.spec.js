const { test, expect } = require('@playwright/test')

test('does not flash the login screen while restoring a remembered session', async ({ page }) => {
  let resolveAuth
  const authResponse = new Promise(resolve => { resolveAuth = resolve })
  await page.route('**/api/auth/me', async route => {
    await authResponse
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) })
  })
  await page.route('**/api/dashboard', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 0, deposits: 0, expenses: 0, withdrawals: 0, months: [], recent: [] }) }))

  await page.goto('/', { waitUntil: 'commit' })
  await expect(page.locator('.session-loading')).toBeVisible()
  await expect(page.locator('.login')).toBeHidden()

  resolveAuth()
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible()
})
