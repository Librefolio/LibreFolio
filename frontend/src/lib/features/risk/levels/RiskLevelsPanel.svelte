<script lang="ts">
    import {tick, untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type {RiskAnalyticResult, RiskScope} from '$lib/features/risk/riskStore.svelte';
    import {createRiskPanelController, discardedErrorCodes, LEVEL_ON_DEMAND_ANALYSES, type RiskSyncCompletion} from '$lib/features/risk/riskPanelController.svelte';
    import {setTweenHydration} from '$lib/components/ui/TweenedValue.svelte';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {assetStoreVersion, getAllAssets, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {assetSelectOrder} from '$lib/components/ui/select/assetPicker';
    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import type DataTable from '$lib/components/table/DataTable.svelte';
    import type {RiskReturnRow} from '../riskReturnLevel';
    import {withWholeBroker} from '../riskRequest';

    import L1HowMuchItHurts from './L1HowMuchItHurts.svelte';
    import HowItMoves from './HowItMoves.svelte';
    import L2Diversification from './L2Diversification.svelte';
    import L3Benchmark from './L3Benchmark.svelte';
    import L3BenchmarkBars from './L3BenchmarkBars.svelte';
    import L3RiskAdjusted from './L3RiskAdjusted.svelte';
    import L3Trajectory from './L3Trajectory.svelte';
    import L3WindowControls from './L3WindowControls.svelte';
    import PageSyncModal from '$lib/components/ui/modals/PageSyncModal.svelte';
    import {getConfiguredPairSlugs} from '$lib/stores/reference/fxRoutesStore';
    import {buildSyncTargets, type SyncTargets} from '../syncTargets';
    import type {BarsSyncGap} from './benchmarkBars';
    import {createL3TrajectoryState} from './l3TrajectoryState.svelte';
    import {createYearlyBarsState} from './l3YearlyBarsState.svelte';
    import L4WhatIf from './L4WhatIf.svelte';
    import L4Replay from './l4/L4Replay.svelte';
    import {replaySectionView} from './l4/scenarioHelpers';
    import L4Shock from './l4/L4Shock.svelte';
    import L4Simulation from './l4/L4Simulation.svelte';
    import RiskLevelNav, {type RiskNavQuestion} from './RiskLevelNav.svelte';
    import RiskLevelSection from './RiskLevelSection.svelte';
    import {isNarrowTab, QUESTION_SHORT_KEYS, QUESTION_TITLE_KEYS, questionBadges, questionProblem, riskQuestions, type PortfolioReturn, type QuestionProblem, type QuestionSources, type RiskQuestionId} from './riskLevelNav';
    import RiskPanelHeader from './RiskPanelHeader.svelte';
    import {leadDivergence, buildConcentration, buildDivergenceRows, buildHurtRows, degradedResults, resultReasons, resultErrorCodes, resultErrorValues, levelMetadata, comparedAssetId, uncoveredWeight} from './levelHelpers';
    import {levelErrorHealth, partialNotice} from './partialNotice';
    import RiskPartialNotice from './RiskPartialNotice.svelte';
    import {resultByCode, resultByInstance, DAILY_VAR_INSTANCE, MONTHLY_VAR_INSTANCE} from '../riskAnalysisHelpers';
    import {buildMoveFigures, moveLead} from '../moveFigures';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {riskFreeRate} from '../riskFreeRateStore.svelte';
    import {goto} from '$app/navigation';
    import {buildTabUrlFromLocation} from '$lib/utils/url/tabUrl';
    import {jumpToStart, scrollStartIntoView, START_GAP} from '$lib/utils/layout/headerOffset';
    import L4Rates from './l4/L4Rates.svelte';
    import {rateShockAvailability} from './l4/scenarioHelpers';

    /**
     * The four levels of risk, as one component.
     *
     * Dashboard and Broker Detail mount *this*, and differ only in `scope` —
     * plus the title and the date source, which are strings, not structure. They
     * are not two similar pages: they are one page seen through two scopes, and
     * the moment they become two components the reader loses the ability to
     * compare them, which is the property this whole redesign exists to build.
     *
     * Each level is a question, asked in order of how much it costs to answer:
     *
     *   L1 how much can it hurt   — open, observed facts only
     *   L2 am I diversified       — open, already in the payload
     *   L3 am I paid for the risk — open, looks outward
     *   L4 what if                — closed, and the only one that asks the server
     */
    interface Props {
        scope: RiskScope;
        dateStart: string;
        dateEnd: string;
        targetCurrency: string;
        title?: string;
        /** Shown under the title; used by Dashboard to flag an active filter. */
        subtitle?: string;
        /**
         * The page shows its amounts whole, not at the owner's share (Broker Detail, MF6-3, developer's decision D4): a portfolio
         * scope is then queried with `apply_ownership_share: false`, so the stress impacts and the scope value match the page's.
         */
        wholeBroker?: boolean;
        /** Marks a scope that is a subset of the whole portfolio, as Broker Detail is. */
        internalSubset?: boolean;
        /**
         * What the scope is worth, so L1 can put money beside every percentage.
         *
         * Must be the value of **this scope**, not of whatever the page happens to
         * be showing elsewhere. The Dashboard asks over the brokers of the summary
         * on screen (RSK-F), so the summary's net worth is this scope's; a host
         * whose figures answer another scope passes `null` instead. A missing
         * amount is a blank; a mismatched one is a wrong answer that reads as a
         * right one.
         */
        scopeValue?: number | null;
        /** Asset ids in scope, seeding the names and the scenario editors. */
        assetIds?: number[];
        refreshVersion?: number;
        onsynced?: (detail: RiskSyncCompletion) => void | Promise<void>;
        /** One asset's type (the Asset Detail): a bond without a duration says so in its «What if…?» (RN-25). */
        assetType?: string | null;
    }

    let {scope, dateStart, dateEnd, targetCurrency, title = '', subtitle = '', wholeBroker = false, internalSubset = false, scopeValue = null, assetIds = [], refreshVersion = 0, onsynced, assetType = null}: Props = $props();

    // The reader's risk-free rate (RN-21): one value for every risk page, read from its store. A change is a new
    // question: the controller's signature carries it, so the answers that read it are asked again.
    let appliedRiskFreePercent = $derived(riskFreeRate.percent);

    const controller = createRiskPanelController(() => ({scope: withWholeBroker(scope, wholeBroker), dateStart, dateEnd, targetCurrency, appliedRiskFreePercent, refreshVersion}), {
        onsynced: (detail) => onsynced?.(detail),
        // Page cache: a failed refresh of the figures on screen keeps them, and says so.
        onrefreshfailed: () => toasts.error($t('risk.states.loadFailed')),
        // L1 is the only consumer of these two, and both are opt-in so that
        // turning them on here cannot change what any other surface requests.
        includeDrawdownSummary: true,
        includeMonthlyVar: true,
        // L3's risk/return pair, asked in both waves: the holdings are read from today's composition, the portfolio's own
        // dot, row and line from its real series, like its Sortino, Sharpe and beta (release 1.5, Trajectory).
        // One asset draws no L3 (81 U29), so it does not ask for what only L3 reads. The kind of scope never changes while
        // the panel is mounted (the page remounts it), so reading it once is the intent.
        includeRiskReturn: untrack(() => scope.kind !== 'asset'),
        // RN-25: the asset's rates scenario rides in the same wave; the catalogue offers it on one asset only.
        includeRateShock: true,
    });
    /** The benchmark L3's picker confirmed: the trajectory asks its layers with it. Undefined while it confirms. */
    let confirmedBenchmark = $state<number | null | undefined>(undefined);
    // L3 over time (release 1.5, Trajectory): asked when the backend publishes its layers, else L3 stays the still view.
    const trajectory = createL3TrajectoryState(
        () => ({
            scope: withWholeBroker(scope, wholeBroker),
            dateStart,
            dateEnd,
            targetCurrency,
            riskFreePercent: appliedRiskFreePercent,
            benchmarkId: confirmedBenchmark,
            catalog: controller.catalog,
            // A reload of the page's figures replaces them: what a write made old is asked again with them.
            reloadMark: controller.historicalResults,
        }),
        {onrefreshfailed: () => toasts.error($t('risk.states.loadFailed'))},
    );
    /** The assets marked «benchmark», for L3's yearly bars; null until the asset list is in. */
    let flaggedBenchmarks = $derived.by(() => {
        void $assetStoreVersion;
        const assets = getAllAssets();
        if (assets.length === 0) return null;
        return assetSelectOrder(assets.filter((asset) => asset.is_benchmark === true)).map((asset) => ({id: asset.id, name: asset.display_name}));
    });
    // L3's yearly bars (TJ-F7) cover the whole life of the portfolio: asked with the first wave, not on the period.
    const yearlyBars = createYearlyBarsState(
        () => ({
            scope: withWholeBroker(scope, wholeBroker),
            dateStart,
            currency: targetCurrency,
            catalog: controller.catalog,
            chosenId: confirmedBenchmark,
            chosenName: typeof confirmedBenchmark === 'number' ? (getAssetInfo(confirmedBenchmark)?.display_name ?? null) : null,
            flagged: flaggedBenchmarks,
            reloadMark: controller.historicalResults,
            syncable: (assetId) => {
                void $assetStoreVersion;
                return Boolean(getAssetInfo(assetId)?.provider_code);
            },
        }),
        {onrefreshfailed: () => toasts.error($t('risk.states.loadFailed'))},
    );
    /**
     * The sync window of the bars that are missing (TJ-F10). Here and not in the bars' box, which is made again when L3
     * changes view; and fixed when it opens, since the reload it starts may leave nothing missing under its results.
     */
    let barsSync = $state.raw<(SyncTargets & {start: string; end: string}) | null>(null);
    let barsSyncOpen = $state(false);
    function openBarsSync(gap: BarsSyncGap): void {
        barsSync = {...buildSyncTargets(gap.assetIds, targetCurrency, getAssetInfo, getConfiguredPairSlugs()), start: gap.start, end: gap.end};
        barsSyncOpen = true;
    }
    // Cards served from the risk cache appear at their value instead of counting up from 0.
    setTweenHydration(() => controller.hydratedFromCache);

    let historicalResults = $derived(controller.historicalResults);
    let currentResults = $derived(controller.currentResults);
    let contributionResult = $derived(resultByCode(currentResults, 'risk_contribution'));
    /** The asset's rates scenario (RN-25): the tool, a bond's missing duration, or nothing. */
    let rateShockResult = $derived(resultByCode(currentResults, 'rate_shock'));
    let rates = $derived(rateShockAvailability(rateShockResult, assetType));
    // `correlation` is requested in the historical wave (`buildBaseAnalytics` in `riskAnalysisHelpers.ts`)
    // and was resolved and handed to nobody. It is not a datum to ask for: it is
    // one already paid for and thrown away.
    let correlationResult = $derived(resultByCode(historicalResults, 'correlation'));
    let initialLoading = $derived(controller.initialLoading);
    /** The Asset Detail's x-ray (RN-17): only the levels and tools that have meaning on one asset. */
    let oneAsset = $derived(scope.kind === 'asset');
    let loadError = $derived(controller.loadError);

    // Each level discloses only the measurements it actually renders. The filter
    // is by explicit code, not "everything in the wave minus what I know about":
    // a blanket filter would report an analytic no level renders as a fault of
    // whichever level happened to catch it — a failure the reader cannot see,
    // cannot check, and cannot act on. `correlation` was that analytic until L2
    // started rendering it, which is why it now travels in L2's disclosures
    // below: **a section that renders two results must declare two.**
    const L1_CODES = ['historical_var', 'drawdown_summary', 'historical_kpi'];
    // The two VaR horizons share an analytic code, so the disclosure names the
    // row the reader is missing rather than repeating "Historical VaR" twice.
    const L1_LABELS = {[DAILY_VAR_INSTANCE]: 'risk.levels.l1.rows.day', [MONTHLY_VAR_INSTANCE]: 'risk.levels.l1.rows.month'};

    let l1Results = $derived(historicalResults.filter((result) => L1_CODES.includes(result.analytic_code)));
    // «How does it move?» (RN-18) reads L1's own answers — the KPI, the 30-day VaR's best window, the drawdown summary —
    // and asks nothing of its own; so it declares nothing either: what failed is said once, in L1's frame.
    let moveFigures = $derived(buildMoveFigures(resultByCode(historicalResults, 'historical_kpi'), resultByInstance(historicalResults, MONTHLY_VAR_INSTANCE), resultByCode(historicalResults, 'drawdown_summary')));
    let moveHeadline = $derived(moveLead(moveFigures, $t));
    // L3 declares what it draws (F2b): the benchmark comparison, the portfolio's KPI and the two risk/return answers,
    // the holdings' and the portfolio's. The KPI is the one L1 reads too: it is named once, under the level that shows it
    // first. The portfolio's answer is named by its row, so it is not read as the holdings' one.
    const L3_LABELS = {...L1_LABELS, 'base-historical-asset_risk_return': 'risk.levels.l3.scatter.portfolioName', portfolio: 'risk.levels.l3.scatter.portfolioName'};
    let l3Kpi = $derived(resultByCode(historicalResults, 'historical_kpi'));
    // One asset draws no L3 (81 U29): nothing of it is declared there.
    // Over time, the trajectory's layers stand where the still view's two risk/return answers stood.
    let l3Drawn = $derived(trajectory.drawn ? Object.values(trajectory.results) : [resultByCode(historicalResults, 'asset_risk_return'), resultByCode(currentResults, 'asset_risk_return')]);
    let l3Results = $derived(oneAsset ? [] : [controller.comparisonResult, l3Kpi, ...l3Drawn]);

    let l1Health = $derived(degradedResults(l1Results, L1_LABELS));
    // Already resolved by code, so it needs no filter.
    let l2Health = $derived(degradedResults([contributionResult, correlationResult]));
    let l3Health = $derived(degradedResults(l3Results, L3_LABELS));

    // What is partial, and why, said once above the levels (developer's decision of
    // 24/09/2026): the same carried-over price or excluded asset used to be repeated
    // under each level that consulted it, and read as four problems. The notice reads
    // the same slices the levels render — never the whole wave, so an analytic no level
    // shows is not reported — and each level keeps only what did not come back at all,
    // named where it is missing. L4, asked on demand, keeps its own disclosure.
    // The two risk/return answers are asked for the same holdings, so a holding's problem can mark both partial: the
    // holdings' answer names it. The portfolio's is named beside it only when it says something the other does not.
    let holdingsPair = $derived(resultByCode(currentResults, 'asset_risk_return'));
    let portfolioPairAddsNothing = $derived.by(() => {
        if (trajectory.drawn || holdingsPair?.status !== 'partial') return false;
        const said = new Set(resultReasons([holdingsPair], $t).map((reason) => reason.message));
        return resultReasons([resultByCode(historicalResults, 'asset_risk_return')], $t).every((reason) => said.has(reason.message));
    });
    let notice = $derived.by(() => {
        const all = partialNotice([...l1Results, contributionResult, correlationResult, ...l3Results], $t, L3_LABELS);
        return portfolioPairAddsNothing ? {...all, partial: all.partial.filter((entry) => entry.instanceId !== 'base-historical-asset_risk_return')} : all;
    });
    /**
     * The level that renders each measurement, claimed in page order, so the notice
     * groups what a cause cost under the questions the reader sees below it
     * (developer's decision of 30/09/2026). The first claim wins: a measurement two
     * levels read — the historical KPI, which L1 and L3 both show — is named once,
     * where the page shows it first, as `uniqueByInstance` counts it once.
     */
    let levelOf = $derived.by(() => {
        const claimed: Record<string, 1 | 2 | 3> = {};
        const claim = (results: ReadonlyArray<RiskAnalyticResult | null | undefined>, level: 1 | 2 | 3) => {
            for (const result of results) if (result && !(result.instance_id in claimed)) claimed[result.instance_id] = level;
        };
        claim(l1Results, 1);
        claim([contributionResult, correlationResult], 2);
        claim(l3Results, 3);
        return claimed;
    });

    // The *codes* of what did not come back at all, from those same slices.
    //
    // Deliberately not folded into the reasons: those carry finished sentences
    // (translated from the backend's key, or its own words), these carry
    // identifiers the section words itself. A level with
    // no rows looks identical whether the analytic is out of scope, short of
    // history, or still in flight — and says "unavailable for the selected
    // data", blaming the reader's portfolio for a limit of the analytic.
    let l1Errors = $derived(resultErrorCodes(l1Results));
    let l2Errors = $derived(resultErrorCodes([contributionResult, correlationResult]));
    // An on-demand answer discarded on every attempt is disclosed where its figures would be: the
    // benchmark comparison under L3, the three what-if steps under L4.
    let l3Errors = $derived([...resultErrorCodes(l3Results), ...discardedErrorCodes(controller.discarded, LEVEL_ON_DEMAND_ANALYSES.l3)]);

    // What each level's figures were computed over. Same slices again: a window
    // reported under a question that did not consult the measurement describes
    // the wrong number, and describing the wrong number is worse than describing
    // none, because it reads as an answer.
    let l1Metadata = $derived(levelMetadata(l1Results));
    let l2Metadata = $derived(levelMetadata([contributionResult, correlationResult]));
    let l3Metadata = $derived(levelMetadata(l3Results));

    /**
     * L4's three steps, for the same reason as the three levels above — and it
     * was the only section without them.
     *
     * `RiskAnalyticResult.validate_status_payload` (`schemas/risk/results.py`)
     * forbids an `unavailable` or `failed` result from carrying an output, so
     * the `{#if output}` each step renders on is not *probably* empty on that
     * branch: it is empty **by contract**. Without this the reader asks for a
     * simulation, the spinner stops, and nothing appears — no figure and no
     * cause. Reachable today with no exotic input at all: a busy worker, a
     * timeout, a series too short.
     *
     * Naming the step and its state is all that is offered. A timeout is not a
     * question the reader can answer, so no remedy is promised — but it is still
     * something they have to be told.
     *
     * The replay enters as `replaySectionView` (D372): its exclusion and coverage
     * warnings, and the error of a replay with nothing left, are read in the
     * replay block beside the number, so the section keeps only its status line.
     */
    let replayView = $derived(replaySectionView(controller.replayResult));
    let l4Results = $derived([controller.stressResult, replayView, controller.simulationResult]);

    /**
     * The status line names each step by the title its block wears below, in the
     * blocks' order.
     *
     * Not by instance, the way L1 tells its two VaR apart. The shock and the replay
     * are both the `stress` analytic, asked one at a time, so both come back as
     * `single-stress`: a label keyed on the instance fits both at once, and without
     * one both read "Stress test" — the replay announced as a shock nobody ran. The
     * section's list is keyed on the same id, and two degraded steps would hand it
     * the same key twice. So the step names the entry and gives it its key; the
     * payload only says how it went.
     */
    const L4_STEP_LABELS = {replay: 'risk.levels.l4.replay', shock: 'risk.levels.l4.shock', simulation: 'risk.levels.l4.simulation'} as const;
    let l4Health = $derived(
        (
            [
                ['replay', replayView],
                ['shock', controller.stressResult],
                ['simulation', controller.simulationResult],
            ] as const
        ).flatMap(([step, result]) => degradedResults([result], result ? {[result.instance_id]: L4_STEP_LABELS[step]} : {}).map((entry) => ({...entry, instanceId: `l4-${step}`}))),
    );
    let l4Reasons = $derived(resultReasons(l4Results, $t));
    let l4Errors = $derived([...resultErrorCodes(l4Results), ...discardedErrorCodes(controller.discarded, LEVEL_ON_DEMAND_ANALYSES.l4)]);
    let l4Metadata = $derived(levelMetadata(l4Results));

    /**
     * The benchmark's name, resolved where every other name already is.
     *
     * Read from the comparison *answer* rather than from the picker, so the label
     * under beta names the reference the number was actually computed against —
     * not the one the reader has just selected but not yet run.
     */
    let benchmarkName = $derived.by(() => {
        void $assetStoreVersion;
        const id = comparedAssetId(controller.comparisonResult);
        if (id === null) return null;
        return getAssetInfo(id)?.display_name ?? `#${id}`;
    });

    let divergenceRows = $derived(buildDivergenceRows(contributionResult));
    let lead = $derived(leadDivergence(divergenceRows));

    /**
     * Names for every asset the answer mentions.
     *
     * Derived here rather than passed in: both pages would compute the same map
     * from the same store, and two copies of one rule is how the two pages start
     * drifting apart.
     */
    let assetNames = $derived.by(() => {
        void $assetStoreVersion;
        const ids = new Set<number>(assetIds);
        divergenceRows.forEach((row) => ids.add(row.assetId));
        const names: Record<number, string> = {};
        for (const assetId of ids) names[assetId] = getAssetInfo(assetId)?.display_name ?? `#${assetId}`;
        // The trajectory's subjects and holdings, the benchmark included: each carries its own name, used until the store has one.
        for (const {assetId} of [...Object.values(trajectory.tracks?.subjects ?? {}), ...Object.values(trajectory.tracks?.portfolio?.holdings ?? {})]) {
            const name = getAssetInfo(assetId)?.display_name;
            if (name) names[assetId] = name;
        }
        return names;
    });
    /** What the refusals' sentences are filled with: the assets sold short, by name. */
    let errorValues = $derived(resultErrorValues([...l1Results, contributionResult, correlationResult, ...l3Results, ...l4Results], assetNames));

    /**
     * L3's table, for its column menu beside the level's manual icon — the lab's place for it
     * (developer's review of 06/10/2026: «nello stesso punto»). Set only while the table is on screen.
     */
    let l3Table = $state<DataTable<RiskReturnRow>>();

    /**
     * Each asset's icon, for L3's table: its own, or its type's, by the lab's rule — the benchmark's
     * too, whose row the table adds when nobody holds it.
     */
    let assetIcons = $derived.by(() => {
        void $assetStoreVersion;
        const icons = new Map<number, string>();
        const benchmarkId = comparedAssetId(controller.comparisonResult);
        const ids = [...Object.keys(assetNames).map(Number), ...(benchmarkId === null ? [] : [benchmarkId])];
        for (const assetId of ids) {
            const info = getAssetInfo(assetId);
            if (info) icons.set(assetId, info.icon_url || getAssetTypeIconUrl(info.asset_type));
        }
        return icons;
    });

    /** L2's headline, generated from the data — or empty when nothing stands out. */
    let l2Lead = $derived.by(() => {
        if (!lead) return '';
        return $t('risk.levels.l2.lead', {
            values: {
                name: assetNames[lead.assetId] ?? `#${lead.assetId}`,
                weight: formatPercent(lead.weight, {scale: 100, signed: false, digits: 0}),
                contribution: formatPercent(lead.contribution, {scale: 100, signed: false, digits: 0}),
            },
        });
    });

    // ---- the way among the questions (TJ-F8) ----
    // On a narrow tab one question shows at a time and the others stay mounted: nothing is asked again, and what the
    // reader typed, moved or sorted is there when they come back. The width is the tab's own, not the screen's.
    let width = $state(0);
    let narrow = $derived(isNarrowTab(width));
    let chosen = $state<RiskQuestionId>('l1');
    let sections = $state<Partial<Record<RiskQuestionId, RiskLevelSection>>>({});
    let topRef = $state<HTMLElement | null>(null);
    /** L3's Portfolio row on screen: it follows the time bar and the window, and so do the menu's. */
    let l3Portfolio = $state<PortfolioReturn | null>(null);

    let sources = $derived<QuestionSources>({
        falls: Object.fromEntries(buildHurtRows(historicalResults).map((row) => [row.id, row.loss])),
        rally: moveFigures?.rally?.gain ?? null,
        bestDay: moveFigures?.bestDay ?? null,
        omega: moveFigures?.omega ?? null,
        bets: buildConcentration(contributionResult)?.effectiveNumberOfAssets ?? null,
        positions: divergenceRows.length,
        uncovered: uncoveredWeight(contributionResult)?.total ?? null,
        portfolio: l3Portfolio,
    });
    /** «How does it move?» reads L1's answers: what they lack is said once, under L1. */
    let problems = $derived<Record<RiskQuestionId, QuestionProblem | null>>({
        l1: questionProblem(levelErrorHealth(l1Health), l1Errors),
        move: null,
        l2: questionProblem(levelErrorHealth(l2Health), l2Errors),
        l3: questionProblem(levelErrorHealth(l3Health), l3Errors),
        l4: questionProblem(l4Health, l4Errors, l4Reasons.length),
    });
    let questions = $derived<RiskNavQuestion[]>(
        riskQuestions(oneAsset).map((id) => ({
            id,
            title: $t(QUESTION_TITLE_KEYS[id]),
            short: $t(QUESTION_SHORT_KEYS[id]),
            badges: questionBadges(id, sources, $t),
            // «What if…?» has no figure: a portfolio reads its tools, one asset has others.
            caption: id === 'l4' && !oneAsset ? $t('risk.levels.nav.figure.l4') : '',
            problem: problems[id],
        })),
    );
    let place = $derived((id: RiskQuestionId) => ({away: narrow && id !== chosen, alone: narrow && id === chosen}));

    async function goTo(id: RiskQuestionId, under: number): Promise<void> {
        if (narrow) {
            chosen = id;
            await tick();
            scrollStartIntoView(topRef);
            return;
        }
        const section = sections[id];
        section?.reveal();
        await tick();
        jumpToStart(section?.start(), under + START_GAP);
        section?.focusStart();
    }
</script>

<div bind:clientWidth={width} class="space-y-4 text-lf-primary" data-testid="risk-levels-panel" data-scope={scope.kind} data-catalog={controller.catalogState} data-busy={initialLoading || (!loadError && (trajectory.busy || yearlyBars.busy)) ? 'true' : 'false'}>
    <!-- One asset: the Asset Detail toolbar holds the page's one Refresh (Y11, decision 48), so the header draws no sync of its own;
         its docs icon opens the Asset Detail's own page, in the asset's words (RN-17 c). -->
    <RiskPanelHeader {controller} {title} {subtitle} {internalSubset} {assetIds} {dateStart} {dateEnd} {targetCurrency} showActions={!oneAsset} {oneAsset} riskFreeRate={oneAsset} />

    {#if !loadError}
        <RiskPartialNotice partial={notice.partial} reasons={notice.reasons} {levelOf} />

        <div bind:this={topRef} class="mb-0 h-0" aria-hidden="true"></div>
        <RiskLevelNav {questions} {narrow} {chosen} startOf={(id) => sections[id]?.start()} onpick={goTo} />

        <!-- Every level links the risk-metrics index, without an anchor: an anchor would break on the
             translated sites until the index is translated (coordinator's mapping, 29/09/2026). The
             frame places the icon — beside the toggle on L4, which is collapsible. -->
        <RiskLevelSection bind:this={sections.l1} {...place('l1')} level={1} title={$t('risk.levels.l1.title')} testId="risk-level-1" docsPath="financial-theory/technical-analysis/risk-metrics/" health={levelErrorHealth(l1Health)} errorCodes={l1Errors} {errorValues} metadata={l1Metadata}>
            <L1HowMuchItHurts {historicalResults} {scopeValue} currency={targetCurrency} loading={initialLoading} />
        </RiskLevelSection>

        <!-- RN-18 (Q21 c, Q22 a): the positive twin of L1, the same block on every surface. No health of its own: its answers
             are L1's, and a second amber frame would repeat L1's word for word. -->
        <RiskLevelSection bind:this={sections.move} {...place('move')} level="move" title={$t('risk.levels.move.title')} lead={moveHeadline} testId="risk-level-move" docsPath="financial-theory/technical-analysis/risk-metrics/">
            <HowItMoves figures={moveFigures} {scopeValue} currency={targetCurrency} loading={initialLoading} />
        </RiskLevelSection>

        <!-- One asset (RN-17): nothing to diversify — correlation and risk contribution do not declare the asset scope. -->
        {#if !oneAsset}
            <RiskLevelSection
                bind:this={sections.l2}
                {...place('l2')}
                level={2}
                title={$t('risk.levels.l2.title')}
                lead={l2Lead}
                testId="risk-level-2"
                docsPath="financial-theory/technical-analysis/risk-metrics/"
                health={levelErrorHealth(l2Health)}
                errorCodes={l2Errors}
                {errorValues}
                metadata={l2Metadata}
            >
                <L2Diversification {contributionResult} {correlationResult} {assetNames} loading={initialLoading} />
            </RiskLevelSection>
        {/if}

        <!-- One asset: no benchmark level (81 U29, developer): one asset beside one reference is not a table worth drawing. The rate field then sits under the period line, where L1's semi-deviation still reads it. -->
        {#if !oneAsset}
            {#snippet l3Actions()}
                <ColumnVisibilityToggle tableRef={l3Table} />
            {/snippet}
            <!-- CF-6c: the yearly bars, beside the scatter; they ask the engine, so the panel owns them. Where the engine
                 does not offer them there is nothing to draw, and the chart keeps the whole row.
                 Declared outside the section: a snippet among a component's children becomes one of its props. -->
            {#snippet l3Bars()}
                <L3BenchmarkBars bars={yearlyBars} onsync={openBarsSync} />
            {/snippet}

            <RiskLevelSection
                bind:this={sections.l3}
                {...place('l3')}
                level={3}
                title={$t('risk.levels.l3.title')}
                testId="risk-level-3"
                docsPath="financial-theory/technical-analysis/risk-metrics/"
                health={levelErrorHealth(l3Health)}
                errorCodes={l3Errors}
                {errorValues}
                metadata={l3Metadata}
                actions={l3Table ? l3Actions : undefined}
            >
                <L3Benchmark {controller} riskFreePercent={appliedRiskFreePercent} period={{start: dateStart, end: dateEnd}} currency={targetCurrency} bind:confirmed={confirmedBenchmark} />
                {#if trajectory.drawn}
                    <L3Trajectory {trajectory} {assetNames} {assetIcons} bind:tableRef={l3Table} bind:portfolio={l3Portfolio} bars={yearlyBars.phase === 'off' ? undefined : l3Bars} />
                {:else}
                    <!-- The rows of the still view stand as far apart as the moving view’s. -->
                    <div class="space-y-4">
                        {#if trajectory.available}
                            <!-- Another window is another question: the way out of a window whose tracks did not come. -->
                            <L3WindowControls window={trajectory.window} onchoose={trajectory.choose} />
                            <p class="text-xs text-lf-warning" data-testid="risk-l3-trajectory-unavailable">{$t('risk.levels.l3.trajectory.unavailable')}</p>
                        {/if}
                        <L3RiskAdjusted
                            bind:tableRef={l3Table}
                            bind:portfolio={l3Portfolio}
                            {historicalResults}
                            {currentResults}
                            {assetNames}
                            {assetIcons}
                            comparisonResult={controller.comparisonResult}
                            {benchmarkName}
                            loading={initialLoading}
                            bars={yearlyBars.phase === 'off' ? undefined : l3Bars}
                        />
                    </div>
                {/if}
            </RiskLevelSection>
        {/if}

        <!-- Closed until asked for, and the scenario catalogue is fetched on that
             first open only: reopening a drawer is not a change of question, so
             it must not start the work over. -->
        <RiskLevelSection
            bind:this={sections.l4}
            {...place('l4')}
            level={4}
            title={$t('risk.levels.l4.title')}
            lead={oneAsset ? '' : $t('risk.levels.l4.lead')}
            collapsible
            testId="risk-level-4"
            docsPath="financial-theory/technical-analysis/risk-metrics/"
            health={l4Health}
            reasons={l4Reasons}
            errorCodes={l4Errors}
            {errorValues}
            metadata={l4Metadata}
            onfirstopen={() => controller.loadScenarioCatalog()}
        >
            <L4WhatIf {controller} rates={rates === 'tool' ? ratesTool : undefined} notes={rates === 'missing' ? ratesMissing : undefined}>
                {#snippet replay()}
                    <L4Replay {controller} {assetNames} currency={targetCurrency} {dateStart} {dateEnd} {scopeValue} />
                {/snippet}
                {#snippet shock()}
                    <L4Shock {controller} {assetNames} currency={targetCurrency} withoutTypeShock={oneAsset} {scopeValue} />
                {/snippet}
                {#snippet simulation()}
                    <L4Simulation {controller} {dateEnd} />
                {/snippet}
            </L4WhatIf>
        </RiskLevelSection>
    {/if}
</div>

{#if barsSync}
    <PageSyncModal bind:open={barsSyncOpen} dateStart={barsSync.start} dateEnd={barsSync.end} assets={barsSync.assets} fxPairs={barsSync.fxPairs} onsynced={(detail) => controller.handleSynced(detail)} onclose={() => (barsSyncOpen = false)} />
{/if}

{#snippet ratesTool()}
    <L4Rates result={rateShockResult} currency={targetCurrency} {scopeValue} />
{/snippet}
{#snippet ratesMissing()}
    <!-- RN-25: on a bond the reader expects the tool; an empty box would read as «it does not exist». -->
    <p class="text-xs text-lf-muted" data-testid="risk-l4-rates-missing">
        {$t('risk.levels.l4.ratesMissing')}
        <Button label={$t('risk.levels.l4.ratesMissingLink')} variant="link" size="sm" onclick={() => goto(buildTabUrlFromLocation(window.location.href, 'profile'), {noScroll: true})} data-testid="risk-l4-rates-missing-profile" />
    </p>
{/snippet}
