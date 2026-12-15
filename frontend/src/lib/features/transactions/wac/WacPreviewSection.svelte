<script lang="ts">
    /**
     * WacPreviewSection — WAC preview with Auto/Manual toggle for cost_basis_override.
     *
     * Used in: TransactionFormModal (TRANSFER + ADJUSTMENT), BulkModal cells, PromoteMergeModal.
     *
     * The Auto/Manual toggle is always visible. In Auto mode, the WAC value is
     * provided externally via `externalResult` (from validate response).
     * In Manual mode, the user types a value directly.
     *
     * **Controlled component**: `mode` is owned by the parent. The component calls
     * `onModeChange` when the user clicks a toggle button; the parent decides
     * whether to accept the change.
     */
    import {t} from 'svelte-i18n';
    import {Lightbulb, AlertTriangle, RefreshCw} from 'lucide-svelte';
    import CompactCashCell from '$lib/features/transactions/form/CompactCashCell.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import {getTransactionTypeIconUrl} from '$lib/features/transactions/transactionTypeStore';
    import {decimalDigitCounts, normalizeDecimalInput, roundToSignificantDigits} from '$lib/utils/core/parseDecimalInput';
    import {calculateTradeValue} from '../form/txTradeAmount';
    import {formatCurrencyAmountPlain, formatCurrencyCodeHtml, formatCurrencyPairHtml, formatPairSlugHtml} from '$lib/utils/currency/currencyFormat';
    import {getUserStorage, setUserStorage} from '$lib/utils/storage';
    import {formatExactDecimal, formatPrice, priceFractionDigits} from '$lib/utils/core/formatFixed';

    // =========================================================================
    // Types
    // =========================================================================

    export type WacMode = 'auto' | 'manual';

    /** Whether the cost-basis amount shown/typed represents the total for the
     *  whole transaction quantity, or the per-unit price (current/legacy
     *  behavior). Purely a presentation concern — `value`/`onChange` always
     *  deal in per-unit amounts; conversion happens only at the UI boundary. */
    export type WacUnitMode = 'total' | 'unit';

    const UNIT_MODE_STORAGE_KEY = 'wacPreviewUnitMode';

    /** The radios of the two choices (Auto/Manual, Total/Per unit): the chosen one adds its colours and `font-medium`. */
    const RADIO = 'px-1.5 py-0.5 rounded cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-lf-focus';

    export interface WacPreviewResult {
        wac: {code: string; amount: string} | null;
        qualifying_txs: Array<{
            tx_id: number | null;
            type: string;
            date: string;
            quantity: string;
            unit_cost: string | null;
            currency: string | null;
            effect: string;
            running_wac?: string | null;
            is_pending?: boolean;
            pending_op?: string;
            fx_info?: {fx_rate_date: string | null; fx_days_back: number | null} | null;
            original_unit_cost?: string | null;
            original_currency?: string | null;
            fx_rate_used?: string | null;
        }>;
        missing_pairs: Array<{pair: string; dates: string[]} | string>;
        asset_price: {code: string; amount: string} | null;
        asset_price_stale: {actual_rate_date: string; days_back: number} | null;
        asset_price_missing: boolean;
    }

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** Current cost_basis_override value (bound to form draft) */
        value: {code: string; amount: string} | null;
        /** Called when value changes (from auto-fill or manual edit) */
        onChange: (v: {code: string; amount: string} | null) => void;
        /** Controlled mode — parent owns this state */
        mode: 'auto' | 'manual';
        /** Default currency code for the input */
        defaultCode?: string;
        /** Whether the field is disabled */
        disabled?: boolean;
        /** data-testid prefix */
        testid?: string;

        // WAC computation params (kept for API compat but unused — WAC comes from externalResult):
        /** Sender broker ID for WAC calculation */
        senderBrokerId?: number | null;
        /** Asset ID */
        assetId?: number | null;
        /** Date for WAC calculation (end of range) */
        txDate?: string | null;
        /** Pending TXs from workspace (unused — kept for API compat) */
        pendingTxs?: Array<Record<string, any>>;
        /** Excluded TX IDs (unused — kept for API compat) */
        excludedTxIds?: number[];
        /** Hide qualifying table (e.g. in view-only mode) */
        hideTable?: boolean;
        /** Called when mode changes (auto ↔ manual) — for parent propagation */
        onModeChange?: (mode: 'auto' | 'manual') => void;
        /** External WAC result from parent (validate response or BulkModal).
         *  When non-null and mode is 'auto', this data is displayed directly. */
        externalResult?: {wac: {code: string; amount: string} | null; qualifying_txs: Array<Record<string, any>>; missing_pairs: Array<{pair: string; dates: string[]} | string>} | null;
        /** Set of TX IDs that are pending (batch-created, not yet committed).
         *  Used to annotate qualifying table rows with pending indicator at render time. */
        pendingTxIds?: Set<number> | null;
        /** Current WAC currency (from hint or response) */
        wacCurrency?: string | null;
        /** Called when user changes currency via chip */
        onCurrencyChange?: (code: string) => void;
        /** Available currencies for the chip dropdown */
        availableCurrencies?: string[];
        /** Called when user clicks sync FX button — parent opens FxSyncModal */
        onOpenFxSync?: () => void;
        /** Quantity of the transaction this cost basis applies to (signed or
         *  unsigned, only the absolute value is used). Enables the
         *  Total/Per-unit display toggle — without it (or with quantity <= 0)
         *  the field always behaves as "Per unit" regardless of the toggle. */
        quantity?: string | null;
        /** Whether the type's cost basis may be the average cost (`costBasisAuto` of the type rule). False (a REWARD,
         *  project 79): no Auto/Manual toggle, the value is always stated. */
        autoAllowed?: boolean;
        /** The field's label and its help, when the type names its cost basis otherwise («Value on receipt»). */
        label?: string | null;
        labelTooltip?: string | null;
    }

    let {
        value,
        onChange,
        mode,
        defaultCode = 'EUR',
        disabled = false,
        testid = 'wac-preview',
        senderBrokerId = null,
        assetId = null,
        txDate = null,
        pendingTxs = [],
        excludedTxIds = [],
        hideTable = false,
        onModeChange,
        externalResult = null,
        pendingTxIds = null,
        wacCurrency = null,
        onCurrencyChange,
        availableCurrencies = [],
        onOpenFxSync,
        quantity = null,
        autoAllowed = true,
        label = null,
        labelTooltip = null,
    }: Props = $props();

    // =========================================================================
    // State
    // =========================================================================

    let loading = $state(false);

    let previewResult = $state<WacPreviewResult | null>(null);
    let error = $state<string | null>(null);
    let showQualifying = $state(false);

    /** Total/Per-unit display toggle — defaults to "unit" (current/legacy
     *  behavior, unchanged for anyone who doesn't touch the new control),
     *  persisted per-user in localStorage like other app toggles (see
     *  ViewModeToggle.svelte for the same pattern). */
    let unitMode = $state<WacUnitMode>('unit');
    $effect(() => {
        const stored = getUserStorage(UNIT_MODE_STORAGE_KEY, 'unit');
        if (stored === 'total' || stored === 'unit') unitMode = stored;
    });

    function setUnitMode(next: WacUnitMode) {
        unitMode = next;
        setUserStorage(UNIT_MODE_STORAGE_KEY, next);
    }

    /** Absolute quantity for this transaction, or 0 if unknown/invalid — a
     *  quantity of 0 makes "Total" meaningless, so conversions fall back to
     *  the raw per-unit value in that case regardless of `unitMode`. */
    let quantityNum = $derived.by(() => {
        const n = Math.abs(Number(normalizeDecimalInput(quantity ?? '0')));
        return Number.isFinite(n) ? n : 0;
    });
    /** Whether the Total/Per-unit toggle can actually take effect right now. */
    let unitToggleActive = $derived(unitMode === 'total' && quantityNum > 0);

    /** The quantity as a magnitude in canonical decimal text, for the exact conversions below. */
    let quantityText = $derived(normalizeDecimalInput(quantity ?? '0').replace(/^-/, ''));

    /** A per-unit amount at its 15 significant digits: the backend's average cost may carry more, the cell shows them
     *  all, and the conversions read only the 15 the database keeps (DF-8). */
    function fifteenDigits(amount: string): string {
        return roundToSignificantDigits(normalizeDecimalInput(amount))?.value ?? amount;
    }

    /** Convert a per-unit {code,amount} to the display representation
     *  (× quantity when in "Total" mode), or pass through unchanged. Exact, on the decimal text (`txTradeAmount`, the
     *  form's own product), rounded half-even at the 15th significant digit (DF-8); never a float. */
    function toDisplayAmount(v: {code: string; amount: string} | null): {code: string; amount: string} | null {
        if (!v || !unitToggleActive) return v;
        const total = calculateTradeValue({driver: 'unit_price', quoteBaseQuantity: 1, quantity: quantityText, amount: '', unitPrice: fifteenDigits(v.amount)});
        return total === null ? v : {code: v.code, amount: total.result};
    }

    /** Convert a displayed amount back to per-unit (÷ quantity when in
     *  "Total" mode) — used before propagating any user-entered value, so
     *  `value`/`onChange` always deal in per-unit amounts. Exact quotient at 15 significant digits (DF-8). */
    function toPerUnitAmount(v: {code: string; amount: string} | null): {code: string; amount: string} | null {
        if (!v || !unitToggleActive) return v;
        const perUnit = calculateTradeValue({driver: 'amount', quoteBaseQuantity: 1, quantity: quantityText, amount: normalizeDecimalInput(v.amount), unitPrice: ''});
        return perUnit === null ? v : {code: v.code, amount: perUnit.result};
    }

    /** Two amounts as the same number, read at 15 significant digits (`0.50` and `0.5` are one value); a text that is
     *  no number is compared as it is. */
    function sameAmount(a: string, b: string): boolean {
        const read = (text: string): string => {
            const fitted = roundToSignificantDigits(normalizeDecimalInput(text));
            return fitted === null ? text : (decimalDigitCounts(fitted.value)?.stripped ?? fitted.value);
        };
        return read(a) === read(b);
    }

    /** What `CompactCashCell` actually renders — `value` converted for
     *  display per the current Total/Per-unit toggle. */
    let displayValue = $derived(toDisplayAmount(value));

    // Reset qualifying table visibility when mode switches to manual
    // Reset previewResult when switching to auto (stale data shouldn't show while awaiting re-validate)
    $effect(() => {
        if (mode === 'manual') showQualifying = false;
        if (mode === 'auto' && !externalResult) {
            previewResult = null;
            showQualifying = false;
        }
    });

    // NOTE: missing_pairs no longer forces manual — user stays in auto, sees error banner

    // =========================================================================
    // Derived
    // =========================================================================

    let isAuto = $derived(mode === 'auto');
    let hasMissingPairs = $derived((previewResult?.missing_pairs?.length ?? 0) > 0);
    let qualifyingCount = $derived(previewResult?.qualifying_txs?.length ?? 0);
    let maxFxStaleDays = $derived(previewResult?.qualifying_txs?.reduce((max, qtx) => Math.max(max, qtx.fx_info?.fx_days_back ?? 0), 0) ?? 0);
    let hasStaleFx = $derived(maxFxStaleDays > 5);
    // NOTE: hasMissingPairs no longer forces manual — only shows error banner
    let forcedManual = false; // kept for template compat, always false
    let hasAnyFxConversion = $derived(previewResult?.qualifying_txs?.some((q) => q.fx_info != null) ?? false);
    /** True when the user changed currency but the result hasn't caught up yet */
    let currencyPending = $derived(isAuto && wacCurrency != null && previewResult?.wac != null && previewResult.wac.code !== wacCurrency);

    // =========================================================================
    // External result sync — WAC data from validate response
    // =========================================================================

    $effect(() => {
        if (!externalResult) return;
        previewResult = {
            wac: externalResult.wac,
            qualifying_txs: (externalResult.qualifying_txs as any) ?? [],
            missing_pairs: externalResult.missing_pairs ?? [],
            asset_price: null,
            asset_price_stale: null,
            asset_price_missing: false,
        };
        loading = false;
        if (mode === 'auto' && externalResult.wac) {
            const next = externalResult.wac;
            if (!value || value.code !== next.code || value.amount !== next.amount) {
                onChange(next);
            }
        }
    });

    // =========================================================================
    // Toggle handlers
    // =========================================================================

    function setAutoMode() {
        onModeChange?.('auto');
        // If external result already has a value, apply it immediately
        if (externalResult?.wac) {
            const next = externalResult.wac;
            if (!value || value.code !== next.code || value.amount !== next.amount) {
                onChange(next);
            }
        }
    }

    function switchToManual() {
        onModeChange?.('manual');
    }

    /** Called when user types in the amount field — auto-switch to manual.
     *  In auto mode: currency change → WAC currency override; amount change → switch to manual.
     *
     *  `next` arrives in DISPLAY terms (total when the Total/Per-unit toggle
     *  is active, per-unit otherwise) since it comes straight from
     *  `CompactCashCell`, which is bound to `displayValue`. Converted back to
     *  per-unit immediately — every comparison/propagation below (and
     *  `value`/`onChange` in general) always deals in per-unit amounts. */
    function handleValueChange(rawNext: {code: string; amount: string} | null) {
        const next = toPerUnitAmount(rawNext);

        if (!next) {
            onChange(next);
            return;
        }

        if (mode === 'auto') {
            const prevCode = value?.code;
            // Currency changed (but only if we had a previous code) → WAC currency override (stay in auto)
            if (prevCode != null && next.code !== prevCode) {
                onCurrencyChange?.(next.code);
                return;
            }
            // Amount changed EFFECTIVELY → switch to manual
            // Compared in the cell's own terms, what the user sees (the total in "Total" mode): a blur without editing
            // emits what was shown, every decimal of it since DF-8, so a read at 15 significant digits makes it equal.
            if (sameAmount(displayValue?.amount ?? '', rawNext?.amount ?? '')) return;
            // User genuinely changed the amount → switch to manual and propagate
            onModeChange?.('manual');
            onChange(next);
            return;
        }
        onChange(next);
    }

    // =========================================================================
    // FX tooltip helpers
    // =========================================================================

    type QtxRow = WacPreviewResult['qualifying_txs'][number];

    /** The badge of a step's effect, as the backend names it (`WACQualifyingTX.effect`): any other value is read as `add_zero_cost`, the dilution. */
    const EFFECT_BADGES: Record<string, {labelKey: string; classes: string}> = {
        add: {labelKey: 'transactions.wacPreview.effect.add', classes: 'bg-lf-success-soft text-lf-success-on-soft'},
        reduce: {labelKey: 'transactions.wacPreview.effect.reduce', classes: 'bg-lf-warning-soft text-lf-warning-on-soft'},
        split_rescale: {labelKey: 'transactions.wacPreview.effect.splitRescale', classes: 'bg-lf-info-soft text-lf-info-on-soft'},
        add_zero_cost: {labelKey: 'transactions.wacPreview.effect.addZeroCost', classes: 'bg-lf-neutral text-lf-secondary'},
    };
    function effectBadge(effect: string): {labelKey: string; classes: string} {
        return EFFECT_BADGES[effect] ?? EFFECT_BADGES.add_zero_cost;
    }

    /** The fraction digits of a per-unit cost (C-97c): one under a cent keeps 4 significant digits instead of `0.00`. */
    function priceFractions(value: string, floorDecimals = 2): {minFraction: number; maxFraction: number} {
        const {min, max} = priceFractionDigits(value, {minDecimals: 2, floorDecimals});
        return {minFraction: min, maxFraction: max};
    }

    function buildFxTooltipHtml(qtx: QtxRow): string {
        if (!qtx.fx_info || !qtx.original_currency || !qtx.currency) return '';
        const rate = qtx.fx_rate_used ? formatPrice(qtx.fx_rate_used, {minDecimals: 4}) || '?' : '?';
        const fromHtml = formatCurrencyCodeHtml(qtx.original_currency);
        const toHtml = formatCurrencyCodeHtml(qtx.currency);
        const date = qtx.fx_info.fx_rate_date ?? '?';
        const days = qtx.fx_info.fx_days_back ?? 0;
        const daysLabel = days === 0 ? $t('transactions.wac.fxTooltipSameDay') || 'same day' : `${days} ${$t('transactions.wac.fxTooltipDaysBefore') || 'days before'}`;
        const dateColor = days > 0 ? 'text-lf-warning-on-inverse' : '';
        const staleNoteHtml = days > 5 ? `<br/><span class="text-lf-danger-on-inverse">⚠️ ${$t('transactions.wac.fxTooltipStale') || 'Rate not up to date'}</span>` : '';
        return `<b>FX:</b> 1 ${fromHtml} = ${rate} ${toHtml}<br/>📅 ${date} <span class="${dateColor}">(${daysLabel})</span>${staleNoteHtml}`;
    }

    function buildBadgeTooltipHtml(): string {
        const disclaimer = $t('transactions.wac.fxDisclaimer') || 'The FX rate used may differ from the one applied by your broker. Verify the average cost with your broker.';
        const pairs = [...new Set((previewResult?.qualifying_txs ?? []).filter((q) => q.original_currency && q.currency && q.original_currency !== q.currency).map((q) => formatCurrencyPairHtml(q.original_currency!, q.currency!, 'conversion')))];
        const pairsHtml = pairs.length > 0 ? `<br/><br/><b>${$t('transactions.wac.convertedPairs') || 'Converted pairs'}:</b><ul class="list-disc pl-4 mt-1">${pairs.map((p) => `<li>${p}</li>`).join('')}</ul>` : '';
        return `${disclaimer}${pairsHtml}`;
    }

    /** Unique stale pairs for the stale banner */
    let stalePairs = $derived([
        ...new Map(
            (previewResult?.qualifying_txs ?? [])
                .filter((q) => q.fx_info && (q.fx_info.fx_days_back ?? 0) > 5 && q.original_currency && q.currency)
                .map((q) => [`${q.original_currency}/${q.currency}`, {from: q.original_currency!, to: q.currency!, date: q.fx_info!.fx_rate_date ?? '?', days: q.fx_info!.fx_days_back ?? 0}] as const),
        ).values(),
    ]);
</script>

<!-- =========================================================================
     TEMPLATE
     ========================================================================= -->

<div class="flex flex-col gap-1.5" data-testid={testid}>
    <!-- Label row with toggle -->
    <div class="flex items-center gap-2">
        <span class="text-xs text-lf-muted whitespace-nowrap flex items-center gap-1">
            <ExplainLabel text={label ?? $t('transactions.form.costBasis')} help={labelTooltip ?? $t('transactions.costBasisOverride.tooltip')} testId="{testid}-help" />
            {#if hasAnyFxConversion}
                <Tooltip html={buildBadgeTooltipHtml()} position="top">
                    <span class="text-[9px] px-1 py-0.5 rounded bg-lf-info-soft text-lf-info-on-soft font-medium cursor-help">💱 FX</span>
                </Tooltip>
            {/if}
        </span>

        <!-- Toggle Auto/Manual — visible wherever the type may take the average cost -->
        {#if !disabled && autoAllowed}
            <!-- Auto / Manual: two exclusive values, radios in a named radiogroup (85 BTN-4). -->
            <div class="flex items-center gap-1 text-[10px] ml-auto" role="radiogroup" aria-label={label ?? $t('transactions.form.costBasis')} data-testid="{testid}-toggle">
                <button
                    type="button"
                    role="radio"
                    class="{RADIO} {isAuto && !forcedManual ? 'bg-lf-selected text-lf-link font-medium' : 'text-lf-muted hover:text-lf-secondary'}"
                    onclick={setAutoMode}
                    disabled={disabled || forcedManual}
                    aria-checked={isAuto && !forcedManual}
                    data-testid="{testid}-toggle-auto">{$t('transactions.wacPreview.toggleAuto')}{forcedManual ? ' ⚠️' : ''}</button
                >
                <span class="text-lf-muted" aria-hidden="true">|</span>
                <button type="button" role="radio" class="{RADIO} {!isAuto || forcedManual ? 'bg-lf-neutral text-lf-secondary font-medium' : 'text-lf-muted hover:text-lf-secondary'}" onclick={switchToManual} {disabled} aria-checked={!isAuto || forcedManual} data-testid="{testid}-toggle-manual"
                    >{$t('transactions.wacPreview.toggleManual')}</button
                >
            </div>
        {/if}
    </div>

    <!-- Toggle Total/Per-unit — governs how the amount below is interpreted.
         Always shown (even with quantity unavailable/0, where it's a no-op —
         see unitToggleActive) so its state persists across quantity edits. -->
    {#if !disabled}
        <!-- Total / Per unit: two exclusive values, radios in a named radiogroup (85 BTN-4). -->
        <div class="flex items-center gap-1 text-[10px]" role="radiogroup" aria-label={$t('transactions.wacPreview.unitModeLabel') ?? 'Show as:'} data-testid="{testid}-unit-toggle">
            <span class="text-lf-muted" aria-hidden="true">{$t('transactions.wacPreview.unitModeLabel') ?? 'Show as:'}</span>
            <button type="button" role="radio" class="{RADIO} {unitMode === 'total' ? 'bg-lf-selected text-lf-link font-medium' : 'text-lf-muted hover:text-lf-secondary'}" onclick={() => setUnitMode('total')} aria-checked={unitMode === 'total'} data-testid="{testid}-unit-toggle-total"
                >{$t('transactions.wacPreview.unitModeTotal') ?? 'Total'}</button
            >
            <span class="text-lf-muted" aria-hidden="true">|</span>
            <button type="button" role="radio" class="{RADIO} {unitMode === 'unit' ? 'bg-lf-neutral text-lf-secondary font-medium' : 'text-lf-muted hover:text-lf-secondary'}" onclick={() => setUnitMode('unit')} aria-checked={unitMode === 'unit'} data-testid="{testid}-unit-toggle-unit"
                >{$t('transactions.wacPreview.unitModePerUnit') ?? 'Per unit'}</button
            >
        </div>
    {/if}

    <!-- Input field -->
    <div class="flex items-center gap-2">
        <CompactCashCell value={displayValue} onChange={handleValueChange} signHint="positive" amountPlaceholder={isAuto ? ($t('transactions.wacPreview.placeholderAuto') ?? 'auto (⚡ Validate)') : '0.00'} {defaultCode} currencyDisabled={disabled} {disabled} testid="{testid}-input" />

        {#if loading}
            <span class="text-[10px] text-lf-muted animate-pulse" data-testid="{testid}-loading">
                {$t('transactions.wacPreview.calculating') ?? 'Calculating...'}
            </span>
        {/if}
    </div>

    <!-- Currency pending hint -->
    {#if currencyPending && !loading}
        <p class="text-[10px] text-lf-warning italic" data-testid="{testid}-currency-pending">
            ⏳ {$t('transactions.wacPreview.currencyChanged') ?? 'Currency changed — validating to update…'}
        </p>
    {/if}

    <!-- Auto mode: suggestion info + foldable qualifying panel -->
    {#if isAuto && previewResult && !hasMissingPairs && previewResult.wac}
        <div class="flex items-center gap-1 text-[10px] text-lf-muted" data-testid="{testid}-suggestion">
            <!-- R2 (85 BTN-9): the bulb sits in the button and its hint is the button's help: a rest or a long press shows it.
                 85 BTN-4: the standard Button, a disclosure (`expanded`) in the line's own size (`inline`). -->
            <Button
                label={$t('transactions.wacPreview.suggested') ?? 'Suggested WAC'}
                help={$t('transactions.wacPreview.validateToRecalculate') ?? 'Validate to recalculate the table'}
                variant="ghost"
                size="xs"
                inline
                wrap
                expanded={showQualifying}
                tipPosition="right"
                onclick={() => (showQualifying = !showQualifying)}
                data-testid="{testid}-show-qualifying"
            >
                {#snippet leading()}<Lightbulb size={12} class="text-lf-warning" />{/snippet}
                {$t('transactions.wacPreview.suggested') ?? 'Suggested WAC'}
                ({qualifyingCount}
                {$t('transactions.wacPreview.txsUsed') ?? 'transactions used'})
            </Button>
            <DocsLink path="financial-theory/technical-analysis/performance-metrics/weighted-average-cost/" label={$t('transactions.wacPreview.docsTooltip') ?? 'Learn how WAC (Weighted Average Cost) is calculated'} size={11} />
        </div>
    {:else if isAuto && !previewResult && !loading && !error}
        <!-- Auto mode: no result yet — hint to validate -->
        <div class="flex items-center gap-1 text-[10px] text-lf-muted" data-testid="{testid}-validate-hint">
            <Lightbulb size={12} class="text-lf-warning/70 shrink-0" />
            <span>{$t('transactions.wacPreview.validateHint') ?? 'Complete the fields and validate to calculate WAC'}</span>
        </div>
    {/if}

    <!-- Missing FX pairs error -->
    {#if hasMissingPairs}
        <div class="text-[10px] text-lf-warning-on-soft bg-lf-warning-soft rounded p-2" data-testid="{testid}-missing-pairs">
            <div class="flex items-center gap-1 font-medium mb-1">
                <AlertTriangle size={12} class="shrink-0" />
                <span>{$t('transactions.wacPreview.missingFx') ?? 'Cannot calculate WAC: missing FX rates'}</span>
                {#if onOpenFxSync}
                    <Button label={$t('common.syncFxRates') ?? 'Sync FX Rates'} icon={RefreshCw} variant="chip" tone="warning" size="xs" class="ml-auto" onclick={() => onOpenFxSync?.()} data-testid="{testid}-sync-fx-btn" />
                {/if}
            </div>
            <ul class="list-disc pl-4 space-y-0.5">
                {#each previewResult?.missing_pairs ?? [] as mp}
                    {@const pairStr = typeof mp === 'string' ? mp : mp.pair}
                    {@const dates = typeof mp === 'string' ? [] : (mp.dates ?? [])}
                    <li>
                        {@html formatPairSlugHtml(pairStr)} — {$t('transactions.wac.noRateAvailable') || 'no rate available'}
                        {#if dates.length > 0}
                            <span class="text-lf-muted">: {dates.join(', ')}</span>
                        {/if}
                    </li>
                {/each}
            </ul>
        </div>
    {/if}

    <!-- Error -->
    {#if error}
        <p class="text-[10px] text-lf-danger" data-testid="{testid}-error">{error}</p>
    {/if}

    <!-- FX staleness warning banner (above table) -->
    {#if hasStaleFx && isAuto && showQualifying}
        <div class="text-[10px] text-lf-warning-on-soft bg-lf-warning-soft rounded p-2 mt-1" data-testid="{testid}-fx-stale-banner">
            <div class="flex items-center gap-1 font-medium mb-1">
                <AlertTriangle size={10} class="shrink-0" />
                <span>{$t('transactions.wac.fxStaleBannerTitle') || 'FX conversions with stale rates'}</span>
            </div>
            <ul class="list-disc pl-4 space-y-0.5">
                {#each stalePairs as sp}
                    <li>{@html formatCurrencyPairHtml(sp.from, sp.to, 'conversion')} — {sp.date} ({sp.days}{$t('transactions.wac.fxDaysAgo') || 'd ago'})</li>
                {/each}
            </ul>
            <p class="mt-1.5 text-[9px] text-lf-warning/80 italic">{$t('transactions.wac.fxDisclaimer') || 'The FX rate used may differ from the one applied by your broker. Verify the average cost with your broker.'}</p>
        </div>
    {/if}

    <!-- Qualifying TXs table (expandable). Unit cost and running WAC are unit values: public (D5′-c). -->
    {#if !hideTable && showQualifying && previewResult?.qualifying_txs?.length}
        <div class="mt-1 max-h-40 w-0 min-w-full overflow-x-auto overflow-y-auto border border-lf-subtle rounded text-[10px] scrollbar-thin" data-testid="{testid}-qualifying-table">
            <table class="w-max min-w-full">
                <thead class="bg-lf-panel sticky top-0">
                    <tr>
                        <th class="px-2 py-1 text-left min-w-[28px]">#</th>
                        <th class="px-2 py-1 text-left min-w-[120px]">{$t('common.type')}</th>
                        <th class="px-2 py-1 text-left min-w-[90px]">{$t('common.date')}</th>
                        <th class="px-2 py-1 text-center min-w-[35px]">{$t('transactions.table.quantity')}</th>
                        <th class="px-2 py-1 text-center min-w-[120px]">{$t('transactions.wacPreview.unitCost') ?? 'Unit'}</th>
                        <th class="px-2 py-1 text-right min-w-[110px]">{$t('transactions.wacPreview.effectLabel') ?? 'Effect'}</th>
                        <th class="px-2 py-1 text-left min-w-[80px]">{$t('transactions.wacPreview.columnWac') ?? 'WAC'}</th>
                    </tr>
                </thead>
                <tbody>
                    {#each previewResult.qualifying_txs as qtx}
                        {@const isPending = qtx.tx_id == null || qtx.is_pending || (pendingTxIds != null && qtx.tx_id != null && pendingTxIds.has(qtx.tx_id))}
                        {@const pendingType = qtx.pending_op === 'update' ? 'update' : pendingTxIds != null && qtx.tx_id != null && pendingTxIds.has(qtx.tx_id) ? 'create' : 'create'}
                        {@const badge = effectBadge(qtx.effect)}
                        <!-- colour: closest role, to review: the pending row and its dot were indigo; info tint and text; the effect badge below: add success, reduce warning, split adjustment info, dilution neutral -->
                        <tr class="border-t border-lf-subtle {isPending ? 'bg-lf-info-soft/50' : ''}">
                            <td class="px-2 py-0.5">
                                {#if isPending}
                                    <Tooltip text={$t(pendingType === 'update' ? 'transactions.wacPreview.pendingEdit' : 'transactions.wacPreview.pendingCreate')} position="right">
                                        <span class="cursor-help text-lf-info" data-testid="{testid}-pending-dot">●</span>
                                    </Tooltip>
                                {:else}
                                    {qtx.tx_id}
                                {/if}
                            </td>
                            <td class="px-2 py-0.5">
                                <span class="inline-flex items-center gap-1">
                                    {#if getTransactionTypeIconUrl(qtx.type)}
                                        <img src={getTransactionTypeIconUrl(qtx.type)} alt="" class="w-3 h-3 object-contain" />
                                    {/if}
                                    <span>{$t(`transactions.types.${qtx.type}`) ?? qtx.type}</span>
                                </span>
                            </td>
                            <td class="px-2 py-0.5">{qtx.date}</td>
                            <td class="px-2 py-0.5 text-right font-mono">{formatExactDecimal(qtx.quantity, {maxFrac: 10})}</td>
                            <td class="px-2 py-0.5 text-right font-mono">
                                {#if qtx.original_unit_cost && qtx.original_currency && qtx.currency && qtx.original_currency !== qtx.currency}
                                    <Tooltip html={buildFxTooltipHtml(qtx)} position="bottom">
                                        <span class="cursor-help">
                                            {formatCurrencyAmountPlain(parseFloat(qtx.original_unit_cost), qtx.original_currency, {...priceFractions(qtx.original_unit_cost), sensitivity: 'public'})} → {qtx.unit_cost && qtx.currency
                                                ? formatCurrencyAmountPlain(parseFloat(qtx.unit_cost), qtx.currency, {...priceFractions(qtx.unit_cost), sensitivity: 'public'})
                                                : '?'}
                                            {#if qtx.fx_info && (qtx.fx_info.fx_days_back ?? 0) > 5}
                                                <span class="text-lf-warning ml-0.5">⚠️</span>
                                            {/if}
                                        </span>
                                    </Tooltip>
                                {:else}
                                    {qtx.unit_cost && qtx.currency ? formatCurrencyAmountPlain(parseFloat(qtx.unit_cost), qtx.currency, {...priceFractions(qtx.unit_cost), sensitivity: 'public'}) : qtx.unit_cost ? formatPrice(qtx.unit_cost) || '—' : '—'}
                                {/if}
                            </td>
                            <td class="px-2 py-0.5 text-right">
                                <span class="inline-block px-1 rounded text-[9px] {badge.classes}">{$t(badge.labelKey)}</span>
                            </td>
                            <td class="px-2 py-0.5 text-left font-mono"
                                >{qtx.running_wac && qtx.currency ? formatCurrencyAmountPlain(parseFloat(qtx.running_wac), qtx.currency, {...priceFractions(qtx.running_wac, 4), sensitivity: 'public'}) : qtx.running_wac ? formatPrice(qtx.running_wac, {floorDecimals: 4}) || '—' : '—'}</td
                            >
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>
    {/if}
</div>
