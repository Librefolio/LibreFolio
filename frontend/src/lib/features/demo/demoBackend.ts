/**
 * The stand-in for the backend in the static demo: a `fetch` that answers `/api/` from recorded files.
 *
 * Three treatments. A recorded read gets its answer, cut to what was asked and moved to today. A harmless write (a
 * preference) is accepted and kept in the page until it reloads. Anything else is refused: the list says what is allowed,
 * so a route written tomorrow is off by default. A question nobody recorded is refused too, never answered with another
 * one's figures. A request to another site never leaves.
 *
 * @module features/demo/demoBackend
 */

import {planShift, shiftDates, type DemoPeriod} from './demoCalendar';
import {readQuestion, type DemoFrame, type DemoRequest} from './demoQuestion';

export interface DemoManifest {
    /** The day of the recording. */
    recordedOn: string;
    periods: DemoPeriod[];
    /** The recorded file of each question, by its key (`demoQuestion.readQuestion`). */
    answers: Record<string, string>;
}

export type DemoOutcome = 'recorded' | 'accepted' | 'quiet' | 'refused' | 'unknown' | 'external';

export interface DemoLogLine {
    outcome: DemoOutcome;
    method: string;
    url: string;
    /** The question's key, for one nobody recorded. */
    key?: string;
    /** The days taken for a period's start without being the recorded one (`demoQuestion.DemoQuestion.drifts`). */
    drifts?: string[];
}

export interface DemoBackendInputs {
    manifest: DemoManifest;
    /** Today on the visitor's calendar, by the real clock. */
    visitorToday: string;
    origin: string;
    /** The real `fetch`: it reads the recorded files, and the app's own (`/data/world.json`). */
    nativeFetch: typeof fetch;
    /** Where the recorded files are served. */
    filesPath: string;
}

const PREFERENCES = '/api/v1/settings/user';
/** The answers whose days are history, not the portfolio's: a crisis of 2008 stays in 2008. */
const FIXED_DAYS = new Set(['/api/v1/risk/scenario-catalog']);
/** The polls that hear «nothing new». */
const QUIET: Readonly<Record<string, unknown>> = {'POST /api/v1/assets/prices/current': {results: [], success_count: 0, errors: []}};
/** The reads that travel as POST, a question too long for an address. Any other POST is a write. */
export const READS_BY_POST: ReadonlySet<string> = new Set([
    '/api/v1/portfolio/report',
    '/api/v1/portfolio/positions-series',
    '/api/v1/portfolio/allocation',
    '/api/v1/portfolio/lots/analysis',
    '/api/v1/risk/query',
    '/api/v1/risk/eligibility',
    '/api/v1/assets/prices/query',
    '/api/v1/assets/events/query',
    '/api/v1/assets/profile/query',
    '/api/v1/assets/coupons/query',
    '/api/v1/fx/currencies/convert',
]);

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), {status, headers: {'content-type': 'application/json'}});
const refusal = (status: number, code: string, message: string) => json(status, {detail: {code, message}});

async function readRequest(input: RequestInfo | URL, init: RequestInit | undefined, origin: string): Promise<{url: URL; method: string; body: unknown; signal: AbortSignal | null}> {
    const request = input instanceof Request ? input : null;
    const url = new URL(request?.url ?? String(input), origin);
    const text = init?.body ?? (request && request.body !== null ? await request.clone().text() : null);
    let body: unknown = null;
    if (typeof text === 'string' && text !== '') {
        try {
            body = JSON.parse(text);
        } catch {
            body = text;
        }
    }
    return {url, method: (init?.method ?? request?.method ?? 'GET').toUpperCase(), body, signal: init?.signal ?? request?.signal ?? null};
}

export function createDemoBackend({manifest, visitorToday, origin, nativeFetch, filesPath}: DemoBackendInputs) {
    const shift = planShift(manifest.recordedOn, visitorToday);
    const frame: DemoFrame = {recordedOn: manifest.recordedOn, periods: manifest.periods, shiftDays: shift.shiftDays};
    const files = new Map<string, Promise<unknown>>();
    const preferences: Record<string, unknown> = {};
    const log: DemoLogLine[] = [];

    function file(name: string): Promise<unknown> {
        let content = files.get(name);
        if (!content) {
            content = nativeFetch(`${filesPath}${name}`).then((answer) => {
                if (!answer.ok) throw new TypeError(`The recorded file ${name} answered ${answer.status}`);
                return answer.json() as Promise<unknown>;
            });
            // A file that could not be read is asked again: the visitor's network came back.
            content.catch(() => files.delete(name));
            files.set(name, content);
        }
        return content;
    }

    async function answer(request: DemoRequest, path: string): Promise<Response> {
        const {method, url} = request;
        const say = (outcome: DemoOutcome, key?: string) => log.push({outcome, method, url, ...(key === undefined ? {} : {key})});

        const quiet = QUIET[`${method} ${path}`];
        if (quiet !== undefined) {
            say('quiet');
            return json(200, quiet);
        }
        const isPreference = path === PREFERENCES && method === 'PUT';
        const question = readQuestion(isPreference ? {method: 'GET', url: PREFERENCES, body: null} : request, frame);
        const recorded = manifest.answers[question.key];
        if (isPreference && recorded !== undefined) {
            Object.assign(preferences, request.body);
            say('accepted');
        } else if (method !== 'GET' && !(method === 'POST' && READS_BY_POST.has(path))) {
            say('refused');
            return refusal(403, 'demo_read_only', 'Turned off in the demo');
        }
        const cut = recorded === undefined ? null : question.cut(await file(recorded));
        if (cut === null || cut === undefined) {
            say('unknown', question.key);
            return refusal(404, 'demo_not_recorded', 'Not available in the demo');
        }
        if (!isPreference) {
            say('recorded');
            if (question.drifts.length > 0) log[log.length - 1].drifts = question.drifts;
        }
        const moved = FIXED_DAYS.has(path) ? cut : shiftDates(cut, shift.shiftDays);
        return json(200, path === PREFERENCES ? {...(moved as object), ...preferences} : moved);
    }

    const demoFetch: typeof fetch = async (input, init) => {
        const {url, method, body, signal} = await readRequest(input, init, origin);
        signal?.throwIfAborted();
        // `blob:` and `data:` hold what the page itself made.
        if (url.protocol === 'blob:' || url.protocol === 'data:') return nativeFetch(input, init);
        if (url.origin !== origin) {
            log.push({outcome: 'external', method, url: url.href});
            throw new TypeError('Failed to fetch');
        }
        if (!url.pathname.startsWith('/api/')) return nativeFetch(input, init);
        const response = await answer({method, url: url.pathname + url.search, body}, url.pathname);
        signal?.throwIfAborted();
        return response;
    };

    return {fetch: demoFetch, shift, log};
}
