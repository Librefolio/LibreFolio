---
title: "A caught API error printed whole wrote the password in the browser console"
category: problem
status: resolved
date: 2026-12-22
tags: [frontend, security, privacy, axios, zod, console, gates, release-1.5]
related: [concepts/premise-gate-keyed-by-content, decisions/html-escape-at-the-source, decisions/zodios-api-client, sources/release15-frontend-2026-12]
---

# Problem: `console.error(error)` on an API failure

## Symptom

When a password change was refused, the browser's developer console showed the current and the new password. It had done so
since 1.2.0. Nothing left the browser, but a console is what a user copies into a bug report.

## Root Cause

- An Axios error carries the whole request in `error.config`, **body included**. `trySave.ts`, the shared helper of the save
  dialogs, printed the error object.
- A `ZodiosError` message quotes the whole answer that failed validation.
- Some ninety calls to `console.error` printed what a `catch` had caught, so each new form could repeat the leak.

## Solution

- The API client writes **one line per failure** itself (`reportApiFailure`): status, method, path without its query, error
  code, request id, paths of the schema issues. Never a body, a header, or a received value.
- A `catch` calls `logLocalError(...)`, which stays silent for an API error, already reported, and prints a local one.
  `isApiError` looks through wrapped errors too.
- The gate `consoleErrors.gate.test.ts` parses every source file and refuses a caught error handed to the console, its
  `.message` included. The few exceptions are listed by file and function, with a reason, and a stale entry fails.
- Browser tests watch the console of the sign-in and settings pages for the secrets they typed.

## Prevention

Never print a caught error: call `logLocalError`. The same holds for the debug log, which also reached the password by
another road (`f97d9c213`).

## Impact

Stated in the changelog, with the advice to change the password if a copy of that console was shared.

## Source files

| Role | Path |
|------|------|
| The one safe line, `logLocalError`, `isApiError` | `frontend/src/lib/api/apiErrorConsole.ts` |
| The gate | `frontend/src/consoleErrors.gate.test.ts` |
| The shared save helper | `frontend/src/lib/utils/trySave.ts` |
| Watch for secrets, unit and browser tests | `frontend/src/__tests__/consoleSecrets.ts`, `frontend/e2e/fixtures/console-secrets.ts` |
