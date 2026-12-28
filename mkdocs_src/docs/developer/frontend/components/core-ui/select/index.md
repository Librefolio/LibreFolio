# 🔽 Select & Dropdown Components

The reusable dropdowns and selects live in `lib/components/ui/select/`.

There is **no shared base component**: `SimpleSelect`, `SearchSelect` and `TreeSelect` each own their open/close
state, click-outside dismissal, keyboard navigation and dropdown positioning (`position: fixed`, so no `overflow`
parent clips the dropdown). The shared logic is plain TypeScript:

| File | Holds |
|:--|:--|
| `optionFilter.ts` | Filtering, ranking and keyboard-step helpers: `SearchSelect` uses all of them, `SimpleSelect` the step helpers |
| `types.ts` | `SelectOption` |
| `treeSelect.ts` | The tree shapes of `TreeSelect` |

Every specialized select composes one of the generic ones, except `FxProviderSelect`, a self-contained route picker,
and `AssetPickerPanel`, built on `SelectPopover`.

## 🏗️ Component hierarchy

```mermaid
graph TD
    SS["<b>SimpleSelect</b><br/><small>Fixed option list · Checkmark active<br/>Custom rendering via snippets</small>"]

    SrS["<b>SearchSelect</b><br/><small>+ Substring search, ranked matches<br/>+ Section titles · Inline search · Create footer</small>"]

    TS["<b>TreeSelect</b><br/><small>Two levels · Groups open and close<br/>Search across both levels · Full keyboard model</small>"]

    SrS --> CSS["<b>CurrencySearchSelect</b><br/><small>+ Flag emoji · ISO code + name<br/>📡 <code>/utilities/currencies</code></small>"]

    SrS --> IPS["<b>ImportPluginSelect</b><br/><small>+ Broker icon · Plugin description<br/>📡 <code>/brokers/import/plugins</code></small>"]

    SrS --> BSS["<b>BrokerSearchSelect</b><br/><small>+ BrokerIcon · Role icon<br/>Brokers passed by the caller</small>"]

    SrS --> MORE["<b>More specialized selects</b><br/><small>Asset · Country · Sector · User<br/>(same <code>SearchSelect</code> composition)</small>"]

    TS --> ATS["<b>AssetTypeSelect</b><br/><small>+ Base types at the root · ETF and Crowdfunding families<br/>+ Composite type icons · <code>buildAssetTypeTree()</code></small>"]

    TS --> STS["<b>SignalTreeSelect</b><br/><small>features/signals/ · signals panel picker<br/>Thin adapter · prefix <code>signal-tree</code></small>"]

    FPS["<b>FxProviderSelect</b><br/><small>Self-contained FX route picker<br/>📡 <code>/fx/providers</code></small>"]

    APP["<b>AssetPickerPanel</b><br/><small>Portfolio assets · single or multi choice<br/>On <code>SelectPopover</code> + <code>CheckMenu</code></small>"]

    class SS,SrS,TS lf-main
    style FPS stroke-dasharray: 5 5
    style APP stroke-dasharray: 5 5
```

- **SimpleSelect / SearchSelect / TreeSelect** (thick outline) — generic, self-contained selects with rendering.
- **Specialized selects** — domain data and rendering on top of a generic one; the dashed `FxProviderSelect` and
  `AssetPickerPanel` compose none of them.
- **SignalTreeSelect** — lives in `features/signals/components/`, a thin adapter over `TreeSelect`.

## 🗺️ Pages of this section

| Page | What it covers |
|:--|:--|
| 🔎 [SimpleSelect and SearchSelect](search-select.md) | The two flat selects, and how a query ranks the matches |
| 🌳 [TreeSelect and AssetTypeSelect](tree-select.md) | The two-level select, the signals picker, the asset type field and its composite icons |
| 💰 [Domain selects](domain-selects.md) | Currency, country, FX route, import plugin and broker pickers |
| 🧺 [AssetPickerPanel](asset-picker-panel.md) | The picker of portfolio assets, single or multi choice |
