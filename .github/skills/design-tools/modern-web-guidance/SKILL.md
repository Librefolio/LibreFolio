---
name: modern-web-guidance
description: "Use this skill when building or changing frontend UI or client-side behaviour and a native browser feature could do the job instead of hand-written code: a dialog, a popover or menu, a tooltip, positioning against a trigger, container queries, form validation, view transitions, dates and numbers in the browser, performance. It runs the pinned offline copy of Modern Web Guidance (Chrome, Edge, Firefox and MDN's guides) with node, never npx, and says which of our rules win over a guide. Also for a read-only legacy-scan of the frontend."
---

# Modern Web Guidance — the browser's own features, under our rules

Modern Web Guidance is a set of short guides, written by the Chrome, Edge, Firefox and MDN teams, on how to build a UI
pattern with today's browser features (a `<dialog>`, a `popover`, anchor positioning, `:user-invalid`, container
queries…), each with its browser support and its fallbacks. Its CLI searches the guides and prints one, and
`legacy-scan` lists the places in our code written the old way.

## Where it fits: the order of choices

Before writing UI code, in this order:

1. **Our component.** The catalogue is `.github/instructions/frontend.instructions.md`, «Custom components». A pattern the app already has
   is never written again.
2. **A library we already ship** (`frontend/package.json`): ECharts for charts, lucide-svelte for icons, DOMPurify
   for HTML, marked and KaTeX for text and formulas, Zod for validation, svelte-i18n for texts.
3. **A browser feature, from these guides.** One that replaces what a shared component does by hand (`<dialog>`,
   `popover`, anchor positioning) goes inside that component and nowhere else (see «Our rules win over a guide»).
4. **Hand-written code**, only when the three above cannot do it.

A new component follows `.github/instructions/frontend.instructions.md`, «Custom components» (small, reusable, its parts apart).

## Our rules win over a guide

The guides are written for plain HTML, CSS and JS. Adapt them to Svelte 5 and keep, always:

- **Colours:** the colour roles and the light and dark themes of skill `design-system`. The dark theme is the
  `html.dark` class with the roles; a guide's `color-scheme`, `light-dark()` or `<meta name="color-scheme">` recipe
  does not replace it.
- **Tests:** `data-testid` on what a test touches, `data-state` for a state; a guide's class names are not selectors.
- **Privacy:** money through the shared formatters and the privacy masking of `.github/instructions/frontend.instructions.md`.
- **Texts:** every visible text is an i18n key in four languages, never a literal from a guide.
- **No CDN, no new package.** Never load a script or a polyfill from a CDN (unpkg, jsdelivr…): the app is
  self-hosted. A polyfill or any new dependency is a developer's decision, asked first with its size and what it buys.
- **Browser support** (the developer, 16/12/2026): every recent browser. A feature the guide calls *Baseline Widely
  available* is free to use. Anything newer (*Newly available*, *Limited availability*) is progressive enhancement
  only: feature detection, a working page without it, no polyfill. Vite builds for Baseline Widely available (its
  default target).
- **A browser feature lives in our shared component** (the developer, 16/12/2026). When it replaces hand-written
  code, the look stays the same or very close, and the feature goes inside the shared component (`Tooltip`,
  `ModalBase`, the menus…), never used bare across the pages because «it is standard»: kept in one place, the look
  stays the same everywhere when it changes over time. `popover` and anchor positioning are used only that way,
  inside the shared component, with the same look and a fallback for the browsers that lack them.

## Running it

The CLI is a pinned copy of the published package, beside the repository, in the sub-repos folder. It runs offline.
From the main checkout or any worktree:

```bash
MWG="$(git rev-parse --path-format=absolute --git-common-dir)/../../LibreFolio_subRepo/modern-web-guidance-cli/v1.0.5/skills/modern-web-guidance/modern-web.mjs"
test -f "$MWG" || echo "Modern Web Guidance copy missing: stop and tell the coordinator (never fall back to npx)"
export TMPDIR="$LF_TMP"                       # where the CLI saves a long guide, never /tmp
DISABLE_TELEMETRY=1 node "$MWG" search "light dismiss dialog"
DISABLE_TELEMETRY=1 node "$MWG" retrieve "dialog,tooltip" > "$LF_TMP/mwg-dialog.md"   # then read the file
DISABLE_TELEMETRY=1 node "$MWG" list --categories
```

- **`DISABLE_TELEMETRY=1` on every call.** Telemetry is on by default: a background process sends the query and the
  results to a Google endpoint. The repository's `.mwgrc` turns it off too (`"telemetry": false`), for a call that
  forgets the variable; keep both. The same file states our browser target (`"baseline": "widely"`, the CLI's
  default), and leaves origin trials and volatile features off.
- **`search`** takes 2–5 English words naming one capability (`"responsive data table"`, `"validate form fields"`),
  without framework or app names. Split a compound task into several searches.
- **`retrieve`** prints the guides; send it to a file under `$LF_TMP` and read the file. Printed to a pipe, a long
  guide is saved by the CLI itself into the temp folder.
- **Never** `install`, `update`, `uninstall` (they run a package runner) nor `set-allow-*` (they write a `.mwgrc`).
  Never `npx`.

## legacy-scan: the old ways in our code

`legacy-scan` checks about a fifth of the guides, the ones with a deterministic rule; zero findings for a pattern it
has no rule for means nothing. Run it read-only on the frontend:

```bash
DISABLE_TELEMETRY=1 node "$MWG" legacy-scan frontend/src --json > "$LF_TMP/legacy-scan.json"
```

Each finding carries its rule's *keep when* and *drop when*: check every finding against them before acting on it.
It skips tests and docs unless asked (`--include-docs-and-tests`). Use it for an open-ended review of the frontend,
not for one component.

## Version and updates

- **Pinned:** `modern-web-guidance` 1.0.5 (npm), guides `2026_12_03-43a3eefc`, built from
  `GoogleChrome/modern-web-guidance-src` tag `v1.0.5` (`2dec81681c6730166f45a76ed27c0b202c148cf1`); tarball shasum
  `5fe29821b230b947930f19bc46d11cb9ad24129d`.
- **The folders**, in `LibreFolio_prj/LibreFolio_subRepo/`: `modern-web-guidance-cli/v<version>/` (the unpacked
  package, what runs: CLI and guides) and `modern-web-guidance-src/` (the sources at the pinned tag, to review a new
  version and compare the bundle). The published repository `GoogleChrome/modern-web-guidance` holds the guides only,
  no CLI: it is not cloned.
- **Updating**, by hand and with the developer's OK, never from inside a task:
  1. `git -C modern-web-guidance-src fetch --depth 1 origin tag v<new>` and read the diff of `src/cli/`,
     `src/legacy-scan/` and `src/cli/telemetry/` against the pinned tag: no new network call, no new write outside
     the temp folder.
  2. `npm view modern-web-guidance@<new> dist.shasum gitHead`; in `modern-web-guidance-cli/`,
     `npm pack modern-web-guidance@<new> --ignore-scripts` (it downloads, it runs nothing), check that its `sha1sum`
     is the registry's shasum and that `gitHead` is the commit of the `-src` tag `v<new>`, then unpack it into
     `v<new>/`.
  3. `diff -r v<old>/skills/modern-web-guidance/guides v<new>/skills/modern-web-guidance/guides`: read what changed,
     above all a guide that contradicts a rule of ours.
  4. Run `search`, `retrieve` and `legacy-scan` once with no network (`unshare -rn`) and telemetry off.
  5. Change the version in this skill and in its twin, in one commit. Keep the old folder until the new one is in.
