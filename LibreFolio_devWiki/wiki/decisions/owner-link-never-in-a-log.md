---
title: "The link sent to the owner of a managed instance goes only by email: no log, command output or answer holds it"
category: decision
status: resolved
date: 2026-12-23
tags: [auth, security, email, cli, logs, hosting-panel, migration, release-1.5]
related:
  - decisions/link-tokens-in-the-url-fragment
  - entities/hosting-panel-routes
  - domains/auth
  - domains/email
  - decisions/attempt-limits-by-the-date-in-one-file
  - sources/release-1-5-privacy
---

# Decision: the link that opens the owner's account is sent, never shown

## Context

On a managed instance (`LIBREFOLIO_PROFILE=managed`) the owner receives a link in two cases: whoever runs the
installation changed the owner's address, or a restore asks for a new password. When the email did not arrive, whoever runs the installation needed a way to send it again, and an easy way was to print the link or return it
from a route. That link opens the account: a log that keeps it is a password in clear.

## Decision

- `./dev.py user owner-link` cancels the old link, creates a new one valid for 7 days and **emails** it. It prints one line
  of JSON, `{"owner_link": "sent"}` or `{"owner_link": "not_sent", "reason": …}`, and never the link.
- **It checks first, then cancels.** The exit code says which side of that line a failure is on: 3, nothing was
  touched and the old link still works; 5, the old link is no longer valid and the new one did not go.
- The panel's status route says only what is needed to help: the kind of link, whether it was sent, when it expires,
  whether it has expired. The column `account_tokens.sent_at` (the release's migration) keeps the date.
- What a mail server answers is masked before it is logged, for it often repeats the address.

**What the rule does not cover:** the setup link of the **initial administrator**, before anybody owns the account. When
no token is given in `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, the link LibreFolio generates is written **once** in the log at the
account's creation (and emailed if email works), and `./dev.py user setup-link` prints a new one: with no email configured
there is no other way to hand it over. It is single use and lasts 72 hours.

**Rejected:** a panel route that returns the link. Whoever holds the panel's access would then hold the owner's
account, and the answer would sit in every proxy's log.

## Source files

| Role | Path |
|------|------|
| Checks, cancel, send | `backend/app/services/accounts/instance_owner.py` |
| Command and exit codes | `scripts/user_cli.py` |
| Status field | `backend/app/schemas/hosting_panel.py`, `backend/app/api/v1/panel.py` |
| The initial administrator's setup link, logged once | `backend/app/services/accounts/bootstrap_admin_service.py` (`deliver_setup_link`) |
| Column `sent_at` | `backend/alembic/versions/007_release_1_5_0_schema.py` |
| Tests | `backend/test_scripts/test_services/test_owner_link.py` |
