/**
 * The state of L3's yearly bars (release 1.5, Trajectory, TJ-F7): which bars are lit, the years the reader is looking at,
 * and what is on screen. Created by the panel, like the trajectory's state, so none of it is lost when L3 changes view.
 *
 * The bars are the whole life of the portfolio and ask on their own, with the page's first wave: the portfolio at once,
 * the lit benchmarks as soon as the picker has confirmed the choice and the asset list is in. The question holds the
 * perimeter and the currency; the period travels with it (`dateStart`) but does not change the answer, and the end is
 * always today. A write marks the answers old: they are asked again when the page reloads (`reloadMark`) and stay on
 * screen meanwhile (B29).
 */
import {untrack} from 'svelte';

import type {RiskScope} from '$lib/features/risk/riskRequest';
import {hasRiskCapability, type RiskCatalogResponse} from '$lib/features/risk/riskStore.svelte';
import {resolveDateSentinel} from '$lib/stores/dateRangeStore.svelte';
import {todayIso} from '$lib/utils/dateOnly';

import {barsSyncGap, benchmarkOrder, buildYearBars, initialLit, type BarsBenchmark, type BarsSyncGap, type YearBarsModel, type YearSpan} from './benchmarkBars';
import {getBarsSnapshot, queryBars, YEARLY_RETURNS_CODE, type BarsQuestion} from './benchmarkBarsRequests.svelte';

export interface YearlyBarsInputs {
    /** As the controller asks it, the whole broker already applied. */
    scope: RiskScope;
    /** The start of the period on screen; the placeholder of «All» until the real day is known. */
    dateStart: string;
    currency: string;
    catalog: RiskCatalogResponse | null | undefined;
    /** The benchmark the picker confirmed; null without one, undefined while it is still confirming. */
    chosenId: number | null | undefined;
    /** Its name, for a chosen benchmark that is not flagged. */
    chosenName?: string | null;
    /** The assets marked «benchmark», in the picker's order; null until the asset list is in. */
    flagged: readonly BarsBenchmark[] | null;
    /** Replaced whenever the page reloads its figures: ask again what a write made old. */
    reloadMark: unknown;
    /** Whether an asset has a source its prices can be downloaded from; without it nothing is offered a sync. */
    syncable?: (assetId: number) => boolean;
}

export interface YearlyBarsOptions {
    /** Bars on screen were asked again and failed: they stay, and the page says so. */
    onrefreshfailed?: () => void;
}

export type YearlyBarsPhase = 'off' | 'waiting' | 'failed' | 'unmeasured' | 'drawn';
export type BarsBadgeState = 'off' | 'loading' | 'ready' | 'unavailable' | 'failed';

export function createYearlyBarsState(inputs: () => YearlyBarsInputs, options: YearlyBarsOptions = {}) {
    /** The lit benchmarks; null until the chart first has one to light. */
    let lit = $state<number[] | null>(null);
    let portfolioShown = $state(true);
    /** The years the reader moved to, and the perimeter and currency they were chosen on. */
    let reader = $state.raw<{key: string; span: YearSpan} | null>(null);
    let inFlight = $state(0);
    let failed = $state(false);

    let available = $derived(hasRiskCapability(inputs().catalog, YEARLY_RETURNS_CODE, inputs().scope.kind, 'historical'));
    // Reading `inputs()` depends on all of it: the load below watches values, so that only a change of its own asks.
    let questionText = $derived.by(() => {
        const {scope, dateStart, currency} = inputs();
        // «All» is not a day until the page has found where the portfolio starts.
        if (!available || !currency || !dateStart || dateStart === resolveDateSentinel('min')) return null;
        return JSON.stringify({scope, currency, start: dateStart, end: todayIso()} satisfies BarsQuestion);
    });
    let question = $derived<BarsQuestion | null>(questionText === null ? null : (JSON.parse(questionText) as BarsQuestion));
    let reloadMark = $derived(inputs().reloadMark);
    let order = $derived(benchmarkOrder(inputs().chosenId ?? null, inputs().flagged ?? [], inputs().chosenName ?? null));
    let litIds = $derived(lit === null ? [] : order.map((item) => item.id).filter((id) => lit?.includes(id)));
    // Which are lit, not their order: the choice above reorders the badges without asking anything.
    let litSet = $derived([...litIds].sort((left, right) => left - right).join(','));
    let readerKey = $derived(JSON.stringify([inputs().scope, inputs().currency]));

    let snapshot = $derived(question ? getBarsSnapshot(question, litIds) : null);
    let model = $derived<YearBarsModel | null>(
        snapshot?.portfolio
            ? buildYearBars(snapshot.portfolio, new Map([...snapshot.benchmarks].map(([assetId, answer]) => [assetId, answer.years])), {
                  portfolio: portfolioShown,
                  benchmarkIds: litIds,
              })
            : null,
    );
    // A new question has bars that are not on screen yet. Asking again for what is there — after a write, a price
    // catch-up — is the page's own reload, and the panel says nothing of it (Z-15), as in `l3TrajectoryState`.
    let unanswered = $derived(snapshot !== null && (snapshot.portfolio === null || litIds.some((id) => !snapshot.benchmarks.has(id))));
    // The marks that say an answer is old are not reactive: `inFlight` makes this read them when a reload asks again.
    let refreshing = $derived(inFlight > 0 && question !== null && getBarsSnapshot(question, litIds).stale);

    // The first three are lit once the choice is confirmed and the asset list is in; a newly chosen benchmark is lit
    // too — once, when the choice changes, so the reader can still turn it off.
    let litFor: number | null | undefined;
    $effect(() => {
        const {chosenId, flagged} = inputs();
        if (chosenId === undefined || flagged === null || order.length === 0) return;
        const current = untrack(() => lit);
        if (current !== null && chosenId === litFor) return;
        litFor = chosenId;
        if (current === null) lit = initialLit(order);
        else if (chosenId !== null && !current.includes(chosenId)) lit = [chosenId, ...current];
    });

    async function load(asked: BarsQuestion, ids: readonly number[]): Promise<void> {
        inFlight += 1;
        try {
            await queryBars(asked, ids);
            failed = false;
        } catch {
            failed = true;
            if (getBarsSnapshot(asked, ids).portfolio !== null) options.onrefreshfailed?.();
        } finally {
            inFlight -= 1;
        }
    }

    // The memory asks only what it lacks or holds old: a period change or a badge turned off and on asks nothing.
    $effect(() => {
        const asked = question;
        void litSet;
        void reloadMark;
        if (asked) untrack(() => void load(asked, litIds));
    });

    return {
        get phase(): YearlyBarsPhase {
            if (!available) return 'off';
            if (snapshot?.portfolio) return snapshot.portfolio.length > 0 ? 'drawn' : 'unmeasured';
            return failed && inFlight === 0 ? 'failed' : 'waiting';
        },
        get model(): YearBarsModel | null {
            return model;
        },
        get refreshing(): boolean {
            return refreshing;
        },
        /** A new question is on its way. A reload is not one. */
        get busy(): boolean {
            return inFlight > 0 && unanswered;
        },
        get order(): BarsBenchmark[] {
            return order;
        },
        get chosenId(): number | null {
            return inputs().chosenId ?? null;
        },
        get portfolioShown(): boolean {
            return portfolioShown;
        },
        /** The years the reader moved to, while the perimeter and currency they were chosen on stand. */
        get readerSpan(): YearSpan | null {
            return reader?.key === readerKey ? reader.span : null;
        },
        badgeState(assetId: number): BarsBadgeState {
            if (!litIds.includes(assetId)) return 'off';
            const answer = snapshot?.benchmarks.get(assetId);
            if (answer) return answer.years.length > 0 ? 'ready' : 'unavailable';
            return failed && inFlight === 0 ? 'failed' : 'loading';
        },
        /** Why the engine has no years for a benchmark; null when it has them, or has not answered. */
        reasonOf(assetId: number): string | null {
            return snapshot?.benchmarks.get(assetId)?.reason ?? null;
        },
        /** What a sync may add to the years on screen, null when no bar is missing there (TJ-F10). */
        syncGap(span: YearSpan): BarsSyncGap | null {
            if (!snapshot?.portfolio) return null;
            return barsSyncGap({portfolio: snapshot.portfolio, benchmarks: snapshot.benchmarks, lit: litIds, syncable: inputs().syncable ?? (() => false), span, today: todayIso()});
        },
        togglePortfolio(): void {
            portfolioShown = !portfolioShown;
        },
        toggleBenchmark(assetId: number): void {
            const current = lit ?? [];
            lit = current.includes(assetId) ? current.filter((id) => id !== assetId) : [...current, assetId];
        },
        moveTo(span: YearSpan): void {
            reader = {key: readerKey, span};
        },
    };
}

export type YearlyBarsState = ReturnType<typeof createYearlyBarsState>;
