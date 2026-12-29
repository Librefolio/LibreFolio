---
title: "Static demo: the real frontend answers from recorded files, and says when an answer is only the nearest"
category: decision
status: open
date: 2026-12-23
tags: [demo, frontend, build, fetch, recording, mock-data, gallery, release-1.5]
related:
  - features/F-118
  - decisions/gallery-is-a-release-gate-with-real-data
  - decisions/financial-math-one-home
  - decisions/icons-served-by-the-instance
  - decisions/gh-pages-holds-only-the-latest-site
  - sources/release-1-5-demo-tools-method
---

# Decision: a public demo without a server, made of the app itself

## Context

Whoever finds the project wants to try it before installing it. A shared demo server would have to be kept, reset and
protected. The demo is therefore a static site: the real app, on invented data, with nobody answering behind it.

**State:** in `release.yml` the demo has jobs of its own: `public-demo` records it beside the release pipeline, and
`publish-demo` publishes it on a stable release only. A broken demo does not stop the release: the images and the guide
go out, and the demo online stays.

## Options

| Option | Why not |
|---|---|
| A service worker that answers `/api/` | the first page starts before it is installed, a forced reload skips it, and the app already has its own worker |
| Playwright's network recordings (HAR) | exact matches only, and only inside Playwright |
| The Python backend inside the browser | heavy, and a second product to maintain |
| **A stand-in `fetch` compiled into a separate build** (chosen) | — |

`./dev.py front build --demo` writes to a folder of its own; the normal build contains none of it. Online the demo lives
in `demo/` of the guide's site ([[decisions/gh-pages-holds-only-the-latest-site]]). The images of the app, which carry a
copy of the guide, do not carry the demo.

## The rules

- **Selects and cuts, never calculates.** An answer computed in the page would be a second home for financial math
  ([[decisions/financial-math-one-home]]). What cannot be cut from a longer answer is recorded once per period: an
  indicator cut from the full history has a different warm-up.
- **Off by default.** Lists say what is allowed, so a route written tomorrow is refused until someone adds it. A
  request to another site never leaves the page.
- **Harmless writes are accepted** and kept until the reload: a preference, a guide already seen.
- **The nearest answer only where the visitor writes freely**: dates, what is left out of an allocation, numbers typed
  by hand. A currency, a broker, a benchmark never get another one's answer. And the bar **says** that the answer is
  the nearest one, or that the numbers are the example's.
- **A recorded refusal wins over a near answer**: the page has words for it.
- **«Today» is the day of the recording.** The page's clock is late by whole days. Moving the dates to the visitor's
  today was built first and dropped: the periods that follow the calendar (this month, this year) came out wrong.

## Lessons

- An `<img>` does not go through `fetch`: every value that starts with `/api/` is emptied in the recording, and the
  neutral icon appears.
- The mock data gained a user, «Demo», with a year of operations on three brokers of their own, because the existing
  mock users had too little history to be worth showing. The gallery photographs the same user.

## Source files

| Role | Path |
|------|------|
| Jobs that record and publish it | `.github/workflows/release.yml`, `scripts/pages_site.py` |
| Build switch | `dev.py`, `frontend/scripts/demo/build.mjs`, `frontend/scripts/demo/vite-plugin.mjs` |
| Stand-in backend, nearest answer, kept choices, clock | `frontend/src/lib/features/demo/demoBackend.ts`, `frontend/src/lib/features/demo/demoNearest.ts`, `frontend/src/lib/features/demo/demoChoices.ts`, `frontend/src/lib/features/demo/demoClock.ts` |
| The bar and its notices | `frontend/src/lib/features/demo/DemoBar.svelte`, `frontend/src/lib/features/demo/demoNotice.ts` |
| Recording, cleaning | `frontend/scripts/demo/make.mjs`, `frontend/e2e/demo-recording.spec.ts`, `frontend/scripts/demo/scrub.mjs` |
| The year of operations | `backend/test_scripts/test_db/demo_year.py`, `backend/test_scripts/test_db/test_demo_year.py` |
