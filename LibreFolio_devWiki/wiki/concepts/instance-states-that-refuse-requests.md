---
title: "Instance states that refuse requests: four guards on one router"
category: concept
tags: [backend, api, security, hosting-panel, restore, fastapi]
related:
  - entities/api-router
  - entities/hosting-panel-routes
  - decisions/restore-in-place-with-safety-backup
  - features/F-073
  - problems/failed-sign-out-looked-done
---

# Instance states that refuse requests

## Definition

Four states close an instance to ordinary requests while its process runs. Each is a dependency of the `/api/v1` router, so
it covers every route, present and future: **a route is refused unless a list allows it**, and a test pins each list. The
answer is always 423 with a code, never 403, so the web app shows the page of the state instead of a missing permission.

| Order | State | Code | Who gets the 423 | What still answers |
|---|---|---|---|---|
| 1 | Blocked by the hosting provider (`LIBREFOLIO_BLOCKED`) | `instance_blocked` | signed-in users; anyone else a 401 | sign-in and sign-out, the full backup, the deletion of one's account, the probes, the panel's routes |
| 2 | Waiting for its first restore (`LIBREFOLIO_AWAIT_RESTORE`) | `instance_awaiting_restore` | anyone | the probes, the sign-out, the panel's routes |
| 3 | A restore whose state cannot be read, or whose owner has no account yet | `instance_restore_interrupted` | anyone | the same as state 2 |
| 4 | More active accounts than `LIBREFOLIO_MAX_USERS` | `user_limit_exceeded` | signed-in users | as state 1; an administrator also chooses who keeps the access |

When two states hold, the first answers.

## The ideas behind it

- **A blocked instance still gives the data back.** The backup and its download stay open to an administrator. A restore
  confirmed before the block is not applied until the unblock, and its confirmation ends after 24 hours
  ([[decisions/restore-in-place-with-safety-backup]]).
- **Data in doubt is not served and not backed up.** In state 3 the panel's backup answers 409: a copy of uncertain data would
  push a good one out.
- **The sign-out always answers** (state 2 refused it until 1.5): it only removes the cookie, and a refusal left the session
  valid. The app had the same mistake on its side, and showed a refused sign-out as done:
  [[problems/failed-sign-out-looked-done]].
- **The lists hold endpoint functions, not paths**, because that is what FastAPI gives a dependency. It gives nothing to a plain
  `Route`, a WebSocket or a `Mount`: none of them may stand under `/api/v1`, and a test checks it.

## Where It Applies

- `backend/app/api/v1/router.py`: the four dependencies, in order.
- `backend/app/services/platform/restore_guard.py`: state 3 is found once, at the start, and the startup steps that would
  write or repair the data are skipped.

## Examples

- The sign-out was added to the list of state 2 (`46ccb7122`); the list of state 3 is the same object, so it followed.
- A new route needs no work to be refused. Allowing one in a state is a decision: the list and its test change together.

## Source files

| Role | Path |
|------|------|
| States 1, 2 and 3 | `backend/app/api/v1/instance_block.py` |
| State 4 | `backend/app/api/v1/user_limit.py`, `backend/app/services/accounts/user_limit_service.py` |
| Order of the guards | `backend/app/api/v1/router.py` |
| Restore state found at the start | `backend/app/services/platform/restore_guard.py` |
| Pages of the web app | `frontend/src/lib/features/instance/instanceBlock.svelte.ts`, `frontend/src/lib/api/zodios-client.ts` |
| Tests | `backend/test_scripts/test_api/test_instance_block.py`, `backend/test_scripts/test_api/test_await_restore_mode_api.py`, `backend/test_scripts/test_api/test_restore_interrupted_api.py` |
| Developer guide | `mkdocs_src/docs/developer/architecture/security/instance-block.md` |
