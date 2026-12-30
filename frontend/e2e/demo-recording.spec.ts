/**
 * The recording of the public demo (`./dev.py mkdocs demo`): not a test of the app, but its answers, kept.
 *
 * One test records one part (`scripts/demo/parts.mjs`) in a folder of its own, whatever happens to the others: «Demo» opens
 * the part's pages, and what they asked is asked again for every ready period, group of brokers and index. Nothing is
 * computed, and nothing but the administration is written by hand (`scripts/demo/adminAnswers.mjs`): a question that no page
 * asked is not in the demo, and an answer that is not fit for a public site stops the part (`scripts/demo/recording.mjs`).
 *
 * `LF_DEMO_RECORDING`: `all` the parts chosen, or `missing` for the ones not recorded yet from this database. Without it
 * nothing runs.
 */
import {existsSync, mkdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {computeStartDate} from '$lib/components/ui/date/datePresets';
import {ALLOCATION, type DemoFrame, type DemoRequest, type Json} from '$lib/features/demo/demoKey';
import {api as client} from '$lib/api/generated';
import {PRICES, RATES} from '$lib/features/demo/demoBatch';
import {isComparisonCut, isYearlyCut, LOTS, PLANNER_SOURCE, yearlyAlone} from '$lib/features/demo/demoParts';
import {ELIGIBILITY, RISK, ROLLING_RETURN, ROLLING_WINDOWS} from '$lib/features/demo/demoNearest';
import {POSITIONS, REPORT, wholeReportBody} from '$lib/features/demo/demoQuestion';
import {todayIso} from '$lib/utils/dateOnly';
import {ASKED_AS_ADMIN, writtenAnswers} from '../scripts/demo/adminAnswers.mjs';
import {hiddenAssets} from '../scripts/demo/assets.mjs';
import {requestProblem, schemaProblems} from '../scripts/demo/checks.mjs';
import {checkPlans, firstProven, toolFingerprints} from '../scripts/demo/plans.mjs';
import {isBetweenShown} from '../scripts/demo/pairs.mjs';
import {CATEGORIES, CURRENCIES, groupsIn, HOME, partFolder, PARTS, PERIODS as READY} from '../scripts/demo/parts.mjs';
import {SIMULATED_SOURCE} from '../scripts/demo/showcase.mjs';
import {apiFingerprint, isRecorded, openSection} from '../scripts/demo/recording.mjs';
import {PENDING_START, periodQuestions, vary} from '../scripts/demo/vary.mjs';
import {asksWeights, weightQuestions} from '../scripts/demo/weights.mjs';
import {pressAsking} from './fixtures/demoClicks';
import {PLACES, placeName} from './fixtures/demoPlaces';
import {asksWindow, convertAsset, isConverted, visitAsset, visitBroker, visitDashboard, visitLab, visitLists, visitLots, visitPair, visitSettings} from './fixtures/demoPages';
import {calculateExample, COMPUTE, openHeldAssets, PLAN_BROKER, PLAN_DRAFTS, readySets, type PlanDraft} from './fixtures/demoPlans';
import {plannerToolCode} from './fixtures/plannerSeed';
import {DemoRecorder, DemoVisit, openAs, type DemoAdministration, type Seen} from './fixtures/demoRecorder';
import {expect, test, type Browser} from './fixtures/playwright';
import {SUPPORTED_LANGUAGES, TEST_ADMIN, TEST_DEMO} from './fixtures/test-users';

const MODE = process.env.LF_DEMO_RECORDING;
const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(FRONTEND, 'demo-recording');
const PERIODS: Array<Parameters<typeof computeStartDate>[0]> = [...READY];
/** The rolling return over each window one press shows: another one is never given in its place. */
const ROLLING_RETURNS: Json[] = ROLLING_WINDOWS.map((window_days) => ({instance_id: 'x', signal_code: ROLLING_RETURN, params: {window_days}}));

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
async function begin(browser: Browser, baseURL: string | undefined, {name, kind, currency}: {name: string; kind: string; currency: string | null}) {
    const started = Date.now();
    const seconds = () => Math.round((Date.now() - started) / 1000);
    const say = (text: string) => console.log(`[demo · ${name} · ${seconds()} s] ${text}`);
    const look = {baseURL, viewport: {width: 1600, height: 1000}, reducedMotion: 'reduce'} as const;

    const context = await browser.newContext(look);
    const api = context.request;
    // Every page of the visitor, who is shown as an administrator, asks something of the administration.
    const office = await browser.newContext(look);
    for (const [who, {username, password}] of [
        [context, TEST_DEMO],
        [office, TEST_ADMIN],
    ] as const) {
        const signedIn = await who.request.post('/api/v1/auth/login', {data: {username, password}});
        expect(signedIn.ok(), `${username} signs in`).toBe(true);
    }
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
    const everyone = await read<Asset[]>('/api/v1/assets/query');
    const moved = (await read<Array<{asset_id: number | null}>>('/api/v1/transactions')).map(({asset_id}) => asset_id);
    const info = await read<{app_version: string}>('/api/v1/system/info');
    const {app_version: version} = info;
    const administration: DemoAdministration = {api: office.request, written: writtenAnswers({recordedOn: today, visitorId: user.id, versions: info})};
    const routes = (await read<{items: Array<{base: string; quote: string}>}>('/api/v1/fx/providers/routes')).items;
    const pairs = [...new Set(routes.map(({base, quote}) => `${base}/${quote}`))];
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
    // The pages of assets and pairs begin it where their own line does: earlier than any broker.
    const priced = await api.post(PRICES, {data: everyone.map(({id}) => ({asset_id: id, date_range: {start: 'min', end: today}, include_price: true}))});
    const rated = await api.post(RATES, {data: pairs.map((pair) => ({from_amount: {code: pair.split('/')[0], amount: '1'}, to: pair.split('/')[1], date_range: {start: 'min', end: today}}))});
    expect([priced.ok(), rated.ok()], 'the lines of the assets and of the pairs').toEqual([true, true]);
    const {items} = (await priced.json()) as {items: Array<{asset_id: number; prices: Array<{date: string}>}>};
    const {results} = (await rated.json()) as {results: Array<{conversion_date: string; request_index: number}>};
    const ofPairs = results.filter(({request_index}, index) => results[index - 1]?.request_index !== request_index).map(({conversion_date}) => conversion_date);
    const lineDays = [...new Set([...items.flatMap(({prices}) => prices[0]?.date ?? []), ...ofPairs])];
    const hidden = hiddenAssets(everyone, {priced: items.filter(({prices}) => prices.length > 0).map(({asset_id}) => asset_id), moved});
    const assets = everyone.filter(({id}) => !hidden.has(id));
    const benchmarks = [...assets].sort((a, b) => Number(b.is_benchmark ?? false) - Number(a.is_benchmark ?? false)).map(({id}) => id);
    const marked = assets.filter((asset) => asset.is_benchmark).map(({id}) => id);
    const positions = reports[0].positions_contribution.positions.flatMap(({asset_id, broker_id}) => (broker_id === null ? [] : [{asset_id, broker_id}]));
    const held = [...new Set(positions.map(({asset_id}) => asset_id))];
    const frame: DemoFrame = {recordedOn: today, periods: PERIODS.map((preset) => ({name: preset, start: starts[preset], ...(preset === 'MAX' ? {firstDay: firstDays[0]} : {})}))};

    const recorder = new DemoRecorder(api, frame, {brokers: brokerIds, pairs, benchmarks, positions}, problem, hidden, administration);
    recorder.section = openSection(folder, {...identity, periods: frame.periods.map((one) => ({...one})), version, whole: (ask: DemoRequest) => recorder.whole(ask)});
    say(`${assets.length} assets (${hidden.size} without prices left out), ${pairs.length} pairs, brokers from ${firstDays.join(', ')}, lines from ${lineDays.join(', ')}`);

    const problems: string[] = [];
    /** One visit of the pages, in a browser of its own: the only source of the questions. */
    const questions: DemoRequest[] = [];
    const visit = async (title: string, choice: {start?: string; brokers?: number[]}, steps: (visit: DemoVisit) => Promise<void>) => {
        const own = await browser.newContext({...look, storageState: await context.storageState()});
        await openAs(own, {userId: user.id, start: choice.start ?? starts['3M'], end: today, brokers: choice.brokers});
        const one = new DemoVisit(await own.newPage(), hidden, administration);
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
        // The pages are opened in the home currency, and its parts have compared them already; «Converted into» opens them in the part's.
        const differences = currency === null || currency === HOME || kind === 'assets converted' ? await recorder.compare(seen) : [];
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
        // Asked directly, past what the demo shows: an administrator would have been given the brokers and the files of the others.
        const {user: visitor} = await read<{user: {is_superuser: boolean}}>('/api/v1/auth/me');
        expect(visitor.is_superuser, '«Demo» is a normal user in the database').toBe(false);
        recorder.section.close();
        await context.close();
        await office.close();
    };
    const [category, part] = kind.split(' ');
    const sizes = CATEGORIES[category][part].groups ?? [brokerIds.length];
    return {kind, read, administration, problem, brokers, brokerIds, assets, held, pairs, benchmarks, marked, today, groups: groups.filter(({length}) => sizes.includes(length)), starts, firstDays, lineDays, recorder, problems, visit, say, end};
}
type Session = Awaited<ReturnType<typeof begin>>;

const asked = (...visits: DemoVisit[]) => visits.flatMap(({seen}) => seen.map(({request}) => request));
const seenIn = (...visits: DemoVisit[]) => visits.flatMap(({seen}) => seen);
/** What depends on the brokers chosen. */
const VALUED = new Set([REPORT, POSITIONS, ALLOCATION, RISK]);
/** The lots are valued in their asset's currency, whatever the one of the page. The indexes to choose from follow the period, not the brokers. */
const ofPortfolio = (requests: DemoRequest[], currency: string) => requests.filter(({url}) => VALUED.has(url) || url === ELIGIBILITY || (url === LOTS && currency === HOME));

/** What the parts of the pages have in common: what was asked, then the same for every ready period the part has. */
function variations({kind, marked, brokerIds, starts, firstDays, lineDays, recorder, say, problem}: Session, currency: string) {
    const [benchmark] = marked;
    if (benchmark === undefined) throw new Error('No asset is a benchmark: check backend/test_scripts/test_db/populate_mock_data.py');
    const everythingStarts = ['min', ...new Set([...firstDays, ...(kind.startsWith('dashboard ') ? [] : lineDays), PENDING_START])];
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
                const whole = choices.map(({requests, from = brokerIds, groups = [from], indexes = [benchmark]}) => ({requests, from, groups: groupsIn(kind, preset, groups), indexes}));
                const period = {starts: preset === 'MAX' ? everythingStarts : [starts[preset]], from: {currency: HOME, start: starts['3M'], benchmark}, currency, problem};
                for (const request of periodQuestions(whole, period)) {
                    recorder.add(request);
                    const fitted = await recorder.fitted(request);
                    if (fitted) recorder.add(fitted);
                }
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
    async ({brokers, brokerIds, assets, recorder, visit, say, end}: Session) => {
        const draft = PLAN_DRAFTS.find(({tool}) => tool === code);
        const broker = brokers.find(({name}) => name === PLAN_BROKER);
        if (!draft || !broker) throw new Error(`No draft for ${code}, or «Demo» has no broker ${PLAN_BROKER}: check backend/test_scripts/test_db/demo_year.py`);
        const ids = {broker: broker.id, assets: new Map(assets.map(({id, display_name}) => [display_name, id]))};
        const contract = toolFingerprints(readFileSync(path.join(FRONTEND, 'src/lib/api/tool-contracts.openapi.json'), 'utf8'))[code];
        // The page calculates, and so does the recorder, and the two may end apart: the plan that is judged is the one that is recorded.
        const {made}: {made: {page: DemoVisit; preview: DemoRequest; keep: () => void}} = await firstProven({
            tool: code,
            fingerprint: contract,
            drafts: [draft.targets, ...(draft.spareTargets ?? [])],
            say,
            calculate: async (targets: PlanDraft['targets']) => {
                let example: DemoRequest[] = [];
                const page = await visit(draft.component, {}, async (one) => {
                    await one.go('tools', '/tools', /^tool-card-/);
                    example = await calculateExample(one, {...draft, targets}, ids);
                });
                if (example.length === 0) throw new Error(`${code}: the page did not reach its plan`);
                const [plan, preview] = example;
                const {answer, keep} = await recorder.askFirst(plan);
                return {answer, made: {page, preview, keep}};
            },
        });
        const {page, preview} = made;
        made.keep();
        // Apart from the example: whatever happens here, its plan is there to be judged.
        let sets: number[][] = [];
        await visit('ready sets', {}, async (one) => {
            await one.go(draft.component, `/tools/${await plannerToolCode(one.page, draft.component)}`, draft.prefix);
            sets = await readySets(await openHeldAssets(one, draft, broker.id), draft, {broker: broker.id, brokers: brokerIds});
        });
        recorder.add(preview);
        const seen = page.seen.filter(({request}) => !request.url.startsWith(COMPUTE));
        for (const {request} of seen) {
            recorder.add(request);
            if (request.url !== PLANNER_SOURCE) continue;
            // The draft may be valued in another currency.
            for (const currency of CURRENCIES) recorder.add(vary(request, {brokers: brokerIds, currency: HOME, start: ''}, {currency}));
            // The weights of today: of the example's assets and of those a visitor finds ready ticked, in any of the brokers.
            const {asset_ids} = request.body as {asset_ids: number[]};
            if (asksWeights(request.body)) for (const one of weightQuestions(request, {sets: [asset_ids, ...sets], groups: groupsOf(brokerIds), currencies: CURRENCIES})) recorder.add(one);
        }
        await recorder.flush();
        checkPlans(recorder.section.recorded(), {[code]: contract});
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
    const requests = asked(page).filter(({body}) => JSON.stringify(body)?.includes(`"comparison_asset_id":${benchmark}`) && !isComparisonCut(body as Json) && !(which === 'others' && asksWindow(body)));
    const bars = which === 'others' ? [] : asked(page).flatMap((request) => (request.url === RISK && isYearlyCut(request.body as Json) ? [{...request, body: yearlyAlone(request.body as Json)}] : []));
    if (which === 'marked' && bars.length === 0) throw new Error('The page asked no bars by year: the indexes alone would be missing');
    await variations(session, currency).everyPeriod([
        {requests, ...choice, indexes: which === 'marked' ? session.marked.filter((id) => id !== benchmark) : session.benchmarks.filter((id) => !session.marked.includes(id))},
        {requests: bars, ...choice},
    ]);
    await session.end([]);
}

/** The Dashboard with only some of the brokers chosen: the groups are the part's own. */
async function dashboardGroups(session: Session, currency: string) {
    const {benchmark, everyPeriod} = variations(session, currency);
    const page = await dashboardOf(session, benchmark, currency);
    await everyPeriod([{requests: ofPortfolio(asked(page), currency), groups: session.groups}]);
    await session.end([]);
}

/** Each indicator alone, and the rolling return over each ready window, in every period: «everything» also from the Dashboard's first day, which goes with the visitor, and from the line's own. */
async function everyIndicator({read, starts, firstDays, lineDays, recorder, say}: Session, catalogue: string, ask: (start: string, signals: Json[]) => DemoRequest[]) {
    const signals: Json[] = (await read<{items: Signal[]}>(catalogue)).items.map(({signal_code, default_params}) => ({instance_id: signal_code, signal_code, params: default_params ?? {}}));
    for (const preset of PERIODS) {
        const from = preset === 'MAX' ? new Set([starts[preset], firstDays[0], ...lineDays]) : [starts[preset]];
        for (const start of from) for (const request of ask(start, [...signals, ...ROLLING_RETURNS])) recorder.add(request);
        await recorder.flush();
        say(`${preset}: ${JSON.stringify(recorder.counts)}`);
    }
}

/** The indicators of some assets, in their own currency or turned into another one. */
const assetIndicators = (session: Session, assets: Asset[], target_currency?: string) =>
    everyIndicator(session, '/api/v1/assets/prices/signals', (start, signals) => assets.map(({id}) => post(PRICES, [{asset_id: id, ...(target_currency ? {target_currency} : {}), date_range: {start, end: session.today}, include_price: true, include_events: true, signals}])));

const everyAsset = async (one: DemoVisit, {assets}: Session) => {
    for (const {id} of assets) await visitAsset(one, id);
};

const EXPORT_STATUS = '/api/v1/my-data/export/status';

/**
 * What one press asks on the pages of a category as they open (`demoPlaces.ts`). Their days are the opening ones: every choice
 * besides is a second press. What is valued, the allocation alone, is asked in each currency.
 */
const onePress = (category: string) => async (session: Session, currency: string) => {
    const {assets, brokerIds, marked, problems, recorder} = session;
    const met = new Set<string>();
    const places = PLACES[category].filter(({asks, valued}) => asks && (currency === HOME || valued));
    const pages = await session.visit('one press', {}, async (one) => {
        for (const place of places) {
            const ids = place.route === '/brokers/[id]' ? brokerIds : place.route === '/assets/[id]' ? assets.map(({id}) => id) : [undefined];
            for (const id of ids) for (const name of await pressAsking(one, place, id)) met.add(`${placeName(place)} ${name}`);
        }
    });
    for (const place of places) if (![...met].some((name) => name.startsWith(`${placeName(place)} `))) problems.push(`${placeName(place)}: none of the controls that ask is there`);
    const requests = asked(pages);
    // Read without a press: that one goes on to the file, and for five minutes there would be no other.
    if (category === 'lists') recorder.add(get(EXPORT_STATUS));
    // The site's assets are all priced by «Simulated», which has no settings: an asset's form asks them of that name.
    if (category === 'assets') recorder.add(get(`/api/v1/settings/plugins?family=asset&plugin_code=${SIMULATED_SOURCE}`));
    if (currency === HOME) for (const request of requests) recorder.add(request);
    else for (const request of requests) if (request.url === ALLOCATION) recorder.add(vary(request, {brokers: brokerIds, currency: HOME, start: '', benchmark: marked[0]}, {currency}));
    await recorder.flush();
    await session.end(seenIn(pages));
};

/** How each part of `parts.mjs` is recorded: `currency` is the one of the part, the home one where it has none. */
const RECORD: Record<string, (session: Session, currency: string) => Promise<void>> = {
    'tools pac': planOf('pac_allocator'),
    'tools rebalancer': planOf('portfolio_rebalancer'),
    async 'dashboard all-brokers'(session, currency) {
        const {benchmark, asAsked, everyPeriod} = variations(session, currency);
        const page = await dashboardOf(session, benchmark, currency);
        await asAsked(asked(page));
        await everyPeriod([{requests: ofPortfolio(asked(page), currency), groups: session.groups}]);
        await session.end(seenIn(page));
    },
    'dashboard one-broker': dashboardGroups,
    'dashboard broker-pairs': dashboardGroups,
    async 'dashboard indexes'(session, currency) {
        const {benchmark} = variations(session, currency);
        const page = await session.visit('dashboard', {}, (one) => visitDashboard(one, benchmark));
        await everyIndex(session, currency, benchmark, page, 'marked', {from: session.brokerIds, groups: session.groups});
    },
    'dashboard one-press': onePress('dashboard'),
    'dashboard first-day': firstDayOf('dashboard', (one, _session, benchmark) => visitDashboard(one, benchmark)),
    /** The numbers of each broker's page are the Dashboard's on that broker, which are recorded for every choice: these prove it. */
    async 'brokers pages'(session, currency) {
        const {benchmark, asAsked} = variations(session, currency);
        const pages: DemoVisit[] = [];
        for (const id of session.brokerIds) pages.push(await session.visit(`page of broker ${id}`, {}, (one) => visitBroker(one, id, benchmark)));
        await asAsked(asked(...pages));
        await session.end(seenIn(...pages));
    },
    'brokers one-press': onePress('brokers'),
    'lists pages': pagesOf('lists', visitLists),
    async 'lists settings'(session, currency) {
        const {recorder, administration} = session;
        const pages = await session.visit('settings', {}, visitSettings);
        await variations(session, currency).asAsked(asked(pages));
        for (const language of SUPPORTED_LANGUAGES) for (const list of ['currencies', 'countries']) recorder.add(get(`/api/v1/utilities/${list}?language=${language}`));
        // One press away in the administration's tabs: a person's deletion, the runs, the search of people.
        for (const url of [...Object.keys(administration.written), ...ASKED_AS_ADMIN]) recorder.add(get(url));
        await recorder.flush();
        await session.end(seenIn(pages));
    },
    'lists one-press': onePress('lists'),
    'lists first-day': firstDayOf('lists', visitLists),
    'assets pages': pagesOf('assets', everyAsset),
    'assets laboratory': pagesOf('laboratory', (one, _session, benchmark) => visitLab(one, benchmark), true),
    async 'assets other-indexes'(session, currency) {
        const {benchmark} = variations(session, currency);
        const page = await session.visit('laboratory', {}, (one) => visitLab(one, benchmark));
        await everyIndex(session, currency, benchmark, page, 'others', {from: session.brokerIds, groups: [session.brokerIds]});
    },
    async 'assets indicators'(session) {
        await assetIndicators(session, session.assets);
        await session.end([]);
    },
    async 'assets converted'(session, currency) {
        const {assets, recorder, today, visit} = session;
        const others = assets.filter((asset) => asset.currency !== currency);
        const pages = await visit(`assets in ${currency}`, {}, async (one) => {
            for (const {id} of others) await convertAsset(one, id, currency);
        });
        const seen = pages.seen.filter(({step}) => isConverted(step));
        const requests = seen.map(({request}) => request);
        // As the pages asked, in the dollar too: here they are open in the currency of the part.
        for (const request of requests) recorder.add(request);
        await recorder.flush();
        await variations(session, currency).everyPeriod([{requests}]);
        // A comparison names the currency of the page even for an asset that has it already.
        for (const {id} of assets) recorder.add(post(PRICES, [{asset_id: id, target_currency: currency, date_range: {start: 'min', end: today}, include_price: true, include_events: true}]));
        await assetIndicators(session, others, currency);
        await session.end(seen);
    },
    'assets one-press': onePress('assets'),
    'assets first-day': firstDayOf('assets', everyAsset),
    'rates pages': pagesOf('rates', async (one, {pairs}) => {
        for (const slug of bothWays(pairs)) await visitPair(one, slug.join('-'));
    }),
    async 'rates indicators'(session) {
        const shown = session.pairs.filter((pair) => {
            const [base, quote] = pair.split('/');
            return isBetweenShown({base, quote});
        });
        if (shown.length === 0) throw new Error(`No pair between ${CURRENCIES.join(' and ')}: the demo would show no rate`);
        await everyIndicator(session, '/api/v1/fx/currencies/signals', (start, signals) => bothWays(shown).map(([code, to]) => post(RATES, [{from_amount: {code, amount: '1'}, to, date_range: {start, end: session.today}, signals}])));
        await session.end([]);
    },
};

/** Each pair of currencies, and its opposite. */
const bothWays = (pairs: string[]) => pairs.flatMap((pair) => [pair.split('/'), pair.split('/').reverse()]);

/** Three times the longest part on the CI server, 20 minutes (26/12/2026). */
const LIMIT_MINUTES = 60;
const RAN_OUT = `it ran out of its ${LIMIT_MINUTES} minutes`;
/** Whether the try before this one ran out of its time: another one starts from nothing and would take as long. */
const ranOut = (name: string) => existsSync(reportOf(name)) && (JSON.parse(readFileSync(reportOf(name), 'utf8')) as {problems?: string[]}).problems?.[0] === RAN_OUT;
test.afterEach(({browserName: _browser}, info) => {
    if (info.status === 'timedOut') writeReport(info.title, {problems: [RAN_OUT]});
});

type Part = {name: string; kind: string; currency: string | null; tool?: string};
const record = ({name, kind, currency}: Part) =>
    test(name, async ({browser, baseURL}, info) => {
        test.skip(!MODE || info.project.name !== 'desktop', 'only the recording of the demo runs this (dev.py mkdocs demo)');
        test.setTimeout(LIMIT_MINUTES * 60_000);
        if (info.retry > 0 && ranOut(name)) throw new Error(`${name}: ${RAN_OUT}, and is not tried again`);
        const session = await begin(browser, baseURL, {name, kind, currency});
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
