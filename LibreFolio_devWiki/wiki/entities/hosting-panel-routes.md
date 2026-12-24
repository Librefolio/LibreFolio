---
title: "Hosting panel routes (`/panel`, `/backup/panel`, `/system/wake-sync`)"
category: entity
type: api
tags: [backend, api, hosting-panel, security, backup, restore, release-1.5]
related:
  - entities/api-router
  - entities/backup-router
  - entities/instance-key
  - concepts/instance-states-that-refuse-requests
  - decisions/data-changed-mark-in-a-file
  - features/F-073
---

# Hosting panel routes

## Role

A hosting panel is a program that runs LibreFolio instances for other people. It talks to an instance without a user
session, through a few routes that are **off by default**. The status and the metrics never give an email, a username or a
link.

## Location

The access is in `backend/app/services/platform/hosting_panel/`; the routes share the OpenAPI tag «Hosting panel».

| Scope | Routes | Credential |
|---|---|---|
| `status` | `GET /panel/status` | token or ticket |
| `metrics` | `GET /panel/metrics` | ticket only |
| `backup` | `/backup/panel/jobs…` (start, read, download, delete) | token or ticket |
| `backup:restore` | `/backup/panel/restore…` (upload, check, confirm, restart, status, cancel) | ticket only |
| `wake` | `POST /system/wake-sync` | token or ticket |

## Key interfaces

- **`panel_access(scope)`** is the one dependency of every route. A token opens its own scope only.
- **Neither a token nor keys**: 404, as a path that does not exist. **A setting that cannot be used**: 503.
- **Refused credential**: 401, and after 20 in 10 minutes from one address 429 `panel_too_many_attempts`, before the next
  credential is read.
- **A ticket** is a JWS signed with the panel's Ed25519 key (`typ` `lf-panel+jwt`). It names one instance (`aud`), one scope,
  lives at most 300 seconds and is accepted once: its `jti` goes in `panel_tickets.sqlite3`. The instance holds only public
  keys, so nothing on it can sign.
- **Only a genuine ticket learns why it was refused** (expired, wrong audience, replayed), and it is not counted as an
  attempt: a panel whose clock is behind must not lock itself out.

### What the status says (1.5)

| Field | Meaning |
|---|---|
| `data_changed_at` | when something a backup would lose last changed: [[decisions/data-changed-mark-in-a-file]] |
| `space_needed` | the room a backup or a restore lacked and still lacks, on the data's disk (`volume_bytes`) and on the work folder's (`work_dir_bytes`), judged on the free space of now; the largest need, not the sum |
| `owner_link` | whether the link the owner must open was emailed and whether it expired; never the link |

`GET /panel/metrics` gained the size of the kept backups (`backups_mb`) and the exact bytes the space limit compares
(`data_bytes`). Each figure is measured on its own: one that fails is `null`, the others stay.

## Design notes

- **Panel backups are temporary**: not kept in `backups/`, gone after an hour. The panel takes its archive away and deletes the
  job.
- **After a restore the owner's link is never in the log.** When the email could not be sent, the status says so, and whoever runs the server
  sends a new one with `./dev.py user owner-link`: [[decisions/owner-link-never-in-a-log]].
- The refused attempts are counted in the process's memory, unlike the sign-in ones
  ([[decisions/attempt-limits-by-the-date-in-one-file]]).

## History

| Date | Change |
|---|---|
| 1.3 | Tokens, signed tickets, the panel's restore |
| 2026-12-10 | Panel backups temporary (`dbbef90d7`) |
| 2026-12-14 | `data_changed_at` (`d2ef0974f`); backups and data bytes in the metrics (`72c2d3bd7`) |
| 2026-12-22 | `space_needed` (`59ee271dd`), `owner_link` |

## Source files

| Role | Path |
|------|------|
| Access, tickets, used tickets, metrics | `backend/app/services/platform/hosting_panel/access.py`, `backend/app/services/platform/hosting_panel/tickets.py`, `backend/app/services/platform/hosting_panel/ticket_registry.py`, `backend/app/services/platform/hosting_panel/metrics.py` |
| Status and metrics | `backend/app/api/v1/panel.py`, `backend/app/schemas/hosting_panel.py` |
| Backups and restore | `backend/app/api/v1/backup/panel.py`, `backend/app/api/v1/backup/panel_restore.py` |
| Wake-up | `backend/app/api/v1/system/wake.py` |
| Settings | `backend/app/config/hosting_panel.py` |
| Tests | `backend/test_scripts/test_services/test_hosting_panel_access.py`, `backend/test_scripts/test_services/test_hosting_panel_tickets.py`, `backend/test_scripts/test_api/test_panel_status_api.py`, `backend/test_scripts/test_api/test_panel_metrics_api.py`, `backend/test_scripts/test_api/test_panel_restore_api.py` |
| Developer guide | `mkdocs_src/docs/developer/architecture/security/endpoints.md` |
