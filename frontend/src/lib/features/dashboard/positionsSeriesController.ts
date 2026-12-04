/**
 * The daily series of the positions the user ticked, asked once for a page (Y5-2, #48).
 *
 * The Dashboard and a broker's page both show `PositionsPanel` and give it the same four things: the answer of
 * `POST /portfolio/positions-series`, whether it is on its way, whether it failed, and a function to ask for the ticked
 * positions. This controller is that, for one scope (brokers, period, currency): it asks, keeps the newest answer and
 * forgets a late one, and asks again only when the scope or the ticked set is not covered by what it already has.
 *
 * What it was answered is also kept for the session (`createChartMemory`, shared with `positionsRolling`): a page that
 * comes to a scope another page, or itself earlier, has seen draws it at once, and asks again only if it went stale.
 *
 * It computes nothing: every figure of a series is the backend's.
 *
 * It is a Svelte store (`subscribe`), not rune state: the broker's page is a legacy-mode component, which does not follow
 * a rune read through a getter, but follows `$controller` in both modes.
 *
 * @module features/dashboard/positionsSeriesController
 */

import {writable, type Readable} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {getClientSessionGeneration, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';
import {todayIso} from '$lib/utils/dateOnly';
import {positionLineId, type PositionKey, type PositionsSeriesQuery, type PositionsSeriesResponse} from './positionsSeries';

/** What a page's report is asked for: the series is asked for the same scope, so the lines and the rest agree. */
export interface PositionsSeriesScope {
    /** The brokers of the scope; none or empty = every broker the user can read, as the report. */
    brokerIds?: ReadonlyArray<number>;
    start?: string;
    end?: string;
    currency?: string;
    /** MF6-3 (D4): count every broker whole, as the report of the same page does. */
    fullShare?: boolean;
    /** False while the page cannot ask yet (the brokers are not known): nothing goes out. */
    ready: boolean;
    /** Bumped by the page when its figures are asked again (Refresh, a price catch-up): the series follows. */
    version?: number;
}

export type PositionsSeriesFetcher = (body: PositionsSeriesQuery) => Promise<PositionsSeriesResponse>;

const defaultFetcher: PositionsSeriesFetcher = (body) => zodiosApi.get_positions_series_api_v1_portfolio_positions_series_post(body);

/** The body of the request: the report's scope, plus the positions. */
export function buildPositionsSeriesQuery(keys: ReadonlyArray<PositionKey>, scope: PositionsSeriesScope): PositionsSeriesQuery {
    const body: PositionsSeriesQuery = {positions: keys.map((key) => ({asset_id: key.asset_id, broker_id: Array.isArray(key.broker_id) ? (key.broker_id[0] ?? null) : (key.broker_id ?? null)}))};
    if (scope.brokerIds && scope.brokerIds.length > 0) body.broker_ids = [...scope.brokerIds];
    if (scope.start || scope.end) body.date_range = {...(scope.start ? {start: scope.start} : {}), ...(scope.end ? {end: scope.end} : {})};
    if (scope.currency) body.target_currency = scope.currency;
    if (scope.fullShare) body.apply_ownership_share = false;
    return body;
}

/** Two scopes are the same question when this is equal. */
export function positionsSeriesScopeKey(scope: PositionsSeriesScope): string {
    return [scope.brokerIds ? [...scope.brokerIds].sort((a, b) => a - b).join(',') : '', scope.start ?? '', scope.end ?? '', scope.currency ?? '', scope.fullShare ? 'whole' : 'share', scope.version ?? 0].join('|');
}

/**
 * What the positions chart was answered, kept for the session (PERF-4, point 15). Any signal of the portfolio bus (a
 * write, «Aggiorna», a price catch-up) makes all of it stale: kept, still shown, and read again behind what is on screen.
 * A change of session forgets it. No TTL.
 */
export interface ChartMemory<T> {
    recall(key: string): {value: T; stale: boolean} | null;
    /** Called as a request goes out: the function it returns files the answer as of that moment. */
    sending(): (key: string, value: T) => void;
    /** One per page, told the page's `version`: when it moves the page asks its figures again, so nothing kept is current. */
    pageWatch(): (version: number | undefined) => void;
}

/** @param limit — how many answers are kept; past it the one filed longest ago leaves. */
export function createChartMemory<T>(name: string, limit: number): ChartMemory<T> {
    const kept = new Map<string, {value: T; mark: number; order: number}>();
    let mark = 0;
    let order = 0;
    const outdate = () => {
        mark += 1;
    };
    registerPortfolioMutationListener(`positionsChart:${name}`, outdate);
    registerClientSessionReset(`positionsChart:${name}`, () => kept.clear());
    return {
        recall(key) {
            const entry = kept.get(key);
            return entry ? {value: entry.value, stale: entry.mark !== mark} : null;
        },
        sending() {
            const sent = {mark, order: ++order, session: getClientSessionGeneration()};
            return (key, value) => {
                // Another account's answer is not kept, nor an older one over a newer one.
                if (!isClientSessionCurrent(sent.session) || (kept.get(key)?.order ?? 0) > sent.order) return;
                kept.delete(key);
                kept.set(key, {value, mark: sent.mark, order: sent.order});
                if (kept.size > limit) kept.delete(kept.keys().next().value!);
            };
        },
        pageWatch() {
            let seen: number | undefined;
            return (version = 0) => {
                if (seen !== undefined && version !== seen) outdate();
                seen = version;
            };
        },
    };
}

const seriesMemory = createChartMemory<{response: PositionsSeriesResponse; ids: ReadonlySet<string>}>('series', 24);

/** What an answer is kept under: the question without the page's own counter. A period with no end runs to today. */
const memoryKey = (scope: PositionsSeriesScope) => `${positionsSeriesScopeKey({...scope, version: undefined})}|${scope.end ? '' : todayIso()}`;

/** What the panel shows: the newest answer, whether a request is on its way, whether the last one failed. */
export interface PositionsSeriesState {
    response: PositionsSeriesResponse | null;
    loading: boolean;
    failed: boolean;
}

export interface PositionsSeriesController extends Readable<PositionsSeriesState> {
    /** The user ticked these positions (the panel's `onRequestPositionsSeries`). */
    request(keys: PositionKey[], scope: PositionsSeriesScope): void;
    /** The page's scope may have changed: ask again for the ticked positions if the answer is another scope's. */
    sync(scope: PositionsSeriesScope): void;
    /** The page is gone: a late answer is dropped. */
    dispose(): void;
}

export function createPositionsSeriesController(fetcher: PositionsSeriesFetcher = defaultFetcher): PositionsSeriesController {
    const state = writable<PositionsSeriesState>({response: null, loading: false, failed: false});
    const patch = (change: Partial<PositionsSeriesState>) => state.update((current) => ({...current, ...change}));

    let wanted: PositionKey[] = [];
    // What was asked last and has not failed: in flight or on screen. A failure forgets it, so the next call asks again.
    let asked: {scope: string; ids: Set<string>} | null = null;
    let sequence = 0;
    let disposed = false;
    const watchPage = seriesMemory.pageWatch();

    /** @param behind — the lines on screen already answer: no skeleton while it reads, no failure if it cannot. */
    async function ask(scope: PositionsSeriesScope, behind: boolean): Promise<void> {
        const keys = wanted;
        const mine = ++sequence;
        const ids = new Set(keys.map(positionLineId));
        asked = {scope: positionsSeriesScopeKey(scope), ids};
        const keptUnder = memoryKey(scope);
        const file = seriesMemory.sending();
        patch({loading: !behind, failed: false});
        try {
            const answer = await fetcher(buildPositionsSeriesQuery(keys, scope));
            // Kept even if the page has moved on or left: it answers its own question.
            file(keptUnder, {response: answer, ids});
            if (disposed || mine !== sequence) return;
            patch({response: answer});
        } catch {
            if (disposed || mine !== sequence) return;
            asked = null;
            if (!behind) patch({failed: true});
        } finally {
            if (!disposed && mine === sequence) patch({loading: false});
        }
    }

    /** Answers the ticked positions when this page does not yet: from what the session kept if it can, else from the server. */
    function answerTicked(scope: PositionsSeriesScope): void {
        if (!scope.ready || wanted.length === 0 || disposed || covered(scope)) return;
        const kept = seriesMemory.recall(memoryKey(scope));
        if (!kept || !wanted.every((key) => kept.value.ids.has(positionLineId(key)))) {
            void ask(scope, false);
            return;
        }
        patch({response: kept.value.response});
        if (kept.stale) {
            void ask(scope, true);
            return;
        }
        // A request still on its way is for another question: it must not land on this one.
        sequence += 1;
        asked = {scope: positionsSeriesScopeKey(scope), ids: new Set(kept.value.ids)};
        patch({loading: false, failed: false});
    }

    /** Whether what is on screen, or on its way, already answers the ticked positions for this scope. */
    function covered(scope: PositionsSeriesScope): boolean {
        return asked !== null && asked.scope === positionsSeriesScopeKey(scope) && wanted.every((key) => asked!.ids.has(positionLineId(key)));
    }

    return {
        subscribe: state.subscribe,
        /** The user ticked these positions (the panel's `onRequestPositionsSeries`). */
        request(keys: PositionKey[], scope: PositionsSeriesScope): void {
            wanted = keys;
            watchPage(scope.version);
            answerTicked(scope);
        },
        /** The page's scope may have changed: ask again for the ticked positions if the answer is another scope's. */
        sync(scope: PositionsSeriesScope): void {
            watchPage(scope.version);
            answerTicked(scope);
        },
        /** The page is gone: a late answer is dropped. */
        dispose(): void {
            disposed = true;
            sequence += 1;
        },
    };
}
