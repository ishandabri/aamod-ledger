const { test, expect } = require('@playwright/test')

test('editing an entry exposes before and after history', async ({ page }) => {
  let entry = { id: 42, effective_date: '2026-11-26', category: 'expense', description: 'Groceries', amount: 2250, debit: 2250, credit: 0, balance: 7750, revision: 1, edited: false }
  await page.route('**/api/**', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.pathname === '/api/auth/me') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) })
    if (url.pathname === '/api/dashboard') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 0, deposits: 0, expenses: 0, withdrawals: 0, months: [], recent: [] }) })
    if (url.pathname === '/api/ledger' && request.method() === 'GET') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ id: 0, effective_date: '0001-01-01', category: 'opening', description: 'Opening balance', amount: 0, debit: 0, credit: 0, balance: 0, revision: 1, edited: true }, entry]) })
    if (url.pathname === '/api/ledger/42' && request.method() === 'PUT') { entry = { ...entry, description: 'Updated groceries', revision: 2, edited: true }; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(entry) }) }
    if (url.pathname === '/api/ledger/42/history') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ revision: 2, event_type: 'edited', actor: 'ishan', created_at: '2026-11-26T10:00:00Z', before: { description: 'Groceries', amount: 2250 }, after: { description: 'Updated groceries', amount: 2250 } }, { revision: 1, event_type: 'created', actor: 'ishan', created_at: '2026-11-26T09:00:00Z', before: null, after: { description: 'Groceries', amount: 2250 } }]) })
    if (url.pathname === '/api/push/config') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ public_key: '' }) })
    return route.fulfill({ status: 200, contentType: 'application/json', body: '{}' })
  })

  await page.goto('/')
  await page.locator('.content').evaluate(element => { element.scrollTop = 120 })
  await page.getByRole('button', { name: 'Ledger' }).click()
  await expect.poll(() => page.locator('.content').evaluate(element => element.scrollTop)).toBe(0)
  await page.getByRole('button', { name: 'Edit' }).click()
  await page.getByLabel('Description').fill('Updated groceries')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByRole('button', { name: /Edited.*View history/ })).toBeVisible()
  await page.getByRole('button', { name: /Edited.*View history/ }).click()
  await expect(page.getByRole('heading', { name: 'Entry history' })).toBeVisible()
  await expect(page.getByText(/Description:.*Groceries.*Updated groceries/)).toBeVisible()
})
