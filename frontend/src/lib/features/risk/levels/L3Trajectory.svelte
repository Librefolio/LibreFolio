<!--
  L3Trajectory — «am I being paid for this risk?», over time (release 1.5, Trajectory, TJ-F3).

  The table, the chart and their notes are the shared level's (`RiskReturnLevel`); this draws them at one instant of the
  time bar, under the window the reader chose. Moving the bar asks nothing: the tracks are whole. Every written figure is
  that of a published instant, the nearest to the bar; only the drawing between two instants is mixed (E8). While time
  moves the table keeps its order, and sorts again when it stops (B20).

  The portfolio's L3 and Asset Global's L3° draw the same view (TJ-F4): the lab passes its own test ids, its selection's
  order and its words, and its tracks hold no portfolio, so nothing here speaks of a weight.
-->
<script lang="ts">
    import {untrack, type Snippet} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import type DataTable from '$lib/components/table/DataTable.svelte';
    import type {TrajectoryView} from '$lib/components/charts/scatterTrajectoryOption';
    import {nearestInstant, type QuadrantCentre, type TrajectorySample, type TrajectorySubject} from '$lib/components/charts/scatterTrajectory';
    import TimeBar from '$lib/components/ui/date/TimeBar.svelte';
    import SimpleSelect from '$lib/components/ui/select/SimpleSelect.svelte';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {formatPercent} from '$lib/utils/core/formatPercent';

    import RiskBarsBeside from '../RiskBarsBeside.svelte';
    import RiskReturnLevel from '../RiskReturnLevel.svelte';
    import {A_YEAR_DAYS, type RiskReturnRow} from '../riskReturnLevel';
    import {portfolioReturn, type PortfolioReturn} from './riskLevelNav';
    import {usedRiskFreeRate} from '../riskFreeRate';
    import {buildL3Trajectory, buildL3TrajectoryRows, instantIndex, L3_WINDOW_PRESETS, outsideAt, pointsAt, windowStart, type AbsenceReason, type L3TrajectoryTexts} from './l3Trajectory';
    import type {L3TrajectoryState} from './l3TrajectoryState.svelte';
    import L3WindowControls from './L3WindowControls.svelte';

    interface Props {
        trajectory: L3TrajectoryState;
        assetNames?: Record<number, string>;
        assetIcons?: ReadonlyMap<number, string>;
        tableRef?: DataTable<RiskReturnRow>;
        /** The Portfolio's row as it stands in the table, for the tab's menu (TJ-F8). */
        portfolio?: PortfolioReturn | null;
        /** The page's yearly bars, beside the chart. */
        bars?: Snippet;
        /** Prefix of the blocks' test ids, and the table's storage key. */
        testIdPrefix?: string;
        /** Prefix of the cells' test ids. */
        cellTestIdPrefix?: string;
        /** The return axis, when the page names it otherwise. */
        returnAxis?: string;
        /** The rows carry the difference, the tracking error and the information ratio too (CF-6b, the lab's). */
        relative?: boolean;
        /** The selection, in the page's order; absent: the tracks' own assets, heaviest first. */
        order?: readonly number[];
        /** A sentence under «measured on». */
        note?: string;
    }

    let {trajectory, assetNames = {}, assetIcons = new Map(), tableRef = $bindable(), portfolio = $bindable(null), bars, testIdPrefix = 'risk-l3', cellTestIdPrefix = 'risk-l3-row', returnAxis, relative = false, order, note}: Props = $props();

    const SPAN_KEYS: Record<number, string> = {91: 'months3', 182: 'months6', 365: 'year1'};

    let tracks = $derived(trajectory.tracks);
    /** A short window: the dots' vertical movement is mostly chance, and an annual return is a projection. */
    let underAYear = $derived((tracks?.windowDays ?? A_YEAR_DAYS) < A_YEAR_DAYS);
    /** The benchmark of the answer on screen, not the picker's: a new pick shows when its figures do (B29). */
    let benchmarkId = $derived(trajectory.benchmarkId);
    let instants = $derived(tracks?.instants ?? []);
    /** The time bar's position, fractional between two instants. */
    let position = $state(0);
    let moving = $state(false);
    let chosenCentre = $state<QuadrantCentre>('benchmark');
    let previous: readonly string[] = [];

    // New tracks (another window, a reload) keep the day on screen; the far right stays the far right.
    $effect.pre(() => {
        const next = instants;
        if (next.length === 0) return;
        untrack(() => {
            const atEnd = previous.length === 0 || position >= previous.length - 1 - 1e-6;
            position = atEnd ? next.length - 1 : instantIndex(next, previous[nearestInstant(previous, position)]);
            previous = next;
        });
    });

    let atEnd = $derived(position >= instants.length - 1 - 1e-6);
    let instant = $derived(instants.length > 0 ? instants[nearestInstant(instants, position)] : '');
    /** The instant the table sorts by: it follows the shown one only while time stands still. */
    let sortInstant = $state('');
    $effect.pre(() => {
        const now = instant;
        if (!moving) sortInstant = now;
    });

    let portfolioLabel = $derived($t('risk.levels.l3.scatter.portfolioName'));
    let benchmarkLabel = $derived($t('risk.levels.l3.scatter.tooltip.benchmark'));
    const percent = (value: number): string => formatPercent(value, {scale: 100, signed: false, digits: 1});

    /** «3 months» for a preset, else the days. */
    let spanName = $derived.by(() => {
        const days = tracks?.windowDays ?? 0;
        return $t(`risk.levels.l3.trajectory.span.${SPAN_KEYS[days] ?? 'days'}`, {values: {days}});
    });

    function absentText(name: string, reason: AbsenceReason, appearsOn: string | null): string {
        if (reason === 'no_full_window') {
            return appearsOn === null ? $t('risk.levels.l3.trajectory.absent.never', {values: {name, span: spanName}}) : $t('risk.levels.l3.trajectory.absent.appears', {values: {name, span: spanName, date: formatDay(appearsOn)}});
        }
        return $t(`risk.levels.l3.trajectory.absent.${reason}`, {values: {name}});
    }

    let texts = $derived<L3TrajectoryTexts>({
        notHeld: (day) => $t('risk.levels.l3.trajectory.notHeld', {values: {date: formatDay(day)}}),
        weightUnknown: (day) => $t('risk.levels.l3.trajectory.weightUnknown', {values: {date: formatDay(day)}}),
        absent: absentText,
    });

    let rows = $derived(tracks && instant ? buildL3TrajectoryRows({tracks, instant, sortInstant: sortInstant || instant, benchmarkId, assetNames, portfolioLabel, benchmarkLabel, texts, order}) : []);
    let data = $derived(tracks ? buildL3Trajectory({tracks, benchmarkId, assetNames, portfolioLabel, benchmarkLabel, order}) : null);
    let points = $derived(data && instant ? pointsAt(data, instant) : []);

    let centre = $derived<QuadrantCentre>(benchmarkId === null ? 'portfolio' : chosenCentre === 'portfolio' && !tracks?.portfolio ? 'benchmark' : chosenCentre);
    let centreOptions = $derived([{value: 'benchmark', label: $t('risk.levels.l3.trajectory.centre.benchmark')}, ...(tracks?.portfolio ? [{value: 'portfolio', label: $t('risk.levels.l3.trajectory.centre.portfolio')}] : []), {value: 'fixed', label: $t('risk.levels.l3.trajectory.centre.fixed')}]);

    function detail(subject: TrajectorySubject, sample: TrajectorySample, date: string): string {
        const weight = typeof sample.weight === 'number' ? percent(sample.weight) : null;
        const about = (() => {
            if (subject.role === 'portfolio') return $t('risk.levels.l3.trajectory.tooltip.portfolio');
            if (subject.role === 'benchmark') return weight === null ? $t('risk.levels.l3.scatter.tooltip.benchmark') : $t('risk.levels.l3.scatter.tooltip.heldBenchmark', {values: {share: weight}});
            if (weight !== null) return $t('risk.levels.l3.scatter.tooltip.weight', {values: {share: weight}});
            return sample.weight === null ? $t('risk.levels.l3.trajectory.tooltip.notHeld') : '';
        })();
        return [about, formatDay(date)].filter(Boolean).join(' · ');
    }

    let view = $derived<TrajectoryView | undefined>(
        data
            ? {
                  data,
                  position,
                  centre,
                  zoomKey: String(tracks?.windowDays),
                  labels: {
                      quadrants: {
                          efficient: $t('risk.levels.l3.trajectory.quadrant.efficient'),
                          volatile: $t('risk.levels.l3.trajectory.quadrant.volatile'),
                          defensive: $t('risk.levels.l3.trajectory.quadrant.defensive'),
                          stress: $t('risk.levels.l3.trajectory.quadrant.stress'),
                          stressShort: $t('risk.levels.l3.trajectory.quadrant.stressShort'),
                      },
                      points: $t('risk.levels.l3.trajectory.points'),
                      windowReturn: $t('risk.levels.l3.trajectory.windowReturn'),
                      showAll: $t('risk.levels.l3.trajectory.showAll'),
                      detail,
                  },
              }
            : undefined,
    );

    let weightsAre = $derived(atEnd ? $t('risk.levels.l3.trajectory.weightsToday') : $t('risk.levels.l3.trajectory.weightsOn', {values: {date: instant ? formatDay(instant) : ''}}));
    let title = $derived(`${$t('risk.levels.l3.scatter.title')} · ${weightsAre}`);
    let chargedRate = $derived(usedRiskFreeRate(trajectory.results.portfolio) ?? usedRiskFreeRate(trajectory.results.ratios) ?? usedRiskFreeRate(trajectory.results.benchmark) ?? 0);
    let outside = $derived(tracks && instant ? outsideAt(tracks, instant) : null);
    /** One line for each subject absent that day; an asset the portfolio held counts in it all the same. */
    let absences = $derived(rows.filter((row) => row.blank).map((row) => ({id: row.role === 'portfolio' ? 'portfolio' : String(row.assetId), text: row.blank ?? '', counted: !!tracks?.portfolio && row.role !== 'portfolio' && (typeof row.weight === 'number' || !!row.weightUnknown)})));
    let presetDays = $derived(L3_WINDOW_PRESETS.find((option) => option.days === tracks?.windowDays));
    let windowLabel = $derived(presetDays ? $t(`datePicker.presets.${presetDays.unit}`, {values: {n: presetDays.count}}) : spanName);

    $effect.pre(() => {
        portfolio = portfolioReturn(rows);
    });
</script>

<div
    class="space-y-4"
    data-testid={testIdPrefix}
    data-perimeter="historical"
    data-benchmark={benchmarkId !== null}
    data-risk-free-rate={chargedRate}
    data-trajectory="true"
    data-instant={instant}
    data-window-days={tracks?.windowDays ?? ''}
    data-state={trajectory.busy ? 'refreshing' : 'ready'}
    aria-busy={trajectory.busy}
>
    <L3WindowControls window={trajectory.window} onchoose={trajectory.choose} />

    {#if !tracks}
        <div class="h-40 animate-pulse rounded-lg bg-lf-panel" data-testid="{testIdPrefix}-loading"></div>
        <!-- The yearly bars ask on their own: they do not wait for the tracks (TJ-F7). -->
        {#if bars}
            <RiskBarsBeside {bars} />
        {/if}
    {:else}
        <div class={trajectory.busy ? 'opacity-60 transition-opacity' : 'transition-opacity'}>
            <RiskReturnLevel
                {rows}
                {points}
                trajectory={view}
                capabilities={{weight: tracks.portfolio !== undefined, ratios: true, benchmark: benchmarkId !== null, relative: relative && benchmarkId !== null}}
                {assetIcons}
                {testIdPrefix}
                {cellTestIdPrefix}
                storageKey={testIdPrefix}
                title={tracks.portfolio ? title : undefined}
                labels={{
                    volatility: $t('risk.levels.l3.scatter.axisVolatility'),
                    return: returnAxis ?? $t('risk.levels.l3.scatter.axisReturn'),
                    capitalMarketLine: $t('risk.levels.l3.scatter.line'),
                }}
                riskFreeRate={chargedRate}
                {underAYear}
                {outside}
                {bars}
                chartTitle={bars ? $t('risk.levels.l3.scatter.chartTitle') : undefined}
                lineNote={$t(centre === 'portfolio' ? 'risk.levels.l3.trajectory.linePortfolio' : 'risk.levels.l3.trajectory.lineBenchmark')}
                bind:tableRef
            >
                {#snippet afterTable()}
                    <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
                        <p class="text-xs text-lf-muted" data-testid="{testIdPrefix}-measured">
                            {$t('risk.levels.l3.trajectory.measuredOn', {values: {date: formatDay(instant), window: windowLabel, start: formatDay(windowStart(instant, tracks?.windowDays ?? 0))}})}
                            {#if !atEnd}
                                <strong class="font-semibold text-lf-secondary" data-testid="{testIdPrefix}-not-today">{$t('risk.levels.l3.trajectory.notToday')}</strong>
                            {/if}
                        </p>
                        {#if benchmarkId !== null}
                            <div class="flex items-center gap-2" data-testid="{testIdPrefix}-centre" data-centre={centre}>
                                <span class="text-xs text-lf-muted">{$t('risk.levels.l3.trajectory.centre.label')}</span>
                                <SimpleSelect compact value={centre} options={centreOptions} ariaLabel={$t('risk.levels.l3.trajectory.centre.label')} testId="{testIdPrefix}-centre-select" onchange={(next) => (chosenCentre = next as QuadrantCentre)} />
                            </div>
                        {/if}
                    </div>
                    {#if note}
                        <p class="text-xs text-lf-muted" data-testid="{testIdPrefix}-period-annualized">{note}</p>
                    {/if}
                {/snippet}
                {#snippet afterChart()}
                    <TimeBar dates={[...instants]} bind:position bind:moving testId="{testIdPrefix}-time" />
                {/snippet}
                {#snippet notesLead()}
                    {#if underAYear}
                        <li class="font-semibold text-lf-warning" data-testid="{testIdPrefix}-short-window">{$t('risk.levels.l3.trajectory.shortWindow')}</li>
                    {/if}
                {/snippet}
                {#snippet notesTail()}
                    {#each absences as absence (absence.id)}
                        <li data-testid="{testIdPrefix}-absent-note" data-subject={absence.id}>
                            {absence.text}
                            {#if absence.counted}{$t('risk.levels.l3.trajectory.stillCounted')}{/if}
                        </li>
                    {/each}
                {/snippet}
            </RiskReturnLevel>
        </div>
    {/if}
</div>
