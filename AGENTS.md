# Agent Instructions

## Scope

- Keep changes focused on the requested task.
- Preserve existing user work and avoid destructive operations.
- Inspect relevant files before editing and verify changes afterward.
- Treat `prd.md`, `steering.md`, and `ui-ux.md` as the source of truth for the agreed product direction.
- Keep those documents current whenever an approved requirement, workflow, technical decision, or design direction changes; update the relevant one as part of the same implementation when the change affects documented behavior or UI guidance.

## Git

- Work on the `main` branch unless instructed otherwise.
- Use clear, focused commits when commits are requested.
- Do not commit secrets, credentials, generated files, or local environment data.
- Release tags are managed by Codex. Before deployment, Codex creates and pushes the annotated SemVer tag from the clean, pushed `main` commit; do not deploy untagged commits.

## Ledger Safety

- Store INR amounts as whole-number rupees; do not introduce decimal currency values.
- Model every financial change as an auditable ledger event.
- Permit edits only when they create an immutable audit record containing the prior value, new value, editor, and timestamp.
- Treat successful creates and edits as notification events. Dispatch push notifications only after the ledger change and its audit record have been committed.
- Implement persistent authentication with revocable, expiring sessions. Password changes must verify the current password, securely hash the replacement, and invalidate other active sessions.
- Implement PWA update handling so a newly deployed version activates automatically without a user hard refresh, while protecting unsaved form data and in-flight ledger mutations.
- Check for new versions only at app open/foreground and screen navigation, never through periodic polling.
- Use the Input Width Family and Button Size Family defined in `ui-ux.md`; do not add one-off input widths or button dimensions.
- Keep app scrolling on the viewport: do not add `overflow-y: auto` or `overflow-y: scroll` to `.content` or another page wrapper. Preserve the thin viewport scrollbar rules on `html`, and keep enough bottom padding for the fixed navigation bar.

## Communication

- State assumptions when requirements are ambiguous.
- Report what changed and how it was verified.

