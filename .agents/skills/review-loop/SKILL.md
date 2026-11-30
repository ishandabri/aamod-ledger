---
name: review-loop
description: Use for Aamod Ledger feature changes, bug fixes, and refactors that need an approval-gated plan, implementation, code review, local-stack validation, and a bounded fix/review cycle.
---

# Aamod Ledger review loop

Use this workflow when a change should be planned, implemented, reviewed, and
validated before it is considered complete.

## Loop hardening

- Treat the workflow as a state machine: `discovery → plan → approved → implementation → review → fix → final review → complete`.
- Record the approved scope, affected files, verification commands, and current diff before implementation. Do not silently expand scope during a fix cycle.
- Approval is a hard gate. A plan, reviewer suggestion, or prior approval for a related task never authorizes implementation of a new scope.
- Every review must identify the exact current diff or running build it inspected. Any source, test, configuration, or generated-artifact change invalidates all previous review results; rerun the affected review.
- Reviewers are read-only. Only the implementer/main agent edits files. Never accept a reviewer edit as evidence that the implementation was verified.
- Classify every failed check as `introduced`, `pre-existing`, `environmental`, or `test-data/order dependent`. Fix introduced failures; document the others with command and evidence. Never report a skipped or timed-out check as passing.
- Browser validation must use the rebuilt/current Aamod Ledger stack at `http://localhost:6100`. Record the viewport, route/flow, and observed result. If a host-controlled browser cannot reach the local URL, record that as an environmental limitation rather than an application failure.
- A cycle is complete only after the fix is applied, the affected checks rerun, and code/browser reviews inspect the new state. Do not loop on preference-only findings.
- Stop after two fix/review cycles. Continue only for a newly introduced blocker or high-severity regression, and state why the exception is necessary. If the same blocker repeats twice, stop and ask for direction instead of mutating further.
- Completion requires: no blocker/high findings, valid medium findings resolved or explicitly accepted, relevant checks passing, skipped checks disclosed, and no unreviewed changes after the final review.

## Focused verification

- Start with the smallest check that exercises the changed behavior. Do not run the full stack, broad browser coverage, or a production build merely because a change was made.
- Select checks from the changed surface: backend compile/API checks for backend changes, a focused browser flow for UI changes, and `npm run build`/`make test` when TypeScript, bundling, or cross-cutting behavior is affected.
- Broaden verification only when the change is cross-cutting, a focused check exposes shared impact, release/deployment is requested, or repository guidance explicitly requires it.
- Keep browser checks deterministic: use stable fixtures or a scoped search for created records; do not rely on an item appearing on the first page of a list.
- Record why each check was selected. If a broader check is intentionally not run, state that it was not needed for the approved scope rather than calling it skipped or passed.

1. Read `README.md`, `prd.md`, `steering.md`, and `ui-ux.md` before proposing behavior or UI changes. Read `AGENTS.md` or `design.md` too when those files exist.
2. Audit the relevant code paths without editing.
3. Present a concise plan containing scope, assumptions, affected files, risks, acceptance criteria, and exact verification commands.
4. Stop and wait for explicit user approval. Do not implement from an unapproved plan.
5. Before editing, capture the starting diff/status and confirm the implementation target is the approved scope.
6. After approval, make the smallest complete change and run the focused checks selected for that change.
7. Ask a read-only reviewer to inspect the current diff against the approved plan and project guidance.
8. For UI or end-to-end behavior, rebuild the local Docker Compose stack with `make rebuild` when needed, then validate the focused flow at `http://localhost:6100`. Use `make health` to confirm the stack is healthy.
9. Triage findings by severity. Fix concrete blocker, high, and valid medium findings. Do not fix speculative or preference-only findings. If requirements are ambiguous, pause for the user instead of guessing.
10. After every fix, rerun affected checks and invalidate prior review evidence for changed areas.
11. Run one final combined code and browser review after fixes. Confirm the working diff contains no unreviewed changes and finish only when the completion criteria above hold.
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
