<!--
  AssetEventPicker.svelte — Svelte 5

  Custom dropdown picker for linking a transaction to an asset event.
  Features:
  - The dropdown shell is `SelectPopover` (FS-P2): placed in viewport coordinates by the shared engine (20 px from
    every edge, above when below is under 200 px and above is larger, 140–280 px high, at least 240 px wide), it
    follows the trigger on scroll and resize and closes on a completed click outside
  - Integrated slider header (± N days range)
  - Card-style event items with emoji, date, amount, delta
  - Keyboard navigation (↑↓ Enter Escape). An open list consumes its Escape, from the trigger or from anything inside
    it (the slider, a row, the foot), and gives the focus back to the trigger: the transaction form's modal around the
    picker stays open, as around the asset picker. A closed list leaves Escape to the page
-->
<script lang="ts">
    import {translateOr} from '$lib/utils/core/translateOr';
    import {onDestroy, untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import {ChevronDown, Plus} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import SelectPopover from '$lib/components/ui/select/SelectPopover.svelte';
    import type {DropdownPlacementOptions} from '$lib/components/ui/select/assetPicker';
    import {formatExactDecimal, formatFixed} from '$lib/utils/core/formatFixed';
    import {cldrCurrencyDigits} from '$lib/utils/currency/currencyDigits';
    import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
    import {addDays} from '$lib/utils/dateOnly';
    import {debounce} from '$lib/utils/core/debounce';
    import {storedValue} from '$lib/utils/storedValue';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';
    import {ensureTypesLoaded, getEventTypeEmoji, typesVersion} from '$lib/features/transactions/transactionTypeStore';

    interface Props {
        assetId: number;
        txDate: string;
        value: number | null;
        disabled?: boolean;
        onChange: (eventId: number | null) => void;
        txCash?: {amount: string; code: string} | null;
        onCreateNew?: () => void;
    }

    let {assetId, txDate, value, disabled = false, onChange, txCash = null, onCreateNew}: Props = $props();

    // =========================================================================
    // State
    // =========================================================================

    const DEFAULT_DAYS = 7;
    const MAX_DAYS = 30;

    /** The width of the window, remembered in this browser. */
    const savedDays = storedValue<number>({
        key: 'librefolio-event-picker-days',
        parse: (raw) => {
            const days = Number(raw);
            return raw && days >= 1 && days <= MAX_DAYS ? days : DEFAULT_DAYS;
        },
        serialize: String,
    });

    let isOpen = $state(false);
    let daysRange = $state(savedDays.read());
    type PickerEvent = {id: number; date: string; type: string; amount: string; code: string; notes: string | null};

    /** An event as the server answers it, in the shape the field and the list draw. */
    function toPickerEvent(e: any): PickerEvent {
        return {id: e.id, date: e.date, type: e.type, amount: e.value?.amount ?? '0', code: e.value?.code ?? '', notes: e.notes ?? null};
    }

    let events: PickerEvent[] = $state([]);
    let loading = $state(false);
    let fetchKey = $state('');
    /** The last read answered with an error: the list says so, and opening it asks again. */
    let loadFailed = $state(false);
    /** The newest read; an older one that answers later is ignored. */
    let latestRead = 0;
    let highlightedIndex = $state(-1);

    // DOM refs
    let triggerRef: HTMLButtonElement | null = $state(null);

    /** Where the list opens (`SelectPopover`'s placement): its own room, edges and height bounds. */
    const PLACEMENT: DropdownPlacementOptions = {position: 'auto', minWidth: 240, enoughRoom: 200, margin: 20, heightRange: [140, 280]};

    const _uid = `event-picker-${Math.random().toString(36).slice(2, 8)}`;

    // =========================================================================
    // Event type config
    // =========================================================================

    /* colour: closest role, to review: event-type tiles on state tints (dividend warning, interest info, maturity success,
       price adjustment neutral); they are kinds, not states. A split is the violet of the stocks (round 5, D4), as everywhere else. */
    const typeBackground: Record<string, string> = {
        DIVIDEND: 'bg-lf-warning-soft',
        INTEREST: 'bg-lf-info-soft',
        SPLIT: 'bg-lf-cat-stock-soft',
        PRICE_ADJUSTMENT: 'bg-lf-neutral',
        MATURITY_SETTLEMENT: 'bg-lf-success-soft',
    };

    /** The tile of an event type: the backend's emoji (through the transaction type store, K7a L11) on its tint. */
    function getTypeConfig(type: string) {
        void $typesVersion;
        return {icon: getEventTypeEmoji(type), bg: typeBackground[type] ?? 'bg-lf-neutral'};
    }

    // The picker may open before the types are fetched: ask for them; the tile re-reads when they arrive.
    void ensureTypesLoaded().catch(() => undefined);

    function typeLabel(type: string): string {
        const key = `assets.events.types.${type}`;
        return translateOr($t, key, type.replace(/_/g, ' ').toLowerCase());
    }

    // =========================================================================
    // Fetch logic
    // =========================================================================

    /** The calendar days ± `days` around `date`: shifted in UTC, so a daylight-saving change never moves an end by a day. */
    function computeDateRange(date: string, days: number): {start: string; end: string} {
        return {start: addDays(date, -days), end: addDays(date, days)};
    }

    async function fetchEvents(aid: number, date: string, days: number) {
        const key = `${aid}:${date}:${days}`;
        if (key === fetchKey) return;
        fetchKey = key;
        const read = ++latestRead;
        loading = true;
        try {
            const {start, end} = computeDateRange(date, days);
            const resp = (await zodiosApi.query_events_bulk_api_v1_assets_events_query_post([{asset_id: aid, date_range: {start, end}}])) as any;
            const items = resp?.items?.[0]?.events ?? [];
            if (read !== latestRead) return;
            loadFailed = false;
            events = items.map(toPickerEvent);
        } catch (err) {
            logLocalError('[AssetEventPicker] fetch failed', err);
            if (read !== latestRead) return;
            events = [];
            fetchKey = '';
            loadFailed = true;
        } finally {
            if (read === latestRead) loading = false;
        }
    }

    /** One read for a burst of changes (a date being typed, the slider being dragged). */
    const fetchSoon = debounce(fetchEvents, 200);

    $effect(() => {
        const aid = assetId;
        const date = txDate;
        const days = daysRange;
        if (!aid || !date) {
            events = [];
            fetchKey = '';
            loadFailed = false;
            return;
        }
        fetchSoon(aid, date, days);
    });

    // A write on the asset events (a new event, «Edit this» in the mini modal, the data editor) re-reads the
    // list: fetchEvents keeps it for the same asset, date and range, so an edited event would show its old values.
    const stopListening = registerPortfolioMutationListener(`asset-event-picker:${_uid}`, (signal) => {
        if (signal.kind !== 'mutation' || !signal.path.startsWith('/api/v1/assets/events')) return;
        fetchKey = '';
        // The linked event follows each read of the list; without a date there is no list, and it is read alone.
        if (assetId && txDate) void fetchEvents(assetId, txDate, daysRange);
        else if (value != null) void fetchLinked(value);
    });

    onDestroy(() => {
        fetchSoon.cancel();
        stopListening();
    });

    // =========================================================================
    // Delta calculation
    // =========================================================================

    interface DeltaResult {
        value: number;
        label: string;
        color: string;
        crossCurrency: boolean;
    }

    function computeDelta(eventAmount: string, eventCode: string): DeltaResult | null {
        if (!txCash?.amount) return null;
        const txAmt = parseFloat(txCash.amount);
        const evtAmt = parseFloat(eventAmount);
        if (isNaN(txAmt) || isNaN(evtAmt) || txAmt === 0) return null;

        const diff = txAmt - evtAmt;
        const crossCurrency = txCash.code !== eventCode;
        const close = Math.abs(diff) < 0.05;
        // The delta is in the cash's currency; across currencies it only ranks, and says so with ≠.
        const digits = cldrCurrencyDigits(txCash.code);

        return {
            value: diff,
            label: `${formatFixed(diff, digits, {signed: true})}${crossCurrency ? ' ≠' : ''}`,
            color: crossCurrency ? 'text-lf-muted' : close ? 'text-lf-success' : 'text-lf-warning',
            crossCurrency,
        };
    }

    // =========================================================================
    // Selected event data
    // =========================================================================

    // The linked event is read on its own, by its id: the list only holds the days around the transaction's date.
    type LinkedRead = {id: number; status: 'found'; event: PickerEvent} | {id: number; status: 'unread' | 'gone'};

    /** Where the last read of a linked event ended. It counts only while its id is the one chosen. */
    let linkedRead = $state<LinkedRead | null>(null);
    /** The newest read of the linked event; an older one that answers later is ignored. */
    let latestLinkedRead = 0;

    let linked = $derived(value != null && linkedRead?.id === value ? linkedRead : null);

    let selectedEvent = $derived.by(() => {
        if (value == null) return null;
        return events.find((e) => e.id === value) ?? (linked?.status === 'found' ? linked.event : null);
    });

    async function fetchLinked(wanted: number) {
        const read = ++latestLinkedRead;
        try {
            const resp = (await zodiosApi.get_events_by_ids_api_v1_assets_events_get({queries: {ids: [wanted]}})) as any;
            if (read !== latestLinkedRead) return;
            // Grouped by asset.
            const groups: any[] = resp?.items ?? [];
            const found = groups.flatMap((group) => group.events ?? []).find((e) => e.id === wanted);
            // An event whose stored value cannot be read is left out and reported: it exists, it could not be read.
            if (found) linkedRead = {id: wanted, status: 'found', event: toPickerEvent(found)};
            else linkedRead = {id: wanted, status: groups.some((group) => group.errors?.length) ? 'unread' : 'gone'};
        } catch (err) {
            logLocalError('[AssetEventPicker] linked event read failed', err);
            // An event already on the field stays there when a later read of it fails.
            if (read === latestLinkedRead && !(linkedRead?.id === wanted && linkedRead.status === 'found')) linkedRead = {id: wanted, status: 'unread'};
        }
    }

    // Read the chosen event when the list does not hold it, and again after each read of the list, which follows the edits.
    $effect(() => {
        const wanted = value;
        if (wanted == null || events.some((e) => e.id === wanted) || loading) return;
        // Untracked: what the read looks at and writes must not run this again.
        untrack(() => void fetchLinked(wanted));
    });

    // Items list: "none" first, then events
    type PickerItem = {type: 'none'} | {type: 'event'; event: (typeof events)[0]};
    let items = $derived.by<PickerItem[]>(() => {
        const list: PickerItem[] = [{type: 'none'}];
        for (const e of events) list.push({type: 'event', event: e});
        return list;
    });

    // =========================================================================
    // Open / Close
    // =========================================================================

    function open() {
        if (disabled) return;
        isOpen = true;
        highlightedIndex = -1;
        // What could not be read is asked again: the list (the linked event follows it), or the linked event alone.
        if (loading) return;
        const again = linked?.status === 'unread' && !selectedEvent ? linked.id : null;
        if (again !== null) linkedRead = null; // the field says it is reading
        if (loadFailed && assetId && txDate) void fetchEvents(assetId, txDate, daysRange);
        else if (again !== null) void fetchLinked(again);
    }

    function close() {
        isOpen = false;
        highlightedIndex = -1;
    }

    function toggle() {
        if (isOpen) close();
        else open();
    }

    function selectItem(item: PickerItem) {
        if (item.type === 'none') {
            onChange(null);
        } else {
            onChange(item.event.id);
        }
        close();
    }

    // =========================================================================
    // Keyboard navigation
    // =========================================================================

    function handleKeydown(e: KeyboardEvent) {
        if (!isOpen) {
            if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') {
                e.preventDefault();
                open();
            }
            return;
        }
        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                highlightedIndex = Math.min(highlightedIndex + 1, items.length - 1);
                break;
            case 'ArrowUp':
                e.preventDefault();
                highlightedIndex = Math.max(highlightedIndex - 1, 0);
                break;
            case 'Enter':
                e.preventDefault();
                if (highlightedIndex >= 0 && highlightedIndex < items.length) {
                    selectItem(items[highlightedIndex]);
                }
                break;
        }
    }

    /**
     * An open list consumes its Escape, from any control in it: `ModalBase` closes on the same key bubbling up, and
     * stops it before `SelectPopover`'s window listener could see it, so the list closes here.
     */
    function handleRootKeydown(e: KeyboardEvent) {
        if (e.key !== 'Escape' || !isOpen) return;
        e.preventDefault();
        e.stopPropagation();
        close();
        triggerRef?.focus();
    }

    // Slider handler
    function handleSlider(e: Event) {
        const v = Number((e.currentTarget as HTMLInputElement).value);
        daysRange = v;
        savedDays.write(v);
    }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div class="flex flex-col gap-1" data-testid="tx-form-event-select" onkeydown={handleRootKeydown}>
    <span class="text-xs text-lf-muted">{$t('common.linkedEvent')}</span>
    <!-- The list is placed in viewport coordinates (fixed): no clipping container cuts it. -->
    <SelectPopover bind:open={isOpen} rootClass="relative" panelClass="shadow-xl" testId="tx-form-event-picker-dropdown" placement={PLACEMENT}>
        {#snippet trigger()}
            <!-- Trigger button -->
            <button
                bind:this={triggerRef}
                type="button"
                class="w-full flex items-center gap-2 px-3 py-2 text-left bg-lf-field border border-lf-input rounded-lg text-sm transition-colors hover:border-lf-focus focus:outline-none focus:ring-2 focus:ring-lf-focus/30 disabled:opacity-60 disabled:cursor-not-allowed"
                {disabled}
                onclick={toggle}
                onkeydown={handleKeydown}
                role="combobox"
                aria-expanded={isOpen}
                aria-controls={_uid}
                aria-haspopup="listbox"
                data-testid="tx-form-event-picker-trigger"
            >
                {#if selectedEvent}
                    {@const cfg = getTypeConfig(selectedEvent.type)}
                    {@const delta = computeDelta(selectedEvent.amount, selectedEvent.code)}
                    <span class="shrink-0 w-5 h-5 flex items-center justify-center {cfg.bg} rounded text-xs">{cfg.icon}</span>
                    <span class="truncate text-xs flex-1"
                        >{formatDay(selectedEvent.date)}{#if selectedEvent.notes}
                            · {selectedEvent.notes}{/if}</span
                    >
                    {#if delta}
                        <span class="text-[10px] font-mono {delta.color} shrink-0">Δ{delta.label}</span>
                    {/if}
                {:else if value == null}
                    <span class="text-xs text-lf-muted italic flex-1">{$t('transactions.form.eventPickerNone') || 'No linked event'}</span>
                {:else if linked?.status === 'unread'}
                    <span class="text-xs text-lf-warning flex-1" data-testid="tx-form-event-picker-unread">{$t('transactions.form.eventPickerLoadFailed')}</span>
                {:else if linked?.status === 'gone'}
                    <span class="text-xs text-lf-muted flex-1" data-testid="tx-form-event-picker-gone">{$t('transactions.form.eventPickerGone')}</span>
                {:else}
                    <span class="text-xs text-lf-muted flex-1" data-testid="tx-form-event-picker-loading">{$t('common.loading')}</span>
                {/if}
                <ChevronDown size={14} class="shrink-0 text-lf-muted transition-transform {isOpen ? 'rotate-180' : ''}" aria-hidden="true" />
            </button>
        {/snippet}
        {#snippet children()}
            <div id={_uid} class="flex min-h-0 flex-col" role="listbox">
                <!-- Slider header -->
                <div class="flex shrink-0 items-center gap-2 px-3 py-2 border-b border-lf-subtle bg-lf-panel" data-testid="tx-form-event-slider">
                    <span class="text-[10px] text-lf-muted whitespace-nowrap font-mono">± {daysRange}d</span>
                    <input type="range" min="1" max={MAX_DAYS} value={daysRange} oninput={handleSlider} class="flex-1 h-1 accent-lf-checked cursor-pointer" />
                </div>

                <!-- Items list -->
                <div class="min-h-0 overflow-y-auto">
                    {#if loading}
                        <div class="px-3 py-4 text-center text-xs text-lf-muted">⏳ {$t('common.loading') || 'Loading...'}</div>
                    {:else if events.length === 0 && (value == null || loadFailed)}
                        <!-- No events + nothing selected, or a failed read: "none" as only option + the hint or the notice -->
                        <button type="button" class="w-full px-3 py-2 text-left hover:bg-lf-hover {highlightedIndex === 0 ? 'bg-lf-hover' : ''}" onclick={() => selectItem({type: 'none'})} role="option" aria-selected={value == null}>
                            <div class="flex items-center gap-2 text-lf-muted">
                                <span class="w-6 h-6 flex items-center justify-center rounded border border-dashed border-lf-subtle text-[10px]">∅</span>
                                <span class="text-sm italic">{$t('transactions.form.eventPickerNone') || 'No linked event'}</span>
                                {#if value == null}<span class="ml-auto text-xs text-lf-link">✓</span>{/if}
                            </div>
                        </button>
                        {#if loadFailed}
                            <div class="px-3 py-2" data-testid="tx-form-event-picker-error">
                                <InfoBanner variant="warning" message={$t('transactions.form.eventPickerLoadFailed')} />
                            </div>
                        {:else}
                            <div class="px-3 py-3 text-center text-[11px] text-lf-muted">
                                😶 {$t('common.noResults') || 'No events found in this range'}
                            </div>
                        {/if}
                    {:else}
                        {#each items as item, idx}
                            {#if item.type === 'none'}
                                <button type="button" class="w-full px-3 py-2 text-left hover:bg-lf-hover transition-colors {highlightedIndex === idx ? 'bg-lf-hover' : ''}" onclick={() => selectItem(item)} role="option" aria-selected={value == null}>
                                    <div class="flex items-center gap-2 text-lf-muted">
                                        <span class="w-6 h-6 flex items-center justify-center rounded border border-dashed border-lf-subtle text-[10px]">∅</span>
                                        <span class="text-sm italic">{$t('transactions.form.eventPickerNone') || 'No linked event'}</span>
                                        {#if value == null}<span class="ml-auto text-xs text-lf-link">✓</span>{/if}
                                    </div>
                                </button>
                            {:else}
                                {@const ev = item.event}
                                {@const cfg = getTypeConfig(ev.type)}
                                {@const delta = computeDelta(ev.amount, ev.code)}
                                {@const fmtAmt = ev.amount && ev.amount !== '0' ? formatExactDecimal(ev.amount, {maxFrac: NO_DECIMAL_CAP}) : null}
                                {@const isSelected = value === ev.id}
                                <button type="button" class="w-full px-3 py-2 text-left hover:bg-lf-hover transition-colors {isSelected ? 'bg-lf-selected' : highlightedIndex === idx ? 'bg-lf-hover' : ''}" onclick={() => selectItem(item)} role="option" aria-selected={isSelected}>
                                    <div class="flex items-center gap-2 min-w-0">
                                        <span class="shrink-0 w-6 h-6 flex items-center justify-center {cfg.bg} rounded text-sm">{cfg.icon}</span>
                                        <div class="flex-1 min-w-0">
                                            <div class="text-sm font-medium truncate">{formatDay(ev.date)} · {ev.notes || typeLabel(ev.type)}</div>
                                        </div>
                                        {#if fmtAmt}
                                            <span class="text-xs font-mono {isSelected ? 'text-lf-secondary' : 'text-lf-muted'} shrink-0">{fmtAmt} {ev.code}</span>
                                        {/if}
                                        {#if delta}
                                            <span class="text-[10px] font-mono shrink-0 {isSelected && delta.crossCurrency ? 'text-lf-secondary' : delta.color}">Δ{delta.label}</span>
                                        {/if}
                                        {#if isSelected}<span class="text-xs text-lf-link shrink-0">✓</span>{/if}
                                    </div>
                                </button>
                            {/if}
                        {/each}
                    {/if}
                </div>
                {#if onCreateNew}
                    <!-- `spread` + `truncate` (85 BTN), as AssetPickerPanel's foot: the word sits left and cuts; the row's padding is on the wrapper. -->
                    <div class="shrink-0 border-t border-lf-subtle px-4 py-2.5">
                        <Button
                            label={$t('transactions.form.eventPickerCreateNew') || '+ New event'}
                            icon={Plus}
                            variant="link"
                            truncate
                            spread
                            class="w-full"
                            onclick={() => {
                                close();
                                onCreateNew?.();
                            }}
                            data-testid="tx-form-event-create-new"
                        />
                    </div>
                {/if}
            </div>
        {/snippet}
    </SelectPopover>
</div>
