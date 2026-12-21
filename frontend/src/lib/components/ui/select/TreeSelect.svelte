<!--
  TreeSelect.svelte — Svelte 5

  Two-level searchable select: groups that open and close, items inside them, a search box that
  crosses both levels, and a full keyboard model (↑ ↓ Home End Enter → ← Escape).

  Born as `charts/SignalTreeSelect.svelte` and generalized here by decision D-K1 (workstream K,
  R15): the mechanics moved verbatim, and the four things that tied it to signals became props
  whose defaults are the signals' own behaviour —

    1. content   → the `item` snippet (and optional `groupLabel`), instead of SignalOptionContent;
    2. test ids  → `testIdPrefix`: rows are `${prefix}-option-{value}` / `${prefix}-group-{key}`;
    3. model     → a group may be `inline`: its items sit at the root, with no group row;
    4. trigger   → `showSelected` + `selectedItem`: a form field shows its value, while the
                   signals picker is an *action* picker that always shows its placeholder.

  `charts/SignalTreeSelect.svelte` is now a thin adapter over this component, and
  `SignalTreeSelect.test.ts` pins that nothing changed for the signals panel and for
  `e2e/gallery.spec.ts`, which relies on the first group opening by itself (`defaultExpanded`).

  The search's clear is the standard `Button` (85 BTN-2c), `{testId}-search-clear`. It sits inside the combobox, so
  the combobox's Enter and Space act only on the combobox itself: an Enter on the clear used to choose the highlighted
  row instead of clearing (B-TS1).
-->
<script generics="T extends TreeSelectItem" lang="ts">
    import type {Snippet} from 'svelte';
    import {ChevronDown, ChevronRight, Search, X} from 'lucide-svelte';

    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type {TreeSelectGroup, TreeSelectItem} from './treeSelect';
    import {isOutsideClick} from '$lib/utils/core/clickOutside';
    import {anchoredPlacement} from '$lib/utils/layout/anchoredPlacement';
    import {followViewport} from '$lib/utils/layout/anchoredPanel';

    type NavigationEntry =
        | {
              kind: 'group';
              id: string;
              group: TreeSelectGroup<T>;
          }
        | {
              kind: 'item';
              id: string;
              item: T;
          };

    interface Props {
        value?: string;
        groups: TreeSelectGroup<T>[];
        placeholder?: string;
        testId?: string;
        flat?: boolean;
        onchange?: (value: string) => void;
        /** Row content. */
        item: Snippet<[T]>;
        /** Group row content (label and subtitle). The chevron and the count badge stay the component's. */
        groupLabel?: Snippet<[TreeSelectGroup<T>]>;
        /** Trigger content for the selected item; used only with `showSelected`. */
        selectedItem?: Snippet<[T]>;
        /** Show the selected item on the closed trigger (a form field) instead of the placeholder (an action picker). */
        showSelected?: boolean;
        /** Row test ids: `${testIdPrefix}-option-{value}` and `${testIdPrefix}-group-{key}`. */
        testIdPrefix?: string;
        searchPlaceholder?: string;
        noMatchesText?: string;
        /** Which group opens by itself: the first one, the one holding the value, or none. */
        defaultExpanded?: 'first' | 'selected' | 'none';
        /** Lower bound of the dropdown width, in px; the dropdown never shrinks below the trigger. */
        minDropdownWidth?: number;
        /** Border of the closed trigger: a border role (`border-lf-input` by default). The trigger draws on the colour roles, so a palette class here would mix them. */
        triggerBorderClass?: string;
    }

    let {
        value = $bindable(''),
        groups,
        placeholder = '',
        testId,
        flat = false,
        onchange,
        item: itemContent,
        groupLabel,
        selectedItem,
        showSelected = false,
        testIdPrefix = 'tree-select',
        searchPlaceholder,
        noMatchesText,
        defaultExpanded = 'first',
        minDropdownWidth = 390,
        triggerBorderClass = 'border-lf-input',
    }: Props = $props();
    let isOpen = $state(false);
    let query = $state('');
    let expanded = $state(new Set<string>());
    let containerRef = $state<HTMLDivElement | null>(null);
    let inputRef = $state<HTMLInputElement | null>(null);
    let triggerRef = $state<HTMLDivElement | null>(null);
    let dropdownRef = $state<HTMLDivElement | null>(null);
    let dropdownStyle = $state('');
    let activeIndex = $state(-1);
    const instanceSuffix = Math.random().toString(36).slice(2, 9);
    let treeId = $derived(`${testIdPrefix}-${instanceSuffix}`);

    // `searchText` is matched as given: callers pass it lower-cased, as the signals panel always has.
    let normalizedQuery = $derived(query.trim().toLocaleLowerCase());
    let visibleGroups = $derived(
        groups
            .map((group) => ({
                ...group,
                items: normalizedQuery ? group.items.filter((item) => item.searchText.includes(normalizedQuery)) : group.items,
            }))
            .filter((group) => group.items.length > 0),
    );
    let visibleItems = $derived(visibleGroups.flatMap((group) => group.items));
    let selectedEntry = $derived(showSelected && value ? (groups.flatMap((group) => group.items).find((item) => item.value === value) ?? null) : null);
    let navigationEntries = $derived.by<NavigationEntry[]>(() => {
        if (flat || normalizedQuery) {
            return visibleItems.map((item) => ({
                kind: 'item',
                id: itemNavigationId(item.value),
                item,
            }));
        }

        const entries: NavigationEntry[] = [];
        for (const group of visibleGroups) {
            if (!group.inline) {
                entries.push({
                    kind: 'group',
                    id: groupNavigationId(group.key),
                    group,
                });
            }
            if (group.inline || expanded.has(group.key)) {
                entries.push(
                    ...group.items.map((item) => ({
                        kind: 'item' as const,
                        id: itemNavigationId(item.value),
                        item,
                    })),
                );
            }
        }
        return entries;
    });
    let activeEntry = $derived(isOpen ? (navigationEntries[activeIndex] ?? navigationEntries[0] ?? null) : null);

    function groupNavigationId(groupKey: string): string {
        return `${treeId}-group-${groupKey}`;
    }

    function itemNavigationId(itemValue: string): string {
        return `${treeId}-item-${itemValue}`;
    }

    /**
     * Handles of the steps deferred to the next task, held until they run. A plain Set, not `$state`: the destroy
     * teardown must see every handle, and a teardown reads `$state` as it was before its latest write. A step still
     * pending when the picker is destroyed is cancelled, so it never runs against a DOM — or a test `document` — that
     * is gone.
     */
    const pendingSteps = new Set<ReturnType<typeof setTimeout>>();

    function defer(step: () => void) {
        const handle = setTimeout(() => {
            pendingSteps.delete(handle);
            step();
        }, 0);
        pendingSteps.add(handle);
    }

    $effect(() => () => {
        for (const handle of pendingSteps) clearTimeout(handle);
        pendingSteps.clear();
    });

    /** A row of this picker, found inside its own dropdown rather than through the global `document`. */
    function entryElement(id: string): HTMLElement | undefined {
        return Array.from(dropdownRef?.querySelectorAll<HTMLElement>('[id]') ?? []).find((element) => element.id === id);
    }

    function scrollActiveEntryIntoView() {
        const entry = navigationEntries[activeIndex];
        if (!entry) return;
        defer(() => entryElement(entry.id)?.scrollIntoView({block: 'nearest'}));
    }

    function setActiveIndex(index: number) {
        if (navigationEntries.length === 0) {
            activeIndex = -1;
            return;
        }
        activeIndex = ((index % navigationEntries.length) + navigationEntries.length) % navigationEntries.length;
        scrollActiveEntryIntoView();
    }

    function activateEntry(id: string) {
        const index = navigationEntries.findIndex((entry) => entry.id === id);
        if (index >= 0) activeIndex = index;
    }

    function updatePosition() {
        if (!containerRef) return;
        // The placement engine, with this select's parameters: 16 px kept from the top and bottom edges, 8 px from the
        // sides; above when below is under 360 px and above is larger.
        const rect = containerRef.getBoundingClientRect();
        const width = Math.min(Math.max(rect.width, minDropdownWidth), window.innerWidth - 16);
        const placed = anchoredPlacement(rect, {width, height: 0}, {width: window.innerWidth, height: window.innerHeight}, {side: 'bottom', flip: 'room', enoughRoom: 360, gap: 4, margin: 16, crossMargin: 8});
        const vertical = placed.side === 'top' ? `bottom:${placed.bottom}px` : `top:${placed.top}px`;
        dropdownStyle = `position:fixed; ${vertical}; left:${placed.left}px; width:${width}px; z-index:9999;`;
    }

    /** The collapsible group that should open by itself, or null. */
    function groupToExpandOnOpen(): string | null {
        if (flat) return null;
        if (defaultExpanded === 'first') {
            if (expanded.size !== 0) return null;
            return groups.find((group) => !group.inline)?.key ?? null;
        }
        if (defaultExpanded === 'selected' && value) {
            return groups.find((group) => !group.inline && group.items.some((item) => item.value === value))?.key ?? null;
        }
        return null;
    }

    function open(fromEnd = false) {
        updatePosition();
        isOpen = true;
        query = '';
        const toExpand = groupToExpandOnOpen();
        if (toExpand !== null && !expanded.has(toExpand)) expanded = new Set([...expanded, toExpand]);
        defer(() => {
            const selectedIndex = selectedEntry ? navigationEntries.findIndex((entry) => entry.kind === 'item' && entry.item.value === selectedEntry.value) : -1;
            setActiveIndex(fromEnd ? navigationEntries.length - 1 : selectedIndex >= 0 ? selectedIndex : 0);
            inputRef?.focus();
        });
    }

    function close() {
        isOpen = false;
        query = '';
        activeIndex = -1;
    }

    /**
     * Closing from the search box destroys the element that holds the focus, and the browser drops it on `<body>`.
     * The keyboard paths (Escape, Enter) hand it back to the field once the input is gone (K-23).
     */
    function closeAndRestoreFocus() {
        const hadFocus = containerRef?.contains(document.activeElement) ?? false;
        close();
        if (hadFocus) defer(() => triggerRef?.focus());
    }

    function toggle() {
        if (isOpen) close();
        else open();
    }

    function toggleGroup(groupKey: string) {
        const next = new Set(expanded);
        if (next.has(groupKey)) next.delete(groupKey);
        else next.add(groupKey);
        expanded = next;
    }

    function select(item: T) {
        value = item.value;
        onchange?.(item.value);
        close();
        defer(() => triggerRef?.focus());
    }

    function handleKeydown(event: KeyboardEvent) {
        switch (event.key) {
            case 'Escape':
                event.preventDefault();
                closeAndRestoreFocus();
                break;
            case 'ArrowDown':
                event.preventDefault();
                setActiveIndex(activeIndex + 1);
                break;
            case 'ArrowUp':
                event.preventDefault();
                setActiveIndex(activeIndex - 1);
                break;
            case 'Home':
                event.preventDefault();
                setActiveIndex(0);
                break;
            case 'End':
                event.preventDefault();
                setActiveIndex(navigationEntries.length - 1);
                break;
            case 'Enter':
                event.preventDefault();
                if (activeEntry?.kind === 'group') toggleGroup(activeEntry.group.key);
                else if (activeEntry?.kind === 'item') select(activeEntry.item);
                break;
            case 'ArrowRight':
                if (activeEntry?.kind === 'group' && !expanded.has(activeEntry.group.key)) {
                    event.preventDefault();
                    toggleGroup(activeEntry.group.key);
                }
                break;
            case 'ArrowLeft':
                if (activeEntry?.kind === 'group' && expanded.has(activeEntry.group.key)) {
                    event.preventDefault();
                    toggleGroup(activeEntry.group.key);
                }
                break;
        }
    }

    $effect(() => {
        if (!isOpen) return;
        const handleOutside = (event: MouseEvent) => {
            if (isOutsideClick(event.target, (el) => !!containerRef?.contains(el))) close();
        };
        document.addEventListener('mousedown', handleOutside, true);
        const stopFollowing = followViewport(updatePosition);
        return () => {
            document.removeEventListener('mousedown', handleOutside, true);
            stopFollowing();
        };
    });
</script>

{#snippet option(item: T)}
    {@const navigationId = itemNavigationId(item.value)}
    {@const isActive = activeEntry?.id === navigationId}
    <!-- Two literal roles (85 BTN): the button gate reads a written role, never a computed one. -->
    {#if flat}
        <button
            type="button"
            id={navigationId}
            role="option"
            aria-selected={isActive}
            tabindex="-1"
            class="w-full px-4 py-2 text-left transition-colors
                {isActive ? 'bg-lf-selected' : 'hover:bg-lf-selected'}"
            onclick={() => select(item)}
            onmouseenter={() => activateEntry(navigationId)}
            data-testid="{testIdPrefix}-option-{item.value}"
        >
            {@render itemContent(item)}
        </button>
    {:else}
        <button
            type="button"
            id={navigationId}
            role="treeitem"
            aria-selected={isActive}
            tabindex="-1"
            class="w-full px-4 py-2 text-left transition-colors
                {isActive ? 'bg-lf-selected' : 'hover:bg-lf-selected'}"
            onclick={() => select(item)}
            onmouseenter={() => activateEntry(navigationId)}
            data-testid="{testIdPrefix}-option-{item.value}"
        >
            {@render itemContent(item)}
        </button>
    {/if}
{/snippet}

<div bind:this={containerRef} class="relative text-lf-primary" data-testid={testId}>
    <div
        bind:this={triggerRef}
        aria-expanded={isOpen}
        aria-haspopup={flat ? 'listbox' : 'tree'}
        aria-controls={treeId}
        aria-activedescendant={activeEntry?.id}
        class="flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg border px-3 py-2 text-left transition-all
            bg-lf-field text-sm text-lf-primary
            {isOpen ? 'border-lf-focus ring-2 ring-lf-focus' : `${triggerBorderClass} hover:border-lf-input-hover`}"
        onclick={toggle}
        onkeydown={(event) => {
            // B-TS1: Enter or Space on a control inside the combobox (the search's clear) is that control's own press.
            if (event.target !== event.currentTarget && (event.key === 'Enter' || event.key === ' ')) return;
            if (!isOpen && (event.key === 'Enter' || event.key === ' ' || event.key === 'ArrowDown' || event.key === 'ArrowUp' || event.key.length === 1)) {
                event.preventDefault();
                open(event.key === 'ArrowUp');
                if (event.key.length === 1) defer(() => (query = event.key));
            } else {
                handleKeydown(event);
            }
        }}
        role="combobox"
        tabindex="0"
        data-testid={testId ? `${testId}-button` : undefined}
    >
        {#if isOpen}
            <Search size={14} class="shrink-0 text-lf-muted" />
            <input
                bind:this={inputRef}
                bind:value={query}
                aria-controls={treeId}
                aria-activedescendant={activeEntry?.id}
                class="min-w-0 flex-1 border-none bg-transparent text-sm text-lf-primary outline-none placeholder:text-lf-placeholder"
                placeholder={searchPlaceholder ?? $t('common.search')}
                onclick={(event) => event.stopPropagation()}
                oninput={() => defer(() => setActiveIndex(0))}
                onkeydown={(event) => {
                    event.stopPropagation();
                    handleKeydown(event);
                }}
            />
            {#if query}
                <!-- `xs` + `dense`: a 20 px box, the line's height, so the open trigger does not grow. -->
                <Button
                    label={$t('common.clear')}
                    icon={X}
                    display="icon"
                    variant="ghost"
                    size="xs"
                    dense
                    onclick={(event) => {
                        event.stopPropagation();
                        query = '';
                        defer(() => setActiveIndex(0));
                        inputRef?.focus();
                    }}
                    data-testid={testId ? `${testId}-search-clear` : undefined}
                />
            {/if}
        {:else if selectedEntry && selectedItem}
            <div class="min-w-0 flex-1">
                {@render selectedItem(selectedEntry)}
            </div>
            <ChevronDown size={14} class="shrink-0 text-lf-muted" />
        {:else}
            <span class="text-lf-placeholder">{placeholder || $t('common.select')}</span>
            <ChevronDown size={14} class="shrink-0 text-lf-muted" />
        {/if}
    </div>

    {#if isOpen}
        <div bind:this={dropdownRef} class="max-h-[420px] overflow-y-auto rounded-lg border border-lf-raised bg-lf-card shadow-lg shadow-lf-shadow" id={treeId} style={dropdownStyle} role={flat ? 'listbox' : 'tree'}>
            {#if visibleGroups.length === 0}
                <div class="px-4 py-8 text-center text-sm text-lf-muted">
                    {noMatchesText ?? $t('common.noData')}
                </div>
            {:else if flat}
                <div class="py-1" role="group">
                    {#each visibleItems as item (item.value)}
                        {@render option(item)}
                    {/each}
                </div>
            {:else}
                {#each visibleGroups as group (group.key)}
                    {#if group.inline}
                        <div class="border-b border-lf-subtle py-1 last:border-b-0">
                            {#each group.items as item (item.value)}
                                {@render option(item)}
                            {/each}
                        </div>
                    {:else}
                        {@const groupOpen = normalizedQuery !== '' || expanded.has(group.key)}
                        {@const navigationId = groupNavigationId(group.key)}
                        {@const isActive = activeEntry?.id === navigationId}
                        <div class="border-b border-lf-subtle last:border-b-0">
                            <button
                                type="button"
                                id={navigationId}
                                role="treeitem"
                                tabindex="-1"
                                aria-selected={isActive}
                                class="flex w-full items-start gap-2 px-3 py-2.5 text-left transition-colors
                                    {isActive ? 'bg-lf-selected' : 'hover:bg-lf-hover'}"
                                aria-expanded={groupOpen}
                                onclick={() => toggleGroup(group.key)}
                                onmouseenter={() => activateEntry(navigationId)}
                                data-testid="{testIdPrefix}-group-{group.key}"
                            >
                                {#if groupOpen}
                                    <ChevronDown size={15} class="mt-0.5 shrink-0 text-lf-muted" />
                                {:else}
                                    <ChevronRight size={15} class="mt-0.5 shrink-0 text-lf-muted" />
                                {/if}
                                {#if groupLabel}
                                    {@render groupLabel(group)}
                                {:else}
                                    <span class="min-w-0">
                                        <span class="block text-xs font-semibold uppercase tracking-wide text-lf-secondary">{group.label}</span>
                                        <span class="block text-[10px] leading-4 text-lf-muted">{group.subtitle}</span>
                                    </span>
                                {/if}
                                <span class="ml-auto rounded-full bg-lf-panel px-1.5 py-0.5 text-[10px] text-lf-muted">{group.items.length}</span>
                            </button>
                            {#if groupOpen}
                                <div class="pb-1" role="group">
                                    {#each group.items as item (item.value)}
                                        {@render option(item)}
                                    {/each}
                                </div>
                            {/if}
                        </div>
                    {/if}
                {/each}
            {/if}
        </div>
    {/if}
</div>

<style>
    /* On the selection tint the muted text falls under 4.5:1 (design system, rule 5; TC-15): inside the active option,
       and inside an option under the pointer, which takes the tint too (`hover:bg-lf-selected`), a muted caption, this
       component's own or a caller's snippet's, turns secondary. */
    [aria-selected='true'] :global(.text-lf-muted),
    [aria-selected]:hover :global(.text-lf-muted) {
        color: var(--lf-text-secondary);
    }
</style>
