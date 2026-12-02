const { test, expect } = require('@playwright/test')

test('dashboard chart shows exact month values on hover and tap', async ({ page }) => {
  await page.route('**/api/auth/me', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) }))
  await page.route('**/api/dashboard', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 23500, deposits: 48000, expenses: 21200, withdrawals: 3300, months: [{ label: 'Jun', total: 4200 }, { label: 'Jul', total: 7800 }, { label: 'Aug', total: 6100 }, { label: 'Sep', total: 9600 }, { label: 'Oct', total: 5200 }, { label: 'Nov', total: 8700 }], recent: [] }) }))

  await page.goto('/')
  const july = page.locator('.bar-col').nth(1)
  const tooltip = july.locator('.chart-tooltip')
  await expect(july).toHaveAttribute('title', 'Jul: ₹ 7,800')
  await july.hover()
  await expect(tooltip).toHaveCSS('opacity', '1')
  await july.click()
  await expect(tooltip).toHaveClass(/visible/)
  await expect(tooltip).toHaveText('Jul · ₹ 7,800')
})

test('dashboard chart keeps a zero scale when there is no expense data', async ({ page }) => {
  await page.route('**/api/auth/me', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) }))
  await page.route('**/api/dashboard', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 0, deposits: 0, expenses: 0, withdrawals: 0, months: [{ label: 'Jul', total: 0 }, { label: 'Aug', total: 0 }, { label: 'Sep', total: 0 }, { label: 'Oct', total: 0 }, { label: 'Nov', total: 0 }, { label: 'Dec', total: 0 }], recent: [] }) }))

  await page.goto('/')
  await expect(page.locator('.chart-axis span')).toHaveText(['₹ 0', '₹ 0', '₹ 0'])
})
