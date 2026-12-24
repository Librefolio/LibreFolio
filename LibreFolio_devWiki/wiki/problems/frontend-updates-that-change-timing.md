---
title: "Two frontend updates changed when things happen: axios sends later, Svelte adds a timer per event"
category: problem
status: resolved
date: 2026-12-17
tags: [frontend, dependencies, npm, axios, svelte, playwright, vitest, fake-timers, release-1.5]
related:
  - problems/lucide-barrel-slowed-every-vitest-file
  - problems/request-counter-read-before-the-handler-counted
  - entities/test-runner
  - sources/release-1-5-demo-tools-method
---

# Problem: a minor version that moves the clock under the tests

No interface changed in either case, and the type check was green.

## axios 1.21: a request leaves later

**Symptom:** the browser tests of the live prices' pause and of the price refresh went red.
**Cause:** from 1.21 the browser adapter reads the protection cookie asynchronously before it sends. Under a page clock
controlled by Playwright, that step does not advance with the test, so the request leaves outside the moment observed.
**Fix:** axios comes in through the API client's library, so a ceiling, `~1.20.0`, sits in the `overrides` of
`package.json`; it is also the first version without a known advisory. To lift it, those tests must first stop
depending on the instant a request leaves.

## Svelte 5.56.10: one timer per delegated event

**Symptom:** tests that count the pending timers were red, or green depending on their order.
**Cause:** each delegated event schedules a zero-delay timer that lets Svelte forget the event. It is Svelte's own
bookkeeping, and no component can cancel it.
**Fix:** `keepSvelteEventTimerOffTheFakeClock()`, called right after `vi.useFakeTimers()`, lets that one callback run on
the real clock. It recognises it by what it writes: if Svelte changes it, the tests turn red again instead of hiding a
timer of ours.

## A third trap: the lock hid an incompatibility

A version of Svelte below 5.56.4 with refreshed indirect dependencies left TypeScript marks in the compiled snippets:
Vitest could not parse them while the type check stayed green. The old lock file had kept the working combination.
Update the compiler and what it depends on together.

## Prevention

- After an update of the framework or of the HTTP client run the tests that use a controlled clock, not only the build
  and the types.
- A ceiling in `package.json` needs its reason in a place someone will find. This page is that place for axios.

## Source files

| Role | Path |
|------|------|
| Versions and ceiling | `frontend/package.json` |
| Svelte's timer kept off the fake clock | `frontend/src/__tests__/svelteTimers.ts` |
