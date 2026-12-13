<!--
  OtherPeriodEffectsTable — Compact secondary table for period P&L rows that are
  not tied to a specific asset position.

  Mounted separately from main Performance table. Hidden entirely when there are
  no effects.

  Pattern: Svelte 5 runes, DataTable, data-testid, dark mode.
-->
<script lang="ts">
    import BrokerBadgeStack from '$lib/components/ui/display/BrokerBadgeStack.svelte';
    import {getBrokerInfo} from '$lib/stores/reference/brokerStore';
    import {_} from '$lib/i18n';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import TweenedCell from '$lib/components/table/TweenedCell.svelte';
    import type {ColumnDef} from '$lib/components/table/types';
    import BrokerBadge from '$lib/components/ui/display/BrokerBadge.svelte';
    import type {PositionsContribution} from '$lib/stores/portfolio/portfolioStore.svelte';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {translateOr} from '$lib/utils/core/translateOr';
    import {safeDecimal, safeNumber, safeString} from '$lib/types';
    import {SIGN_BADGE, SIGN_TEXT} from '$lib/theme/toneClasses';

    type OtherPeriodEffect = NonNullable<PositionsContribution['other_effects']>[number];

    interface Props {
        effects: OtherPeriodEffect[];
        displayCurrency: string;
    }

    interface DisplayRow {
        key: string;
        description: string;
        /** The backend's fixed code of the rows told by it (`fx_on_cash`); null for the others. */
        code: string | null;
        category: string;
        periodPnl: number | null;
        brokerId: number | null;
        brokerName: string | null;
        /** The brokers of the row (project 74): several for a kind summed over them in «Globale». */
        brokerIds: number[];
    }

    let {effects = [], displayCurrency = 'EUR'}: Props = $props();

    let tableShell: HTMLDivElement | null = $state(null);

    let rows = $derived.by<DisplayRow[]>(() =>
        (effects ?? []).map((effect, index) => ({
            key: `effect-${index}-${effect.category}-${safeNumber(effect.broker_id) ?? 'global'}`,
            description: effect.description,
            code: safeString(effect.code),
            category: effect.category,
            periodPnl: safeDecimal(effect.period_pnl),
            brokerId: safeNumber(effect.broker_id),
            brokerName: safeString(effect.broker_name),
            brokerIds: effect.broker_ids ?? [],
        })),
    );

    function categoryBadgeClass(category: string): string {
        switch (category) {
            case 'Income':
                return SIGN_BADGE.gain;
            case 'Cost':
                return SIGN_BADGE.loss;
            default:
                return 'bg-lf-panel text-lf-secondary';
        }
    }

    function categoryLabel(category: string): string {
        if (category === 'Income') return translateOr($_, 'dashboard.categoryIncome', category);
        if (category === 'Cost') return translateOr($_, 'dashboard.categoryCost', category);
        if (category === 'Other') return translateOr($_, 'dashboard.categoryOther', category);
        return category;
    }

    /** Backend sends fixed English description strings (never localized) — translate
     *  the known ones instead of leaking raw English into other languages. */
    function descriptionLabel(description: string, code: string | null): string {
        // The exchange result on foreign cash is told by its code, never by its text (F-AI b).
        if (code === 'fx_on_cash') return translateOr($_, 'dashboard.fxOnCash', description);
        if (description === 'Unallocated income') return translateOr($_, 'dashboard.unallocatedIncome', description);
        if (description === 'Unallocated costs') return translateOr($_, 'dashboard.unallocatedCosts', description);
        if (description === 'Transfers at market value') return translateOr($_, 'dashboard.transfersAtMarketValue', description);
        if (description === 'Other / reconciliation residual') return translateOr($_, 'dashboard.otherReconciliationResidual', description);
        return description;
    }

    /** Broker shown inline in the description right away (not only in the separate
     *  Broker column) — per-broker rows should read e.g. "Unallocated income — Directa"
     *  at a glance. Global rows (no broker, e.g. the reconciliation residual) are
     *  unaffected. */
    function descriptionWithBroker(row: DisplayRow): string {
        const base = descriptionLabel(row.description, row.code);
        return row.brokerName ? `${base} — ${row.brokerName}` : base;
    }

    function amountColorClass(value: number | null): string {
        if (value == null || value === 0) return SIGN_TEXT.portfolio.zero;
        return value > 0 ? SIGN_TEXT.portfolio.gain : SIGN_TEXT.portfolio.loss;
    }

    function formatAmount(value: number | null): string {
        if (value == null) return '—';
        return formatCurrencyAmountPlain(value, displayCurrency, {showSign: value !== 0});
    }

    let columns = $derived.by<ColumnDef<DisplayRow>[]>(() => [
        {
            id: 'description',
            header: () => translateOr($_, 'common.description', 'Description'),
            type: 'text',
            width: 320,
            minWidth: 240,
            maxWidth: 480,
            sortable: true,
            filterable: false,
            resizable: true,
            getValue: (row) => descriptionWithBroker(row),
            cell: (row) => ({
                type: 'html' as const,
                html: `<div class="block max-w-[18rem] truncate text-lf-secondary" title="${escapeHtml(descriptionWithBroker(row))}">${escapeHtml(descriptionWithBroker(row))}</div>`,
            }),
        },
        {
            id: 'category',
            header: () => translateOr($_, 'common.category', 'Category'),
            type: 'text',
            width: 120,
            minWidth: 110,
            maxWidth: 160,
            sortable: true,
            filterable: false,
            resizable: true,
            getValue: (row) => categoryLabel(row.category),
            cell: (row) => ({
                type: 'html' as const,
                html: `<span class="inline-flex items-center rounded px-1.5 py-0.5 text-[10px] font-medium ${categoryBadgeClass(row.category)}" data-testid="other-period-effects-category-${escapeHtml(row.key)}">${escapeHtml(categoryLabel(row.category))}</span>`,
            }),
        },
        {
            id: 'period-pnl',
            header: () => translateOr($_, 'dashboard.periodPnl', 'Period P&L'),
            type: 'number',
            width: 150,
            minWidth: 140,
            maxWidth: 190,
            sortable: true,
            filterable: false,
            resizable: true,
            align: 'right',
            getValue: (row) => row.periodPnl ?? 0,
            // Moves to its new value after a refresh (86 ANIM step 2); a new display currency jumps.
            cell: (row) => {
                const value = row.periodPnl;
                if (value == null) return {type: 'html' as const, html: `<span class="font-medium tabular-nums ${amountColorClass(value)}">${escapeHtml(formatAmount(value))}</span>`};
                const showSign = value !== 0;
                return {type: 'custom' as const, component: TweenedCell, props: {value, format: (shown: number) => formatCurrencyAmountPlain(shown, displayCurrency, {showSign}), jumpKey: displayCurrency, class: `font-medium tabular-nums ${amountColorClass(value)}`}};
            },
        },
        {
            id: 'broker',
            header: () => translateOr($_, 'common.broker', 'Broker'),
            type: 'text',
            width: 190,
            minWidth: 150,
            maxWidth: 240,
            sortable: true,
            filterable: false,
            resizable: true,
            getValue: (row) => row.brokerName ?? '',
            cell: (row) => {
                // «Globale» (project 74): a kind summed over several brokers shows their icons
                if (row.brokerIds.length > 1) {
                    return {
                        type: 'custom' as const,
                        component: BrokerBadgeStack,
                        props: {brokers: row.brokerIds.map((id) => getBrokerInfo(id) ?? {id, name: `#${id}`}), size: 14},
                    };
                }
                // A «Globale» row of one broker names it in `broker_ids` only (project 74): its badge, the description bare
                const single = row.brokerIds.length === 1 && row.brokerId == null ? (getBrokerInfo(row.brokerIds[0]) ?? {id: row.brokerIds[0], name: `#${row.brokerIds[0]}`}) : null;
                if (single) {
                    return {
                        type: 'custom' as const,
                        component: BrokerBadge,
                        props: {broker: single, size: 14, showName: true, tooltip: single.name ?? null, nameClass: 'text-xs'},
                    };
                }
                if (row.brokerId != null && row.brokerName) {
                    return {
                        type: 'custom' as const,
                        component: BrokerBadge,
                        props: {
                            broker: {id: row.brokerId, name: row.brokerName},
                            size: 14,
                            showName: true,
                            tooltip: row.brokerName,
                            nameClass: 'text-xs',
                        },
                    };
                }

                if (row.brokerName) {
                    return {
                        type: 'html' as const,
                        html: `<span class="block truncate text-lf-secondary">${escapeHtml(row.brokerName)}</span>`,
                    };
                }

                return {
                    type: 'html' as const,
                    html: '<span class="text-lf-muted">—</span>',
                };
            },
        },
    ]);

    function syncRowTestIds() {
        if (!tableShell) return;

        for (const row of rows) {
            const rowElement = tableShell.querySelector<HTMLTableRowElement>(`tr[data-row-id="${row.key}"]`);
            if (!rowElement) continue;

            rowElement.setAttribute('data-testid', `other-period-effects-row-${row.key}`);

            const cells = rowElement.querySelectorAll('td');
            cells[2]?.setAttribute('data-testid', `other-period-effects-pnl-${row.key}`);
        }
    }

    $effect(() => {
        if (!tableShell) return;
        rows;

        const observer = new MutationObserver(() => {
            syncRowTestIds();
        });

        observer.observe(tableShell, {
            subtree: true,
            childList: true,
            attributes: true,
            attributeFilter: ['data-row-id'],
        });

        syncRowTestIds();

        return () => {
            observer.disconnect();
        };
    });
</script>

{#if rows.length > 0}
    <section class="mt-3 rounded-lg border border-lf-subtle/80 bg-lf-panel/80" data-testid="other-period-effects-table">
        <div class="border-b border-lf-subtle/80 px-3 py-2" data-testid="other-period-effects-header">
            <h3 class="text-[11px] font-semibold uppercase tracking-wide text-lf-secondary">
                {translateOr($_, 'dashboard.otherPeriodEffects', 'Other Period Effects')}
            </h3>
            <p class="mt-0.5 text-[11px] text-lf-muted">
                {translateOr($_, 'dashboard.otherPeriodEffectsSubtitle', 'Effects that contribute to period P&L but are not linked to a specific asset')}
            </p>
        </div>

        <div bind:this={tableShell} class="other-period-effects-datatable">
            <DataTable
                data={rows}
                {columns}
                getRowId={(row) => row.key}
                storageKey="dashboard-other-period-effects"
                enableSelection={false}
                selectionMode="none"
                enableActions={false}
                enablePagination={false}
                enableColumnVisibility={false}
                enableColumnFilters={false}
                enableSorting={false}
                enableColumnResize={true}
                enableContextMenu={false}
                tableLayout="fixed"
            />
        </div>
    </section>
{/if}

<style>
    .other-period-effects-datatable :global(.table-wrapper) {
        border: none;
        border-radius: 0;
        background: transparent;
    }

    .other-period-effects-datatable :global(.datatable) {
        background: transparent;
    }

    .other-period-effects-datatable :global(.datatable thead) {
        background: color-mix(in oklab, var(--lf-surface-card) 50%, transparent);
    }

    .other-period-effects-datatable :global(.datatable th) {
        padding: 0.5rem 0.75rem;
        font-size: 0.6875rem;
    }

    .other-period-effects-datatable :global(.datatable td) {
        padding: 0.5rem 0.75rem;
        font-size: 0.75rem;
        border-bottom-color: var(--lf-border-subtle);
        background: transparent;
    }

    .other-period-effects-datatable :global(.datatable tbody tr) {
        background: transparent;
    }

    .other-period-effects-datatable :global(.datatable tbody tr:hover) {
        background: transparent;
    }

    .other-period-effects-datatable :global(.datatable tbody tr:last-child td) {
        border-bottom: none;
    }
</style>
