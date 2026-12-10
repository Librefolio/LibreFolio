/**
 * The portfolio signal bus: who must hear that the portfolio changed, or that the user asked to
 * see it fresh.
 *
 * The axios response interceptor (`zodios-client.ts`) notifies every successful response;
 * `isPortfolioAffectingMutation` keeps the writes that change what a portfolio view shows. A sync
 * is a write only when its answer says it wrote something (`points_changed`, `events_changed`), the
 * asset profile's «Aggiorna» and «Dimentica» only when a voice was saved or a row deleted, and
 * an asset merge only when it was not a dry run: an answer that cannot be read counts as a write,
 * because a stale view nobody refreshes is worse than one request too many. A live-price answer
 * (`POST /assets/prices/current`) is a write only when it changed a number since the last one seen
 * (`currentPriceChange.ts`, ALLOC-2): the Dashboard's poll, every 60 s, mostly brings the same quotes back.
 *
 * Listeners (the report, risk and lots caches) mark their answers stale and keep them: a page shows
 * what it has at once and refreshes it in background (page cache, phase 1, decision E1).
 * `requestPortfolioRefresh()` is the same signal for «Aggiorna», with `kind: 'refresh'`.
 * `notifyPricesCaughtUp()`, with `kind: 'prices'`, says the server caught up on prices and updated
 * something (lot Z5): the stores mark stale as for any signal, the asset price and FX registries — which ignore
 * every other kind — mark their series stale (Z-14), and the pages on screen that listen for it (the Dashboard,
 * a broker's page) reload in background (Z-13).
 */
import {currentPricesChanged, forgetCurrentPrices} from './currentPriceChange';

export type PortfolioMutation = {kind: 'mutation'; method: string; path: string} | {kind: 'refresh'} | {kind: 'prices'};

const CURRENT_PRICES_PATH = '/api/v1/assets/prices/current';

export type PortfolioMutationListener = (mutation: PortfolioMutation) => void;

const listeners = new Map<string, PortfolioMutationListener>();

function normalizedPath(url: string): string {
    try {
        const path = new URL(url, 'http://librefolio.local').pathname;
        return path.length > 1 ? path.replace(/\/+$/, '') : path;
    } catch {
        return url.split('?')[0].replace(/\/+$/, '');
    }
}

function asRecord(value: unknown): Record<string, unknown> | null {
    return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}

function changedCount(value: unknown): number {
    return typeof value === 'number' && Number.isFinite(value) ? value : 0;
}

/** The per-item results of a bulk sync answer, or null when the answer cannot be read. */
function syncResults(data: unknown): Record<string, unknown>[] | null {
    const results = asRecord(data)?.results;
    if (!Array.isArray(results)) return null;
    return results.map((result) => asRecord(result) ?? {});
}

/** `POST /assets/prices/sync` (`FABulkRefreshResponse`): a write when some asset changed a price or an event. */
function assetSyncWrote(data: unknown): boolean {
    const results = syncResults(data);
    if (results === null) return true;
    return results.some((result) => changedCount(result.points_changed) > 0 || changedCount(result.events_changed) > 0);
}

/** `POST /fx/currencies/sync` (`FXSyncBulkResponse`): a write when some rate changed, read from the total or else per pair. */
function fxSyncWrote(data: unknown): boolean {
    const total = asRecord(data)?.total_points_changed;
    if (typeof total === 'number' && Number.isFinite(total)) return total > 0;
    const results = syncResults(data);
    if (results === null) return true;
    return results.some((result) => changedCount(result.points_changed) > 0);
}

/** `POST /assets/profile/refresh` (`FAProfileRefreshResponse`): a write when some asset saved a voice. */
function profileRefreshWrote(data: unknown): boolean {
    const results = syncResults(data);
    if (results === null) return true;
    return results.some((result) => !Array.isArray(result.written) || result.written.length > 0);
}

/** `DELETE /assets/profile` (`FAProfileForgetResponse`): a write when some row was deleted. */
function profileForgetWrote(data: unknown): boolean {
    const total = asRecord(data)?.total_deleted;
    return typeof total !== 'number' || total > 0;
}

/**
 * Whether a successful response changed what a portfolio view shows.
 *
 * @param data — the response body. Read only by the rules that depend on it (the two syncs, the
 *   two profile writes, the merge); a missing or unreadable body counts as a write.
 */
export function isPortfolioAffectingMutation(method: string | undefined, url: string | undefined, data?: unknown): boolean {
    if (!method || !url) return false;
    const normalizedMethod = method.toUpperCase();
    if (!['POST', 'PUT', 'PATCH', 'DELETE'].includes(normalizedMethod)) return false;

    const path = normalizedPath(url);

    if (normalizedMethod === 'POST' && path === '/api/v1/transactions/commit') {
        return true;
    }

    if ((normalizedMethod === 'POST' || normalizedMethod === 'DELETE') && path === '/api/v1/brokers') {
        return true;
    }
    if ((normalizedMethod === 'PATCH' && /^\/api\/v1\/brokers\/\d+$/.test(path)) || (normalizedMethod === 'PUT' && /^\/api\/v1\/brokers\/\d+\/access$/.test(path))) {
        return true;
    }
    // «Become viewer» and «leave the broker»: the share the Dashboard scales by changes.
    if ((normalizedMethod === 'PATCH' || normalizedMethod === 'DELETE') && /^\/api\/v1\/brokers\/\d+\/access\/me$/.test(path)) {
        return true;
    }

    // An administrator deleting an account: the brokers it was the last owner of go with their transactions.
    if (normalizedMethod === 'DELETE' && /^\/api\/v1\/users\/\d+$/.test(path)) {
        return true;
    }

    if (path === '/api/v1/assets' && ['POST', 'PATCH', 'DELETE'].includes(normalizedMethod)) {
        return true;
    }
    if (normalizedMethod === 'POST' && path === '/api/v1/assets/merge') {
        return asRecord(data)?.dry_run !== true;
    }
    if (path.startsWith('/api/v1/assets/prices')) {
        if (path === '/api/v1/assets/prices/query') return false;
        // The Δ columns' period changes only read the stored prices (X-R53).
        if (path === '/api/v1/assets/prices/period-changes') return false;
        if (path === '/api/v1/assets/prices/sync') return normalizedMethod === 'POST' && assetSyncWrote(data);
        // `/prices/current` stays a possible write: it persists today's candle (decision E1). What changed is
        // the effect — the views are marked stale and refreshed in background, not thrown away. Whether an answer
        // really changed a number is decided by `notifyPortfolioMutation`, which compares it with the last one seen.
        return ['POST', 'DELETE'].includes(normalizedMethod);
    }
    if (path.startsWith('/api/v1/assets/events')) {
        if (path === '/api/v1/assets/events/query') return false;
        return normalizedMethod === 'POST';
    }
    if (path.startsWith('/api/v1/assets/provider')) {
        // The probe and the impact of a change are dry runs: they write nothing.
        if (path === '/api/v1/assets/provider/probe' || path === '/api/v1/assets/provider/impact') return false;
        return ['POST', 'DELETE'].includes(normalizedMethod);
    }

    // The profile holds the countries and sectors the exposure views split by.
    if (path === '/api/v1/assets/profile/refresh' && normalizedMethod === 'POST') return profileRefreshWrote(data);
    if (path === '/api/v1/assets/profile' && normalizedMethod === 'DELETE') return profileForgetWrote(data);

    if (path === '/api/v1/fx/currencies/sync' && normalizedMethod === 'POST') return fxSyncWrote(data);
    if (path === '/api/v1/fx/currencies/rate' && ['POST', 'DELETE'].includes(normalizedMethod)) return true;
    if (path === '/api/v1/fx/providers/routes' && ['POST', 'DELETE'].includes(normalizedMethod)) return true;

    return false;
}

export function registerPortfolioMutationListener(key: string, listener: PortfolioMutationListener): () => void {
    listeners.set(key, listener);
    return () => {
        if (listeners.get(key) === listener) listeners.delete(key);
    };
}

function isCurrentPricesAnswer(method: string | undefined, path: string): boolean {
    return method?.toUpperCase() === 'POST' && path === CURRENT_PRICES_PATH;
}

function dispatch(signal: PortfolioMutation): void {
    // Any signal but a live-price answer may have changed what is stored: the quotes held no longer say what the
    // next poll would write, so it must count (`currentPriceChange.ts`).
    if (!(signal.kind === 'mutation' && isCurrentPricesAnswer(signal.method, signal.path))) forgetCurrentPrices();
    for (const [key, listener] of listeners) {
        try {
            listener(signal);
        } catch (error) {
            console.error(`[portfolioMutation] Listener "${key}" failed`, error);
        }
    }
}

/** Called by the axios response interceptor with every successful response. */
export function notifyPortfolioMutation(method: string | undefined, url: string | undefined, data?: unknown): void {
    if (!isPortfolioAffectingMutation(method, url, data)) return;
    const path = normalizedPath(url!);
    // A live-price answer is a write only when it changed a number (ALLOC-2): the same quotes again say nothing new.
    if (isCurrentPricesAnswer(method, path) && !currentPricesChanged(data)) return;
    dispatch({kind: 'mutation', method: method!.toUpperCase(), path});
}

/** «Aggiorna»: every portfolio view marks what it holds stale; the page that asked reloads it. */
export function requestPortfolioRefresh(): void {
    dispatch({kind: 'refresh'});
}

/** The server caught up on prices and updated something: every portfolio view marks what it holds stale, and the
 *  pages on screen that listen for `kind: 'prices'` reload it in background (lots Z5 and Z-13). */
export function notifyPricesCaughtUp(): void {
    dispatch({kind: 'prices'});
}
