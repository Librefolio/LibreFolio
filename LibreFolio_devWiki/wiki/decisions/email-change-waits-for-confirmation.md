---
title: "A Profile email change waits for the new mailbox's confirmation, clicked from inside the account"
category: decision
status: resolved
date: 2026-11-13
tags: [email, accounts, auth, security, sessions, tokens, release-1.4, project-71]
related:
  - domains/email
  - domains/auth
  - decisions/link-tokens-in-the-url-fragment
  - problems/login-returns-before-the-app-has-started
  - sources/project78-71-ai-export-prompts-and-open-decisions
---

# Decision: with email working, a new address counts only after a signed-in click on the link sent to it

## Context

Until 1.3, `PUT /auth/profile` changed the address at once (current password required since A6e; a notice to the old
address, and since UA2 a notice to the new one, once the change is done). The developer's example (D1, 11/11/2026):
Anna types `anan@…` instead of `anna@…`; the stranger who owns `anan@` is told the address now belongs to a LibreFolio
account, presses «Forgot password» and is in. Only the managed instance owner's change (A5-1b) was confirmed by a link.

No migration was needed: `account_tokens` already had the purpose `email_change` and the column `email` (since 1.3).

## Decision (project 71, block 2; D1, D5, D10 of 11/11/2026)

1. **When.** Only when email can carry links — a usable SMTP server **and** a valid `LIBREFOLIO_PUBLIC_URL`, the very
   condition `/system/instance` gives the web app (`email_change.verification_mode()`). Without it nothing changes: the
   new address applies at once. A spent budget or a refusing SMTP server is an **error** (429 / 502), never a fallback
   to the immediate change, which would be a way to skip the check.
2. **The waiting state.** The account keeps its address; a 24-hour link goes to the new address (D5.2: 24 h, like
   sign-up verification, not the owner's 7 days); the **old address is told at once** that a change was requested
   (D5.1 (a): whoever holds the password and asks for the change is noticed while the user can still change the
   password, which cancels the request). The pending address is **not reserved** (D5.4): if another account takes it
   first, the link dies. Profile shows it written in full in a full-width box with its expiry, «Send again» and «Cancel
   the request» (D5.3 P1: seeing `anan@` in full is how Anna spots the typo).
3. **Who may confirm (D10 (a)).** The click counts only with the **session of the account that asked**. The checks run
   in this order (`confirm_profile_change`): a dead link (unknown, expired, revoked, spent) says why **to anyone**,
   nothing written; a live link without that account's session answers **403** `EMAIL_CHANGE_SIGN_IN_REQUIRED`, or
   `EMAIL_CHANGE_OTHER_ACCOUNT` when another account is signed in (follow-up of 13/11, `cdcdc6894`) — **the link is
   read, never spent or revoked**, and nothing in the answer names the account; only then is the link spent, by one
   conditional UPDATE, so of two racing clicks one wins. The stranger of `anan@` can do nothing.
   - **Already signed in = one click** (developer's request): the cookie travels with the page's request.
   - **403, not 401**: on the link pages a 401 means «instance blocked»; a distinct code cannot be confused.
   - **The way back (R1).** The page strips the token from the address bar; before sending the user to sign in it
     keeps it in `sessionStorage` (`lf-email-change-link`, this tab only) and deletes it on return, on success and on a
     dead link. Since the token alone no longer confirms anything, keeping it a few minutes opens nothing. Rejected R2:
     sign in, then reopen the email. With another account signed in, the button first signs that one out, because `/`
     with a live session jumps straight to `redirect` and would loop on the 403.
4. **The move.** In a savepoint: address moved and marked verified, reset, setup and change links revoked
   (`user_service.move_email`). If the unique index catches an account that took the address meanwhile, only the move
   is undone and the link is revoked in the same transaction: there is no moment when it is neither spent nor revoked.
5. **Sessions (E1, `7f7760de3`).** The account's other sessions end (`session_version` rises); the **confirming browser
   stays signed in** — the endpoint issues it a new cookie and answers `session_kept: true`, and the page lands on
   Profile with a toast. The owner's host-driven flow keeps ending every session. Before E1 the user who had just
   proved who they were was sent to the sign-in page.
6. **The page knows on opening (E2/E3).** `POST /email/email-change/check` answers `ready`, `signin` or
   `other_account` (or the dead link's 400) without spending the link; with `ready` it also names `new_email`, the
   address the click would confirm (81 U46, `14c2189d6`), so the user double-checks it. The click still re-checks
   everything: a session can end between the two.
7. **Revocations.** A pending change is revoked by a new request, «Cancel», a password change or reset, a
   deactivation, an administrator's revoke (`revoke_pending_email_change`, `cc704fe22`) — before 1.4 a password change
   did not revoke an email-change link. Profile links are recognised by `created_by_user_id` = the account; the owner's
   host link has no creator, so neither flow touches the other.
8. **Administrator (D5.5 U1).** A «Pending email change» badge on the account and the link in «Account links» now
   revocable (`is_profile_change` in `account_links.py`); never confirm for the user.

## Limits and failures

- Per account, counted on its own `email_change` rows that still carry an address (valid across processes; a failed
  send drops the row's address so it spends nothing): **5 confirmations an hour**, requests and resends together, and
  a resend not within **60 s**. Per new mailbox 3 an hour (`EMAIL_CHANGE_LINKS_BY_MAILBOX`); per old mailbox 3
  «requested» notices an hour (`EMAIL_CHANGE_REQUESTED_BY_MAILBOX`, apart from the completed-change notices); plus the
  instance's hourly budget. Since 1.5 the per-mailbox counts live in one file shared by the processes and survive a
  restart: [[decisions/attempt-limits-by-the-date-in-one-file]].
- **The confirmation is sent synchronously.** If it fails, the new link is revoked and loses its address, and nothing
  waits — not even the earlier request (502/429). Rejected: keep it and let «Send again» retry, a wait nobody completes
  once the page is closed. «Send again» revokes the earlier link only **after** the new email went.
- A username sent in the same `PUT` is saved even if the email then fails (two saves; the UI sends them apart).
- No log line holds an address or a token: `user_id`, `token_id`, a reason word.

## Source files

| Role | Path |
|------|------|
| The flow: request, resend, cancel, check, confirm, limits | `backend/app/services/accounts/email_change.py` |
| Shared helpers and revocations | `backend/app/services/accounts/user_service.py` |
| Profile routes | `backend/app/api/v1/auth.py` |
| Check and confirm routes, session kept | `backend/app/api/v1/email.py`, `backend/app/schemas/email.py` |
| Admin badge and revocable link | `backend/app/services/accounts/account_links.py` |
| The link page | `frontend/src/routes/confirm-email-change/+page.svelte`, `frontend/src/lib/features/email/EmailChangeCard.svelte`, `frontend/src/lib/features/email/emailChangeApi.ts` |
| Tests | `backend/test_scripts/test_services/test_email_change.py`, `backend/test_scripts/test_api/test_profile_email_change_api.py`, `backend/test_scripts/test_api/test_owner_email_change_api.py`, `frontend/src/routes/confirm-email-change/page.test.ts`, `frontend/e2e/settings/profile-email-change.spec.ts` |
| Developer docs | `mkdocs_src/docs/developer/backend/email/email-change.md` |
| Plan, decisions | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/71_openDecisions/plan-phase02Step2EmailChange.prompt.md`, `.../domande-DEC.md` (D1, D5, D10), `.../plan-phase02Step4EmailChangeUX.prompt.md` |
