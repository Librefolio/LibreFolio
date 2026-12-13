# 🎨 Look and Content

The colour roles each option draws are in the skill `design-system`, «13. Buttons»; this page says when to use each.

## 🎨 Look {: #look }

### 🖌️ `variant` {: #variant }

| `variant` | For |
|-----------|-----|
| `primary` | The one main action of a dialog or a page |
| `secondary` (default) | Every other action with a word |
| `ghost`, `ghost-strong` | A light action, an icon in a row; `ghost-strong` reads as text (the header's controls) |
| `danger` | A destructive action in a light place: a delete icon, «Reset all» |
| `danger-solid`, `warning` | The confirmation of a destructive change (`ConfirmModal` with `danger`), of a warning («Discard and close») |
| `ai` | An action of the AI accent: AI Export's «Prepare», «Copy anyway», «Copy the ready text» |
| `link`, `link-muted` | A link written as a button; the guide's icon (`DocsLink`, muted at rest, the link's colour on hover) |
| `chip` | A control inside a banner; needs a `tone` (it throws without one) |
| `bar-ghost`, `bar-solid`, `bar-link` | Only on the green sidebar, with the bar's own focus colour |

### 📏 `size`, `tone`, `tint` {: #size-tone-tint }

- **`size`**: `xs`, `sm`, `md` (default), `lg`. It sets padding, gap, text size and the icon (`ICON_PX`: 12, 14, 16,
  18 px). `lg` with a word is full width (`w-full`): the submit of an auth card.
- **`tone`** (`success`, `warning`, `danger`, `info`) is a state's colour: a `ghost` in that colour, the `chip` of a
  banner (mandatory there), the fill of a `pressed` toggle or a pressed `segment`. The colours come from
  `BUTTON_TONES` and `STATUS_TONES.bannerChip` in `lib/theme/toneClasses.ts`.
- **`tone="ai"`** is for a `segment` only: pressed, it stands on the card in the AI accent, for the choices of the AI
  Export panel (category, detail level, period). Anywhere else it throws.
- **`tint`** is what the button stands on: a state's fill (the ✕ of a toast or a banner takes the fill's text, the
  hover a step down) or `current`, a fill of another colour whose text it inherits. A `tint` replaces the variant's
  colours. From `lib/components/ui/feedback/ToastContainer.svelte`:

    ```svelte
    <CloseButton size="xs" tint={variantTints[toast.variant]} onclick={() => toasts.dismiss(toast.id)} data-testid="toast-dismiss" />
    ```

### 🔲 Shapes {: #shapes }

Shapes change the box, never the colour.

| Option | Effect | Example |
|--------|--------|---------|
| `compact` | One step less vertical padding (`sm` → `py-1`, `md` → `py-1.5`) | Period presets, `LineShapePicker` |
| `dense` | A 24 px finger target instead of 40 (inside a field, beside a neighbour) | The arrows of `OrderableList`, the ✕ of `SingleDatePicker` |
| `inline` | In a line of text: a hair of padding, the line's text size; `size` picks only the icon | `DocsLink` |
| `pill` | Fully rounded | The presets of `L4Shock` |
| `segment` | A filled toggle without a border, so the width never moves when pressed; inside a `ButtonGroup` every button is one | `CompactDurationBadge` |
| `outline` | A `pressed` toggle drawn by its edge: the legend of a chart, each button one of its lines with the line's colour as its swatch. Never with `segment` or `tone` (it throws) | The legend of `PositionsReturnChart` |
| `dashed` | A dashed edge: the row that **adds** something or shows more, never «off»; on `secondary` and `chip` only | «Add currency» in `BrokerForm` |
| `truncate` | The word may cut; the name shows while it is cut | The asset chips of `DataQualityIssueActions` |
| `wrap` | The word may break on lines (a narrow section head); never with `truncate` (it throws at mount) | `DistributionEditor`'s import |
| `spread` | As wide as its row: content from the left, the word takes the free space, the ▾ or a badge at the right edge | See below |

A filter with a swatch outside a chart's legend stays a `pressed` toggle, not an `outline`.

**`spread`** is for a button that spans its row and carries a ▾ (`expanded`, `menu`) or a badge, which must sit at
the right edge. The width is the caller's (`class="w-full"`). The phone's «Category» trigger of a settings page
(`lib/features/settings/SettingsCategoryNav.svelte`):

```svelte
<Button label={triggerLabel} icon={triggerIcon ?? undefined} spread class="w-full" expanded={showDropdown} onclick={() => (showDropdown = !showDropdown)} data-testid="{testIdPrefix}-mobile-category-trigger" />
```

A disclosure head works the same way: the version chapters of `ChangelogModal.svelte`, the chain groups of
`FxProviderSelect.svelte`, the header of `DataQualityBanner.svelte` (`spread wrap`).

### 📐 `class`: size and position only {: #class }

`class` takes size and position (`w-full`, `ml-auto`, `mt-2`, `lg:hidden`), never a colour: the button gate refuses a
colour utility there, because the colour gate cannot see a class passed as a property. A class also never corrects the
base (`relative`, `shrink-0`, `whitespace-nowrap`, the focus): what changes the base is an option (`truncate`,
`segment`, `pill`, `dense`).

Every `data-*` (the `data-testid` first) and every `aria-*` passed to `Button` lands on the `<button>` itself, and so
do `id`, `form` and `tabindex`. `bind:element` gives the element to a parent that anchors a menu, a focus or a guide on
it.

## 🧷 Content slots {: #slots }

- **`leading`** stands before the word instead of the icon, hidden from the reader (`label` names the button). While
  `busy`, the spinner takes its place. It holds a flag (`LanguageSelector.svelte`), a logo (the Sidebar's, `BrokerIcon`
  in `AssetSetRiskPanel.svelte`) or a coloured status dot (`SchedulerLogModal.svelte`).

    ```svelte
    <Button variant="ghost-strong" display="icon" label={$currentLanguageName} expanded={isOpen} aria-haspopup="menu" aria-controls="language-selector-panel" tipPosition="bottom" onclick={() => setOpen(!isOpen)} data-testid="language-selector-button">
        {#snippet leading()}
            <span class="text-xl emoji-flag">{$currentLanguageFlag}</span>
        {/snippet}
    </Button>
    ```

- **A state or a category.** `leading` also holds a status icon in its state colour (`DataQualityBanner.svelte`, `ConnectionSecurityIndicator.svelte`),
  or the colour of a category the button filters: the lot states of `LotGanttChart.svelte`, `leading={openSwatch}` on
  a `pressed` toggle. The data's colour is content, never the button's fill.

- **`children`** is a rich word (HTML, flags) instead of the plain one. The `label` stays the accessible name and is
  always in `aria-label`. While busy with a `busyLabel`, the busy word replaces the children. From
  `lib/components/ui/feedback/DataQualityIssueActions.svelte`:

    ```svelte
    <Button variant="chip" tone={chipTone} size="xs" icon={CtaIcon} label="{ctaLabel(translate, issue.cta_action)}: {formatPairSlugPlain(pair)}" onclick={…} data-testid="data-quality-fx-pair-{pair}">
        <span class="inline-flex items-center gap-0.5">{@html formatPairSlugHtml(pair)}</span>
    </Button>
    ```

- **`badge`** is rendered after the word (a count), before the ▾. With `spread` it sits at the right edge, as in the
  chain groups of `FxProviderSelect.svelte`.

## ✖️ `CloseButton` and `ButtonGroup` {: #close-group }

**`CloseButton`** is the ✕: a `Button` with `display="icon"`, `variant="ghost"` (`bar-ghost` on the sidebar) and
`tipPosition="bottom"`. Its `label` defaults to `common.close`; give a more precise name when there is one («Close
editor»). It takes `variant`, `size`, `tint`, `tipPosition`, `disabled`, `onclick`, `class` and `data-*`.

**`ButtonGroup`** joins `Button`s into segments. Its `label` is mandatory: it is the group's name (`role="group"` with
`aria-label`), what the group chooses («View», «Period»).

- The group draws the outer border, the dividers and the clip. Each `Button` inside reads the context
  (`insideButtonGroup()`) and draws as a joined segment, with no border or radius of its own and the focus inside.
- The members stay **toggles with `aria-pressed`, not radios**. `ViewModeToggle` is a `ButtonGroup` too. From
  `lib/components/charts/LineShapePicker.svelte`:

```svelte
<ButtonGroup label={$t('chartSettings.lineShape')} data-testid={testIdPrefix} data-value={value}>
    {#each LINE_SHAPES as shape (shape)}
        <Button label={$t(LABEL_KEY[shape])} size="sm" compact pressed={value === shape} {disabled} onclick={() => onchange(shape)} data-testid="{testIdPrefix}-{shape}" />
    {/each}
</ButtonGroup>
```
