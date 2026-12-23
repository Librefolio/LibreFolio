/**
 * The state of L3 over time (release 1.5, Trajectory, TJ-F3): the window the reader chose, the question the tracks answer,
 * and the tracks on screen. Created by the panel, like its controller, so `data-busy` and L3's disclosures can read it.
 *
 * The question never holds the time bar, so moving it asks nothing. The tracks on screen stay while a new question is
 * answered, and with them the benchmark they were asked with: the view draws that one, not the picker's (B29). A write only
 * marks the memory old: the question is asked again when the page reloads (`reloadMark`), and the memory then asks the
 * server for what is old alone — in silence, as the rest of the page reloads (Y5-1).
 *
 * A question that fails leaves no figures of another one under the new choices (B30): the tracks go, and the still view of
 * the whole period stands in. Only the question already on screen keeps its tracks, and the page is told.
 */
import {untrack} from 'svelte';

import type {RiskScope} from '$lib/features/risk/riskRequest';
import type {RiskCatalogResponse} from '$lib/features/risk/riskStore.svelte';
import {daysBetween} from '$lib/utils/dateOnly';

import {trajectoryLayersFor, type TrajectoryQuestion, type TrajectoryResults, type TrajectoryTracks} from '../trajectoryLayers';
import {getTrajectorySnapshot, queryTrajectory, type TrajectorySnapshot} from '../trajectoryStore.svelte';
import {defaultWindow, fallbackWindow, windowDaysOf, type L3Window} from './l3Trajectory';

export interface L3TrajectoryInputs {
    /** As the controller asks it, the whole broker already applied. */
    scope: RiskScope;
    dateStart: string;
    dateEnd: string;
    targetCurrency: string;
    riskFreePercent: number;
    /** The benchmark the picker confirmed; null without one, undefined while it is still confirming. */
    benchmarkId: number | null | undefined;
    catalog: RiskCatalogResponse | null | undefined;
    /** Replaced whenever the page reloads its figures: ask again what a write made old. */
    reloadMark: unknown;
}

export interface L3TrajectoryOptions {
    /** The question on screen was asked again and failed: its tracks stay, and the page says so. */
    onrefreshfailed?: () => void;
}

export function createL3TrajectoryState(inputs: () => L3TrajectoryInputs, options: L3TrajectoryOptions = {}) {
    let chosen = $state<L3Window | null>(null);
    /** The window B2 picked for a young portfolio, for the period it was picked on. */
    let fallback = $state<{period: string; window: L3Window} | null>(null);
    /** The period B2 has already looked at: it applies once. The reader's choice wins over it (see `window`). */
    let looked: string | null = null;

    /** What is on screen, with its question and the benchmark that asked: the tracks do not carry it, and a held one has no role. */
    let shown = $state.raw<(TrajectorySnapshot & {question: string; benchmarkId: number | null}) | null>(null);
    let pending = $state(false);
    let failed = $state(false);
    let sequence = 0;
    let lastQuestion = '';

    let period = $derived(`${inputs().dateStart}|${inputs().dateEnd}`);
    let window = $derived<L3Window>(chosen ?? (fallback?.period === period ? fallback.window : defaultWindow(daysBetween(inputs().dateStart, inputs().dateEnd) + 1)));
    /** The scope can be drawn over time: the backend publishes the positions for it. One asset draws no L3. */
    let available = $derived(inputs().scope.kind !== 'asset' && trajectoryLayersFor(inputs().catalog, inputs().scope.kind, null).includes('positions'));

    let question = $derived.by<TrajectoryQuestion | null>(() => {
        const {scope, dateStart, dateEnd, targetCurrency, riskFreePercent, benchmarkId, catalog} = inputs();
        if (!available || benchmarkId === undefined || !dateStart || !dateEnd || !targetCurrency) return null;
        return {scope, dateStart, dateEnd, targetCurrency, windowDays: windowDaysOf(window), benchmarkId, riskFreePercent, layers: trajectoryLayersFor(catalog, scope.kind, benchmarkId)};
    });

    function show(asked: TrajectoryQuestion, snapshot: TrajectorySnapshot): void {
        shown = {...snapshot, question: JSON.stringify(asked), benchmarkId: asked.benchmarkId};
        const portfolio = snapshot.tracks?.portfolio;
        const askedPeriod = `${asked.dateStart}|${asked.dateEnd}`;
        if (!portfolio || !snapshot.tracks || looked === askedPeriod) return;
        looked = askedPeriod;
        const narrower = fallbackWindow(portfolio.longestWindowDays, snapshot.tracks.windowDays);
        if (narrower) fallback = {period: askedPeriod, window: narrower};
    }

    async function load(asked: TrajectoryQuestion): Promise<void> {
        const mine = ++sequence;
        const held = getTrajectorySnapshot(asked);
        if (held.tracks && held.missing.length === 0) show(asked, held);
        // What is held may already call for a narrower window: that question is the one to ask.
        if (windowDaysOf(window) !== asked.windowDays) return;
        // The same question again is a reload, not news for the reader: after a failure the still view stays until it answers.
        const key = JSON.stringify(asked);
        if (key !== lastQuestion) {
            pending = true;
            failed = false;
        }
        lastQuestion = key;
        try {
            const answered = await queryTrajectory(asked);
            if (mine === sequence && answered) show(asked, answered);
        } catch {
            if (mine !== sequence) return;
            failed = true;
            if (shown?.question === key) options.onrefreshfailed?.();
            else shown = null;
        } finally {
            if (mine === sequence) pending = false;
        }
    }

    $effect(() => {
        const asked = question;
        void inputs().reloadMark;
        if (asked) untrack(() => void load(asked));
    });

    let tracks = $derived<TrajectoryTracks | null>(shown?.tracks ?? null);
    /** Nothing answered yet: the first wait, the confirmation of the benchmark included. */
    let loading = $derived(available && shown === null && !failed);

    return {
        /** The moving view stands for L3: it has tracks, or is waiting for its first. Else the still view does. */
        get drawn(): boolean {
            return available && (tracks !== null || loading);
        },
        get available(): boolean {
            return available;
        },
        get window(): L3Window {
            return window;
        },
        get tracks(): TrajectoryTracks | null {
            return tracks;
        },
        /** The benchmark of the answer on screen; null when it was asked without one, or nothing is on screen yet. */
        get benchmarkId(): number | null {
            return shown?.benchmarkId ?? null;
        },
        /** Each layer's own answer: its warnings, what it left out, the rate it was charged, why it refused. */
        get results(): TrajectoryResults {
            return shown?.results ?? {};
        },
        get loading(): boolean {
            return loading;
        },
        /** A new question is on its way, over the tracks on screen or before the first. A reload is not one. */
        get busy(): boolean {
            return loading || pending;
        },
        choose(next: L3Window): void {
            chosen = next;
        },
    };
}

export type L3TrajectoryState = ReturnType<typeof createL3TrajectoryState>;
