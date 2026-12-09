# 🔘 Buttons

Every button in the app is the standard `Button` (project 85), in `lib/components/ui/button/`. The family holds:

| Piece | File | What it is |
|-------|------|------------|
| `Button` | `Button.svelte` | The component: look, behaviour and ARIA wired together. Its header comment is the contract |
| `CloseButton` | `CloseButton.svelte` | The ✕ of a dialog, a panel or a banner |
| `ButtonGroup` | `ButtonGroup.svelte` + `buttonGroup.ts` | Buttons joined into segments: view toggles, period presets |
| `buttonClasses()` | `buttonClasses.ts` | The look alone: one string of classes, colour roles only |
| `use:pressable` | `pressable.svelte.ts` | The behaviour alone: tap, long press, name, reason |
| `button.css` | `button.css` | What utility classes cannot say: the finger target, no callout, the long-press outline, the spinner |

Everything is exported from `$lib/components/ui/button` (`index.ts`), including the timing constants
`LONG_PRESS_MS`, `MOVE_TOLERANCE_PX`, `HOVER_DELAY_MS` and `LONG_PRESS_CLICK_WINDOW_MS`.

This page is the long version, with examples, for a contributor. The short rules live in
`.github/instructions/frontend.instructions.md` («Buttons» and «Help beside a text (R1–R5)»); the variants and the
colour roles each one draws live in the skill `.claude/skills/design-system/SKILL.md` («13. Buttons»). When this page
and the code disagree, the code wins: the header comment of `Button.svelte` and the tests in `Button.test.ts`.

A debug build also serves a bench with every case, to try with a finger on a real phone: `/button-lab`
(`lib/dev/button-lab/ButtonLab.svelte`). A release build answers 404 there.

## 👆 The behaviour every button shares {: #behaviour }

A button does one thing when pressed, and tells its name when asked. The two never mix.

| Who | Gesture | Effect |
|-----|---------|--------|
| Finger, pen | Tap (released before 500 ms) | The action, on release (the browser's `click`) |
| | Long press (500 ms, moving less than 10 px) | The name, **no action**: the click that follows is dropped |
| | Moves more than 10 px | Nothing: it is a scroll |
| Mouse | Rests 500 ms | The name |
| | Click | The action; the name closes and stays closed until the pointer leaves and comes back |
| Keyboard | Focus brought by Tab | The name, at once (a focus given back by a closing dialog shows nothing) |
| | Enter, Space | The action |
| | Esc | Closes the name |

Touch is told by the event's `pointerType`, not by a media query: Playwright's `click()` stays a mouse click in the
`mobile` project, and a tablet with a mouse behaves as a computer. A plain `click` with no pointer sequence before it
(a test's `fireEvent.click`, a screen reader, `element.click()`) acts.

The press of a finger, with the timings of `pressable.svelte.ts`:

```mermaid
flowchart LR
    D["Finger or pen down"] --> G["Outline grows<br/>(lf-pressing)"]
    G -->|"moves more than 10 px"| S["Nothing: a scroll"]
    G -->|"released before 500 ms"| A["click → the action"]
    G -->|"500 ms reached"| N["The name shows<br/>(or the help, the reason)"]
    N --> X["A click within 400 ms<br/>is dropped"]
```

While the finger rests, the focus outline grows over the 500 ms (`.lf-pressing` in `button.css`; a fixed outline under
`prefers-reduced-motion`). A busy button starts no press at all.

### 👁️ The name shows only when the word is out of view {: #when-the-name-shows }

The bubble never repeats what is already written on the button:

- **The word is out of view** (an icon-only button, a word hidden by `display="auto"`, a `shortLabel` standing for a
  longer name, a `truncate` word that is cut right now): the bubble opens with the name in bold, then the help or the
  reason under it.
- **The word is in view**: the bubble is the help or the reason alone, without a title. With neither, there is no
  bubble — and a long press still does not act.

The check runs at the moment the bubble would open (`wordVisible()` in `Button.svelte`), so a word that a container
query hides is read as hidden. Only one bubble is open in the whole app at a time.

## 🏷️ `label` and `display` {: #label-display }

`label` is mandatory and comes from an i18n key. It is three things at once: the accessible name for everyone
(`aria-label` whenever the word in view is not it), the bubble's bold line, and what a long press shows.

`display` says what is drawn:

| `display` | Drawn | Default when |
|-----------|-------|--------------|
| `text` | The word | No `icon` and no `leading` |
| `icon-text` | Icon and word | An `icon` or a `leading` is given |
| `icon` | The icon alone (square shape) | — |
| `auto` | Icon and word; the word hides by a rule the place already has | — |

`auto` measures nothing and picks no width of its own. It carries one of two rules:

- **`hideWord`** — the parent decided. The page toolbars pass `hideWord={!showActionLabels}` from
  `createResponsiveLayout` (see [Toolbar & Responsive Layout](toolbar.md)):

    ```svelte
    <Button label={$_('common.edit')} icon={Pencil} display="auto" hideWord={!showActionLabels} size="sm" onclick={() => (editModalOpen = true)} data-testid="broker-edit-button" />
    ```

    (`routes/(app)/brokers/[id]/+page.svelte`). The Sidebar's «Log out» uses the same prop with `hideWord={collapsed}`.

- **`hideWordBelow`** — a threshold, the class the button was written with before: a viewport breakpoint (`sm`, `md`,
  `lg`, `xl`: the word hides below it) or a container size (`@xs` … `@4xl`: while the nearest `@container` ancestor is
  narrower). `WORD_HIDDEN_BELOW` maps each value to its Tailwind class (`sm` → `max-sm:hidden`):

    ```svelte
    <Button label={$_('brokers.addBroker')} icon={Plus} display="auto" hideWordBelow="sm" variant="primary" bind:element={addBrokerButton} onclick={openCreateModal} data-testid="add-broker-button" />
    ```

    (`routes/(app)/brokers/+page.svelte`). With neither prop, the word of `auto` always shows.

**`shortLabel`** is a shorter word drawn beside the icon while the full `label` stays the name; the bubble then shows
the full name. The chart toolbar uses it for its type and view toggles:

```svelte
<Button label={$t('chart.typeLine')} shortLabel={$t('chart.typeLineShort')} pressed={chartType === 'line'} onclick={() => onChartTypeChange?.('line')} data-testid="chart-type-line" />
```

(`lib/components/charts/ChartToolbar.svelte`).

## 🧩 The kinds {: #kinds }

A kind changes the button's role and ARIA, not its look.

### 🔀 `pressed` — a toggle

`pressed` (a boolean) gives `aria-pressed="true"` or `"false"` and draws the selected control when true, whatever the
`variant`. Absent, there is no `aria-pressed`. From `lib/features/brokers/lots/LotsAnalysisPanel.svelte`:

```svelte
<Button label={method} help={$_(method === 'FIFO' ? 'brokers.lots.methodFifoHint' : 'brokers.lots.methodLifoHint')} size="sm" compact pressed={activeMethod === method} onclick={() => (activeMethod = method)} data-testid="lots-method-{method}" />
```

### 📋 `menu` — a menu button

`menu` is a snippet: the button gets `aria-haspopup="menu"`, `aria-expanded`, the ▾, and renders the snippet right
after itself while `open` is true. A click toggles `open`, so bind it:

```svelte
<Button label={…} bind:open={moreOpen}>
    {#snippet menu({close, anchor})}
        <!-- the menu, anchored on `anchor`; `close()` closes it -->
    {/snippet}
</Button>
```

This shape is the contract of `Button.svelte` and is covered by `Button.test.ts`; at the time of writing no production
component uses it. The app's own header menus (`HelpMenu.svelte`, `LanguageSelector.svelte`) are disclosures instead:
`expanded={isOpen}` plus `aria-haspopup="menu"` and `aria-controls` passed through the rest props, with the panel
rendered by the component.

### 🔽 `expanded` — a disclosure

`expanded` gives `aria-expanded` and a ▾ that turns while open. It never goes with `menu`, which has its own: the
component throws at mount if both are given. From `lib/components/ui/input/TagInput.svelte`:

```svelte
<Button variant="ghost" size="xs" dense display="icon" label={$t('common.showSuggestions')} expanded={dropdownOpen} onclick={toggleDropdown} data-testid="tag-input-toggle" />
```

### 🔗 `href` — a link that looks like a button

With `href`, `Button` renders an `<a>` with the same classes and the same `pressable` behaviour; `target` and `rel` pass
through. From
`lib/features/portfolio-view/PortfolioTransactionsBar.svelte` (the broker page passes it `transactionsUrl`):

```svelte
<Button size="sm" display="auto" hideWordBelow="sm" icon={ArrowRightLeft} label={$_('brokers.viewInTransactions')} help={$_('brokers.viewInTransactionsHint')} href={transactionsUrl} data-testid={`${testIdPrefix}-view-in-transactions`} />
```

The `<a>` branch carries only `aria-label`, `aria-disabled` (with `reason`, a reachable icon, or `busy`) and
`data-disabled-reason`: it has no `aria-busy`, `aria-pressed` or `aria-expanded`, and renders no `menu`. Keep `href`
for plain navigation, and never rely on `disabled` alone on a link with a word: an `<a>` has no native `disabled`, so
it stays live. A link that needs an attribute `Button` does not pass (`download`) is written by hand — see
[Hand-written elements](#hand-written).

### 💡 `help` and `math` — an explanation under the name

`help` is a plain-text explanation shown in the bubble under the name (or alone, when the word is in view), and it is
the element's description for a screen reader (`aria-describedby`); the name stays the name. From
`lib/components/ui/modals/SyncResultRow.svelte`:

```svelte
<Button variant="ghost" tone={result.status === 'failed' ? 'danger' : 'warning'} size="xs" dense icon={RotateCw} display="icon" label={$t('common.retry')} help={statusTooltip} tipPosition="top" onclick={() => onRetry(result.id)} data-testid="sync-retry-row" />
```

`math` renders the bubble's inline `$…$` with KaTeX. `DocsLink` passes it with no `help`, because its name is a
signal's description sentence, which may hold a formula (`lib/components/ui/DocsLink.svelte`). A help with `math` is
read to a screen reader as its MathML, never as the TeX source.

`tipPosition` (`top`, `bottom`, `left`, `right`) chooses the side for the mouse and the keyboard; a finger always opens
the bubble above, below only when there is no room.

A text that only explains, with no action, is not a `Button`: it is an `ExplainLabel` (rule R1) — see
[ExplainLabel](feedback.md#explainlabel).

## ⛔ Off and busy {: #off-busy }

There are three ways to be off, and they differ in whether the button stays reachable:

| Props | DOM | Reachable | What a tap, click or Tab focus shows |
|-------|-----|-----------|--------------------------------------|
| `disabled` alone, word shown (`display` `text` or `icon-text`) | native `disabled` | No | Nothing |
| `disabled` alone, `display="icon"` or `display="auto"` | `aria-disabled="true"` | Yes | The name (nothing for an `auto` whose word is in view; the click is still stopped) |
| `reason` (with `reasonCode`) | `aria-disabled="true"`, `data-disabled-reason` | Yes | The reason |
| `busy` (with `busyLabel`) | `aria-busy="true"`, `aria-disabled="true"` | Yes | The spinner; Tab still shows the name as for any button |

- **An icon stays reachable** because its name must reach the finger even while it is off. The explicit `display` decides,
  never the measured width, so the tests stay deterministic: an `icon-text` button with `disabled` is natively disabled.
- **`reason`** is the sentence, from an i18n key; **`reasonCode`** a stable code published as `data-disabled-reason`,
  which the tests read instead of the text. From `lib/components/ui/media/ImageEditModal.svelte`:

    ```svelte
    <Button label={$_('uploads.qualityDown')} icon={Minus} display="icon" size="sm" reason={notReadyReason} reasonCode="edit-not-ready" onclick={decrementQuality} data-testid="image-edit-quality-down" />
    ```

- **`busy`** never sets native `disabled`, so the focus stays where it is. The icon (or the `leading`) becomes the
  spinner without changing the width, and `busyLabel` replaces the word meanwhile («Saving…»). From
  `lib/features/auth/RegisterCard.svelte`:

    ```svelte
    <Button label={$_('auth.register')} variant="primary" size="lg" type="submit" busy={loading} busyLabel={$_('common.loading')} class="mt-2" data-testid="register-submit" />
    ```

In every reachable case the click is stopped in the capture phase (`preventDefault` and `stopImmediatePropagation`),
before any handler of the element. So a `type="submit"` button that is off or busy does not send its form — neither
by a click nor by the Enter of a field, whose implicit submission clicks the default button. `Button.test.ts` checks
both.

The base classes draw every off state the same way for every variant: `opacity-50` and the not-allowed cursor
(the base also carries `aria-busy:cursor-progress`), and the hover colours only on a live button (`not-disabled:not-aria-disabled:hover:`).
Never add a grey of your own.

## 🎨 Look {: #look }

### 🖌️ `variant`

| `variant` | When |
|-----------|------|
| `primary` | The one main action of a dialog or a page |
| `secondary` (default) | Every other action with a word |
| `ghost` | A light action, an icon in a row; a muted one |
| `ghost-strong` | A light action that reads as text (the header's controls) |
| `danger` | A destructive action in a light place: a delete icon, «Reset all» |
| `danger-solid` | The confirmation of a destructive change (`ConfirmModal` with `danger`) |
| `warning` | The confirmation of a warning («Discard and close») |
| `ai` | An action of the AI accent: AI Export's «Prepare», «Copy anyway», «Copy the ready text». A choice inside the AI panel is a `segment` with `tone="ai"` |
| `link`, `link-muted` | A link written as a button; the guide's icon (`DocsLink`, muted at rest, the link's colour on hover) |
| `chip` | A control inside a banner; needs a `tone` (it throws without one) |
| `bar-ghost`, `bar-solid`, `bar-link` | Only on the green sidebar, with the bar's own focus colour |

The colour roles each variant draws are listed in the skill `design-system`, «13. Buttons».

### 📏 `size`, `tone`, `tint`

- **`size`**: `xs`, `sm`, `md` (default), `lg`. It sets padding, gap, text size and the icon (`ICON_PX`: 12, 14, 16,
  18 px). `lg` with a word is full width (`w-full`): the submit of an auth card.
- **`tone`** (`success`, `warning`, `danger`, `info`) is a state's colour: a `ghost` in that colour, the `chip` of a
  banner (mandatory there), the fill of a `pressed` toggle or a pressed `segment`. The colours come from
  `BUTTON_TONES` and `STATUS_TONES.bannerChip` in `lib/theme/toneClasses.ts`. `tone="ai"` is for a `segment` only: pressed,
  it stands on the card in the AI accent, the choices of the AI Export panel (category, detail level, period); anywhere
  else it throws.
- **`tint`** is what the button stands on: a state's fill (the ✕ of a toast or a banner takes the fill's text, the hover
  a step down) or `current`, a fill of another colour whose text it inherits. A `tint` replaces the variant's colours.

```svelte
<CloseButton size="xs" tint={variantTints[toast.variant]} onclick={() => toasts.dismiss(toast.id)} data-testid="toast-dismiss" />
```

(`lib/components/ui/feedback/ToastContainer.svelte`).

### 🔲 Shapes {: #shapes }

Shapes change the box, never the colour.

| Option | Effect | Example |
|--------|--------|---------|
| `compact` | One step less vertical padding (`sm` → `py-1`, `md` → `py-1.5`) | Period presets, `LineShapePicker` |
| `dense` | A 24 px finger target instead of 40 (inside a field, beside a neighbour) | The arrows of `OrderableList`, the ✕ of `SingleDatePicker` |
| `inline` | In a line of text: a hair of padding, the line's text size; `size` picks only the icon | `DocsLink` |
| `pill` | Fully rounded | The presets of `L4Shock` |
| `segment` | A filled toggle without a border, so the width never moves when pressed; inside a `ButtonGroup` every button is one | `CompactDurationBadge` |
| `outline` | A `pressed` toggle drawn by its edge: on the card with the field's edge, off the panel with the subtle edge. For the legend of a chart, each button one of its lines with the line's colour as its swatch; a filter with a swatch elsewhere stays a `pressed` toggle. Never with `segment` or `tone` (it throws) | The legend of `PositionsReturnChart` |
| `dashed` | A dashed edge: the row that **adds** something or shows more; on `secondary` and `chip` only | «Add currency» in `BrokerForm` |
| `truncate` | The word may cut; the name shows while it is cut | The asset chips of `DataQualityIssueActions` |
| `wrap` | The word may break on lines (a narrow section head) | `DistributionEditor`'s import |
| `spread` | As wide as its row: content from the left, the word takes the free space, the ▾ or a badge at the right edge | See below |

`dashed` means «add», never «off». `truncate` and `wrap` never go together: the component throws at mount.

**`spread`** is for a button that spans its row and carries a ▾ (`expanded`, `menu`) or a badge, which must sit at the
right edge. The width is the caller's (`class="w-full"`). The phone's «Category» trigger of a settings page
(`lib/features/settings/SettingsCategoryNav.svelte`):

```svelte
<Button label={triggerLabel} icon={triggerIcon ?? undefined} spread class="w-full" expanded={showDropdown} onclick={() => (showDropdown = !showDropdown)} data-testid="{testIdPrefix}-mobile-category-trigger" />
```

A disclosure head works the same way: the version chapters of `ChangelogModal.svelte`, the chain groups of
`FxProviderSelect.svelte`, the header of `DataQualityBanner.svelte` (`spread wrap`).

### 📐 `class`: size and position only {: #class }

`class` takes size and position (`w-full`, `ml-auto`, `mt-2`, `lg:hidden`), never a colour: the button gate refuses a
colour utility there, because the colour gate cannot see a class passed as a property. A class also never corrects the
base (`relative`, `shrink-0`, `whitespace-nowrap`, the focus): what changes the base is an option (`truncate`, `segment`,
`pill`, `dense`).

Every `data-*` (the `data-testid` first) and every `aria-*` passed to `Button` lands on the `<button>` itself, and so do
`id`, `form` and `tabindex`. `bind:element` gives the element to a parent that anchors a menu, a focus or a guide on it.

## 🧷 Content slots {: #slots }

- **`leading`** stands before the word instead of the icon, hidden from the reader (`label` names the button): a flag
  (`LanguageSelector.svelte`), a logo (the Sidebar's, `BrokerIcon` in `AssetSetRiskPanel.svelte`), a coloured status dot
  (`SchedulerLogModal.svelte`), a status icon in its state colour (`DataQualityBanner.svelte`,
  `ConnectionSecurityIndicator.svelte`), the colour of a category the button filters (the lot states of
  `LotGanttChart.svelte`, `leading={openSwatch}` on a `pressed` toggle: the data's colour is content, never the button's
  fill). While `busy`, the spinner takes its place.

    ```svelte
    <Button variant="ghost-strong" display="icon" label={$currentLanguageName} expanded={isOpen} aria-haspopup="menu" aria-controls="language-selector-panel" tipPosition="bottom" onclick={() => setOpen(!isOpen)} data-testid="language-selector-button">
        {#snippet leading()}
            <span class="text-xl emoji-flag">{$currentLanguageFlag}</span>
        {/snippet}
    </Button>
    ```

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
`tipPosition="bottom"`. Its `label` defaults to `common.close`; give a more precise name when there is one
(«Close editor»). It takes `size`, `tint`, `disabled`, `onclick`, `class` and `data-*`.

**`ButtonGroup`** joins `Button`s into segments. Its `label` is mandatory: it is the group's name (`role="group"` with
`aria-label`), what the group chooses («View», «Period»). The group draws the outer border, the dividers and the clip;
each `Button` inside reads the context (`insideButtonGroup()`) and draws as a joined segment, with no border or radius
of its own and the focus inside. The members stay **toggles with `aria-pressed`, not radios**. From
`lib/components/charts/LineShapePicker.svelte`:

```svelte
<ButtonGroup label={$t('chartSettings.lineShape')} data-testid={testIdPrefix} data-value={value}>
    {#each LINE_SHAPES as shape (shape)}
        <Button label={$t(LABEL_KEY[shape])} size="sm" compact pressed={value === shape} {disabled} onclick={() => onchange(shape)} data-testid="{testIdPrefix}-{shape}" />
    {/each}
</ButtonGroup>
```

`ViewModeToggle` is a `ButtonGroup` too.

## 🚫 Things that are not buttons {: #not-buttons }

A choice among values is not an action, and it keeps its own role and keyboard. These elements are written as
`<button>` with an explicit role, and the button gate does not count them — provided the role is **written literally on
the element** (`role="option"`). A computed `role={…}`, `role="button"` or a role outside the gate's list
(`OTHER_ROLES`: `option`, `tab`, `menuitem`, `menuitemcheckbox`, `menuitemradio`, `treeitem`, `radio`, `checkbox`,
`switch`, `combobox`) still counts.

| What | Markup | Where |
|------|--------|-------|
| A choice in a list | `role="option"` with `aria-selected`, in a `role="listbox"`; `aria-multiselectable="true"` for ticks | `CheckMenu`, `SearchSelect`, the timezone list of `SchedulerConfigModal`, `CorrelationPairsList`, the phone dropdown of `SettingsCategoryNav` |
| A category or view switcher | `role="tab"` with `aria-selected`, in a `role="tablist"` | The sidebar of `SettingsCategoryNav` (vertical), «Existing» / «URL» of `AssetPickerModal` |
| A set of exclusive values | `role="radio"` with `aria-checked`, in a named `role="radiogroup"` | The marker and line type of `SignalStyleEditor` |
| An on/off | `role="switch"` | The `Switch` component |

From `lib/components/ui/select/CheckMenu.svelte`:

```svelte
<div class="max-h-64 overflow-y-auto p-1" role="listbox" aria-multiselectable="true" aria-label={label}>
    <button type="button" class="…" role="option" aria-selected={on} onclick={() => ontoggle(item.value)} data-testid="{testId}-{item.value}">
```

An option or a tab can still use `use:pressable` to show a name or a reason (`AssetPickerModal`'s tabs do).

## ⚠️ Patterns and pitfalls {: #pitfalls }

### 🪤 A rest `aria-*` wins over Button's own

The rest props are spread **after** Button's own attributes, so an `aria-*` you pass replaces the one `Button` computes.
Never pass one as `undefined`: `aria-expanded={cond ? x : undefined}` wipes the value `expanded` sets. Pass a defined
value. `ConnectionSecurityIndicator.svelte` needs a disclosure that, collapsed, shows no ▾ beside its icon; it drops
`expanded` there and always passes `aria-expanded` itself:

```svelte
<Button
    bind:element={toggleEl}
    label={toggleName ?? label}
    variant="bar-ghost"
    size="sm"
    spread={!collapsed}
    class="w-full"
    display={collapsed ? 'icon' : 'icon-text'}
    expanded={collapsed ? undefined : detailsOpen}
    aria-expanded={detailsOpen ? 'true' : 'false'}
    aria-controls={collapsed ? undefined : 'connection-security-details'}
    onclick={toggle}
    data-testid="connection-security-toggle"
>
```

### 🧭 Guide anchors on a Button

A component takes no `use:` action, so `use:guideAnchor` cannot go on a `Button`. There is no `guide` prop either:
`ui/` never imports from `features/onboarding`. Bind the element and register it yourself, on the element that carries
the step's test id ([Anchors and stalls](../../onboarding/contextual-guides.md#anchors)).

In a runes component (`routes/(app)/fx/+page.svelte`):

```svelte
let syncAllButton = $state<HTMLElement | undefined>(undefined);
$effect(() => {
    if (syncAllButton) return guideAnchors.register('fx.page.sync', syncAllButton);
});

<Button … bind:element={syncAllButton} data-testid="fx-sync-all-button" />
```

`register` returns the release, which the `$effect` returns as its cleanup. In a legacy component, the Sidebar pattern
(`lib/components/layout/Sidebar.svelte`, also `routes/(app)/brokers/+page.svelte`):

```svelte
let collapseToggle: HTMLElement | undefined;
let releaseToggleAnchor: (() => void) | null = null;

function anchorCollapseToggle(element: HTMLElement | undefined) {
    releaseToggleAnchor?.();
    releaseToggleAnchor = element ? guideAnchors.register('nav.toggle.desktop', element) : null;
}

$: anchorCollapseToggle(collapseToggle);
onDestroy(() => releaseToggleAnchor?.());
```

### 🛠️ Hand-written elements: `buttonClasses()` + `use:pressable` {: #hand-written }

Where `Button` cannot reach — an `<a download>`, a button built as HTML in a table cell, the hidden copies a picker
measures — take the look from `buttonClasses({…})` and the behaviour from `use:pressable={{label, …}}`. From
`lib/features/files/FileGrid.svelte`:

```svelte
<a href={`${file.url}?download=true`} download={file.original_name} class={buttonClasses({size: 'sm', shape: 'icon'})} aria-label={$t('uploads.download')} use:pressable={{label: $t('uploads.download')}} onclick={(e) => e.stopPropagation()}>
    <Download size={14} />
</a>
```

`buttonClasses()` already includes `lf-btn relative`. An element that writes **`lf-btn` by hand** must also carry
**`relative`**: on a touch screen the 40 px finger target is an absolutely positioned `::after` (`button.css`), and
without a positioned button it sizes itself on the nearest positioned ancestor — on a phone it can cover the whole
dialog and swallow every tap. `ExplainLabel.svelte` is a correct example: `class="lf-btn lf-btn-dense relative …"`.

A long press must never select the control's text or open the browser's callout. `.lf-btn` stops both
(`user-select: none`, `-webkit-touch-callout: none`), and so does `use:pressable` on its own: while the action lives the
element carries `data-lf-press`, which `button.css` treats like `.lf-btn`. So a tab, an option or a picker's row driven
by `pressable` without the recipe (`TabBar`, `SearchSelect`, `FxProviderSelect`, `AssetPickerPanel`, `AssetPickerModal`)
needs nothing more. It is an attribute, not a class, because Svelte rewrites a dynamic `class={…}` whole.

`pressable` has a few options `Button` does not expose, for these hand-written controls: `wordVisible` (whether the
word is in view; absent means never), `off` (off and reachable without a reason), `partTips` (a row whose parts carry
their own hover tips), `explainOnly` and `onlongpress` (the explaining text of `ExplainLabel`), `guide` (a «Guide ↗»
link at the end of the bubble, with Shift+Enter).

### 🧪 Tests {: #tests }

- **Assert the accessible name from the i18n key**, never a `title`: a standard button has none, its name is
  `aria-label` or the word. `ToastContainer.test.ts` runs a marker locale, so the name proves it came from the key:

    ```ts
    const dismiss = within(screen.getByTestId(`toast-${variant}`)).getByTestId('toast-dismiss');
    expect(dismiss).toHaveAccessibleName(marked('common.close'));
    ```

- **Assert why it is off with attributes**, never with the reason's text: `aria-busy`, `aria-disabled` and
  `data-disabled-reason` (`ImageEditModal.test.ts` checks `data-disabled-reason="edit-not-ready"` and that the control
  keeps `tabIndex` 0).
- **`toBeDisabled` from `$test/component` counts `aria-disabled="true"`** (`src/__tests__/component.ts`), as
  Playwright's does. jest-dom reads only the native attribute: without the override, `toBeEnabled()` would pass in silence
  on a reason-off or busy button the user cannot use. Only the element's own attribute counts, not an ancestor's.
- In jsdom, `fireEvent.click` with no pointer sequence acts. jsdom has no `PointerEvent`: `Button.test.ts` builds a
  `MouseEvent` named `pointerdown` with a `pointerType` property, and advances fake timers by `LONG_PRESS_MS`.

## 🚦 The gate {: #gate }

The app is moving, area by area, from hand-written `<button>` elements to `Button`. `src/button.gate.test.ts` holds
the move to a **ratchet**: `frontend/scripts/button/button-ratchet.mjs` counts the hand-written buttons left in every
production source of `frontend/src` and compares each file with its line in `src/button.baseline.tsv`.

What counts:

- in a `.svelte` file, its `<button>` elements (read from the Svelte compiler's AST, never inside a comment), plus the
  `<button` written inside the string literals of its `<script>` blocks;
- in a `.ts` / `.js` file, the `<button` inside its string literals;
- not a `<button>` element whose `role` is one literal of `OTHER_ROLES` ([Things that are not buttons](#not-buttons)); a
  `<button role="option">` written as HTML inside a script string still counts.

The rules:

| Rule | Meaning |
|------|---------|
| B1 | A file never rises above its baseline line (absent: 0) plus its `EXCEPTIONS` allowance: a new hand-written button fails |
| B2 | A drop passes and is reported; `--update` tightens the baseline to it and never widens it |
| B3 | A moved or split file is declared: `--move OLD NEW`; `--accept FILE --reason R` takes a file as it is |
| B4 | The `class` of a `<Button>` / `<CloseButton>` carries size and position only, never a colour utility |

The commands, from any directory:

```bash
node frontend/scripts/button/button-ratchet.mjs --report                  # the total, the drops and the verdict
node frontend/scripts/button/button-ratchet.mjs --check                   # the gate's verdict; exit 1 on a violation
node frontend/scripts/button/button-ratchet.mjs --update                  # tighten the baseline to what dropped
node frontend/scripts/button/button-ratchet.mjs --move OLD NEW            # carry OLD's line to NEW (a move or a split)
node frontend/scripts/button/button-ratchet.mjs --accept FILE --reason R  # take FILE as it is
node frontend/scripts/button/button-ratchet.mjs --init                    # write the first baseline
```

`--accept` is used only with the release coordinator's OK; the lane that owns the area brings the count back down.
Read the current totals with `--report`, not from a page.

**Merge conflict on the baseline**: for each file keep the **lower** count, then run the gate on the merged tree.
Never raise a line to make the gate pass.

### 📌 `EXCEPTIONS` {: #exceptions }

The hand-written `<button>` elements that stay for good, each with its count and reason, as written in
`button-ratchet.mjs`. The count is per file: the file's other buttons still move to `Button`.

| File (under `frontend/src/`) | Count | Reason |
|------------------------------|-------|--------|
| `lib/components/ui/button/Button.svelte` | 1 | The standard button itself |
| `lib/components/table/DataTableColumnHeader.svelte` | 1 | The ⓘ of a table header: an information icon, tap = explanation, long press = guide |
| `lib/features/tools/pac-allocator/planner/shared/HelpTip.svelte` | 1 | The planner's ⓘ beside a field's `<label for>` (R3) or a sign without words (R4): no action, tap = explanation |
| `lib/components/ui/feedback/ExplainLabel.svelte` | 1 | A text that explains: no action, tap = explanation, long press = guide (rule R1) |
| `lib/components/ui/date/CalendarMonth.svelte` | 1 | The day of a month: a cell of the calendar, a control of its own; no ARIA grid around it, so no `gridcell` |
| `lib/features/support/SupportActions.svelte` | 1 | The share buttons in the official colours of external brands: no variant draws them; `pressable` gives them the behaviour |
| `lib/features/support/SocialShareModal.svelte` | 1 | «Copy and go» in the official colours of the chosen platform: no variant draws them; `pressable` gives it the behaviour |
| `lib/components/ui/input/Switch.svelte` | 1 | The `semantics="pressed"` lever: a track and a knob, which no variant draws; the `switch` branch is a literal `role="switch"` and is not counted |
| `lib/components/ui/select/FxProviderSelect.svelte` | 2 | The direct and chain route rows: each part carries its own tip (`pressable` `partTips`), which `Button` does not pass |
| `lib/components/ui/select/FilterButton.svelte` | 1 | The soft info fill of «a filter is on»: no variant draws it, and the button opens a popup, so it is never a toggle |
| `lib/features/brokers/lots/LotGanttChart.svelte` | 2 | The invisible hit areas over each segment and marker: transparent overlays kept in step with the canvas, driving the chart's own tooltip; a Button's name would collide with it |
| `lib/features/allocation/AllocationMatrix.svelte` | 1 | The cell of the matrix: its fill is the data (an inline style), which `Button` does not pass; `pressable` gives it the behaviour |
| `lib/features/dashboard/YieldOnCostCell.svelte` | 3 | The Yield on Cost value, its dash and their ⓘ: they only explain, with no action (`Tooltip interactiveChild` + `describedBy`) |
| `lib/features/portfolio-view/BrokerFilterSelect.svelte` | 1 | The trigger of the broker filter: the tint of «a filter is on», which no variant draws (as `FilterButton`) |
| `lib/features/portfolio-view/PortfolioToolbar.svelte` | 1 | «Refresh»: the tone of «updates paused for inactivity», which no variant draws; `pressable` gives it the behaviour |
| `lib/features/tools/pac-allocator/planner/steps/LiquidityStep.svelte` | 3 | The Cash step's three choice cards (icon, title, a line of explanation): no variant draws a card; `pressable` gives them the behaviour |
| `lib/features/tools/pac-allocator/planner/shell/StepNav.svelte` | 1 | A step of the planner's progress list: the current step's fill with `aria-current="step"`, which no variant draws; `pressable` gives it the behaviour |

