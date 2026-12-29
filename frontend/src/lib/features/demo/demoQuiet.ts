/**
 * The requests that hear «nothing new»: the polls, «Update prices» and the check of a transaction while it is written.
 *
 * No answer is recorded for them. Each says what the backend says when there is nothing to do.
 *
 * @module features/demo/demoQuiet
 */

import type {Json} from './demoKey';

/** One row for each thing asked: the app reads its own, and takes a missing one for a failure. */
const rows = <T>(asked: unknown, row: (one: T) => Json): Json[] => (Array.isArray(asked) ? asked.map(row) : []);

const nothingFetched = {status: 'ok', points_fetched: 0, points_changed: 0, errors: []};

const QUIET: Readonly<Record<string, (body: unknown) => unknown>> = {
    'POST /api/v1/assets/prices/current': () => ({results: [], success_count: 0, errors: []}),
    'GET /api/v1/system/price-refresh': () => ({state: 'idle', last_refreshed: false}),
    'GET /api/v1/system/latest-release': () => ({status: 'disabled', version: null, tag: null, url: null, name: null}),
    // The Backup tab asks for a restore under way, and for uploaded backups, until it leaves the screen.
    'GET /api/v1/backup/restore/status': () => ({state: 'none'}),
    'GET /api/v1/backup/restore/stages': () => ({items: []}),
    'POST /api/v1/assets/prices/sync': (body) => {
        const results = rows(body, ({asset_id}: {asset_id: number}) => ({asset_id, ...nothingFetched, inserted_count: 0, updated_count: 0, events_fetched: 0, events_changed: 0}));
        return {results, success_count: results.length, errors: [], date_range: null, total_points_changed: 0};
    },
    'POST /api/v1/fx/currencies/sync': (body) => {
        const {pairs, start, end} = (body ?? {}) as Json;
        const results = rows(pairs, (pair: string) => ({pair, ...nothingFetched}));
        return {results, success_count: results.length, errors: [], date_range: {start, end}, total_points_changed: 0};
    },
    // What follows a price update, for an asset with a profile read from outside.
    'POST /api/v1/assets/profile/refresh': (body) => ({results: rows(body, (asset_id: number) => ({asset_id, written: [], outcomes: [], error: null, enrichers_read: 0}))}),
    // The average cost of the preview stays empty: the demo does not calculate.
    'POST /api/v1/transactions/validate': () => ({results: [], success_count: 0, errors: [], committed: false, issues: [], warnings: [], wac_results: null}),
};

/** The answer to a request that has nothing to hear; undefined for any other. */
export function quietAnswer(method: string, path: string, body: unknown): unknown {
    const route = `${method} ${path}`;
    return Object.hasOwn(QUIET, route) ? QUIET[route](body) : undefined;
}
