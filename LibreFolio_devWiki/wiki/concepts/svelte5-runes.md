---
title: "Svelte 5 Runes Convention"
category: concept
tags: [frontend, svelte, runes, state-management]
related_features: [F-004, F-037]
---

# Concept: Svelte 5 Runes Convention

## Definition
Every component of LibreFolio uses **Svelte 5 Runes** syntax for reactivity. The old Svelte 4 syntax (`export let`, `$:`,
`createEventDispatcher`, `<slot>`) is not used in the app any more.

## The convention

```svelte
<!-- ✅ Svelte 5 Runes -->
let count = $state(0);
let doubled = $derived(count * 2);
$effect(() => {
    console.log('count changed:', count);
});

<!-- ❌ Svelte 4 (do not use) -->
let count = 0;
$: doubled = count * 2;
$: console.log('count changed:', count);
```

## Where runes are used
- All components. The last 28 in the old syntax were migrated on 2026-12-14 (release 1.5: settings, brokers, files, media)
- `.svelte.ts` stores use runes (e.g. `chartSettingsStore.svelte.ts`, `toastStore.svelte.ts`)
- The old syntax remains only in three test hosts, on purpose: they check that a runes component works inside a legacy
  parent (`LegacyButtonHost`, `BrokerSharingPanelHarness`, `CurrencyAmountLegacyHost`)

## What the migration taught (release 1.5)
- **Events become callback props** (`onsave`), which receive the value directly, not a `CustomEvent` with `detail`.
- **A leftover `on:save` on a migrated component is silent**: the component emits no events any more, and nothing warns. A
  component and all its consumers change in the same commit; then search the consumers for `on:`.
- **A module imported by many tests must not read the browser at import time.** `svelte/motion` and
  `svelte/reactivity/window` call `matchMedia` when imported, which breaks jsdom: `utils/reducedMotion.ts` stays the one
  place that asks, and a component that needs the window size binds it with `<svelte:window>`.
- `$state.snapshot` and a JSON round trip do not give the same copy: do not swap one for the other without looking at the
  values.
- **An `$effect` that fills a form must not depend on the language.** The transaction form rebuilt its fields from an effect
  that also read a translated text: changing language with the form open threw away what the user had typed. What is needed
  once is read under `untrack` (`00b5d5f38`).
- How large components were then split: [[concepts/page-logic-in-state-factories]].

## Known traps (filed problems)
- An `$effect` that reads and writes the same state loops: [[problems/svelte5-effect-read-write-loop]].
- Props are getters, so an effect re-runs whenever the object it reads them from is rebuilt — with a store that
  bumps its version on every merge this became a request loop: [[problems/broker-icon-fields-request-loop]].
- A teardown reads `$state` as it was before its last write, so timer handles belong in plain variables:
  [[problems/svelte5-teardown-reads-stale-state-timers]].
- In a legacy component, a store read inside a helper called from the template compiles into `$.untrack`, so the text
  does not follow the store: [[problems/legacy-component-language-untracked]].
- A legacy `$:` statement does not track a runes field read through a module singleton: the `(app)` layout's gate
  missed `appBootstrap.ready` and the requested page flashed before the Welcome redirect. A legacy component that must
  react to runes state reads it through `toStore()`: [[problems/legacy-layout-gate-missed-runes-state]].
- Svelte 5 removes the whitespace at the start and end of a tag, so a space that must be shown at a tag's edge is
  written `{' '}`: [[problems/svelte5-trims-leading-space-in-tag]].
- A `$derived` that reads a plain module `Map` does not re-run when the map fills later: the cache must be a
  `SvelteMap` (or other reactive state): [[problems/svelte5-derived-stale-over-non-reactive-cache]].
- With Vite HMR, `import.meta.hot.dispose` runs only on the module the update is accepted through, so a plain module
  imported by a reactive face keeps its old subscribers: [[problems/vite-hmr-dispose-only-on-the-accepted-module]].

## Tailwind v4 parallel convention
Tailwind CSS 4 config lives in `app.css` via `@theme {}` — **not** `tailwind.config.ts`:
```css
@theme {
    --color-libre-green: #1a4031;
    --color-libre-beige: #f5f4ef;
}
```

## Source
`LibreFolio_developer_journal/librefolio/knowledge_base/05_project_conventions.md` — "Svelte 5 Runes" section

## Source files

| Role | Path |
|------|------|
| Chart settings store (runes) | `frontend/src/lib/stores/chartSettingsStore.svelte.ts` |
| Toast store (runes) | `frontend/src/lib/stores/app/toastStore.svelte.ts` |
| App CSS | `frontend/src/app.css` |
| Reduced motion, asked in one place | `frontend/src/lib/utils/reducedMotion.ts` |
| A legacy host kept for its test | `frontend/src/lib/components/ui/button/__tests__/LegacyButtonHost.svelte` |
| The form and its language | `frontend/src/lib/features/transactions/form/TransactionFormModal.svelte` |
| mkdocs | `mkdocs_src/docs/developer/frontend/state/index.md` |
