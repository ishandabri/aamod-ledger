# Project Steering

## Product Direction

Build a dependable, mobile-first shared-household expense ledger. Household members pool INR deposits, and expenses and withdrawals are met from that shared pool.

## Principles

- Correctness before convenience.
- Make financial state explicit and auditable.
- Prefer simple, explainable solutions.
- Keep domain logic separate from presentation concerns.
- Treat privacy and credential safety as first-class requirements.
- Design for multiple concurrent users against a single shared household ledger.
- Preserve history: transaction edits must never erase prior financial facts.
- Preserve deleted records: deletion hides an entry from active views but never removes its audit trail.
- Use Asia/Kolkata as the business timezone for ledger dates, month boundaries, and audit display.
- Keep household members informed: adding or editing an entry triggers a push notification after the change is safely recorded.
- Keep the interface small: use Dashboard Recent activity for activity history and ephemeral toasts for immediate feedback; do not add a second in-app notification feed.

## Decision Rules

- Preserve data integrity across all mutations.
- Validate inputs at system boundaries.
- Add tests for calculations, persistence, and important workflows.
- Document non-obvious business rules near the implementation.
- Keep the PRD and UI/UX guidance synchronized with approved product and design decisions.
- Use PostgreSQL for multi-user persistence and Alembic for schema migrations.
- Package deployment as a Docker stack and retain Progressive Web App support.
- Administrators create user accounts; self-service registration is out of scope.

