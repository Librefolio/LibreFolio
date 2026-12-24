---
title: "The asset list keeps its filters in the page's address"
category: decision
status: resolved
date: 2026-12-14
tags: [frontend, assets, navigation, sveltekit, url, release-1.5]
related: [features/F-032, features/F-033, sources/release15-frontend-2026-12]
---

# Decision: list filters in the address

## Context

Opening an asset from a filtered list and coming back showed the whole list again (K-19): the page is built anew and its
filters lived only in memory.

## Options Considered

1. **SvelteKit's `snapshot`** — restores on the browser's Back only. The app's own ← goes to the last recorded address with
   `goto`, a new navigation, so nothing would come back.
2. **The address** — chosen: the app's ←, the browser's Back and a reload all read it, and `navigationStore` already records
   it.

## Decision

- Search (`q`), `type`, `currency` and `status` are written into the URL, and only when they differ from the default.
- They are written with `history.replaceState`: no new history entry and no navigation. `afterNavigate` writes them again,
  since a navigation that stays on the page (a change of period) rebuilds the address without them.
- The search box writes its draft at once, while the list filters after a pause in typing: an asset opened right after
  typing still finds the text on the way back.
- From another page, the sidebar opens the plain address, so the list starts clean.

## Consequences

- Reading and writing are pure functions with their own tests; the page only calls them.
- The status word `none` exists because both toggles off is a real state, not the default.

## Links

- [[features/F-032]], [[features/F-033]]

## Source files

| Role | Path |
|------|------|
| Read and write (pure) | `frontend/src/lib/features/assets/list/assetListFilters.ts` |
| Its tests | `frontend/src/lib/features/assets/list/assetListFilters.test.ts` |
| The page | `frontend/src/routes/(app)/assets/+page.svelte` |
