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

The ledger starts with one global Opening balance amount and effective date. It is included in running-balance calculations, has its own audit history, and can only be changed through the admin backend endpoint; normal users cannot edit it from the UI. The Ledger page is viewed one calendar month at a time using `?month=YYYY-MM`; calculated opening and closing rows are shown according to the month state. Normal entries cannot precede the global opening date, use future dates, or make the shared balance negative. Deleted entries are hidden from the active ledger but retained permanently in immutable history. Never commit `.env` or credentials.

If the global opening date is not configured, Ledger shows an inline setup form to administrators. The form stores a whole-INR opening amount and effective date through the audited opening-balance endpoint; members cannot save the setup.

## Browser and visual testing

The web app is a mobile-first PWA. Use Playwright with the local stack for
visual and browser-flow checks. Start the stack, confirm it is healthy, then
run the relevant Playwright test or inspection against `http://localhost:6100`.

Every UI review covers these viewport orientations:

- Mobile portrait: `390 × 844`
- Mobile landscape: `844 × 390`
- Tablet portrait: `768 × 1024`
- Tablet landscape: `1024 × 768`

Also validate desktop at `1440 x 900` in addition to the four mobile/tablet
orientations.

Capture the viewport, route or user flow, and observed result in the review
report. Check that navigation, forms, ledger tables, focus states, and PWA
content remain usable at each size. Do not treat a desktop-only check as
evidence that the mobile-first layout works.

Install the Playwright test package and Chromium once per development machine:

```powershell
cd frontend
npm install
npx playwright install chromium
npm run test:e2e
```

The checked-in end-to-end flow uses mocked API data to verify editing an entry
and opening its before/after history without changing the local ledger. It runs
at the four required mobile/tablet orientations; use the local-stack browser
matrix for the additional desktop `1440 x 900` visual check.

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

Docker is configured to restart all Ledger services after a Raspberry Pi reboot
or a container failure. A deliberate `docker compose down` still keeps the
stack stopped until it is started again.

If the containers were removed or the stack needs manual recovery, first check
that the Pi checkout is the intended release, then start that release:

```bash
ssh raspi 'cd /home/ishan/projects/aamod-ledger && git describe --tags --always && docker compose --env-file .env -f docker-compose.yml -p aamod-ledger up -d --wait'
ssh raspi 'cd /home/ishan/projects/aamod-ledger && docker compose --env-file .env -f docker-compose.yml -p aamod-ledger ps'
```

Use the tagged deployment workflow when changing the deployed release. The
restart policy takes effect when the containers are created or recreated by
that deployment.

Release tags are managed from `main` and must be annotated SemVer tags (`vMAJOR.MINOR.PATCH`). The current first release is `v0.1.0`; keep the working tree clean, push `main`, create the annotated tag, and push the tag before running the Raspberry Pi preflight or deployment.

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
