ifeq ($(OS),Windows_NT)
SHELL := C:/Progra~1/Git/bin/sh.exe
.SHELLFLAGS := -lc
else
SHELL := /bin/sh
endif

APP_NAME ?= aamod-ledger
COMPOSE_FILE ?= docker-compose.yml
ENV_FILE ?= .env
DEPLOY_TARGET ?= local
WEB_PORT ?= 6100
MAKE_CMD ?= make
RASPI_HOST ?= raspi
RASPI_REPO_PATH ?= /home/ishan/projects/aamod-ledger
RELEASE_TAG ?=
BACKUP_DIR ?= backups

.PHONY: help preflight preflight-local preflight-raspi up local-up down rebuild build test test-api test-frontend status health logs logs-api logs-worker logs-frontend logs-postgres shell-api shell-db migrate migration backup-db restore-db deploy deploy-raspi rollback remote-status remote-backup-db

help:
	@echo "Aamod Ledger commands:"
	@echo "  preflight              Validate local or Raspberry Pi deployment prerequisites."
	@echo "  up / local-up          Start the local Docker stack."
	@echo "  down                   Stop the local Docker stack."
	@echo "  rebuild                Rebuild and restart the local stack."
	@echo "  build                  Build frontend and backend images."
	@echo "  test                   Run backend and frontend checks."
	@echo "  status / health        Show service state and health."
	@echo "  logs-*                 Follow service logs."
	@echo "  migrate                Apply Alembic migrations."
	@echo "  migration NAME=...     Create an Alembic revision."
	@echo "  backup-db              Create a local PostgreSQL backup."
	@echo "  restore-db FILE=...    Restore a PostgreSQL backup after confirmation."
	@echo "  deploy-raspi RELEASE_TAG=vX.Y.Z"
	@echo "  rollback RELEASE_TAG=vX.Y.Z"

preflight:
ifeq ($(DEPLOY_TARGET),local)
	@$(MAKE_CMD) --no-print-directory preflight-local
else ifeq ($(DEPLOY_TARGET),raspi)
	@$(MAKE_CMD) --no-print-directory preflight-raspi
else
	@echo "ERROR: DEPLOY_TARGET must be local or raspi"; exit 2
endif

preflight-local:
	@command -v docker >/dev/null || { echo "ERROR: Docker is required"; exit 1; }
	@docker compose version >/dev/null || { echo "ERROR: Docker Compose is required"; exit 1; }
	@test -f "$(COMPOSE_FILE)" || { echo "ERROR: missing $(COMPOSE_FILE)"; exit 1; }
	@test -f "$(ENV_FILE)" || { echo "ERROR: missing $(ENV_FILE); copy .env.example to .env"; exit 1; }
	@set -a; . "$(ENV_FILE)"; set +a; test -n "$$POSTGRES_PASSWORD"; test -n "$$ADMIN_INITIAL_PASSWORD"; test -n "$$VAPID_PRIVATE_KEY"; test -n "$$VAPID_PUBLIC_KEY"; test -n "$$VAPID_SUBJECT"
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" config --quiet
	@echo "Local preflight passed."

preflight-raspi:
	@test -n "$(RELEASE_TAG)" || { echo "ERROR: RELEASE_TAG=vMAJOR.MINOR.PATCH is required"; exit 1; }
	@printf '%s\n' "$(RELEASE_TAG)" | grep -Eq '^v[0-9]+\.[0-9]+\.[0-9]+$$' || { echo "ERROR: RELEASE_TAG must use vMAJOR.MINOR.PATCH"; exit 1; }
	@git rev-parse --verify "refs/tags/$(RELEASE_TAG)^{commit}" >/dev/null || { echo "ERROR: local tag does not exist"; exit 1; }
	@test "$$(git cat-file -t "refs/tags/$(RELEASE_TAG)")" = tag || { echo "ERROR: release tag must be annotated"; exit 1; }
	@test -z "$$(git status --porcelain)" || { echo "ERROR: working tree is dirty"; exit 1; }
	@ssh "$(RASPI_HOST)" 'set -eu; command -v docker >/dev/null; docker compose version >/dev/null; test -d "$(RASPI_REPO_PATH)/.git"; test -f "$(RASPI_REPO_PATH)/$(ENV_FILE)"; test -f "$(RASPI_REPO_PATH)/$(COMPOSE_FILE)"'
	@echo "Raspberry Pi preflight passed for $(RELEASE_TAG)."

up: preflight-local
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" up -d --build --remove-orphans --wait
	@echo "Aamod Ledger is running at http://localhost:$(WEB_PORT)"
local-up: up

down:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" down

rebuild: down up

build: preflight-local
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" build

test:
	@$(MAKE_CMD) --no-print-directory test-api
	@$(MAKE_CMD) --no-print-directory test-frontend

test-api:
	@python -m compileall backend
	@python -m unittest discover -s backend -p 'test_*.py'

test-frontend:
	@cd frontend && npm run build

status:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" ps

health:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" ps --format json
	@curl --fail --silent --show-error http://localhost:$(WEB_PORT)/api/health

logs:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" logs -f --tail=200
logs-api:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" logs -f --tail=200 api
logs-worker:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" logs -f --tail=200 worker
logs-frontend:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" logs -f --tail=200 frontend
logs-postgres:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" logs -f --tail=200 postgres

shell-api:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" exec api sh
shell-db:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" exec postgres psql -U aamod -d aamod

migrate:
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" exec api alembic upgrade head

migration:
	@test -n "$(NAME)" || { echo "ERROR: NAME is required, for example NAME=add_index"; exit 1; }
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" exec api alembic revision -m "$(NAME)"

backup-db:
	@mkdir -p "$(BACKUP_DIR)"
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" exec -T postgres pg_dump -U aamod -d aamod -Fc > "$(BACKUP_DIR)/aamod-$$(date +%Y%m%d-%H%M%S).dump"

restore-db:
	@test -n "$(FILE)" || { echo "ERROR: FILE is required"; exit 1; }
	@test -f "$(FILE)" || { echo "ERROR: backup file does not exist"; exit 1; }
	@echo "This will overwrite the database. Re-run with CONFIRM=YES to continue."
	@test "$(CONFIRM)" = YES || exit 2
	@docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" exec -T postgres pg_restore -U aamod -d aamod --clean --if-exists < "$(FILE)"

deploy:
ifeq ($(DEPLOY_TARGET),local)
	@$(MAKE_CMD) --no-print-directory up
else ifeq ($(DEPLOY_TARGET),raspi)
	@$(MAKE_CMD) --no-print-directory deploy-raspi
else
	@echo "ERROR: DEPLOY_TARGET must be local or raspi"; exit 2
endif

deploy-raspi: preflight-raspi
	@ssh "$(RASPI_HOST)" "bash -s -- '$(RASPI_REPO_PATH)' '$(RELEASE_TAG)' '$(ENV_FILE)' '$(COMPOSE_FILE)' '$(APP_NAME)'" < deployment/raspi-deploy.sh

rollback:
	@test -n "$(RELEASE_TAG)" || { echo "ERROR: RELEASE_TAG is required"; exit 1; }
	@$(MAKE_CMD) --no-print-directory deploy-raspi RELEASE_TAG="$(RELEASE_TAG)"

remote-status:
	@ssh "$(RASPI_HOST)" 'cd "$(RASPI_REPO_PATH)" && docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" ps'

remote-backup-db:
	@ssh "$(RASPI_HOST)" 'cd "$(RASPI_REPO_PATH)" && mkdir -p backups && docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)" -p "$(APP_NAME)" exec -T postgres pg_dump -U aamod -d aamod -Fc > backups/aamod-$$(date +%Y%m%d-%H%M%S).dump'
