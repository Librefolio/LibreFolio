# 🌳 TreeSelect and AssetTypeSelect

`TreeSelect` is the generic two-level select; `SignalTreeSelect` and `AssetTypeSelect` are built on it.

## 🌳 TreeSelect {: #treeselect }

A two-level searchable select: **groups** that open and close, **items** inside them, a search box that crosses both
levels, and a full keyboard model. Four props adapt it to a caller: the row content (`item` and `groupLabel`
snippets), the test ids (`testIdPrefix`), the model (`inline` groups) and the trigger (`showSelected` +
`selectedItem`).

The data shapes live in `treeSelect.ts`, so data builders can describe a tree without importing a component:

```ts
interface TreeSelectItem {
    value: string;
    searchText: string; // matched as given: callers pass it lower-cased
}

interface TreeSelectGroup<T extends TreeSelectItem = TreeSelectItem> {
    key: string;
    label: string;
    subtitle: string;
    items: T[];
    inline?: boolean; // items sit at the root: no group row, nothing to open or close
    icon?: string; // for a custom groupLabel snippet; the default group row ignores it
}
```

Groups themselves are never selectable.

| Prop | Default | Purpose |
|---|---|---|
| `value` | `''` | Selected value (bindable) |
| `groups` | — | The tree |
| `item` | — | Snippet rendering a row (required) |
| `groupLabel` | label + subtitle | Snippet for the content of a group row; the chevron and the count badge stay the component's |
| `showSelected` | `false` | `true` makes it a **form field**: the closed trigger shows the value through `selectedItem`. `false` keeps it an **action picker** that always shows its placeholder |
| `selectedItem` | — | Snippet for the closed trigger; used only with `showSelected` |
| `placeholder` | `''` | Text of the closed trigger (falls back to *Select*) |
| `testId` | — | Root test id; the trigger is `${testId}-button` |
| `testIdPrefix` | `'tree-select'` | Rows are `${prefix}-option-{value}`, group rows `${prefix}-group-{key}` |
| `flat` | `false` | Ignore the grouping and render one flat listbox |
| `defaultExpanded` | `'first'` | Which group opens by itself: the first collapsible one (only while none is open), the one holding the value (`'selected'`), or none (`'none'`) |
| `searchPlaceholder`, `noMatchesText` | *Search*, *No data available* | Texts of the search box and of an empty result |
| `minDropdownWidth` | `390` | Lower bound of the dropdown width in px; it never shrinks below the trigger nor grows past the viewport |
| `triggerBorderClass` | `border-lf-input` | Border role of the closed trigger |
| `onchange` | — | Called with the chosen value |

Behaviour worth knowing:

- **Search** is a case-insensitive substring test on `searchText` alone, in source order: the tier ranking of
  `SearchSelect` does not apply. Groups left without matches disappear. While a query is active every surviving group
  is shown open, and the keyboard walks the items only. Each keystroke, and the clear button, move the highlight back
  to the first entry.
- **Keyboard**: ↑/↓ move and wrap around at the ends (`SearchSelect` stops instead), Home/End jump, Enter toggles a
  group or selects an item, → opens a closed group, ← closes an open one, Escape closes. On the closed trigger a
  printable key opens the dropdown and seeds the search, and ↑ opens it on the last entry.
- **Opening** expands the `defaultExpanded` group and, with `showSelected`, highlights the selected item.
- **ARIA**: the trigger is a `combobox` that announces a `tree` (a `listbox` when `flat`); rows are `treeitem`s
  (`option`s), driven through `aria-activedescendant`.
- **Dropdown**: `position: fixed`, at most 420 px tall, opening upwards when less than 360 px remain below the trigger
  and more room is available above it.

**Used in**: `AssetTypeSelect` and `SignalTreeSelect`.

### 📈 The signals panel {: #signaltreeselect }

`features/signals/components/SignalTreeSelect.svelte` is a thin adapter over `TreeSelect`. It supplies only
`SignalOptionContent` as row content, the `signal-tree` test-id prefix and the `signals.selector.*` texts, and stays an
action picker whose first family opens by itself; `ChartSignalsSection` uses it.

The panel's contract — `${testId}-button`, `signal-tree-group-*` rows publishing `aria-expanded`,
`signal-tree-option-*`, the first group opening by itself, which `e2e/gallery.spec.ts` relies on — is pinned by
`features/signals/components/SignalTreeSelect.test.ts`, which must stay green **unedited** after a change to
`TreeSelect`.

## 🏷️ AssetTypeSelect {: #assettypeselect }

The **Type** field of the asset modal: a `TreeSelect` over the two-level asset type taxonomy — base types at the root,
the **ETF** and **Crowdfunding** families as groups, each listing its generic member first. Props: `value` (bindable),
`testId`, `placeholder`, `onchange`.

- **The tree** comes from `buildAssetTypeTree(t)` in `utils/assetTypes.ts`, which walks `ASSET_TYPE_MENU_ORDER` —
  hand-written: the enum's own order, with each family placed where its container sits.
- **Groups.** Runs of standalone types become `inline` groups (keys `__root-N`), at the root with no group row. Each
  family becomes a group keyed by its container type (`ETF`, `CROWDFUND`), labelled `assets.typeSections.<FAMILY>` and
  drawn with the container's icon. `ASSET_TYPE_FAMILY` maps each subtype to its container.
- **The generic member** stays an ordinary, selectable row, first in its group. The group row *ETF* opens the family,
  while the row *ETF* inside it *is* the choice "an ETF of mixed or unstated content". It carries the hint
  `assets.typeHints.<FAMILY>` — *Mixed or unstated content*, *P2P and business lending*.
- **Search** runs on the enum value, the label and the hint, lower-cased: a code-minded user can type `etf_bond`,
  everybody else the label.
- **TreeSelect settings**: `showSelected` (it is a form field), `defaultExpanded="selected"` (the family holding the
  current value opens by itself), `minDropdownWidth={300}`, `triggerBorderClass="border-lf-input"` and the
  `assets.typeSelect.*` search and empty texts.
- **Rows** show the type icon from `getAssetTypeIconUrl()`, the label and the hint; members of a family are indented.
- **Test ids**: trigger `${testId}-button` — `asset-modal-type-button` in `AssetModal` — group rows
  `asset-type-tree-group-{FAMILY}`, options `asset-type-tree-option-{TYPE}`.

The type filters of the asset list keep their own flat lists.

!!! note "The menu is complete because a test says so"

    `ASSET_TYPE_MENU_ORDER` is written by hand to group the families, so it is not complete by construction: a type
    added to the backend enum and forgotten here would be missing from the dialog.
    `utils/__tests__/assetTypeTables.test.ts` reads the array — as text, because `generated.ts` is gitignored —
    together with the Python enum, and fails when they differ.

    The same gate covers `PNG_MAP`, the icon files on disk, the badge colours (each one the colour of what the asset
    contains), the type filter of `AssetTable`, the families (every one contiguous in the menu, its container first)
    and the tree `buildAssetTypeTree()` builds from them.

### 🖼️ Composite type icons {: #composite-type-icons }

A subtype is drawn with a **composite**: its family's icon, whole, with a small pastille in the bottom-right corner
showing what it contains — `ETF_STOCK` is the ETF tag with the stock pastille. The container says what the instrument
*is*, the pastille what it *holds*.

- **The pastille** is the icon of the base type the subtype contains, `PNG_MAP[primaryAssetType(x)]`, with one
  exception: `ETF_MONETARY` contains no base type and borrows `liquidity`. The mapping is written out in
  `ASSET_TYPE_CONTENT_ICON`, next to `PNG_MAP` and `ASSET_TYPE_FAMILY` in `utils/assetTypes.ts`, so the exception
  stays visible.
- **Static files, not an overlay.** Some twenty call sites draw the type icon with three technologies (Svelte `<img>`,
  hand-built HTML table cells, ECharts rich text), all through `getAssetTypeIconUrl()`: one file per subtype reaches
  every one of them unchanged. An asset with a custom icon keeps its own.

`scripts/compose_asset_type_icons.py` generates them. It reads the three maps from `assetTypes.ts` **as text**, refuses
to run when `PNG_MAP` does not name the composite `{container file}-{content file}` or when a base icon is missing,
and writes every composite into both `frontend/static/icons/asset-types/` and
`mkdocs_src/docs/static/icons/asset-types/`. Run it from the repository root:

```bash
pipenv run python scripts/compose_asset_type_icons.py          # regenerate the composites
pipenv run python scripts/compose_asset_type_icons.py --check  # compare with the files on disk, write nothing
```

Rerun it whenever a base icon or one of the three maps changes. The same gate test holds the naming convention, checks
that every composite ships to both folders, and holds every pastille to the content rule, `ETF_MONETARY` being the
declared exception.

There are seven composites: `etf-stock`, `etf-bond`, `etf-commodity`, `etf-real-estate`, `etf-crypto`,
`etf-liquidity` (`ETF_MONETARY`) and `crowdfunding-real-estate`.
