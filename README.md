# Aamod Ledger

Mobile-first shared household expense ledger for one INR pool.

## Local development

```powershell
Copy-Item .env.example .env
# Set POSTGRES_PASSWORD and CLOUDFLARE_TUNNEL_TOKEN in .env
docker compose up --build
```

Open `http://localhost:8080`.

The initial admin seed and Alembic migration wiring are the next deployment-hardening step; never commit `.env` or credentials.

## Product rules

- Categories are Deposit, Expense, and Withdraw.
- Amounts are positive whole INR rupees only.
- Deposits are credits; expenses and withdrawals are debits.
- Every edit is preserved in audit history.
- Bottom navigation contains only Dashboard and Ledger.
