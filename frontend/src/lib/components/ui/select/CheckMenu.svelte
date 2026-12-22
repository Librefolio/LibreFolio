<!--
  CheckMenu — one filter of a picker, as a compact multi-choice menu. Moved from the Asset Global
  lab (`risk/LabCheckMenu.svelte`), unchanged but for its test ids, which derive from `testId`.

  Filters drawn as a row of chips per criterion, one chip per value, grow with the catalogue. Here
  each criterion is one button; its values open under it, with their icon and how many assets carry
  them. An empty choice means "every value", as `applyFilters` reads it, and the button says how many
  values are on.

  Test ids: `{testId}-button`, `{testId}-panel`, `{testId}-clear`, and one `{testId}-{value}` per
  value, the only ones carrying `aria-selected`. A caller with its own names for the values gives
  `optionTestId`, which then stands for `{testId}` in them.

  The full form (`selectAll`, the Assets list's type filter): «Select all» and «Clear all» on top,
  there whatever is on, and the values in a framed list. With `trigger` the caller draws the button
  that opens the menu (`toggle`, `open`); the default one is `FilterButton`, with `label` and `icon`.

  The value rows are options of a multi-select list (85 BTN: `role="option"` + `aria-selected` in a `listbox` with
  `aria-multiselectable`), drawn as checkbox-like rows: a square, an icon, a count. The clear is the standard `Button`
  (85 BTN-2c), never `pressed`.
-->
<script lang="ts">
    import {Check, ListFilter} from 'lucide-svelte';
    import type {ComponentType, Snippet} from 'svelte';

    import Button from '$lib/components/ui/button/Button.svelte';
    import FilterButton from './FilterButton.svelte';
    import SelectPopover from './SelectPopover.svelte';
    import SourceIcon from '$lib/components/ui/display/SourceIcon.svelte';

    export interface CheckMenuItem {
        value: string;
        label: string;
        /** An image (the asset-type icons) or a glyph (the currency flags). */
        iconUrl?: string;
        glyph?: string;
        count?: number;
    }

    interface Props {
        label: string;
        /** A lucide icon, typed as `TabBar` types its own: lucide-svelte still ships class components. */
        icon?: ComponentType;
        items: CheckMenuItem[];
        selected: readonly string[];
        ontoggle: (value: string) => void;
        onclear: () => void;
        clearLabel: string;
        testId: string;
        /** Open in viewport coordinates, out of any clipping parent: for a menu inside a panel that clips (`overflow-hidden`), where a short list would cut it. */
        floating?: boolean;
        /** The button that opens the menu, in place of the default one. */
        trigger?: Snippet<[{open: boolean; toggle: () => void}]>;
        /** Turns on the full form: «Select all» beside «Clear all» (`clearLabel`) on top, the values framed. */
        selectAll?: {label: string; onclick: () => void};
        /** The prefix of the values' test ids, `testId` unless said. */
        optionTestId?: string;
        /** Classes of the root that holds the button and the panel (`SelectPopover`'s `rootClass`). */
        rootClass?: string;
        /** The panel's width, in pixels: the smallest a floating one takes. */
        width?: number;
    }

    let {label, icon = ListFilter, items, selected, ontoggle, onclear, clearLabel, testId, floating = false, trigger: customTrigger, selectAll, optionTestId = testId, rootClass, width = 240}: Props = $props();

    let active = $derived(selected.length > 0);
</script>

<SelectPopover testId="{testId}-panel" panelClass="w-60" {rootClass} placement={floating ? {position: 'auto', minWidth: width} : undefined}>
    {#snippet trigger({open, toggle})}
        {#if customTrigger}
            {@render customTrigger({open, toggle})}
        {:else}
            <FilterButton {label} {icon} count={selected.length} expanded={open} onclick={toggle} testId="{testId}-button" />
        {/if}
    {/snippet}

    {#snippet children()}
        {#if selectAll}
            <div class="flex gap-2 border-b border-lf-subtle px-2.5 py-2">
                <Button label={selectAll.label} size="xs" class="flex-1" onclick={selectAll.onclick} />
                <Button label={clearLabel} size="xs" class="flex-1" onclick={onclear} data-testid="{testId}-clear" />
            </div>
        {/if}
        <div class={selectAll ? 'mx-2.5 my-2 max-h-52 overflow-y-auto rounded-md border border-lf-subtle' : 'max-h-64 overflow-y-auto p-1'} role="listbox" aria-multiselectable="true" aria-label={label}>
            {#each items as item (item.value)}
                {@const on = selected.includes(item.value)}
                <button
                    type="button"
                    class="flex w-full items-center gap-2 px-2 py-1.5 text-left text-[13px] text-lf-secondary hover:bg-lf-hover {selectAll ? 'cursor-pointer transition-colors' : 'rounded-md'}"
                    role="option"
                    aria-selected={on}
                    onclick={() => ontoggle(item.value)}
                    data-testid="{optionTestId}-{item.value}"
                >
                    <span class="flex h-4 w-4 shrink-0 items-center justify-center rounded-sm border transition-colors {on ? 'border-lf-checked bg-lf-checked text-lf-on-checked' : 'border-lf-input bg-lf-field'}">
                        {#if on}<Check size={12} />{/if}
                    </span>
                    {#if item.iconUrl}
                        <SourceIcon src={item.iconUrl} class="h-4 w-4 shrink-0 object-contain" />
                    {:else if item.glyph}
                        <span class="w-4 shrink-0 text-center leading-none" aria-hidden="true">{item.glyph}</span>
                    {/if}
                    <!-- The full form wraps a long name (its list is framed and scrolls); the short one keeps one line per value. -->
                    <span class={selectAll ? 'flex-1' : 'min-w-0 flex-1 truncate'}>{item.label}</span>
                    {#if item.count !== undefined}
                        <span class="font-mono text-[10px] tabular-nums text-lf-muted">{item.count}</span>
                    {/if}
                </button>
            {/each}
        </div>
        {#if active && !selectAll}
            <!-- At its own width, so it sits left without fighting the recipe's `justify-center`; the wrapper keeps the place. -->
            <div class="border-t border-lf-subtle px-3 py-2">
                <Button label={clearLabel} variant="link" size="sm" dense onclick={onclear} data-testid="{testId}-clear" />
            </div>
        {/if}
    {/snippet}
</SelectPopover>
