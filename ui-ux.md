# UI/UX Guidance

## Goals

- Make balances, entries, and trends easy to understand at a glance.
- Optimize frequent ledger actions for speed and confidence.
- Use clear feedback for saves, validation errors, and destructive actions.
- Validate important screens in mobile portrait (`390 × 844`), mobile landscape
  (`844 × 390`), tablet portrait (`768 × 1024`), and tablet landscape
  (`1024 × 768`). Keep navigation, forms, ledger tables, focus states, and PWA
  content usable without accidental horizontal overflow.

## Account Access

- Keep authenticated users signed in between browser and PWA launches until their session expires or they explicitly sign out.
- Do not show a Deactivate action for administrator accounts; only member accounts can be deactivated.
- The profile/avatar menu contains exactly **Change password** and **Sign out**; do not add either item to bottom navigation.
- Use `screens/change-password-concept-v1.png` as the approved Change password screen. It requires Current password, New password, and Confirm new password, with visibility toggles, clear success and validation feedback, and the message that other active sessions will be signed out.
- On desktop, the Login card may expand to `560px` for comfortable form spacing; on mobile it remains within the page margins.

## App Updates

- New PWA releases update automatically; users never need to use a hard refresh.
- Protect unfinished form data before reloading an open client for an update. If an update cannot be applied safely, defer it until the user leaves or completes the active form.
- Check for updates only on app open/foreground and screen changes; do not perform periodic update checks.

## Principles

- Favor hierarchy and readability over decoration.
- Use consistent terminology, spacing, controls, and status treatments.
- Show currency, dates, and totals in predictable formats.
- Keep important actions discoverable and reversible where possible.
- Design for keyboard use, responsive layouts, and accessible contrast.
- Use a light, minimal shadcn-inspired design system with Lucide-style icons.
- Keep the interface mobile-first, then enhance it for larger viewports.
- Validate desktop at `1440 x 900` in addition to the four mobile and tablet
  orientations; larger screens should improve hierarchy without adding a
  separate interaction model.
- Keep scrolling at the viewport edge. The page uses the thin scrollbar on
  `html`; `.content` must remain in normal document flow without its own
  vertical scrollbar. Because bottom navigation is fixed, retain bottom page
  padding so the final card can scroll above it.

## Control Tokens

Use design tokens for control sizing; do not introduce one-off field widths or button dimensions.

### Input Width Family

| Token | Value | Use |
| --- | --- | --- |
| `input-full` | `100%` | Login and password fields; mobile form fields |
| `input-compact` | `160px` | Compact filters and short desktop form fields |
| `input-short` | `112px` | Small numeric or tightly constrained fields |
| `input-date` | `144px` | Date fields and date filters |
| `input-month` | `192px` | Ledger month picker; wide enough for the native month label and calendar affordance |
| `input-amount` | `144px` | Whole-INR amount fields |

All touch input fields use a `44px` height. Input radii are `8px`; horizontal padding is `12px` for compact fields and `16px` for standard fields.

### Button Size Family

| Token | Value | Use |
| --- | --- | --- |
| `button-sm` | `32px` height | Compact inline actions |
| `button-md` | `40px` height | Default actions |
| `button-lg` | `48px` height | Primary form actions |
| `button-icon-sm` | `32 × 32px` | Compact icon-only actions |
| `button-icon-md` | `40 × 40px` | Default icon-only actions |

Button radii are `8px`. Use `16px` horizontal padding for medium and large text buttons. Inputs use the Input Width Family; buttons use the Button Size Family, even where the controls appear visually similar.

Modal dialogs use one `button-icon-sm` close control in the top-right corner. Do not add a second Cancel button; closing a dialog must remain available even when a required field is empty.

## Approved Screens

- **Login:** use the approved `screens/login-concept-v3.png` composition. The primary action label is exactly **“Sign In”**.
- **Dashboard:** use `screens/dashboard-concept-v2.png`. Show available shared-pool balance, Deposit, Expense, and Withdrawal KPIs, a visual covering the **last 6 months**, and the three most recent activities. Monthly chart values are available on desktop hover and touch tap.
- **Ledger:** use `screens/ledger-concept-v2.png` as the layout direction. Present Date, Category, Description, Debit, Credit, and Running Balance in a mobile-readable accounting layout. Provide search and date/category filters, plus a visible add-entry action.
- When the global opening balance date is not configured, show an inline admin-only setup form for the whole-INR opening amount and effective date. Members see the setup state but cannot save it.
- Ledger search uses a 500 ms debounce and matches the selected month’s date, category, description, debit, credit, and running balance text.
- **Entry history:** an entry with edits shows the compact text action **“Edited · View history”** beneath its description. Opening it presents an immutable, chronological timeline of creation and edit events, including actor, timestamp, and before/after values.
- **No replay mode:** do not use a clock-rewind/replay icon, a replay screen, or previous/next revision controls. The history timeline is the single audit interaction.
- Format history changes as readable before/after values while keeping the
  timeline chronological and focused on financial events.
- **Bottom navigation:** contain exactly two destinations: Dashboard and Ledger. Do not add Insights, Household, Budgets, Reports, or More to the first-release navigation.

The current approved design assets are `login-concept-v3.png`, `dashboard-concept-v2.png`, `ledger-concept-v2.png`, and `change-password-concept-v1.png`. Earlier variants and replay concepts are retained as design history only and are not implementation references.

## Financial Data

- Display all money in INR as whole rupees, without decimal values.
- Use exactly three transaction categories: Deposit, Expense, and Withdraw.
- Treat Deposit as a credit to the shared pool. Treat Expense and Withdraw as debits from it.
- Never rely on color alone to communicate meaning.
- Make the selected month and active filters visible when they affect totals.
- Confirm destructive operations and explain their impact.
- Let every household user edit an entry. Show edit affordances and a discoverable history action for audited changes.
- Let every household user delete an entry after confirmation and a required reason; keep deleted entries in a read-only Deleted entries view.
- Display calculated opening and closing rows as non-editable accounting rows, with the global opening row retaining its actual date and history action.
- Show **“Edited · View history”** only when an entry has been edited. Unedited entries do not need an audit action in the ledger list.
- Keep the history timeline focused on financial events. Do not display notification-delivery events within it.
- Push notifications for new entries and edits must state the action and entry description without exposing more financial detail than necessary on a locked device.
- Do not repeat the app name in notification copy.
- Use titles in the form **“Expense added”**, **“Deposit updated”**, or **“Withdrawal added”**. Use the actor and description in the body; edits append **“View history for details.”**
- The notification control reflects whether this browser device is enabled and lets the user disable it.
- Do not add an in-app notification inbox or unread notification center. Dashboard Recent activity remains the activity surface.
- Use small ephemeral toasts for immediate save, error, and recovery feedback; do not persist toast messages.

