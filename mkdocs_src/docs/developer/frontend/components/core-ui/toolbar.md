# 🧭 Toolbar & Responsive Layout

`PageToolbar` is the shared shell of the 6 main pages (Dashboard, Broker Detail, Assets list/detail, FX list/detail).
It lays out **filters + summary + actions + tabs** in one responsive bar driven by its container's width, so no page
writes its own breakpoint logic.

```mermaid
graph TD
    RL["responsiveLayout.svelte.ts<br/><small>ResizeObserver · thresholds → layoutMode</small>"] --> PT["PageToolbar.svelte<br/><small>Shell: Filters · Summary · Actions · Tabs</small>"]
    PT --> DRP["DateRangePicker<br/><small>align=start, badge jolly fill</small>"]
    PT --> TB["TabBar<br/><small>fillWidth, shrinkLabelsToFit</small>"]
    PT --> LS["labelShrink.ts<br/><small>Linear font auto-shrink</small>"]

    PT -.->|used by| DASH["Dashboard"]
    PT -.->|used by| BD["Broker Detail"]
    PT -.->|used by| AL["Assets List/Detail"]
    PT -.->|used by| FX["FX List/Detail"]
    TB -.->|used by| ST["Settings<br/><small>scrollable, two bars</small>"]

    style RL fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style PT fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style DRP fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style TB fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style LS fill:#fff3e0,color:#1b1b1b,stroke:#e65100
```

**Key files**:

| File | Role |
|---|---|
| `lib/utils/layout/responsiveLayout.svelte.ts` | thresholds + `layoutMode` |
| `lib/components/ui/toolbar/PageToolbar.svelte` | the shell |
| `lib/components/ui/date/DateRangePicker.svelte` | the date picker |
| `lib/components/ui/date/DateRangePresets.svelte` | its preset buttons and the measured "jolly" badges |
| `lib/utils/layout/labelShrink.ts` | shared linear label auto-shrink |
| `lib/utils/layout/dropdownPosition.ts` | the fixed-dropdown preset (`FIXED_DROPDOWN`) and `clamp()` |

---

## 🎯 The 4 layout tiers

`PageToolbar` uses no CSS media queries: a `ResizeObserver` watches its own container against a set of **pixel
thresholds configured per page**. The resulting `layoutMode` always matches the name of the threshold that triggered it
(no separate vocabulary to keep in sync):

| `layoutMode` | Triggered when | Picker + Summary ("Centro") | Actions |
|---|---|---|---|
| `oneRow` | width ≥ `oneRow` | side-by-side, picker renders as 1 row (full preset badges) | side-by-side, 2×2 grid |
| `denseRow` | between `denseRow` and `oneRow` | side-by-side, picker renders as 2 internal rows | side-by-side, 2×2 grid |
| `stackFilters` | between `stackFilters` and `denseRow` | stacked below the picker (start-aligned, width capped to the picker's own width) | still **beside** the stacked column, but as a 4×1 vertical list |
| `oneColumn` | width < `stackFilters` | same as `stackFilters` (no further change) | move **below** everything, back to a 2×2 grid |

A page reads 3 semantic flags instead of comparing `layoutMode` strings, so a change of the tiers touches only
`PageToolbar`:

- **`filtersStacked`** — true in `stackFilters` + `oneColumn`. The flag pages should read for "my Center content must become full-width/justified".
- **`isStacked`** — true ONLY in `oneColumn` (the whole bar, Actions included, is one column).
- **`actionsStacked`** — true ONLY in `stackFilters` (Actions render as a 4×1 column instead of 2×2).

!!! note "The `oneColumn` threshold itself has no effect"

    Below `stackFilters` the tier is *always* `'oneColumn'`: there is no narrower tier, so the value of the `oneColumn`
    threshold is never compared. It is a reserved placeholder for a possible sub-tier, with no fixed offset from
    `stackFilters` (the gap ranges from 40 on FX detail to 150 on Assets detail).

    The only threshold that decides the `stackFilters` ↔ `oneColumn` boundary is `stackFilters` itself.

---

## 🔧 Thresholds — current values per page

Each page passes its own `thresholds` object to `<PageToolbar>`: there is no shared default, every page is tuned
against its own content.

Dashboard and Broker Detail share one view, `PortfolioToolbar.svelte`, which passes `profile.toolbar.thresholds` from
`portfolioScopeProfile()` (`lib/features/portfolio-view/portfolioScopeProfile.ts`): edit those two rows there, not in a
route.

| Page | `oneRow` | `denseRow` | `stackFilters` | `oneColumn` | `labelHideActions` | `labelHideTabs` |
|---|---|---|---|---|---|---|
| Dashboard | 1000 | 990 | 510 | 390 | 210 | 610 |
| Broker Detail | 1000 | 840 | 530 | 430 | 270 | 710 |
| Assets (list) | 1340 | 1020 | 520 | 400 | 250 | 370 |
| Assets (detail) | 1215 | 890 | 510 | 360 | 230 | 370 |
| FX (list) | 1120 | 1030 | 560 | 400 | 260 | 370 |
| FX (detail) | 870 | 650 | 400 | 360 | 230 | 370 |

- **`labelHideActions`** / **`labelHideTabs`** — independent thresholds below which Action-button labels / Tab labels
  disappear entirely. Hiding is always the *last* resort (see
  [Auto-shrink labels](#auto-shrink-labels-before-they-hide) below).
- **`noExtraLabel`** *(optional, Dashboard only, 410)* — hides a page-specific decorative label (Dashboard's
  "Currency:" prefix next to the currency selector) below a given width, independently of the tier system.

!!! tip "Tuning thresholds live, no rebuild needed"

    Every page registers its layout instance on `window.__lfLayouts.<name>` (open DevTools console):

    ```js
    // Available page names: dashboard, brokerDetail, assetsList, assetDetail, fxList, fxDetail
    window.__lfLayouts.dashboard.thresholds
    // { oneRow: 1000, denseRow: 990, stackFilters: 510, oneColumn: 390, ... }

    // Change a threshold — recalculates immediately, no resize needed
    window.__lfLayouts.dashboard.thresholds.stackFilters = 480

    // Read the resulting mode
    window.__lfLayouts.dashboard.layoutMode
    ```

    Widths are compared in **content-box** (the bar's own interior, excluding its `p-4` padding).
    `getBoundingClientRect()` in DevTools returns border-box, so subtract ~32px if reading it directly.

---

## 🔡 Auto-shrink labels before they hide {: #auto-shrink-labels-before-they-hide }

Some languages render the same UI string much longer than others (e.g. French "Vue d'ensemble"). Instead of hiding a
label the moment it does not fit, `labelShrink.ts` computes a continuous **linear scale factor** from the measured
geometry and shrinks every label in a group uniformly.

- The floor is 75% (`DEFAULT_LABEL_SHRINK_FLOOR`), for readability.
- Labels disappear entirely only once the independent `labelHideActions`/`labelHideTabs` threshold is crossed.
- Used by `TabBar.svelte` (its `shrinkLabelsToFit` prop) and by `PageToolbar.svelte`'s Actions zone, which reads the
  `button > span` labels directly, with no per-page wiring.

## ↔️ Scrollable tab bar {: #tabbar-scrollable }

`scrollable` is an opt-in prop of `TabBar` (`lib/components/ui/tabs/TabBar.svelte`), default `false`: the other bars
(`PageToolbar`, Files, the asset data editor) keep their markup.

Only the [Settings page](../features/settings/tab-registry.md#settings-page) passes it, to both its bars: the top bar (four tabs and
the «Administration» group) and the second bar of the group's tabs (five for an administrator). Each button keeps its
natural width above `sm`, and the card around the bars is `overflow-hidden`. Without `scrollable`, in a long language
(French, Spanish) or a narrow window, the last tabs would be cut off at the card's edge.

With it, the tab row (`role="tablist"`) sits inside a horizontal scroll container (`data-testid="tab-bar-scroller"`, `overflow-x-auto`, thin scrollbar):

- **The row is `min-w-full w-max`**: never narrower than the bar, so an entry's `ml-auto` (the Settings «Administration» group, `alignEnd`) still pushes it right while the tabs fit; wider than the bar, and scrolling, when they do not.
- **The active tab stays whole in view**: `revealActiveTab()` moves only the scroller's `scrollLeft`, never the page,
  just enough to show it. It runs on a change of tab (click, `activeTab` prop, `?tab=` on load), when the bar or the
  row resizes (a `ResizeObserver` on both), and when the labels change (a language switch).
- A tab reached with the keyboard is brought into view by the browser's own focus scrolling.

### 🌫️ The sides that hide tabs fade {: #tabbar-fade }

The scroller carries `data-fade`, with a 1 px tolerance on each side:

| `data-fade` | When |
|---|---|
| `none` | the row fits |
| `start` | tabs hide on the left (`scrollLeft > 1`) |
| `end` | tabs hide on the right (`scrollLeft + clientWidth < scrollWidth - 1`) |
| `both` | both |

`updateFade()` sets it once mounted, on every `scroll` event of the scroller, from the `ResizeObserver`, and in the
frame after a change of tab or of labels. The user's own scrolling is never undone: no reveal runs on a scroll.

After a change of tab or of labels it runs after `revealActiveTab()`, so it reads where the reveal left the scroller. It
also runs when nothing scrolled: a shorter language that fits goes back to `none`.

The fade is a CSS mask on the scroller: Tailwind 4.1's `mask-l-from-[calc(100%-1.5rem)]` for `start` and
`mask-r-from-[calc(100%-1.5rem)]` for `end`, a linear gradient from opaque to transparent over the last 1.5rem of that
side, the two intersected for `both`.

- A mask takes only the alpha of its gradient, so the fade brings no colour and follows the bar's own roles in both
  themes.
- The classes are whole literals in `FADE_CLASSES`, so that Tailwind generates each one.

### 🚫 Why not the other props

- **Not `shrinkLabelsToFit`**: it compares each label with its own button's box, which at natural width always holds
  it, so nothing ever shrinks.
- **Not `fillWidth`**: it stretches every tab to an equal share of the bar, leaving no free space for `ml-auto` to push
  the «Administration» group over.

### 🧪 Tests

`./dev.py test front-utility component-unit` runs `lib/components/ui/tabs/TabBar.test.ts`:

- the markup with and without `scrollable`
- the reveal on a modelled layout: on mount, on a change of tab, on a click, on a resize, on a language switch
- the fade: no `data-fade` without `scrollable`; scrolling both ways, the scroll left to the user; a resize of the
  scroller and of the row; the reveal on mount, after a resize and after a language switch; a row that fits again; the
  mask on the named sides only, without a colour

## 📐 "Justified" Center alignment

When `filtersStacked`, a page's Center content (currency selector, search/filters, price summary, etc.) stacks below
the `DateRangePicker`. It is **start-aligned and capped to the picker's own current width** (the picker's bindable
`effectiveMaxWidth`), never centered and never wider than the picker:

```svelte
<DateRangePicker align="start" {layoutMode} bind:effectiveMaxWidth={pickerMaxWidth} />
<div class="{filtersStacked ? 'w-full' : ''}" style={filtersStacked && pickerMaxWidth ? `max-width: ${pickerMaxWidth}px` : ''}>
    <!-- Center content -->
</div>
```

Any row with more than one element in this capped zone uses **`justify-around`** (never
`justify-between`/`justify-center`). For 2 elements it distributes the free space 1/4 : 2/4 : 1/4 (start : middle :
end), without the oversized gap `justify-between` leaves between small, unrelated controls.

!!! warning "A label and its own control are ONE unit, not two"

    If a row has a decorative label next to its own input/select (e.g. "Currency: [selector]"), wrap **both together**
    in a shared container before applying `justify-around` to the row. Otherwise the label and the control get spaced
    apart as if they were two independent items.

---

## 📁 Extending the system to a new page

1. Use `<PageToolbar thresholds={{oneRow, denseRow, stackFilters, oneColumn, labelHideActions, labelHideTabs}}
   layoutDebugName="uniqueName">`. The snippets receive:
    - `filters`: `{layoutMode, isStacked, filtersStacked, showExtraLabels}`
    - `summary`: `{layoutMode, isStacked, filtersStacked}`
    - `actions`: `{layoutMode, showActionLabels, actionsStacked}`
2. Pass `align="start"` + `layoutMode={layoutMode}` + the same `debugName` to `DateRangePicker`. Without `layoutMode`
   the picker always stays 1-row, ignoring the page's thresholds.
3. Never wrap the picker in an extra `<div class="flex flex-1 ...">` with no width cap of its own: its root already
   applies `grow` + `max-width` when `align="start"`, and an uncapped wrapper grows past its real content and misaligns
   any sibling zone. If a `data-testid` is needed on the wrapper, use `class="contents"` (exits the box model, keeps the
   attribute queryable).
4. Give any other element sharing the `filters` row with the picker (currency selector, search box, etc.) `shrink-0`:
   only the `DateRangePicker` itself shrinks or sheds badges under pressure.
5. For a hand-rolled dropdown panel, place it with `placeAgainst(trigger, panel, FIXED_DROPDOWN, UNMEASURED_PANEL)`
   (`lib/utils/layout/anchoredPanel.ts`; the two presets are in `dropdownPosition.ts`) rather than plain `position: absolute`: fixed positioning escapes
   `PageToolbar`'s own `overflow-hidden` card wrapper.

**See also**: [Date Pickers](datePickers.md) for `DateRangePicker`'s own preset/badge-fill mechanics.
