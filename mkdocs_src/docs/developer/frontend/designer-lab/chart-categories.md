# 🍩 Chart Categories {: #chart-categories }

The charts draw each asset type and each sector in a **fixed colour, chosen by key**: 11 asset-type families and 14
sectors, plus two buckets, `Liquidity` (the cash) and `Unknown`. The countries have 14 colours of their own, keyed by
their place in the order of the chart (`1` to `14`).

All of them are read through `frontend/src/lib/theme/chartCategories.ts`, under a four-clause contract with the Lab;
the clause names (C1–C4) are those of the tests that pin them.

```mermaid
flowchart LR
    CHART["A chart"] -->|"C1 categoryColor()"| CC["chartCategories.ts"]
    CC -->|"C3 debug build: ask first"| HOOK["__lfDesignerLab.categoryColor"]
    HOOK --> ENG["engine/categories.ts"]
    CC -->|"C2 table line / --lf-cat-* role"| VAL["colour"]
    ENG -->|"C4 lf:chart-colors-change"| CHART
```

---

## 📜 The Contract

| Clause | Rule |
|:--|:--|
| **C1, one read point** | Every chart reads a category's colour through `categoryColor(kind, key, dark)`, borrowed colours included ([Reach](#reach)) |
| **C2, one literal per line** | The tables of the sectors (`SECTOR_COLORS`) and of the countries (`COUNTRY_COLORS`) write one literal per line, each entry under its key, as `light:` and `dark:`: an edit is exported by file and line |
| **C3, a hook in debug builds** | `categoryColor` first asks `globalThis.__lfDesignerLab?.categoryColor?.(kind, key, dark)`, inside a `typeof __LF_DESIGNER_LAB__ !== 'undefined' && __LF_DESIGNER_LAB__` branch a release build drops |
| **C4, a redraw signal** | `onChartColorsChange(cb)` and `notifyChartColorsChange()` in `src/lib/theme/themeMode.ts`: the event `lf:chart-colors-change` on `document` |

**Asset types, the cash and `Unknown` are roles.** Their colours are not literals of the file but the roles
`--lf-cat-*` of `tokens.css` (`ASSET_TYPE_ROLES`, `LIQUIDITY_ROLE`, `UNCLASSIFIED_ROLE`, listed by `CATEGORY_ROLES`),
which the asset types' badges read too. The Lab shows each as a view of its role and edits the role, so a change
reaches badges and charts together.

**C1 readers.** The allocation pie and allocation history, with legends and tooltips; the PAC planner's exposure bars
(`actualColours()` in `exposureBarColours.ts`: a type by its family, its subtypes shaded, a sector by its key, a
country by its place, the uncategorised remainder as `Unknown`); the semi-donut's owners and the allocation history's
countries through `sequenceColor`; the Growth chart's broker lines through `growthBrokerColor()`.

**C3 and the release guard.** The app imports nothing of the Lab. The [release guard](availability.md#release-builds)
looks for `lf-designer-lab`, which the name `__lfDesignerLab` does not hold: the minifier keeps the branch out, and
`chartCategories.test.ts` checks it on a minified build.

**C4 readers.** A chart that hears the event rebuilds its whole option, so it reads its categories again, and the roles
it reads through `chartRoles` (`roleColors.ts`, the sRGB bridge).

---

## 🔑 The `category` Change

Sectors and countries share values (in the light theme `Technology` and the first country, `Utilities` and the
eleventh…), and some category values are written elsewhere too, by a role or another chart: changing the value in the
**Charts** tab would recolour several categories at once. So a `category` change names **one category by its key**, as
the table writes it: `sector:<Key>` or `country:<place>` (`country:1`).

- Its id is `category:<target>@<scope>`.
- Its value is any colour the editor accepts: a literal, a `var()`, a mix with `transparent`.
- It has no granularity and no translucent-variant choice: the change is by key.

??? info "Data from an earlier version"

    A saved state or an imported export may hold a `category` change on `type:<KEY>`, `bucket:Liquidity` or
    `bucket:Unknown`.
    `asRoleChange()` (`store.ts`) converts it into a `css-var` change of its `--lf-cat-*` role, when the state is read
    and on import.

---

## ⚙️ The Engine

`engine/categories.ts`, part of the engine chunk, holds the `category` changes of the applied state and answers the
hook, which `client.ts` publishes as `categoryColor` ([The Debug Hook](engines.md#debug-hook)). It answers nothing
until a state with an effect loads the engine, nor while the state is suspended: the table's colour then stands.
Otherwise, for a category with a change in the asked theme:

- a change for that theme wins over one for `both`, as in L1;
- the value is resolved at each ask: a `var()` follows the page's current value of the variable (an L1 edit
  included), and a value that does not resolve now gives no answer;
- the answer is a canvas colour clamped to sRGB: `#rrggbb` when opaque (the form the subtype shades mix), `rgba()`
  when translucent;
- keys go through `lookupKey` of `chartCategories.ts`, as in `categoryColor`: case, spaces and underscores ignored
  (`Health Care`, `HEALTH_CARE`); the two buckets answer for every kind.

`stats().categoryOverrides` counts the `category` changes the engine holds.

---

## 🔁 The Redraw Signal {: #redraw }

The engine calls `notifyChartColorsChange()` when what the charts read at their draw has changed since its last check
(`signalChartInputs()` in `engine/index.ts`). It compares one signature:

- the `css-var` and `category` changes, by id and value;
- the custom-property declarations the stylesheet pass rewrote, on a root rule or a component's, as selector, property
  and value (`variableRewrites()` in `engine/stylesheets.ts`). The roles of `tokens.css` (the derived ones aside) are
  literals, so a **Stylesheets** edit of such a value changes the role.

The check runs at the end of `applyState()` (a change added, edited or removed, the state suspended, resumed or reset)
and again after the theme observer has re-planned the stylesheets. A literal scoped to one theme rewrites a role in
that theme only: after the switch the check signals once, whatever order the observers ran in.

Nothing is sent while the signature stays the same: the same changes applied again, stylesheet literals that define no
variable, chart colours and chart specialisations (L3 patches drawn charts itself), the colour-vision mode. A
stylesheet that arrives later sends no signal of its own ([Known Limits](layers-and-limits.md#known-limits)).

---

## 🌈 Reach {: #reach }

- A category's colour is the base of its family's subtype shades (`familyShade`), mixed from what `categoryColor`
  returns.
- Categories without a key of their own take a colour by rank (`sequenceColor`): the semi-donut's owners borrow the
  eight asset types of `CATEGORY_SEQUENCE`; the countries take `COUNTRY_SEQUENCE`, the fourteen places of their own
  table. Past the end of a sequence, the next round is one shade further.
- The Growth chart's broker line *i* takes the colour of `CATEGORY_SEQUENCE[i]` for the first eight lines, then the
  shaded rounds of `sequenceColor` (`growthBrokerColor()` in `src/lib/theme/chartPalettes.ts`, read each time the
  series are built).

Every chart that reads a category redraws on C4, so a `category` change reaches all of them at once, shades and
borrowed colours included: a type edit also recolours the broker lines that borrow it.

The limits of the category layer are in [Known Limits](layers-and-limits.md#category-limits).
