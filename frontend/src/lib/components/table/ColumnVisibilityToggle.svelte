<!--
  ColumnVisibilityToggle — Standalone eye icon button with dropdown
  for toggling DataTable column visibility and reordering via OrderableList.
  The trigger is the standard Button (85 BTN-3): a disclosure (`expanded`) that opens the dropdown;
  its word follows `showLabel`, the eye alone carries the name «Columns».

  Uses Svelte 5 runes.
-->
<script lang="ts">
    import {tick} from 'svelte';
    import {Eye, EyeOff, RotateCcw} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import type DataTable from './DataTable.svelte';
    import OrderableList from '$lib/components/ui/OrderableList.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {anchoredPlacement} from '$lib/utils/layout/anchoredPlacement';
    import {dismissOnOutsideClick, followViewport} from '$lib/utils/layout/anchoredPanel';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        tableRef?: DataTable<any>;
        /** Additional tables whose visibility/order should be synced */
        additionalTableRefs?: (DataTable<any> | undefined)[];
        showLabel?: boolean;
        class?: string;
    }

    let {tableRef, additionalTableRefs = [], showLabel = false, class: extraClass = ''}: Props = $props();

    /** All refs including primary */
    let allRefs = $derived([tableRef, ...additionalTableRefs].filter((r): r is DataTable<any> => !!r));

    // =========================================================================
    // Types
    // =========================================================================

    interface ColumnItem {
        id: string;
        label: string;
        visible: boolean;
    }

    // =========================================================================
    // State
    // =========================================================================

    let open = $state(false);
    let triggerEl: HTMLElement | undefined = $state(undefined);
    let dropdownRef: HTMLDivElement | undefined = $state(undefined);
    let dropdownStyle = $state('position: fixed; top: 8px; left: 8px; width: max-content; max-width: calc(100vw - 1rem); z-index: 9999;');
    let columnItems: ColumnItem[] = $state([]);

    function refreshColumns() {
        if (!tableRef) return;
        const cols = tableRef.getColumnsForVisibility();
        columnItems = cols.map((c) => {
            const headerLabel = typeof c.header === 'function' ? c.header() : c.header;
            const displayLabel = c.displayName ? (typeof c.displayName === 'function' ? c.displayName() : c.displayName) : undefined;
            return {
                id: c.id,
                label: displayLabel || headerLabel,
                visible: c.visible,
            };
        });
    }

    async function toggle() {
        if (open) {
            close();
            return;
        }
        refreshColumns();
        open = true;
        await tick();
        updatePosition();
    }

    function close() {
        open = false;
    }

    /**
     * The placement engine (FS-P3): the panel's right edge on the trigger's, 4 px from it, 8 px from every viewport edge
     * and kept inside it; above when the room below is under the panel's height (at most 400 px) and above is larger.
     * Measured by its offsets: 320 × 400 before the first render.
     */
    function updatePosition() {
        if (!triggerEl) return;
        const margin = 8;
        const panel = {
            width: Math.min(dropdownRef?.offsetWidth ?? 320, Math.max(0, window.innerWidth - margin * 2)),
            height: Math.min(dropdownRef?.offsetHeight ?? 400, 400),
        };
        const placed = anchoredPlacement(triggerEl.getBoundingClientRect(), panel, {width: window.innerWidth, height: window.innerHeight}, {side: 'bottom', flip: 'room', enoughRoom: panel.height, align: 'end', gap: 4, margin, clampMain: true});
        dropdownStyle = `position: fixed; top: ${placed.top}px; left: ${placed.left}px; width: max-content; max-width: calc(100vw - 1rem); z-index: 9999;`;
    }

    // Keep the dropdown anchored to the trigger while the page scrolls (ignore internal
    // dropdown scrolling). Bugfix: this used to *close* the dropdown on any scroll, which
    // raced with scroll-into-view side effects that can happen right as/after the trigger
    // is clicked (e.g. bringing an off-screen button into view), instantly re-closing a
    // dropdown that had just opened — looking like the click "did nothing".
    $effect(() => {
        if (!open) return;
        return followViewport((e?: Event) => {
            if (dropdownRef && e?.target instanceof Node && dropdownRef.contains(e.target)) return;
            updatePosition();
        });
    });

    // A click outside the panel closes it and goes no further, the trigger's included: what the full-screen backdrop did.
    $effect(() => {
        if (!open) return;
        return dismissOnOutsideClick((el) => !!dropdownRef?.contains(el), close);
    });

    function handleToggleColumn(columnId: string) {
        for (const ref of allRefs) ref.toggleColumnVisibilityById(columnId);
        const col = columnItems.find((c) => c.id === columnId);
        if (col) col.visible = !col.visible;
        columnItems = [...columnItems];
    }

    function handleReorder(newItems: ColumnItem[]) {
        columnItems = newItems;
        const order = newItems.map((c) => c.id);
        for (const ref of allRefs) ref.setColumnOrder(order);
    }

    function handleReset() {
        for (const ref of allRefs) ref.resetColumnLayout();
        refreshColumns();
    }
</script>

<!-- It opens a panel: `aria-expanded` written whole, not the `expanded` prop, whose ▾ would widen every table toolbar (85 BTN-3). -->
<Button bind:element={triggerEl} label={$t('table.columns')} icon={Eye} display="auto" hideWord={!showLabel} variant="secondary" size="sm" class={extraClass} aria-haspopup="dialog" aria-expanded={open ? 'true' : 'false'} onclick={toggle} data-testid="column-visibility-toggle" />

{#if open}
    <!-- svelte-ignore a11y_no_static_element_interactions -->
    <!-- svelte-ignore a11y_click_events_have_key_events -->
    <div bind:this={dropdownRef} class="overflow-y-auto rounded-lg border border-lf-raised bg-lf-card p-2 text-lf-primary shadow-lg shadow-lf-shadow max-h-[400px]" style={dropdownStyle} onclick={(e) => e.stopPropagation()} data-testid="column-visibility-dropdown">
        <OrderableList items={columnItems} keyFn={(c) => c.id} onReorder={handleReorder} compact={true}>
            {#snippet children({item})}
                <!-- svelte-ignore a11y_no_static_element_interactions -->
                <!-- svelte-ignore a11y_click_events_have_key_events -->
                <div class="flex min-w-0 cursor-pointer select-none items-center gap-2 text-xs text-lf-secondary whitespace-normal md:whitespace-nowrap" onclick={() => handleToggleColumn(item.id)} data-testid={`column-visibility-item-${item.id}`}>
                    {#if item.visible}
                        <Eye size={13} class="text-lf-link shrink-0" />
                    {:else}
                        <EyeOff size={13} class="text-lf-muted shrink-0" />
                    {/if}
                    <span class="min-w-0 {item.visible ? '' : 'text-lf-muted line-through'}">{item.label}</span>
                </div>
            {/snippet}
        </OrderableList>

        <Button label={$t('table.resetLayout')} icon={RotateCcw} variant="secondary" size="sm" class="mt-2 w-full" onclick={handleReset} data-testid="column-visibility-reset" />
    </div>
{/if}
