<!--
  TxFormSingleSection — the single-row form: date, type, quantity and cash, asset, broker, and the cost basis of an adjustment.

  Cut from TransactionFormModal.svelte (FE8a): the modal owns the state and the handlers; this
  section reads them as props, writes the bound ones back, and calls the handlers.
-->
<script lang="ts">
    import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
    import {_ as t} from '$lib/i18n';
    import TxFormAssetField from '$lib/features/transactions/form/TxFormAssetField.svelte';
    import BrokerSearchSelect from '$lib/components/ui/select/BrokerSearchSelect.svelte';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import SingleDatePicker from '$lib/components/ui/date/SingleDatePicker.svelte';
    import ExactQuantityInput from '$lib/components/ui/input/ExactQuantityInput.svelte';
    import TxEntryModeToggle from '$lib/features/transactions/form/TxEntryModeToggle.svelte';
    import TxCashDerived from '$lib/features/transactions/form/TxCashDerived.svelte';
    import {type TradeAmountDriver} from '$lib/features/transactions/form/txTradeAmount';
    import TxCellMark from '$lib/features/transactions/form/TxCellMark.svelte';
    import type {TxFormCell, TxFormCheckKind} from '$lib/features/transactions/form/txFormChecks';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CompactCashCell from '$lib/features/transactions/form/CompactCashCell.svelte';
    import TransactionTypeSearchSelect from '../TransactionTypeSearchSelect.svelte';
    import WacPreviewSection from '../wac/WacPreviewSection.svelte';
    import {getAssetInfo} from '$lib/stores/reference/assetStore';
    import {getTransactionTypeIconUrl, type PairFormLayout, type TransactionTypeCode, getTypeRule} from '$lib/features/transactions/transactionTypeStore';
    import {exactDecimalSign} from '$lib/features/transactions/txPayloadHelpers';
    import {exceedsSignificantDigits, NO_DECIMAL_CAP, REAL_SIGNIFICANT_DIGITS} from '$lib/utils/core/parseDecimalInput';
    import {guideAnchor} from '$lib/features/onboarding/guideAnchors.svelte';
    import type {BrokerInfo} from '$lib/stores/reference/brokerStore';
    import type {FormDraft, TxFormWacResult} from './txFormTypes';

    interface Props {
        open: boolean;
        openKey: number;
        pendingTxIds: Set<number> | null;
        costBasisMode: 'auto' | 'manual';
        createAssetOpen: boolean;
        createBrokerOpen: boolean;
        /** BRK-2: false until the Broker list is read, so no picker offers a new Broker over an unread list. */
        canCreateBroker: boolean;
        draft: FormDraft;
        wacCurrencyHint: string | null;
        allowedTypes: TransactionTypeCode[] | undefined;
        autocompleteNonce: string;
        brokerIdValue: number | null;
        rowSaved: boolean;
        /** 66 TL-12: raised when a change was refused: the selects keep a value of their own, so they are drawn again. */
        revertSeq?: number;
        /** Project 66 (TL-3b): the row is in an all-new group of the Bulk — broker and asset change on every row of it. */
        groupSync?: boolean;
        brokerImmutable: boolean;
        brokers: BrokerInfo[];
        brokersForSelect: Array<{id: number; name: string; icon_url?: string | null}>;
        cashHint: string;
        cashLabel: string;
        displayedCostBasis: {code: string; amount: string} | null;
        externalWacResult: TxFormWacResult | null;
        isReadonly: boolean;
        pairLayout: PairFormLayout | null;
        qtyHint: string;
        qtyLabel: string;
        quantityHintId: string;
        quantityInputId: string;
        quantityInputSignRule: 'positive' | 'nonzero' | 'zero' | 'any';
        /** V-37b: the cells «Validate now» found wrong, and why. */
        markedCells: Partial<Record<TxFormCell, TxFormCheckKind>>;
        /** #47, FB-16: the «Total / Unit price» selector and the other value, for a BUY, a SELL and any single type with a quantity and an amount. */
        showTradePrice: boolean;
        /** How the number in the amount field is read. */
        entryMode: TradeAmountDriver;
        /** What the amount field shows: the total, or the unit price while the number is read as one. */
        cashCellValue: {code: string; amount: string} | null;
        /** The other value, shown in place of the sign hint; `null` when there is nothing to calculate. */
        derivedCash: {mode: 'total' | 'unit_price'; value: string; base: number} | null;
        onEntryModeChange: (mode: TradeAmountDriver) => void;
        onCashInput: (value: {code: string; amount: string} | null) => void;
        rule: ReturnType<typeof getTypeRule>;
        showCostBasisField: boolean;
        /** The day of the close the shown value on receipt comes from, while it is the price history's suggestion (a
         *  REWARD, project 79); null once the user changes it or when there is none. */
        rewardValueDate?: string | null;
        /** The day whose close the link under the value brings back: set while the user's own value differs from it (86). */
        rewardCloseDate?: string | null;
        onUseRewardClose?: () => void;
        typeImmutable: boolean;
        wacAvailableCurrencies: string[];
        handleSyncFx: () => Promise<void>;
        onCostBasisChange: (next: {code: string; amount: string} | null) => void;
        onDateMainValidityChange: (state: {valid: boolean}) => void;
        onQuantityValidityChange: (state: {valid: boolean}) => void;
        onWacCurrencyChange: (code: string) => void;
        setAsset: (v: number | null) => void;
        setBroker: (v: number) => void;
        setCash: (v: {code: string; amount: string} | null) => void;
        setDate: (v: string) => void;
        setQuantity: (v: string) => void;
        setType: (v: string) => void;
    }

    let {
        open,
        openKey,
        pendingTxIds,
        costBasisMode = $bindable(),
        createAssetOpen = $bindable(),
        createBrokerOpen = $bindable(),
        canCreateBroker,
        draft = $bindable(),
        wacCurrencyHint,
        allowedTypes,
        autocompleteNonce,
        brokerIdValue,
        rowSaved,
        revertSeq = 0,
        groupSync = false,
        brokerImmutable,
        brokers,
        brokersForSelect,
        cashHint: cashHintProp,
        cashLabel,
        displayedCostBasis,
        externalWacResult,
        isReadonly,
        pairLayout,
        qtyHint: qtyHintProp,
        qtyLabel,
        quantityHintId,
        quantityInputId,
        quantityInputSignRule,
        markedCells,
        showTradePrice,
        entryMode,
        cashCellValue,
        derivedCash,
        onEntryModeChange,
        onCashInput,
        rule,
        showCostBasisField,
        rewardValueDate = null,
        rewardCloseDate = null,
        onUseRewardClose,
        typeImmutable,
        wacAvailableCurrencies,
        handleSyncFx,
        onCostBasisChange,
        onDateMainValidityChange,
        onQuantityValidityChange,
        onWacCurrencyChange,
        setAsset,
        setBroker,
        setCash,
        setDate,
        setQuantity,
        setType,
    }: Props = $props();

    /** P-18 (66 TL-1d): the sign hints are an instruction for typing; a read-only form has nothing to type. */
    let qtyHint = $derived(isReadonly ? '' : qtyHintProp);
    let cashHint = $derived(isReadonly ? '' : cashHintProp);

    // B-48: the reason a quantity or a cash amount past the significant digits is refused, said under the field.
    // P-18 (66 TL-1d): no error under a field of a read-only form.
    let quantitySignificantError = $derived(!isReadonly && exceedsSignificantDigits(draft.quantity, REAL_SIGNIFICANT_DIGITS));
    let cashSignificantError = $derived(!isReadonly && exceedsSignificantDigits(showTradePrice ? cashCellValue?.amount : draft.cash?.amount, REAL_SIGNIFICANT_DIGITS));
</script>

<!-- Required section -->
<!-- min-w-0: a fieldset's default min-inline-size is min-content, so the asset's one-line label would widen it past a phone (TL-1). -->
<fieldset class="min-w-0 border border-lf-subtle rounded-lg p-4" data-testid="tx-form-required" use:guideAnchor={'transaction.create.amounts'}>
    <legend class="text-xs font-semibold uppercase tracking-wide text-lf-muted px-1">{$t('transactions.form.sectionRequired')}</legend>

    <!-- Reordered to match table column order (Bugfix-1 §U5):
         Date → Type → Quantity → Cash → Asset → Broker.
         Bugfix-5 §U21: Date+Type are kept in a 2-col mini-grid
         even on mobile (always-on, never wraps to 1-col); Qty/Cash
         get their own sub-grid that collapses to a single
         full-width Cash row when the type forces quantity=0. -->
    <!-- P-18 (66 TL-1d): one column below `sm`, as the Quantity + Cash grid below — at 16px (the zoom guard of app.css)
         the date does not fit half a phone. -->
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
        <!-- Date -->
        <div class="flex flex-col gap-1" data-testid="tx-form-date-wrap">
            <span class="text-xs text-lf-muted">{$t('common.date')}</span>
            {#if isReadonly}
                <div class="px-3 py-2 bg-lf-panel border border-lf-subtle rounded-lg text-sm text-lf-secondary" data-testid="tx-form-date-readonly">{draft.date || '—'}</div>
            {:else}
                <TxCellMark cell="date" marks={markedCells}><SingleDatePicker bind:value={draft.date} label="" inputStyle={true} onchange={(d) => setDate(d)} onvaliditychange={onDateMainValidityChange} /></TxCellMark>
            {/if}
        </div>

        <!-- Type -->
        <div class="flex flex-col gap-1" data-testid="tx-form-type-wrap" use:guideAnchor={'transaction.create.basics'}>
            <span class="text-xs text-lf-muted">{$t('common.type')}</span>
            {#if typeImmutable}
                <!-- Bugfix-4 §U17 + Bugfix-5 §U22: render the
                     readonly type as a plain inline [icon] [name]
                     row matching the table cell rendering — icon
                     enlarged (w-6 h-6) so it stays legible
                     alongside the other selectors. -->
                <div class="flex items-center gap-2 px-3 py-2 bg-lf-panel border border-lf-subtle rounded-lg text-sm text-lf-secondary" data-testid="tx-form-type-readonly">
                    <img
                        src={getTransactionTypeIconUrl(draft.type)}
                        alt=""
                        class="w-6 h-6 object-contain shrink-0"
                        onerror={(e) => {
                            const el = e.currentTarget;
                            if (el instanceof HTMLImageElement) el.style.display = 'none';
                        }}
                    />
                    <span class="font-medium">{transactionTypeName($t, draft.type)}</span>
                </div>
            {:else}
                {#key revertSeq}
                    <TransactionTypeSearchSelect value={draft.type} onchange={(v) => setType(v)} disabled={isReadonly} types={allowedTypes} compact testid="tx-form-type" />
                {/key}
            {/if}
        </div>
    </div>

    <!-- Quantity + Cash sub-grid.
         Symmetric visibility: forbidden fields disappear entirely,
         the remaining field takes full width (col-span-2). -->
    <div class="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
        {#if rule.quantityMode !== 'forbidden' && rule.cashField !== 'forbidden'}
            <!-- Both visible: 2-col layout -->
            <div class="flex flex-col gap-1" data-testid="tx-form-quantity-wrap">
                <span class="text-xs text-lf-muted">
                    {$t('transactions.table.quantity')}{#if qtyLabel}
                        <span class="text-lf-warning">{qtyLabel}</span>{/if}
                </span>
                <TxCellMark cell="quantity" marks={markedCells}
                    ><ExactQuantityInput
                        value={draft.quantity}
                        onchange={setQuantity}
                        onvaliditychange={onQuantityValidityChange}
                        step="1"
                        maxIntegerDigits={15}
                        maxFractionDigits={NO_DECIMAL_CAP}
                        maxSignificantDigits={REAL_SIGNIFICANT_DIGITS}
                        allowNegative
                        signRule={quantityInputSignRule}
                        resetKey={`${open}:${openKey ?? 0}`}
                        id={quantityInputId}
                        name="qty-{autocompleteNonce}"
                        placeholder="0"
                        ariaLabel={$t('transactions.table.quantity')}
                        ariaDescribedby={qtyHint ? quantityHintId : undefined}
                        ariaErrormessage={quantitySignificantError ? `${quantityInputId}-significant-error` : undefined}
                        className="qty-input !rounded-lg !px-3 !py-2 text-right tabular-nums focus:!ring-2 focus:!ring-lf-focus/30"
                        disabled={isReadonly}
                        testid="tx-form-quantity"
                    /></TxCellMark
                >
                {#if quantitySignificantError}
                    <p id="{quantityInputId}-significant-error" class="mt-1 text-xs text-lf-danger" data-testid="tx-form-quantity-significant-error">{$t('transactions.errors.significantDigitsExceeded', {values: {max: REAL_SIGNIFICANT_DIGITS}})}</p>
                {/if}
                {#if qtyHint}
                    <span id={quantityHintId} class="text-[10px] text-lf-muted">{qtyHint}</span>
                {/if}
            </div>
            <div class="flex flex-col gap-1" data-testid="tx-form-cash-wrap">
                <span class="flex items-center justify-between gap-2 text-xs text-lf-muted">
                    <span>
                        {$t('transactions.table.cash')}{rule.cashField === 'required' ? ' *' : ''}{#if cashLabel}
                            <span class="text-lf-warning">{cashLabel}</span>{/if}
                    </span>
                    {#if showTradePrice && !isReadonly}
                        <TxEntryModeToggle mode={entryMode} onModeChange={onEntryModeChange} />
                    {/if}
                </span>
                <TxCellMark cell="cash" marks={markedCells}
                    ><CompactCashCell
                        value={showTradePrice ? cashCellValue : draft.cash}
                        onChange={showTradePrice ? onCashInput : setCash}
                        signHint={rule.cashSign}
                        disabled={isReadonly}
                        testid="tx-form-cash"
                        defaultCode={(draft.asset_id != null && getAssetInfo(draft.asset_id)?.currency) || 'EUR'}
                        originalCurrency={draft.asset_id != null ? getAssetInfo(draft.asset_id)?.currency : undefined}
                        maxSignificantDigits={REAL_SIGNIFICANT_DIGITS}
                    /></TxCellMark
                >
                {#if cashSignificantError}
                    <p class="mt-1 text-xs text-lf-danger" data-testid="tx-form-cash-significant-error">{$t('transactions.errors.significantDigitsExceeded', {values: {max: REAL_SIGNIFICANT_DIGITS}})}</p>
                {/if}
                {#if showTradePrice && derivedCash}
                    <TxCashDerived mode={derivedCash.mode} value={derivedCash.value} base={derivedCash.base} currency={cashCellValue?.code} />
                {:else if cashHint}
                    <span class="text-[10px] text-lf-muted" data-testid="tx-form-cash-hint">{cashHint}</span>
                {/if}
            </div>
        {:else if rule.quantityMode !== 'forbidden'}
            <!-- Only quantity visible (cash forbidden) → full width -->
            <div class="flex flex-col gap-1 col-span-2" data-testid="tx-form-quantity-wrap">
                <span class="text-xs text-lf-muted">
                    {$t('transactions.table.quantity')}{#if qtyLabel}
                        <span class="text-lf-warning">{qtyLabel}</span>{/if}
                </span>
                <TxCellMark cell="quantity" marks={markedCells}
                    ><ExactQuantityInput
                        value={draft.quantity}
                        onchange={setQuantity}
                        onvaliditychange={onQuantityValidityChange}
                        step="1"
                        maxIntegerDigits={15}
                        maxFractionDigits={NO_DECIMAL_CAP}
                        maxSignificantDigits={REAL_SIGNIFICANT_DIGITS}
                        allowNegative
                        signRule={quantityInputSignRule}
                        resetKey={`${open}:${openKey ?? 0}`}
                        id={quantityInputId}
                        name="qty-{autocompleteNonce}"
                        placeholder="0"
                        ariaLabel={$t('transactions.table.quantity')}
                        ariaDescribedby={qtyHint ? quantityHintId : undefined}
                        ariaErrormessage={quantitySignificantError ? `${quantityInputId}-significant-error` : undefined}
                        className="qty-input !rounded-lg !px-3 !py-2 text-right tabular-nums focus:!ring-2 focus:!ring-lf-focus/30"
                        disabled={isReadonly}
                        testid="tx-form-quantity"
                    /></TxCellMark
                >
                {#if quantitySignificantError}
                    <p id="{quantityInputId}-significant-error" class="mt-1 text-xs text-lf-danger" data-testid="tx-form-quantity-significant-error">{$t('transactions.errors.significantDigitsExceeded', {values: {max: REAL_SIGNIFICANT_DIGITS}})}</p>
                {/if}
                {#if qtyHint}
                    <span id={quantityHintId} class="text-[10px] text-lf-muted">{qtyHint}</span>
                {/if}
            </div>
        {:else if rule.cashField !== 'forbidden'}
            <!-- Only cash visible (quantity forbidden) → full width -->
            <div class="flex flex-col gap-1 col-span-2" data-testid="tx-form-cash-wrap">
                <span class="text-xs text-lf-muted flex items-center gap-2">
                    {$t('transactions.table.cash')}{rule.cashField === 'required' ? ' *' : ''}{#if cashLabel}
                        <span class="text-lf-warning">{cashLabel}</span>{/if}
                </span>
                <TxCellMark cell="cash" marks={markedCells}
                    ><CompactCashCell
                        value={draft.cash}
                        onChange={setCash}
                        signHint={rule.cashSign}
                        disabled={isReadonly}
                        testid="tx-form-cash"
                        defaultCode={(draft.asset_id != null && getAssetInfo(draft.asset_id)?.currency) || 'EUR'}
                        originalCurrency={draft.asset_id != null ? getAssetInfo(draft.asset_id)?.currency : undefined}
                        maxSignificantDigits={REAL_SIGNIFICANT_DIGITS}
                    /></TxCellMark
                >
                {#if cashSignificantError}
                    <p class="mt-1 text-xs text-lf-danger" data-testid="tx-form-cash-significant-error">{$t('transactions.errors.significantDigitsExceeded', {values: {max: REAL_SIGNIFICANT_DIGITS}})}</p>
                {/if}
                {#if cashHint}
                    <span class="text-[10px] text-lf-muted" data-testid="tx-form-cash-hint">{cashHint}</span>
                {/if}
                <span class="text-[10px] text-lf-muted italic">💡 {$t('transactions.form.cashLabelTotal')}</span>
            </div>
        {/if}
        <!-- Both forbidden: nothing rendered (no current type uses this) -->
    </div>

    <!-- Asset (full width) -->
    {#if rule.assetField !== 'forbidden'}
        <div class="mt-3 flex flex-col gap-1" data-testid="tx-form-asset-wrap">
            <span class="text-xs text-lf-muted"
                >{$t('common.asset')}{rule.assetField === 'required' ? ' *' : ''}{#if rule.assetField === 'optional'}
                    <span class="text-lf-muted italic">({$t('common.optional')})</span>{/if}</span
            >
            {#key revertSeq}
                <TxCellMark cell="asset" marks={markedCells}><TxFormAssetField value={draft.asset_id} disabled={isReadonly || rowSaved} onchange={setAsset} onCreateNew={isReadonly || rowSaved ? undefined : () => (createAssetOpen = true)} /></TxCellMark>
            {/key}
        </div>
    {/if}

    <!-- Broker (full width, last) -->
    <div class="mt-3 flex flex-col gap-1" data-testid="tx-form-broker-wrap">
        <span class="text-xs text-lf-muted">{$t('transactions.table.broker')}</span>
        {#if brokerImmutable}
            {@const b = brokers.find((br) => br.id === draft.broker_id)}
            <!-- Bugfix-4 §U19: readonly broker also shows the icon
                 (parity with the editable BrokerSearchSelect). -->
            <div class="flex items-center gap-2 px-3 py-2 bg-lf-panel border border-lf-subtle rounded-lg text-sm text-lf-secondary" data-testid="tx-form-broker-readonly">
                <BrokerIcon brokerId={b?.id ?? null} iconUrl={b?.icon_url ?? null} portalIconUrl={b?.portal_icon_url ?? null} pluginCode={b?.default_import_plugin ?? null} altText={b?.name ?? ''} size="sm" />
                <span class="font-medium">{b?.name ?? `#${draft.broker_id}`}</span>
            </div>
        {:else}
            {#key revertSeq}
                <TxCellMark cell="broker" marks={markedCells}
                    ><BrokerSearchSelect brokers={brokersForSelect} value={brokerIdValue} onchange={(id) => setBroker(id ?? 0)} createLabel={$t('common.createNew') || 'Create new'} onCreateNew={canCreateBroker ? () => (createBrokerOpen = true) : undefined} /></TxCellMark
                >
            {/key}
        {/if}
        {#if groupSync}
            <span class="text-[11px] text-lf-muted italic" data-testid="tx-form-group-sync-hint">💡 {$t('transactions.form.groupSyncHint')}</span>
        {/if}
    </div>

    <!-- Cost basis override — shown inline for a standalone type whose incoming units carry one (ADJUSTMENT, REWARD:
         `required_qty_pos` in the type table), inside the fieldset = mandatory section -->
    {#if !pairLayout && rule.costBasisMode === 'required_qty_pos' && showCostBasisField}
        <div class="mt-3" data-testid="tx-form-cost-basis-inline">
            <WacPreviewSection
                value={displayedCostBasis}
                onChange={onCostBasisChange}
                mode={costBasisMode}
                autoAllowed={rule.costBasisAuto}
                label={draft.type === 'REWARD' ? $t('transactions.costBasisOverride.rewardLabel') || 'Value on receipt' : null}
                labelTooltip={draft.type === 'REWARD' ? $t('transactions.costBasisOverride.rewardTooltip') || 'The value of these units on the day you received them: it is both the income of the reward and the cost of the lot it opens.' : null}
                defaultCode={draft.cash?.code ?? 'EUR'}
                disabled={isReadonly}
                hideTable={isReadonly}
                testid="tx-form-cost-basis"
                senderBrokerId={draft.broker_id}
                assetId={draft.asset_id}
                txDate={draft.date}
                onModeChange={(m) => (costBasisMode = m)}
                externalResult={externalWacResult}
                {pendingTxIds}
                wacCurrency={wacCurrencyHint}
                onCurrencyChange={onWacCurrencyChange}
                availableCurrencies={wacAvailableCurrencies}
                onOpenFxSync={handleSyncFx}
                quantity={draft.quantity}
            />
            {#if (exactDecimalSign(draft.quantity) ?? 0) > 0 && costBasisMode !== 'auto' && !draft.cost_basis_override?.amount?.trim()}
                <p class="text-xs text-lf-warning mt-1" data-testid="tx-form-cost-basis-warning">
                    {#if draft.type === 'REWARD'}
                        {$t('transactions.costBasisOverride.warningReward') || "The value on receipt is empty: the reward can't be saved without it. Enter what these units were worth on the day you received them; 0 if you count them at no cost."}
                    {:else}
                        {$t('transactions.costBasisOverride.warningAdjustment') ||
                            "The manual cost basis is empty: the transaction can't be saved without it. Enter what these units cost you: 0 for the new shares of a stock split. For a gift, enter 0, or what the donor paid for them: that keeps the weighted average cost, and the gain you may be taxed on, closer to the real ones."}
                    {/if}
                </p>
            {:else if draft.type === 'REWARD' && rewardValueDate}
                <p class="text-xs text-lf-muted mt-1" data-testid="tx-form-reward-value-from-history" data-date={rewardValueDate}>
                    {$t('transactions.costBasisOverride.rewardFromHistory', {values: {date: rewardValueDate}}) || `From the price history: the close of ${rewardValueDate}. Change it if the platform shows another value.`}
                </p>
            {/if}
            {#if rewardCloseDate}
                <Button label={$t('transactions.costBasisOverride.rewardUseClose', {values: {date: rewardCloseDate}})} variant="link" size="sm" class="mt-1" onclick={onUseRewardClose} data-testid="tx-form-reward-use-close" data-date={rewardCloseDate} />
            {/if}
        </div>
    {/if}
</fieldset>
