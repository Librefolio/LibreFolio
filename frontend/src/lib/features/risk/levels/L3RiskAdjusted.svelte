<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import type {Snippet} from 'svelte';
    import type DataTable from '$lib/components/table/DataTable.svelte';
    import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';

    import {resultByCode} from '../riskAnalysisHelpers';
    import RiskBarsBeside from '../RiskBarsBeside.svelte';
    import RiskReturnLevel from '../RiskReturnLevel.svelte';
    import {measuredUnderAYear, type RiskReturnRow} from '../riskReturnLevel';
    import {portfolioReturn, type PortfolioReturn} from './riskLevelNav';
    import {buildRiskAdjusted, uncoveredWeight} from './levelHelpers';
    import {buildRiskReturnPoints, buildRiskReturnRows, kpiPerimeter} from './l3Helpers';
    import {usedRiskFreeRate} from '../riskFreeRate';

    /**
     * L3 — "am I being paid for this risk?"
     *
     * The only one of the four that looks outward. Sharpe, Sortino and beta used to appear as
     * orphan cards; they were never bad metrics, they were metrics without a home, and the
     * question is the home.
     *
     * **One table, the portfolio first** (developer's review of 06/10/2026: «leviamo le 4 card
     * perchè si assorbono nella tabella»). The four cards became the portfolio's row: the
     * portfolio opens the table, the benchmark follows, each tinted like its dot, then every
     * holding — the same table, chart and notes as Asset Global's L3° (`RiskReturnLevel`).
     * Sortino comes before Sharpe in it, as it did on the cards: Sharpe divides by *total*
     * volatility, so it punishes violent rises exactly as it punishes falls. Sharpe stays,
     * because it is the number most readers have met elsewhere. Neither is a grade.
     *
     * ⚠️ THE PORTFOLIO'S ROW IS READ ON THE PORTFOLIO AS IT WAS REALLY HELD, AND THE TITLE SAYS SO.
     * Its Sortino and Sharpe come from the historical wave, its beta and correlation from the
     * comparison on the same series (release 1.5, Trajectory). The title reads the series from the
     * payload's `metadata`, never assumes it.
     */
    interface Props {
        /** The historical wave: the portfolio's KPI and its risk/return pair are read here. */
        historicalResults: RiskAnalyticResult[];
        /** The `current_composition` wave: today's holdings' risk/return points live in it. */
        currentResults?: RiskAnalyticResult[];
        comparisonResult: RiskAnalyticResult | null;
        /** Name of the benchmark beta is measured against, when one is chosen. */
        benchmarkName?: string | null;
        /** Display names for the table's rows and the chart's dots, resolved by the panel. */
        assetNames?: Record<number, string>;
        /** Each asset's icon, for the table, resolved by the panel. */
        assetIcons?: ReadonlyMap<number, string>;
        loading?: boolean;
        /** The table's instance, for the column menu the panel draws beside the level's manual icon. */
        tableRef?: DataTable<RiskReturnRow>;
        /** The Portfolio's row as it stands in the table, for the tab's menu (TJ-F8). */
        portfolio?: PortfolioReturn | null;
        /** CF-6c: the yearly bars, beside the scatter; the panel owns them (they ask the engine). */
        bars?: Snippet;
    }

    let {historicalResults, currentResults = [], comparisonResult, benchmarkName = null, assetNames = {}, assetIcons = new Map(), loading = false, tableRef = $bindable(), portfolio = $bindable(null), bars}: Props = $props();
    let perimeter = $derived(kpiPerimeter(historicalResults));
    let portfolioLabel = $derived($t('risk.levels.l3.scatter.portfolioName'));
    let figures = $derived(buildRiskAdjusted(historicalResults, comparisonResult));
    let perimeterLabel = $derived(perimeter === null ? '' : $t(`risk.levels.l3.perimeter.${perimeter}`));
    // The perimeter the cards used to state, now said once, beside the table's title.
    let title = $derived(perimeterLabel ? `${$t('risk.levels.l3.scatter.title')} · ${perimeterLabel}` : $t('risk.levels.l3.scatter.title'));

    // One basis per row: the holdings, their weights and what is outside are today's; the portfolio's dot, row and line
    // are its real series.
    let riskReturnResult = $derived(resultByCode(currentResults, 'asset_risk_return'));
    let portfolioReturnResult = $derived(resultByCode(historicalResults, 'asset_risk_return'));
    let points = $derived(
        buildRiskReturnPoints({
            riskReturnResult,
            portfolioReturnResult,
            comparisonResult,
            assetNames,
            benchmarkName,
            portfolioLabel,
            details: {
                weight: (share) => $t('risk.levels.l3.scatter.tooltip.weight', {values: {share}}),
                benchmark: $t('risk.levels.l3.scatter.tooltip.benchmark'),
                heldBenchmark: (share) => $t('risk.levels.l3.scatter.tooltip.heldBenchmark', {values: {share}}),
            },
        }),
    );
    // What the scatter leaves out, named by what it is. `cash_weight` alone used to
    // be printed as "cash", and on a portfolio whose unpriced holdings were a third
    // of it — with no cash at all — the sentence announced a third in cash. The split
    // is L2's own (`uncoveredWeight`), so the two levels cannot tell it differently;
    // when it is unknown, neither sentence is said rather than call it all cash.
    /**
     * The rate the answers on screen were charged (RN-21): the Sharpe and Sortino helps name it.
     * The risk/return answer's, else the benchmark's, else the portfolio's KPI; 0 when none names one. The line has its
     * own, on the dot it runs through.
     */
    let chargedRate = $derived(usedRiskFreeRate(riskReturnResult) ?? usedRiskFreeRate(comparisonResult) ?? usedRiskFreeRate(resultByCode(historicalResults, 'historical_kpi')) ?? 0);
    let uncovered = $derived(uncoveredWeight(riskReturnResult));
    let outside = $derived(uncovered === null ? null : {cash: uncovered.cash, unpriced: uncovered.unpriced});

    let rows = $derived(
        buildRiskReturnRows({
            riskReturnResult,
            portfolioReturnResult,
            comparisonResult,
            assetNames,
            benchmarkName,
            portfolioLabel,
            portfolioKpi: {sortino: figures.sortino, sharpe: figures.sharpe, volatility: figures.volatility},
        }),
    );
    // Beta and correlation need a benchmark the comparison actually measured.
    let benchmarkApplies = $derived(figures.beta !== null || rows.some((row) => row.role === 'benchmark'));

    $effect.pre(() => {
        portfolio = portfolioReturn(rows);
    });
</script>

<div class="space-y-4" data-testid="risk-l3" data-perimeter={perimeter ?? ''} data-risk-free-rate={chargedRate}>
    {#if loading && rows.length === 0}
        <div class="h-40 animate-pulse rounded-lg bg-lf-panel" data-testid="risk-l3-loading"></div>
        <!-- The yearly bars do not wait for the table: they ask on their own (TJ-F7). -->
        {#if bars}
            <RiskBarsBeside {bars} />
        {/if}
    {:else if rows.length === 0}
        <p class="text-sm text-lf-muted" data-testid="risk-l3-empty">{$t('risk.states.unavailable')}</p>
        {@render bars?.()}
    {:else}
        <!-- The table, the chart and their notes are the shared level's (`RiskReturnLevel`, with
             the lab's L3°). This page declares the weight, the ratios and — with a benchmark —
             beta and correlation; its blocks keep the `risk-l3-*` names, and its cells take
             `risk-l3-row-*`, so they never collide with another `risk-l3-*` name. -->
        <RiskReturnLevel
            {rows}
            {points}
            capabilities={{weight: true, ratios: true, benchmark: benchmarkApplies}}
            {assetIcons}
            testIdPrefix="risk-l3"
            cellTestIdPrefix="risk-l3-row"
            storageKey="risk-l3"
            {title}
            labels={{
                volatility: $t('risk.levels.l3.scatter.axisVolatility'),
                return: $t('risk.levels.l3.scatter.axisReturn'),
                capitalMarketLine: $t('risk.levels.l3.scatter.line'),
            }}
            riskFreeRate={chargedRate}
            underAYear={measuredUnderAYear([riskReturnResult, portfolioReturnResult, comparisonResult])}
            {outside}
            bind:tableRef
            {bars}
            chartTitle={bars ? $t('risk.levels.l3.scatter.chartTitleStill') : undefined}
        />
    {/if}
</div>
