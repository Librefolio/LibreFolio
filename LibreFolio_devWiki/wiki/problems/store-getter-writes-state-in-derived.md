---
title: "A store's getter that loads its value by writing a `$state` breaks every reader inside `$derived` (`state_unsafe_mutation`)"
category: problem
status: resolved
date: 2026-11-18
tags: [frontend, svelte5, runes, store, derived, localstorage, risk, release-1.4, project-70]
related:
  - concepts/svelte5-runes
  - decisions/risk-free-rate-one-per-reader
  - features/F-111
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Problem: a lazy-loading getter writes reactive state inside a derivation

## Symptom

The first version of the reader's risk-free rate store (RN-21, 18/11/2026) loaded the stored value from
`localStorage` on first read, by assigning a module-level `$state` inside the getter `percent`. Pages read the rate
inside `$derived` (the levels panel, the lab, a page deriving its signal plan). There Svelte throws
`state_unsafe_mutation`, and the reader stays on the old value. The lot's final review found it; a
component test made it red.

The shared benchmark store (`riskBenchmarkStore.svelte.ts`) had had the same shape since its first version (09/2026). It was latent: its readers
(`BenchmarkSelect` at script init, the async `resolveRiskBenchmark`) read outside any derivation, so nothing threw — the
first page to derive from `riskBenchmark.assetId` would have broken.

## Root Cause

Svelte 5 forbids writing state while a `$derived` (or a template expression) is being computed. A getter is not
«outside» the derivation that calls it: a getter that writes `$state` on its first call writes it inside whichever
derivation happens to read first. The defect depends on who reads first, so it hides until a new reader is added.

## Solution

Same shape in both stores (`13dbb5267` for the benchmark):

- the value is cached per storage key in a **plain variable** (`let cache: {key, percent} | null`), never in a `$state`;
- a `$state` **revision** is bumped only by `set()` and by the session reset, which run outside any derivation;
- the getter reads `revision` (so derived readers re-run after a `set`) and the cache, and writes nothing reactive.

Tests: `riskFreeRateStore.reads.test.ts` and `riskBenchmarkStore.reads.test.ts` mount a component that derives the value
on its first render (harness `RiskBenchmarkProbe.svelte`) and are red on the old stores with `state_unsafe_mutation`.

## Prevention

- A store that lazily loads from storage, the network or a cache must not write `$state` in its read path. Load into a
  plain variable; make reactivity come from a revision counter written only by mutations.
- When writing a store, add a test that reads it from a `$derived` in a mounted component, not only from a plain call:
  a unit test that calls the getter directly does not exercise the rule.

## Impact

Caught before release in RN-21's review; no user saw it. The benchmark store's latent copy was fixed the same day.

## Source files

| Role | Path |
|------|------|
| Risk-free rate store (plain cache + revision) | `frontend/src/lib/features/risk/riskFreeRateStore.svelte.ts` |
| Benchmark store, same fix | `frontend/src/lib/features/risk/riskBenchmarkStore.svelte.ts` |
| Reads-in-a-derivation tests | `frontend/src/lib/features/risk/riskFreeRateStore.reads.test.ts`, `frontend/src/lib/features/risk/riskBenchmarkStore.reads.test.ts` |
| Test harness | `frontend/src/__tests__/harness/RiskBenchmarkProbe.svelte` |
