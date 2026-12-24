/**
 * The walk through the Dashboard, the same on the live app and on the static demo: every tab, the choices that ask
 * something new, one asset's lots. Selectors are test ids and state, never translated text.
 */
import {say, sleep} from './lane.mjs';

export const VIEWPORTS = {desktop: {width: 1280, height: 900}, phone: {width: 430, height: 932}};
/** The two periods of the proof: the one the app opens on, and one the visitor picks. */
export const WALKED_PERIODS = ['3M', '1Y'];

export async function openContext(browser, viewport, options = {}) {
    const context = await browser.newContext({viewport: VIEWPORTS[viewport], locale: 'it-IT', colorScheme: 'light', reducedMotion: 'reduce', deviceScaleFactor: 1, ...options});
    await context.addInitScript(() => {
        localStorage.setItem('librefolio-theme', 'light');
        localStorage.setItem('librefolio-locale', 'it');
    });
    return context;
}

/** Follows one page: what it asks, what is still on its way, what the console says. */
export function watch(page) {
    const seen = {step: 'open', asked: [], flying: new Set(), errors: [], problems: []};
    page.on('request', (request) => {
        const url = new URL(request.url());
        if (!/^\/(api|demo)\//.test(url.pathname)) return;
        if (url.pathname.startsWith('/api/')) seen.asked.push({step: seen.step, method: request.method(), path: url.pathname});
        if (request.resourceType() !== 'eventsource') seen.flying.add(request);
    });
    page.on('requestfinished', (request) => seen.flying.delete(request));
    page.on('requestfailed', (request) => seen.flying.delete(request));
    page.on('console', (message) => {
        if (message.type() === 'error') seen.errors.push(`${seen.step}: ${message.text().slice(0, 400)}`);
    });
    page.on('pageerror', (error) => seen.errors.push(`${seen.step}: ${String(error).slice(0, 400)}`));
    return seen;
}

/** Still: nothing on its way, nothing busy, and the same text four times in a row. False after `limit` ms. */
export async function settle(page, seen, limit = 90_000) {
    const until = Date.now() + limit;
    let last = null;
    let still = 0;
    while (Date.now() < until) {
        await sleep(250);
        const now = await page
            .evaluate(() => {
                const root = document.querySelector('[data-testid="dashboard-page"]');
                if (!root || document.querySelector('#app-splash')) return null;
                return {busy: [root, ...root.querySelectorAll('[data-busy], [aria-busy]')].filter((one) => one.dataset.busy === 'true' || one.getAttribute('aria-busy') === 'true').map((one) => one.dataset.testid ?? one.tagName), text: root.innerText};
            })
            .catch(() => null);
        const quiet = now !== null && now.busy.length === 0 && seen.flying.size === 0;
        still = quiet && now.text === last ? still + 1 : 0;
        last = now?.text ?? null;
        if (still >= 4) return true;
        seen.busy = now?.busy ?? ['page not drawn'];
    }
    seen.problems.push(`${seen.step}: not still after ${limit / 1000} s (busy: ${(seen.busy ?? []).join(', ') || 'none'}; on their way: ${seen.flying.size})`);
    return false;
}

const id = (name) => `[data-testid="${name}"]`;

async function scrollThrough(page) {
    await page.evaluate(async () => {
        const boxes = [document.scrollingElement, ...document.querySelectorAll('main, [class*="overflow-y-auto"]')].filter((box) => box && box.scrollHeight > box.clientHeight + 40);
        for (const box of boxes) {
            for (let top = 0; top < box.scrollHeight; top += 600) {
                box.scrollTop = top;
                await new Promise((done) => setTimeout(done, 60));
            }
            box.scrollTop = 0;
        }
    });
}

/** The steps after the page is open. `optional`: a control this width or these data do not have is noted, not a failure. */
function steps(viewport) {
    const press = (name) => async (page) => page.locator(id(name)).first().click({timeout: 10_000});
    const allocation = 'dashboard-allocation-tab-results';
    return [
        {name: 'overview: percent', run: press('growth-toggle-pct')},
        {name: 'overview: P&L', run: press('growth-toggle-pnl')},
        {name: 'overview: P&L candles', run: press('growth-pnl-submode-candles')},
        {name: 'overview: P&L income', run: press('growth-pnl-submode-income')},
        {name: 'positions', run: press('dashboard-tab-posizioni')},
        {name: 'positions: performance', run: press('positions-toggle-performance')},
        {name: 'positions: rolling chart', run: press('positions-chart-view-rolling'), optional: true},
        {name: 'positions: whole assets', run: press('positions-grouping-asset')},
        {name: 'positions: by broker', run: press('positions-grouping-broker')},
        {name: 'allocation', run: press('dashboard-tab-allocazione')},
        ...['geography', 'type', 'asset'].map((dimension) => ({name: `allocation: ${dimension}`, run: press(`${allocation}-dimension-${dimension}`)})),
        {name: 'allocation: history', run: press(`${allocation}-view-history`), optional: viewport === 'desktop'},
        {name: 'risk', run: press('dashboard-tab-risk')},
        {name: 'transactions', run: press('dashboard-tab-transazioni')},
        {
            name: 'lots of one asset',
            run: async (page, {asset}) => {
                await page.goto(`/dashboard?tab=posizioni&asset=${asset}`);
                await page.locator(id('lots-analysis-panel')).waitFor({timeout: 60_000});
            },
        },
    ];
}

/** Opens the Dashboard on `period`: the page load that is counted already has it. */
export async function openDashboard(page, seen, period) {
    seen.step = 'open';
    await page.goto('/dashboard');
    await page.locator(id('dashboard-page')).waitFor({timeout: 60_000});
    await settle(page, seen);
    const preset = page.locator(id(`date-preset-${period.toLowerCase()}`)).first();
    if ((await preset.getAttribute('data-active')) !== 'true') {
        seen.step = 'change of period';
        await preset.click();
        await page
            .locator(`${id(`date-preset-${period.toLowerCase()}`)}[data-active="true"]`)
            .first()
            .waitFor({timeout: 10_000});
        await settle(page, seen);
        seen.step = 'overview';
        await page.reload();
    } else {
        for (const one of seen.asked) one.step = 'overview';
    }
    seen.step = 'overview';
    await page.locator(id('dashboard-page')).waitFor({timeout: 60_000});
    await scrollThrough(page);
    await settle(page, seen);
    if ((await preset.getAttribute('data-active')) !== 'true') seen.problems.push(`overview: the period ${period} did not survive the reload`);
}

export async function readPage(page) {
    return page.evaluate(() => {
        const root = document.querySelector('[data-testid="dashboard-page"]');
        const figure = (name) => document.querySelector(`[data-testid="${name}"] [data-testid="kpi-value"]`)?.textContent.trim() ?? null;
        return {text: root?.innerText ?? '', netWorth: figure('kpi-net-worth'), periodPnl: figure('kpi-period-pnl')};
    });
}

/** `chooseAsset` names the asset of the last step, once the first tab is drawn. Returns what each step showed. */
export async function walk(page, seen, {viewport, period, chooseAsset}) {
    const shown = {};
    await openDashboard(page, seen, period);
    shown.overview = await readPage(page);
    const facts = {asset: await chooseAsset()};
    for (const {name, run, optional} of steps(viewport)) {
        seen.step = name;
        try {
            await run(page, facts);
        } catch (error) {
            if (!optional) seen.problems.push(`${name}: ${String(error).split('\n')[0]}`);
            shown[name] = null;
            continue;
        }
        await scrollThrough(page);
        await settle(page, seen);
        shown[name] = await readPage(page);
    }
    say(`  ${viewport} ${period}: ${Object.keys(shown).length} steps, ${seen.problems.length} problems, ${seen.errors.length} console errors`);
    return shown;
}
