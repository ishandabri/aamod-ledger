# Product Requirements Document

## Product

**Aamod Ledger** is a secure, shared-household expense ledger. Household members contribute to one INR pool; household expenses and member withdrawals are paid from that pool.

## Problem

A household needs a simple, reliable way to see pooled contributions, shared expenses, withdrawals, and the current available balance. The record must remain trustworthy when multiple members work in it at the same time.

## Goals

- Record Deposits, Expenses, and Withdrawals accurately in whole INR.
- Provide a trustworthy view of the shared-pool balance and household activity.
- Make common ledger workflows quick and easy to review.
- Preserve an immutable, understandable history of every financial edit.

## Non-goals

- Multiple households or pools in the first release.
- Self-service registration, invitations, or banking integrations.
- Investment advice, automated financial recommendations, or compliance guarantees.

## Core Users

- Household administrator: creates users and manages access.
- Household member: contributes money, records expenses or withdrawals, and reviews the shared ledger.

## Core Requirements

### Transaction Management

- Create, edit, soft-delete, and view ledger entries for the single shared household pool.
- Support Date, Category, Description, Debit, Credit, and Running Balance.
- Support exactly three categories: Deposit, Expense, and Withdraw.
- A Deposit increases the shared-pool balance and appears as Credit. An Expense or Withdraw decreases it and appears as Debit.
- Accept whole-number INR amounts only; decimal values are invalid.
- Every household user may edit entries. An edit must retain an immutable audit record with the previous value, new value, editor, and timestamp.
- Do not permanently delete financial history. Use soft deletion with an immutable audit record; deleted entries are not recoverable through the application.
- Provide an entry-history screen that displays the complete chronological audit timeline.
- In the ledger list, display **“Edited · View history”** beneath an entry description only when the entry has been edited.
- The history timeline is the sole audit-trail interaction. Do not add replay icons, separate replay screens, or revision navigation controls.
- Each timeline event must show actor, timestamp, changed fields, and before/after values. Notification delivery is not part of this timeline.
- The Ledger page is selected by one `YYYY-MM` month field and stores the selection in the URL. Each month shows its carried-forward Opening balance; completed months show Closing balance, and the current month shows a provisional Closing balance only when it has entries. Empty current and future months omit Closing balance.
- The global Opening balance has an effective date. Entries before it or after the current Asia/Kolkata date are invalid. Expense and Withdraw are separate categories but both reduce the shared balance; any mutation that would make the balance negative is blocked.
- If the global Opening balance effective date is not configured, show an inline setup form on Ledger for administrators to set the whole-INR amount and effective date. Members may view the setup state but cannot save it.
- Deletes require a reason, hide the entry from the active ledger, and create an immutable deleted audit event. Deleted entries remain available in a read-only Deleted entries view.
- Deleted entries follow the selected Ledger month using each entry’s effective date.
- Month activity history is grouped by the Asia/Kolkata timestamp of the audit event and includes creates, edits, deletes, and global opening-balance changes.

### Accounts and Categories

- Maintain one shared household pool with current and historical balances.
- Categories are fixed for the initial release: Deposit, Expense, and Withdraw.

### Review and Reporting

- Provide two primary pages: Dashboard and Ledger.
- Select one ledger month, category, and search text.
- Ledger search is debounced by 500 ms and matches date, category, description, debit, credit, and running balance within the selected month.
- Display totals that clearly reflect active filters within the selected month.
- Dashboard shows available balance, Deposit, Expense, and Withdrawal KPIs, the three most recent activities, and a last-six-month visual.

### Data Integrity and Safety

- Keep calculations deterministic and auditable.
- Support concurrent users without lost updates or inconsistent balances.
- Prevent invalid or ambiguous balance changes.
- Confirm destructive actions and communicate their impact.
- Never store credentials or secrets in source control.

### Authentication and Access

- Require sign-in before access over the internet.
- Administrators create all user accounts; there is no public registration flow.
- Administrator accounts cannot be deactivated; only member accounts can be toggled inactive.
- Keep users signed in across browser and PWA restarts with a persistent, secure session. Sessions must be revocable and expire after an appropriate period of inactivity.
- Let every signed-in user change their own password after confirming their current password. Require the new password to meet the application's password policy and invalidate other active sessions after a successful change.
- Expose **Change password** and **Sign out** from the profile/avatar menu only; the primary bottom navigation remains Dashboard and Ledger.
- Seed the initial administrator as username `ishan` with password `ishand07` through deployment configuration. The password must be securely hashed and must not be committed as plaintext.

### Notifications

- Send a push notification to household users after a new ledger entry is successfully added.
- Send a push notification to household users after an existing ledger entry is successfully edited.
- Notifications must be dispatched only after the transaction and its audit event have committed successfully.
- Notifications should identify the action and entry description while minimizing financial detail in lock-screen previews.
- Notification copy must not repeat the product name (for example, “Aamod Ledger”); the operating system supplies the app context.
- Use this standard copy template: title `{Category label} {added|updated}`; body `{Actor} {added|updated} {Description}.` For edits, append `View history for details.`
- Use the user-facing category labels **Expense**, **Deposit**, and **Withdrawal** in notification copy.
- Let users enable or disable push notifications for each browser device. Password changes, password resets, and account deactivation revoke that account's push subscriptions.
- Do not add a persistent in-app notification inbox in the first release. Dashboard Recent activity remains the in-app activity surface.
- Use ephemeral in-app toasts for immediate success and error feedback; toasts are not stored as ledger or notification events.

### Technical Delivery

- Use PostgreSQL for multi-user, concurrent persistence.
- Use Alembic for versioned database migrations.
- Deliver as a Docker stack.
- Support installation as a Progressive Web App.
- On deployment of a new web-app version, the PWA must detect and activate the update automatically. Users must receive the current version without performing a browser hard refresh.
- When a newer version is available, open or foregrounded clients may reload automatically after protecting any unsaved entry form data. Do not interrupt an in-progress ledger mutation.
- Check for a newer app version only when the app opens or returns to the foreground, and when the user changes screens. Do not use periodic version polling.

## User Experience Requirements

- Use a mobile-first, light, minimal shadcn-inspired interface with Lucide icons.
- Prioritize readability and fast entry.
- Make the current account, date range, and applied filters visible.
- Provide clear success, loading, empty, and error states.
- Support keyboard navigation and accessible contrast.
- Ensure core workflows remain usable on smaller screens.
- Keep the approved login design and use **“Sign In”** as the primary button label.
- Use the approved ledger design with readable Debit, Credit, and Running Balance columns plus visible edit and audit-history affordances.
- Use the approved minimal audit interaction: **“Edited · View history”** opens the single chronological history timeline.

## Success Criteria

- A user can record a transaction in under one minute.
- Account balances reconcile with the underlying transactions.
- Users can locate a specific transaction using filters or search.
- Core calculations and mutation workflows have automated test coverage.
- Edits show who made the change, when, and the before/after values.
- Adding or editing an entry produces a push notification after successful persistence.
- No sensitive credentials are present in tracked files.

## Open Questions

- Should the first release support recurring transactions?
- Which export formats are needed: CSV, JSON, or both?

