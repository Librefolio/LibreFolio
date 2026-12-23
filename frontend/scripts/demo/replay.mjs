/** The static demo opened as a visitor would, on another day, with the backend off; and the photos of its Dashboard. */
import {mkdirSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {say, sleep} from './lane.mjs';
import {VIEWPORTS, WALKED_PERIODS, openContext, openDashboard, settle, walk, watch} from './walk.mjs';

/** The visits: days after the recording, width, period. Every one is compared with the live app of the recording day. */
const VISITS = [...Object.keys(VIEWPORTS).flatMap((viewport) => WALKED_PERIODS.map((period) => ({days: 0, viewport, period}))), ...[50, 400].flatMap((days) => WALKED_PERIODS.map((period) => ({days, viewport: 'desktop', period})))];

/** A visitor's browser `ahead` days from now. The demo's own script then runs its late clock on top, as it will for real. */
function moveClock(ahead) {
    const Real = Date;
    const offset = ahead * 86_400_000;
    const now = () => Real.now() + offset;
    globalThis.Date = new Proxy(Real, {
        construct: (target, args, newTarget) => Reflect.construct(target, args.length === 0 ? [now()] : args, newTarget),
        apply: () => new Real(now()).toString(),
        get: (target, name) => (name === 'now' ? now : Reflect.get(target, name)),
    });
}

async function visit(browser, site, viewport, ahead, notes) {
    const context = await openContext(browser, viewport, {baseURL: site.origin});
    if (ahead !== 0) await context.addInitScript(moveClock, ahead);
    await context.route(
        (url) => url.origin !== site.origin && /^https?:$/.test(url.protocol),
        (route) => {
            notes.external.push(route.request().url());
            return route.abort();
        },
    );
    const page = await context.newPage();
    return {context, page, seen: watch(page)};
}

const readLog = (page) => page.evaluate(() => ({clockLagDays: globalThis.__lfDemo.clockLagDays, log: globalThis.__lfDemo.log}));

/** The first lines two texts do not share. */
function lineDifferences(live, demo) {
    const a = live.split('\n');
    const b = demo.split('\n');
    const found = [];
    for (let line = 0; line < Math.max(a.length, b.length) && found.length < 4; line++) if (a[line] !== b[line]) found.push(`line ${line + 1}: «${a[line] ?? ''}» live, «${b[line] ?? ''}» in the demo`);
    return found;
}

export async function replay(browser, demo, site, recording) {
    const today = demo.localIso(new Date());
    const results = [];
    for (const {days, viewport, period} of VISITS) {
        const notes = {external: []};
        const ahead = demo.daysBetween(today, demo.addDays(recording.recordedOn, days));
        const {context, page, seen} = await visit(browser, site, viewport, ahead, notes);
        const logs = [];
        // Each page load starts a new log: the one before is kept as its page goes.
        await page.addInitScript(() => addEventListener('pagehide', () => sessionStorage.setItem('demo-proof-log', JSON.stringify([...JSON.parse(sessionStorage.getItem('demo-proof-log') ?? '[]'), ...(globalThis.__lfDemo?.log ?? [])]))));
        const shown = await walk(page, seen, {viewport, period, chooseAsset: () => recording.asset});
        const {clockLagDays, log} = await readLog(page);
        logs.push(...JSON.parse(await page.evaluate(() => sessionStorage.getItem('demo-proof-log') ?? '[]')), ...log);
        await context.close();

        const live = recording.shown[`${viewport} ${period}`];
        const textDifferences = {};
        const figureDifferences = [];
        for (const [step, before] of Object.entries(live)) {
            const after = shown[step];
            if (!before !== !after) textDifferences[step] = [before ? 'missing in the demo' : 'only in the demo'];
            if (!before || !after) continue;
            for (const name of ['netWorth', 'periodPnl']) if (before[name] !== after[name]) figureDifferences.push(`${step}, ${name}: ${before[name]} live, ${after[name]} in the demo`);
            // «Today» is the recording day whatever the visitor's calendar says: the text is the same on every visit.
            const lines = lineDifferences(before.text, after.text);
            if (lines.length > 0) textDifferences[step] = lines;
        }
        const count = (outcome) => logs.filter((line) => line.outcome === outcome);
        results.push({
            days,
            viewport,
            period,
            clockLagDays,
            answered: count('recorded').length,
            nearest: [...new Set(count('nearest').map((line) => `${line.method} ${line.url.split('?')[0]}, ${line.notices.map(({kind}) => kind).join(' ')}`))],
            unknown: [...new Set(count('unknown').map((line) => line.key))],
            refused: [...new Set(count('refused').map((line) => `${line.method} ${line.url}`))],
            external: [...new Set([...notes.external, ...count('external').map((line) => line.url)])],
            consoleErrors: seen.errors,
            problems: seen.problems,
            textDifferences,
            figureDifferences,
        });
    }
    return results;
}

/** The page grown until nothing scrolls: the app scrolls inside its own box, which a full-page shot does not follow. */
async function photograph(page, seen, viewport, file) {
    await page.setViewportSize(VIEWPORTS[viewport]);
    await settle(page, seen, 30_000);
    for (let pass = 0; pass < 3; pass++) {
        const hidden = await page.evaluate(() =>
            Math.max(0, ...[document.scrollingElement, ...document.querySelectorAll('main, [class*="overflow-y-auto"]')].filter((box) => box && (box.matches('html, main') || box.contains(document.querySelector('[data-testid="dashboard-page"]')))).map((box) => box.scrollHeight - box.clientHeight)),
        );
        if (hidden === 0) break;
        const size = page.viewportSize();
        await page.setViewportSize({width: size.width, height: Math.min(size.height + hidden, 7000)});
        await settle(page, seen, 30_000);
    }
    // The charts finish drawing after the text is still.
    await sleep(1500);
    await page.screenshot({path: file});
}

/** `sites`: the static sites to photograph side by side. One year, light theme, the recording's own day. */
export async function takePhotos(browser, demo, sites, recordedOn, folder) {
    mkdirSync(folder, {recursive: true});
    const ahead = demo.daysBetween(demo.localIso(new Date()), recordedOn);
    const taken = [];
    for (const {name, title, site} of sites) {
        for (const viewport of Object.keys(VIEWPORTS)) {
            const notes = {external: []};
            const {context, page, seen} = await visit(browser, site, viewport, ahead, notes);
            await openDashboard(page, seen, '1Y');
            for (const [tab, testId] of [
                ['panoramica', null],
                ['posizioni', 'dashboard-tab-posizioni'],
            ]) {
                if (testId) {
                    await page.setViewportSize(VIEWPORTS[viewport]);
                    await page.locator(`[data-testid="${testId}"]`).first().click();
                }
                const file = `${name}-${viewport}-${tab}.png`;
                await photograph(page, seen, viewport, path.join(folder, file));
                taken.push({name, title, viewport, tab, file});
            }
            const {log} = await readLog(page);
            const unanswered = [...new Set(log.filter((line) => line.outcome === 'unknown').map((line) => `${line.method} ${line.url}`))];
            taken.at(-1).notes = {unanswered, problems: seen.problems, errors: seen.errors};
            await context.close();
            say(`  photos of ${name}, ${viewport}`);
        }
    }
    writeFileSync(path.join(folder, 'index.html'), photoPage(sites, taken));
    return taken;
}

function photoPage(sites, taken) {
    const cell = (site, viewport, tab) => {
        const photo = taken.find((one) => one.name === site.name && one.viewport === viewport && one.tab === tab);
        return `<figure><figcaption>${site.title}</figcaption><a href="${photo.file}"><img src="${photo.file}" alt="${site.title}, ${tab}, ${viewport}"></a></figure>`;
    };
    const rows = ['panoramica', 'posizioni'].flatMap((tab) =>
        Object.keys(VIEWPORTS).map((viewport) => `<h2>${tab === 'panoramica' ? 'Panoramica' : 'Posizioni'}, ${viewport === 'desktop' ? 'computer' : 'telefono'}</h2><div class="${viewport}">${sites.map((site) => cell(site, viewport, tab)).join('')}</div>`),
    );
    return `<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>La Dashboard della demo</title>
<style>body{font:16px system-ui;margin:24px;background:#eee;color:#222}div{display:grid;grid-template-columns:1fr 1fr;gap:24px;align-items:start}.phone{grid-template-columns:repeat(2,minmax(0,430px))}figure{margin:0}figcaption{font-weight:600;margin-bottom:8px}img{width:100%;border:1px solid #bbb;background:#fff}</style>
<h1>La Dashboard della demo</h1><p>Periodo di un anno, tema chiaro. Un clic apre la foto intera.</p>${rows.join('\n')}</html>`;
}
