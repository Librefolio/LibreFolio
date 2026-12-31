/**
 * The static demo, visited as anyone would: no backend, no network, on the day of the recording and months later
 * (`playwright.demo.config.ts`). A page that asks for something the recording lacks fails here, not in front of a visitor.
 */
import {expect, type BrowserContext, type Locator, type Page, type Request} from '@playwright/test';
import {CALENDAR_RETURN_PRESETS} from '$lib/components/charts/calendarReturnWindow';
import {ROLLING_RETURN, ROLLING_WINDOWS} from '$lib/features/demo/demoNearest';
import {DEMO_NOTICE_EVENT, type DemoNotice} from '$lib/features/demo/demoNotice';
import {refusalText} from '$lib/features/demo/demoWords';
import {DEMO_PREFIX} from '../scripts/demo/build.mjs';
import {CURRENCIES, PERIODS, PORTFOLIO_PERIODS, recordedCurrencies} from '../scripts/demo/parts.mjs';
import {pressEverything} from './fixtures/demoClicks';
import {ADMIN_TABS, convertAsset, type Walk} from './fixtures/demoPages';
import {placeName, PLACES, REFUSED, toldAfter, type Place} from './fixtures/demoPlaces';
import {addHeldAssets, fillExample, openHeldAssets, openWeights, PLAN_BROKER, PLAN_DRAFTS, readySets, type PlanDraft} from './fixtures/demoPlans';
import {isOnSite, lostLinks, readRecordingNotes, test} from './fixtures/demoSite';
import {showRiskQuestion} from './fixtures/riskQuestion';

/** A visitor's calendar, in days after the recording: the demo's own clock must bring it back. */
const DAYS_LATER = [0, 40, 200];
const PAGES: Array<[path: string, ready: string]> = [
    ['/dashboard', 'dashboard-page'],
    ['/dashboard?tab=posizioni', 'dashboard-page'],
    ['/dashboard?tab=allocazione', 'dashboard-page'],
    ['/dashboard?tab=rischio', 'risk-levels-panel'],
    ['/brokers', 'brokers-page'],
    ['/transactions', 'transactions-page'],
    ['/assets', 'assets-page'],
    ['/assets?tab=correlation', 'assets-page'],
    ['/fx', 'fx-page'],
    ['/tools', 'tools-catalog-cards'],
    ['/files', 'files-page'],
    ['/files?tab=backup', 'files-backup-panel'],
    ['/settings/profile', 'settings-page'],
    ...ADMIN_TABS,
];

/** A pair of currencies with no rate at all: the app's own backend refuses it in the same words, and the page says so. */
const NO_RATE = '[API] 404 POST /api/v1/fx/currencies/convert {}';
/** An indicator tried in the chart settings: left out by choice, and the console says so at the level of the recorded instance. */
const NO_PREVIEW = '[API] 404 POST /api/v1/signals/preview ';
/** The weights of today of a set of assets that is not a ready one: left out by choice. A ready one is a hole, and the log says `unknown`. */
const PLANNER_SOURCE = '/api/v1/portfolio/allocation-source';
const NO_WEIGHTS = `[API] 404 POST ${PLANNER_SOURCE} `;

interface LogLine {
    outcome: string;
    method: string;
    url: string;
    notices?: Array<{kind: string; start?: string}>;
}
type DemoPage = {__lfDemo: {log: LogLine[]; clockLagDays: number}; __LF_DEMO_MANIFEST__: {recordedOn: string; periods: Array<{name: string; start: string; firstDay?: string}>; currencies?: string[]; answers: Record<string, string>}};

test.skip(!process.env.LF_DEMO_ORIGIN, 'needs the demo made: playwright.demo.config.ts');

/** What each page is reading now, and how many reads it began: `still` waits for the end of them all. */
const READS = new WeakMap<Page, {open: Set<Request>; begun: number}>();

/** The demo open on a day, cut off from everything that is not its own site. What went wrong comes back in the list. */
async function visit(page: Page, daysLater: number): Promise<string[]> {
    const wrong: string[] = [];
    const {recordedOn} = await readRecordingNotes(page);
    const today = new Date(`${recordedOn}T10:00:00`);
    today.setDate(today.getDate() + daysLater);
    await page.clock.install({time: today});
    const origin = process.env.LF_DEMO_ORIGIN!;
    await page.route(
        (url) => url.origin !== origin && url.protocol.startsWith('http'),
        (route) => {
            wrong.push(`outside: ${route.request().url()}`);
            return route.abort();
        },
    );
    // A question is not a file: between the two, and between one file and the next, a slow computer has nothing open.
    await page.addInitScript(() => {
        const asking = {now: [] as string[], begun: 0};
        let ask = globalThis.fetch;
        Object.defineProperty(globalThis, '__asking', {value: asking});
        Object.defineProperty(globalThis, 'fetch', {
            configurable: true,
            get: () => ask,
            set: (next: typeof fetch) => {
                ask = async (...question) => {
                    const what = question[0] instanceof Request ? question[0].url : String(question[0]);
                    asking.now.push(what);
                    asking.begun += 1;
                    try {
                        return await next(...question);
                    } finally {
                        asking.now.splice(asking.now.indexOf(what), 1);
                    }
                };
            },
        });
    });
    const reads = {open: new Set<Request>(), begun: 0};
    READS.set(page, reads);
    page.on('request', (request) => {
        reads.open.add(request);
        reads.begun += 1;
    });
    for (const end of ['requestfinished', 'requestfailed'] as const) page.on(end as 'requestfinished', (request) => reads.open.delete(request));
    page.on('request', (request) => {
        const {origin: from, pathname} = new URL(request.url());
        if (pathname.startsWith('/api/')) wrong.push(`backend: ${request.method()} ${request.url()}`);
        // The guide answers there, so the page would find something: not what it asked for.
        else if (from === origin && !pathname.startsWith(`${DEMO_PREFIX}/`)) wrong.push(`outside the demo's folder: ${request.url()}`);
    });
    // A page the app opens without loading it counts too: read again, or sent to somebody, its address must have its file.
    page.on('framenavigated', (frame) => {
        const {pathname, protocol} = new URL(frame.url());
        if (frame === page.mainFrame() && protocol.startsWith('http') && !isOnSite(pathname)) wrong.push(`no file for the page ${pathname}`);
    });
    page.on('response', (answer) => {
        if (answer.status() >= 400 && answer.url().startsWith(origin)) wrong.push(`${answer.status()}: ${answer.url()}`);
    });
    page.on('pageerror', (error) => wrong.push(`error: ${String(error).split('\n')[0]}`));
    page.on('console', (line) => {
        if (line.type() === 'error' && line.text().startsWith('[API]') && line.text() !== NO_RATE && ![NO_PREVIEW, NO_WEIGHTS, ...Object.keys(REFUSED).map((url) => `[API] 403 POST ${url}`)].some((start) => line.text().startsWith(start))) wrong.push(`console: ${line.text().slice(0, 300)}`);
    });
    return wrong;
}

const logOf = (page: Page) => page.evaluate(() => (globalThis as unknown as DemoPage).__lfDemo.log.map(({outcome, method, url}) => ({outcome, method, url})));
/** The longest a page waits before it asks, after a choice: the reader may still be typing. */
const PAUSE = 1_000;
const still = async (page: Page) => {
    // What a page left behind was still reading is cut off, and the app calls it a network error: a visitor's click does the same.
    await page.waitForLoadState('networkidle');
    // That holds once for each page opened. After a press the rest is seen here: nothing busy, no question open, nothing being read, and nothing asked since the look before.
    const reads = READS.get(page);
    let before = -1;
    const whatGoesOn = async () => {
        const {busy, asking} = await page.evaluate(() => ({
            busy: [...document.querySelectorAll<HTMLElement>('#app-splash, [data-busy="true"]')].map((one) => `busy: ${one.dataset.testid ?? one.id}`),
            asking: (globalThis as unknown as {__asking?: {now: string[]; begun: number}}).__asking ?? {now: [], begun: 0},
        }));
        const last = before;
        before = (reads?.begun ?? 0) + asking.begun;
        return [...busy, ...asking.now.map((url) => `asked: ${url}`), ...[...(reads?.open ?? [])].map((file) => `being read: ${file.url()}`), ...(before === last ? [] : ['something new was asked'])];
    };
    const comesToRest = () => expect.poll(whatGoesOn, {message: 'the page comes to rest', timeout: 60_000, intervals: [50]}).toEqual([]);
    await comesToRest();
    // At rest, or in one of its pauses: only the page's own clock tells them apart.
    await page.clock.runFor(PAUSE);
    await comesToRest();
};
/** At rest means that nothing more is asked, whatever time passes: a page that reloads itself never stops. */
const askedAtRest = async (page: Page) => {
    // A question is in the log once it is answered: on a slow computer the last ones are still on their way when nothing is busy.
    let before = -1;
    const isLast = async () => before === (before = (await logOf(page)).length);
    await expect.poll(isLast, {message: 'the last question is answered', timeout: 60_000, intervals: [1_000]}).toBe(true);
    await page.clock.runFor(5_000);
    await still(page);
    return (await logOf(page))
        .slice(before)
        .filter(({outcome}) => outcome !== 'quiet')
        .map(({method, url}) => `${method} ${url}`);
};
/**
 * The app's own messages that something failed, by the names it gives them: a banner, a box in a card, a toast. A rolling
 * return is a failure only when nobody could calculate it: a window longer than the history is a fair answer. The tracking
 * error is a measure.
 */
const FAILURES = [
    ...['-error', '-failed', '-error-banner', '-error-state'].map((end) => `[data-testid$="${end}"]:not([data-testid$="-tracking-error"])`),
    ...['error-page', 'tool-host-unavailable', 'tool-interface-unavailable'].map((name) => `[data-testid="${name}"]`),
    ...['failed', 'missing'].map((status) => `[data-testid$="-calendar-primary-problem"][data-problem-status="${status}"]`),
    '[data-testid$="-card-calendar-problem"][data-state="error"]',
].join(', ');
const failures = (page: Page, allowed = '') => page.evaluate(({names, allowed}) => [...document.querySelectorAll<HTMLElement>(names)].filter((one) => one.checkVisibility() && (allowed === '' || !one.matches(allowed))).map((one) => `the page shows ${one.dataset.testid}`), {names: FAILURES, allowed});
/** The risk's own words for a period too short for a figure, as the bad month of a week: a failure over any longer one. */
const TOO_SHORT = '[data-code="insufficient_history"]';
const SHORT_DAYS = 31;
/** What the recording lacks and what the page says of it, from line `from` of the log on. */
const missing = async (page: Page, from = 0) => [
    ...(await logOf(page))
        .slice(from)
        .filter(({outcome}) => outcome === 'unknown')
        .map(({method, url}) => `not recorded: ${method} ${url}`),
    ...(await failures(page)),
    ...(await lostLinks(page)),
];

/** An administrator is told what is not in order beside the entries of the menu, and a visitor that a page is not for them: the demo has neither. */
const ONLY_FOR_ADMINISTRATORS = /\bonly (?:an )?administrators?\b|admin access required to modify global settings/i;
const asksAttention = async (page: Page) => {
    const {dots, count, isReadOnly, text} = await page.evaluate(() => ({
        dots: [...document.querySelectorAll<HTMLElement>('[data-testid$="-attention-dot"], [data-testid="mobile-menu-security-dot"]')].map((one) => one.dataset.testid),
        count: document.querySelector<HTMLElement>('[data-testid="connection-security"]')?.dataset.securityAttention ?? '0',
        // The heading of these settings says to everyone who may change them: the sign beside it is for who may not.
        isReadOnly: document.querySelector('[data-testid="settings-readonly-indicator"]') !== null,
        text: document.querySelector<HTMLElement>('main')?.innerText ?? '',
    }));
    return [
        ...(isReadOnly ? ['the settings are shown as not for this user'] : []),
        ...dots.map((dot) => `the page shows ${dot}`),
        ...(count === '0' ? [] : [`${count} things to look at beside the connection`]),
        ...(ONLY_FOR_ADMINISTRATORS.test(text) ? [`the page says «${ONLY_FOR_ADMINISTRATORS.exec(text)![0]}»`] : []),
    ];
};

/** The recorder's own steps, taken on the site: after each one, what went wrong is added to the list. */
function walkOn(page: Page, wrong: string[]): Walk {
    let read = 0;
    const walk: Walk = {
        page,
        step: 'open',
        async settle() {
            await still(page);
            wrong.push(...(await missing(page, read)).map((line) => `${walk.step}: ${line}`));
            read = (await logOf(page)).length;
        },
        async go(step, url, ready) {
            walk.step = step;
            await page.goto(url);
            await expect(page.getByTestId(ready).first(), step).toBeVisible();
            read = 0;
            await walk.settle();
        },
        async press(testId) {
            walk.step = `${walk.step.split(' · ')[0]} · ${testId}`;
            await page.getByTestId(testId).first().click();
            await walk.settle();
        },
    };
    return walk;
}

interface ListedAsset {
    id: number;
    display_name: string;
    currency: string;
    /** The list of the assets opens on the active ones alone. */
    active: boolean;
}
/** What the demo speaks of, asked as its pages do: a page must be open. */
const listed = (page: Page) =>
    page.evaluate(async () => {
        const read = async <T>(url: string, body?: object) => (await (await fetch(url, body && {method: 'POST', body: JSON.stringify(body)})).json()) as T;
        const assets = await read<ListedAsset[]>('/api/v1/assets/query');
        const end = (globalThis as unknown as DemoPage).__LF_DEMO_MANIFEST__.recordedOn;
        const lines = await read<{items: Array<{asset_id: number; prices: unknown[]}>}>(
            '/api/v1/assets/prices/query',
            assets.map(({id}) => ({asset_id: id, date_range: {start: 'min', end}, include_price: true})),
        );
        return {
            assets,
            priced: assets.filter(({id}) => lines.items.some(({asset_id, prices}) => asset_id === id && prices.length > 0)),
            brokers: (await read<{items: Array<{id: number; name: string}>}>('/api/v1/brokers?include_inaccessible=true')).items,
            pairs: (await read<{items: Array<{base: string; quote: string}>}>('/api/v1/fx/providers/routes')).items.map(({base, quote}) => `${base}-${quote}`),
        };
    });
/** The currencies this site was recorded in: a nightly records the euro alone, and visits it. The menus offer every currency of the demo all the same. */
const currenciesOf = async (page: Page): Promise<string[]> => recordedCurrencies((await readRecordingNotes(page)).missing);

/** From the next page opened on, the site is another one: without the answers whose question holds all the texts of `lost`, or recorded in these `currencies` alone. */
const pretend = (page: Page, change: {lost?: string[]; currencies?: string[]}) =>
    page.addInitScript(({lost, currencies}) => {
        let manifest: DemoPage['__LF_DEMO_MANIFEST__'];
        Object.defineProperty(globalThis, '__LF_DEMO_MANIFEST__', {
            configurable: true,
            get: () => manifest,
            set: (whole: typeof manifest) => {
                const answers = lost === undefined ? whole.answers : Object.fromEntries(Object.entries(whole.answers).filter(([key]) => !lost.every((text) => key.includes(text))));
                manifest = {...whole, answers, currencies: currencies ?? whole.currencies};
            },
        });
    }, change);
const forget = (page: Page, ...lost: string[]) => pretend(page, {lost});

for (const daysLater of DAYS_LATER) {
    test(`every page opens, ${daysLater} days after the recording`, async ({page}) => {
        const wrong = await visit(page, daysLater);
        for (const [path, ready] of PAGES) {
            await page.goto(path);
            await expect(page.getByTestId(ready).first()).toBeVisible();
            await expect(page.getByTestId('demo-bar')).toBeVisible();
            await still(page);
            wrong.push(...[...(await missing(page)), ...(await asksAttention(page))].map((line) => `${path}: ${line}`));
        }
        expect(await page.evaluate(() => (globalThis as unknown as DemoPage).__lfDemo.clockLagDays)).toBe(daysLater);
        expect(wrong).toEqual([]);
    });
}

test("the demo stays in its folder of the guide's site: to move, read a page again, go back, choose a period, open the guide", async ({page, context}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same addresses on a phone, with the menu in the way');
    const wrong = await visit(page, 40);
    const isAt = (address: RegExp, where: string) => expect.poll(() => page.evaluate(() => location.pathname + location.search), {message: where}).toMatch(new RegExp(`^${DEMO_PREFIX}${address.source}`));
    const shows = async (ready: string, where: string) => {
        await expect(page.getByTestId(ready).first(), where).toBeVisible();
        await still(page);
        wrong.push(...(await missing(page)).map((line) => `${where}: ${line}`));
    };
    await page.goto('/');
    await shows('dashboard-page', 'the first page');
    await isAt(/\/dashboard/, 'the first page');
    await page.getByTestId('nav-assets').click();
    await shows('assets-page', 'the assets');
    // The entry of the page that is open has a line at its side: the menu compares its links with the address.
    await expect(page.getByTestId('nav-assets'), 'the menu knows where it is').toHaveCSS('border-left-width', '4px');
    await expect(page.getByTestId('nav-dashboard'), 'the menu knows where it is not').toHaveCSS('border-left-width', '0px');
    await page.locator('[data-testid^="asset-card-"][role="button"]').first().click();
    await shows('asset-detail-page', 'an asset');
    await isAt(/\/assets\/\d+/, 'an asset');
    const asset = new URL(page.url()).pathname;
    await page.reload();
    await shows('asset-detail-page', 'read again');
    // This page keeps its days in the address.
    await page.getByTestId('date-range-picker-root').first().getByTestId('date-preset-1y').click();
    await still(page);
    await isAt(/\/assets\/\d+\?.*start=/, 'the period chosen');
    await page.reload();
    await shows('asset-detail-page', 'the period read again');
    await isAt(/\/assets\/\d+\?.*start=/, 'the period read again');
    await page.goBack();
    await shows('assets-page', 'back');
    // As some write an address, and as a host may answer with the folder's page.
    for (const [address, ready] of [
        [new URL(page.url()).pathname, 'assets-page'],
        [asset, 'asset-detail-page'],
    ]) {
        const other = await context.newPage();
        await other.goto(`${address}/`);
        await expect(other.getByTestId(ready).first(), `${address}/`).toBeVisible();
        await other.reload();
        await expect(other.getByTestId(ready).first(), `${address}/ read again`).toBeVisible();
        await other.close();
    }
    await page.goBack();
    await shows('dashboard-page', 'back again');
    await page.getByTestId('help-menu-button').click();
    const opened = context.waitForEvent('page');
    await page
        .locator(`a[href^="${DEMO_PREFIX.replace(/\/demo$/, '/')}"][target="_blank"]:visible`)
        .first()
        .click();
    await expect((await opened).getByTestId('the-guide')).toBeVisible();
    expect(wrong).toEqual([]);
});

test('each asset, broker and pair opens, and asks nothing that is not recorded', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    await page.goto('/brokers');
    await still(page);
    const {assets, brokers, pairs} = await listed(page);
    const pages = [...assets.map(({id}) => [`/assets/${id}`, 'asset-detail-page']), ...brokers.map(({id}) => [`/brokers/${id}`, 'broker-detail-page']), ...[...new Set(pairs)].map((slug) => [`/fx/${slug}`, 'fx-detail-page'])];
    for (const [path, ready] of pages) {
        await page.goto(path);
        await expect(page.getByTestId(ready).first(), path).toBeVisible();
        await still(page);
        const tabs = await page.locator('[data-testid^="broker-tab-"]').evaluateAll((all) => all.map((one) => (one as HTMLElement).dataset.testid as string));
        if (path.startsWith('/brokers/')) expect(tabs.length, path).toBeGreaterThan(0);
        for (const tab of tabs) {
            await page.getByTestId(tab).first().click();
            await still(page);
            wrong.push(...(await failures(page)).map((line) => `${path}, ${tab}: ${line}`));
        }
        wrong.push(...(await missing(page)).map((line) => `${path}: ${line}`));
    }
    expect([...new Set(wrong)]).toEqual([]);
});

for (const code of CURRENCIES) {
    test(`each asset turns into ${code}: its line, its rolling return, its profile and its risk`, async ({page}, info) => {
        test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
        test.skip(!(await currenciesOf(page)).includes(code), 'this currency is not recorded in this site');
        test.setTimeout(300_000);
        const wrong = await visit(page, 40);
        const walk = walkOn(page, wrong);
        await walk.go('brokers', '/brokers', 'brokers-page');
        const others = (await listed(page)).priced.filter(({currency}) => currency !== code);
        expect(others.length, 'premise: an asset in another currency').toBeGreaterThan(0);
        for (const {id} of others) {
            await convertAsset(walk, id, code);
            await expect(page.getByTestId('demo-bar'), walk.step).toHaveAttribute('data-state', 'normal');
        }
        expect([...new Set(wrong)]).toEqual([]);
    });
}

test('an asset in another currency has its line in every ready period, and is never in its own', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    await walk.go('brokers', '/brokers', 'brokers-page');
    const {assets} = await listed(page);
    const targets = Object.keys(PLAN_DRAFTS[1].targets).map((name) => assets.find(({display_name}) => display_name === name)!);
    const recorded = await currenciesOf(page);
    expect(recorded, 'premise: the euro is always recorded').toContain(CURRENCIES[0]);
    for (const code of recorded) {
        const asset = targets.find(({currency}) => currency !== code)!;
        await convertAsset(walk, asset.id, code);
        await walk.press('asset-detail-tab-overview');
        await walk.press('asset-chart-primary-calendar-return');
        await everyWindow(walk, 'asset');
        await walk.press('asset-chart-primary-price');
        const where = `${asset.display_name} in ${code}`;
        await expect(page.getByTestId('asset-price-summary-currency'), where).toHaveText(code);
        wrong.push(...(await choosePeriods(page, where, await readyPeriods(page), PERIODS)));
        await expect(page.getByTestId('asset-price-summary-currency'), `${where}, at the end`).toHaveText(code);
    }
    expect([...new Set(wrong)]).toEqual([]);
});

/** One press on the page as it opens has its answer, and the bar has nothing to say of it: the place's page is the one of its first broker, or of an asset. */
async function onePressAway(page: Page, context: BrowserContext, place: Place): Promise<{wrong: string[]; counted: string}> {
    // Without it the browser refuses to copy a text, and the app says so.
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    const wrong = await visit(page, 40);
    await page.goto('/brokers');
    await still(page);
    const {priced, brokers, pairs} = await listed(page);
    const id = {'/brokers/[id]': brokers[0].id, '/assets/[id]': priced[0].id, '/fx/[pair]': pairs[0]}[place.route];
    const walk = walkOn(page, wrong);
    const onBar = async (name: string, opener?: string) => {
        const told = toldAfter(name, opener);
        const state = await page.getByTestId('demo-bar').getAttribute('data-state');
        if (state !== told) wrong.push(`${walk.step}: the bar says «${state}», not «${told}»`);
        return state === 'normal';
    };
    const recorded = await currenciesOf(page);
    const {pressed, left} = await pressEverything(walk, place, id, {
        absent: CURRENCIES.filter((code: string) => !recorded.includes(code)).map((code: string) => `search-select-option-${code}`),
        asked: async () => (await logOf(page)).length,
        after: onBar,
        lost: (name) => wrong.push(`${walk.step}: ${name} is not there any more`),
    });
    return {wrong, counted: `${pressed.length} pressed; left: ${JSON.stringify(left)}`};
}
for (const place of Object.values(PLACES).flat())
    test(`what is one press away has its answer: ${placeName(place)}`, async ({page, context}, info) => {
        test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
        test.setTimeout(480_000);
        const {wrong, counted} = await onePressAway(page, context, place);
        info.annotations.push({type: 'controls', description: counted});
        expect(wrong).toEqual([]);
    });

test('a line taken away from the recording is seen: the bar says it, and so does this visit', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    await walk.go('brokers', '/brokers', 'brokers-page');
    const [code] = CURRENCIES;
    const {id} = (await listed(page)).priced.find(({currency}) => currency !== code)!;
    expect(wrong, 'premise: nothing is missing yet').toEqual([]);
    await forget(page, '/assets/prices/query', `"asset_id":${id},`, `"target_currency":"${code}"`);
    await walk.go(`asset ${id}`, `/assets/${id}`, 'asset-detail-page');
    expect(wrong, 'premise: its own currency is there').toEqual([]);
    await page.getByTestId('asset-detail-filter-bar').getByRole('combobox').click();
    await walk.press(`search-select-option-${code}`);
    await expect(page.getByTestId('demo-bar')).toHaveAttribute('data-state', 'missing');
    // The bar gives the app the signal to ask again: a hole beside an answer must not make the two follow each other for ever.
    expect(await askedAtRest(page)).toEqual([]);
    await expect(page.getByTestId('demo-bar')).toHaveAttribute('data-state', 'missing');
    expect(wrong.map((line) => line.slice(line.indexOf(': ') + 2))).toEqual(expect.arrayContaining(['not recorded: POST /api/v1/assets/prices/query', 'the page shows asset-detail-error-banner']));
});

/** What a visitor may choose from the same broker: neither the assets nor the shares are those of the recorded plans. */
const OTHER_TARGETS: Record<string, Record<string, string>> = {
    pac_allocator: {'Apple Inc.': '40', 'Amundi Core MSCI World UCITS ETF Acc': '35', 'Microsoft Corporation': '25'},
    portfolio_rebalancer: {'Amundi Core MSCI World UCITS ETF Acc': '50', 'Amundi MSCI Semiconductors UCITS ETF Acc': '30', 'Apple Inc.': '20'},
};
/** A Tool opened from its card, as a visitor does. */
async function openTool(page: Page, wrong: string[], draft: PlanDraft) {
    const walk = walkOn(page, wrong);
    await walk.go('tools', '/tools', 'tools-catalog-cards');
    const {assets, brokers} = await listed(page);
    await page.getByTestId(`tool-card-${draft.tool}`).getByTestId('tool-open').click();
    await expect(page.getByTestId('tool-host').getByTestId(draft.prefix)).toBeVisible();
    walk.step = draft.tool;
    await walk.settle();
    return {walk, brokers, broker: brokers.find(({name}) => name === PLAN_BROKER)!.id, assets: new Map(assets.map(({id, display_name}) => [display_name, id]))};
}
for (const draft of PLAN_DRAFTS) {
    test(`${draft.tool} opens from its card, and another plan than the recorded one is filled and calculated as a visitor would`, async ({page}, info) => {
        test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
        test.setTimeout(180_000);
        const wrong = await visit(page, 40);
        const bar = page.getByTestId('demo-bar');
        const {walk, broker, assets} = await openTool(page, wrong, draft);
        await fillExample(walk, {...draft, targets: OTHER_TARGETS[draft.tool]}, {broker, assets}, async (weights) => {
            await expect(weights.getByTestId(`${draft.prefix}-distribution-error`)).toBeVisible();
            await expect(bar, 'the weights of these assets are left out, and the bar says so').toHaveAttribute('data-state', 'missing');
            expect((await logOf(page)).filter(({url}) => url === PLANNER_SOURCE).at(-1)?.outcome).toBe('left_out');
        });
        await expect(bar, 'the plan is the recorded one, and that is the last word of the bar').toHaveAttribute('data-state', 'example');
        expect([...new Set(wrong)]).toEqual([]);
    });

    test(`${draft.tool}: the weights of today of the assets offered ready ticked are there, in any of the brokers`, async ({page}, info) => {
        test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
        test.setTimeout(180_000);
        const {prefix} = draft;
        const wrong = await visit(page, 40);
        const bar = page.getByTestId('demo-bar');
        const {walk, broker, brokers} = await openTool(page, wrong, draft);
        const held = await openHeldAssets(walk, draft, broker);
        const sets = await readySets(held, draft, {broker, brokers: brokers.map(({id}) => id)});
        expect(sets.length, 'premise: all together, and one broker at least').toBeGreaterThan(1);
        await addHeldAssets(walk, draft, held);

        const weights = await openWeights(walk, draft);
        await walk.settle();
        // The preview of this draft may have said already that its numbers are an example: of the weights there is nothing to say.
        await expect(bar).toHaveAttribute('data-state', /^(normal|example)$/);
        const other = brokers.find(({id}) => id !== broker)!.id;
        await weights.locator(`[data-testid="${prefix}-distribution-scope-broker"][data-broker-id="${other}"]`).getByTestId(`${prefix}-distribution-scope-check`).click();
        await walk.settle();
        await expect(weights.getByTestId(`${prefix}-distribution-body`), 'without one of the brokers').toHaveAttribute('data-state', 'ready');
        await expect(weights.getByTestId(`${prefix}-distribution-apply`)).toBeEnabled();
        await expect(bar).toHaveAttribute('data-state', /^(normal|example)$/);

        // Every set, in every group of brokers and currency: the ones a visitor reaches with the other choices of the two windows.
        const holes = await page.evaluate(
            async ({url, sets, brokers, currencies}) => {
                const {__lfDemo, __LF_DEMO_MANIFEST__: manifest} = globalThis as unknown as DemoPage;
                const lines: string[] = [];
                for (const asset_ids of sets)
                    for (let bits = 1; bits < 2 ** brokers.length; bits++)
                        for (const target_currency of currencies) {
                            const broker_ids = brokers.filter((_id, bit) => bits & (1 << bit));
                            const before = __lfDemo.log.length;
                            await fetch(url, {method: 'POST', body: JSON.stringify({as_of: manifest.recordedOn, target_currency, requested_sections: ['assets', 'current_distribution'], broker_ids, asset_ids, fx_pairs: []})});
                            const {outcome} = __lfDemo.log[before];
                            if (outcome !== 'recorded') lines.push(`${asset_ids} in ${broker_ids}, ${target_currency}: ${outcome}`);
                        }
                return lines;
            },
            {url: PLANNER_SOURCE, sets, brokers: brokers.map(({id}) => id), currencies: [...CURRENCIES]},
        );
        expect(holes).toEqual([]);
        expect([...new Set(wrong)]).toEqual([]);
    });
}

test('weights of today taken away from the recording are seen: the bar says it, and so does this visit', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const [draft] = PLAN_DRAFTS;
    const wrong = await visit(page, 40);
    await forget(page, PLANNER_SOURCE, '"current_distribution"', '"target_currency":"EUR"');
    const {walk, broker} = await openTool(page, wrong, draft);
    await addHeldAssets(walk, draft, await openHeldAssets(walk, draft, broker));
    expect(wrong, 'premise: nothing else is missing').toEqual([]);
    await openWeights(walk, draft, 'error');
    await walk.settle();
    await expect(page.getByTestId('demo-bar')).toHaveAttribute('data-state', 'missing');
    expect(wrong.map((line) => line.slice(line.indexOf(': ') + 2))).toEqual(expect.arrayContaining([`not recorded: POST ${PLANNER_SOURCE}`, `the page shows ${draft.prefix}-distribution-error`]));
});

/** The closest answers given after line `from` of the log: the days the bar was told, or the kind of what else it was. */
const closestSince = async (page: Page, from: number) => {
    const lines = await page.evaluate((start) => (globalThis as unknown as DemoPage).__lfDemo.log.slice(start).filter(({outcome}) => outcome === 'nearest'), from);
    return [...new Set(lines.flatMap(({url, notices = []}) => notices.map((notice) => (notice.kind === 'period' ? notice.start! : `${url}: ${notice.kind}`))))];
};
const LABORATORY = '/assets?tab=correlation';
/** What the log says of a set cut from the recorded one. */
const SET_CUT = '/api/v1/risk/query: example';
/** The dollar as the visitor's own currency, until the page is loaded again. */
async function chooseDollars(page: Page): Promise<void> {
    await page.goto('/settings/preferences');
    await still(page);
    const row = page.getByTestId('preference-currency');
    await row.getByRole('combobox').click();
    await page.getByTestId('search-select-option-USD').click();
    await row.getByTestId('setting-save').click();
    await expect.poll(async () => page.evaluate(async () => ((await (await fetch('/api/v1/settings/user')).json()) as {base_currency: string}).base_currency), {message: 'the dollar is kept'}).toBe('USD');
}
/** Each ready period in turn, on the page that is open: exact when it was recorded, the closest one and the bar otherwise. */
async function choosePeriods(page: Page, where: string, chosen: readonly string[], recorded: readonly string[]): Promise<string[]> {
    const wrong: string[] = [];
    const {starts, reports, recordedOn} = await page.evaluate(() => {
        const {periods, answers, recordedOn} = (globalThis as unknown as DemoPage).__LF_DEMO_MANIFEST__;
        const reports = Object.keys(answers).filter((key) => key.includes('/portfolio/report '));
        return {starts: Object.fromEntries(periods.map(({name, start, firstDay}) => [name, firstDay ?? start])), reports: reports.map((key) => /"start":"([^"]+)"/.exec(key)?.[1]), recordedOn};
    });
    for (const preset of chosen) {
        const before = (await logOf(page)).length;
        const wasPart = where === LABORATORY && (await page.getByTestId('risk-selected-count').getAttribute('data-parked')) !== '0';
        await page.getByTestId('date-range-picker-root').first().getByTestId(`date-preset-${preset.toLowerCase()}`).click();
        await still(page);
        // Not a day for «everything»: it is never short.
        const isShort = Date.parse(recordedOn) - Date.parse(starts[preset]) <= SHORT_DAYS * 86_400_000;
        wrong.push(...(await failures(page, isShort ? TOO_SHORT : '')).map((line) => `${where}, ${preset}: ${line}`));
        const closest = await closestSince(page, before);
        // On some days of the year two ready periods begin together: recorded as one, they are both.
        if (recorded.some((name) => starts[name] === starts[preset])) {
            await expect(page.getByTestId('demo-bar'), `${where}, ${preset}: recorded`).toHaveAttribute('data-state', 'normal');
            // Until it knows which assets can be measured, the laboratory asks for those of the period before. The bar has just said that the answer in its place is exact.
            wrong.push(...closest.filter((one) => !(wasPart && one === SET_CUT)).map((one) => `${where}, ${preset}: the closest answered, ${one}`));
        } else {
            await expect(page.getByTestId('demo-bar'), `${where}, ${preset}: left out`).toHaveAttribute('data-state', 'period');
            // One period for the whole page, and one of those recorded: «everything» begins on the first day of any broker.
            if (closest.length !== 1 || !reports.includes(closest[0])) wrong.push(`${where}, ${preset}: answered by ${closest.join(' and ') || 'nothing'}`);
        }
    }
    return [...wrong, ...(await missing(page)).map((line) => `${where}: ${line}`)];
}
/** The ready periods the page offers, the one it opens on last: it is asked again then. */
async function readyPeriods(page: Page): Promise<string[]> {
    const buttons = page.getByTestId('date-range-picker-root').first().locator('[data-testid^="date-preset-"]');
    const offered = new Set(await buttons.evaluateAll((all) => all.map((one) => (one as HTMLElement).dataset.testid!.replace('date-preset-', '').toUpperCase())));
    const [opening, ...others] = PERIODS as readonly string[];
    return [...others, opening].filter((name) => offered.has(name));
}

test('the rolling return of each pair, both ways, and of each asset, in each currency, is recorded over every ready window of every ready period', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(300_000);
    const wrong = await visit(page, 40);
    await page.goto('/brokers');
    await still(page);
    const {priced, pairs} = await listed(page);
    expect([priced.length > 0, pairs.length > 0], 'premise: assets with prices, and a pair').toEqual([true, true]);
    const currencies = await currenciesOf(page);
    const questions = [
        ...pairs.flatMap((slug) => [slug.split('-'), slug.split('-').reverse()]).map(([code, to]) => ({url: '/api/v1/fx/currencies/convert', entry: {from_amount: {code, amount: '1'}, to}})),
        ...priced.flatMap(({id, currency}) => [{}, ...currencies.filter((code) => code !== currency).map((target_currency) => ({target_currency}))].map((more) => ({url: '/api/v1/assets/prices/query', entry: {asset_id: id, include_price: false, ...more}}))),
    ];
    const asked = await page.evaluate(
        async ({questions, windows, signal_code}) => {
            const {__lfDemo, __LF_DEMO_MANIFEST__: manifest} = globalThis as unknown as DemoPage;
            const lines: string[] = [];
            let exact = 0;
            for (const {url, entry} of questions)
                for (const {name, start, firstDay} of manifest.periods)
                    for (const from of new Set([start, firstDay ?? start]))
                        for (const window_days of windows) {
                            const body = [{...entry, date_range: {start: from, end: manifest.recordedOn}, signals: [{instance_id: 'a', signal_code, params: {window_days}}]}];
                            const before = __lfDemo.log.length;
                            const answer = await (await fetch(url, {method: 'POST', body: JSON.stringify(body)})).json();
                            const [group] = answer.items ?? answer.signal_results ?? [];
                            const {outcome} = __lfDemo.log[before];
                            // What came back says itself what it is of: the window, and the direction of a pair.
                            const isOfThis = group?.signals[0].normalized_params.window_days === window_days && ('to' in entry ? group.from_currency === entry.from_amount.code && group.to_currency === entry.to : group.asset_id === entry.asset_id);
                            if (outcome === 'recorded' && isOfThis) exact += 1;
                            else lines.push(`${JSON.stringify(entry)}, ${name} from ${from}, ${window_days} days: ${outcome}`);
                        }
            return {lines, exact};
        },
        {questions, windows: ROLLING_WINDOWS, signal_code: ROLLING_RETURN},
    );
    expect(asked.lines).toEqual([]);
    const measured = await page.evaluate(() => Object.keys((globalThis as unknown as DemoPage).__LF_DEMO_MANIFEST__.answers).flatMap((key) => (key.includes('/fx/currencies/convert') && key.includes('"signals"') ? [/"code":"(\w+)"/.exec(key)![1], /"to":"(\w+)"/.exec(key)![1]] : [])));
    expect(
        [...new Set(measured)].filter((code) => !CURRENCIES.includes(code)),
        'the indicators of a pair nobody sees',
    ).toEqual([]);
    expect(asked.exact).toBeGreaterThanOrEqual(questions.length * PERIODS.length * ROLLING_WINDOWS.length);
    expect(wrong).toEqual([]);
});

/** The rolling return of the page that is open, over each window one press shows, «Custom» with the length it proposes included: the curve on screen is of the window pressed. */
async function everyWindow(walk: Walk, prefix: 'fx' | 'asset'): Promise<void> {
    const {page} = walk;
    const chart = page.getByTestId(`${prefix}-detail-chart`);
    const keys = [...CALENDAR_RETURN_PRESETS.map(({key}) => key), 'custom'];
    for (const [index, windowDays] of ROLLING_WINDOWS.entries()) {
        await walk.press(`${prefix}-calendar-window-${keys[index]}`);
        await expect(chart, walk.step).toHaveAttribute('data-window-days', String(windowDays));
        await expect(page.getByTestId('demo-bar'), walk.step).toHaveAttribute('data-state', 'normal');
    }
}

test('a pair is turned the other way round on its page: the rolling return follows, over every ready window and period', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(300_000);
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    await walk.go('rates', '/fx', 'fx-page');
    const pairs = [...new Set((await listed(page)).pairs)];
    expect(pairs.length, 'premise: a pair').toBeGreaterThan(0);
    for (const slug of pairs) {
        const other = slug.split('-').reverse().join('-');
        await walk.go(`rate ${slug}`, `/fx/${slug}`, 'fx-detail-page');
        await walk.press('fx-chart-primary-calendar-return');
        for (const direction of [other, slug]) {
            await walk.press('fx-detail-swap-btn');
            await page.waitForURL(`**/fx/${direction}**`);
            await everyWindow(walk, 'fx');
            // The window stays the last one pressed: only the period changes.
            wrong.push(...(await choosePeriods(page, direction, await readyPeriods(page), PERIODS)));
        }
    }
    expect([...new Set(wrong)]).toEqual([]);
});

test('the rates are there whatever ready period the pairs open on, and still are when it changes', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(300_000);
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    await walk.go('pairs', '/fx', 'date-range-picker-root');
    const {pairs} = await listed(page);
    const drawn = async () => {
        for (const slug of pairs) await expect(page.getByTestId(`fx-card-${slug}`).locator('canvas').first(), `${slug}, ${walk.step}`).toBeVisible();
    };
    for (const name of await readyPeriods(page)) {
        await walk.press(`date-preset-${name.toLowerCase()}`);
        // Opened again the page has no rate yet, and the tab keeps the period, as it does from one page to the next. The app takes
        // «no rate on these days» as an answer and never asks them again: three months after it would be empty too.
        await walk.go(`the pairs on ${name}`, '/fx', 'date-range-picker-root');
        await drawn();
        await walk.press('date-preset-3m');
        await drawn();
    }
    expect([...new Set(wrong)]).toEqual([]);
});

test('a pair is turned the other way round in the list, as a card and as a row, and its rolling return follows', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    const bar = page.getByTestId('demo-bar');
    await walk.go('rates', '/fx', 'fx-page');
    const [slug] = (await listed(page)).pairs;
    const card = page.getByTestId(`fx-card-${slug}`);
    await walk.press('fx-global-view-calendar-return');
    for (const turn of ['turned', 'turned back']) {
        const label = await card.getByTestId('fx-pair-label').innerText();
        await card.getByTestId('fx-swap-btn').click();
        await expect(card.getByTestId('fx-pair-label'), turn).not.toHaveText(label, {useInnerText: true});
        await walk.settle();
        await expect(card, turn).toHaveAttribute('data-calendar-state', /^(ready|partial)$/);
        await expect(bar, turn).toHaveAttribute('data-state', 'normal');
        wrong.push(...(await choosePeriods(page, `the card, ${turn}`, await readyPeriods(page), PERIODS)));
    }
    await walk.press('view-mode-list');
    const row = page.getByRole('row').filter({has: page.getByTestId(`row-actions-${slug}`)});
    for (const turn of ['turned', 'turned back']) {
        const before = await row.locator('[data-column-id="pair"]').innerText();
        await page.getByTestId(`row-actions-${slug}`).click();
        await walk.press('context-menu-action-swap');
        await expect(row.locator('[data-column-id="pair"]'), turn).not.toHaveText(before, {useInnerText: true});
        await expect(bar, `the row, ${turn}`).toHaveAttribute('data-state', 'normal');
    }
    expect([...new Set(wrong)]).toEqual([]);
});

test('a window written by hand draws no curve of another one: the bar names the ready ones, and the other cards keep theirs', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    const bar = page.getByTestId('demo-bar');
    await page.goto('/brokers');
    await still(page);
    const {priced, pairs} = await listed(page);
    for (const [path, prefix] of [
        [`/fx/${pairs[0]}`, 'fx'],
        [`/assets/${priced[0].id}`, 'asset'],
    ]) {
        await page.goto(path);
        await still(page);
        await page.getByTestId(`${prefix}-chart-primary-calendar-return`).click();
        await still(page);
        await expect(bar, `${path}: the window it opens with`).toHaveAttribute('data-state', 'normal');
        const refused = page.getByTestId(`${prefix}-calendar-return-error`);
        await expect(refused).toHaveCount(0);
        // The press alone applies the length it proposes, which is recorded; another one is not.
        const byHand = async () => {
            await page.getByTestId(`${prefix}-calendar-window-custom`).click();
            await page.getByTestId(`${prefix}-calendar-custom-amount`).fill('4');
        };
        await byHand();
        await expect(bar, path).toHaveAttribute('data-state', 'window');
        await expect(refused).toBeVisible();
        await expect(refused, 'the message of the demo, not one of the app').toContainText(refusalText('missing', 'en'));
        for (const {count, unit} of CALENDAR_RETURN_PRESETS) await expect(page.getByTestId('demo-bar-body')).toContainText(`${count}${unit[0].toUpperCase()}`);
        await page.getByTestId(`${prefix}-calendar-window-1m`).click();
        await expect(refused, 'a ready window again').toHaveCount(0);
        await still(page);
        await expect(bar, `${path}: a ready window again`).toHaveAttribute('data-state', 'normal');
        wrong.push(...(await missing(page)).map((line) => `${path}: ${line}`));
        await byHand();
        await expect(bar).toHaveAttribute('data-state', 'window');
        await still(page);
    }
    // The window is kept with the asset, and its card asks it in the same question as all the others.
    await page.goto('/assets');
    await still(page);
    const asked = page.getByTestId(`asset-card-${priced[0].id}`);
    await expect(asked).toHaveAttribute('data-calendar-state', 'error');
    await expect(bar).toHaveAttribute('data-state', 'window');
    await page.getByTestId('assets-global-view-calendar-return').click();
    await still(page);
    await expect(asked).toHaveAttribute('data-calendar-state', 'error');
    const others = priced.slice(1).filter(({active}) => active);
    expect(others.length, 'premise: other cards').toBeGreaterThan(0);
    for (const {id} of others) await expect(page.getByTestId(`asset-card-${id}`), `asset ${id}`).toHaveAttribute('data-calendar-state', /^(ready|partial|unavailable)$/);
    expect(wrong).toEqual([]);
});

test('the chart settings open with nothing to ask; the preview of an indicator is left out by choice, and all the rest of the window is used', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    const bar = page.getByTestId('demo-bar');
    const preview = page.getByTestId('chart-settings-preview');
    const refused = page.getByTestId('chart-settings-calendar-preview-state');
    const window = page.getByTestId('chart-settings-calendar-window');
    const leftOut = async () => (await logOf(page)).filter(({outcome}) => outcome === 'left_out').length;
    await walk.go('brokers', '/brokers', 'brokers-page');
    const {priced, pairs} = await listed(page);
    for (const [list, ready, card] of [
        ['assets', 'assets-page', page.getByTestId(`asset-card-${priced[0].id}`).getByTestId('asset-card-settings')],
        ['fx', 'fx-page', page.getByTestId(`fx-card-${pairs[0]}`).getByTestId('fx-card-settings')],
    ] as const) {
        await walk.go(list, `/${list}`, ready);
        // A card's own window draws the card's figures: they are recorded, over every ready window.
        await card.click();
        await walk.settle();
        await expect(preview.locator('canvas').first(), `${list}: the window of a card opens`).toBeVisible();
        await walk.press('chart-settings-preview-view-calendar-return');
        for (const {key, windowDays} of CALENDAR_RETURN_PRESETS) {
            await window.getByTestId(`asset-calendar-window-${key}`).click();
            await expect(window, `${list}, a card: ${key}`).toHaveAttribute('data-window-days', String(windowDays));
            await walk.settle();
            await expect(bar, `${list}, a card: ${key}`).toHaveAttribute('data-state', 'normal');
        }
        expect(await leftOut(), `${list}: nothing of a card is left out`).toBe(0);
        await walk.go(list, `/${list}`, ready);

        await walk.press(`${list}-chart-settings-button`);
        await expect(preview.locator('canvas').first(), `${list}: the window opens`).toBeVisible();
        await expect(bar, `${list}: the window opens`).toHaveAttribute('data-state', 'normal');
        expect(await leftOut(), `${list}: one click asks nothing the demo lacks`).toBe(0);

        await walk.press('chart-settings-preview-view-calendar-return');
        await expect(refused).toHaveAttribute('data-state', 'error');
        await expect(bar, list).toHaveAttribute('data-state', 'missing');
        for (const {key, windowDays} of CALENDAR_RETURN_PRESETS) {
            await window.getByTestId(`asset-calendar-window-${key}`).click();
            await expect(window, `${list}: ${key}`).toHaveAttribute('data-window-days', String(windowDays));
            await walk.settle();
        }
        await walk.press('chart-settings-preview-view-absolute');
        await expect(preview.locator('canvas').first(), `${list}: back to the prices`).toBeVisible();
        await walk.press('chart-settings-preview-view-calendar-return');
        // What is applied is recorded: the page behind has the rolling return over every ready window.
        await walk.press('chart-settings-apply');
        await expect(preview).toHaveCount(0);
        await expect(bar, `${list}: applied`).toHaveAttribute('data-state', 'normal');
    }
    expect([...new Set(wrong)]).toEqual([]);
});

test('a ready window taken away from the recording is seen: the bar says it, and so does this visit', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    await walk.go('brokers', '/brokers', 'brokers-page');
    const [slug] = (await listed(page)).pairs;
    const [code, to] = slug.split('-');
    await forget(page, '/fx/currencies/convert', `"code":"${code}"`, `"to":"${to}"`, '"window_days":365');
    await walk.go(`rate ${slug}`, `/fx/${slug}`, 'fx-detail-page');
    await walk.press('fx-chart-primary-calendar-return');
    await walk.press('fx-calendar-window-1m');
    expect(wrong, 'premise: another window is there').toEqual([]);
    await walk.press('fx-calendar-window-1y');
    await expect(page.getByTestId('demo-bar')).toHaveAttribute('data-state', 'missing');
    expect(wrong.map((line) => line.slice(line.indexOf(': ') + 2))).toEqual(expect.arrayContaining(['not recorded: POST /api/v1/fx/currencies/convert', 'the page shows fx-calendar-return-error']));
});

for (const [path, recorded] of [
    ['/dashboard', PORTFOLIO_PERIODS[3]],
    ['/assets', PERIODS],
    [LABORATORY, PERIODS],
    ['/fx', PERIODS],
] as Array<[string, readonly string[]]>)
    test(`${path}: a ready period is the one recorded; one left out for the portfolio is the closest, and the bar says so`, async ({page}, info) => {
        test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
        test.setTimeout(180_000);
        const wrong = await visit(page, 40);
        await page.goto(path);
        await still(page);
        const offered = await readyPeriods(page);
        // The Dashboard has room for all of them; the picker of a list shows the longest and the «since the start of» ones only if they fit.
        const always = path === '/dashboard' ? PERIODS : ['3M', '1W', '1M', '1Y', 'MAX'];
        expect(
            always.filter((name: string) => !offered.includes(name)),
            `${path}: the periods it always offers`,
        ).toEqual([]);
        wrong.push(...(await choosePeriods(page, path, offered, recorded)));
        expect([...new Set(wrong)]).toEqual([]);
    });

test('a tab shown again days later is still on the day of the recording, and so is every ready period', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    const {recordedOn} = await readRecordingNotes(page);
    const today = () => page.evaluate(() => [new Date().getFullYear(), new Date().getMonth() + 1, new Date().getDate()].map((part) => String(part).padStart(2, '0')).join('-'));
    /** The tab comes back after so many days, as after a night or a holiday: no timer fired meanwhile, and the app hears that it is seen again. */
    const shownAgain = async (daysLater: number) => {
        const later = new Date(`${recordedOn}T08:00:00`);
        later.setDate(later.getDate() + 40 + daysLater);
        await page.clock.setSystemTime(later);
        await page.evaluate(() => {
            document.dispatchEvent(new Event('visibilitychange', {bubbles: true}));
            globalThis.dispatchEvent(new Event('focus'));
        });
        await still(page);
    };
    for (const [path, daysLater] of [
        ['/dashboard', 1],
        ['/assets', 3],
    ] as const) {
        await page.goto(path);
        await still(page);
        const before = (await logOf(page)).length;
        await shownAgain(daysLater);
        expect(await today(), `${path}, ${daysLater} days later`).toBe(recordedOn);
        await expect(page.getByTestId('demo-bar'), `${path}, ${daysLater} days later`).toHaveAttribute('data-state', 'normal');
        expect(await closestSince(page, before), `${path}, ${daysLater} days later`).toEqual([]);
        wrong.push(...(await missing(page)).map((line) => `${path}: ${line}`));
    }
    wrong.push(...(await choosePeriods(page, '/assets', await readyPeriods(page), PERIODS)));
    expect([...new Set(wrong)]).toEqual([]);
});

test('in dollars the laboratory leaves out other assets, and every ready period is recorded all the same', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.skip(!(await currenciesOf(page)).includes('USD'), 'the dollar is not recorded in this site');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    await chooseDollars(page);
    await page.getByTestId('nav-assets').click();
    await page.getByTestId('assets-tab-correlation').click();
    await still(page);
    wrong.push(...(await choosePeriods(page, LABORATORY, await readyPeriods(page), PERIODS)));
    expect([...new Set(wrong)]).toEqual([]);
});

test('the risk of a broker is the recorded one in every ready period', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(300_000);
    const wrong = await visit(page, 40);
    await page.goto('/brokers');
    await still(page);
    const {brokers} = await listed(page);
    expect(brokers.length).toBeGreaterThan(0);
    for (const {id} of brokers) {
        await page.goto(`/brokers/${id}`);
        await page.getByTestId('broker-tab-risk').first().click();
        await expect(page.getByTestId('risk-levels-panel')).toHaveAttribute('data-busy', 'false');
        await still(page);
        wrong.push(...(await choosePeriods(page, `broker ${id}`, await readyPeriods(page), PORTFOLIO_PERIODS[1])));
    }
    expect([...new Set(wrong)]).toEqual([]);
});

/** The Dashboard with the first broker left out. */
async function chooseTwoBrokers(page: Page): Promise<void> {
    await page.goto('/dashboard');
    await still(page);
    await page.getByTestId('broker-filter-trigger').click();
    const brokers = page.locator('[data-testid^="broker-filter-item-"]');
    await expect(brokers).toHaveCount(3);
    const ids = await brokers.evaluateAll((all) => all.map((one) => (one as HTMLElement).dataset.testid as string));
    for (const [index, id] of ids.entries()) {
        const broker = page.getByTestId(id);
        const wanted = String(index > 0);
        if ((await broker.getAttribute('aria-selected')) !== wanted) await broker.click();
        await expect(broker).toHaveAttribute('aria-selected', wanted);
    }
    await page.getByTestId('broker-filter-trigger').click();
    await still(page);
    await expect(page.getByTestId('demo-bar'), 'three months of the two').toHaveAttribute('data-state', 'normal');
}

test('with two brokers of three every period but two is the closest: of those two brokers, and the bar says so', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    const wrong = await visit(page, 40);
    await chooseTwoBrokers(page);
    const [quarter] = PORTFOLIO_PERIODS[2];
    wrong.push(...(await choosePeriods(page, 'two brokers', ['1Y', '1W', 'MAX', quarter], PORTFOLIO_PERIODS[2])));
    expect(wrong).toEqual([]);
});

test('the risk of two brokers says when a period is the closest, and no more once a recorded one is chosen', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    const wrong = await visit(page, 40);
    await chooseTwoBrokers(page);
    await page.getByTestId('dashboard-tab-risk').first().click();
    await expect(page.getByTestId('risk-levels-panel')).toHaveAttribute('data-busy', 'false');
    await still(page);
    wrong.push(...(await choosePeriods(page, 'the risk of two brokers', ['1Y', '6M', 'MAX', '6M', '3M'], PORTFOLIO_PERIODS[2])));
    expect(wrong).toEqual([]);
});

test('the brokers wear their own drawings, and each file listed shows its picture', async ({page}) => {
    const wrong = await visit(page, 40);
    const loaded = (images: Locator) => images.evaluateAll((all) => all.map((one) => (one as HTMLImageElement).naturalWidth > 0));
    await page.goto('/brokers');
    await still(page);
    for (const name of ['harbourlane', 'blockvale', 'brickvale']) {
        const icon = page.locator(`img[src="${DEMO_PREFIX}/demo/icons/${name}.png"]:visible`);
        await expect(icon.first(), `${name}: its drawing`).toBeVisible();
        await expect.poll(() => loaded(icon), {message: `${name}: the drawing loads`}).not.toContain(false);
    }
    await page.goto('/files');
    await page.getByTestId('files-tab-static').click();
    await still(page);
    const pictures = page.getByTestId('files-table-static').locator('img');
    await expect(pictures.first()).toBeVisible();
    // The table reads a picture when it comes into view.
    for (const picture of await pictures.all()) await picture.scrollIntoViewIfNeeded();
    await expect.poll(() => loaded(pictures), {message: 'every picture of the list loads'}).not.toContain(false);
    expect([...wrong, ...(await missing(page))]).toEqual([]);
});

test('only the currencies of the demo are offered, and every asset in the lists has its prices', async ({page}) => {
    const wrong = await visit(page, 40);
    await page.goto('/brokers');
    await still(page);
    const {assets, priced} = await listed(page);
    expect(priced.length, 'premise: there are assets').toBeGreaterThan(0);
    expect(assets.filter((one) => !priced.includes(one)).map(({display_name}) => display_name)).toEqual([]);
    expect(assets.filter(({currency}) => !CURRENCIES.includes(currency)).map(({display_name}) => display_name)).toEqual([]);
    const names = await page.evaluate(async () => ((await (await fetch('/api/v1/utilities/currencies?language=en')).json()) as {items: Array<{code: string}>}).items.map(({code}) => code));
    expect(names.sort()).toEqual([...CURRENCIES].sort());
    await page.getByTestId('broker-page-target-currency-trigger').click();
    const options = page.locator('[data-testid^="search-select-option-"]');
    await expect(options).toHaveCount(CURRENCIES.length);
    for (const code of CURRENCIES) await expect(page.getByTestId(`search-select-option-${code}`)).toBeVisible();
    expect([...wrong, ...(await missing(page))]).toEqual([]);
});

test('to sign out leaves the visitor inside: the bar says why, and the app shows no message of its own', async ({page}, info) => {
    const wrong = await visit(page, 40);
    const bar = page.getByTestId('demo-bar');
    await page.goto('/files');
    await expect(page.getByTestId('files-page')).toBeVisible();
    await still(page);
    await expect(bar, 'premise: nothing to say yet').toHaveAttribute('data-state', 'normal');
    if (info.project.name === 'mobile') await page.getByTestId('mobile-menu-toggle').click();
    await page.getByTestId('logout-button').click();
    await expect(bar).toHaveAttribute('data-state', 'signed_in');
    await expect(bar).toBeInViewport({ratio: 1});
    await still(page);
    await expect(page.getByTestId('toast-region').getByTestId('toast-error')).toHaveCount(0);
    await expect(page.getByTestId('files-page')).toBeVisible();
    // The app's message comes from an answer: with nothing asked, there is none to wait for.
    expect((await logOf(page)).filter(({url}) => url.endsWith('/auth/logout'))).toEqual([]);
    expect([...wrong, ...(await missing(page))]).toEqual([]);
});

test('in dollars, the other currency of the demo, every page has its figures', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone, with the menu in the way');
    test.skip(!(await currenciesOf(page)).includes('USD'), 'the dollar is not recorded in this site');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    const bar = page.getByTestId('demo-bar');
    const check = async (where: string) => {
        await still(page);
        await expect(bar, where).toHaveAttribute('data-state', 'normal');
        wrong.push(...(await missing(page)).map((line) => `${where}: ${line}`));
    };
    await chooseDollars(page);
    // Through the menu: what is kept lasts until the page is loaded again.
    const open = async (path: string, ready: string) => {
        await page.getByTestId(`nav-${path}`).click();
        await page.waitForURL(`**/${path}**`);
        await expect(page.getByTestId(ready).first()).toBeVisible();
        await check(path);
    };
    const tabs = async (where: string, prefix: string) => {
        const all = await page.locator(`[data-testid^="${prefix}"]`).evaluateAll((found) => found.map((one) => (one as HTMLElement).dataset.testid as string));
        expect(all.length, where).toBeGreaterThan(0);
        for (const tab of all) {
            await page.getByTestId(tab).first().click();
            await check(`${where}, ${tab}`);
        }
    };
    const asked = () => page.evaluate(() => (globalThis as unknown as DemoPage).__lfDemo.log.length);
    const before = await asked();
    await open('dashboard', 'dashboard-page');
    await expect(page.getByTestId('dashboard-target-currency-trigger')).toContainText('USD');
    expect(await asked(), 'premise: the figures are asked again').toBeGreaterThan(before);
    await tabs('dashboard', 'dashboard-tab-');
    await open('brokers', 'brokers-page');
    await page.locator('[data-testid^="broker-card-body-"]').first().click();
    await expect(page.getByTestId('broker-detail-page')).toBeVisible();
    await check('a broker');
    await tabs('a broker', 'broker-tab-');
    for (const [path, ready] of [
        ['transactions', 'transactions-page'],
        ['assets', 'assets-page'],
        ['fx', 'fx-page'],
    ])
        await open(path, ready);
    // The one pair of the two currencies.
    await expect(page.locator('[data-testid^="fx-card-"] canvas').first()).toBeVisible();
    expect(wrong).toEqual([]);
});

test('compared with an asset that is not an index, the figures are there and the bar says why the curve is not', async ({page}) => {
    await visit(page, 40);
    const bar = page.getByTestId('demo-bar');
    const lost = page.getByTestId('risk-l3-trajectory-unavailable');
    const choose = async (id: number) => {
        await page.getByTestId('risk-l3-benchmark-select-trigger').click();
        const option = page.getByTestId(`search-select-option-${id}`);
        await expect(option).toBeVisible();
        // One that has no prices for the period cannot be chosen, as in the app.
        if (await option.isDisabled()) {
            await page.keyboard.press('Escape');
            return false;
        }
        await option.click();
        await expect(page.getByTestId('risk-l3-benchmark-select-control')).toHaveAttribute('data-benchmark-id', String(id));
        await still(page);
        return true;
    };
    await page.goto('/dashboard?tab=rischio');
    await still(page);
    await showRiskQuestion(page, 'l3');
    const {indexes, others} = await page.evaluate(async () => {
        const assets = (await (await fetch('/api/v1/assets/query')).json()) as Array<{id: number; display_name: string; is_benchmark?: boolean | null}>;
        return {indexes: assets.filter(({is_benchmark}) => is_benchmark), others: assets.filter(({is_benchmark}) => !is_benchmark)};
    });
    expect(indexes.length, 'premise: the demo has its indexes').toBeGreaterThan(1);
    const answers = async () => (await logOf(page)).filter(({url}) => url === '/api/v1/risk/query').length;

    for (const {id} of indexes) {
        expect(await choose(id)).toBe(true);
        await expect(bar).toHaveAttribute('data-state', 'normal');
        await expect(lost).toHaveCount(0);
    }
    const before = await answers();
    let other: number | undefined;
    for (const {id} of others) {
        if (!(await choose(id))) continue;
        other = id;
        break;
    }
    expect(other, 'one of them has prices for the period').toBeDefined();
    expect(await answers()).toBeGreaterThan(before);
    await expect(bar).toHaveAttribute('data-state', 'curve');
    for (const {display_name} of indexes) await expect(page.getByTestId('demo-bar-body')).toContainText(display_name);
    await expect(lost).toBeVisible();
    // The curve alone is left out: the figures and the table are recorded with every asset.
    await expect(page.getByTestId('risk-l3-table')).toBeVisible();
    expect(await missing(page)).toEqual([]);

    expect(await choose(indexes[0].id)).toBe(true);
    await expect(bar, 'back to an index').toHaveAttribute('data-state', 'normal');
    await expect(lost).toHaveCount(0);
});

test('the administration is there to be looked at: one save in each tab is refused in the words of the demo', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    test.setTimeout(180_000);
    const wrong = await visit(page, 40);
    const bar = page.getByTestId('demo-bar');
    const said = refusalText('save', 'en');
    /** Opens a tab, saves in it, and reads what the visitor reads. */
    const refused = async (path: string, ready: string, save: () => Promise<void>, shown: Locator) => {
        await page.goto(path);
        const tab = page.getByTestId(ready);
        await expect(tab, path).toBeVisible();
        await still(page);
        await expect(bar, `${path}: nothing to say yet`).toHaveAttribute('data-state', 'normal');
        wrong.push(...[...(await missing(page)), ...(await asksAttention(page))].map((line) => `${path}: ${line}`));
        await save();
        await expect(bar, path).toHaveAttribute('data-state', 'read_only');
        await expect(page.getByTestId('demo-bar-title'), path).toContainText(said);
        await expect(shown, path).toBeVisible();
        await still(page);
        expect((await logOf(page)).filter(({outcome}) => outcome === 'refused').length, `${path}: one save was sent`).toBe(1);
        // No code of an answer, no name of a message, no «only an administrator».
        await expect(tab, path).not.toContainText(/\b40[03]\b|demo_read_only|\b\w+\.errors\.\w+/);
        wrong.push(...(await asksAttention(page)).map((line) => `${path}, after the save: ${line}`));
    };

    const setting = page.getByTestId('global-setting-max_file_upload_mb');
    const banner = page.getByTestId('info-banner-error');
    await refused(
        '/settings/admin/global',
        'global-settings-tab',
        async () => {
            await page.getByTestId('settings-lock-toggle').click();
            await setting.getByRole('spinbutton').fill('20');
            await setting.getByTestId('setting-save').click();
        },
        banner,
    );
    await expect(banner).toContainText(said);

    const invite = page.getByTestId('users-invite-error');
    await refused(
        '/settings/admin/users',
        'users-tab',
        async () => {
            await page.getByTestId('users-invite-button').click();
            await page.getByTestId('users-invite-create').click();
        },
        invite,
    );
    await expect(invite).toContainText(said);

    // These two read the code of the answer, never its text: the sentence is the app's own for it.
    const byCode = (testid: string) => page.locator(`[data-testid="${testid}"][data-error-code="demo_read_only"]`);
    await refused('/settings/admin/backup', 'backup-tab', () => page.getByTestId('backup-create').click(), byCode('backup-error'));
    await refused(
        '/files?tab=backup',
        'files-backup-panel',
        async () => {
            await page.getByTestId('backup-cleanup-fold-toggle').click();
            await page.getByTestId('backup-cleanup-max-days').fill('30');
            await page.getByTestId('backup-cleanup-save').click();
        },
        byCode('backup-cleanup-error'),
    );

    const isRefusal = (line: string) => /^console: \[API\] 400 (?:PATCH|POST) \/api\/v1\/(?:settings\/global\/bulk|users\/invites|backup\/instance) /.test(line);
    expect(wrong.filter((line) => !isRefusal(line))).toEqual([]);
});

test('what is one press away in the administration is there: the people, the runs, who could join a broker', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    await walk.go('global', '/settings/admin/global', 'global-settings-tab');
    // It asks for the runs since a moment of the visitor's own clock.
    await walk.press('scheduler-status-row');
    await walk.go('users', '/settings/admin/users', 'users-tab');
    const answers = await page.evaluate(async () => {
        const read = async <T>(url: string) => (await (await fetch(url)).json()) as T;
        const {items} = await read<{items: Array<{id: number; username: string}>}>('/api/v1/users');
        const others = items.filter(({username}) => username !== 'Demo');
        return {
            people: items.length,
            deletions: await Promise.all(others.map(async ({id}) => (await read<{username?: string}>(`/api/v1/users/${id}/deletion-preview`)).username)),
            names: others.map(({username}) => username),
            found: (await read<{items: Array<{username: string}>}>('/api/v1/users/search?q=car&exclude_broker_id=1')).items.map(({username}) => username),
            runs: (await read<{entries: unknown[]}>(`/api/v1/settings/scheduler/log?since=${new Date().toISOString()}`)).entries.length,
        };
    });
    expect(answers).toEqual({people: 5, deletions: answers.names, names: answers.names, found: ['Carol'], runs: 3});
    expect(answers.names).toHaveLength(4);
    expect([...wrong, ...(await missing(page))]).toEqual([]);
});

test('a file is not deleted, and the page says why in the words of the demo', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same request on a phone');
    const wrong = await visit(page, 40);
    const walk = walkOn(page, wrong);
    await walk.go('files', '/files', 'files-page');
    // The page opens as a list: the bins are on the cards.
    await walk.press('view-mode-grid');
    const bins = page.getByTestId(/^file-grid-delete-/);
    const files = await bins.count();
    expect(files, 'the drawings «Demo» uploaded may be deleted').toBeGreaterThan(0);
    await bins.first().click();
    await page.getByTestId('confirm-modal-confirm').click();
    await expect(page.getByTestId('info-banner-error')).toContainText(refusalText('save', 'en'));
    await expect(bins).toHaveCount(files);
    expect(wrong.filter((line) => !line.startsWith('console: [API] 403 DELETE /api/v1/uploads/'))).toEqual([]);
});

// French has the longest words.
for (const locale of ['en-GB', 'it-IT', 'fr-FR', 'es-ES']) {
    test.describe(`with an address for the button, in ${locale}`, () => {
        test.use({locale});

        test('the bar has its two choices whole at every width, at rest and under each notice', async ({page}, info) => {
            test.skip(info.project.name !== 'desktop', 'it chooses its own widths');
            const wrong = await visit(page, 0);
            const address = 'https://button.example/';
            await page.route('**/demo/links.json', (route) => route.fulfill({json: {cloud: address}}));
            await page.goto('/files');
            const [bar, link, button, whole, short] = ['', '-install', '-cloud', '-body', '-short'].map((part) => page.getByTestId(`demo-bar${part}`));
            await expect(button).toHaveAttribute('href', address);
            await still(page);
            const fits = async (where: string) => {
                for (const one of [bar, link]) await expect(one, where).toBeInViewport({ratio: 1});
                const cut = await bar.evaluate((element) => [...element.querySelectorAll('a, strong, span:not(.sr-only)')].filter((one) => one.scrollWidth > one.clientWidth + 1 && getComputedStyle(one).display !== 'inline').map((one) => one.textContent));
                expect(cut, `${where}: words cut`).toEqual([]);
                // The header stands right under the bar, whatever its height.
                await expect
                    .poll(() => page.evaluate(() => Math.abs(document.querySelector('[data-testid="app-header"]')!.getBoundingClientRect().top - document.querySelector('[data-testid="demo-bar"]')!.getBoundingClientRect().bottom)), {message: `${where}: the header under the bar`})
                    .toBeLessThanOrEqual(1);
                await expect(button, where).toBeInViewport({ratio: 1});
                const [linkBox, buttonBox, wordsBox] = await Promise.all([link, button, page.getByTestId('demo-bar-title')].map(async (one) => (await one.boundingBox())!));
                expect(Math.abs(linkBox.y + linkBox.height / 2 - buttonBox.y - buttonBox.height / 2), `${where}: the two on one row`).toBeLessThan(4);
                // No word runs under the link: a long sentence wraps before it.
                for (const words of [page.getByTestId('demo-bar-title'), whole, short]) {
                    const box = (await words.count()) ? await words.boundingBox() : null;
                    if (box) expect(box.x + box.width <= linkBox.x + 1 || box.y + box.height <= linkBox.y + 1, `${where}: «${await words.textContent()}» beside the link`).toBe(true);
                }
                if (page.viewportSize()!.width < 640) expect(linkBox.y, `${where}: the two under the words`).toBeGreaterThanOrEqual(wordsBox.y + wordsBox.height);
            };
            for (const width of [360, 375, 640, 768, 1280]) {
                await page.setViewportSize({width, height: 812});
                await expect(whole, `${width}: the whole sentence`).toBeVisible({visible: width >= 1024});
                await expect(short, `${width}: the short one`).toBeVisible({visible: width < 1024});
                await fits(`${width}, at rest`);
            }
            await page.getByTestId('logout-button').click();
            await expect(bar).toHaveAttribute('data-state', 'signed_in');
            // Every other notice, told to the bar as the demo's backend tells it, with the names this recording has.
            const indexes = await page.evaluate(() => ((globalThis as unknown as {__LF_DEMO_MANIFEST__: {indexes?: Array<{name: string}>}}).__LF_DEMO_MANIFEST__.indexes ?? []).map(({name}) => name));
            expect(indexes, 'premise: the recording names the indexes it has').not.toEqual([]);
            const notices: DemoNotice[] = [
                {kind: 'signed_in'},
                {kind: 'period', start: '2026-12-11', end: '2027-11-28'},
                {kind: 'series'},
                {kind: 'currency', currencies: CURRENCIES},
                {kind: 'curve', indexes},
                {kind: 'window', of: 'return'},
                {kind: 'window', of: 'risk'},
                {kind: 'filter'},
                {kind: 'example'},
                {kind: 'download'},
                {kind: 'missing'},
                {kind: 'read_only'},
            ];
            for (const width of [1280, 768, 640, 375, 360]) {
                await page.setViewportSize({width, height: 812});
                for (const notice of notices) {
                    await page.evaluate(([name, detail]) => window.dispatchEvent(new CustomEvent(name as string, {detail})), [DEMO_NOTICE_EVENT, notice] as const);
                    await expect(bar).toHaveAttribute('data-state', notice.kind);
                    await expect(short).toHaveCount(0);
                    await expect(whole).toHaveCount(['missing', 'read_only'].includes(notice.kind) ? 0 : 1);
                    await fits(`${width}, under «${notice.kind}»`);
                    // What the page is about stays the most of a phone's screen.
                    expect((await bar.boundingBox())!.height, `${width}, under «${notice.kind}»: the height of the bar`).toBeLessThan(812 / 6);
                }
            }
            expect([...wrong, ...(await missing(page))]).toEqual([]);
        });
    });
}

test.describe('a first visit with a browser in Italian', () => {
    test.use({locale: 'it-IT'});

    test('the preferences say Italian, and a save that is refused says why in Italian', async ({page}) => {
        await visit(page, 40);
        // The one save of this page the demo refuses is a currency with no figures: here every currency offered has them.
        const [home, other] = CURRENCIES;
        await pretend(page, {currencies: [home]});
        await page.goto('/settings/preferences');
        await expect(page.getByTestId('settings-page')).toBeVisible();
        await still(page);
        const {kept, preferred} = await page.evaluate(async () => {
            const read = async <T>(url: string) => (await (await fetch(url)).json()) as T;
            return {
                kept: localStorage.getItem('librefolio-locale'),
                preferred: (await read<{language: string}>('/api/v1/settings/user')).language,
            };
        });
        expect([kept, preferred], 'premise: nothing kept from before').toEqual([null, 'it']);
        const row = page.getByTestId('preference-currency');
        await row.getByRole('combobox').click();
        await page.getByTestId(`search-select-option-${other}`).click();
        await row.getByTestId('setting-save').click();
        await expect(page.getByTestId('info-banner-error')).toContainText(refusalText('save', 'it'));
        await expect(page.getByTestId('demo-bar')).toHaveAttribute('data-state', 'currency');
        // The refusal itself, in the page and in a message over it: nothing else failed.
        const refusal = ['info-banner-error', 'toast-error'].map((name) => `the page shows ${name}`);
        expect((await missing(page)).filter((line) => !refusal.includes(line))).toEqual([]);
    });
});

test('on free days a line follows them, and no change of another period stands beside it', async ({page}) => {
    const wrong = await visit(page, 40);
    const {recordedOn} = await readRecordingNotes(page);
    const day = (before: number) => new Date(Date.parse(recordedOn) - before * 86_400_000).toISOString().slice(0, 10);
    // The period chosen on the Dashboard is the one of the lists opened next.
    await page.goto(`/dashboard?start=${day(135)}&end=${day(51)}`);
    await still(page);
    for (const [path, card] of [
        ['/fx', 'fx-card-'],
        ['/assets', 'asset-card-'],
    ]) {
        await page.goto(path);
        await expect(page.locator(`[data-testid^="${card}"]`).first()).toBeVisible();
        await still(page);
        const changes = await page.evaluate(async () => (globalThis as unknown as DemoPage).__lfDemo.log.filter(({url}) => url.endsWith('/period-changes')).map(({outcome}) => outcome));
        expect(changes, `${path}: the changes are asked on free days`).toContain('nearest');
        await expect(page.locator(`[data-testid^="${card}"] [data-direction]`), `${path}: no change is written`).toHaveCount(0);
        await expect(page.getByTestId('demo-bar'), path).toHaveAttribute('data-state', 'series');
        wrong.push(...(await missing(page)).map((line) => `${path}: ${line}`));
    }
    expect(wrong).toEqual([]);
});

test('a notice goes and comes back with the choice it is about, and no page asks for ever', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone, with the menu in the way');
    const wrong = await visit(page, 0);
    const bar = page.getByTestId('demo-bar');
    const picker = page.getByTestId('date-range-picker-root').first();
    const oneYear = async () => {
        await picker.getByTestId('date-preset-1y').click();
        await still(page);
        await expect(bar, 'a recorded period').toHaveAttribute('data-state', 'normal');
    };
    const freeDays = async () => {
        const {recordedOn} = await readRecordingNotes(page);
        const start = picker.getByTestId('date-range-input-start');
        await start.fill(new Date(Date.parse(recordedOn) - 200 * 86_400_000).toISOString().slice(0, 10));
        await start.press('Enter');
        await still(page);
        await expect(bar, 'days nobody recorded').toHaveAttribute('data-state', 'period');
    };
    await page.goto('/dashboard');
    await still(page);
    await oneYear();
    await freeDays();
    await oneYear();
    await freeDays();
    // Through the menu: opened by its address, a page would start with an empty memory.
    await page.getByTestId('nav-files').click();
    await page.waitForURL('**/files');
    await still(page);
    await expect(bar, 'another page').toHaveAttribute('data-state', 'normal');
    await page.getByTestId('nav-dashboard').click();
    await page.waitForURL('**/dashboard**');
    await still(page);
    await expect(bar, 'back on the same days').toHaveAttribute('data-state', 'period');

    expect(await askedAtRest(page), 'asked by a page nobody touched').toEqual([]);
    expect(wrong).toEqual([]);
});

test('an index chosen on the Dashboard is the one of the broker opened next, and an asset opens without one', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    const wrong = await visit(page, 40);
    const index = page.getByTestId('risk-l3-benchmark-select-control');
    await page.goto('/dashboard?tab=rischio');
    await still(page);
    await page.getByTestId('risk-l3-benchmark-select-trigger').click();
    // The first one offered can be measured: those that cannot are listed apart, after the others.
    const option = page.locator('[data-testid^="search-select-option-"]').first();
    const chosen = Number((await option.getAttribute('data-testid'))!.replace('search-select-option-', ''));
    await option.click();
    await expect(index).toHaveAttribute('data-benchmark-state', 'set');
    await still(page);
    wrong.push(...(await missing(page)));
    const {broker, asset} = await page.evaluate(async () => {
        const read = async <T>(url: string) => (await (await fetch(url)).json()) as T;
        return {broker: (await read<{items: Array<{id: number}>}>('/api/v1/brokers?include_inaccessible=true')).items[0].id, asset: (await read<Array<{id: number}>>('/api/v1/assets/query'))[0].id};
    });
    await page.goto(`/brokers/${broker}`);
    await page.getByTestId('broker-tab-risk').click();
    await expect(index).toHaveAttribute('data-benchmark-id', String(chosen));
    await still(page);
    wrong.push(...(await missing(page)).map((line) => `broker: ${line}`));
    // One asset is measured alone, the index itself too: nothing is asked with the choice.
    for (const id of new Set([asset, chosen])) {
        await page.goto(`/assets/${id}`);
        await page.getByTestId('asset-detail-tab-risk').click();
        await expect(page.getByTestId('risk-levels-panel')).toHaveAttribute('data-busy', 'false');
        await still(page);
        wrong.push(...(await missing(page)).map((line) => `asset ${id}: ${line}`));
    }
    expect(wrong).toEqual([]);
});

test('the laboratory answers with any asset as the index, not only with those marked as one', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    await visit(page, 40);
    await page.goto('/assets?tab=correlation');
    await still(page);
    const others = await page.evaluate(async () => {
        const assets = (await (await fetch('/api/v1/assets/query')).json()) as Array<{id: number; is_benchmark?: boolean | null}>;
        return assets.filter(({is_benchmark}) => !is_benchmark).map(({id}) => id);
    });
    let chosen = 0;
    for (const id of others) {
        await page.getByTestId('risk-asset-set-benchmark-trigger').click();
        const option = page.getByTestId(`search-select-option-${id}`);
        await expect(option).toBeVisible();
        // One that has no prices for the period cannot be chosen, as in the app.
        if (await option.isDisabled()) {
            await page.keyboard.press('Escape');
            continue;
        }
        await option.click();
        await still(page);
        chosen += 1;
        expect(await missing(page), `asset ${id} as the index`).toEqual([]);
        await expect(page.getByTestId('demo-bar'), `asset ${id}: nothing is left out here`).toHaveAttribute('data-state', 'normal');
    }
    expect(chosen).toBeGreaterThan(0);
});

test('the lists on everything receive each day, draw it, and ask no more', async ({page}, info) => {
    test.skip(info.project.name !== 'desktop', 'the same requests on a phone');
    const wrong = await visit(page, 40);
    await page.goto('/dashboard');
    await still(page);
    await page.getByTestId('date-range-picker-root').first().getByTestId('date-preset-max').click();
    await still(page);
    for (const [path, card] of [
        ['/assets', 'asset-card-'],
        ['/fx', 'fx-card-'],
    ]) {
        await page.goto(path);
        await expect(page.locator(`[data-testid^="${card}"] canvas`).first()).toBeVisible();
        await still(page);
        wrong.push(...(await missing(page)).map((line) => `${path}: ${line}`));
        wrong.push(...(await askedAtRest(page)).map((line) => `${path}, asked by a page nobody touched: ${line}`));
    }
    expect(wrong).toEqual([]);
});
