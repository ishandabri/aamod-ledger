const { test, expect } = require('@playwright/test')

test.use({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true })

test('mobile ledger filters place month and category above search', async ({ page }) => {
  await page.route('**/api/auth/me', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) }))
  await page.route('**/api/dashboard', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 0, deposits: 0, expenses: 0, withdrawals: 0, months: [], recent: [] }) }))
  await page.route('**/api/ledger?*', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ opening_date: '2026-01-01', configured: true, rows: [], debit: 0, credit: 0 }) }))

  await page.goto('/')
  await page.getByRole('button', { name: 'Ledger' }).click()

  const month = page.getByLabel('Month').boundingBox()
  const category = page.getByLabel('Category').boundingBox()
  const search = page.getByLabel('Search entries').boundingBox()
  const [monthBox, categoryBox, searchBox] = await Promise.all([month, category, search])
  expect(Math.abs(monthBox.y - categoryBox.y)).toBeLessThan(1)
  expect(searchBox.y).toBeGreaterThan(monthBox.y)
  expect(monthBox.x + monthBox.width).toBeLessThanOrEqual(390)
  expect(categoryBox.x + categoryBox.width).toBeLessThanOrEqual(390)
  expect(searchBox.x + searchBox.width).toBeLessThanOrEqual(390)
  await expect(page.getByLabel('Month')).toHaveCSS('padding', '0px')
})
