/**
 * Two answers recorded whole and given in part: the lots of an asset, and what the planners copy from the portfolio.
 *
 * The page asks them in countless combinations (the lots ticked, the assets and brokers of a draft) and every row of the
 * answer belongs to one lot, one asset or one broker: the rows asked are chosen, none is computed.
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
    const answer = recorded as Record<string, Row[]> & {snapshot: Json};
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
        snapshot: {...answer.snapshot, requested_sections: sections},
        ...Object.fromEntries(SOURCE_SECTIONS.map((section) => [section, rowsOf(section)])),
        issues: answer.issues.filter(({path}) => {
            const {section, entity_id} = path as {section?: string; entity_id?: string};
            return section === undefined || (sections.includes(section) && inScope(entity_id));
        }),
    };
}
