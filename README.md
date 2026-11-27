# Aamod Ledger

Mobile-first shared household expense ledger for one INR pool.

## Local development

```powershell
Copy-Item .env.example .env
# Set the local database, admin, and VAPID values in .env
docker compose up --build
```

Open `http://localhost:6100`.

The frontend host port is controlled by `WEB_PORT` and defaults to `6100`. Keep `WEB_PORT=6100` for local and Raspberry Pi deployments. Cloudflare Tunnel is a separate Raspberry Pi service and is not required in the local `.env`.

The ledger always starts with a zero-value Opening balance row. It is included in running-balance calculations, has its own audit history, and can only be changed through the admin backend endpoint; normal users cannot edit it from the UI. Never commit `.env` or credentials.

## Make commands

The Makefile follows the deployment workflow used by Fashion-hub and is the preferred interface for local and Raspberry Pi operations.

```bash
make help
make preflight-local
make up
make status
make health
make logs-api
make migrate
make backup-db
make down
```

For a Raspberry Pi deployment, use an annotated SemVer tag and the default SSH alias/path (`raspi`, `/home/ishan/projects/aamod-ledger`):

```bash
make preflight-raspi RELEASE_TAG=v0.1.0
make deploy-raspi RELEASE_TAG=v0.1.0
make remote-status
make rollback RELEASE_TAG=v0.0.9
```

Override `RASPI_HOST`, `RASPI_REPO_PATH`, `ENV_FILE`, or `COMPOSE_FILE` when needed. Database backups are manual:

Cloudflare Tunnel is managed separately on the Raspberry Pi from `/home/ishan/projects/cloudflared`; Aamod Ledger does not require a Cloudflare token in its own `.env`.

```bash
make remote-backup-db
make restore-db FILE=backups/aamod-YYYYMMDD-HHMMSS.dump CONFIRM=YES
```

## Product rules

- Categories are Deposit, Expense, and Withdraw.
- Amounts are positive whole INR rupees only.
- Deposits are credits; expenses and withdrawals are debits.
- Every edit is preserved in audit history.
- Bottom navigation contains only Dashboard and Ledger.
