<!--
  «Taxes of the plan» (lot PN-F4b of release 1.5; contract §6.4 of project 67): what the sales of a Rebalancer's plan owe,
  as the backend published it. Three totals from the plan's accounts; one row per scope (a Broker that withholds, or all
  the declared ones together) and basket; the gains and losses by Asset type; the money to set aside, per Broker and
  currency. They are cautious estimates, not a tax calculation (M28 of project 67), and the section says so.

  Nothing is added up here: the totals are the backend's, and a type's gains and losses stay apart because no net is
  published. The gains of a scope that go to no basket have a row of their own (`basket_id` null): they meet no loss, so its
  three loss columns show «—», not the zeros published there.
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {ColumnDef} from '$lib/components/table/types';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import {exposureCategoryLabel} from '../categoryLabels.svelte';
    import {formatExactMoneyPlain, formatPlannerMoneyPlain, type CurrencyDigits} from '../format';
    import CurrencyCode from '../shared/CurrencyCode.svelte';
    import TableColumns from '../shared/TableColumns.svelte';
    import type {PlannerExactMoney, RebalancerSolution, RebalancerTaxBasketRow} from '../types';
    import {BADGE, HINT, TILE, TILE_LABEL} from '../ui';
    import ResultCell, {type ResultCellContent} from './ResultCell.svelte';
    import {decimalSign} from '$lib/utils/core/exactDecimal';
    import {fromPlannerId} from '../source';
    import {planSells, type PlanLookup, type ResultNames} from './model';
    import {getPlannerProfile, storageKey, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        solution: RebalancerSolution;
        names: ResultNames;
        lookup: PlanLookup;
        digits: CurrencyDigits;
    }

    let {solution, names, lookup, digits}: Props = $props();

    const R = 'tools.portfolioRebalancer.planner.result.taxes';
    const LEDGER = 'tools.pacAllocator.planner.result.ledger.fields';
    /** The totals, with the names the key figures and the balances give them. */
    const TOTALS = [
        {field: 'broker_withheld_tax', key: `${LEDGER}.broker_withheld_tax`},
        {field: 'self_reserved_tax', key: `${LEDGER}.self_reserved_tax`},
        {field: 'foreign_withholding_tax', key: 'tools.portfolioRebalancer.planner.result.kpi.foreignWithholding'},
    ] as const;

    let table = $state<DataTable<RebalancerTaxBasketRow>>();
    /** Whether a sale has a foreign withholding: a condition for the line under the types, never a figure. */
    const withheldAbroad = $derived(planSells(solution).some((sale) => decimalSign(sale.foreign_withholding_tax.amount) === 1));
    const money = (value: PlannerExactMoney) => formatExactMoneyPlain(value, {digits});
    const cell = (content: ResultCellContent) => ({type: 'custom' as const, component: ResultCell, props: {cell: content}});
    const scopeId = (row: RebalancerTaxBasketRow) => (row.scope.kind === 'broker' ? row.scope.broker_id : 'declared');
    const basketName = (row: RebalancerTaxBasketRow) => (row.basket_id === null ? $t(`${R}.noBasket`) : (lookup.basket(row.basket_id) ?? row.basket_id));
    const scopeName = (row: RebalancerTaxBasketRow) => (row.scope.kind === 'broker' ? names.broker(row.scope.broker_id) : $t('tools.portfolioRebalancer.planner.tax.carriedDeclared'));
    /** A type is the composition's category id: a name the page encoded is read back before it is named. */
    const typeName = (assetClass: string | null) => (assetClass === null ? $t(`${R}.noType`) : exposureCategoryLabel($t, 'asset_type', fromPlannerId(assetClass)));

    type Amount = 'weighted_gains' | 'weighted_losses' | 'carried_losses_used' | 'taxable' | 'tax' | 'loss_left';
    /** The columns that mean something only where gains meet losses: in a basket. */
    const LOSS_FIELDS: ReadonlySet<Amount> = new Set(['weighted_losses', 'carried_losses_used', 'loss_left']);
    function amountColumn(field: Amount, header: () => string, help: () => string, testid: string): ColumnDef<RebalancerTaxBasketRow> {
        return {
            id: field,
            header,
            headerTooltip: help,
            type: 'number',
            sortable: false,
            filterable: false,
            align: 'right',
            minWidth: 120,
            cell: (row) => cell(row.basket_id === null && LOSS_FIELDS.has(field) ? {type: 'money', amount: null, currency: row[field].currency, digits, testid} : {type: 'exactMoney', money: row[field], digits, testid}),
        };
    }

    const columns = $derived.by((): ColumnDef<RebalancerTaxBasketRow>[] => [
        {
            id: 'where',
            header: () => $t(`${R}.where`),
            type: 'custom',
            sortable: false,
            filterable: false,
            pinned: 'left',
            minWidth: 180,
            cell: (row) => cell({type: 'label', text: `${scopeName(row)} · ${basketName(row)}`, testid: testId('taxes-basket', profile), attrs: {'data-scope': scopeId(row), 'data-basket': row.basket_id ?? ''}}),
        },
        amountColumn(
            'weighted_gains',
            () => $t(`${R}.gains`),
            () => $t(`${R}.gainsHelp`),
            testId('taxes-gains', profile),
        ),
        amountColumn(
            'weighted_losses',
            () => $t(`${R}.losses`),
            () => $t(`${R}.lossesHelp`),
            testId('taxes-losses', profile),
        ),
        amountColumn(
            'carried_losses_used',
            () => $t(`${R}.carried`),
            () => $t(`${R}.carriedHelp`),
            testId('taxes-carried', profile),
        ),
        amountColumn(
            'taxable',
            () => $t(`${R}.taxable`),
            () => $t(`${R}.taxableHelp`),
            testId('taxes-taxable', profile),
        ),
        amountColumn(
            'tax',
            () => $t(`${R}.tax`),
            () => $t(`${R}.taxHelp`),
            testId('taxes-tax', profile),
        ),
        amountColumn(
            'loss_left',
            () => $t(`${R}.left`),
            () => $t(`${R}.leftHelp`),
            testId('taxes-left', profile),
        ),
    ]);
</script>

<div class="space-y-4 text-sm text-lf-primary" data-testid={testId('taxes', profile)}>
    <div class="flex flex-wrap items-center gap-2">
        <span class={BADGE.info}>{$t(`${R}.estimates`)}</span>
        <p class={HINT} data-testid={testId('taxes-disclaimer', profile)}>{$t(`${R}.disclaimer`)}</p>
    </div>

    <dl class="grid gap-3 sm:grid-cols-3">
        {#each TOTALS as total (total.field)}
            <div class={TILE}>
                <dt class={TILE_LABEL}>{$t(total.key)}</dt>
                <dd class="mt-1 text-lg font-semibold tabular-nums" data-testid={testId('taxes-total', profile)} data-total={total.field}>{money(solution.plan_accounts.money_lost[total.field])}</dd>
            </div>
        {/each}
    </dl>

    {#if solution.tax_basket_rows.length > 0}
        <div class="space-y-2">
            <TableColumns {table} testid={testId('taxes-columns', profile)} />
            <DataTable
                bind:this={table}
                data={solution.tax_basket_rows}
                {columns}
                getRowId={(row) => `${scopeId(row)}|${row.basket_id ?? ''}`}
                storageKey={storageKey('result-taxes', profile)}
                enableSorting={false}
                enableSelection={false}
                selectionMode="none"
                enableActions={false}
                enablePagination={false}
                enableColumnVisibility
                enableColumnFilters={false}
                enableColumnResize
                enableContextMenu={false}
                tableLayout="auto"
            />
        </div>
    {/if}

    <section class="space-y-2">
        <h4 class="font-semibold"><ExplainLabel text={$t(`${R}.byType`)} help={$t(`${R}.byTypeHelp`)} /></h4>
        <ul class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {#each solution.asset_type_tax_rows as row (row.asset_class ?? '')}
                <li class={TILE} data-testid={testId('taxes-type', profile)} data-asset-class={row.asset_class ?? ''}>
                    <p class={TILE_LABEL}>{typeName(row.asset_class)}</p>
                    <dl class="mt-1 grid grid-cols-[1fr_auto] gap-x-3 gap-y-0.5">
                        <dt class="text-lf-secondary">{$t(`${R}.gains`)}</dt>
                        <dd class="text-right tabular-nums" data-testid={testId('taxes-type-gain', profile)}>{money(row.realized_gain)}</dd>
                        <dt class="text-lf-secondary">{$t(`${R}.losses`)}</dt>
                        <dd class="text-right tabular-nums" data-testid={testId('taxes-type-loss', profile)}>{money(row.realized_loss)}</dd>
                        <dt class="text-lf-secondary">{$t(`${R}.tax`)}</dt>
                        <dd class="text-right font-medium tabular-nums" data-testid={testId('taxes-type-tax', profile)}>{money(row.tax)}</dd>
                    </dl>
                </li>
            {/each}
        </ul>
        {#if withheldAbroad}
            <p class={HINT} data-testid={testId('taxes-withholding-note', profile)}>{$t(`${R}.withholdingInSales`)}</p>
        {/if}
    </section>

    <section class="space-y-2">
        <h4 class="font-semibold"><ExplainLabel text={$t(`${R}.reserves`)} help={$t(`${R}.reservesHelp`)} /></h4>
        {#if solution.tax_reserves.length > 0}
            <ul class="divide-y divide-lf-subtle rounded-lg border border-lf-subtle">
                {#each solution.tax_reserves as row (`${row.broker_id}|${row.amount.currency}`)}
                    <li class="flex flex-wrap items-center justify-between gap-2 px-3 py-2" data-testid={testId('taxes-reserve', profile)} data-broker={row.broker_id} data-currency={row.amount.currency}>
                        <span class="flex min-w-0 items-center gap-2"><span class="min-w-0 break-words">{names.broker(row.broker_id)}</span><CurrencyCode code={row.amount.currency} /></span>
                        <span class="font-medium tabular-nums" data-testid={testId('taxes-reserve-amount', profile)}>{formatPlannerMoneyPlain(row.amount.amount, row.amount.currency, {digits})}</span>
                    </li>
                {/each}
            </ul>
        {:else}
            <p class={HINT} data-testid={testId('taxes-no-reserves', profile)}>{$t(`${R}.noReserves`)}</p>
        {/if}
    </section>
</div>
