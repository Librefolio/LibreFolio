/**
 * The recording: walks the live Dashboard in two periods and two widths, keeps every answer, then asks whole what the
 * demo will cut (the report, the positions, the transactions) and checks each cut against what the page really got.
 */
import {countValues, differences} from './compare.mjs';
import {BACKEND, say} from './lane.mjs';
import {VIEWPORTS, WALKED_PERIODS, openContext, walk, watch} from './walk.mjs';

const ICONS = new Set(['icon_url', 'portal_url', 'avatar_url']);
/** The project's own fixture account (`frontend/e2e/fixtures/test-users.ts`). */
const ACCOUNT = {username: 'e2e_test_admin', password: 'E2eAdminPass123!'};

/** No logo, no address, no account: the demo shows generic icons and a neutral visitor. */
export function scrub(path, value) {
    const clean = (node) => {
        if (Array.isArray(node)) return node.map(clean);
        if (node === null || typeof node !== 'object') return node;
        return Object.fromEntries(Object.entries(node).map(([name, entry]) => [name, ICONS.has(name) ? null : clean(entry)]));
    };
    const answer = clean(value);
    if (path === '/api/v1/auth/me' && answer?.user) Object.assign(answer.user, {username: 'Demo', email: 'demo@example.com', is_superuser: false});
    return answer;
}

export async function signIn(context) {
    const answer = await context.request.post(`${BACKEND}/api/v1/auth/login`, {data: ACCOUNT});
    if (!answer.ok()) throw new Error(`The test account could not sign in: ${answer.status()}`);
}

/** Asks the test backend, with the scrubbed answer. Throws on a refusal, with its text. */
export function asker(context) {
    return async (method, url, body) => {
        const answer = await context.request.fetch(`${BACKEND}${url}`, {method, ...(body === undefined || body === null ? {} : {data: body}), timeout: 180_000});
        const text = await answer.text();
        if (!answer.ok()) throw new Error(`${method} ${url} → ${answer.status()}: ${text.slice(0, 300)}`);
        return scrub(new URL(url, BACKEND).pathname, JSON.parse(text));
    };
}

/** Every answer passes here: kept, scrubbed, and handed to the page as the demo will hand it. Nothing leaves the machine. */
async function tap(context, captured, notes, step) {
    await context.route('**/*', async (route) => {
        const request = route.request();
        const url = new URL(request.url());
        if (url.origin !== BACKEND) {
            notes.external.push(url.origin + url.pathname);
            return route.abort();
        }
        if (!url.pathname.startsWith('/api/')) return route.continue();
        const method = request.method();
        // These two would ask a price or rate provider: the demo hears «nothing new», and the catalogue is not needed here.
        if (url.pathname === '/api/v1/assets/prices/current') return route.fulfill({json: {results: [], success_count: 0, errors: []}});
        if (/^\/api\/v1\/(assets\/prices\/sync|assets\/provider\/|fx\/currencies\/sync|fx\/providers$)/.test(url.pathname)) {
            notes.providerCalls.push(`${method} ${url.pathname}`);
            return route.abort();
        }
        let body = null;
        try {
            body = request.postDataJSON();
        } catch {
            body = request.postData();
        }
        try {
            const answer = await route.fetch({timeout: 180_000});
            const text = await answer.text();
            let json;
            try {
                json = scrub(url.pathname, JSON.parse(text));
            } catch {
                json = undefined;
            }
            captured.push({step: step(), method, url: url.pathname + url.search, path: url.pathname, body, status: answer.status(), json});
            await (json === undefined ? route.fulfill({response: answer, body: text}) : route.fulfill({response: answer, json}));
        } catch {
            // The page dropped the request (a tab left, a reload): it asks again when it needs it.
            await route.abort().catch(() => {});
        }
    });
}

/** The asset with the largest value: its lots are the ones opened. */
const worth = (holding) => Number(holding.current_value?.amount ?? holding.current_value ?? 0);
const largestAsset = (holdings) => [...holdings].sort((a, b) => worth(b) - worth(a))[0]?.asset_id;

export async function record(browser, demo, recordedOn) {
    const periods = [
        {name: '3M', start: demo.addMonths(recordedOn, -3)},
        {name: '1Y', start: demo.addMonths(recordedOn, -12)},
    ];
    // The app still counts a period's start from «today»: SD-3 brings the selector that does not.
    const startTolerance = demo.PERIOD_DRIFT_DAYS;
    const frame = {recordedOn, periods, startTolerance, shiftDays: 0};
    const captured = [];
    const notes = {external: [], providerCalls: [], problems: [], consoleErrors: []};
    const shown = {};
    const requests = [];
    let asset;

    for (const viewport of Object.keys(VIEWPORTS)) {
        for (const period of WALKED_PERIODS) {
            const context = await openContext(browser, viewport, {baseURL: BACKEND, serviceWorkers: 'block'});
            await signIn(context);
            const page = await context.newPage();
            const seen = watch(page);
            await tap(context, captured, notes, () => seen.step);
            shown[`${viewport} ${period}`] = await walk(page, seen, {
                viewport,
                period,
                chooseAsset: () => {
                    const report = captured.findLast((one) => one.path === demo.REPORT && one.json?.summary?.holdings?.length > 0);
                    asset ??= largestAsset(report?.json.summary.holdings ?? []);
                    if (asset === undefined) throw new Error('The test Dashboard shows no holding: nothing to record');
                    return asset;
                },
            });
            requests.push(...seen.asked.map((one) => ({viewport, period, ...one})));
            notes.problems.push(...seen.problems.map((one) => `${viewport} ${period}, ${one}`));
            notes.consoleErrors.push(...seen.errors.map((one) => `${viewport} ${period}, ${one}`));
            await context.close();
        }
    }

    const context = await openContext(browser, 'desktop', {baseURL: BACKEND});
    await signIn(context);
    const ask = asker(context);

    // One answer per question: the three that the demo cuts are asked again, whole.
    const reads = captured.filter((one) => one.status < 400 && one.json !== undefined && (one.method === 'GET' || demo.READS_BY_POST.has(one.path)));
    const questions = new Map();
    for (const one of reads) {
        for (const piece of demo.readQuestion(one, frame).pieces) questions.set(piece.key, {piece, asked: [...(questions.get(piece.key)?.asked ?? []), one]});
    }
    say(`  ${captured.length} answers seen, ${questions.size} different questions: asking apart the ones the demo cuts`);
    const answers = {};
    for (const [key, {piece, asked}] of questions) {
        const [first] = asked;
        if (first.path === demo.POSITIONS) {
            const all = [...new Map(asked.flatMap((one) => one.body.positions).map((position) => [`${position.asset_id}@${position.broker_id ?? null}`, position])).values()];
            answers[key] = await askPositions(ask, demo, first.body, all);
        } else if (!asked.includes(piece.ask)) {
            // One refusal does not cost the recording: the comparison below then finds the answer missing.
            try {
                answers[key] = piece.keep(await ask(piece.ask.method, piece.ask.url, piece.ask.body));
            } catch (error) {
                notes.problems.push(`asked apart: ${error.message}`);
            }
        } else {
            // The same question at two widths comes back with more or fewer points: the richer one stays.
            answers[key] = asked.map((one) => one.json).sort((a, b) => JSON.stringify(b).length - JSON.stringify(a).length)[0];
        }
    }

    // The app never asks the summary by broker: it is asked here, so that this field too is compared on real figures.
    const breakdowns = [];
    for (const {name, start} of periods) {
        const page = reads.find((one) => one.path === demo.REPORT && one.body.include_history && one.body.date_range?.start === start);
        if (!page) {
            notes.problems.push(`comparison: no report of ${name} to ask by broker`);
            continue;
        }
        const body = {...page.body, include_breakdown: true};
        breakdowns.push({step: `by broker, ${name} (asked by the check)`, method: 'POST', url: demo.REPORT, path: demo.REPORT, body, json: await ask('POST', demo.REPORT, body), whole: await ask('POST', demo.REPORT, demo.wholeReportBody(body))});
    }
    // What the live app refused, the demo refuses in the same words: a missing session or right apart.
    const refused = captured.filter((one) => one.status >= 400 && one.status < 500 && ![401, 403].includes(one.status) && one.json !== undefined && (one.method === 'GET' || demo.READS_BY_POST.has(one.path)));
    const refusals = Object.fromEntries(refused.map((one) => [demo.readQuestion(one, frame), one]).flatMap(([{pieces}, {status, json}]) => (pieces.length === 1 && !(pieces[0].key in answers) ? [[pieces[0].key, {status, body: json}]] : [])));
    return {
        recordedOn,
        periods,
        startTolerance,
        refusals,
        answers,
        asset,
        shown,
        requests,
        captured,
        ask,
        close: () => context.close(),
        checks: {
            ...notes,
            ...(await compareWithLive(demo, frame, [...reads, ...breakdowns], answers)),
            ...readDays(demo, frame, reads),
            numericCalendar: Object.entries(answers).flatMap(([key, answer]) => Object.entries(demo.numericCalendarFields(answer)).map(([path, count]) => ({question: key.split(' ').slice(0, 2).join(' '), path, count}))),
            refusedLive: captured.filter((one) => one.status >= 400).map((one) => `${one.step}: ${one.method} ${one.url} → ${one.status}`),
            writes: captured.filter((one) => one.method !== 'GET' && !demo.READS_BY_POST.has(one.path)).map((one) => `${one.step}: ${one.method} ${one.url}`),
            datesInsideText: [...new Set(Object.values(answers).flatMap((one) => demo.datesInsideText(one)))],
        },
    };
}

const pointsOf = (body) => JSON.stringify(body, (name, value) => (name === 'max_points' ? undefined : value));

/** The data, not the text: what the demo would hand out, field by field, against what the page received live. */
async function compareWithLive(demo, frame, asked, answers) {
    const mismatches = [];
    const compared = {};
    for (const one of asked) {
        const answer = await demo.answerQuestion(demo.readQuestion(one, frame), async (key) => one.whole ?? answers[key]);
        const route = `${one.method} ${one.path}`;
        const row = (compared[route] ??= {answers: 0, values: 0, byBroker: 0, otherPoints: 0, different: 0});
        const found = 'missing' in answer ? [`nothing to hand out for ${answer.missing}`] : differences(answer.body, one.json, {limit: 50, route});
        // The same question at another width has fewer points: the demo hands out the richer answer, on purpose.
        const twin = asked.some((other) => other !== one && other.path === one.path && JSON.stringify(other.body) !== JSON.stringify(one.body) && pointsOf(other.body) === pointsOf(one.body));
        // A sampled series is handed out day by day: the chart groups it (`demoBatch.ts`).
        const sampled = [one.json?.items, one.json?.samples].some((rows) => Array.isArray(rows) && rows.some((entry) => entry?.resolution !== undefined && entry.resolution !== 'daily'));
        if (found.length > 0 && (twin || sampled)) {
            row.otherPoints += 1;
            continue;
        }
        row.answers += 1;
        row.values += countValues(one.json);
        row.byBroker += one.path === demo.REPORT && one.json.summary?.by_broker?.length > 0 ? 1 : 0;
        if (found.length > 0) {
            row.different += 1;
            mismatches.push({step: one.step, method: one.method, url: one.url, found});
        }
    }
    return {mismatches, compared};
}

/** On the day of the recording every start is the recorded one. A drift, or two different days under one key, is the tolerance joining two questions. */
function readDays(demo, frame, reads) {
    const drifts = new Set();
    const daysOf = new Map();
    for (const one of reads) {
        const {pieces, drifts: found} = demo.readQuestion(one, frame);
        for (const drift of found) drifts.add(`${one.step}: ${one.method} ${one.path}, ${drift}`);
        // With no period known, a day is only itself: two keys here are two questions.
        const exact = demo.readQuestion(one, {...frame, periods: []}).pieces;
        pieces.forEach(({key}, index) => daysOf.set(key, new Set([...(daysOf.get(key) ?? []), exact[index].key])));
    }
    return {drifts: [...drifts], joined: [...daysOf.values()].filter((exact) => exact.size > 1).map((exact) => [...exact].map((key) => key.slice(0, 300)).join('  ≠  '))};
}

/** The route takes 50 positions at a time. */
export async function askPositions(ask, demo, body, positions) {
    let whole = null;
    for (let from = 0; from < positions.length; from += 50) {
        const part = await ask('POST', demo.POSITIONS, {...body, positions: positions.slice(from, from + 50)});
        whole = whole === null ? part : {...whole, series: [...whole.series, ...part.series]};
    }
    return whole;
}
