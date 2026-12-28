# 🗂️ The Colour Catalogue

The catalogue lists every colour the sources write, with file and line, built at build time. The Lab page reads it,
the export cites it, and `verify-export.mjs` rebuilds it to check an export.

---

## ▶️ The Scanner

`frontend/scripts/designer-lab/scan-colors.mjs` is a Node ESM module without dependencies. The Vite plugin calls it,
and agents run it as a CLI from the repository root:

```bash
node frontend/scripts/designer-lab/scan-colors.mjs --summary                           # summary only
node frontend/scripts/designer-lab/scan-colors.mjs --out /tmp/catalog.json --summary   # catalogue + summary
```

`--pretty` indents the JSON, `--root <dir>` scans another `frontend/` tree, `--app-version <v>` stamps
`meta.app_version`. Without `--out` the summary is printed anyway.

**What it reads.** Every `.svelte`, `.ts`, `.js` and `.css` file under `frontend/src`, plus `src/app.html`,
`static/offline.html` and `static/manifest.json`. It skips `node_modules`, the generated API clients (names starting
with `generated`, or containing `openapi` or `tool-contract-map`) and the Lab's own folders.

**Test files** (`__tests__`, `__mocks__`, `.test.`, `.spec.`) only count towards the `var()` and definition totals of
`meta.parity`, as in the Python inventory; they never enter the catalogue. In `.svelte` markup the scanner also indexes
the test ids, for the element picker ([Test Ids](#testid-index)).

Colour parsing lives in `src/lib/dev/designer-lab/color.js`, plain ESM with JSDoc types: the scanner (Node) and the
engines (browser) import the same file, with no compile step. A scan of the ~2,200 files takes a few seconds of CPU and
produces well under 1 MB of JSON.

---

## 📐 Schema `lf-color-catalog/1`

| Key | Content |
|:--|:--|
| `meta` | `schema`, `app_version`, `generated_at`, `hash`, `scan_ms`, `parity` (the totals shared with the Python inventory), `layers` (literals per layer), `excluded` (the Lab's folders) |
| `files` | Paths relative to `frontend/`; the other sections point into this list by index |
| `css_vars` | Every custom property defined or read with `var()`: `name`, `defs` (file, line, value, zone, selector, theme and `scope`, `root` or `scoped`; `inline` and `alias_of` for a definition inside `@theme inline`), `uses`, uses per file, and `use_sites`, the `[file, line, selector]` of every `var()` read (selector `null` outside a stylesheet rule) |
| `palette` | Every colour variable a Tailwind class reaches (`text-emerald-600` → `--color-emerald-600`, `bg-libre-green` → `--color-libre-green`, `bg-lf-card` → `--color-lf-card`): uses, uses under `dark:`, classes, files, `occ`, the `[file, line, classIndex]` of every use (`classIndex` points into `Object.keys(classes)`), and `role` for the alias of a colour role |
| `literals` | Every hand-written colour: `id`, `file`, `line`, `col`, `raw`, `kind` (`hex`, `fn`, `mix`), `key`, `alpha`, `zone`, `theme`, `layer`, `preview`, `snippet`. Stylesheet colours add `selector`, `at` (enclosing at-rules) and `property`; script colours add `chart`; markup colours add `via`; a line of a chart category table adds `category` |
| `by_value` | Colour key → literal ids |
| `categories` | The [chart categories](chart-categories.md#chart-categories) whose tables write a colour line, in table order: `target` (`sector:Health Care`, `country:1`), `kind` (`type`, `sector`, `country` or `bucket`), `key` as written, and `light` and `dark`, the id of the literal holding each theme's value (`null` when none) |
| `testids` | Every static test id → the `[file, line, via]` of each place that writes it: `attr` for `data-testid=`, `prop` for a prop a component renders as its `data-testid` (`testid=`, `optionTestId=`…), `script` for a script property or variable (`testId: 'x'`) |
| `testid_prefixes` | The templated test ids (`row-{id}`): `[prefix, file, line, via]`, longest prefix first |

The picker reads `testids`, `testid_prefixes`, `palette[].occ` and `css_vars[].use_sites`; the roles read `inline`,
`alias_of` and `role`; the categories read `categories` and the literals' `category`. None of them enters
`meta.parity`.

`meta.hash` is a `sha256:` of the body only, without volatile fields such as `generated_at` and `scan_ms`: it stays the
same on an unchanged tree, and the export records it as `catalog_hash`.

**Colour key.** Equal colours are grouped whatever their notation: `#rrggbb` (lower case, alpha dropped) inside sRGB, a
rounded `oklch(…)` outside. Alpha is not part of the key, so translucent variants share it. Expressions
(`color-mix()`, `var()`) have `key: null`.

**Zones and layers.** Where a colour is written decides whether the Lab can preview it:

| Zone | Where the colour is written | Layer | Live preview |
|:--|:--|:--|:--|
| `svelte-style` | A `<style>` block of a `.svelte` file | `css-literal` | ✅ |
| `css-file` | A `.css` file | `css-literal` | ✅ |
| `svelte-markup` | Markup, inside a Tailwind arbitrary class (`bg-[#…]`) | `css-literal` | ✅ |
| `svelte-markup` | Markup, in a `style=` attribute or elsewhere | `markup` | ❌ |
| `svelte-script`, `ts` | The script of a chart file | `chart-color` | ✅ |
| `svelte-script`, `ts` | Any other script (`.ts` and `.js`) | `script` | ❌ |
| `static` | `app.html`, `offline.html`, `manifest.json` | `static` | ❌ |

A **chart file** is one under `components/charts`, a `charts/` folder anywhere, `features/dashboard/`,
`features/risk/`, `features/brokers/lots/` or `features/tools/pac-allocator/planner/result/`, one whose name holds
`chart` in any case (`chartCategories.ts`, `GrowthChart.svelte`), or any file that imports from `'echarts'`. It is a
heuristic: a `chart-color` previews only where it reaches an ECharts option.

**Theme hint** (`theme`: `dark`, `light`, `both` or `null`):

- **Stylesheets:** `dark` or `light` when the rule, or a block around it, is limited to one theme, by a
  `prefers-color-scheme` query or a selector list whose selectors all name the same theme (`.dark` or `:not(.light)`;
  `.light` or `:not(.dark)`). A list that mixes themes (`.a, html.dark .b`) applies in both: `both`.
- **Scripts:** from an object key (`dark: '#…'`) or the side of a ternary whose condition names the dark theme, on one
  line (`isDark ? … : …`) or split as Prettier writes it. A negated condition (`!isDark`, `!$isDark`) swaps the sides.
- **Markup:** `dark` when the class holding the colour carries a `dark:` variant (`dark:bg-[#1e293b]`), never from a
  neighbouring class.

**Chart categories.** In `src/lib/theme/chartCategories.ts` (`CATEGORY_FILE`), `categoryLines()` reads the category
tables line by line: `SECTOR_COLORS` and `COUNTRY_COLORS`. Each literal on one of their lines gets
`category` (the target a change names) and, as `theme`, the property it is written in (`light:` or `dark:`).

- The file is a chart file by name, so these literals stay `chart-color` and the **Charts** tab still lists their
  values.
- Asset types, the cash and `Unknown` are roles: they appear as views of their `--lf-cat-*` roles, with no `category`
  lines.
- `categoryLines()` also reads `ASSET_TYPE_COLORS`, `LIQUIDITY_COLOR` and `UNCLASSIFIED_COLOR` where a tree writes
  them (the tests' synthetic trees).

---

## 🎭 Colour Roles {: #colour-roles }

The interface colours are **colour roles**, in `frontend/src/lib/theme/tokens.css`:

- a role is a variable `--lf-<group>-<name>`, such as `--lf-surface-card`. The token blocks define the roles on
  `:root, html.light, .light` (light) and `html.dark, .dark` (dark), and the derived ones (`color-mix()`, references
  to other roles) on `:root, .light, .dark`;
- an `@theme inline` block turns each role into Tailwind utilities: `--color-lf-card: var(--lf-surface-card)` gives
  `bg-lf-card`, `border-lf-card`, `ring-lf-card`…

With `inline`, Tailwind writes the role into the utility (`.bg-lf-card{background-color:var(--lf-surface-card)}`) and
emits no `--color-lf-card` at runtime. The alias exists only in the sources: editing it would change nothing, so the
Lab edits the role. The catalogue records the link:

- **Classes.** The custom-token class expression (`TW_CUSTOM_RE` in `scan-colors.mjs`, `tw_custom_re` in
  `color_inventory.py`) covers the role utilities, `lf-[a-z0-9-]+`, next to `libre-*`, `theme-*`, `primary*` and
  `accent*`. A role name may hold digits, as `ROLE_CLASS_RE` (`frontend/scripts/theme/theme-roles.mjs`) allows.
- **Prefixes.** The expression uses the palette's prefix list, `PREFIXES`: `bg-`, `text-`, `border-`, `ring-`,
  `outline-`, `divide-`, `fill-`, `stroke-`, the gradient stops, the side borders (`border-t-`, `-b-`, `-l-`, `-r-`,
  `-x-`, `-y-`), `ring-offset-`, `shadow-`, `accent-`, `caret-`, `decoration-` and `placeholder-`. So
  `shadow-lf-shadow` and `shadow-lf-shadow-card` count and have their chips.
- **Palette entry.** A role utility, variants and opacity included (`hover:border-lf-card/50`), enters `palette` under
  its alias, `--color-lf-<name>`. The entry gets `role` when every definition of its variable is an inline alias of
  one same variable (`--color-lf-card` → `--lf-surface-card`); the rule is not tied to the `lf` prefix.
- **Definitions.** A definition inside `@theme inline` gets `inline: true` and `alias_of`: the variable it names when
  its value is exactly `var(--x)`, else `null`.

Wherever the Lab meets an alias it edits the role: the palette chips and the editor's impact, the export's occurrences,
the picker's candidates. An alias that is not exactly `var(--x)` gets no role ([Known Limits](layers-and-limits.md#known-limits)).

---

## ⚖️ Parity with the Python Inventory

`scripts/visual_review/color_inventory.py`, the inventory of the visual-review toolkit, counts the same tree with the
same file selection and the same regular expressions, line by line. `meta.parity` holds the totals the two share:
files, Tailwind palette classes, custom-token classes, arbitrary classes, hex literals, colour functions, `var()` uses
and custom property definitions. The two agree line by line.

The catalogue's annotations (test ids, `use_sites`, the class index of `occ`, the roles' `inline`, `alias_of` and
`role`, the categories' `categories` and `category`) have no counterpart in the Python inventory and do not enter the
parity totals.

!!! warning "Change one, change the other"

    A new regular expression, extension or exclusion in one scanner must land in the other in the same change, or the
    two inventories drift apart. The Lab's own folders, `src/lib/dev/designer-lab/` and `src/routes/designer-lab/`,
    are excluded from both (`LAB_DIRS` in each file): they are tooling, not the app.

---

## 🔌 The Vite Plugin

`designerLabPlugin()` (`frontend/scripts/designer-lab/vite-plugin.mjs`, registered in `vite.config.ts`):

- **serves two virtual modules.** `virtual:lf-color-catalog` is the catalogue, built on the first import only: a build
  or a dev server that never reaches the Lab never scans. `virtual:lf-testid-index` is `testidIndex(catalog)`,
  `{statics, prefixes}`: the test ids alone, for the picker in the app tabs.
- **emits them cheaply.** Both are `JSON.parse` of a string literal, cheaper to evaluate than an object literal of this
  size. In a build they ship only with the Lab's lazy chunks: the catalogue with the Lab page, the index with the
  picker. `src/lib/dev/designer-lab/virtual-catalog.d.ts` types both (an ambient file, because `app.d.ts` is a
  module).
- **under `vite dev`**, forgets the catalogue when a scanned source changes, invalidates both modules and sends the
  `lf-designer-lab:catalog-stale` event: an open Lab then asks for a reload.
- **in a build without the Lab**, runs the [release guard](availability.md#release-builds).

---

## 🏷️ Test Ids {: #testid-index }

The picker says where an element is with the project's own names: its `data-testid` chain. To write a templated id the
way the code writes it, and find where the code writes it, the scanner indexes the test ids of the sources:

- **In markup** (`.svelte`): `data-testid=` attributes (`via: attr`), and the props components render as their
  `data-testid`: `testid=`, `testId=`, or a name ending in `TestId` such as `optionTestId=` (`via: prop`).
  `testIdPrefix=` is not one. `testidValues()` reads a quoted value, or the literals of a `{…}` expression up to its
  closing brace on the same line.
- **In scripts** (`<script>`, `.ts`, `.js`): a property or variable whose name ends with `testid` or `testId` and takes
  a literal (`testId: 'tab-a'`, `` const rowTestId = `row-${id}` ``, a parameter default; `via: script`).
  `scriptTestidValues()` reads up to the end of the property or statement on the same line. Never a comparison, a
  `…Prefix` name, or a type annotation (`testId: string`).
- **Which literals.** Only those in value position: at the start of the expression, after `?`, `:`, `??`, `||`, `&&`,
  `=>` or `(`; never a comparison's operands nor a call's arguments (`fn('x')`). So
  `{active ? 'tab-on' : 'tab-off'}` gives two ids and `` {x ?? `tab-${id}`} `` one prefix.
- **Static or templated.** A `${…}` or `{…}` cuts the value into a prefix of at least three characters (`row-{id}` →
  `row-`); a value with nothing static before the cut (`{testId}`) is not indexable. Static ids go to `testids`,
  prefixes to `testid_prefixes`.
- **In the app tab.** Only `picker/describe.ts` imports `virtual:lf-testid-index`, so the index rides in the picker's
  lazy chunk. A page id that is not static but starts with a known prefix is an instance of a templated id: the
  selector writes `[data-testid^="row-"]`, the chain and the export `row-*`.
- **Unknown ids** are cut by `recordPrefix()` before their first token that looks like a record (a whole number, or a
  token with a capital letter) when at least three characters are left: `row-42` → `row-*`, `asset-row-42-menu` →
  `asset-row-*`, `kpi-gain-EUR` → `kpi-gain-*`. Static ids are lower-case kebab words, so digits inside a word do not
  count (`risk-l2-weight` stays whole).

Writing `prefix*` keeps record values (a currency code, a row id) out of the export, and makes the selector reach every
instance of the component. Limits: [The Element Picker limits](layers-and-limits.md#picker-limits).
