/**
 * The stand-in for the backend in the static demo: a `fetch` that answers `/api/` from recorded files.
 *
 * Three treatments. A recorded read gets its answer, cut to what was asked; when only what the visitor writes freely
 * differs, it gets the closest one, and the bar is told (`demoNearest.ts`, `demoNotice.ts`). A harmless write (a
 * preference, a guide seen: `demoChoices.ts`) is accepted and kept in the page until it reloads. Anything else is refused:
 * the lists say what is allowed, so a route written tomorrow is off by default, and so is a question nobody recorded. A
 * request to another site never leaves.
 *
 * @module features/demo/demoBackend
 */

import {daysBetween} from '$lib/utils/dateOnly';
import {isAdminSave} from './demoAdmin';
import {createKeptChoices, PREFERENCES} from './demoChoices';
import {COMPUTE, createNearest, curveIndex, familiesOf, isCustomRiskWindow, isCustomWindow, previewFamily, weightedAssets} from './demoNearest';
import {createNoticeBoard, type DemoNotice} from './demoNotice';
import {quietAnswer} from './demoQuiet';
import {answerQuestion, readQuestion, type DemoFrame, type DemoRequest} from './demoQuestion';
import {currenciesIn, type DemoPeriod, type Json} from './demoKey';
import {refusalText, type DemoRefusal} from './demoWords';

export interface DemoManifest {
    /** The day of the recording: «today», in the demo. */
    recordedOn: string;
    periods: DemoPeriod[];
    /** The periods a portfolio was recorded for, by how many brokers are chosen (`DemoFrame`). */
    portfolioPeriods?: Record<number, string[]>;
    /** The currencies its figures were recorded in. */
    currencies?: string[];
    /** The assets marked as an index: a portfolio's curve was recorded against these alone. */
    indexes?: Array<{id: number; name: string}>;
    /** The sets of assets whose weights of today were recorded (`scripts/demo/weights.mjs`). */
    weightSets?: number[][];
    /** The recorded file of each question, by its key (`demoQuestion.readQuestion`). */
    answers: Record<string, string>;
    /** What the live app refused, by the question's key: the page has words for it, and the demo says the same. */
    refusals?: Record<string, {status: number; body: unknown}>;
}

/** `nearest`: a recorded answer that is not to the very question, with a notice for the bar. `left_out`: not recorded by choice, and the bar says it; `unknown` is a hole. */
export type DemoOutcome = 'recorded' | 'nearest' | 'accepted' | 'quiet' | 'refused' | 'left_out' | 'unknown' | 'external';

export interface DemoLogLine {
    outcome: DemoOutcome;
    method: string;
    url: string;
    /** The question's key, for one nobody recorded: `unknown` or `left_out`. */
    key?: string;
    /** What the bar was told, for a `nearest` or for an indicator left out. */
    notices?: DemoNotice[];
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
    /** The language the visitor reads the app in, now. */
    language?: () => string;
    /** Called when the notice to show changes. */
    onNotice?: (notice: DemoNotice | null) => void;
    /** Called when the site has no more a file the manifest names: it was published again after this page was read. */
    onFileGone?: () => void;
}

/** The reads that travel as POST, a question too long for an address. Any other POST is a write. */
export const READS_BY_POST: ReadonlySet<string> = new Set([
    '/api/v1/portfolio/report',
    '/api/v1/portfolio/positions-series',
    '/api/v1/portfolio/allocation',
    '/api/v1/portfolio/lots/analysis',
    '/api/v1/portfolio/allocation-source',
    '/api/v1/risk/query',
    '/api/v1/risk/eligibility',
    '/api/v1/assets/prices/query',
    '/api/v1/assets/events/query',
    '/api/v1/assets/profile/query',
    '/api/v1/assets/coupons/query',
    '/api/v1/assets/prices/period-changes',
    '/api/v1/fx/currencies/convert',
    '/api/v1/fx/currencies/period-changes',
    '/api/v1/ai-export/snapshot',
    '/api/v1/tools/compute',
]);
/** The calculation that says how far it is, line by line: the same question as the one without. */
const COMPUTE_STREAM = `${COMPUTE}/stream`;
/** An indicator tried in the chart settings, on points the page makes up: not recorded, by choice (`LEFT_OUT` of `scripts/demo/parts.mjs`). */
const SIGNAL_PREVIEW = '/api/v1/signals/preview';
const SIGN_OUT = '/api/v1/auth/logout';
/** The administration writes whose pages read a code, never a text: the Backup tab, and the global settings, with which
 * it saves its two clean-up rules and the space limit. */
const READS_A_CODE = /^\/api\/v1\/(?:backup|settings\/global)\//;
/** The files the app asks for with a request, not a link: exports and backups. */
const DOWNLOADS = /^\/api\/v1\/backup\/(?:asset|fx)\//;

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), {status, headers: {'content-type': 'application/json'}});

/** A recorded file, open: the site holds them compressed, and a host may have opened them already. */
async function readFile(answer: Response): Promise<unknown> {
    const bytes = await answer.arrayBuffer();
    const [first, second] = new Uint8Array(bytes);
    if (first !== 0x1f || second !== 0x8b) return JSON.parse(new TextDecoder().decode(bytes));
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
}

/** An answer that shares parts with others has them in files of their own (`scripts/demo/pieces.mjs`). */
const SPLIT = '.split.json.gz';
interface SplitAnswer {
    answer: unknown;
    /** Where each part goes, and its file. */
    pieces: Array<[Array<string | number>, string]>;
}

async function together({answer, pieces}: SplitAnswer, file: (name: string) => Promise<unknown>): Promise<unknown> {
    const parts = await Promise.all(pieces.map(([, name]) => file(name)));
    pieces.forEach(([at], index) => {
        const holder = at.slice(0, -1).reduce((node, step) => (node as Record<string | number, unknown>)[step], answer) as Record<string | number, unknown>;
        holder[at.at(-1)!] = parts[index];
    });
    return answer;
}

/** The lines of a finished calculation: one that says it is running, for each, and the result. Never a pause. */
function computeLines(response: unknown): Response {
    const {results} = response as {results: Array<{correlation_id: string}>};
    const lines = [...results.map(({correlation_id}) => ({kind: 'progress', correlation_id, phase: 'demo', step: null, total: null})), {kind: 'result', response}];
    return new Response(lines.map((line) => `${JSON.stringify(line)}\n`).join(''), {headers: {'content-type': 'application/x-ndjson'}});
}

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

/** The site has no more a file the manifest names. For the app the network failed: a refusal would be kept as «there is none». */
class FileGone extends TypeError {}

export function createDemoBackend({manifest, visitorToday, origin, nativeFetch, filesPath, language = () => 'en', onNotice = () => {}, onFileGone = () => {}}: DemoBackendInputs) {
    const frame: DemoFrame = {recordedOn: manifest.recordedOn, periods: manifest.periods, portfolioPeriods: manifest.portfolioPeriods};
    /** How many days the app's clock runs late: it stands on the day of the recording. */
    const clockLagDays = daysBetween(manifest.recordedOn, visitorToday);
    const nearest = createNearest(Object.keys(manifest.answers), frame);
    const board = createNoticeBoard(onNotice);
    const files = new Map<string, Promise<unknown>>();
    const log: DemoLogLine[] = [];

    function file(name: string): Promise<unknown> {
        let content = files.get(name);
        if (!content) {
            content = nativeFetch(`${filesPath}${name}`).then((answer) => {
                if (answer.status === 404) throw new FileGone(`The site has no recorded file ${name}`);
                if (!answer.ok) throw new TypeError(`The recorded file ${name} answered ${answer.status}`);
                return readFile(answer);
            });
            if (name.endsWith(SPLIT)) content = content.then((split) => together(split as SplitAnswer, file));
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
        return 'missing' in answer ? undefined : answer.body;
    }, language());
    const currencyNotice: DemoNotice = {kind: 'currency', currencies: manifest.currencies ?? []};
    const isUnknownCurrency = (code: string) => manifest.currencies !== undefined && !manifest.currencies.includes(code);
    const curveNotice: DemoNotice = {kind: 'curve', indexes: (manifest.indexes ?? []).map(({name}) => name)};
    /** What the bar says of a question left out by choice (`LEFT_OUT` of `scripts/demo/parts.mjs`), and null for a hole: a curve over a recorded window with an index, or the weights of a recorded set. */
    const leftOut = (key: string): DemoNotice | null => {
        if (isCustomRiskWindow(key)) return {kind: 'window', of: 'risk'};
        const index = curveIndex(key);
        if (index !== null && manifest.indexes?.every(({id}) => id !== index)) return curveNotice;
        const weighted = weightedAssets(key)?.join();
        return weighted !== undefined && manifest.weightSets?.every((set) => set.join() !== weighted) ? {kind: 'missing'} : null;
    };
    /** Another window's curve would belie the one written on the page. The rest of the list is answered: one card must not empty the others. */
    const decline = (key: string) => (isCustomWindow(key) ? {message: refusalText('missing', language()), notice: {kind: 'window', of: 'return'} as const} : null);
    const refusal = (status: number, code: string, reason: DemoRefusal) => json(status, {detail: {code, message: refusalText(reason, language())}});

    async function answer(request: DemoRequest, path: string): Promise<Response> {
        const {method, url} = request;
        const say = (outcome: DemoOutcome, more: Partial<DemoLogLine> = {}) => log.push({outcome, method, url, ...more});

        const quiet = quietAnswer(method, path, request.body);
        if (quiet !== undefined) {
            say('quiet');
            return json(200, quiet);
        }
        if (method === 'GET' && DOWNLOADS.test(path)) {
            say('refused');
            board.tell({kind: 'download'});
            return refusal(403, 'demo_read_only', 'download');
        }
        if (method === 'POST' && path === SIGNAL_PREVIEW) {
            say('left_out');
            board.answered(board.ask(), [[previewFamily(request.body), {kind: 'missing'}]]);
            return refusal(404, 'demo_not_recorded', 'missing');
        }
        const isStream = method === 'POST' && path === COMPUTE_STREAM;
        if (method === 'PUT' && path === PREFERENCES) {
            const base = (request.body as Json | null)?.base_currency;
            const unknown = typeof base === 'string' && isUnknownCurrency(base);
            // A family of its own: the preferences read again say nothing of it.
            if (typeof base === 'string') board.answered(board.ask(), [[`${PREFERENCES} currency`, unknown ? currencyNotice : null]]);
            if (unknown) {
                // Kept, it would leave the Dashboard and the brokers without answers until the page reloads.
                say('refused');
                return refusal(403, 'demo_read_only', 'save');
            }
        }
        if (method !== 'GET' && !isStream && !(method === 'POST' && READS_BY_POST.has(path))) {
            const kept = await choices.write(method, path, request.body);
            say(kept ? 'accepted' : 'refused');
            if (kept) return kept.body === null ? new Response(null, {status: 204}) : json(200, kept.body);
            const isSignOut = method === 'POST' && path === SIGN_OUT;
            if (isSignOut) board.tell({kind: 'signed_in'});
            if (isAdminSave(method, path)) {
                board.tell({kind: 'read_only'});
                if (READS_A_CODE.test(path)) return refusal(400, 'demo_read_only', 'save');
                // The other pages show the text of a 400 as it comes; for a 403, and for a code they do not know, they have words of their own.
                return json(400, {detail: refusalText('save', language())});
            }
            return refusal(403, 'demo_read_only', isSignOut ? 'sign_out' : 'save');
        }
        const asked = board.ask();
        const question = readQuestion(isStream ? {...request, url: COMPUTE} : request, frame);
        // A refusal is an answer to the very question: it comes before the closest one.
        const key = question.pieces.length === 1 ? question.pieces[0].key : null;
        const refused = key === null ? undefined : manifest.refusals?.[key];
        if (key !== null && refused) {
            board.answered(
                asked,
                familiesOf(key).map((family) => [family, null] as const),
            );
            say('recorded');
            return json(refused.status, refused.body);
        }
        const found = await answerQuestion(question, recorded, nearest, decline).catch((failure: unknown) => {
            if (failure instanceof FileGone) {
                const {key: gone} = question.pieces[0];
                board.answered(
                    asked,
                    familiesOf(gone).map((family) => [family, {kind: 'missing'}] as const),
                );
                say('unknown', {key: gone});
                onFileGone();
            }
            throw failure;
        });
        if ('missing' in found) {
            // Never the figures of another currency: the bar says which there are. In one of them it is a hole, and it says that too.
            const isOtherCurrency = currenciesIn(found.missing).some(isUnknownCurrency);
            const byChoice = isOtherCurrency ? null : leftOut(found.missing);
            const notice: DemoNotice = isOtherCurrency ? currencyNotice : (byChoice ?? {kind: 'missing'});
            board.answered(
                asked,
                familiesOf(found.missing).map((family) => [family, notice] as const),
            );
            say(byChoice ? 'left_out' : 'unknown', {key: found.missing});
            return refusal(404, 'demo_not_recorded', 'missing');
        }
        board.answered(asked, found.notices);
        const notices = [...found.notices.values()].filter((notice) => notice !== null);
        const outcome = notices.some(({kind}) => kind === 'window') ? 'left_out' : notices.length > 0 ? 'nearest' : 'recorded';
        say(outcome, notices.length > 0 ? {notices} : {});
        if (isStream) return computeLines(found.body);
        return json(found.status, method === 'GET' ? choices.read(path, found.body) : found.body);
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

    return {fetch: demoFetch, clockLagDays, board, log};
}
