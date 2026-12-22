/**
 * What the whole demo would weigh: the answers of the six periods, for all the brokers together and for each one, asked
 * for real to the test backend and measured one by one. Nothing is estimated, nothing is kept but the sizes.
 */
import {createHash} from 'node:crypto';
import {existsSync, readFileSync, readdirSync} from 'node:fs';
import path from 'node:path';
import {differences} from './compare.mjs';
import {INDICATORS, RATE_INDICATORS} from './indicators.mjs';
import {FRONTEND, say, weigh} from './lane.mjs';
import {askPositions} from './record.mjs';

const PERIODS = ['1W', '1M', '3M', '6M', '1Y', 'MAX'];
const DIMENSIONS = ['sector', 'geography', 'type', 'asset'];
const LOT_ANALYSES = ['LOT_SUMMARY', 'GANTT_TOPOLOGY', 'EVENT_HISTORY', 'MARKET_PRICE_HISTORY', 'BROKER_WAC_HISTORY', 'CUMULATIVE_WAC_HISTORY', 'INCOME_EVENTS'];

/** Adds up the sizes of the table's rows, named in Italian as the report is. An answer equal to one already counted anywhere costs nothing: one file. */
class Scale {
    rows = new Map();
    failures = [];
    #seen = new Set();

    add(row, answer) {
        const text = JSON.stringify(answer);
        const total = this.rows.get(row) ?? {files: 0, raw: 0, gzip: 0, twins: 0};
        this.rows.set(row, total);
        const digest = createHash('sha256').update(text).digest('hex');
        if (this.#seen.has(digest)) {
            total.twins += 1;
            return;
        }
        this.#seen.add(digest);
        const size = weigh([text]);
        for (const name of ['files', 'raw', 'gzip']) total[name] += size[name];
    }

    /** A question the backend refuses (a broker without assets, too little history) is noted and weighs nothing. */
    async ask(row, question) {
        try {
            const answer = await question();
            this.add(row, answer);
            return answer;
        } catch (error) {
            this.failures.push(`${row}: ${String(error.message).slice(0, 260)}`);
            return null;
        }
    }
}

const startOf = (demo, today, period) => ({'1W': () => demo.addDays(today, -7), '1M': () => demo.addMonths(today, -1), '3M': () => demo.addMonths(today, -3), '6M': () => demo.addMonths(today, -6), '1Y': () => demo.addMonths(today, -12), MAX: () => 'min'})[period]();

export async function weighDemo(demo, recording) {
    const {ask, captured, recordedOn: today} = recording;
    const scale = new Scale();
    const post = (url, body) => ask('POST', url, body);

    // The page's own questions, whose scope and period are then replaced: the weights are those of what it really asks.
    const asked = (url) => captured.filter((one) => one.path === url && one.status < 400 && one.body);
    const base = asked(demo.REPORT).find((one) => one.body.include_history && Array.isArray(one.body.broker_ids))?.body ?? asked(demo.REPORT)[0].body;
    const everyBroker = base.broker_ids ?? (await ask('GET', '/api/v1/brokers')).items.map((broker) => broker.id);
    const currency = base.target_currency;
    const riskShapes = [...new Map(asked('/api/v1/risk/query').map((one) => [JSON.stringify([one.body.mode, one.body.composition_policy, one.body.analytics]), one.body])).values()];
    const scopes = [{name: 'all', brokers: everyBroker}, ...everyBroker.map((id) => ({name: `broker ${id}`, brokers: [id]}))];
    const wholeEqualsShare = {};
    const lotsOf = new Map();
    /** The rolling return's window of each period, in days. */
    const windows = {};

    for (const scope of scopes) {
        const isAll = scope.name === 'all';
        say(`  weighing ${scope.name} (${scopes.indexOf(scope) + 1} of ${scopes.length})`);
        for (const period of PERIODS) {
            const range = {start: startOf(demo, today, period), end: today};
            const body = {...base, broker_ids: scope.brokers, date_range: range};
            const label = isAll ? 'tutti i broker' : 'un broker';
            const report = await scale.ask(`report, ${label}`, () => post(demo.REPORT, demo.wholeReportBody(body)));
            if (!report) continue;
            if (isAll) await scale.ask('report «Globale», tutti i broker', () => post(demo.REPORT, {...demo.wholeReportBody(body), include_history: false, include_allocation_history: false, group_by: 'asset'}));
            else {
                // The broker's page counts the broker whole; the Dashboard filtered on it counts the owner's share.
                const whole = await scale.ask('report, un broker contato intero', () => post(demo.REPORT, {...demo.wholeReportBody(body), apply_ownership_share: false}));
                const equal = (asNumbers) => differences({...report, metadata: null}, {...whole, metadata: null}, {limit: 1, asNumbers}).length === 0;
                if (whole) (wholeEqualsShare[scope.name] ??= []).push({text: equal(false), numbers: equal(true)});
            }

            const rows = [...(report.summary?.holdings ?? []), ...(report.positions_contribution?.positions ?? [])];
            const keys = rows.flatMap((row) =>
                isAll
                    ? [
                          {asset_id: row.asset_id, broker_id: row.broker_id ?? null},
                          {asset_id: row.asset_id, broker_id: null},
                      ]
                    : [{asset_id: row.asset_id, broker_id: row.broker_id ?? null}],
            );
            const positions = [...new Map(keys.map((key) => [`${key.asset_id}@${key.broker_id}`, key])).values()];
            if (positions.length > 0) await scale.ask(`serie delle posizioni, ${label}`, () => askPositions(ask, demo, {broker_ids: scope.brokers, date_range: range, target_currency: currency}, positions));
            // Under «All» the page waits for the first day, then asks these with it.
            const concrete = {start: range.start === 'min' ? (report.range?.start ?? report.history?.[0]?.date ?? demo.addMonths(today, -12)) : range.start, end: today};
            for (const dimension of DIMENSIONS) await scale.ask(`allocazione, ${label}`, () => post('/api/v1/portfolio/allocation', {broker_ids: scope.brokers, date_range: concrete, target_currency: currency, dimension, include_history: true}));
            const assets = [...new Set((report.summary?.holdings ?? []).map((row) => row.asset_id))];
            if (assets.length > 0) {
                for (const shape of riskShapes) await scale.ask(`rischio, ${label}`, () => post('/api/v1/risk/query', {...shape, scope: {...shape.scope, broker_ids: scope.brokers}, date_range: concrete}));
                await scale.ask(`rischio, ${label}`, () => post('/api/v1/risk/eligibility', {asset_ids: assets, date_range: concrete, target_currency: currency}));
            }
            if (isAll) {
                // A price, not a position: one answer per asset and period, the same for every broker. Its window follows the period.
                const preset = demo.largestCalendarReturnPresetFor(demo.calendarReturnRangeDays(concrete.start, concrete.end));
                const window_days = demo.calendarReturnWindowDays({...demo.DEFAULT_CALENDAR_RETURN_WINDOW, kind: 'preset', preset}) ?? 30;
                for (const asset_id of new Set(rows.map((row) => row.asset_id))) {
                    const signals = [{instance_id: 'asset-calendar-return', signal_code: 'ASSET_CALENDAR_ROLLING_RETURN', params: {window_days}}];
                    await scale.ask('rendimento mobile delle posizioni, per asset', () => post('/api/v1/assets/prices/query', [{asset_id, date_range: concrete, include_price: false, include_events: false, signals}]));
                }
                windows[period] = window_days;
            }
            if (period === 'MAX') lotsOf.set(scope, [...new Set(rows.map((row) => row.asset_id))]);
        }
    }

    say('  weighing the lots, the price and rate histories with six indicators, the rest');
    for (const [scope, assets] of lotsOf) {
        for (const asset of assets) {
            const question = {asset_id: asset, broker_ids: scope.brokers, target_currency: currency};
            const main = await scale.ask('lotti, per asset', () => post('/api/v1/portfolio/lots/analysis', {...question, requested_analyses: LOT_ANALYSES, matching_methods: ['FIFO', 'LIFO']}));
            const ids = [...new Set(Object.values(main?.methods ?? {}).flatMap((block) => (block?.lots ?? []).map((lot) => lot.lot_id)))].filter(Number.isInteger);
            if (ids.length === 0) continue;
            for (const method of ['FIFO', 'LIFO']) {
                await scale.ask('lotti, storia di ogni lotto', () => post('/api/v1/portfolio/lots/analysis', {...question, selected_lot_ids: ids, requested_analyses: ['VALUE_HISTORY', 'RETURN_HISTORY'], matching_methods: [method]}));
            }
        }
    }

    const signals = async (url, codes) => {
        const {items} = await ask('GET', url);
        const chosen = codes.map((code) => items.find((item) => item.signal_code === code)).filter(Boolean);
        if (chosen.length < codes.length) scale.failures.push(`${url}: ${chosen.length} indicators of ${codes.length} in the catalogue`);
        return chosen.map((item) => ({instance_id: item.signal_code.toLowerCase(), signal_code: item.signal_code, params: item.default_params ?? {}}));
    };
    // As the demo records them: the series once, each indicator alone in each period.
    const frame = {recordedOn: today, periods: [], shiftDays: 0};
    const ranges = PERIODS.map((period) => ({start: startOf(demo, today, period), end: today}));
    const histories = async (names, url, entry) => {
        const pieces = new Map(ranges.flatMap((date_range) => demo.readQuestion({method: 'POST', url, body: [{...entry, date_range}]}, frame).pieces.map((piece) => [piece.key, piece])));
        for (const {ask: question, keep} of pieces.values()) await scale.ask(question.body[0].signals ? names.indicators : names.series, async () => keep(await post(url, question.body)));
    };
    const assets = await ask('GET', '/api/v1/assets/query');
    const assetSignals = await signals('/api/v1/assets/prices/signals', INDICATORS);
    for (const asset of assets) await histories({series: 'prezzi ed eventi, tutta la storia', indicators: 'sei indicatori, per asset e periodo'}, '/api/v1/assets/prices/query', {asset_id: asset.id, include_price: true, include_events: true, signals: assetSignals});
    const routes = (await ask('GET', '/api/v1/fx/providers/routes')).items;
    const pairs = [...new Map(routes.map((route) => [`${route.base}-${route.quote}`, route])).values()];
    const fxSignals = await signals('/api/v1/fx/currencies/signals', RATE_INDICATORS);
    for (const pair of pairs) await histories({series: 'cambi, tutta la storia', indicators: 'cinque indicatori, per coppia e periodo'}, '/api/v1/fx/currencies/convert', {from_amount: {code: pair.base, amount: '1'}, to: pair.quote, signals: fxSignals});

    const counted = new Set([demo.REPORT, demo.POSITIONS, '/api/v1/portfolio/allocation', '/api/v1/risk/query', '/api/v1/risk/eligibility', '/api/v1/portfolio/lots/analysis', '/api/v1/assets/prices/query']);
    for (const [key, answer] of Object.entries(recording.answers)) if (!counted.has(key.split(' ')[1])) scale.add('tutto il resto che la Dashboard legge', answer);

    const rows = Object.fromEntries(scale.rows);
    const answersTotal = Object.values(rows).reduce((sum, row) => ({files: sum.files + row.files, raw: sum.raw + row.raw, gzip: sum.gzip + row.gzip}), {files: 0, raw: 0, gzip: 0});
    const app = weighFolder(path.join(FRONTEND, 'build'));
    return {
        brokers: everyBroker.length,
        windows,
        assets: assets.length,
        pairs: pairs.length,
        rows,
        answersTotal,
        app,
        total: {files: answersTotal.files + app.files, raw: answersTotal.raw + app.raw, gzip: answersTotal.gzip + app.gzip},
        wholeEqualsShare: Object.fromEntries(Object.entries(wholeEqualsShare).map(([name, equal]) => [name, {text: equal.every((one) => one.text), numbers: equal.every((one) => one.numbers)}])),
        failures: scale.failures,
    };
}

/** Every file but the source maps, which the demo does not publish. */
function weighFolder(folder) {
    if (!existsSync(folder)) throw new Error(`${folder} is missing: build the frontend first`);
    const total = {files: 0, raw: 0, gzip: 0};
    for (const entry of readdirSync(folder, {recursive: true, withFileTypes: true})) {
        if (!entry.isFile() || entry.name.endsWith('.map')) continue;
        const size = weigh([readFileSync(path.join(entry.parentPath, entry.name))]);
        for (const name of ['files', 'raw', 'gzip']) total[name] += size[name];
    }
    return total;
}
