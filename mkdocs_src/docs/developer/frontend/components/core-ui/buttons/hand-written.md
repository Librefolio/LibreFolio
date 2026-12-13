# 🛠️ Not Buttons and Hand-Written Controls

Which role a choice takes, how a hand-written control gets the look and the behaviour, and two pitfalls of `Button`.

## 🚫 Things that are not buttons {: #not-buttons }

A choice among values is not an action, and it keeps its own role and keyboard. These elements are written as
`<button>` with an explicit role, and the button gate does not count them — provided the role is **written literally
on the element** (`role="option"`). A computed `role={…}`, `role="button"` or a role outside the gate's list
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

### 🪤 A rest `aria-*` wins over Button's own {: #rest-aria }

The rest props are spread **after** Button's own attributes, so an `aria-*` you pass replaces the one `Button`
computes. Never pass one as `undefined`: `aria-expanded={cond ? x : undefined}` wipes the value `expanded` sets. Pass a
defined value.

`ConnectionSecurityIndicator.svelte` needs a disclosure that, collapsed, shows no ▾ beside its icon. It drops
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

### 🧭 Guide anchors on a Button {: #guide-anchors }

A component takes no `use:` action, so `use:guideAnchor` cannot go on a `Button`. There is no `guide` prop either:
`ui/` never imports from `features/onboarding`. Bind the element and register it yourself, on the element that
carries the step's test id ([Anchors and stalls](../../../onboarding/contextual-guides.md#anchors)).

In a runes component (`routes/(app)/fx/+page.svelte`), `register` returns the release, which the `$effect` returns as
its cleanup:

```svelte
let syncAllButton = $state<HTMLElement | undefined>(undefined);
$effect(() => {
    if (syncAllButton) return guideAnchors.register('fx.page.sync', syncAllButton);
});

<Button … bind:element={syncAllButton} data-testid="fx-sync-all-button" />
```

In a legacy component, the Sidebar pattern (`lib/components/layout/Sidebar.svelte`, also
`routes/(app)/brokers/+page.svelte`):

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

!!! warning "`lf-btn` by hand needs `relative`"

    `buttonClasses()` already includes `lf-btn relative`. An element that writes **`lf-btn` by hand** must also carry
    **`relative`**: on a touch screen the 40 px finger target is an absolutely positioned `::after` (`button.css`).
    Without a positioned button it sizes itself on the nearest positioned ancestor, and on a phone it can cover the
    whole dialog and swallow every tap. `ExplainLabel.svelte` is a correct example:
    `class="lf-btn lf-btn-dense relative …"`.

- **No text selection, no callout.** A long press must never select the control's text or open the browser's callout.
  `.lf-btn` stops both (`user-select: none`, `-webkit-touch-callout: none`), and so does `use:pressable` on its own.
- While the action lives, the element carries `data-lf-press`, which `button.css` treats like `.lf-btn`. So a tab, an
  option or a picker's row driven by `pressable` without the recipe (`TabBar`, `SearchSelect`, `FxProviderSelect`,
  `AssetPickerPanel`, `AssetPickerModal`) needs nothing more. It is an attribute, not a class, because Svelte rewrites a
  dynamic `class={…}` whole.
- **Options `Button` does not expose**, for these hand-written controls: `wordVisible` (whether the word is in view;
  absent means never), `off` (off and reachable without a reason), `partTips` (a row whose parts carry their own hover
  tips).
- Also `explainOnly` and `onlongpress` (the explaining text of `ExplainLabel`), and `guide` (a «Guide ↗» link at the
  end of the bubble, with Shift+Enter).
