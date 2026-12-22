/**
 * The stand-in for the backend in the static demo: a `fetch` that answers `/api/` from recorded files.
 *
 * Three treatments. A recorded read gets its answer, cut to what was asked and moved to today. A harmless write (a
 * preference, a guide seen: `demoChoices.ts`) is accepted and kept in the page until it reloads. Anything else is refused:
 * the lists say what is allowed, so a route written tomorrow is off by default. A question nobody recorded is refused too,
 * never answered with another one's figures. A request to another site never leaves.
 *
 * @module features/demo/demoBackend
 */

import {planShift, shiftDates, type DemoPeriod} from './demoCalendar';
import {createKeptChoices} from './demoChoices';
import {answerQuestion, readQuestion, type DemoFrame, type DemoRequest} from './demoQuestion';

export interface DemoManifest {
    /** The day of the recording. */
    recordedOn: string;
    periods: DemoPeriod[];
    /** The recorded file of each question, by its key (`demoQuestion.readQuestion`). */
    answers: Record<string, string>;
    /** What the live app refused, by the question's key: the page has words for it, and the demo says the same. */
    refusals?: Record<string, {status: number; body: unknown}>;
    /** Only for the SD-0 proof (`demoCalendar.PERIOD_DRIFT_DAYS`). */
    startTolerance?: number;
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

/** The answers whose days are history, not the portfolio's: a crisis of 2008 stays in 2008. */
const FIXED_DAYS = new Set(['/api/v1/risk/scenario-catalog']);
/** The polls that hear «nothing new». */
const QUIET: Readonly<Record<string, unknown>> = {
    'POST /api/v1/assets/prices/current': {results: [], success_count: 0, errors: []},
    'GET /api/v1/system/price-refresh': {state: 'idle', last_refreshed: false},
    'GET /api/v1/system/latest-release': {status: 'disabled', version: null, tag: null, url: null, name: null},
};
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
    '/api/v1/assets/prices/period-changes',
    '/api/v1/fx/currencies/convert',
    '/api/v1/fx/currencies/period-changes',
    '/api/v1/signals/preview',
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
    const frame: DemoFrame = {recordedOn: manifest.recordedOn, periods: manifest.periods, shiftDays: shift.shiftDays, startTolerance: manifest.startTolerance};
    const files = new Map<string, Promise<unknown>>();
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

    /** The recorded answer with that name, undefined when there is none. */
    const recorded = async (key: string): Promise<unknown> => (Object.hasOwn(manifest.answers, key) ? file(manifest.answers[key]) : undefined);
    const choices = createKeptChoices(async (path) => {
        const answer = await answerQuestion(readQuestion({method: 'GET', url: path, body: null}, frame), recorded);
        return 'missing' in answer ? undefined : shiftDates(answer.body, shift.shiftDays);
    });

    async function answer(request: DemoRequest, path: string): Promise<Response> {
        const {method, url} = request;
        const say = (outcome: DemoOutcome, more: Partial<DemoLogLine> = {}) => log.push({outcome, method, url, ...more});

        const quiet = QUIET[`${method} ${path}`];
        if (quiet !== undefined) {
            say('quiet');
            return json(200, quiet);
        }
        if (method !== 'GET' && !(method === 'POST' && READS_BY_POST.has(path))) {
            const kept = await choices.write(method, path, request.body);
            say(kept ? 'accepted' : 'refused');
            if (!kept) return refusal(403, 'demo_read_only', 'Turned off in the demo');
            return kept.body === null ? new Response(null, {status: 204}) : json(200, kept.body);
        }
        const question = readQuestion(request, frame);
        const drifts = question.drifts.length > 0 ? {drifts: question.drifts} : {};
        const found = await answerQuestion(question, recorded);
        if ('missing' in found) {
            const refused = question.pieces.length === 1 ? manifest.refusals?.[found.missing] : undefined;
            if (refused) {
                say('recorded', drifts);
                return json(refused.status, shiftDates(refused.body, shift.shiftDays, question.historic));
            }
            say('unknown', {key: found.missing});
            return refusal(404, 'demo_not_recorded', 'Not available in the demo');
        }
        say('recorded', drifts);
        const moved = FIXED_DAYS.has(path) ? found.body : shiftDates(found.body, shift.shiftDays, question.historic);
        return json(found.status, method === 'GET' ? choices.read(path, moved) : moved);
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
