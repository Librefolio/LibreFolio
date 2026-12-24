/**
 * @vitest-environment node
 *
 * What the prompt prints of the positions linked to a currency pair whose value is not known.
 *
 * WHAT IS UNDER TEST. The backend writes `unvalued_positions` (empty), its text and the count of each currency (`null`) also
 * when every position has a value. Then the prompt must be, byte for byte, the one of a payload without those keys. With
 * such a position it names it, says why, and prints the totals of its currency as `null`, which reads as unavailable; of
 * the other currency, where none is missing, it says nothing.
 *
 * The rows always have an amount that is `null` for another reason, so a renderer that hid every `null` would not pass. Ids
 * are distinctive numbers, amounts invented. The wording of the text is the backend's: here it is a placeholder. What the
 * backend writes, and when, is tested in `test_ai_export_fx_unvalued_positions.py`.
 */
import {describe, expect, it} from 'vitest';

import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

type Payload = Readonly<Record<string, unknown>>;
type Leg = 'base' | 'quote';

const COMPONENT = 'fx.exposure_base_quote';
const FALLBACK = 'PAYLOAD YAML FALLBACK';
const VALUED_ID = 6671;
const UNVALUED_ID = 6672;
const SECOND_UNVALUED_ID = 6673;
const BROKER_ID = 6674;
const SECOND_BROKER_ID = 6675;
const TEXT = 'Placeholder text: why these positions have no amount.';
const CURRENCY: Record<Leg, string> = {base: 'USD', quote: 'EUR'};
const directory = {
    assets: [
        {asset_id: VALUED_ID, display_name: 'Valued ETF'},
        {asset_id: UNVALUED_ID, display_name: 'Unknown Share'},
        {asset_id: SECOND_UNVALUED_ID, display_name: 'Unknown Fund'},
    ],
    brokers: [
        {broker_id: BROKER_ID, display_name: 'First Broker'},
        {broker_id: SECOND_BROKER_ID, display_name: 'Second Broker'},
    ],
    fx_pairs: [],
};

const CONVERSION = {basis: 'engine_valuation', direction: null, requested_date: '2025-03-31', effective_date: '2025-03-31', is_backward_filled: false};
/** Null because it is unavailable: no honest amount in the currency of the position. */
const ROWS = [
    {kind: 'position', linkage: 'trading_currency', linked_currency: 'USD', native_amount: null, target_amount: '1280', conversion: CONVERSION, valuation_source: 'MARKET_PRICE', asset_id: VALUED_ID, broker_id: BROKER_ID},
    {kind: 'position', linkage: 'trading_currency', linked_currency: 'EUR', native_amount: null, target_amount: '4100', conversion: CONVERSION, valuation_source: 'MARKET_PRICE', asset_id: VALUED_ID, broker_id: BROKER_ID},
];

const leg = (role: Leg, amount: string): Payload => ({currency: CURRENCY[role], role, row_count: 1, cash_row_count: 0, position_row_count: 1, net_target_amount: amount, gross_target_amount: amount, has_direct_exposure: true});
/** As if the export knew nothing of positions without a value. */
const SUMMARY = {base_currency: 'USD', quote_currency: 'EUR', target_currency: 'EUR', total_row_count: 2, base: leg('base', '1280'), quote: leg('quote', '4100'), has_direct_base_exposure: true, has_direct_quote_exposure: true, has_any_direct_exposure: true};
const HEAD = {base_currency: 'USD', quote_currency: 'EUR', target_currency: 'EUR', as_of: '2025-03-31', broker_scope: []};
const WITHOUT_THE_FIELDS: Payload = {...HEAD, rows: ROWS, summary: SUMMARY};

const item = (asset_id: number, role: Leg, broker_id: number | null = BROKER_ID) => ({linkage: 'trading_currency', linked_currency: CURRENCY[role], asset_id, broker_id});

/** The payload with the new fields where the backend puts them. `unknown`: the positions without a value of each currency. */
function withFields(unknown: {readonly [role in Leg]?: readonly Payload[]}, rows: readonly Payload[] = ROWS): Payload {
    const legWith = (role: Leg) => {
        const {currency, role: name, row_count, cash_row_count, position_row_count, ...rest} = SUMMARY[role];
        const count = unknown[role]?.length ?? null;
        return {currency, role: name, row_count, cash_row_count, position_row_count, unvalued_position_count: count, ...rest, ...(count === null ? {} : {net_target_amount: null, gross_target_amount: null})};
    };
    const items = [...(unknown.base ?? []), ...(unknown.quote ?? [])];
    return {...HEAD, rows, unvalued_positions: items, unvalued_positions_semantics: items.length ? TEXT : null, summary: {...SUMMARY, base: legWith('base'), quote: legWith('quote')}};
}

function render(payload: Payload): string {
    const section = {component_id: COMPONENT, component_version: 2, schema_id: COMPONENT, schema_version: 1, payload};
    return renderSnapshotDataText([section], {kind: 'fx', base_currency: 'USD', quote_currency: 'EUR'}, directory).content;
}

/** The pipe table under `title`, as header-keyed rows. */
function table(content: string, title: string): Record<string, string>[] {
    const lines = content.split('\n');
    const start = lines.indexOf(title);
    expect(start, `a "${title}" line`).toBeGreaterThanOrEqual(0);
    const body: string[][] = [];
    for (let next = start + 1; lines[next]?.startsWith('|'); next += 1) body.push(lines[next].slice(1, -1).split('|'));
    const [header, ...rows] = body;
    return rows.map((cells) => Object.fromEntries(header.map((column, index) => [column, cells[index]])));
}

/** The single values: field -> what is printed. */
function summary(content: string): Record<string, string> {
    return Object.fromEntries(table(content, 'SUMMARY').map((row) => [row.field, row.value]));
}

/** The ref (`A1`, `B2`) the entity directory gives an asset or a broker. */
function ref(content: string, letter: 'A' | 'B', name: string): string {
    const found = content
        .split('\n')
        .find((line) => line.includes(name) && new RegExp(`\\b${letter}\\d+\\b`).test(line))
        ?.match(new RegExp(`\\b${letter}\\d+\\b`))?.[0];
    expect(found, `a ref for ${name} in the directory`).toBeDefined();
    return found as string;
}

describe('with every value known the prompt is the one of a payload without the fields', () => {
    it('prints neither a null field nor the empty list nor their names', () => {
        const without = render(WITHOUT_THE_FIELDS);

        // The rendering compared is a real one, and what is null for another reason is still said.
        expect(without).not.toContain(FALLBACK);
        expect(table(without, 'TABLE rows')).toHaveLength(2);
        expect(without).toMatch(/^omitted_null_columns=.*\bnative_amount\b/m);
        expect(summary(without)).toMatchObject({'summary.base.net_target_amount': '1280', 'summary.quote.net_target_amount': '4100'});

        expect(render(withFields({}))).toBe(without);
    });

    it('also when no row is there', () => {
        const empty = {...WITHOUT_THE_FIELDS, rows: []};
        expect(render(empty)).not.toContain(FALLBACK);

        expect(render(withFields({}, []))).toBe(render(empty));
    });
});

describe.each([
    {known: 'quote', unknown: 'base', amount: '4100'},
    {known: 'base', unknown: 'quote', amount: '1280'},
] as const)('with a position of the $unknown currency nobody can value', ({known, unknown, amount}) => {
    const content = render(withFields({[unknown]: [item(UNVALUED_ID, unknown)]}));

    it('lists it by its public references', () => {
        expect(content).not.toContain(FALLBACK);
        const rows = table(content, 'TABLE unvalued_positions');
        expect(rows).toHaveLength(1);
        expect(rows[0]).toMatchObject({asset_ref: ref(content, 'A', 'Unknown Share'), broker_ref: ref(content, 'B', 'First Broker'), linked_currency: CURRENCY[unknown], linkage: 'trading_currency'});
        for (const id of [UNVALUED_ID, VALUED_ID, BROKER_ID]) expect(content).not.toContain(String(id));
    });

    it('prints the text, the count and the unknown totals of its currency', () => {
        expect(summary(content)).toMatchObject({
            unvalued_positions_semantics: TEXT,
            [`summary.${unknown}.unvalued_position_count`]: '1',
            [`summary.${unknown}.net_target_amount`]: 'null',
            [`summary.${unknown}.gross_target_amount`]: 'null',
        });
    });

    it('keeps the totals of the other currency and says nothing of a count there', () => {
        const printed = summary(content);
        expect(printed).toMatchObject({[`summary.${known}.net_target_amount`]: amount, [`summary.${known}.gross_target_amount`]: amount});
        expect(content).not.toContain(`summary.${known}.unvalued_position_count`);
    });
});

it('gives each of several positions its own row, at its own broker', () => {
    const content = render(withFields({base: [item(UNVALUED_ID, 'base')], quote: [item(UNVALUED_ID, 'quote', SECOND_BROKER_ID), item(SECOND_UNVALUED_ID, 'quote')]}));

    const [share, fund] = [ref(content, 'A', 'Unknown Share'), ref(content, 'A', 'Unknown Fund')];
    const [first, second] = [ref(content, 'B', 'First Broker'), ref(content, 'B', 'Second Broker')];
    expect(table(content, 'TABLE unvalued_positions').map((row) => [row.asset_ref, row.broker_ref, row.linked_currency])).toEqual([
        [share, first, 'USD'],
        [share, second, 'EUR'],
        [fund, first, 'EUR'],
    ]);
    expect(summary(content)).toMatchObject({'summary.base.unvalued_position_count': '1', 'summary.quote.unvalued_position_count': '2'});
});
