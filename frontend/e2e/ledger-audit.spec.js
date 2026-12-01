const { test, expect } = require('@playwright/test')

test('editing an entry exposes before and after history', async ({ page }) => {
  let ledgerGets = 0
  let entry = { id: 42, effective_date: '2026-11-26', category: 'expense', description: 'Groceries', amount: 2250, debit: 2250, credit: 0, balance: 7750, revision: 1, edited: false }
  const otherEntries = [
    { id: 43, effective_date: '2026-11-27', category: 'deposit', description: 'Salary', amount: 10000, debit: 0, credit: 10000, balance: 17750, revision: 1, edited: false },
    { id: 44, effective_date: '2026-11-28', category: 'withdraw', description: 'Cash', amount: 700, debit: 700, credit: 0, balance: 17050, revision: 1, edited: false },
    { id: 45, effective_date: '2026-11-29', category: 'expense', description: 'Utilities', amount: 1200, debit: 1200, credit: 0, balance: 15850, revision: 1, edited: false }
  ]
  await page.route('**/api/**', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.pathname === '/api/auth/me') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) })
    if (url.pathname === '/api/dashboard') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 0, deposits: 0, expenses: 0, withdrawals: 0, months: [], recent: [] }) })
    if (url.pathname === '/api/ledger' && request.method() === 'GET') { ledgerGets++; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ month: '2026-11', opening_date: '2026-01-01', today: '2026-12-01', configured: true, can_configure: true, has_closing: true, rows: [{ id: 0, effective_date: '2026-01-01', category: 'opening', description: 'Opening balance', amount: 0, debit: 0, credit: 0, balance: 0, revision: 1, edited: true }, entry, ...otherEntries, { id: -1, effective_date: '2026-11-30', category: 'closing', description: 'Closing balance', amount: 15850, debit: 0, credit: 0, balance: 15850, revision: 1, edited: false, calculated: true }] }) }) }
    if (url.pathname === '/api/ledger/42' && request.method() === 'PUT') { entry = { ...entry, description: 'Updated groceries', revision: 2, edited: true }; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(entry) }) }
    if (url.pathname === '/api/ledger/42/history') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ revision: 2, event_type: 'edited', actor: 'ishan', created_at: '2026-11-26T10:00:00Z', before: { description: 'Groceries', amount: 2250 }, after: { description: 'Updated groceries', amount: 2250 } }, { revision: 1, event_type: 'created', actor: 'ishan', created_at: '2026-11-26T09:00:00Z', before: null, after: { description: 'Groceries', amount: 2250 } }]) })
    if (url.pathname === '/api/push/config') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ public_key: '' }) })
    return route.fulfill({ status: 200, contentType: 'application/json', body: '{}' })
  })

  await page.goto('/')
  await expect(page.locator('.content')).toHaveCSS('overflow-y', 'visible')
  await page.getByRole('button', { name: 'Ledger' }).click()
  await page.getByRole('button', { name: 'Edit' }).first().click()
  await page.getByLabel('Description').fill('Updated groceries')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByRole('button', { name: /Edited.*View history/ })).toBeVisible()
  await page.getByRole('button', { name: /Edited.*View history/ }).click()
  await expect(page.getByRole('heading', { name: 'Entry history' })).toBeVisible()
  await expect(page.getByText(/Description:.*Groceries.*Updated groceries/)).toBeVisible()
  await page.getByRole('button', { name: 'Ledger' }).click()
  const requestsBeforeSearch = ledgerGets
  await page.getByLabel('Search entries').fill('Updated')
  await page.waitForTimeout(100)
  expect(ledgerGets).toBe(requestsBeforeSearch)
  await page.waitForTimeout(550)
  expect(ledgerGets).toBeGreaterThan(requestsBeforeSearch)
})
