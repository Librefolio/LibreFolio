/**
 * The rolling return of the ticked positions (FB-15): the third view of the positions chart, beside Abs and %.
 *
 * Abs and % read each position's own P&L; to compare positions with each other the developer asked for something else too (testlist,
 * 28/10): the percent the asset's PRICE moved over a window that rolls along the period. That is the signal the Assets cards and pages
 * already draw, `ASSET_CALENDAR_ROLLING_RETURN`, asked from the same bulk price query with no prices in the answer. It is per asset, not
 * per position: two brokers holding the same asset have the same line. The portfolio has no price, so the portfolio line is not drawn in
 * this view.
 *
 * It computes nothing: the window is the user's choice (F-2) or, until they choose, the largest preset that fits the period (as the
 * Assets list's «auto»); the values are the backend's percentage points, and a day without a value stays a gap.
 *
 * Each asset's view is also kept for the session, as the series of the positions are (`createChartMemory`): a page that comes to a
 * period and window already seen draws them at once, and asks again only what it never read or what went stale.
 *
 * It is a Svelte store (`subscribe`), like `positionsSeriesController`, so that the broker's legacy-mode page follows it too.
 *
 * @module features/dashboard/positionsRolling
 */

import {get, writable, type Readable} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {calendarReturnRangeDays, calendarReturnWindowDays, DEFAULT_CALENDAR_RETURN_WINDOW, largestCalendarReturnPresetFor, type CalendarReturnPresetKey} from '$lib/components/charts/calendarReturnWindow';
import {CALENDAR_RETURN_INSTANCE_ID, CALENDAR_RETURN_SIGNAL_CODE, extractCalendarReturnViewsByAsset, type CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {todayIso} from '$lib/utils/dateOnly';
import type {PositionLine} from './positionsSeries';
import {createChartMemory} from './positionsSeriesController';

/** The period the rolling return is asked for: the page's own. */
export interface RollingScope {
    start?: string;
    end?: string;
    /** False while the page cannot ask yet: nothing goes out. */
    ready: boolean;
    /** Bumped by the page when its figures are asked again (Refresh, a price catch-up): the views follow. */
    version?: number;
    /** The window the user chose, in days; absent: the automatic one, the largest preset that fits the period (F-2). */
    windowDays?: number;
}

/** One item of `POST /assets/prices/query`, as this view asks it. */
export interface RollingQueryItem {
    asset_id: number;
    date_range: {start: string; end: string};
    include_price: false;
    include_events: false;
    signals: Array<{instance_id: string; signal_code: string; params: {window_days: number}}>;
}

export type RollingFetcher = (items: RollingQueryItem[]) => Promise<{items?: unknown[]}>;

const defaultFetcher: RollingFetcher = async (items) => (await zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post(items as never)) as {items?: unknown[]};

/** The preset the automatic window is: the largest one that fits the period on screen, the smallest when none does. */
export function rollingAutoPreset(start: string, end: string): CalendarReturnPresetKey {
    return largestCalendarReturnPresetFor(calendarReturnRangeDays(start, end));
}

/** The automatic window of the period on screen, in days. */
export function rollingWindowDays(start: string, end: string): number {
    return calendarReturnWindowDays({...DEFAULT_CALENDAR_RETURN_WINDOW, kind: 'preset', preset: rollingAutoPreset(start, end)}) ?? 30;
}

/** The request: each asset once, its rolling return over the period, no prices. */
export function buildRollingQuery(assetIds: ReadonlyArray<number>, scope: RollingScope): RollingQueryItem[] {
    const start = scope.start ?? '';
    const end = scope.end ?? '';
    const windowDays = scope.windowDays ?? rollingWindowDays(start, end);
    return [...new Set(assetIds)].map((asset_id) => ({
        asset_id,
        date_range: {start, end},
        include_price: false,
        include_events: false,
        signals: [{instance_id: CALENDAR_RETURN_INSTANCE_ID, signal_code: CALENDAR_RETURN_SIGNAL_CODE, params: {window_days: windowDays}}],
    }));
}

/** Two scopes are the same question when this is equal. */
export function rollingScopeKey(scope: RollingScope): string {
    return [scope.start ?? '', scope.end ?? '', scope.version ?? 0, scope.windowDays ?? 'auto'].join('|');
}

const viewMemory = createChartMemory<CalendarReturnView>('rolling', 500);

/** What the views of a question are kept under, asset by asset: the question without the page's own counter. */
const memoryKey = (scope: RollingScope) => `${rollingScopeKey({...scope, version: undefined})}|${scope.end ? '' : todayIso()}`;

/**
 * The line of a position in the Rolling view: its asset's rolling return, in percentage points. A day without a value is a gap, never a zero.
 * A view with a gap, or one the backend could not give, is marked incomplete in the legend.
 */
export function rollingLine(id: string, label: string, view: CalendarReturnView): PositionLine {
    return {
        id,
        label,
        points: view.points.map((point) => ({date: point.date, value: point.missing ? null : point.value})),
        closedOn: null,
        complete: view.state === 'ready',
        kind: 'position',
    };
}

/** What the panel shows: the views by asset, whether a request is on its way, whether the last one failed. */
export interface PositionsRollingState {
    views: Map<number, CalendarReturnView>;
    loading: boolean;
    failed: boolean;
}

export interface PositionsRollingController extends Readable<PositionsRollingState> {
    /** The Rolling view needs these assets (the panel's `onRequestPositionsRolling`). */
    request(assetIds: ReadonlyArray<number>, scope: RollingScope): void;
    /** The page's scope may have changed: ask again for the wanted assets if the views are another scope's. */
    sync(scope: RollingScope): void;
    /** The page is gone: a late answer is dropped. */
    dispose(): void;
}

export function createPositionsRollingController(fetcher: RollingFetcher = defaultFetcher): PositionsRollingController {
    const state = writable<PositionsRollingState>({views: new Map(), loading: false, failed: false});
    const patch = (change: Partial<PositionsRollingState>) => state.update((current) => ({...current, ...change}));

    let wanted: number[] = [];
    // The views on screen answer `scope`: the assets they hold, and those among them shown from memory but stale (`due`).
    let held: {scope: string; ids: Set<number>; due: Set<number>} | null = null;
    let flying: {scope: string; ids: Set<number>} | null = null;
    let sequence = 0;
    let disposed = false;
    const watchPage = viewMemory.pageWatch();

    /** Puts these views on screen beside those of the same scope already there; another scope's leave. */
    function show(scope: string, views: Map<number, CalendarReturnView>, due: number[]): void {
        const same = held?.scope === scope ? held : null;
        const stillDue = [...(same?.due ?? [])].filter((id) => !views.has(id));
        held = {scope, ids: new Set([...(same?.ids ?? []), ...views.keys()]), due: new Set([...stillDue, ...due])};
        state.update((current) => ({...current, views: new Map([...(same ? current.views : []), ...views])}));
    }

    /** @param behind — every asset asked is already drawn: no skeleton while it reads, no failure if it cannot. */
    async function ask(scope: RollingScope, ids: number[], behind: boolean): Promise<void> {
        const mine = ++sequence;
        const key = rollingScopeKey(scope);
        flying = {scope: key, ids: new Set(ids)};
        const keptUnder = memoryKey(scope);
        const file = viewMemory.sending();
        patch({loading: !behind, failed: false});
        try {
            const answer = await fetcher(buildRollingQuery(ids, scope));
            const fresh = extractCalendarReturnViewsByAsset(answer.items ?? [], ids);
            // Kept even if the page has moved on or left. A view the answer could not give is not: it is asked again.
            for (const [id, view] of fresh) if (view.state !== 'error') file(`${keptUnder}|${id}`, view);
            if (disposed || mine !== sequence) return;
            show(key, fresh, []);
        } catch {
            if (disposed || mine !== sequence) return;
            if (!behind) patch({failed: true});
        } finally {
            if (!disposed && mine === sequence) {
                flying = null;
                patch({loading: false});
            }
        }
    }

    /** Draws what the session kept of the wanted assets, then asks for those it lacks or holds stale. */
    function answerWanted(scope: RollingScope): void {
        if (!scope.ready || wanted.length === 0 || disposed) return;
        const key = rollingScopeKey(scope);
        const recalled = new Map<number, CalendarReturnView>();
        const stale: number[] = [];
        for (const id of wanted) {
            if (held?.scope === key && held.ids.has(id)) continue;
            const kept = viewMemory.recall(`${memoryKey(scope)}|${id}`);
            if (!kept) continue;
            recalled.set(id, kept.value);
            if (kept.stale) stale.push(id);
        }
        if (recalled.size > 0) show(key, recalled, stale);

        const shown = held?.scope === key ? held : null;
        const toRead = wanted.filter((id) => !shown?.ids.has(id) || shown.due.has(id));
        if (toRead.length === 0) {
            // A request still on its way for another scope must not land on this one.
            if (flying && flying.scope !== key) {
                sequence += 1;
                flying = null;
            }
            const {loading, failed} = get(state);
            if (!flying && (loading || failed)) patch({loading: false, failed: false});
            return;
        }
        const onItsWay = flying?.scope === key ? flying.ids : null;
        if (onItsWay && toRead.every((id) => onItsWay.has(id))) return;
        void ask(
            scope,
            toRead,
            toRead.every((id) => shown?.ids.has(id) ?? false),
        );
    }

    return {
        subscribe: state.subscribe,
        request(assetIds, scope) {
            wanted = [...new Set(assetIds)];
            watchPage(scope.version);
            answerWanted(scope);
        },
        sync(scope) {
            watchPage(scope.version);
            answerWanted(scope);
        },
        dispose() {
            disposed = true;
            sequence += 1;
        },
    };
}
