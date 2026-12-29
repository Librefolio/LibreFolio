/**
 * Answers recorded once and given in part: the lots of an asset, what the planners copy from the portfolio, the risk
 * laboratory's analyses of a set of assets and what it says of each one's prices, the bars by year beside their indexes, and
 * the comparison with an index.
 *
 * The page asks them in countless combinations (the lots ticked, the assets and brokers of a draft, the assets chosen) and
 * every row of the answer belongs to one lot, one asset or one broker: the rows asked are chosen, none is computed.
 *
 * @module features/demo/demoParts
 */

import type {Json} from './demoKey';

export const LOTS = '/api/v1/portfolio/lots/analysis';
export const PLANNER_SOURCE = '/api/v1/portfolio/allocation-source';

type Row = Json;

// ---------------------------------------------------------------------------
// The lots
// ---------------------------------------------------------------------------

/** Each analysis with the fields it fills: beside the methods, or inside each one. */
const LOT_ANALYSES: Readonly<Record<string, readonly string[]>> = {
    LOT_SUMMARY: ['lots', 'reward_lot_groups'],
    GANTT_TOPOLOGY: ['gantt_segments'],
    EVENT_HISTORY: ['lot_events'],
    VALUE_HISTORY: ['value_history'],
    RETURN_HISTORY: ['return_history'],
    MARKET_PRICE_HISTORY: ['market_price_history'],
    BROKER_WAC_HISTORY: ['broker_wac_history'],
    CUMULATIVE_WAC_HISTORY: ['cumulative_wac_history'],
    INCOME_EVENTS: ['income_events'],
};
const LOT_METHODS = ['FIFO', 'LIFO'];
/** What a lots question may differ in and still have the same recorded answer. */
export const LOT_CHOICES = ['selected_lot_ids', 'requested_analyses', 'matching_methods'];

/** The lots question with every lot, analysis and method: what the recorder asks, once per asset, scope and period. */
export const wholeLotsBody = (body: Json): Json => ({...body, selected_lot_ids: undefined, requested_analyses: Object.keys(LOT_ANALYSES), matching_methods: LOT_METHODS});

/** The groups of rewards are sums over their lots: cut to some of them, they would say another figure. */
const SUMS_OF_LOTS = 'reward_lot_groups';

export function cutLots(recorded: unknown, body: Json): unknown {
    const answer = recorded as Json & {methods: Record<string, Json>};
    const analyses = body.requested_analyses as string[];
    const methods = (body.matching_methods ?? ['FIFO']) as string[];
    const chosen = (body.selected_lot_ids ?? null) as number[] | null;
    if (!Array.isArray(analyses) || analyses.some((name) => !Object.hasOwn(LOT_ANALYSES, name)) || methods.some((name) => !answer.methods[name])) return null;
    const known = new Set(Object.values(answer.methods).flatMap(({lots}) => ((lots ?? []) as Row[]).map(({lot_id}) => lot_id)));
    if (chosen?.some((id) => !known.has(id))) return null;
    if (chosen && analyses.includes('LOT_SUMMARY')) return null;

    const asked = new Set(analyses.flatMap((name) => LOT_ANALYSES[name]));
    const fields = new Set(Object.values(LOT_ANALYSES).flat());
    const ofChosen = (value: unknown) => (chosen && Array.isArray(value) ? value.filter((row: Row) => row.lot_id === undefined || chosen.includes(row.lot_id as number)) : value);
    const only = (part: Json): Json => Object.fromEntries(Object.entries(part).map(([name, value]) => [name, !fields.has(name) ? value : asked.has(name) ? ofChosen(value) : null]));
    return {
        ...only(answer),
        calculation_metadata: {...(answer.calculation_metadata as Json), selected_lot_ids: chosen, requested_analyses: analyses, matching_methods: methods},
        methods: Object.fromEntries(methods.map((name) => [name, only(answer.methods[name])])),
    };
}

// ---------------------------------------------------------------------------
// What the planners copy
// ---------------------------------------------------------------------------

/** The sections whose rows stand on their own. The weights of today depend on the assets asked: they are a question apart. */
const SOURCE_SECTIONS = ['assets', 'brokers', 'holdings', 'cash_balances', 'prices', 'classifications', 'wac_contexts', 'fx_quotes'];
/** Which sections bring a record of where the rows come from (`_build_planner_provenance`); any other record is always there. */
const SOURCE_RECORDS: Readonly<Record<string, readonly string[]>> = {
    'source:market-data': ['assets', 'prices', 'classifications'],
    'source:broker-domain': ['brokers'],
    'source:saved-fx': ['fx_quotes', 'wac_contexts'],
    'source:runtime-wac': ['wac_contexts'],
};
export const SOURCE_CHOICES = ['requested_sections', 'broker_ids', 'asset_ids', 'fx_pairs'];

/** Whether a planner question can be cut from the recorded whole. */
export const isSourceCut = (body: Json): boolean => Array.isArray(body.requested_sections) && body.requested_sections.every((name) => SOURCE_SECTIONS.includes(name as string));

/** The planner question with every section and asset: the recorder adds every broker and every pair. */
export const wholeSourceBody = (body: Json, broker_ids: number[], fx_pairs: string[]): Json => ({...body, requested_sections: SOURCE_SECTIONS, broker_ids, asset_ids: null, fx_pairs});

/** The asset, broker and pair a row or an issue speaks of, from its ids: `holding:asset:3:broker:1`, `fx:EUR/USD:…`. */
const ASSET = /(?:^|:)asset:(\d+)/;
const BROKER = /(?:^|:)broker:(\d+)/;
const PAIR = /^fx:([A-Z]{3}\/[A-Z]{3}):/;

export function cutSource(recorded: unknown, body: Json): unknown {
    const answer = recorded as Record<string, Row[]>;
    const sections = body.requested_sections as string[];
    const brokers = new Set(body.broker_ids as number[]);
    const pairs = new Set(body.fx_pairs as string[]);
    const everyAsset = body.asset_ids === null;
    const held = new Set(answer.holdings.filter((row) => brokers.has(Number(BROKER.exec(row.broker_id as string)?.[1]))).map((row) => row.asset_id));
    // As the route does: with no asset named, the active ones and those held in the brokers asked.
    const assets = new Set(everyAsset ? answer.assets.filter((row) => row.active === true || held.has(row.asset_id)).map((row) => row.source_asset_id as number) : (body.asset_ids as number[]));

    const has = (rows: Row[], field: string, wanted: Iterable<unknown>) => [...wanted].every((one) => rows.some((row) => row[field] === one));
    if (!has(answer.brokers, 'source_broker_id', brokers) || !has(answer.assets, 'source_asset_id', assets) || !has(answer.fx_quotes, 'pair', pairs)) return null;

    const inScope = (...ids: unknown[]) => {
        const text = ids.filter((id) => typeof id === 'string') as string[];
        const named = (pattern: RegExp) => text.map((id) => pattern.exec(id)?.[1]).find((found) => found !== undefined);
        const [asset, broker, pair] = [named(ASSET), named(BROKER), named(PAIR)];
        return (asset === undefined || assets.has(Number(asset))) && (broker === undefined || brokers.has(Number(broker))) && (pair === undefined || pairs.has(pair));
    };
    const rowsOf = (section: string) => (sections.includes(section) ? answer[section].filter((row) => inScope(row.asset_id, row.broker_id, row.fx_quote_id)) : []);
    return {
        ...answer,
        provenance: answer.provenance.filter(({provenance_id}) => SOURCE_RECORDS[provenance_id as string]?.some((name) => sections.includes(name)) ?? true),
        ...Object.fromEntries(SOURCE_SECTIONS.map((section) => [section, rowsOf(section)])),
        issues: answer.issues.filter(({path}) => {
            const {section, entity_id} = path as {section?: string; entity_id?: string};
            return section === undefined || (sections.includes(section) && inScope(entity_id));
        }),
    };
}

// ---------------------------------------------------------------------------
// The risk laboratory
// ---------------------------------------------------------------------------

/** The analyses with one row for each asset of a set. Any other says something of the set as a whole: it cannot be cut. */
const SET_ROWS: ReadonlySet<string> = new Set(['correlation', 'asset_set_kpi', 'asset_set_var', 'asset_set_drawdown', 'asset_set_risk_return', 'asset_set_comparison', 'trajectory_positions', 'trajectory_ratios', 'trajectory_benchmark']);

/** Whether every analysis asked can be cut to some assets of a recorded set. Of the stresses, the replay of a crisis can. */
export const isSetCut = (analytics: unknown): boolean => Array.isArray(analytics) && analytics.every(({analytic_code, parameters}: Json) => SET_ROWS.has(analytic_code as string) || (analytic_code === 'stress' && (parameters as Json | undefined)?.method === 'historical_replay'));

const SET_REFERENCE = 'asset_set:';
const assetId = (row: Row) => row.asset_id as number;

/** The set a recorded answer was asked for, as its results say it. */
function recordedSet(items: Row[]): number[] | null {
    const reference = items.map(({metadata}) => (metadata as Json | null | undefined)?.scope_reference).find((found) => typeof found === 'string' && found.startsWith(SET_REFERENCE));
    return reference === undefined ? null : (reference as string).slice(SET_REFERENCE.length).split(',').map(Number);
}

interface SetChoice {
    chosen: ReadonlySet<number>;
    /** The chosen ones and the indexes of comparison: what may be named. An index is never cut. */
    named: ReadonlySet<number>;
    /** The names of the assets, to say a list of them again; empty when the recording has no list. */
    names: ReadonlyMap<number, string>;
}

/** A warning about the chosen assets only; null when it was about others. */
function cutWarning(warning: Row, {named, names}: SetChoice): Row | null {
    const details = (warning.details ?? {}) as Json;
    const single = details.asset_ids === undefined && typeof details.asset_id === 'number';
    const ids = single ? [details.asset_id as number] : ((details.asset_ids ?? []) as number[]);
    const kept = ids.filter((id) => named.has(id));
    if (kept.length === ids.length) return warning;
    if (kept.length === 0) return null;
    const params = warning.message_params as Json | undefined;
    const cut = {...warning, details: {...details, asset_ids: kept}};
    if (params?.names === undefined) return cut;
    // The sentence lists the names in one text, and a name may hold a comma: it is written again, or not shown at all.
    if (!kept.every((id) => names.has(id))) return null;
    return {...cut, message_params: {...params, names: kept.map((id) => names.get(id)).join(', '), count: kept.length}};
}

/** A data issue about assets, for the chosen ones only; null when it was about others. An issue of a pair stays. */
function cutIssue(issue: Row, {named}: SetChoice): Row | null {
    const ids = (issue.affected_asset_ids ?? []) as number[];
    const kept = ids.filter((id) => named.has(id));
    if (kept.length === ids.length) return issue;
    if (kept.length === 0) return null;
    const names = issue.affected_asset_names as string[] | undefined;
    const params = issue.message_params as Json | undefined;
    return {
        ...issue,
        affected_asset_ids: kept,
        ...(names ? {affected_asset_names: names.filter((_name, index) => named.has(ids[index]))} : {}),
        ...(issue.count === undefined || issue.count === null ? {} : {count: kept.length}),
        ...(params?.count === undefined ? {} : {message_params: {...params, count: kept.length}}),
        // An action that opens one asset opens one of those left.
        ...(issue.cta_target === String(ids[0]) ? {cta_target: String(kept[0])} : {}),
    };
}

function cutOutput(output: Json, {chosen, named}: SetChoice): Json {
    const rows = (list: unknown) => (list as Row[]).filter((row) => chosen.has(assetId(row)));
    if (Array.isArray(output.asset_ids)) {
        const cells = (output.cells as Row[]).filter(({row_asset_id, column_asset_id}) => chosen.has(row_asset_id as number) && chosen.has(column_asset_id as number));
        return {...output, asset_ids: (output.asset_ids as number[]).filter((id) => chosen.has(id)), cells};
    }
    if (output.items) return {...output, items: rows(output.items)};
    if (output.impacts) return {...output, impacts: rows(output.impacts)};
    if (output.subjects) {
        const subjects = Object.entries(output.subjects as Record<string, Json>).flatMap(([name, subject]) => {
            const id = Number(name.slice(name.indexOf(':') + 1));
            if (!named.has(id)) return [];
            // An index outside the set is said to be one, as the backend does: the page draws it even so.
            return [[name, chosen.has(id) || subject.role === undefined ? subject : {...subject, role: 'benchmark'}]];
        });
        return {...output, subjects: Object.fromEntries(subjects)};
    }
    return output;
}

/**
 * What a replay says it left out: in its audit when it ran, in the error's own details when no asset was left. Rows and
 * ids of the assets asked, and a shorter window only while it brings one of them back.
 */
function cutExclusions(block: Json, {named}: SetChoice): Json {
    const cut = {...block};
    for (const field of ['asset_ids', 'excluded_asset_ids', 'suggested_range_recovers']) {
        if (block[field]) cut[field] = (block[field] as number[]).filter((id) => named.has(id));
    }
    for (const field of ['excluded_assets', 'proxy_assets']) {
        if (block[field]) cut[field] = (block[field] as Row[]).filter((row) => named.has(assetId(row)));
    }
    if (block.suggested_range && (cut.suggested_range_recovers as number[] | undefined)?.length === 0) cut.suggested_range = null;
    return cut;
}

function cutMetadata(metadata: Json, choice: SetChoice): Json {
    const audit = metadata.historical_replay_audit as Json | null | undefined;
    return {
        ...metadata,
        ...(metadata.scope_reference === undefined ? {} : {scope_reference: `${SET_REFERENCE}${[...choice.chosen].join()}`}),
        ...(metadata.excluded_assets ? {excluded_assets: (metadata.excluded_assets as Row[]).filter((row) => choice.named.has(assetId(row)))} : {}),
        ...(audit ? {historical_replay_audit: cutExclusions(audit, choice)} : {}),
    };
}

function cutResult(result: Row, choice: SetChoice): Row {
    const {output, metadata, data_quality, error, warnings} = result as Record<string, Json | null | undefined> & {warnings?: Row[]};
    const present = <T>(list: Array<T | null>) => list.filter((one): one is T => one !== null);
    return {
        ...result,
        ...(output ? {output: cutOutput(output, choice)} : {}),
        ...(metadata ? {metadata: cutMetadata(metadata, choice)} : {}),
        ...(warnings ? {warnings: present(warnings.map((one) => cutWarning(one, choice)))} : {}),
        ...(data_quality?.issues ? {data_quality: {...data_quality, issues: present((data_quality.issues as Row[]).map((one) => cutIssue(one, choice)))}} : {}),
        ...(error?.details ? {error: {...error, details: cutExclusions(error.details as Json, choice)}} : {}),
    };
}

/**
 * The analyses of a set, cut from a recorded answer of another one to the assets asked. `assetList` is the recorded list
 * of the assets, read for their names. Null when no asset asked is in the recording's matrix: it cannot be empty.
 */
export function cutSet(recorded: unknown, body: Json, assetList: unknown): unknown {
    const answer = recorded as Json & {items: Row[]};
    const asked = (body.scope as Json).asset_ids as number[];
    const chosen = new Set(asked);
    const before = recordedSet(answer.items);
    // The set recorded is given as it is.
    if (before !== null && before.length === chosen.size && before.every((id) => chosen.has(id))) return recorded;
    const indexes = (body.analytics as Json[]).map(({parameters}) => (parameters as Json | undefined)?.comparison_asset_id).filter((id) => typeof id === 'number') as number[];
    const names = new Map(((assetList ?? []) as Row[]).map(({id, display_name}) => [id as number, display_name as string]));
    const items = answer.items.map((result) => cutResult(result, {chosen, named: new Set([...asked, ...indexes]), names}));
    const emptyMatrix = items.some(({output}) => (output as Json | null | undefined)?.asset_ids !== undefined && ((output as Json).asset_ids as number[]).length === 0);
    return emptyMatrix ? null : {...answer, items};
}

/**
 * Whether each asset can be measured over a period, cut from the answer of a larger set. An asset's row never depends on the
 * others. The two periods beside the rows are the set's own: another set has none, which the page takes for «no advice».
 */
export function cutEligibility(recorded: unknown, body: Json): unknown {
    const answer = recorded as Json & {items: Row[]};
    const asked = [...new Set(body.asset_ids as number[])];
    const rows = new Map(answer.items.map((row) => [assetId(row), row]));
    if (!asked.every((id) => rows.has(id))) return null;
    if (asked.length === rows.size) return recorded;
    return {...answer, items: asked.map((id) => rows.get(id)), common_range: null, suggested_range: null};
}

// ---------------------------------------------------------------------------
// The bars by year
// ---------------------------------------------------------------------------

const YEARLY = 'yearly_returns';
/** As the route: no more indexes than these in one question. */
const MAX_INDEXES = 20;
const indexesOf = (body: Json): number[] => ((body.analytics as Json[])[0].parameters as {benchmark_asset_ids?: number[]} | undefined)?.benchmark_asset_ids ?? [];

/** Whether the bars by year are all that is asked. The page asks the indexes it misses at that moment, in any combination. */
export const isYearlyCut = (body: Json): boolean => Array.isArray(body.analytics) && body.analytics.length === 1 && body.analytics[0].analytic_code === YEARLY;

const withParameters = (body: Json, change: (parameters: Json) => Json): Json => {
    const [analytic] = body.analytics as Json[];
    return {...body, analytics: [{...analytic, parameters: change((analytic.parameters ?? {}) as Json)}]};
};

/** The question without its indexes. The portfolio stays: without it the observations and the coverage change too. */
export const yearlyName = (body: Json): Json => withParameters(body, ({benchmark_asset_ids: _indexes, ...left}) => left);

/**
 * The question of the indexes alone. A page that knows them asks all at once; one that hears of them after the portfolio's
 * answer asks only them, so which one a visit asks is chance.
 */
export const yearlyAlone = (body: Json): Json => withParameters(body, (parameters) => ({...parameters, include_portfolio: false}));

/** The question with every index that can be chosen. */
export function wholeYearlyBody(body: Json, benchmark_asset_ids: number[]): Json {
    if (benchmark_asset_ids.length > MAX_INDEXES) throw new Error(`The bars by year take ${MAX_INDEXES} indexes at a time, and ${benchmark_asset_ids.length} can be chosen: record them in groups`);
    return withParameters(body, (parameters) => ({...parameters, benchmark_asset_ids}));
}

/** The bars with the rows of the indexes asked: each index is read on its own, whatever stands beside it. */
export function cutYearly(recorded: unknown, body: Json): unknown {
    const answer = recorded as Json & {items: Row[]};
    const asked = indexesOf(body);
    const [result] = answer.items;
    const output = result.output as (Json & {benchmarks: Row[]}) | null | undefined;
    if (!output) return recorded;
    const benchmarks = asked.map((id) => output.benchmarks.find((row) => assetId(row) === id));
    if (benchmarks.includes(undefined)) return null;
    // What is said of the portfolio stays, even when it names an asset that is an index too.
    const others = new Set(output.benchmarks.map(assetId).filter((id) => !asked.includes(id)));
    const metadata = result.metadata as Json;
    const warnings = result.warnings as Row[] | undefined;
    const ofOthers = (warning: Row) => warning.code === 'assets_excluded' && ((warning.details as {asset_ids?: number[]} | undefined)?.asset_ids ?? []).every((id) => others.has(id));
    return {
        ...answer,
        items: [
            {
                ...result,
                output: {...output, benchmarks},
                metadata: {...metadata, params: {...(metadata.params as Json), benchmark_asset_ids: asked}, excluded_assets: (metadata.excluded_assets as Row[]).filter((row) => !others.has(assetId(row)))},
                ...(warnings ? {warnings: warnings.filter((warning) => !ofOthers(warning))} : {}),
            },
        ],
    };
}

// ---------------------------------------------------------------------------
// The comparison with an index
// ---------------------------------------------------------------------------

const COMPARISON = 'comparison';

/** Whether the comparison with one index is all that is asked: the app has one index for all its pages, and any can be chosen. */
export const isComparisonCut = (body: Json): boolean => Array.isArray(body.analytics) && body.analytics.length === 1 && body.analytics[0].analytic_code === COMPARISON;

/** The question without its index. */
export const comparisonName = (body: Json): Json => withParameters(body, ({comparison_asset_id: _index, ...left}) => left);

/** The question with every index that can be chosen, each named after itself. Never sent as it is: see `splitComparisons`. */
export function wholeComparisonBody(body: Json, indexes: number[]): Json {
    const [analytic] = body.analytics as Json[];
    return {...body, analytics: indexes.map((index) => ({...analytic, instance_id: String(index), parameters: {...(analytic.parameters as Json), comparison_asset_id: index}}))};
}

/**
 * The questions the recorder sends for `wholeComparisonBody`, one index each; null for any other body. The backend reads
 * all the assets of a request on the days they share: beside an index that begins later, the others have other figures.
 */
export function splitComparisons(body: Json): Json[] | null {
    const analytics = body.analytics as Json[] | undefined;
    return Array.isArray(analytics) && analytics.length > 0 && analytics.every(({analytic_code}) => analytic_code === COMPARISON) ? analytics.map((analytic) => ({...body, analytics: [analytic]})) : null;
}

/** Their answers in one, as it is recorded; no items when no index can be measured. */
export const joinComparisons = (answers: unknown[]): unknown => ({...(answers[0] as Json | undefined), items: answers.flatMap((answer) => (answer as {items: Row[]}).items)});

export function cutComparison(recorded: unknown, body: Json): unknown {
    const [{instance_id, parameters}] = body.analytics as Json[];
    const item = (recorded as {items: Row[]}).items.find((one) => one.instance_id === String((parameters as Json).comparison_asset_id));
    return item === undefined ? null : {...(recorded as Json), items: [{...item, instance_id}]};
}
