/**
 * The recorder of the public demo: what a page asks, asked again whole and for every other choice, and written once.
 *
 * A visit is the only source of questions (`DemoVisit`): the pages are the app's, signed in as «Demo». The answers never
 * come from the visit: each is asked to the test backend by the name the demo looks it up with (`demoQuestion.ts`), and
 * goes to disk through `scripts/demo/recording.mjs`, which refuses what a public demo must not hold. What the page
 * received is then compared with what the demo would hand out.
 *
 * «Demo» is shown as an administrator without being one: `adminAnswers.mjs` says who answers those questions, and the page
 * and the recorder ask it the same way.
 */
import type {APIRequestContext, APIResponse, BrowserContext, Page, Request} from '@playwright/test';
import {cutPeople, PEOPLE} from '$lib/features/demo/demoAdmin';
import type {DemoFrame, DemoRequest, Json} from '$lib/features/demo/demoKey';
import {READS_BY_POST} from '$lib/features/demo/demoBackend';
import {PRICES, RATES} from '$lib/features/demo/demoBatch';
import {COMPUTE, ELIGIBILITY, RISK} from '$lib/features/demo/demoNearest';
import {quietAnswer} from '$lib/features/demo/demoQuiet';
import {answerQuestion, POSITIONS, readQuestion, wholeBody, type DemoEverything, type DemoPiece} from '$lib/features/demo/demoQuestion';
import {joinComparisons, splitComparisons} from '$lib/features/demo/demoParts';
import {asAdministrator, basketOf} from '../../scripts/demo/adminAnswers.mjs';
import {withoutAssets} from '../../scripts/demo/assets.mjs';
import {differences} from '../../scripts/demo/compare.mjs';
import {withoutFiles} from '../../scripts/demo/icons.mjs';
import {fitQuestion} from '../../scripts/demo/fit.mjs';
import {packRisk, unpackRisk} from '../../scripts/demo/vary.mjs';
import {OFFLINE_FX_PROVIDERS} from './galleryOfflineData';

/** How many questions the backend hears at once. */
const AT_ONCE = 4;
/** What the routes take in one question. */
const RISK_ANALYSES = 32;
const POSITIONS_AT_ONCE = 50;
/** So many failures are one: the backend is gone. */
const MOST_FAILURES = 200;
const FX_PROVIDERS = '/api/v1/fx/providers';
/**
 * Calls that would reach a supplier, or that a visitor cannot make: the page hears nothing. Which supplier an asset has
 * (`provider/assignments`) is read from the database: its page asks it.
 */
const NEVER = /^\/api\/v1\/(?:assets\/provider\/(?:search|probe|impact)|assets\/prices\/sync|fx\/currencies\/sync)/;

/** Who gave an answer (`recording.mjs`). */
type Origin = 'backend' | 'offline' | 'written' | 'admin';

/** What `recording.mjs` opens. */
export interface DemoSection {
    has(key: string): boolean;
    keep(piece: DemoPiece, answer: unknown, from: Origin): void;
    refuse(piece: DemoPiece, refusal: {status: number; body: unknown}, from: Origin): void;
    recorded(): {answers: Record<string, string>};
    close(): {answers: number; refusals: number};
}
interface RiskPack {
    request: DemoRequest;
    members: number[];
}

export interface Seen {
    step: string;
    request: DemoRequest;
    /** What the page received; undefined for a refusal. */
    answer: unknown;
    status: number;
}

/** Who answers for the administration. */
export interface DemoAdministration {
    /** Signed in as the test administrator. */
    api: Pick<APIRequestContext, 'fetch'>;
    /** The answers written by hand, whole, by address (`writtenAnswers`). */
    written: Readonly<Record<string, unknown>>;
}
const NOBODY: DemoAdministration = {
    api: {
        fetch: () => Promise.reject(new Error('no administrator is signed in')),
    },
    written: {},
};

/** The index of a question of `splitComparisons`. */
const indexOf = (body: Json): number => (body.analytics as Array<{parameters: {comparison_asset_id: number}}>)[0].parameters.comparison_asset_id;
const pathOf = (url: string) => new URL(url, 'http://demo.invalid').pathname;
/** What the demo shows of a live answer, before anything reads it. */
const shownOf = (path: string, answer: unknown, hidden: ReadonlySet<number>): unknown => asAdministrator(path, withoutFiles(path, withoutAssets(path, answer, hidden)));
/** An icon of the instance is an image: one it does not have is refused with data, and the demo asks for none. */
const ICONS = '/api/v1/icons/';
const isRead = ({method, url}: DemoRequest) => (method === 'GET' && !pathOf(url).startsWith(ICONS)) || (method === 'POST' && (READS_BY_POST.has(pathOf(url)) || pathOf(url) === `${COMPUTE}/stream`));

/** A step has its own short limit: without one a control that is not there would hold the recording until the part's. */
const CONTROL_MS = 30_000;
const PAGE_MS = 60_000;

/** The same promise, refused by name when it takes too long: `page.evaluate` has no limit of its own. */
async function within<T>(limit: number, what: string, work: Promise<T>): Promise<T> {
    let timer: ReturnType<typeof setTimeout> | undefined;
    const late = new Promise<never>((_, refuse) => {
        timer = setTimeout(() => refuse(new Error(`${what}: no answer in ${limit / 1000} s`)), limit);
    });
    return Promise.race([work, late]).finally(() => clearTimeout(timer));
}

/** Listens to a page, and stands between it and the suppliers. */
export class DemoVisit {
    readonly seen: Seen[] = [];
    readonly problems: string[] = [];
    step = 'open';
    private readonly flying = new Set<Request>();
    private quietSince = Date.now();

    constructor(
        readonly page: Page,
        /** The assets the page must not know of (`assets.mjs`). */
        private readonly hidden: ReadonlySet<number> = new Set(),
        private readonly administration: DemoAdministration = NOBODY,
    ) {
        page.setDefaultTimeout(CONTROL_MS);
        page.setDefaultNavigationTimeout(PAGE_MS);
        page.on('request', (request) => {
            if (!pathOf(request.url()).startsWith('/api/') || request.resourceType() === 'eventsource') return;
            this.flying.add(request);
        });
        const landed = (request: Request) => {
            if (this.flying.delete(request)) this.quietSince = Date.now();
        };
        page.on('requestfinished', landed);
        page.on('requestfailed', landed);
        page.on('pageerror', (error) => this.problems.push(`${this.step}: ${String(error).split('\n')[0]}`));
    }

    async start(): Promise<void> {
        await this.page.route('**/api/**', async (route) => {
            const from = route.request();
            const url = new URL(from.url());
            const request: DemoRequest = {method: from.method(), url: url.pathname + url.search, body: parse(from.postData())};
            const quiet = quietAnswer(request.method, url.pathname, request.body);
            if (quiet !== undefined) return route.fulfill({json: quiet});
            if (url.pathname === FX_PROVIDERS) {
                this.seen.push({step: this.step, request, answer: OFFLINE_FX_PROVIDERS, status: 200});
                return route.fulfill({json: OFFLINE_FX_PROVIDERS});
            }
            const basket = basketOf(request.method, url.pathname);
            const {written} = this.administration;
            if (basket === 'written' && Object.hasOwn(written, url.pathname)) {
                const whole = written[url.pathname];
                const answer = url.pathname === PEOPLE ? cutPeople(whole, url.searchParams) : whole;
                this.seen.push({step: this.step, request, answer, status: 200});
                return route.fulfill({json: answer});
            }
            if (basket === 'written' || basket === 'never') {
                this.problems.push(`${this.step}: ${request.method} ${url.pathname}: the demo has no answer for this question of the administration`);
                return route.abort();
            }
            if (NEVER.test(url.pathname)) return route.abort();
            try {
                // The page receives a calculation whole: a pause would wait for a reply nobody can give.
                url.searchParams.delete('pausable');
                const answer: APIResponse = basket === 'admin' ? await this.administration.api.fetch(url.href, {timeout: 120_000}) : await route.fetch({url: url.href, timeout: 120_000});
                if (answer.status() === 429 || answer.status() >= 500) this.problems.push(`${this.step}: ${request.method} ${url.pathname} → ${answer.status()}`);
                // An image is a file of the instance: the demo has none of them, and publishes its own icons (`icons.mjs`).
                if (!isRead(request) || /^(?:image|font)\//.test(answer.headers()['content-type'] ?? '')) return await route.fulfill({response: answer});
                const received = answer.ok() ? parse(await answer.text()) : undefined;
                const shown = shownOf(url.pathname, received, this.hidden);
                this.seen.push({step: this.step, request, answer: shown, status: answer.status()});
                await route.fulfill({response: answer, ...(shown === received ? {} : {json: shown})});
            } catch {
                // The page dropped the request: a tab left, a reload. It asks again when it needs it.
                await route.abort().catch(() => {});
            }
        });
    }

    /** Nothing on its way for a while, and nothing on the page says it is busy. */
    async settle(limit = 60_000): Promise<void> {
        const until = Date.now() + limit;
        let busy: string[] = [];
        while (Date.now() < until) {
            const signs = this.page.evaluate(() => [...document.querySelectorAll<HTMLElement>('[data-busy="true"], [aria-busy="true"], #app-splash')].map((one) => one.dataset.testid ?? one.id ?? one.tagName));
            busy = await within(CONTROL_MS, 'the page', signs).catch(() => ['a page not drawn']);
            if (busy.length === 0 && this.flying.size === 0 && Date.now() - this.quietSince >= 500) return;
            await new Promise((done) => setTimeout(done, 100));
        }
        this.problems.push(`${this.step}: not still after ${limit / 1000} s (busy: ${busy.join(', ') || 'nothing'}; on their way: ${[...this.flying].map((one) => pathOf(one.url())).join(', ') || 'none'})`);
    }

    async go(step: string, url: string, ready: string | RegExp): Promise<void> {
        this.step = step;
        await this.page.goto(url);
        await this.page.getByTestId(ready).first().waitFor({timeout: 60_000});
        await this.scroll();
        await this.settle();
    }

    /** Presses a control of the page, and waits for what it asks. */
    async press(testId: string): Promise<void> {
        this.step = `${this.step.split(' · ')[0]} · ${testId}`;
        await this.page.getByTestId(testId).first().click({timeout: 15_000});
        await this.settle();
    }

    /** Some cards ask only when they come into view. */
    private async scroll(): Promise<void> {
        const scrolled = this.page.evaluate(async () => {
            for (const box of [document.scrollingElement, ...document.querySelectorAll('main')]) {
                if (!box) continue;
                for (let top = 0; top < box.scrollHeight; top += 700) {
                    box.scrollTop = top;
                    await new Promise((done) => requestAnimationFrame(() => done(null)));
                }
                box.scrollTop = 0;
            }
        });
        await within(PAGE_MS, 'scrolling the page', scrolled);
    }
}

/** The route without its ids; for the risk, the analyses too, and whether an index is among them. */
function kindOf(url: string, body: unknown): string {
    const route = pathOf(url)
        .replace('/api/v1/', '')
        .replaceAll(/\/\d+(?=\/|$)/g, '/:id');
    if (pathOf(url) !== RISK) return route;
    const {scope, analytics} = body as {scope: {kind: string}; analytics: Array<{analytic_code: string; parameters?: Json}>};
    const codes = new Set(analytics.map(({analytic_code, parameters}) => `${analytic_code.startsWith('trajectory_') ? 'trajectory' : analytic_code}${parameters?.comparison_asset_id === undefined ? '' : ' with an index'}`));
    return `${route} · ${scope.kind} · ${[...codes].sort().join(', ')}`;
}

/** Why the backend refused, without a value of the answer: its code, or the fields it did not take. */
function reasonOf(answer: unknown): string {
    const {detail} = (answer ?? {}) as {detail?: unknown};
    const reasons = Array.isArray(detail) ? detail.map(({loc, type}: {loc?: unknown[]; type?: string}) => `${loc?.join('.')} (${type})`) : [(detail as {code?: unknown} | undefined)?.code].filter((code) => typeof code === 'string');
    return reasons.length > 0 ? `: ${[...new Set(reasons)].slice(0, 3).join(', ')}` : '';
}

function parse(text: string | null): unknown {
    if (text === null || text === '') return null;
    try {
        return JSON.parse(text);
    } catch {
        return text;
    }
}

/** The app opened as «Demo», on a choice of period, brokers and currency, without a click. */
export async function openAs(context: BrowserContext, choice: {userId: number; start: string; end: string; brokers?: number[]; currency?: string}): Promise<void> {
    await context.addInitScript(({userId, start, end, brokers = [], currency = null}) => {
        // A reload keeps what the page has changed since.
        if (sessionStorage.getItem('demo-recording') !== null) return;
        sessionStorage.setItem('demo-recording', 'on');
        sessionStorage.setItem('librefolio_dateRange', JSON.stringify({start, end}));
        sessionStorage.setItem(`librefolio_dashboardView:${userId}`, JSON.stringify({targetCurrency: currency, brokerIds: brokers}));
        localStorage.setItem('librefolio-theme', 'light');
        localStorage.setItem('librefolio-locale', 'en');
    }, choice);
}

/** Asks the backend and writes the section, question by question, in the order they are given. */
export class DemoRecorder {
    readonly counts = {asked: 0, refused: 0, blocked: 0};
    /** How many requests each kind of question took, and their time: several are on their way at once, so the times overlap. */
    readonly timings: Record<string, {requests: number; ms: number}> = {};
    /** What went wrong, by reason, with the first question it happened to: the others go on, so one run names them all. */
    readonly failures = new Map<string, {times: number; first: DemoRequest}>();
    private readonly verdicts = new Map<string, Promise<ReadonlySet<number>>>();
    private readonly waiting = new Map<string, DemoPiece>();
    private computing: Promise<unknown> = Promise.resolve();

    /** Where the answers go: opened after the first questions, which say what the periods are. */
    section!: DemoSection;

    constructor(
        private readonly api: APIRequestContext,
        readonly frame: DemoFrame,
        private readonly everything: DemoEverything,
        /** What the API would refuse in a question, before it is sent (`requestProblem`). */
        private readonly problem: (request: DemoRequest) => string | null,
        /** The assets the demo does not show (`assets.mjs`). */
        private readonly hidden: ReadonlySet<number> = new Set(),
        private readonly administration: DemoAdministration = NOBODY,
    ) {}

    private fail(request: DemoRequest, error: unknown): void {
        const reason = (error instanceof Error ? error.message : String(error)).replace(/\s*\n\s*/g, ' ').slice(0, 400);
        this.failures.set(reason, {times: (this.failures.get(reason)?.times ?? 0) + 1, first: this.failures.get(reason)?.first ?? request});
        if ([...this.failures.values()].reduce((sum, {times}) => sum + times, 0) > MOST_FAILURES) throw new Error(`More than ${MOST_FAILURES} questions failed, the last one: ${reason}`);
    }

    /** The body of a question that is answered in part, whole. */
    whole(ask: DemoRequest): unknown {
        return wholeBody(ask, this.everything);
    }

    /** The test backend's answer, or the one written in its place; its refusal is an answer too. */
    async ask({method, url, body}: DemoRequest): Promise<{status: number; body: unknown}> {
        const {api, written} = this.administration;
        const basket = basketOf(method, pathOf(url));
        if (basket === 'written' && Object.hasOwn(written, pathOf(url))) return {status: 200, body: written[pathOf(url)]};
        if (basket !== 'demo' && basket !== 'admin') throw new Error(`${method} ${pathOf(url)}: the demo has no answer for this question of the administration`);
        const wrong = this.problem({method, url, body});
        if (wrong !== null) throw new Error(`not sent: ${wrong}`);
        this.counts.asked += 1;
        const started = performance.now();
        const answer = await (basket === 'admin' ? api : this.api).fetch(url, {method, ...(body === null || body === undefined ? {} : {data: body}), timeout: 180_000});
        const time = (this.timings[kindOf(url, body)] ??= {requests: 0, ms: 0});
        time.requests += 1;
        time.ms += Math.round(performance.now() - started);
        if (answer.status() >= 500 || [401, 403, 422, 429].includes(answer.status())) throw new Error(`${method} ${pathOf(url)} → ${answer.status()}${reasonOf(parse(await answer.text()))}`);
        return {status: answer.status(), body: shownOf(pathOf(url), parse(await answer.text()), this.hidden)};
    }

    /** Puts the questions of a request on the list; a question already there, or recorded, is not asked again. */
    add(request: DemoRequest): void {
        for (const piece of readQuestion(request, this.frame).pieces) {
            if (!this.section.has(piece.key) && !this.waiting.has(piece.key)) this.waiting.set(piece.key, {...piece, ask: {...piece.ask, body: this.whole(piece.ask)}});
        }
    }

    /** The route takes some positions at a time, and the recording holds them all. */
    private async askPositions(ask: DemoRequest): Promise<{status: number; body: unknown}> {
        const {positions} = ask.body as {positions: Json[]};
        let whole: (Json & {series: unknown[]}) | null = null;
        for (let from = 0; from < positions.length; from += POSITIONS_AT_ONCE) {
            const {status, body} = await this.ask({...ask, body: {...(ask.body as Json), positions: positions.slice(from, from + POSITIONS_AT_ONCE)}});
            if (status !== 200) return {status, body};
            const part = body as Json & {series: unknown[]};
            whole = whole === null ? part : {...(whole as Json), series: [...(whole as {series: unknown[]}).series, ...part.series]};
        }
        return {status: 200, body: whole};
    }

    /** A question of the laboratory as it asks it once it knows which assets can be measured in the period; null for any other, or with all of them there. */
    async fitted(request: DemoRequest): Promise<DemoRequest | null> {
        const {scope, date_range, target_currency} = (request.body ?? {}) as Json & {scope?: {kind?: string; asset_ids: number[]}};
        return scope?.kind === 'asset_set' ? fitQuestion(request, await this.unfit({date_range, target_currency}, scope.asset_ids)) : null;
    }

    /** The assets that cannot be measured in the period: the page never asks for them, as an index (`L3Benchmark`) or in a set. */
    private unfit({date_range, target_currency}: Json, asset_ids: number[]): Promise<ReadonlySet<number>> {
        const name = JSON.stringify([date_range, target_currency, asset_ids]);
        const known = this.verdicts.get(name);
        if (known) return known;
        const asking = this.ask({method: 'POST', url: ELIGIBILITY, body: {asset_ids, date_range, target_currency}}).then(({status, body}) => {
            if (status !== 200) throw new Error(`${ELIGIBILITY} → ${status}`);
            return new Set((body as {items: Array<{asset_id: number; level: string}>}).items.filter(({level}) => level === 'ineligible').map(({asset_id}) => asset_id));
        });
        this.verdicts.set(name, asking);
        return asking;
    }

    /** The answer to the body of a whole question, asked in as many requests as the route needs. */
    private async askWhole(ask: DemoRequest): Promise<{status: number; body: unknown}> {
        if (pathOf(ask.url) === POSITIONS) return this.askPositions(ask);
        // One calculation at a time for each user: a second one is refused, not queued.
        if (pathOf(ask.url) === COMPUTE) {
            const answer = this.computing.then(() => this.ask(ask));
            this.computing = answer.catch(() => {});
            return answer;
        }
        const one = pathOf(ask.url) === RISK ? splitComparisons(ask.body as Json) : null;
        if (one === null) return this.ask(ask);
        const blocked = await this.unfit(ask.body as Json, one.map(indexOf));
        const answers: unknown[] = [];
        for (const body of one) {
            if (blocked.has(indexOf(body))) {
                this.counts.blocked += 1;
                continue;
            }
            const answer = await this.ask({...ask, body});
            if (answer.status !== 200) return answer;
            answers.push(answer.body);
        }
        return {status: 200, body: joinComparisons(answers)};
    }

    /**
     * Asks one question now, for whoever must judge its answer before it is recorded: `keep` records that very answer, and
     * without it nothing of the question stays.
     */
    async askFirst(request: DemoRequest): Promise<{answer: unknown; keep: () => void}> {
        const [piece] = readQuestion(request, this.frame).pieces;
        const {status, body} = await this.askWhole({...piece.ask, body: this.whole(piece.ask)});
        if (status !== 200) throw new Error(`${request.method} ${pathOf(request.url)} → ${status}${reasonOf(body)}`);
        return {answer: body, keep: () => this.section.keep(piece, piece.keep(body), 'backend')};
    }

    /** Asks what is on the list, several at once, and writes the answers in the order of the list. */
    async flush(): Promise<void> {
        const pieces = [...this.waiting.values()];
        this.waiting.clear();
        // One that failed has no answer, and is said in `failures`.
        const answers = new Array<{status: number; body: unknown} | undefined>(pieces.length);
        const packed = ({ask}: DemoPiece) => pathOf(ask.url) === RISK && splitComparisons(ask.body as Json) === null;
        const risk = pieces.flatMap((piece, index) => (packed(piece) ? [index] : []));
        const asked = risk.map((index) => pieces[index].ask);
        const work = [
            ...(packRisk(asked, RISK_ANALYSES) as RiskPack[]).map((pack) => ({
                request: pack.request,
                run: async () => {
                    const answer = await this.ask(pack.request);
                    if (answer.status !== 200) throw new Error(`POST ${RISK} → ${answer.status}${reasonOf(answer.body)}`);
                    (unpackRisk(pack, asked, answer.body) as unknown[]).forEach((body, index) => (answers[risk[pack.members[index]]] = {status: 200, body}));
                },
            })),
            ...pieces.flatMap((piece, index) =>
                packed(piece)
                    ? []
                    : [
                          {
                              request: piece.ask,
                              run: async () => {
                                  answers[index] = pathOf(piece.ask.url) === FX_PROVIDERS ? {status: 200, body: OFFLINE_FX_PROVIDERS} : await this.askWhole(piece.ask);
                              },
                          },
                      ],
            ),
        ];
        await Promise.all(
            Array.from({length: AT_ONCE}, async () => {
                for (let next = work.shift(); next; next = work.shift()) await next.run().catch((error: unknown) => this.fail(next.request, error));
            }),
        );
        pieces.forEach((piece, index) => {
            const answer = answers[index];
            if (!answer) return;
            const {status, body} = answer;
            const basket = basketOf(piece.ask.method, pathOf(piece.ask.url));
            const from: Origin = pathOf(piece.ask.url) === FX_PROVIDERS ? 'offline' : basket === 'written' || basket === 'admin' ? basket : 'backend';
            try {
                if (status < 400) return this.section.keep(piece, piece.keep(body), from);
                this.counts.refused += 1;
                // The page has words for a refusal, and the demo says the same: only where the question has one answer.
                if (![PRICES, RATES].includes(pathOf(piece.ask.url))) this.section.refuse(piece, {status, body}, from);
            } catch (error) {
                this.fail(piece.ask, error);
            }
        });
    }

    /**
     * What the page received against what the demo hands out for the same request, both before the names are changed: the
     * pieces are asked again, whole, and cut. Returns the differences, as `step: route: path`.
     */
    async compare(seen: readonly Seen[]): Promise<string[]> {
        const found: string[] = [];
        const compareOne = async ({step, request, answer}: Seen) => {
            const question = readQuestion(request, this.frame);
            const answers = new Map<string, unknown>();
            for (const piece of question.pieces) {
                const whole = {...piece.ask, body: this.whole(piece.ask)};
                const {status, body} = await this.askWhole(whole);
                if (status < 400) answers.set(piece.key, piece.keep(body));
            }
            const route = `${request.method} ${pathOf(request.url)}`;
            const cut = await answerQuestion(question, async (key) => answers.get(key));
            const paths: string[] = 'missing' in cut ? ['no answer'] : differences(cut.body, answer, {route});
            found.push(...paths.map((path) => `${step}: ${route}: ${path}`));
        };
        for (const one of seen) {
            if (one.answer !== undefined && pathOf(one.request.url) !== FX_PROVIDERS) await compareOne(one).catch((error: unknown) => this.fail(one.request, error));
        }
        return found;
    }
}
