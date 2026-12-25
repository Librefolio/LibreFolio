/**
 * The recording of the public demo (`./dev.py mkdocs demo`): not a test of the app, but its answers, kept.
 *
 * One test records one part (`scripts/demo/parts.mjs`) in a folder of its own, whatever happens to the others: «Demo» opens
 * the part's pages, and what they asked is asked again for every ready period, group of brokers and index. Nothing is
 * computed and nothing is written by hand: a question that no page asked is not in the demo, and an answer that is not fit
 * for a public site stops the part (`scripts/demo/recording.mjs`).
 *
 * `LF_DEMO_RECORDING`: `all` the parts chosen, or `missing` for the ones not recorded yet from this database. Without it
 * nothing runs.
 */
import {existsSync, mkdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {computeStartDate} from '$lib/components/ui/date/datePresets';
import type {DemoFrame, DemoRequest, Json} from '$lib/features/demo/demoKey';
import {api as client} from '$lib/api/generated';
import {RATES} from '$lib/features/demo/demoBatch';
import {isComparisonCut, isYearlyCut, LOTS, PLANNER_SOURCE, yearlyAlone} from '$lib/features/demo/demoParts';
import {RISK} from '$lib/features/demo/demoNearest';
import {POSITIONS, REPORT, wholeReportBody} from '$lib/features/demo/demoQuestion';
import {todayIso} from '$lib/utils/dateOnly';
import {requestProblem, schemaProblems} from '../scripts/demo/checks.mjs';
import {checkPlans, toolFingerprints} from '../scripts/demo/plans.mjs';
import {CURRENCIES, HOME, partFolder, PARTS} from '../scripts/demo/parts.mjs';
import {apiFingerprint, isRecorded, openSection} from '../scripts/demo/recording.mjs';
import {PENDING_START, periodQuestions, PRESETS, vary} from '../scripts/demo/vary.mjs';
import {visitAsset, visitBroker, visitDashboard, visitLab, visitLists, visitLots, visitPair, visitSettings} from './fixtures/demoPages';
import {calculateExample, COMPUTE, PLAN_BROKER, PLAN_DRAFTS} from './fixtures/demoPlans';
import {DemoRecorder, DemoVisit, ELIGIBILITY, openAs, type Seen} from './fixtures/demoRecorder';
import {expect, test, type Browser} from './fixtures/playwright';
import {SUPPORTED_LANGUAGES, TEST_DEMO} from './fixtures/test-users';

const MODE = process.env.LF_DEMO_RECORDING;
const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(FRONTEND, 'demo-recording');
const PERIODS: Array<Parameters<typeof computeStartDate>[0]> = [...PRESETS];
const WINDOW_DAYS = [30, 7, 90, 365];

interface Asset {
    id: number;
    display_name: string;
    currency: string;
    is_benchmark?: boolean;
}
interface Signal {
    signal_code: string;
    default_params?: Json;
}

/** Every group of the brokers, the whole first. */
function groupsOf(brokers: number[]): number[][] {
    const all = Array.from({length: 2 ** brokers.length - 1}, (_one, index) => brokers.filter((_id, bit) => (index + 1) & (1 << bit)));
    return all.sort((a, b) => b.length - a.length);
}

const post = (url: string, body: unknown): DemoRequest => ({method: 'POST', url, body});
const get = (url: string): DemoRequest => ({method: 'GET', url, body: null});

const reportOf = (name: string) => path.join(OUT, 'reports', `${path.basename(partFolder(OUT, name))}.json`);
/** What `make.mjs --outcome` reads: how a part ended, and every reason it is red. */
function writeReport(name: string, report: object): void {
    mkdirSync(path.join(OUT, 'reports'), {recursive: true});
    writeFileSync(reportOf(name), JSON.stringify(report, null, 1));
}

/** «Demo» signed in, what the demo speaks of, and the part's folder to write in. */
async function begin(browser: Browser, baseURL: string | undefined, {name, currency}: {name: string; currency: string | null}) {
    const started = Date.now();
    const seconds = () => Math.round((Date.now() - started) / 1000);
    const say = (text: string) => console.log(`[demo · ${name} · ${seconds()} s] ${text}`);
    const look = {baseURL, viewport: {width: 1600, height: 1000}, reducedMotion: 'reduce'} as const;

    const context = await browser.newContext(look);
    const api = context.request;
    const signedIn = await api.post('/api/v1/auth/login', {data: {username: TEST_DEMO.username, password: TEST_DEMO.password}});
    expect(signedIn.ok(), 'Demo signs in').toBe(true);
    const read = async <T>(url: string): Promise<T> => {
        const answer = await api.get(url);
        expect(answer.ok(), url).toBe(true);
        return (await answer.json()) as T;
    };

    const {user} = await read<{user: {id: number; created_at: string}}>('/api/v1/auth/me');
    const contract = readFileSync(path.join(FRONTEND, 'src/lib/api/openapi.json'), 'utf8');
    const openapi = JSON.parse(contract);
    const problem = (request: DemoRequest): string | null => requestProblem(request, openapi);
    const today = todayIso();
    // Every new test database has a «Demo» of its own, created with it.
    const identity = {recordedOn: today, api: apiFingerprint(contract), database: user.created_at};
    const folder = partFolder(OUT, name);
    test.skip(MODE === 'missing' && isRecorded(folder, identity), 'recorded already');
    rmSync(reportOf(name), {force: true});
    const brokers = (await read<{items: Array<{id: number; name: string}>}>('/api/v1/brokers')).items;
    const brokerIds = brokers.map(({id}) => id);
    const assets = await read<Asset[]>('/api/v1/assets/query');
    const {version} = await read<{version: string}>('/api/v1/system/info');
    const routes = (await read<{items: Array<{base: string; quote: string}>}>('/api/v1/fx/providers/routes')).items;
    const pairs = [...new Set(routes.map(({base, quote}) => `${base}/${quote}`))];
    const benchmarks = [...assets].sort((a, b) => Number(b.is_benchmark ?? false) - Number(a.is_benchmark ?? false)).map(({id}) => id);
    const marked = assets.filter((asset) => asset.is_benchmark).map(({id}) => id);
    expect(brokers, "Demo's three brokers").toHaveLength(3);

    const groups = groupsOf(brokerIds);
    const starts = Object.fromEntries(PERIODS.map((preset) => [preset, computeStartDate(preset)]));
    // «Everything» begins on another day for each group: the page asks it of the group chosen, and goes on with it.
    const reports = await Promise.all(
        groups.map(async (group) => {
            const answer = await api.post(REPORT, {data: wholeReportBody({broker_ids: group, date_range: {start: 'min', end: today}, target_currency: HOME})});
            expect(answer.ok(), `the report of ${group.join('+')}`).toBe(true);
            return (await answer.json()) as {history: Array<{date: string}>; positions_contribution: {positions: Array<{asset_id: number; broker_id: number | null}>}};
        }),
    );
    const firstDays = reports.map(({history}) => history[0].date);
    const positions = reports[0].positions_contribution.positions.flatMap(({asset_id, broker_id}) => (broker_id === null ? [] : [{asset_id, broker_id}]));
    const held = [...new Set(positions.map(({asset_id}) => asset_id))];
    const frame: DemoFrame = {recordedOn: today, periods: PERIODS.map((preset) => ({name: preset, start: starts[preset], ...(preset === 'MAX' ? {firstDay: firstDays[0]} : {})}))};

    const recorder = new DemoRecorder(api, frame, {brokers: brokerIds, pairs, benchmarks, positions}, problem);
    recorder.section = openSection(folder, {...identity, periods: frame.periods.map((one) => ({...one})), version, whole: (ask: DemoRequest) => recorder.whole(ask)});
    say(`${assets.length} assets, ${pairs.length} pairs, brokers from ${firstDays.join(', ')}`);

    const problems: string[] = [];
    /** One visit of the pages, in a browser of its own: the only source of the questions. */
    const questions: DemoRequest[] = [];
    const visit = async (title: string, choice: {start?: string; brokers?: number[]}, steps: (visit: DemoVisit) => Promise<void>) => {
        const own = await browser.newContext({...look, storageState: await context.storageState()});
        await openAs(own, {userId: user.id, start: choice.start ?? starts['3M'], end: today, brokers: choice.brokers});
        const one = new DemoVisit(await own.newPage());
        await one.start();
        // What the page asked before a step went wrong is recorded all the same: the part stays open, and says every reason.
        await steps(one).catch(async (error: unknown) => {
            const text = String(error);
            // The control it waited for is written under the first line.
            one.problems.push(`${one.step}: ${[text.split('\n')[0], ...(/waiting for .+/.exec(text) ?? [])].join(' ')}`);
            await one.page.screenshot({path: reportOf(name).replace('.json', `-${title.replaceAll(' ', '-')}.png`)}).catch(() => {});
        });
        await own.close();
        say(`${title}: ${one.seen.length} questions`);
        questions.push(...one.seen.map(({request}) => request));
        problems.push(...one.problems.map((problem) => `${title}: ${problem}`));
        return one;
    };
    /** Closes the part once what the pages received is what the demo hands out. A red part stays open: it is missing. */
    const end = async (seen: Seen[]) => {
        // The pages are opened in one currency: its parts have compared them already.
        const differences = currency === null || currency === HOME ? await recorder.compare(seen) : [];
        const recorded = recorder.section.recorded();
        // A question that leaves out the brokers or the currency would be recorded as it is for every other choice of them. The
        // other pages mean every broker by it, whatever the Dashboard's choice is: the laboratory's «All mine».
        const choosesBrokers = /^(?:dashboard|brokers) /.test(name);
        const unnamed = new Set(
            questions.flatMap(({url, body}) => {
                const text = JSON.stringify(body);
                const lacks = [...(!choosesBrokers || /"broker_ids":\[|"kind":"(?!portfolio)/.test(text) ? [] : ['broker']), ...(url === LOTS || /"target_currency":"/.test(text) ? [] : ['currency'])];
                return (VALUED.has(url) || url === LOTS) && lacks.length > 0 ? [`${url} names no ${lacks.join(' and no ')}: ${text.slice(0, 300)}`] : [];
            }),
        );
        problems.push(...unnamed, ...[...recorder.failures].map(([reason, {times}]) => `${reason}${times > 1 ? ` (${times} times)` : ''}`));
        const refused: string[] = schemaProblems(recorded, client.api, [RATES]);
        writeReport(name, {seconds: seconds(), counts: recorder.counts, timings: recorder.timings, problems, differences, refused, failures: [...recorder.failures], questions: [...new Set(questions.map((one) => JSON.stringify(one)))].map((one) => JSON.parse(one))});
        say(`${Object.keys(recorded.answers).length} answers, ${refused.length} refused by the app, ${differences.length} differences, ${problems.length} problems`);
        expect(refused, 'the app accepts every answer').toEqual([]);
        expect(differences, 'the demo hands out what the page received').toEqual([]);
        expect(problems, 'every page came to rest').toEqual([]);
        recorder.section.close();
        await context.close();
    };
    return {read, problem, brokers, brokerIds, assets, held, pairs, benchmarks, marked, today, groups, starts, firstDays, recorder, problems, visit, say, end};
}
type Session = Awaited<ReturnType<typeof begin>>;

const asked = (...visits: DemoVisit[]) => visits.flatMap(({seen}) => seen.map(({request}) => request));
const seenIn = (...visits: DemoVisit[]) => visits.flatMap(({seen}) => seen);
/** What depends on the brokers chosen. */
const VALUED = new Set([REPORT, POSITIONS, '/api/v1/portfolio/allocation', RISK]);
/** The lots are valued in their asset's currency, whatever the one of the page. The indexes to choose from follow the period, not the brokers. */
const ofPortfolio = (requests: DemoRequest[], currency: string) => requests.filter(({url}) => VALUED.has(url) || url === ELIGIBILITY || (url === LOTS && currency === HOME));

/** What the parts of the pages have in common: what was asked, then the same for every ready period. */
function variations({marked, brokerIds, starts, firstDays, recorder, say, problem}: Session, currency: string) {
    const [benchmark] = marked;
    if (benchmark === undefined) throw new Error('No asset is a benchmark: check backend/test_scripts/test_db/populate_mock_data.py');
    const everythingStarts = ['min', ...new Set([...firstDays, PENDING_START])];
    return {
        benchmark,
        /** As the pages asked: first, or the app's own defaults would not win where two answers are as close. */
        async asAsked(requests: DemoRequest[]) {
            if (currency !== HOME) return;
            for (const request of requests) recorder.add(request);
            await recorder.flush();
        },
        async everyPeriod(choices: Array<{requests: DemoRequest[]; from?: number[]; groups?: number[][]; indexes?: number[]}>) {
            for (const preset of PERIODS) {
                const whole = choices.map(({requests, from = brokerIds, groups = [from], indexes = [benchmark]}) => ({requests, from, groups, indexes}));
                const period = {starts: preset === 'MAX' ? everythingStarts : [starts[preset]], from: {currency: HOME, start: starts['3M'], benchmark}, currency, problem};
                for (const request of periodQuestions(whole, period)) recorder.add(request);
                await recorder.flush();
                say(`${preset}: ${JSON.stringify(recorder.counts)}`);
            }
        },
    };
}

/** The Dashboard, and the lots of each asset «Demo» has or had, opened from it. */
const dashboardOf = ({held, visit}: Session, benchmark: number, currency: string) =>
    visit('dashboard', {}, async (one) => {
        await visitDashboard(one, benchmark);
        if (currency === HOME) for (const asset of held) await visitLots(one, asset);
    });

/** An example plan, alone, in minutes, when its Tool's contract changes: a plan of another contract is refused by the app. */
const planOf =
    (code: string) =>
    async ({brokers, brokerIds, assets, recorder, visit, end}: Session) => {
        const draft = PLAN_DRAFTS.find(({tool}) => tool === code);
        const broker = brokers.find(({name}) => name === PLAN_BROKER);
        if (!draft || !broker) throw new Error(`No draft for ${code}, or «Demo» has no broker ${PLAN_BROKER}: check backend/test_scripts/test_db/demo_year.py`);
        const ids = {broker: broker.id, assets: new Map(assets.map(({id, display_name}) => [display_name, id]))};
        let example: DemoRequest[] = [];
        const page = await visit(draft.component, {}, async (one) => {
            await one.go('tools', '/tools', /^tool-card-/);
            example = await calculateExample(one, draft, ids);
        });
        for (const request of example) recorder.add(request);
        const seen = page.seen.filter(({request}) => !request.url.startsWith(COMPUTE));
        for (const {request} of seen) {
            recorder.add(request);
            // The draft may be valued in another currency.
            for (const currency of CURRENCIES) if (request.url === PLANNER_SOURCE) recorder.add(vary(request, {brokers: brokerIds, currency: HOME, start: ''}, {currency}));
        }
        await recorder.flush();
        checkPlans(recorder.section.recorded(), {[code]: toolFingerprints(readFileSync(path.join(FRONTEND, 'src/lib/api/tool-contracts.openapi.json'), 'utf8'))[code]});
        await end(seen);
    };

/** A page as it opens, then the same in every ready period. */
const pagesOf =
    (title: string, steps: (visit: DemoVisit, session: Session, benchmark: number) => Promise<void>, everyMarked = false) =>
    async (session: Session, currency: string) => {
        const {benchmark, asAsked, everyPeriod} = variations(session, currency);
        const pages = await session.visit(title, {}, (one) => steps(one, session, benchmark));
        await asAsked(asked(pages));
        await everyPeriod([{requests: asked(pages), ...(everyMarked ? {indexes: session.marked} : {})}]);
        await session.end(seenIn(pages));
    };

/** The pages opened on «everything», before they know its first day. */
const firstDayOf = (title: string, steps: (visit: DemoVisit, session: Session, benchmark: number) => Promise<void>) => async (session: Session) => {
    const {benchmark, asAsked} = variations(session, HOME);
    const pages = await session.visit(title, {start: 'min'}, (one) => steps(one, session, benchmark));
    await asAsked(asked(pages));
    await session.end(seenIn(pages));
};

/**
 * The questions that name an index, for the other marked ones, or for the assets that are not marked. The comparison itself
 * is recorded with every index where it is asked. The bars by year too, together with the portfolio: here the indexes alone,
 * as a page asks them that opens with one already chosen.
 */
async function everyIndex(session: Session, currency: string, benchmark: number, page: DemoVisit, which: 'marked' | 'others', choice: {from: number[]; groups: number[][]}) {
    const requests = asked(page).filter(({body}) => JSON.stringify(body)?.includes(`"comparison_asset_id":${benchmark}`) && !isComparisonCut(body as Json));
    const bars = which === 'others' ? [] : asked(page).flatMap((request) => (request.url === RISK && isYearlyCut(request.body as Json) ? [{...request, body: yearlyAlone(request.body as Json)}] : []));
    if (which === 'marked' && bars.length === 0) throw new Error('The page asked no bars by year: the indexes alone would be missing');
    await variations(session, currency).everyPeriod([
        {requests, ...choice, indexes: which === 'marked' ? session.marked.filter((id) => id !== benchmark) : session.benchmarks.filter((id) => !session.marked.includes(id))},
        {requests: bars, ...choice},
    ]);
    await session.end([]);
}

const dashboardIndexes = (which: 'marked' | 'others') => async (session: Session, currency: string) => {
    const {benchmark} = variations(session, currency);
    const page = await session.visit('dashboard', {}, (one) => visitDashboard(one, benchmark));
    await everyIndex(session, currency, benchmark, page, which, {from: session.brokerIds, groups: session.groups});
};
const brokerIndexes = (which: 'marked' | 'others') => async (session: Session, currency: string) => {
    const {brokerIds} = session;
    const {benchmark} = variations(session, currency);
    const page = await session.visit('broker page', {}, (one) => visitBroker(one, brokerIds[0], benchmark));
    await everyIndex(session, currency, benchmark, page, which, {from: [brokerIds[0]], groups: brokerIds.map((id) => [id])});
};

/** Each indicator alone, in every period. */
async function everyIndicator({read, starts, recorder, say, end}: Session, catalogue: string, more: Json[], ask: (start: string, signals: Json[]) => DemoRequest[]) {
    const signals: Json[] = (await read<{items: Signal[]}>(catalogue)).items.map(({signal_code, default_params}) => ({instance_id: signal_code, signal_code, params: default_params ?? {}}));
    for (const preset of PERIODS) {
        for (const request of ask(starts[preset], [...signals, ...more])) recorder.add(request);
        await recorder.flush();
        say(`${preset}: ${JSON.stringify(recorder.counts)}`);
    }
    await end([]);
}

const everyAsset = async (one: DemoVisit, {assets}: Session) => {
    for (const {id} of assets) await visitAsset(one, id);
};

/** How each part of `parts.mjs` is recorded: `currency` is the one of the part, the home one where it has none. */
const RECORD: Record<string, (session: Session, currency: string) => Promise<void>> = {
    'tools pac': planOf('pac_allocator'),
    'tools rebalancer': planOf('portfolio_rebalancer'),
    async 'dashboard all-brokers'(session, currency) {
        const {benchmark, asAsked, everyPeriod} = variations(session, currency);
        const page = await dashboardOf(session, benchmark, currency);
        await asAsked(asked(page));
        await everyPeriod([{requests: ofPortfolio(asked(page), currency)}]);
        await session.end(seenIn(page));
    },
    async 'dashboard one-broker'(session, currency) {
        const {benchmark, everyPeriod} = variations(session, currency);
        const page = await dashboardOf(session, benchmark, currency);
        await everyPeriod([{requests: ofPortfolio(asked(page), currency), groups: session.brokerIds.map((id) => [id])}]);
        await session.end([]);
    },
    async 'dashboard broker-pairs'(session, currency) {
        const {benchmark, everyPeriod} = variations(session, currency);
        const page = await dashboardOf(session, benchmark, currency);
        await everyPeriod([{requests: ofPortfolio(asked(page), currency), groups: session.groups.filter(({length}) => length === 2)}]);
        await session.end([]);
    },
    'dashboard indexes': dashboardIndexes('marked'),
    'dashboard other-indexes': dashboardIndexes('others'),
    'dashboard first-day': firstDayOf('dashboard', (one, _session, benchmark) => visitDashboard(one, benchmark)),
    async 'brokers pages'(session, currency) {
        const {brokerIds} = session;
        const {benchmark, asAsked, everyPeriod} = variations(session, currency);
        const page = await session.visit('broker page', {}, (one) => visitBroker(one, brokerIds[0], benchmark));
        // What a page asks of its broker alone (its data, its files) has no currency: the home one's part opens every page.
        const others: DemoVisit[] = [];
        if (currency === HOME) for (const id of brokerIds.slice(1)) others.push(await session.visit(`page of broker ${id}`, {}, (one) => visitBroker(one, id, benchmark)));
        await asAsked(asked(page, ...others));
        await everyPeriod([{requests: ofPortfolio(asked(page), currency), from: [brokerIds[0]], groups: brokerIds.map((id) => [id])}]);
        await session.end(seenIn(page, ...others));
    },
    'brokers indexes': brokerIndexes('marked'),
    'brokers other-indexes': brokerIndexes('others'),
    'lists pages': pagesOf('lists', visitLists),
    async 'lists settings'(session, currency) {
        const {recorder} = session;
        const pages = await session.visit('settings', {}, visitSettings);
        await variations(session, currency).asAsked(asked(pages));
        for (const language of SUPPORTED_LANGUAGES) for (const list of ['currencies', 'countries']) recorder.add(get(`/api/v1/utilities/${list}?language=${language}`));
        await recorder.flush();
        await session.end(seenIn(pages));
    },
    'lists first-day': firstDayOf('lists', visitLists),
    'assets pages': pagesOf('assets', everyAsset),
    'assets laboratory': pagesOf('laboratory', (one, _session, benchmark) => visitLab(one, benchmark), true),
    async 'assets other-indexes'(session, currency) {
        const {benchmark} = variations(session, currency);
        const page = await session.visit('laboratory', {}, (one) => visitLab(one, benchmark));
        await everyIndex(session, currency, benchmark, page, 'others', {from: session.brokerIds, groups: [session.brokerIds]});
    },
    'assets indicators': (session) =>
        everyIndicator(
            session,
            '/api/v1/assets/prices/signals',
            WINDOW_DAYS.map((window_days) => ({instance_id: 'x', signal_code: 'ASSET_CALENDAR_ROLLING_RETURN', params: {window_days}})),
            (start, signals) => session.assets.map(({id}) => post('/api/v1/assets/prices/query', [{asset_id: id, date_range: {start, end: session.today}, include_price: true, include_events: true, signals}])),
        ),
    'assets first-day': firstDayOf('assets', everyAsset),
    'rates pages': pagesOf('rates', async (one, {pairs}) => {
        for (const slug of bothWays(pairs)) await visitPair(one, slug.join('-'));
    }),
    'rates indicators': (session) => everyIndicator(session, '/api/v1/fx/currencies/signals', [], (start, signals) => bothWays(session.pairs).map(([code, to]) => post(RATES, [{from_amount: {code, amount: '1'}, to, date_range: {start, end: session.today}, signals}]))),
};

/** Each pair of currencies, and its opposite. */
const bothWays = (pairs: string[]) => pairs.flatMap((pair) => [pair.split('/'), pair.split('/').reverse()]);

type Part = {name: string; kind: string; currency: string | null; tool?: string};
const record = ({name, kind, currency}: Part) =>
    test(name, async ({browser, baseURL}, info) => {
        test.skip(!MODE || info.project.name !== 'desktop', 'only the recording of the demo runs this (dev.py mkdocs demo)');
        test.setTimeout(45 * 60_000);
        const session = await begin(browser, baseURL, {name, currency});
        try {
            await RECORD[kind](session, currency ?? HOME);
        } catch (error) {
            if (!existsSync(reportOf(name))) writeReport(name, {problems: [...session.problems, String(error).split('\n')[0]], failures: [...session.recorder.failures]});
            throw error;
        }
    });

test.describe(() => {
    // The app runs one calculation at a time for each user, and both plans are of «Demo»: side by side, one is refused.
    test.describe.configure({mode: 'default'});
    PARTS.filter(({tool}: Part) => tool).forEach(record);
});
PARTS.filter(({tool}: Part) => !tool).forEach(record);
