# 📤 Export for Agents

At the end of a round the designer exports the changes; an agent verifies the export against the code and applies it
with the skill `designer-lab-apply`.

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant D as Designer
    participant Lab as Designer Lab
    participant A as Agent
    Dev->>Dev: scripts/visual_review/designer_live.sh (port 6160)
    D->>Lab: open /designer-lab, the app in other tabs
    D->>Lab: point at elements in the app (Alt+Shift+D)
    D->>Lab: change colours, add notes and screen codes
    Lab-->>D: designer-lab-changes.json + .md
    D->>Dev: send the export
    Dev->>A: apply it (skill designer-lab-apply)
    A->>A: verify-export, apply, same-day gallery diff
    A-->>Dev: report of the changes applied and skipped, with reasons
```

---

## 📄 What the Designer Downloads

- **`designer-lab-changes.json`**, schema `lf-designer-lab/1`, for the agent.
- **`designer-lab-changes.md`**, its twin for people: one section per change (from → to, reach, impact, note, screen
  codes, definitions) and a table of up to 40 occurrences, the rest only in the JSON. Headings follow the Lab's
  language.
    - A change decided on a picked element adds the element (route, theme, tag, test ids), its source and its CSS path.
    - A specialisation adds its selector, with breadth and match count, and its table is **Where to bind the new
      variable** (file, line, expected text, why) in place of the occurrences.
- **Copy summary** puts a header and one line per change on the clipboard, for a chat or an e-mail; a specialisation's
  line names its selector and property, and counts candidates instead of occurrences.

The export is a browser download: nothing is stored on the server. Keep it outside the repository, in `lab-exports/`
of the visual-review work directory: `--work-dir`, else `$LF_VISUAL_REVIEW_DIR`, else
`LibreFolio_subRepo/LibreFolio_visual_review` next to the main checkout when that folder exists, else
`~/LibreFolio_visual_review` (`scripts/visual_review/README.md`).

---

## 🧾 Schema `lf-designer-lab/1`

An abridged export (occurrence lists and classes cut):

```json
{
  "schema": "lf-designer-lab/1",
  "app_version": "v1.2.0-11-g27228466c",
  "catalog_hash": "sha256:39340076…",
  "exported_at": "2026-10-20T15:02:11+02:00",
  "author": "",
  "notes": "Greens too bright in light mode.",
  "changes": [
    {
      "id": "css-var:--color-emerald-600@light",
      "layer": "css-var",
      "scope": "light",
      "preview": true,
      "target": "--color-emerald-600",
      "from": "oklch(59.6% 0.145 163.225)",
      "to": "oklch(62% 0.13 160)",
      "occurrences": [{"file": "src/lib/features/assets/AssetCard.svelte", "line": 133}],
      "impact": {"uses": 52, "files": 27, "classes": {"text-emerald-600": 46, "bg-emerald-600": 3}},
      "note": "gains green too bright",
      "shots": ["assets/list"]
    },
    {
      "id": "css-literal:#374151@dark",
      "layer": "css-literal",
      "scope": "dark",
      "preview": true,
      "target": "#374151",
      "from": "#374151",
      "to": "#3b4556",
      "occurrences": [
        {
          "file": "src/lib/components/ui/feedback/LoadingSpinner.svelte",
          "line": 60,
          "col": 23,
          "raw": "#374151",
          "layer": "css-literal",
          "theme_context": "dark",
          "selector": ":global(.dark) .spinner",
          "property": "border-color",
          "snippet": "border-color: #374151;"
        }
      ],
      "granularity": "value",
      "alpha_variants": true
    }
  ],
  "contrast": [{"fg": "--theme-text-muted", "bg": "--theme-bg-primary", "scope": "light", "before": 4.83, "after": 5.12}],
  "variants": {}
}
```

| Field | Meaning |
|:--|:--|
| `app_version`, `catalog_hash` | The build (`__APP_VERSION__`) and the catalogue the export was made with |
| `exported_at` | ISO 8601 with the local offset |
| `author`, `notes` | From the **Notes** tab |
| `changes[].id`, `layer`, `scope`, `target` | As in the state: for `element`, `target` is the specialisation's selector; for `category`, the category (`sector:Technology`) |
| `changes[].preview` | `false` only for `proposal` |
| `changes[].from`, `to` | The value the Lab saw, and the new value as typed (any CSS colour, `var(--x)` or a `color-mix(…, transparent)` included) |
| `changes[].granularity`, `alpha_variants` | `css-literal`, `chart-color` and `proposal`: `value` or `occurrence`, and whether translucent writings change too |
| `changes[].impact`, `definitions` | `css-var`: uses, files and Tailwind classes (`varImpact()`); where the sources define the variable (file, line, selector, theme, value) |
| `changes[].property`, `color_key` | `element`: the property specialised, or `chart` with the colour key it replaces in the charts the selector reaches |
| `changes[].anchor` | The picked element the change was decided on: on every `element` change, and on a change of another layer opened from the **Element** tab ([The Anchor](#anchor)) |
| `changes[].category` | `category`: `{kind, key}` as the table writes it; `kind` is `type`, `sector`, `country` or `bucket` |
| `changes[].occurrences` | Per layer, below |
| `changes[].note`, `shots` | The designer's note and gallery screen codes, when given |
| `contrast` | The declared pairs whose ratio changed: `fg`, `bg`, `scope`, `before`, `after` |
| `variants` | The named variants, as the Lab stores them |

**Occurrences per layer.**

| Layer | `occurrences[]` |
|:--|:--|
| `css-var` | The file and line of every class use; `raw`, the class, for a utility that reads a colour role |
| `element` | The anchor's candidates: `file`, `line`, `raw` (the text expected there) and `why` |
| `category` | Only the category's own line in `chartCategories.ts` in each theme of the change, with `raw` (the value) and `theme_context` |
| Other layers | `file`, `line`, `col`, `raw`, `layer`, `theme_context`, `selector`, `property`, `snippet` |

**A role change.** A `css-var` change on a colour role (`--lf-surface-card`) takes its `impact` from `varImpact()`:
`uses` and `files` count the role's utilities and its own `var()` uses, and `classes` lists the utilities. Its
occurrences are the lines of those utilities, each with `raw`, the class: the line names neither the role nor a palette
shade, so the class is the text [`verify-export`](#verify-export) looks for. `definitions[]` lists the role's
definitions in `tokens.css`.

**A category change** has no `granularity` and no `alpha_variants`. Its occurrences are never the other places that
write the same value: `verify-export` finds them by key and theme, not by value. Asset types and the cash are exported
as `css-var` changes of their `--lf-cat-*` role.

**Value changes.** The occurrences are the catalogue literals with the same colour key, in the change's layers
(`proposal` covers `script`, `markup` and `static`); translucent ones only with `alpha_variants`. A one-theme change
leaves out the other theme's occurrences only where their theme is certain: stylesheets (`css-file`, `svelte-style`),
by the rule's selectors and media queries, and markup (`svelte-markup`), by the `dark:` variant of the colour's own
class.

A script occurrence is always kept: its theme is a guess, so the agent reads its `theme_context`.

---

## ⚓ The Anchor {: #anchor }

An anchor (`LabAnchor` in `types.ts`, snake case as in the export) says where a change was decided: the element picked
in the app, with the route, the test ids and CSS.

| Field | Content |
|:--|:--|
| `route` | SvelteKit's route id (`page.route.id`) without its `(group)` segments, dynamic segments kept as `[param]` (`/assets/[id]`, `/fx/[pair]`, never the record's id), plus `?tab=` when there is one; the path only where SvelteKit has no route id |
| `theme` | The theme on screen when the element was picked: `light` or `dark` |
| `testids` | The test ids from the element up, nearest first, as the code writes them (`prefix*` for an instance of a templated id); at most 8 |
| `css_path` | The element's own path below its nearest test id (or `body`), positions included |
| `element` | `tag`, `classes` (without Svelte's scope class) and `scope_class`, that class apart: per-build context |
| `selector`, `breadth` | The property's specialisation selector; `component` (every instance) or `element` (no test id around: this element only) |
| `matches` | How many elements `selector` matched in the app tab when the element was picked |
| `property`, `computed` | The property and its computed value |
| `source` | What sets it: `kind` (a [source kind](element-tab.md#element-tab)), the winning rule's `selector`, the `var` it reads (head of the chain), the Tailwind `class` |
| `candidates` | Where to bind a specialisation: `file`, `line`, `why` and `needle`, the text expected there |

!!! warning "No element text in an export"

    The anchor says where the element is (route, test ids, CSS), never what it shows: no text content, no cell value.
    A debug build can run on real data (`./dev.py server --debug`), and an export travels by e-mail or chat. A
    templated test id is written as `prefix*`, so the record it names stays out too. Keep it that way when you extend
    the picker, and mind the one gap left ([Known Limits](layers-and-limits.md#picker-limits), lower-case values).

**An example entry**, compacted. The designer pointed at the layout `div` in the selection column's header cell of the
transactions table; `#ff00aa` is a test value, and the Svelte scope class (`svelte-1utaimv`) belongs to that build:

```json
{
  "id": "element:color@light~[data-testid=\"tx-table\"] > div > div > table > thead > tr > th",
  "layer": "element",
  "scope": "light",
  "preview": true,
  "target": "[data-testid=\"tx-table\"] > div > div > table > thead > tr > th",
  "from": "rgb(100, 116, 139)",
  "to": "#ff00aa",
  "occurrences": [
    {"file": "src/lib/components/table/DataTable.svelte", "line": 1607, "raw": "#64748b", "why": "matched-rule"},
    {"file": "src/lib/features/transactions/TransactionsTable.svelte", "line": 993, "raw": "tx-table", "why": "testid"}
  ],
  "property": "color",
  "anchor": {
    "route": "/transactions",
    "theme": "light",
    "testids": ["tx-table", "transactions-page", "app-shell"],
    "css_path": "[data-testid=\"tx-table\"] > div:nth-of-type(1) > div > table > thead > tr > th:nth-of-type(1) > div",
    "element": {"tag": "div", "classes": ["flex", "items-center", "justify-center", "gap-1"], "scope_class": "svelte-1utaimv"},
    "selector": "[data-testid=\"tx-table\"] > div > div > table > thead > tr > th",
    "breadth": "component",
    "matches": 12,
    "property": "color",
    "computed": "rgb(100, 116, 139)",
    "source": {"kind": "rule-literal", "selector": "th.svelte-1utaimv", "var": null, "class": null},
    "candidates": [
      {"file": "src/lib/components/table/DataTable.svelte", "line": 1607, "why": "matched-rule", "needle": "#64748b"},
      {"file": "src/lib/features/transactions/TransactionsTable.svelte", "line": 993, "why": "testid", "needle": "tx-table"}
    ]
  }
}
```

The picked `div` inherits its colour from the `th`, which declares it: the specialisation targets that `th` in every
instance of the transactions table (the 12 header cells). Read together, the candidates give the binding: the
`DataTable.svelte` rule would read a new variable, set by the transactions table where its test id is written, so that
the other tables keep their colour. The same change in the Markdown twin:

```markdown
## element · `[data-testid="tx-table"] > div > div > table > thead > tr > th` · color · light

- `rgb(100, 116, 139)` → `#ff00aa`
- element: `/transactions` · light · `div` · `tx-table` ‹ `transactions-page` ‹ `app-shell`
- selector: `[data-testid="tx-table"] > div > div > table > thead > tr > th` (component, 12 elements on the page)
- source: rule-literal · `th.svelte-1utaimv`
- css_path: `[data-testid="tx-table"] > div:nth-of-type(1) > div > table > thead > tr > th:nth-of-type(1) > div`

Where to bind the new variable:

| File | Line | Expected text | Why |
|---|---:|---|---|
| `src/lib/components/table/DataTable.svelte` | 1607 | `#64748b` | matched-rule |
| `src/lib/features/transactions/TransactionsTable.svelte` | 993 | `tx-table` | testid |
```

---

## 📥 Import

**Import** reads an export back (`parseImport()` in `export.ts`). The imported changes **replace** the current ones;
notes, author and variants come from the file when it has them.

| Input | What happens |
|:--|:--|
| Schema other than `lf-designer-lab/1` | Refused |
| A change with an unknown layer or scope, or an unsafe `to` | Reported and skipped |
| An `element` change | Skipped as invalid unless its selector passes `isSafeSelector()`, its `property` is one a specialisation can set, and a `chart` one carries a `color_key` (`#rrggbb` or `oklch(…)`) |
| A `category` change | Skipped as unknown unless its target has a safe shape (`type:`, `sector:`, `country:` or `bucket:`, then at most 60 letters, digits, spaces or `_&.-`) and names a category of the running catalogue |
| An `anchor`, on any layer | `sanitizeAnchor()` keeps only the shape and sizes the Lab writes (one-line strings within limits: route 300 characters, selectors 600; at most 8 test ids, 40 classes, 20 candidates; the enums `theme`, `breadth`, `source.kind`, `why`; positive line numbers; a `--name` for `source.var`). Without a readable route, safe selector, property or tag it is dropped with a warning; the change is kept |
| `catalog_hash` differs | A warning: the code changed since the export |
| A single-occurrence `css-literal` change | Found again by file, line and raw value; when gone, it falls back to every occurrence of the value, with a warning |
| The same id twice | One change per id, as in the Lab: the later replaces the earlier, in its place, with a warning |

---

## ✅ Verifying an Export {: #verify-export }

`verify-export.mjs` checks an export against the code as it is now. Run it from the repository root:

```bash
node frontend/scripts/designer-lab/verify-export.mjs designer-lab-changes.json          # human summary
node frontend/scripts/designer-lab/verify-export.mjs designer-lab-changes.json --json   # lf-designer-lab-verify/1 report
```

It rebuilds the catalogue to compare its hash with `catalog_hash`, then looks for every occurrence on its `file:line`,
case-insensitively. The text it looks for is the occurrence's `raw` when it has one (a literal, or the class of a role
utility), else, for a `css-var` change, the `family-shade` of its `--color-*` target (`emerald-600`). Each occurrence
is **ok** (still there), **moved** (elsewhere in the same file, reported with the nearest line) or **missing**.

Variable definitions are checked the same way, and `value_now` reports a definition whose value changed. `--root <dir>`
checks another `frontend/` tree. An export is input: a path that leaves the checked tree (`../../etc/hosts`) is never
read, and counts as missing (as gone, for a candidate).

**Specialisations and anchors.** The candidates of an `element` change are located the same way, on their `raw` text,
but counted apart (`candidates_ok`, `candidates_moved`, `candidates_missing`): a candidate that moved or is gone is a
hint, not an error. Every change with an anchor, and every `element` change, gets an `anchor.status`:

| `anchor.status` | Meaning |
|:--|:--|
| `ok` | For a specialisation, at least one candidate is still there; and every test id of the anchor is still written in the code |
| `testid-missing` | A test id of the anchor is not written in the code (listed in `testids_missing`): the component moved or was renamed. A warning |
| `no-candidates` | A specialisation that lists no candidate: the agent binds it by test id |
| `lost` | A specialisation none of whose candidates is still there, in place or moved: exit code 1 |

`no-candidates` and `lost` come first; `testid-missing` only when neither applies. Test ids are checked against the
rebuilt catalogue (`testidKnown()`): a static id must still be written, or produced by a known prefix; a `prefix*` is
known when it extends a catalogue prefix, or when static ids start with it. The totals add `anchors_lost` and
`anchor_testids_missing`, and the human summary a line for the specialisations.

**Chart categories.** The occurrences of a `category` change are found by key and theme, never by value
(`locateCategory()`): categories share values. `categoryLines()` of the scanner reads the file, and the line that writes
the change's `target` in the occurrence's `theme_context` decides: **ok** when that is its own line, **moved** when the
key and theme are on another line now, **missing** when the key is gone or its line holds a value other than `raw` (the
export's starting value is stale).

| Exit code | Meaning |
|:--|:--|
| `0` | Nothing missing and no specialisation lost: moved occurrences, moved or gone candidates, `testid-missing` and `no-candidates` are fine |
| `1` | At least one occurrence is missing, or a specialisation is `lost` |
| `2` | Bad input: no file, not JSON, or not an `lf-designer-lab/1` export |

---

## 🤖 The Skill `designer-lab-apply` {: #skill }

`.claude/skills/designer-lab-apply/SKILL.md` tells an agent how to apply an export:

1. verify it with `verify-export.mjs`;
2. group the changes by layer;
3. apply them occurrence by occurrence (never a blind replace of a value everywhere), respecting `scope` and
   `theme_context`, and the owners of `app.css` and of the token files;
4. prove the effect with a same-day gallery diff (`scripts/visual_review/README.md`);
5. report every change, including those not applied and why.

| Change | How it is applied |
|:--|:--|
| A value with `color-mix(…, transparent)` | As written, which keeps a `var()` base referenced |
| `element` | The shared source stays: the agent binds another role at the candidates, and asks for a new one when none fits: a component has no colour variable of its own. `target` is the preview's selector, context rather than code to paste; the component is found by route, test ids and CSS path, never by content |
| `category` (a sector or a country) | On the lines its `occurrences[]` list in `chartCategories.ts`, one per theme, **never by value**. The shades past the end of the country sequence follow by themselves |
| An asset type, the cash or `Unknown` | A `css-var` change of its `--lf-cat-*` role, applied in `tokens.css`. Subtype shades follow by themselves |

Changing how the app looks is a decision: an agent applies an export only when the developer asks, in work allowed to
change the appearance.
