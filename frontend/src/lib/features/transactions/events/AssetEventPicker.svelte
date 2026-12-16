<!--
  AssetEventPicker.svelte — Svelte 5

  Custom dropdown picker for linking a transaction to an asset event.
  Self-contained: no SimpleSelect dependency.
  Features:
  - Fixed-position dropdown (avoids overflow clipping)
  - Integrated slider header (± N days range)
  - Card-style event items with emoji, date, amount, delta
  - Keyboard navigation (↑↓ Enter Escape)
  - Click-outside to close
-->
<script lang="ts">
    import {translateOr} from '$lib/utils/core/translateOr';
    import {onDestroy} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import {Plus} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {formatExactDecimal, formatFixed} from '$lib/utils/core/formatFixed';
    import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
    import {addDays} from '$lib/utils/dateOnly';
    import {uiLocale} from '$lib/stores/app/uiLocale';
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

    const LS_KEY = 'librefolio-event-picker-days';
    const DEFAULT_DAYS = 7;
    const MAX_DAYS = 30;

    let isOpen = $state(false);
    let daysRange = $state(loadDays());
    let events: Array<{id: number; date: string; type: string; amount: string; code: string; notes: string | null}> = $state([]);
    let loading = $state(false);
    let fetchKey = $state('');
    let highlightedIndex = $state(-1);

    // DOM refs
    let triggerRef: HTMLButtonElement | null = $state(null);
    let dropdownRef: HTMLDivElement | null = $state(null);

    // Fixed positioning state
    let fixedTop = $state(0);
    let fixedLeft = $state(0);
    let fixedWidth = $state(0);
    let dropdownMaxHeight = $state('15rem');
    let computedPosition: 'top' | 'bottom' = $state('bottom');

    const _uid = `event-picker-${Math.random().toString(36).slice(2, 8)}`;

    function loadDays(): number {
        try {
            const v = localStorage.getItem(LS_KEY);
            if (v) {
                const n = Number(v);
                if (n >= 1 && n <= MAX_DAYS) return n;
            }
        } catch {}
        return DEFAULT_DAYS;
    }

    function saveDays(n: number) {
        try {
            localStorage.setItem(LS_KEY, String(n));
        } catch {}
    }

    // =========================================================================
    // Event type config
    // =========================================================================

    /* colour: closest role, to review: event-type tiles on state tints (dividend warning, interest info, maturity success,
       price adjustment neutral); they are kinds, not states. SPLIT stays purple (categorical). */
    const typeBackground: Record<string, string> = {
        DIVIDEND: 'bg-lf-warning-soft',
        INTEREST: 'bg-lf-info-soft',
        SPLIT: 'bg-purple-50 dark:bg-purple-900/20',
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

    let fetchTimer: ReturnType<typeof setTimeout> | null = null;

    /** The calendar days ± `days` around `date`: shifted in UTC, so a daylight-saving change never moves an end by a day. */
    function computeDateRange(date: string, days: number): {start: string; end: string} {
        return {start: addDays(date, -days), end: addDays(date, days)};
    }

    async function fetchEvents(aid: number, date: string, days: number) {
        const key = `${aid}:${date}:${days}`;
        if (key === fetchKey) return;
        fetchKey = key;
        loading = true;
        try {
            const {start, end} = computeDateRange(date, days);
            const resp = (await zodiosApi.query_events_bulk_api_v1_assets_events_query_post([{asset_id: aid, date_range: {start, end}}])) as any;
            const items = resp?.items?.[0]?.events ?? [];
            events = items.map((e: any) => ({
                id: e.id,
                date: e.date,
                type: e.type,
                amount: e.value?.amount ?? '0',
                code: e.value?.code ?? '',
                notes: e.notes ?? null,
            }));
        } catch (err) {
            console.error('[AssetEventPicker] fetch failed', err);
            events = [];
        } finally {
            loading = false;
        }
    }

    $effect(() => {
        const aid = assetId;
        const date = txDate;
        const days = daysRange;
        if (!aid || !date) {
            events = [];
            fetchKey = '';
            return;
        }
        if (fetchTimer) clearTimeout(fetchTimer);
        fetchTimer = setTimeout(() => fetchEvents(aid, date, days), 200);
    });

    // A write on the asset events (a new event, «Edit this» in the mini modal, the data editor) re-reads the
    // list: fetchEvents keeps it for the same asset, date and range, so an edited event would show its old values.
    const stopListening = registerPortfolioMutationListener(`asset-event-picker:${_uid}`, (signal) => {
        if (signal.kind !== 'mutation' || !signal.path.startsWith('/api/v1/assets/events')) return;
        fetchKey = '';
        if (assetId && txDate) void fetchEvents(assetId, txDate, daysRange);
    });

    onDestroy(() => {
        if (fetchTimer) clearTimeout(fetchTimer);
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

        return {
            value: diff,
            label: `${formatFixed(diff, 2, {signed: true})}${crossCurrency ? ' ≠' : ''}`,
            color: crossCurrency ? 'text-lf-muted' : close ? 'text-lf-success' : 'text-lf-warning',
            crossCurrency,
        };
    }

    function shortDate(dateStr: string): string {
        try {
            const d = new Date(dateStr + 'T00:00:00');
            return d.toLocaleDateString(uiLocale(), {day: 'numeric', month: 'short', year: 'numeric'});
        } catch {
            return dateStr;
        }
    }

    // =========================================================================
    // Selected event data
    // =========================================================================

    // Pinned event: fetched independently when value points to an event outside the slider range
    let pinnedEvent: {id: number; date: string; type: string; amount: string; code: string; notes: string | null} | null = $state(null);

    let selectedEvent = $derived.by(() => {
        if (value == null) return null;
        return events.find((e) => e.id === value) ?? pinnedEvent ?? null;
    });

    // When value changes or events load, if the selected event isn't in the list, fetch it directly
    $effect(() => {
        if (value == null) {
            pinnedEvent = null;
            return;
        }
        if (events.find((e) => e.id === value)) {
            pinnedEvent = null;
            return;
        }
        if (loading) return;
        // Fetch the specific event by querying a wide range around txDate
        if (!assetId || !txDate) return;
        const fetchPinned = async () => {
            try {
                const {start, end} = computeDateRange(txDate, 365);
                const resp = (await zodiosApi.query_events_bulk_api_v1_assets_events_query_post([{asset_id: assetId, date_range: {start, end}}])) as any;
                const items = resp?.items?.[0]?.events ?? [];
                const found = items.find((e: any) => e.id === value);
                if (found) {
                    pinnedEvent = {
                        id: found.id,
                        date: found.date,
                        type: found.type,
                        amount: found.value?.amount ?? '0',
                        code: found.value?.code ?? '',
                        notes: found.notes ?? null,
                    };
                }
            } catch {}
        };
        fetchPinned();
    });

    // Items list: "none" first, then events
    type PickerItem = {type: 'none'} | {type: 'event'; event: (typeof events)[0]};
    let items = $derived.by<PickerItem[]>(() => {
        const list: PickerItem[] = [{type: 'none'}];
        for (const e of events) list.push({type: 'event', event: e});
        return list;
    });

    // =========================================================================
    // Dropdown positioning (fixed, like SimpleSelect)
    // =========================================================================

    function updateDropdownPosition() {
        if (!triggerRef) return;
        const rect = triggerRef.getBoundingClientRect();
        const padding = 20;
        const vh = window.innerHeight;
        const vw = window.innerWidth;

        const spaceBelow = vh - rect.bottom - padding;
        const spaceAbove = rect.top - padding;
        computedPosition = spaceBelow < 200 && spaceAbove > spaceBelow ? 'top' : 'bottom';

        const available = computedPosition === 'top' ? spaceAbove : spaceBelow;
        dropdownMaxHeight = `${Math.max(140, Math.min(280, available))}px`;

        fixedWidth = Math.max(rect.width, 240);
        fixedLeft = Math.max(padding, Math.min(rect.left, vw - fixedWidth - padding));
        fixedTop = computedPosition === 'top' ? rect.top : rect.bottom + 4;
    }

    function adjustForTopPosition(el: HTMLDivElement) {
        if (!triggerRef || computedPosition !== 'top') return;
        const rect = triggerRef.getBoundingClientRect();
        const dropdownRect = el.getBoundingClientRect();
        fixedTop = rect.top - dropdownRect.height - 4;
    }

    // =========================================================================
    // Open / Close
    // =========================================================================

    function open() {
        if (disabled) return;
        updateDropdownPosition();
        isOpen = true;
        highlightedIndex = -1;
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

    // Click outside
    $effect(() => {
        if (!isOpen) return;
        const handleClickOutside = (event: MouseEvent) => {
            const target = event.target as Node;
            if (triggerRef && triggerRef.contains(target)) return;
            const dd = document.querySelector(`[data-event-picker-dropdown="${_uid}"]`);
            if (dd && dd.contains(target)) return;
            close();
        };
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    });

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
            case 'Escape':
                e.preventDefault();
                close();
                triggerRef?.focus();
                break;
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

    // Slider handler
    function handleSlider(e: Event) {
        const v = Number((e.currentTarget as HTMLInputElement).value);
        daysRange = v;
        saveDays(v);
    }
</script>

<div class="flex flex-col gap-1" data-testid="tx-form-event-select">
    <span class="text-xs text-lf-muted">{$t('common.linkedEvent')}</span>
    <div class="relative">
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
                    >{shortDate(selectedEvent.date)}{#if selectedEvent.notes}
                        · {selectedEvent.notes}{/if}</span
                >
                {#if delta}
                    <span class="text-[10px] font-mono {delta.color} shrink-0">Δ{delta.label}</span>
                {/if}
            {:else}
                <span class="text-xs text-lf-muted italic flex-1">{$t('transactions.form.eventPickerNone') || 'No linked event'}</span>
            {/if}
            <svg class="w-3.5 h-3.5 text-lf-muted shrink-0 transition-transform {isOpen ? 'rotate-180' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
            </svg>
        </button>
    </div>
</div>

<!-- Fixed-position dropdown portal -->
{#if isOpen}
    <div
        bind:this={dropdownRef}
        use:adjustForTopPosition
        data-event-picker-dropdown={_uid}
        id={_uid}
        class="fixed z-[9999] bg-lf-card border border-lf-raised rounded-lg shadow-xl shadow-lf-shadow overflow-hidden"
        style="top: {fixedTop}px; left: {fixedLeft}px; width: {fixedWidth}px; max-height: {dropdownMaxHeight};"
        role="listbox"
        data-testid="tx-form-event-picker-dropdown"
    >
        <!-- Slider header -->
        <div class="flex items-center gap-2 px-3 py-2 border-b border-lf-subtle bg-lf-panel" data-testid="tx-form-event-slider">
            <span class="text-[10px] text-lf-muted whitespace-nowrap font-mono">± {daysRange}d</span>
            <input type="range" min="1" max={MAX_DAYS} value={daysRange} oninput={handleSlider} class="flex-1 h-1 accent-lf-checked cursor-pointer" />
        </div>

        <!-- Items list -->
        <div class="overflow-y-auto" style="max-height: calc({dropdownMaxHeight} - 3rem);">
            {#if loading}
                <div class="px-3 py-4 text-center text-xs text-lf-muted">⏳ {$t('common.loading') || 'Loading...'}</div>
            {:else if events.length === 0 && value == null}
                <!-- No events + nothing selected: show "none" as only option + empty hint -->
                <button type="button" class="w-full px-3 py-2 text-left hover:bg-lf-hover {highlightedIndex === 0 ? 'bg-lf-hover' : ''}" onclick={() => selectItem({type: 'none'})} role="option" aria-selected={value == null}>
                    <div class="flex items-center gap-2 text-lf-muted">
                        <span class="w-6 h-6 flex items-center justify-center rounded border border-dashed border-lf-subtle text-[10px]">∅</span>
                        <span class="text-sm italic">{$t('transactions.form.eventPickerNone') || 'No linked event'}</span>
                        {#if value == null}<span class="ml-auto text-xs text-lf-link">✓</span>{/if}
                    </div>
                </button>
                <div class="px-3 py-3 text-center text-[11px] text-lf-muted">
                    😶 {$t('common.noResults') || 'No events found in this range'}
                </div>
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
                                    <div class="text-sm font-medium truncate">{shortDate(ev.date)} · {ev.notes || typeLabel(ev.type)}</div>
                                </div>
                                {#if fmtAmt}
                                    <span class="text-xs font-mono text-lf-muted shrink-0">{fmtAmt} {ev.code}</span>
                                {/if}
                                {#if delta}
                                    <span class="text-[10px] font-mono shrink-0 {delta.color}">Δ{delta.label}</span>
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
            <div class="border-t border-lf-subtle px-4 py-2.5">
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
{/if}
