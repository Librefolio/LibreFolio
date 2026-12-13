---
title: "E2E: login() reuses the worker's real session cookie, checks whose it is, and falls back to the form"
category: decision
status: resolved
date: 2026-11-13
tags: [e2e, playwright, testing, auth, sessions, performance, project-71]
related:
  - problems/login-returns-before-the-app-has-started
  - concepts/playwright-run-consolidation
  - concepts/run-cache-and-campaign-semantics
  - domains/auth
  - sources/project78-71-ai-export-prompts-and-open-decisions
---

# Decision: one sign-in through the form per user and worker, then the kept cookie

## Context

`login()` (`frontend/e2e/fixtures/auth-helpers.ts`) is called about 390 times across the specs, and every call went
through the sign-in form. Project 71, D7 (11/11/2026), proposed to measure first and reuse only if it saved more than
10 minutes a gate. The developer: reuse it **regardless**, «it does no harm», and suggested signing a fixed token with
the now-fixed `jwt_secret`.

## Options

1. **A token built from the secret.** Rejected: a session is valid only while the account's `session_version` is
   unchanged, and tests raise it (password change, email change, deactivation) and `repopulate()` recreates the users.
   A hand-made token would have to know that number every time; the cookie of a first real sign-in already carries the
   right signature and number.
2. **Reuse the real cookie per worker** — chosen.
3. Leave it as it was.

## Decision (steps 3.14–3.15, `4f0958f85`, `842aadbbe`)

- `login(page, user)` keeps its signature, so old specs are untouched. A per-worker map `username → session cookie`:
  the first sign-in of a user goes through the form and keeps the cookie; the next ones put it in the context before
  `/` opens, then wait for an arrival screen (`app-shell`, `welcome-shell`, `onboarding-bootstrap-blocked`) or the
  login page.
- **An identity check on every reused arrival** (`GET /auth/me`), beyond the plan: `repopulate()` recreates users with
  **new ids**, and the JWT carries only `sub` and `sv`, so a kept cookie could sign in as **another account**. A
  mismatch drops the cookie and goes through the form. A dead session also falls back to the form and keeps the new
  cookie: never a red.
- **`loginWithForm()`** always goes through the form (after dropping any session in the page) for specs about what
  the sign-in's **own answer** carries: saved language and theme, the donation popup, an intercepted
  `POST /auth/login`. Such a spec now fails only when its worker already holds that user's session — which looks like
  flakiness: use `loginWithForm()`.
- Every login publishes annotations `login-path` (`form` | `reused` | `already`) and `login-ms`.

## Consequences

- Measured at 4 workers: `front-fx all` Playwright time 6.8 → 4.5 min; its 163 logins 635 s → 383 s (−40 %), 156
  reused at 2.3 s against 3.9 s through the form.
- **A product bug came out** (`8b2a99bdc`): the API client's 401 interceptor sent every 401 outside `/` to
  `/?redirect=<page>`, ignoring a requested sign-out, so a user who signed out while requests were in flight landed on
  «session expired, come back to …» instead of the plain sign-in. The flag moved to `stores/app/signOutIntent.ts`,
  readable by the interceptor without importing the auth store (which imports the client). With reuse and without
  the fix, `auth.spec` «logout returns to login page» turned red, so the fix had to land first.
- The testing rules and skill say: always `login()`, and `loginWithForm()` for the sign-in's own answer.

## Source files

| Role | Path |
|------|------|
| `login()`, `loginWithForm()`, identity check, annotations | `frontend/e2e/fixtures/auth-helpers.ts` |
| Reuse tests (LR-02…06) | `frontend/e2e/layout/login-reuse.spec.ts` |
| Sign-out intent read by the interceptor | `frontend/src/lib/stores/app/signOutIntent.ts`, `frontend/src/lib/api/zodios-client.ts` |
| Testing rules | `.claude/rules/frontend-testing.md`, `.claude/skills/testing-frontend/SKILL.md` |
| Decision and checkpoint | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/71_openDecisions/domande-DEC.md` (D7), `.../71-3.15-CHECKPOINT-login-reuse.md` |
