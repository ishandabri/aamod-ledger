---
name: review-loop
description: Use for Aamod Ledger feature changes, bug fixes, and refactors that need an approval-gated plan, implementation, code review, local-stack validation, and a bounded fix/review cycle.
---

# Aamod Ledger review loop

Use this workflow for approved feature changes, bug fixes, and refactors that
need implementation, review, and validation. Do not use it for a simple
documentation-only change, file rename, or inspection unless the user asks for
this level of review.

## Loop hardening

- Treat the workflow as a state machine: `discovery → plan → approved → implementation → review → fix → final review → complete`.
- Record the approved scope, affected files, verification commands, and current diff before implementation. Do not silently expand scope during a fix cycle.
- Approval is a hard gate. A plan, reviewer suggestion, or prior approval for a related task never authorizes implementation of a new scope.
- Every review must identify what it inspected: the current commit hash, `git status --short`, and a summary of the current diff. After a change, rerun checks and reviews for the changed or shared code paths; do not claim that an older review covers the new diff.
- Reviewers are read-only. Only the implementer/main agent edits files. Never accept a reviewer edit as evidence that the implementation was verified.
- Classify every failed check as `introduced`, `pre-existing`, `environmental`, or `test-data/order dependent`. Fix introduced failures; document the others with command and evidence. Never report a skipped or timed-out check as passing.
- Browser validation for UI or end-to-end changes must use the current Aamod Ledger stack at `http://localhost:6100`. Record the viewport, route/flow, and observed result. If a host-controlled browser cannot reach the local URL, record that as an environmental limitation rather than an application failure.
- A cycle is complete only after the fix is applied, the affected checks rerun, and the applicable code and browser reviews inspect the new state. Do not loop on preference-only findings.
- Stop after two fix/review cycles. Continue only for a newly introduced blocker or high-severity regression, and state why the exception is necessary. If the same blocker repeats twice, stop and ask for direction instead of mutating further.
- Completion requires: no blocker/high findings, valid medium findings resolved or explicitly accepted by the user or project owner, relevant checks passing, skipped checks disclosed, and no unreviewed changes after the final review.

## Findings

- **Blocker:** cannot safely ship or use the change.
- **High:** likely security, data-integrity, or major user-behavior problem.
- **Medium:** a concrete problem with a practical fix in the approved scope.
- **Low:** minor risk, cleanup, or preference; disclose it but do not extend the loop solely for it.

## Focused verification

- Start with the smallest check that exercises the changed behavior. Do not run the full stack, broad browser coverage, or a production build merely because a change was made.
- Select checks from the changed surface: an API or service behavior check for backend changes, a focused browser flow for UI changes, and `npm run build`/`make test` when TypeScript, bundling, or cross-cutting behavior is affected. `make test` only compiles Python and builds the frontend; it is not proof that a changed feature works.
- Changes to amounts, balances, audit history, authentication, sessions, notifications, or migrations require a focused behavior check for that risk. For a migration, also check the upgrade path when it is part of the change.
- Broaden verification only when the change is cross-cutting, a focused check exposes shared impact, release/deployment is requested, or repository guidance explicitly requires it.
- Keep browser checks deterministic: use stable fixtures or a scoped search for created records; do not rely on an item appearing on the first page of a list.
- Record why each check was selected. If a broader check is intentionally not run, state that it was not needed for the approved scope rather than calling it skipped or passed.

1. Read `AGENTS.md` and the relevant code before planning. For behavior or UI changes, also read `README.md`, `prd.md`, `steering.md`, and `ui-ux.md`; read `design.md` when it exists.
2. Audit the relevant code paths without editing.
3. Present a concise plan containing scope, assumptions, affected files, risks, acceptance criteria, and exact verification commands.
4. Stop and wait for explicit user approval. Do not implement from an unapproved plan.
5. Before editing, capture the starting diff/status and confirm the implementation target is the approved scope.
6. After approval, make the smallest complete change and run the focused checks selected for that change.
7. Ask a read-only reviewer to inspect the current diff against the approved plan and project guidance. If no separate reviewer is available, make a dedicated read-only review pass without editing during that pass.
8. For UI or end-to-end behavior, use `make health` before validating the focused flow at `http://localhost:6100`. Run `make rebuild` only when changed source, runtime configuration, or container state means the stack is not current; note that it restarts the local stack.
9. Triage findings by severity. Fix concrete blocker, high, and valid medium findings. Do not fix speculative or preference-only findings. If requirements are ambiguous, pause for the user instead of guessing.
10. After every fix, rerun affected checks and invalidate prior review evidence for changed areas.
11. Run one final code review and, for UI or end-to-end work, a browser review after fixes. Confirm the working diff contains no unreviewed changes and finish only when the completion criteria above hold.
12. Limit the workflow to two fix/review cycles unless a newly discovered blocker requires another cycle. Summarize remaining low-risk items instead of looping indefinitely.

## Project commands

- `make preflight-local` — validate Docker, `.env`, and Compose configuration.
- `make rebuild` — rebuild and restart the local stack.
- `make test` — run backend compilation and the frontend build.
- `make health` — check service health and the local API health endpoint.
- `make status` — inspect Compose service state.

Review reports must include severity, file/symbol or reproduction steps,
evidence, and the smallest suggested remediation. Reviewers do not edit files;
the implementer or main agent owns fixes.

For each report, include the inspected revision/diff identity, checks run,
checks skipped or blocked, and whether the finding is new since the previous
cycle.

## Completion summary

Report the approved scope, files changed, checks and results, browser flow and
result when applicable, findings resolved, and any remaining accepted risks.
