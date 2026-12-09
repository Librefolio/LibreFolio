# 🧩 Component Modes and Severity

`DataQualityBanner` (`frontend/src/lib/components/ui/feedback/DataQualityBanner.svelte`) draws a list of
`DataQualityIssue` in one of two modes. It decides nothing: the severity, the message and the action come with each
issue.

---

## 📊 `grouped` — the portfolio view

```svelte
<DataQualityBanner issues={dataQualityIssues} mode="grouped" onaction={handleBannerAction} />
```

The Dashboard and the broker page (both `PortfolioView`, through `PortfolioBanners.svelte`) use this mode.

- **One container** (`data-quality-banner`), in the tone of its **worst** issue: `danger` when any issue is an error,
  else `warning`, else `info` (`getGroupedSeverity()`). Each row keeps the tone of its own severity; both carry
  `data-tone`.
- **Sorted by severity**: Error 🔴 → Warning 🟡 → Info 🔵. Rows are keyed by `code` + `group_key`.
- **Header**: counts errors and warnings only, naming just the non-zero counts — `"1 error(s)"`, `"2 warning(s)"` or
  `"1 error(s), 2 warning(s)"` (`dataQuality.headerErrors`, `dataQuality.headerWarnings`). With info issues only it
  reads `"Data quality note"` (`dataQuality.headerInfoOnly`).
- **Collapsed at start** (`let expanded = $state(false)`). The header is the toggle: a `Button` with test id
  `data-quality-toggle`, `aria-expanded` and a chevron.
- **Open**: errors and warnings sit indented under the header (`data-quality-actionable`); info issues follow apart,
  not indented (`data-quality-info`), below a thin rule when errors or warnings precede them.

### 🧭 Layout of a category

Each category puts its action where it says what it fixes. `fixShape()` (`dataQualityCta.ts`) picks the shape and
`DataQualityIssueActions.svelte` draws it (`placement="head"` or `placement="items"`):

| Shape | When | Drawn as |
|-------|------|----------|
| `all` | An action that fixes the whole category (`sync_fx_pair`, `sync_stale_fx`, `sync_asset_prices`), or a per-item action with no items | One button first, at the top; the message and the items it fixes hang below it (the pairs, or the asset names: at most 3, then «+N») |
| `each-asset` | `navigate_asset` with affected assets | One chip per asset under the message (`data-quality-nav-asset-{id}` inside `data-quality-nav-assets-{code}`) |
| `each-pair` | `add_fx_pair` / `navigate_fx` with affected pairs | One chip per pair, with its flags (`data-quality-fx-pair-{pair}`) |
| `none` | No `cta_action` | The message alone |

Chips and buttons are `Button variant="chip"` in the row's tone: they stand on the card (`bg-lf-card`) with an edge in
the state colour and take a soft tint of that state on hover (`STATUS_TONES.bannerChip` in
`frontend/src/lib/theme/toneClasses.ts`).

The lots panel's `LotDataQualityBanner` draws its actions through the same `DataQualityIssueActions`: one drawing, one
set of `data-testid`s.

---

## 📈 `flat` — Asset Detail and FX Detail

```svelte
<DataQualityBanner issues={assetDetailIssues} mode="flat" onaction={handleBannerAction} />
```

- One banner per issue (`data-quality-issue-{code}`), in the tone of its own severity; no grouped container.
- Each banner shows: icon + message + FX pairs with flags + asset context in parentheses (at most 2 names, then «+N»)
  + the CTA button at the end of the line (`data-quality-cta-{code}`).

---

## 🎨 Severity and tone — the rule for any banner {: #banner-severity-rule }

| Tone | Use it for |
|------|------------|
| 🔴 `danger` (red) | A real error: it stops a calculation or makes it wrong. |
| 🟡 `warning` (amber) | Missing or incomplete data that, once supplied, lets the work continue. |
| 🔵 `info` (blue) | A note: something the app noticed, nothing to fix. |
| 🟢 `success` (green) | A success. |

The severity is decided **condition by condition, where the issue is raised** (the backend's `severity`). The component
only maps it to a tone through `DATA_QUALITY_TONE` (`toneClasses.ts`: `error` → `danger`, `warning` → `warning`,
`info` → `info`) and never decides it.

!!! example "One code, two severities"

    The risk lab's `MISSING_PRICE` (`backend/app/services/risk/data_quality.py`) is a **warning**: the analysis runs on
    the other assets, and a partial result is still worth reading. The portfolio's `MISSING_PRICE`, whose asset leaves
    the NAV, is an **error**.

---

## 🔗 Related

- 🖱️ **[CTA System](cta.md)** — what each action does once clicked
- 🏷️ **[Issue Codes](issue-codes.md)** — every code, its severity and its action
