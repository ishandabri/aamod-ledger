const { test, expect } = require('@playwright/test')

test('delete dialog closes from the top-right without requiring a reason', async ({ page }) => {
  let deleteRequests = 0
  let deleteRequestBody
  const entry = { id: 42, effective_date: '2026-11-26', category: 'expense', description: 'Groceries', amount: 2250, debit: 2250, credit: 0, balance: 7750, revision: 1, edited: false }

  await page.route('**/api/**', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.pathname === '/api/auth/me') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) })
    if (url.pathname === '/api/dashboard') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 7750, deposits: 10000, expenses: 2250, withdrawals: 0, months: [], recent: [] }) })
    if (url.pathname === '/api/ledger' && request.method() === 'GET') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ month: '2026-11', opening_date: '2026-01-01', today: '2026-12-01', configured: true, can_configure: true, has_closing: true, rows: [entry] }) })
    if (url.pathname === '/api/ledger/42' && request.method() === 'DELETE') { deleteRequests++; deleteRequestBody = request.postDataJSON(); return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true }) }) }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({}) })
  })

  await page.goto('/')
  await page.getByRole('button', { name: 'Ledger' }).click()
  await page.getByRole('button', { name: 'Delete', exact: true }).click()
  await expect(page.getByRole('dialog', { name: 'Delete entry' })).toBeVisible()
  await page.getByRole('button', { name: 'Close' }).click()
  await expect(page.getByRole('dialog', { name: 'Delete entry' })).toBeHidden()
  expect(deleteRequests).toBe(0)

  await page.getByRole('button', { name: 'Delete', exact: true }).click()
  await page.getByRole('button', { name: 'Delete entry' }).click()
  await expect(page.getByRole('dialog', { name: 'Delete entry' })).toBeVisible()
  expect(deleteRequests).toBe(0)
  await page.getByLabel('Reason').fill('Duplicate entry')
  const deleteRequest = page.waitForRequest(request => request.url().endsWith('/api/ledger/42') && request.method() === 'DELETE')
  await page.getByRole('button', { name: 'Delete entry' }).click()
  await deleteRequest
  await expect(page.getByRole('dialog', { name: 'Delete entry' })).toBeHidden()
  expect(deleteRequests).toBe(1)
  expect(deleteRequestBody).toMatchObject({ reason: 'Duplicate entry', revision: 1 })
})
