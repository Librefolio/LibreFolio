<!--
  An Asset's positions, Broker by Broker (F3a of project 67, the Rebalancer, mockup screen 9): the project's `DataTable`,
  under the Asset's card. The quantity is the user's to change (`PositionQuantityCell`); the units in custody and the
  user's share of a shared account are facts of the copy; the share is the Broker page's badge beside the Broker's name, with
  the user's role (R1-D of project 67). Quantities are personal: masked in privacy mode
  (`formatPlannerQuantity`), the quantity field included (it shows the masked quantity until privacy is off). The average cost
  of one unit (`PositionCostBasisCell`, F3b of project 67) is the user's to correct, masked as the quantity is, and its
  column's title names the currency of every field (PN-R2B); the
  value (`PositionValueCell`, D3) is the quantity × the Asset's price, and the unrealized gain (`PositionGainCell`,
  PN-PL) is the server's, from the draft's preview: both masked too, on a screen wide enough. Where the plan would sell and
  there is no cost in the valuation currency, a line under the table says so.
-->
<script lang="ts">
    import {MediaQuery} from 'svelte/reactivity';
    import {t} from '$lib/i18n';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {ColumnDef} from '$lib/components/table/types';
    import {currentLanguage} from '$lib/stores/app/language';
    import {currencyStoreVersion, ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
    import {formatCurrencyCodeHtml} from '$lib/utils/currency/currencyFormat';
    import {escapeHtml} from '$lib/utils/inlineMath';
    import {compareDecimal, decimalScale, fractionToPercent, roundDecimal} from '$lib/utils/core/exactDecimal';
    import {positionCostBasis, type DraftPosition, type PlannerDraft} from '../draft.svelte';
    import {formatPlannerPercentUnits, formatPlannerQuantity} from '../format';
    import PositionBrokerCell from '../shared/PositionBrokerCell.svelte';
    import PositionCostBasisCell from '../shared/PositionCostBasisCell.svelte';
    import PositionGainCell from '../shared/PositionGainCell.svelte';
    import PositionQuantityCell from '../shared/PositionQuantityCell.svelte';
    import PositionValueCell from '../shared/PositionValueCell.svelte';
    import type {FxRateReader} from '../fxRead.svelte';
    import type {PlannerPreview} from '../preview.svelte';
    import {getPlannerProfile, storageKey, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();
    const KEY = 'tools.portfolioRebalancer.planner.positions';

    interface Props {
        draft: PlannerDraft;
        assetKey: string;
        assetLabel: string;
        /** The draft's preview, for the gains; none in a mount without the shell. */
        preview?: PlannerPreview | null;
        /** The step's read of the pending rates (PN §9.10): the gains wait for it. */
        rates?: FxRateReader | null;
    }

    let {draft, assetKey, assetLabel, preview = null, rates = null}: Props = $props();

    const phone = new MediaQuery('max-width: 768px');
    const positions = $derived(draft.positionsOf(assetKey));
    /** Positions the plan may sell whose average cost is unknown: the tax on their sale cannot be estimated. */
    const withoutCost = $derived(positions.filter((position) => draft.sellsOn(position.assetKey, position.brokerKey) && positionCostBasis(position, draft.data.valuationCurrency) === ''));

    /** The user's share of a shared account, as shown; null for a whole account (its badge is not drawn). R2: only the
     *  decimals it needs, two at most («30%», «33,33%»). */
    function shareText(position: DraftPosition): string | null {
        if (compareDecimal(position.ownershipShare, '1') !== -1) return null;
        const percent = fractionToPercent(position.ownershipShare);
        return formatPlannerPercentUnits(percent, decimalScale(roundDecimal(percent ?? '', 2) ?? ''));
    }

    // Idempotent; until the catalogue arrives, or if it fails, the bare code is shown in the column's title.
    $effect(() => {
        ensureCurrenciesLoaded($currentLanguage).catch(() => undefined);
    });

    const columns = $derived.by((): ColumnDef<DraftPosition>[] => [
        {
            id: 'broker',
            header: () => $t(`${KEY}.broker`),
            type: 'custom',
            sortable: false,
            filterable: false,
            // R2: room for the icon, the share and a few letters of the name, which scrolls past it.
            width: 230,
            minWidth: phone.current ? 180 : 210,
            getValue: (position) => position.brokerName,
            cell: (position) => {
                const share = shareText(position);
                return {
                    type: 'custom',
                    component: PositionBrokerCell,
                    props: {name: position.brokerName, broker: {sourceBrokerId: position.sourceBrokerId, iconUrl: position.brokerIconUrl, fundingOnly: false}, positionKey: position.key, role: position.accessRole, share, shareTitle: share === null ? '' : $t(`${KEY}.share`, {values: {share}})},
                };
            },
        },
        {
            id: 'quantity',
            header: () => $t(`${KEY}.quantity`),
            headerTooltip: () => $t(`${KEY}.quantityHelp`),
            type: 'custom',
            sortable: false,
            filterable: false,
            align: 'right',
            width: 170,
            minWidth: 160,
            cell: (position) => ({type: 'custom', component: PositionQuantityCell, props: {draft, positionKey: position.key, assetLabel}}),
        },
        {
            id: 'costBasis',
            // PN-R2B: the currency of every field of the column, once, in its title.
            header: () => `${$t(`${KEY}.costBasis`)} · ${draft.data.valuationCurrency}`,
            headerHtml: () => {
                void $currencyStoreVersion;
                return sanitizeHtml(`${escapeHtml($t(`${KEY}.costBasis`))} · ${formatCurrencyCodeHtml(draft.data.valuationCurrency)}`);
            },
            headerTooltip: () => $t(`${KEY}.costBasisHelp`),
            type: 'custom',
            sortable: false,
            filterable: false,
            align: 'right',
            width: 270,
            minWidth: 260,
            cell: (position) => ({type: 'custom', component: PositionCostBasisCell, props: {draft, positionKey: position.key, assetLabel}}),
        },
        {
            id: 'value',
            header: () => $t('common.value'),
            headerTooltip: () => $t(`${KEY}.valueHelp`),
            type: 'custom',
            sortable: false,
            filterable: false,
            align: 'right',
            minWidth: 120,
            hiddenByDefault: phone.current,
            cell: (position) => ({type: 'custom', component: PositionValueCell, props: {draft, positionKey: position.key}}),
        },
        {
            id: 'gain',
            header: () => $t(`${KEY}.gain`),
            headerTooltip: () => $t(`${KEY}.gainHelp`),
            type: 'custom',
            sortable: false,
            filterable: false,
            align: 'right',
            minWidth: 130,
            hiddenByDefault: phone.current,
            cell: (position) => ({type: 'custom', component: PositionGainCell, props: {preview, positionKey: position.key, rates}}),
        },
        {
            id: 'custody',
            header: () => $t(`${KEY}.custody`),
            headerTooltip: () => $t(`${KEY}.custodyHelp`),
            type: 'text',
            sortable: false,
            filterable: false,
            align: 'right',
            minWidth: 120,
            hiddenByDefault: phone.current,
            getValue: (position) => formatPlannerQuantity(position.custody),
            cell: (position) => formatPlannerQuantity(position.custody),
        },
    ]);
</script>

{#if positions.length > 0}
    <div class="space-y-2 border-t border-lf-subtle pt-3" data-testid={testId('positions', profile)} data-asset-key={assetKey}>
        <div class="flex items-center gap-0.5">
            <h4 class="text-sm font-semibold text-lf-primary"><ExplainLabel text={$t(`${KEY}.title`)} help={$t(`${KEY}.help`)} /></h4>
        </div>
        <DataTable
            data={positions}
            {columns}
            getRowId={(position) => position.key}
            storageKey={storageKey('positions', profile)}
            enableSorting={false}
            enablePagination={false}
            enableSelection={false}
            selectionMode="none"
            enableColumnVisibility={false}
            enableColumnFilters={false}
            enableActions={false}
            tableLayout="auto"
        />
        {#each withoutCost as position (position.key)}
            <p class="rounded-md border border-lf-warning-line bg-lf-warning-soft px-2.5 py-1.5 text-xs text-lf-warning-on-soft" data-testid={testId('position-cost-missing', profile)} data-position-key={position.key}>
                {$t(`${KEY}.costBasisMissing`, {values: {broker: position.brokerName}})}
            </p>
        {/each}
    </div>
{/if}
