---
title: "Opening another asset or pair kept the previous one's state, and could save its rows on the new one"
category: problem
status: resolved
date: 2026-12-15
tags: [frontend, sveltekit, routing, assets, fx, data-editor, data-loss, release-1.5]
related: [features/F-033, features/F-022, concepts/editbuffer-pattern, concepts/svelte5-runes, sources/release15-frontend-2026-12]
---

# Problem: the route was reused, the state was not reset

## Symptom

- **Asset page**: with unsaved rows in the data editor, opening a compared asset kept the editor open. Saving applied the
  first asset's edits and deletions to the second.
- **Asset page, save running**: changing asset while a save was in flight sent the save's later requests to the new asset.
- **FX page**: another pair showed the previous pair's providers, its «All» range and its saved view.

## Root Cause

SvelteKit **reuses the page component** when only a parameter of the route changes (`/assets/[id]`, `/fx/[pair]`): nothing
is unmounted, only `data` changes. State initialised once therefore belongs to the first record.

The running save had a second cause: `assetId` is a prop, and a prop is a getter. Each request of an `async` function read
it again after its `await`, when it already named another asset.

## Solution

- The page notices that its record changed and drops what belongs to the old one: `resetForPair()` on the FX page, the asset
  change effect on the asset page. Both close the editor. The calls run under `untrack`, so the reset does not subscribe the
  effect to what it reads.
- `handleSave` copies the id first, `const targetAssetId = assetId`, and every request and every answer uses the copy.
- Swapping the direction of a pair is not a new pair: it resets nothing.

## Prevention

- Each piece of state added to a page with a route parameter needs an answer to «what happens when the parameter changes?».
- An `async` function that writes copies the identity it writes to **before its first `await`**.
- Test it by changing the parameter on a mounted page, not by mounting twice.

## Impact

Rows of one asset could be written on another without a message. Fixed in 1.5 (`a3d931d85`, `fae36571d`, `314ec0a7b`,
`facfaa064`).

## Source files

| Role | Path |
|------|------|
| Asset page | `frontend/src/routes/(app)/assets/[id]/+page.svelte` |
| Save bound to its asset | `frontend/src/lib/features/assets/AssetDataEditorSection.svelte` |
| Its test | `frontend/src/lib/features/assets/AssetDataEditorSection.test.ts` |
| FX page | `frontend/src/routes/(app)/fx/[pair]/+page.svelte` |
