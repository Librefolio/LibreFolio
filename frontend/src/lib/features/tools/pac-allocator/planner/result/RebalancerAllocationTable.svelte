<!--
  The Rebalancer's allocation (F4a of project 67, step 3; contract §6.2): before, target and after for every Asset, every
  cash entry with a target and, last, the uninvested row in its two parts (TL-5 of project 67): «Cassa senza obiettivo»
  and «Costi e commissioni», the money the plan lost. The weights are shares of the whole portfolio, cash included: before
  and after, both as shares of the total today. Every figure is a published field; a cell the row has no field for stays
  empty: the two parts publish no target (the specification gives the uninvested row a target of 0). The minimum and
  maximum columns exist only when an entry carries a limit.
  SLIP-D3c of project 67 (the developer's principle of 03/12, the PAC as the Rebalancer): the PAC shows this table too.
  Its shares are on R, the base of the targets: the Assets, the cash with a weight and the two parts make 100 %. A cash
  with a weight is the Rebalancer's row (PN-CASSA of release 1.5); a cash with limits alone publishes its value and limits
  only (`PacCashEntryRow`): every other cell of its reads «—», and a line under the table says such rows are not parts of
  the 100 %. Where a text holds for one Tool only, each Tool has its own help.
  «All the cash» (release 1.5) has a row after the cash entries: with a target it takes the place of «Cassa senza
  obiettivo», the same money; with limits alone it shows its final value and limits, «—» elsewhere, and a line under the
  table says why it is not a part of the 100 % (§9.68: the PAC's line about its cash rows, the Rebalancer's own).
-->
<script lang="ts">
    import {MediaQuery} from 'svelte/reactivity';
    import {t} from '$lib/i18n';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {ColumnDef} from '$lib/components/table/types';
    import type {PlannerDraft} from '../draft.svelte';
    import type {CurrencyDigits} from '../format';
    import type {PlannerExactMoney, PlannerExactNumber, PlannerNumberAvailability, PlannerSolution, RebalancerAssetRow, RebalancerCashRow, RebalancerSolution, RebalancerUninvestedRow} from '../types';
    import {HINT} from '../ui';
    import ResultCell, {type ResultCellContent} from './ResultCell.svelte';
    import {allocationRows, exactSign, hasOwnCashRowTarget, isUninvestedPart, weightScale, type AllocationRow, type ResultNames} from './model';
    import TableColumns from '../shared/TableColumns.svelte';
    import {getPlannerProfile, storageKey, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        solution: RebalancerSolution | PlannerSolution;
        names: ResultNames;
        digits: CurrencyDigits;
        draft: PlannerDraft;
    }

    let {solution, names, digits, draft}: Props = $props();
    /** On a phone (the table's own 768 px breakpoint) the pinned item column is narrower, so the others have room to scroll. */
    const phone = new MediaQuery('max-width: 768px');
    let table = $state<DataTable<AllocationRow>>();

    const A = 'tools.pacAllocator.planner.result.assets';
    const R = 'tools.portfolioRebalancer.planner.result.allocation';
    const rows = $derived(allocationRows(solution));
    const limited = $derived(rows.some((entry) => !isUninvestedPart(entry) && (entry.row.minimum != null || entry.row.maximum != null)));
    /** «Value sold» exists only when the plan sells (PN-F4b of release 1.5). */
    const sells = $derived(rows.some((entry) => entry.kind === 'asset' && entry.row.sell_mid_value != null && exactSign(entry.row.sell_mid_value.value) !== 0));
    /** The parts the table has a row for, each with its line underneath. */
    const parts = $derived(rows.filter(isUninvestedPart).map((entry) => entry.kind));
    /** A cash row with limits alone, a Broker's (the PAC's) or «All the cash»: it is not a part of the 100 %. */
    const limitsOnlyCash = $derived(rows.some((entry) => (entry.kind === 'cash' || entry.kind === 'other_cash') && !('target_weight' in entry.row)));
    /** «All the cash», or what is left of it when another cash has a target of its own. */
    const otherCashLabel = $derived(hasOwnCashRowTarget(solution.cash_rows) ? $t('tools.portfolioRebalancer.planner.targets.otherCashRest') : $t('tools.portfolioRebalancer.planner.targets.otherCash'));
    const scale = $derived(weightScale(rows.flatMap((entry) => (isUninvestedPart(entry) ? [entry.row.final_weight] : [fields(entry).target_weight, fields(entry).final_weight]))));
    /** The two parts' names and helps (TL-5 of project 67). */
    const PART_KEYS = {untargeted_cash: 'untargetedCash', costs: 'costs'} as const;
    const assetLabel = (id: string) => [names.ticker(id), names.asset(id)].filter((part) => part).join(' ');
    const cell = (content: ResultCellContent) => ({type: 'custom' as const, component: ResultCell, props: {cell: content}});
    const EMPTY = {type: 'html' as const, html: ''};
    /** A cash row of the PAC has no field for this cell (SLIP-D3c): «—», never an empty cell that reads as zero. */
    const DASH = {type: 'html' as const, html: '—'};
    const pac = profile.text === 'pac';
    /** Every field a row may publish: the Rebalancer's rows hold them all, the PAC's cash rows their value and limits. */
    type Fields = Partial<RebalancerAssetRow & RebalancerCashRow & RebalancerUninvestedRow['costs']>;
    const fields = (entry: AllocationRow) => entry.row as Fields;
    /** The cell of a field with no value: «—» when the row does not publish the field at all (a PAC cash row, SLIP-D3c),
     * blank when it publishes it empty (a limit the entry does not set), as on every other row. */
    const none = (entry: AllocationRow, field: keyof Fields) => (field in entry.row ? EMPTY : DASH);
    /** A help that holds for one Tool only: the PAC's own text (`tools.pacAllocator.planner.result.…`), else the Rebalancer's. */
    const PAC_HELP: Readonly<Record<string, string>> = {
        targetShare: `${A}.targetShareHelp`,
        targetValue: `${A}.targetValueHelp`,
        finalShare: `${A}.finalShareHelp`,
        finalValue: `${A}.finalValueHelp`,
        untargetedCash: 'tools.pacAllocator.planner.result.allocation.untargetedCashHelp',
        costs: 'tools.pacAllocator.planner.result.allocation.costsHelp',
    };
    const help = (name: string) => $t(pac && PAC_HELP[name] ? PAC_HELP[name] : `${R}.${name}Help`);
    /** The two parts' names: the PAC's own (the coordinator, 03/12: one name, one number), «Free cash» as its chip under
     * «Left in cash» and «Costs of the base», since the tile «Costs and fees» holds another figure; the Rebalancer's else. */
    const PAC_PART_NAMES: Readonly<Record<string, string>> = {
        untargetedCash: 'tools.pacAllocator.planner.result.kpi.parts.freeCash',
        costs: 'tools.pacAllocator.planner.result.allocation.costs',
    };
    const partName = (name: string) => $t(pac ? PAC_PART_NAMES[name] : `${R}.${name}`);
    const weight = (entry: AllocationRow, field: 'before_weight' | 'target_weight' | 'final_weight') => {
        const value = fields(entry)[field] as PlannerExactNumber | PlannerNumberAvailability | undefined;
        return value ? cell({type: 'weight', value}) : none(entry, field);
    };
    const money = (entry: AllocationRow, field: 'before_value' | 'target_value' | 'final_value' | 'residual' | 'buy_mid_value' | 'sell_mid_value' | 'minimum' | 'maximum', signed = false) => {
        const value = fields(entry)[field] as PlannerExactMoney | null | undefined;
        return value ? cell({type: 'exactMoney', money: value, digits, signed}) : none(entry, field);
    };

    function item(entry: AllocationRow): ResultCellContent {
        if (entry.kind === 'asset') return {type: 'asset', assetId: entry.row.asset_id, label: assetLabel(entry.row.asset_id), asset: draft.asset(entry.row.asset_id) ?? null, testid: testId('allocation-item', profile)};
        if (entry.kind === 'cash') return {type: 'broker', brokerId: entry.row.broker_id, label: names.broker(entry.row.broker_id), broker: draft.broker(entry.row.broker_id) ?? null, currency: entry.row.currency, testid: testId('allocation-item', profile)};
        if (entry.kind === 'other_cash') return {type: 'otherCash', label: otherCashLabel, testid: testId('allocation-item', profile)};
        return {type: 'label', text: partName(PART_KEYS[entry.kind]), testid: testId('allocation-item', profile), attrs: {'data-kind': entry.kind}};
    }

    function numberColumn(id: string, header: () => string, help: () => string, content: (entry: AllocationRow) => ReturnType<typeof cell> | typeof EMPTY, minWidth = 120, hiddenByDefault = false): ColumnDef<AllocationRow> {
        return {id, header, headerTooltip: help, type: 'number', sortable: false, filterable: false, align: 'right', minWidth, hiddenByDefault, cell: content};
    }

    const columns = $derived.by((): ColumnDef<AllocationRow>[] => [
        {
            id: 'item',
            header: () => $t('tools.portfolioRebalancer.planner.targets.entry'),
            type: 'custom',
            sortable: false,
            filterable: false,
            pinned: 'left',
            // Wider than the PAC's on a large screen: a cash entry shows its Broker and its currency side by side. On a phone
            // a long name scrolls in its cell (MarqueeName), as everywhere in the planner.
            minWidth: phone.current ? 150 : 260,
            cell: (entry) => cell(item(entry)),
        },
        // «Today» in the PAC: every Asset at 0 by construction (SLIP-0 §5.2); left out until the developer answers (SLIP-D3c).
        ...(pac
            ? []
            : [
                  numberColumn(
                      'beforeShare',
                      () => $t(`${R}.beforeShare`),
                      () => $t(`${R}.beforeShareHelp`),
                      (entry) => weight(entry, 'before_weight'),
                      90,
                  ),
              ]),
        numberColumn(
            'target',
            () => $t(`${A}.targetShare`, {default: 'Target share'}),
            () => help('targetShare'),
            (entry) => (isUninvestedPart(entry) ? EMPTY : weight(entry, 'target_weight')),
            90,
        ),
        numberColumn(
            'final',
            () => $t(`${A}.finalShare`, {default: 'Final share'}),
            () => help('finalShare'),
            (entry) => weight(entry, 'final_weight'),
            90,
        ),
        {
            id: 'bars',
            header: '',
            displayName: () => $t(`${A}.bars`, {default: 'Target and after'}),
            type: 'custom',
            sortable: false,
            filterable: false,
            minWidth: 120,
            // No bars where a row has no share: the uninvested parts, and the PAC's cash rows.
            cell: (entry) => {
                const {target_weight: target, final_weight: final} = fields(entry);
                return isUninvestedPart(entry) || !target || !final ? EMPTY : cell({type: 'bars', target, final, scale});
            },
        },
        ...(pac
            ? []
            : [
                  numberColumn(
                      'beforeValue',
                      () => $t(`${R}.beforeValue`),
                      () => $t(`${R}.beforeValueHelp`),
                      (entry) => money(entry, 'before_value'),
                      150,
                  ),
              ]),
        numberColumn(
            'targetValue',
            () => $t(`${A}.targetValue`, {default: 'Ideal value'}),
            () => help('targetValue'),
            (entry) => (isUninvestedPart(entry) ? EMPTY : money(entry, 'target_value')),
            150,
        ),
        numberColumn(
            'finalValue',
            () => $t(`${A}.finalValue`, {default: 'Final value'}),
            () => help('finalValue'),
            (entry) => money(entry, 'final_value'),
            150,
        ),
        numberColumn(
            'residual',
            () => $t(`${A}.residual`, {default: 'Gap from ideal'}),
            () => $t(`${R}.residualHelp`),
            (entry) => (isUninvestedPart(entry) ? EMPTY : money(entry, 'residual', true)),
            150,
        ),
        numberColumn(
            'bought',
            () => $t(`${A}.buyMid`, {default: 'Value bought'}),
            () => $t(`${R}.boughtHelp`),
            (entry) => (entry.kind === 'asset' ? money(entry, 'buy_mid_value') : EMPTY),
            150,
            // R11.5: in a PAC it repeats «Value at the end of the plan»; it comes back from the column menu.
            pac,
        ),
        ...(sells
            ? [
                  numberColumn(
                      'sold',
                      () => $t(`${R}.sold`),
                      () => $t(`${R}.soldHelp`),
                      (entry) => (entry.kind === 'asset' ? money(entry, 'sell_mid_value') : EMPTY),
                      150,
                  ),
              ]
            : []),
        ...(limited
            ? [
                  numberColumn(
                      'minimum',
                      () => $t(`${R}.minimum`),
                      () => $t(`${R}.minimumHelp`),
                      (entry) => (isUninvestedPart(entry) ? EMPTY : money(entry, 'minimum')),
                      130,
                  ),
                  numberColumn(
                      'maximum',
                      () => $t(`${R}.maximum`),
                      () => $t(`${R}.maximumHelp`),
                      (entry) => (isUninvestedPart(entry) ? EMPTY : money(entry, 'maximum')),
                      130,
                  ),
              ]
            : []),
    ]);
</script>

<div class="space-y-2" data-testid={testId('allocation-table', profile)}>
    <div class="flex flex-wrap items-center gap-2">
        <p class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-lf-secondary" data-testid={testId('allocation-legend', profile)}>
            <span class="flex items-center gap-1.5"><span class="h-2 w-4 rounded-full bg-lf-secondary" aria-hidden="true"></span>{$t(`${A}.targetShare`, {default: 'Target share'})}</span>
            <span class="flex items-center gap-1.5"><span class="h-2 w-4 rounded-full bg-lf-checked" aria-hidden="true"></span>{$t(`${A}.finalShare`, {default: 'Final share'})}</span>
        </p>
        <TableColumns {table} testid={testId('allocation-columns', profile)} />
    </div>
    <DataTable
        bind:this={table}
        data={rows}
        {columns}
        getRowId={(entry) => entry.id}
        storageKey={storageKey('result-allocation', profile)}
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
    {#each parts as part (part)}
        <p class={HINT} data-testid={testId('allocation-uninvested-note', profile)} data-kind={part}>
            <span class="font-medium">{partName(PART_KEYS[part])}:</span>
            {help(PART_KEYS[part])}
        </p>
    {/each}
    {#if pac && limitsOnlyCash}
        <p class={HINT} data-testid={testId('allocation-cash-note', profile)}>{$t('tools.pacAllocator.planner.result.allocation.cashRowsNote')}</p>
    {:else if !pac && rows.some((entry) => entry.kind === 'other_cash' && !('target_weight' in entry.row))}
        <!-- The Rebalancer's cash entries all have a weight: with limits alone only «All the cash» is outside the 100 %. -->
        <p class={HINT} data-testid={testId('allocation-other-cash-note', profile)}>{$t(`${R}.otherCashNote`, {values: {name: otherCashLabel, untargeted: partName(PART_KEYS.untargeted_cash)}})}</p>
    {/if}
</div>
