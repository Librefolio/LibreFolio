---
title: "One icon imported from lucide-svelte made Vitest compile the whole set, about 8 seconds per test file"
category: problem
status: resolved
date: 2026-12-14
tags: [frontend, testing, vitest, performance, icons, barrel, timeout, release-1.5]
related:
  - entities/test-runner
  - problems/frontend-updates-that-change-timing
  - sources/release-1-5-demo-tools-method
---

# Problem: tests slow for a reason no test showed

## Symptom

Component tests timed out in their first hook on a busy machine. Over time some forty of them had been given a longer
timeout by hand. The full Vitest suite took 851 seconds.

## Root cause

`import {X} from 'lucide-svelte'` goes through the package's index, which exports about 1,700 icons as Svelte
components. A production build drops the unused ones; Vitest does not, and compiled **all** of them, again for each
test file, because each file has its own module graph. Eight of the ten seconds a hook is given went there.

## Solution

A plugin used only by Vitest answers that import with a small virtual module holding just the icons the file names,
each from its own path. The sources are not rewritten, so coverage and source maps stay true, and the app's build does
not use it. A file whose import cannot be read (`import * as …`) gets the real index: same behaviour, only slower.

The suite went from 851 to 529 seconds, and the forty timeouts were removed.

**Rejected:** Vitest's pre-bundling of dependencies: 15 red out of 15 in the trial.

## Prevention

- A longer timeout on a hook that only mounts a component hides a cost: measure the import first.
- A test can no longer replace the whole package: `vi.mock('lucide-svelte')` stops with an error that names the way,
  `vi.mock('lucide-svelte/icons/<name>')`.

## Source files

| Role | Path |
|------|------|
| The plugin | `frontend/scripts/vitest-lucide-icons.mjs` |
| Where it is loaded | `frontend/vitest.config.ts` |
