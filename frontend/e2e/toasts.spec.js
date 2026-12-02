const { test, expect } = require('@playwright/test')

const user = { id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }
const ledger = { month: '2026-12', opening_date: '2026-01-01', today: '2026-12-01', configured: true, can_configure: true, has_closing: false, rows: [{ id: 0, effective_date: '2026-01-01', category: 'opening', description: 'Opening balance', amount: 10000, debit: 0, credit: 10000, balance: 10000, revision: 1, edited: true }] }

async function openLedger(page) {
  await page.route('**/api/auth/me', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(user) }))
  await page.route('**/api/dashboard', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 10000, deposits: 0, expenses: 0, withdrawals: 0, months: [], recent: [] }) }))
  await page.route('**/api/ledger?**', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(ledger) }))
  await page.goto('/')
  await page.getByRole('button', { name: 'Ledger' }).click()
  await page.getByRole('button', { name: 'Add entry' }).click()
}

test('shows a success toast after adding an entry', async ({ page }) => {
  await openLedger(page)
  await page.route('**/api/ledger', route => {
    if (route.request().method() === 'POST') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({}) })
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(ledger) })
  })
  await page.getByLabel('Description').fill('Groceries')
  await page.getByLabel('Amount').fill('1250')
  await page.getByRole('button', { name: 'Save entry' }).click()
  await expect(page.getByRole('status')).toHaveText('Entry added')
})

test('shows readable validation errors instead of object text', async ({ page }) => {
  await openLedger(page)
  await page.route('**/api/ledger', route => {
    if (route.request().method() === 'POST') return route.fulfill({ status: 422, contentType: 'application/json', body: JSON.stringify({ detail: [{ loc: ['body', 'amount'], msg: 'Input should be a valid integer' }] }) })
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(ledger) })
  })
  await page.getByLabel('Description').fill('Groceries')
  await page.getByLabel('Amount').fill('1250')
  await page.getByRole('button', { name: 'Save entry' }).click()
  await expect(page.getByRole('alert')).toHaveText('amount: Input should be a valid integer')
  await expect(page.getByText('[object Object]')).toHaveCount(0)
})
