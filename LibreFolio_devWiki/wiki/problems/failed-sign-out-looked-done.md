---
title: "A sign-out that failed looked done, and the session was still open"
category: problem
status: resolved
date: 2026-12-22
tags: [frontend, auth, session, cookie, security, release-1.5]
related: [features/F-065, problems/spa-logout-cross-user-cache-leak, concepts/instance-states-that-refuse-requests, sources/release15-frontend-2026-12]
---

# Problem: a failed sign-out sent the user to the sign-in page

## Symptom

With the server unreachable, or refusing the call, «Sign out» still showed the sign-in page. Opening the app again went
straight back into the account: on a shared computer, the next person's.

## Root Cause

The store cleared its state whatever the answer. But the session is an `HttpOnly` cookie, which only the server can remove:
JavaScript cannot see it. Showing the sign-in page said something the browser had not done.

## Solution

`auth.logout()` returns whether the user is signed out.

- **Signed out**: the call succeeded, or answered 401 (there was no session any more), or the account has just been deleted.
- **Not signed out**: any other failure. The user stays in the app, with a message that says so.
- The backend answers the sign-out while a restore waits and while an instance is blocked, so those states cannot trap a
  user in a session ([[concepts/instance-states-that-refuse-requests]]).
- The screens that sign out and then go elsewhere (welcome, waiting, start failure) wait for the answer before they move.

## Prevention

Do not show a change of server state as done until the server has said so, least of all when it is about security.

## Impact

Fixed in 1.5 (`ba2b5211e` and the screens after it).

## Source files

| Role | Path |
|------|------|
| `logout` and its answer | `frontend/src/lib/stores/app/auth.ts` |
| Its tests | `frontend/src/lib/stores/app/auth.test.ts` |
| Asked sign-out or expired session | `frontend/src/lib/stores/app/signOutIntent.ts` |
| Routes a blocked instance answers | `backend/app/api/v1/instance_block.py` |
