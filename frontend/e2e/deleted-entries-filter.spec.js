const { test, expect } = require('@playwright/test')

test('deleted entries follow the selected ledger month', async ({ page }) => {
  const deletedMonths = []
  let resolveNovember
  let finishNovember
  const novemberResponse = new Promise(resolve => { resolveNovember = resolve })
  const novemberFinished = new Promise(resolve => { finishNovember = resolve })

  await page.route('**/api/**', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.pathname === '/api/auth/me') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) })
    if (url.pathname === '/api/dashboard') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 0, deposits: 0, expenses: 0, withdrawals: 0, months: [], recent: [] }) })
    if (url.pathname === '/api/ledger' && request.method() === 'GET') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ month: url.searchParams.get('month'), opening_date: '2026-01-01', today: '2026-12-01', configured: true, can_configure: true, has_closing: false, rows: [] }) })
    if (url.pathname === '/api/ledger/deleted') {
      const month = url.searchParams.get('month')
      deletedMonths.push(month)
      const description = month === '2026-11' ? 'November deleted' : 'October deleted'
      if (month === '2026-11') {
        await novemberResponse
        const response = await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ id: 1, effective_date: `${month}-15`, category: 'expense', description, amount: 50, revision: 2, deletion_reason: 'Duplicate' }]) })
        finishNovember(response)
        return response
      }
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ id: 1, effective_date: `${month}-15`, category: 'expense', description, amount: 50, revision: 2, deletion_reason: 'Duplicate' }]) })
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({}) })
  })

  await page.goto('/?month=2026-11')
  await page.getByRole('button', { name: 'Ledger', exact: true }).click()
  const firstRequest = page.waitForRequest(request => request.url().includes('/api/ledger/deleted?month=2026-11'))
  await page.getByRole('button', { name: 'Deleted entries', exact: true }).click()
  await firstRequest
  await expect(page.getByRole('dialog', { name: 'Deleted entries' })).toBeVisible()

  const secondRequest = page.waitForRequest(request => request.url().includes('/api/ledger/deleted?month=2026-10'))
  await page.getByLabel('Month').fill('2026-10')
  await secondRequest
  await expect(page.getByText('October deleted')).toBeVisible()
  resolveNovember()
  await novemberFinished
  await expect(page.getByText('October deleted')).toBeVisible()
  await expect(page.getByText('November deleted')).toBeHidden()
  expect(deletedMonths).toEqual(['2026-11', '2026-10'])
})

test('deleted entry history stays in the modal flow', async ({ page }) => {
  await page.route('**/api/**', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.pathname === '/api/auth/me') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 1, username: 'ishan', role: 'admin', active: true, force_password_change: false }) })
    if (url.pathname === '/api/dashboard') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ balance: 0, deposits: 0, expenses: 0, withdrawals: 0, months: [], recent: [] }) })
    if (url.pathname === '/api/ledger' && request.method() === 'GET') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ month: '2026-11', opening_date: '2026-01-01', today: '2026-12-01', configured: true, can_configure: true, has_closing: false, rows: [] }) })
    if (url.pathname === '/api/ledger/deleted') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ id: 1, effective_date: '2026-11-15', category: 'expense', description: 'November deleted', amount: 50, revision: 2, deletion_reason: 'Duplicate' }]) })
    if (url.pathname === '/api/ledger/1/history') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ revision: 2, event_type: 'deleted', actor: 'ishan', created_at: '2026-11-15T10:00:00Z', before: { description: 'November deleted' }, after: { description: 'November deleted', deletion_reason: 'Duplicate' } }]) })
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({}) })
  })

  await page.goto('/?month=2026-11')
  await page.getByRole('button', { name: 'Ledger', exact: true }).click()
  await page.getByRole('button', { name: 'Deleted entries', exact: true }).click()
  const deletedDialog = page.getByRole('dialog', { name: 'Deleted entries' })
  await expect(deletedDialog).toBeVisible()
  await deletedDialog.getByRole('button', { name: 'View history' }).click()

  const historyDialog = page.getByRole('dialog', { name: 'Entry history' })
  await expect(historyDialog).toBeVisible()
  await expect(historyDialog.getByText('Deleted: Duplicate')).toBeVisible()
  await expect(historyDialog.getByText('Deletion reason: Duplicate')).toBeVisible()
  await expect(deletedDialog).toBeHidden()
  await historyDialog.getByRole('button', { name: 'Back to deleted entries' }).click()
  await expect(deletedDialog).toBeVisible()
  await expect(historyDialog).toBeHidden()
  await deletedDialog.getByRole('button', { name: 'Close' }).click()
  await expect(deletedDialog).toBeHidden()
})
