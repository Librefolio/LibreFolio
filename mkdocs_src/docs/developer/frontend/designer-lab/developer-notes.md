# 🛠️ Developer Notes

Where the Lab's code lives, how it keeps its own colours apart, its language, and the tests and gates that cover it.

---

## 📁 File Map

| File | Role |
|:--|:--|
| `frontend/scripts/designer-lab/scan-colors.mjs` | Colour scanner and CLI: the `lf-color-catalog/1` catalogue, test ids included (`testidValues()`), and the chart categories (`categoryLines()`) |
| `frontend/scripts/designer-lab/vite-plugin.mjs` | `designerLabEnabled()`, `virtual:lf-color-catalog`, `virtual:lf-testid-index` (`testidIndex()`), the release guard |
| `frontend/scripts/designer-lab/verify-export.mjs` | Checks an export against the current code: occurrences, candidates, the anchors' test ids |
| `frontend/vite.config.ts` | Registers the plugin, defines `__LF_DESIGNER_LAB__`, excludes the Lab from istanbul |
| `frontend/src/app.d.ts` | Declares `__LF_DESIGNER_LAB__` and `Window.__lfDesignerLab` |
| `frontend/src/routes/+layout.svelte` | One line in `onMount`: starts the client |
| `frontend/src/routes/designer-lab/` | The route: `+page.ts` (404 without the Lab) and `+page.svelte` (lazy import of the page) |
| `frontend/src/lib/dev/designer-lab/client.ts`, `store.ts`, `pick.ts` | The client every page loads, the shared state, the picker's messages between tabs |
| `frontend/src/lib/dev/designer-lab/engine/` | `index.ts` (orchestration, the redraw signal C4), `vars.ts` (L1), `stylesheets.ts` (L2; `variableRewrites()` for C4), `charts.ts` (L3, chart specialisations included), `categories.ts` (the `category` changes, the hook's answer), `anchors.ts` (specialisation rules), `cvd.ts`, `targets.ts` (the value each consumer accepts; safe values and selectors) |
| `frontend/src/lib/dev/designer-lab/picker/` | The lazy chunk of the app tabs: `overlay.ts` (picking mode), `describe.ts` (colours and proved declarations), `anchor.ts` (test-id chain, CSS path, component selector) |
| `frontend/src/lib/dev/designer-lab/cssProps.ts` | The colour properties, their shorthands, what a specialisation may set: shared by the picker and the Lab |
| `frontend/src/lib/dev/designer-lab/color.js` | Colour parsing, OKLCH and sRGB conversion, gamut, WCAG contrast: shared by Node and the browser |
| `frontend/src/lib/dev/designer-lab/colorValue.ts` | Values with an opacity (a literal, `var(--x)`, `color-mix(…, transparent)`): reading, resolving, changing the opacity or the colour; shared by the editor and `engine/targets.ts` |
| `frontend/src/lib/dev/designer-lab/DesignerLab.svelte`, `ColorEditor.svelte`, `ContrastPanel.svelte`, `PickedElement.svelte` | The page; `PickedElement.svelte` is the **Element** tab |
| `frontend/src/lib/dev/designer-lab/catalogView.ts`, `contrast.ts`, `export.ts`, `pickView.ts` | What the page lists, contrast pairs, export and import, what the Lab makes of a pick: pure functions |
| `frontend/src/lib/dev/designer-lab/i18n.ts`, `labTheme.ts` | The Lab's dictionary and its own colours |
| `frontend/src/lib/dev/designer-lab/types.ts`, `virtual-catalog.d.ts` | Types of the catalogue, the state, the pick and the hook; the two virtual modules |
| `frontend/src/lib/theme/chartCategories.ts`, `themeMode.ts` | Not the Lab's: the app's side of the [chart categories](chart-categories.md#chart-categories) contract, the tables and `categoryColor` (C1–C3), the redraw signal (C4) |
| `scripts/visual_review/designer_live.sh` | The review server for a designer (port 6160) |
| `scripts/visual_review/color_inventory.py` | The Python inventory kept in parity with the scanner |
| `.claude/skills/designer-lab-apply/SKILL.md` | The agent's skill (mirrored in `.github/skills/design-tools/designer-lab-apply/SKILL.md`) |

---

## 🎨 The Lab Never Repaints Itself

The Lab's own colours reach the page only as `--lab-*` custom properties in the inline `style` of its root element
(`labTheme.ts`, one set for light and one for dark, following the class of `<html>`). Its stylesheets hold no colour,
only `var(--lab-*)`, and its markup uses no Tailwind colour class.

The engines rewrite stylesheet rules and the variables of `<html>` and of the `.light`/`.dark` subtrees, never an inline
style, so editing the app's colours never repaints the Lab. Specialisation rules start from an app test id, which the
Lab's markup never carries. The colour-vision filter sits on `<html>` and applies to the Lab as well.

---

## 🌐 Language

The Lab speaks Italian and English through its own small dictionary, `i18n.ts` (`labT`, `labLang`): Italian when the
app's locale is Italian, English for every other language. The Lab is a debug tool and stays outside the app's
translation catalogue, an exception to the four-language rule of the UI: do not add Lab keys to the
[app catalogue](../i18n/index.md).

---

## 🧪 Tests and Gates {: #tests-and-gates }

**Running them.** The test runner groups the Lab's tests in the category `front-designer-lab`
(`./dev.py test front-designer-lab <action>`):

| Action | Runs |
|:--|:--|
| `unit` | The Vitest files |
| `live` | The E2E spec of the engines between two tabs |
| `picker` | The E2E spec of the element picker |
| `neutral` | The E2E spec of the idle client in a context that never opened the Lab |
| `e2e` | The three E2E specs in one Playwright invocation |
| `all` | The units, then the E2E specs |

**Where they live.** Unit tests sit next to the sources, as `*.test.ts` in `frontend/src/lib/dev/designer-lab/`; the
route has `frontend/src/routes/designer-lab/page.test.ts`. The E2E specs are in `frontend/e2e/designer-lab/`
(`designer-lab-live`, `designer-lab-picker`, `designer-lab-neutral`, with `lab-helpers.ts`) and run on the test
server's debug build.

**Source gates.** The Lab lives under `frontend/src`, so the gates that walk the whole tree cover it: no `{@html}`
(`htmlSink.gate.test.ts`), clipboard writes only through `writeTextToClipboard` (`clipboardSink.gate.test.ts`),
`htmlInterpolation.gate.test.ts`, `flagFont.gate.test.ts` and `routes/documentTitle.guard.test.ts`. See
[Security Architecture](../../architecture/security/index.md) for the output-escaping gates.

**The import gate.** `designerLabImports.gate.test.ts` checks the Lab's imports on the syntax tree, before any build:

- outside the Lab's folders, only the root layout's guarded `import()` of the client;
- the catalogue imported by the Lab page only, the test-id index by `picker/describe.ts` only;
- `client.ts` reaching `engine/` and `picker/` only through `import()`;
- the route files reaching the Lab only through a guarded `import()`.

It is the static side of the [release guard](availability.md#release-builds).

**Coverage.** Coverage runs exclude the Lab's folders (`exclude` of the istanbul plugin in `vite.config.ts`): debug
tooling would only add never-run files.

**Seams for tests.**

- The pure modules: `color.js`; `colorValue.ts` with `parseTransparentMix()`, `resolveValue()`, `withOpacity()` and
  `withBase()`; `store.ts`; `pick.ts`; `cssProps.ts`; `catalogView.ts` with `varImpact()`, `editTarget()`,
  `isInlineAlias()`, `categoryRows()` and `sourceCategoryValue()`; `contrast.ts`; `export.ts` with
  `sanitizeAnchor()`; `pickView.ts`.
- The DOM helpers of `picker/anchor.ts`, which take the test-id index as a parameter and run under jsdom;
  `collectRules()` in `picker/describe.ts`.
- In `engine/`: `elementRule()` and `applyElementRules()` (`anchors.ts`); `applyVars()` and `VAR_SELECTOR` (`vars.ts`);
  `categoryKey` (`lookupKey`, re-exported), `categoryTargetKey()`, `setCategoryChanges()` and `categoryColor()`
  (`categories.ts`); `mapChartOption()` and `chartPatch()` (`charts.ts`, kept for tests).
- The scripts' exported functions: `scanColors()`, `scanSource()`, `listSourceFiles()`, `testidValues()`,
  `categoryLines()`, `designerLabEnabled()`, `filesWithMarker()`, `testidIndex()`, `verifyExport()`, `locate()`,
  `locateCategory()`, `testidKnown()`.

**In the browser.** `window.__lfDesignerLab` ([The Debug Hook](engines.md#debug-hook)) and the test ids:

| Test id | Element |
|:--|:--|
| `designer-lab` | The page root, with `data-catalog-hash` and `data-changes`; every control has a `lab-…` id |
| `lab-item-var-<variable>` | A palette chip, with `data-target`, the variable it edits |
| `lab-pick`, `lab-pick-cancel`, `lab-tab-element`, `lab-filter-picked` | The picker's controls |
| `lab-picked-…` | A picked colour, with `data-property`, `data-kind`, `data-matches` |
| `lab-tab-categories`, `lab-categories`, `lab-item-category-<target>` | The Categories tab, its list, a row (`lab-item-category-type:ETF`) |
| `lab-editor-category-reach`, `lab-editor-category-lines`, `lab-editor-category-warning` | In the editor: a category's reach note and lines; the warning on a chart value that is also a category's colour |
| `lf-lab-pick-veil` | The veil, in the app tab |

**The chart categories contract.** The app's side has its own tests: `src/lib/theme/chartCategories.test.ts` pins C3
(the hook asked first in a debug build, never asked without the switch, gone from a minified build with the switch off)
and `src/lib/theme/themeMode.test.ts` pins the C4 event. On the Lab's side, `categories.test.ts` holds the engine's key
rule to the real `categoryColor` and runs C3 end to end, and `chartColorsSignal.test.ts` checks when `applyState()`
sends C4.
