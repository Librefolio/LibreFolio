<!--
  The Tax step (F3b of project 67, the Rebalancer, only with «Invest and sell»): how to estimate the tax on the plan's
  sales. The page computes no tax: it collects facts the backend reads (contract §5.4).

  - Who pays it, Broker by Broker: the regime of each selling Broker, «Declarative» shown as the default when none is
    chosen; «Edit» opens the Broker window on it, the only place where it is chosen.
  - How gains and losses offset: «No offsetting» (the default) or «Custom», with baskets, the basket of each Asset's gains
    and losses, and the losses of earlier years, per Broker that withholds and once for all the others.
  - Per Asset, the rate (26 % prefilled) and the foreign withholding, in both cases. «Apply to all», top right of the
    section (R2 of release 1.5), has one row per item, each empty at first: an empty row changes nothing; a filled one is
    written on every Asset, and says first how many rows change.

  With no sale route there is nothing to fill: one line says the plan will not sell. Losses are personal: with privacy on
  their fields give way to the masked amount.
-->
<script lang="ts">
    import {MediaQuery} from 'svelte/reactivity';
    import {tick} from 'svelte';
    import {Pencil, Plus, Trash2} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {ColumnDef} from '$lib/components/table/types';
    import ChoiceCards from '$lib/features/brokers/profile/ChoiceCards.svelte';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {canonicalInput, compareDecimal} from '$lib/utils/core/exactDecimal';
    import type {DraftAsset, PlannerDraft, TaxRateField} from '../draft.svelte';
    import {formatPlannerMoneyPlain} from '../format';
    import CurrencyCode from '../shared/CurrencyCode.svelte';
    import PlannerBrokerIcon from '../shared/PlannerBrokerIcon.svelte';
    import PlannerDialog from '../shared/PlannerDialog.svelte';
    import TaxRateCell from '../shared/TaxRateCell.svelte';
    import {getPlannerProfile, storageKey, testId} from '../profile';
    import {CARD, HINT, HOLD, INPUT, LABEL_ROW, NOTICE, SECTION_TITLE} from '../ui';
    import BrokerEditor from './BrokerEditor.svelte';

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();
    const KEY = 'tools.portfolioRebalancer.planner.tax';
    /** The option of a basket select that means no basket; basket keys are `basket:N`. */
    const NONE = 'none';

    let {draft}: {draft: PlannerDraft} = $props();

    const phone = new MediaQuery('max-width: 768px');
    const tax = $derived(draft.data.tax);
    const custom = $derived(tax.preset === 'custom');
    const currency = $derived(draft.data.valuationCurrency);

    let editingBroker = $state<string | null>(null);

    /** The items «Apply to all» writes, one row of its window each; a new one is one more line here. */
    const APPLY_ITEMS: {field: TaxRateField; label: string; testid: string}[] = [
        {field: 'ratePercent', label: `${KEY}.columns.rate`, testid: testId('tax-apply-rate', profile)},
        {field: 'withholdingPercent', label: `${KEY}.columns.withholding`, testid: testId('tax-apply-withholding', profile)},
    ];
    const emptyApply = (): Record<TaxRateField, string> => ({ratePercent: '', withholdingPercent: ''});

    let applyOpen = $state(false);
    let applyValues = $state(emptyApply());
    /** Per row: empty (changes nothing), not a rate from 0 to 100 (no count), or the rows it changes. */
    const applyRows = $derived(
        APPLY_ITEMS.map((item) => {
            const text = applyValues[item.field];
            const empty = text.trim() === '';
            const rate = canonicalInput(text);
            const valid = !empty && rate !== null && compareDecimal(rate, '100') !== 1;
            return {...item, text, empty, valid, changes: valid ? draft.rateChanges(item.field, text) : {changing: 0, typed: 0}};
        }),
    );
    const applicable = $derived(applyRows.every((row) => row.empty || row.valid) && applyRows.some((row) => row.changes.changing > 0));

    function openApply(): void {
        applyValues = emptyApply();
        applyOpen = true;
    }

    function apply(): void {
        for (const row of applyRows) if (row.valid) draft.applyTaxRate(row.field, row.text);
        applyOpen = false;
    }

    function regimeText(regime: string | null | undefined): string {
        return regime === 'administered' ? $t('brokers.operatingProfile.taxAdministered') : $t('brokers.operatingProfile.taxDeclarative');
    }

    function scopeName(scope: string): string {
        return scope === 'declared' ? $t(`${KEY}.carriedDeclared`) : (draft.broker(scope)?.name ?? scope);
    }

    const basketOptions = $derived([{value: NONE, label: $t(`${KEY}.noBasket`)}, ...tax.baskets.map((basket) => ({value: basket.key, label: basket.name.trim() || '—'}))]);

    function basketColumn(side: 'gainBasket' | 'lossBasket', id: string, header: () => string): ColumnDef<DraftAsset> {
        return {
            id,
            header,
            type: 'custom',
            sortable: false,
            filterable: false,
            minWidth: 160,
            cell: (asset) => ({
                type: 'editable-select',
                value: draft.assetTax(asset.key)[side] ?? NONE,
                options: basketOptions,
                testId: testId(side === 'gainBasket' ? 'tax-gain-basket' : 'tax-loss-basket', profile),
                onchange: (next) => {
                    const basket = next === NONE ? null : next;
                    draft.setAssetTax(asset.key, side === 'gainBasket' ? {gainBasket: basket} : {lossBasket: basket});
                },
            }),
        };
    }

    function rateColumn(id: string, field: 'ratePercent' | 'withholdingPercent', header: () => string): ColumnDef<DraftAsset> {
        return {
            id,
            header,
            type: 'custom',
            sortable: false,
            filterable: false,
            align: 'right',
            width: 150,
            minWidth: 130,
            cell: (asset) => ({type: 'custom', component: TaxRateCell, props: {draft, assetKey: asset.key, field, label: `${header()} · ${asset.name}`}}),
        };
    }

    const columns = $derived.by((): ColumnDef<DraftAsset>[] => [
        {
            id: 'asset',
            header: () => $t(`${KEY}.columns.asset`),
            type: 'text',
            sortable: false,
            filterable: false,
            minWidth: phone.current ? 100 : 180,
            getValue: (asset) => asset.name,
            cell: (asset) => asset.ticker.trim() || asset.name,
        },
        ...(custom ? [basketColumn('gainBasket', 'gain', () => $t(`${KEY}.columns.gain`)), basketColumn('lossBasket', 'loss', () => $t(`${KEY}.columns.loss`))] : []),
        rateColumn('rate', 'ratePercent', () => $t(`${KEY}.columns.rate`)),
        rateColumn('withholding', 'withholdingPercent', () => $t(`${KEY}.columns.withholding`)),
    ]);

    let basketList = $state<HTMLElement>();

    async function addBasket(): Promise<void> {
        const basket = draft.addBasket('');
        await tick();
        basketList?.querySelector<HTMLInputElement>(`[data-basket-key="${basket.key}"] input`)?.focus();
    }
</script>

<div class="space-y-4" data-testid={testId('tax', profile)}>
    <p class="text-sm text-lf-secondary">{$t(`${KEY}.lead`)}</p>

    {#if draft.saleRoutes.length === 0}
        <p class={NOTICE.info} data-testid={testId('tax-no-sales', profile)}>{$t(`${KEY}.noSaleRoutes`)}</p>
    {:else}
        <section class="{CARD} space-y-3" data-testid={testId('tax-brokers', profile)}>
            <h3 class={SECTION_TITLE}>{$t(`${KEY}.brokersTitle`)}</h3>
            <ul class="space-y-2">
                {#each draft.taxBrokers as broker (broker.key)}
                    <li class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-lg border border-lf-subtle bg-lf-panel p-2.5 text-sm" data-testid={testId('tax-broker', profile)} data-broker-key={broker.key} data-regime={broker.taxRegime ?? 'declarative'}>
                        <span class="flex min-w-[min(100%,12rem)] flex-1 items-center gap-2">
                            <PlannerBrokerIcon {broker} size={24} />
                            <span class="min-w-0 break-words font-medium text-lf-primary">{broker.name || '—'}</span>
                        </span>
                        <span class="flex flex-wrap items-center gap-1.5 text-lf-secondary">
                            {regimeText(broker.taxRegime)}
                            {#if !broker.taxRegime}
                                <span class="rounded-full border border-lf-subtle bg-lf-card px-2 py-0.5 text-xs" data-testid={testId('tax-regime-default', profile)}>{$t('brokers.operatingProfile.defaultBadge')}</span>
                            {/if}
                        </span>
                        <Button size="sm" label={$t('common.edit')} icon={Pencil} data-testid={testId('tax-broker-edit', profile)} onclick={() => (editingBroker = broker.key)} />
                    </li>
                {/each}
            </ul>
        </section>

        <section class="{CARD} space-y-3">
            <h3 class={SECTION_TITLE}>{$t(`${KEY}.presetTitle`)}</h3>
            <ChoiceCards
                name={testId('tax-preset', profile)}
                legend={$t(`${KEY}.presetTitle`)}
                testid={testId('tax-preset', profile)}
                value={tax.preset}
                options={[
                    {value: 'none', label: $t(`${KEY}.presetNone`), description: $t(`${KEY}.presetNoneHelp`)},
                    {value: 'custom', label: $t(`${KEY}.presetCustom`), description: $t(`${KEY}.presetCustomHelp`)},
                ]}
                onchange={(next) => draft.setTaxPreset(next, $t(`${KEY}.defaultBasketName`))}
            />
        </section>

        {#if custom}
            <section class="{CARD} space-y-3" data-testid={testId('tax-baskets', profile)}>
                <h3 class={SECTION_TITLE}>{$t(`${KEY}.baskets`)}</h3>
                <ul class="space-y-2" bind:this={basketList}>
                    {#each tax.baskets as basket (basket.key)}
                        <li class="flex flex-wrap items-end gap-2 rounded-lg border border-lf-subtle bg-lf-panel p-2.5" data-testid={testId('tax-basket', profile)} data-basket-key={basket.key}>
                            <label class="min-w-[min(100%,12rem)] flex-1">
                                <span class={LABEL_ROW}>{$t(`${KEY}.basketName`)}</span>
                                <input class={INPUT} bind:value={basket.name} maxlength="128" data-testid={testId('tax-basket-name', profile)} />
                            </label>
                            <div class="w-28">
                                <span class={LABEL_ROW} aria-hidden="true">{$t(`${KEY}.basketRate`)} (%)</span>
                                <ExactDecimalInput {...HOLD} value={basket.ratePercent} step="1" max="100" className="{INPUT} text-right" ariaLabel={`${$t(`${KEY}.basketRate`)} · ${basket.name} (%)`} testid={testId('tax-basket-rate', profile)} onchange={(next) => (basket.ratePercent = next)} />
                            </div>
                            <Button display="icon" icon={Trash2} label={$t(`${KEY}.removeBasket`, {values: {name: basket.name.trim() || '—'}})} data-testid={testId('tax-basket-remove', profile)} onclick={() => draft.removeBasket(basket.key)} />
                        </li>
                    {/each}
                </ul>
                <Button size="sm" icon={Plus} label={$t(`${KEY}.addBasket`)} data-testid={testId('tax-basket-add', profile)} onclick={addBasket} />
            </section>
        {/if}

        <section class="{CARD} space-y-3" data-testid={testId('tax-assets', profile)}>
            <div class="flex flex-wrap items-center justify-between gap-2">
                <h3 class={SECTION_TITLE}>{$t(`${KEY}.assetsTitle`)}</h3>
                <Button size="sm" label={$t(`${KEY}.applyAll`)} data-testid={testId('tax-apply-all', profile)} onclick={openApply} />
            </div>
            <DataTable
                data={draft.taxAssets}
                {columns}
                getRowId={(asset) => asset.key}
                storageKey={storageKey('tax', profile)}
                enableSorting={false}
                enablePagination={false}
                enableSelection={false}
                selectionMode="none"
                enableColumnVisibility={false}
                enableColumnFilters={false}
                enableActions={false}
                tableLayout="auto"
            />
            {#if custom}<p class={HINT}>{$t(`${KEY}.noBasketHelp`)}</p>{/if}
        </section>

        {#if custom && tax.baskets.length > 0}
            <section class="{CARD} space-y-3" data-testid={testId('tax-carried', profile)}>
                <h3 class={SECTION_TITLE}><ExplainLabel text={$t(`${KEY}.carriedTitle`)} help={$t(`${KEY}.carriedHelp`)} /></h3>
                <ul class="space-y-2">
                    {#each draft.lossScopes as scope (scope)}
                        {#each tax.baskets as basket (basket.key)}
                            <li class="flex flex-wrap items-center justify-between gap-2 text-sm" data-testid={testId('tax-carried-row', profile)} data-scope={scope} data-basket-key={basket.key}>
                                <span class="min-w-0 break-words text-lf-primary">{scopeName(scope)} · <span class="text-lf-secondary">{basket.name.trim() || '—'}</span></span>
                                <span class="flex items-center gap-1.5">
                                    {#if isPrivacyEnabled()}
                                        <span class="font-mono text-lf-primary" data-testid={testId('tax-carried-masked', profile)}>{formatPlannerMoneyPlain(draft.carriedLoss(scope, basket.key) || null, currency)}</span>
                                    {:else}
                                        <span class="w-32">
                                            <ExactDecimalInput
                                                {...HOLD}
                                                value={draft.carriedLoss(scope, basket.key)}
                                                step="1"
                                                placeholder="0"
                                                className="{INPUT} text-right"
                                                ariaLabel={`${$t(`${KEY}.carriedTitle`)} · ${scopeName(scope)} · ${basket.name}`}
                                                testid={testId('tax-carried-amount', profile)}
                                                onchange={(next) => draft.setCarriedLoss(scope, basket.key, next)}
                                            />
                                        </span>
                                        <span class="text-xs text-lf-muted"><CurrencyCode code={currency} /></span>
                                    {/if}
                                </span>
                            </li>
                        {/each}
                    {/each}
                </ul>
            </section>
        {/if}
    {/if}
</div>

{#if applyOpen}
    <PlannerDialog open title={$t(`${KEY}.applyAllTitle`)} testid={testId('tax-apply-dialog', profile)} onclose={() => (applyOpen = false)} maxWidth="md">
        <ul class="space-y-3">
            {#each applyRows as row (row.field)}
                <li class="flex flex-wrap items-center gap-x-3 gap-y-1" data-testid={testId('tax-apply-row', profile)} data-field={row.field}>
                    <span class="min-w-[min(100%,9rem)] text-sm font-medium text-lf-primary" aria-hidden="true">{$t(row.label)}</span>
                    <span class="flex items-center gap-1">
                        <span class="w-24">
                            <ExactDecimalInput {...HOLD} value={row.text} step="1" max="100" placeholder="—" className="{INPUT} text-right" ariaLabel={`${$t(row.label)} (%)`} testid={row.testid} onchange={(next) => (applyValues[row.field] = next)} />
                        </span>
                        <span class="text-xs text-lf-muted" aria-hidden="true">%</span>
                    </span>
                    <span class="text-xs text-lf-secondary" data-testid={testId('tax-apply-count', profile)} data-changing={row.changes.changing} data-typed={row.changes.typed}>
                        {#if row.empty}
                            {$t(`${KEY}.applyAllUnchanged`)}
                        {:else if row.valid}
                            {$t(`${KEY}.applyAllCount`, {values: {changing: row.changes.changing, typed: row.changes.typed}})}
                        {/if}
                    </span>
                </li>
            {/each}
        </ul>
        {#snippet footer()}
            <Button label={$t('common.cancel')} data-testid={testId('tax-apply-cancel', profile)} onclick={() => (applyOpen = false)} />
            <Button variant="primary" label={$t(`${KEY}.applyAllConfirm`)} disabled={!applicable} data-testid={testId('tax-apply-confirm', profile)} onclick={apply} />
        {/snippet}
    </PlannerDialog>
{/if}

{#if editingBroker}
    <BrokerEditor {draft} brokerKey={editingBroker} focusTax onclose={() => (editingBroker = null)} />
{/if}
