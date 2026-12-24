/**
 * @vitest-environment node
 *
 * SH-6 (release 1.5): what the prompt prints of positions sold short.
 *
 * WHAT IS UNDER TEST. The backend writes the fields about shorts (`direction` on the rows, `short_positions`,
 * `short_position_count` and the two texts) as `null` while the export holds no short. Then the prompt must be, byte for
 * byte, the one of a payload without those keys: no line, no column, no name on an `omitted_null_columns` line. With a
 * short they are all printed, and a value nobody knows is still `null`, which reads as unavailable.
 *
 * Every payload has a column and a single value that are `null` for another reason, so a renderer that hid every `null`
 * would not pass. Ids are distinctive numbers, amounts invented. The wording of the texts is the backend's: here they are
 * placeholders. What the backend writes, and when, is tested in `test_ai_export_short_positions.py`.
 */
import {describe, expect, it} from 'vitest';

import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

type Payload = Readonly<Record<string, unknown>>;

const FALLBACK = 'PAYLOAD YAML FALLBACK';
const OMITTED = 'omitted_null_columns=';
const OWNED_ID = 5571;
const SHORTED_ID = 5572;
const BROKER_ID = 5573;
const TEXT = 'Placeholder text: what a row with direction SHORT is.';
const directory = {
    assets: [
        {asset_id: OWNED_ID, display_name: 'Owned ETF'},
        {asset_id: SHORTED_ID, display_name: 'Shorted Share'},
    ],
    brokers: [{broker_id: BROKER_ID, display_name: 'First Broker'}],
    fx_pairs: [],
};

const eur = (amount: string) => ({code: 'EUR', amount});
const pair = (fifo: unknown, lifo: unknown = fifo) => ({fifo, lifo});
const eurPair = (amount: string) => ({code: 'EUR', fifo: amount, lifo: amount});

/** Null because it is unavailable: a single value of every payload and a column of every table. */
const UNAVAILABLE = {unavailable_metric: null};
const OWNED = {...UNAVAILABLE, asset_id: OWNED_ID, asset_name: 'Owned ETF', broker_id: BROKER_ID, broker_name: 'First Broker'};
const SHORTED = {...UNAVAILABLE, asset_id: SHORTED_ID, asset_name: 'Shorted Share', broker_id: BROKER_ID, broker_name: 'First Broker'};
const POSITIONS = [
    {...OWNED, quantity: '20', current_value: eur('2000'), nav_weight_percent: '50'},
    {...SHORTED, quantity: '-10', current_value: eur('-500'), nav_weight_percent: '-12.5'},
];
const CONTRIBUTORS = [
    {...OWNED, period_pnl: eur('200'), is_fully_sold: false},
    {...SHORTED, period_pnl: eur('-20'), is_fully_sold: false},
];
const LOT_SUMMARIES = [
    {...UNAVAILABLE, asset_id: OWNED_ID, asset_name: 'Owned ETF', original_quantity: '20', original_cost: eur('1800'), residual_cost_basis: eurPair('1800')},
    {...UNAVAILABLE, asset_id: SHORTED_ID, asset_name: 'Shorted Share', original_quantity: '10', original_cost: eur('480'), residual_cost_basis: eurPair('480')},
];
/** Two brokers' rows of the one asset an asset export is about. */
const AT_TWO_BROKERS = [
    {...UNAVAILABLE, broker_id: BROKER_ID, broker_name: 'First Broker', quantity: '10'},
    {...UNAVAILABLE, broker_id: BROKER_ID, broker_name: 'First Broker', quantity: '-5'},
];
const COVERAGE = {valued_market_value: eur('3000'), position_count: 2, covered_position_count: 2, unknown_position_count: 0};

/** A component of the contract, its payload as if the export knew nothing of shorts, and where each new field goes. */
interface Component {
    readonly id: string;
    readonly version: number;
    readonly payload: Payload;
    /** The field of the payload whose rows gain a `direction`. */
    readonly rows?: string;
    /** The text field of the payload. */
    readonly text?: 'short_positions_semantics' | 'short_lots_semantics';
    /** Whether it carries `short_positions` and the count in `currency_coverage`. */
    readonly allocations?: boolean;
}

const COMPONENTS: readonly Component[] = [
    {id: 'portfolio.positions', version: 3, rows: 'positions', payload: {...UNAVAILABLE, position_count: 2, positions: POSITIONS}},
    {id: 'portfolio.performance', version: 2, rows: 'contributors', payload: {...UNAVAILABLE, contributor_count: 2, contributors: CONTRIBUTORS}},
    {id: 'portfolio.allocations_cash', version: 4, allocations: true, text: 'short_positions_semantics', payload: {...UNAVAILABLE, by_currency: [{currency: 'EUR', amount: eur('3000'), percent: '120', ...UNAVAILABLE}], currency_coverage: COVERAGE, position_count: 3}},
    {id: 'portfolio.fifo_summary', version: 5, rows: 'assets', text: 'short_lots_semantics', payload: {...UNAVAILABLE, matching_methods: ['FIFO', 'LIFO'], asset_count: 2, assets: LOT_SUMMARIES}},
    {id: 'broker.positions', version: 3, rows: 'positions', payload: {...UNAVAILABLE, broker_id: BROKER_ID, position_count: 2, positions: POSITIONS}},
    {id: 'broker.performance', version: 2, rows: 'contributors', payload: {...UNAVAILABLE, broker_id: BROKER_ID, contributor_count: 2, contributors: CONTRIBUTORS}},
    {
        id: 'broker.concentration_context',
        version: 3,
        allocations: true,
        text: 'short_positions_semantics',
        payload: {...UNAVAILABLE, broker_id: BROKER_ID, allocation_by_currency: [{currency: 'EUR', amount: eur('3000'), percent: '120', ...UNAVAILABLE}], currency_coverage: COVERAGE, position_count: 3},
    },
    {id: 'broker.fifo_summary', version: 4, rows: 'assets', text: 'short_lots_semantics', payload: {...UNAVAILABLE, broker_id: BROKER_ID, matching_methods: ['FIFO', 'LIFO'], asset_count: 2, assets: LOT_SUMMARIES}},
    {id: 'asset.position_scope', version: 3, rows: 'brokers', text: 'short_positions_semantics', payload: {...UNAVAILABLE, asset_id: OWNED_ID, total_quantity: '5', broker_count: 2, brokers: AT_TWO_BROKERS}},
    {id: 'asset.positions_by_broker', version: 3, rows: 'positions', payload: {...UNAVAILABLE, asset_id: OWNED_ID, positions: AT_TWO_BROKERS}},
    {id: 'asset.cost_value_pl', version: 2, rows: 'brokers', payload: {...UNAVAILABLE, asset_id: OWNED_ID, brokers: AT_TWO_BROKERS}},
    {id: 'asset.performance', version: 2, rows: 'brokers', payload: {...UNAVAILABLE, asset_id: OWNED_ID, total_period_pnl_percent: '0.0333', brokers: AT_TWO_BROKERS}},
    {
        id: 'asset.lot_detail',
        version: 6,
        rows: 'lots',
        text: 'short_lots_semantics',
        payload: {
            ...UNAVAILABLE,
            asset_id: OWNED_ID,
            matching_methods: ['FIFO', 'LIFO'],
            lots: [
                {...UNAVAILABLE, lot_ref: 'L1', opening_broker_id: BROKER_ID, original_quantity: '10', open_quantity: pair('10')},
                {...UNAVAILABLE, lot_ref: 'L2', opening_broker_id: BROKER_ID, original_quantity: '5', open_quantity: pair('5')},
            ],
        },
    },
];

function render(id: string, version: number, payload: Payload): string {
    const target = id.startsWith('asset.') ? {kind: 'asset', asset_id: OWNED_ID} : id.startsWith('broker.') ? {kind: 'broker', broker_id: BROKER_ID} : {kind: 'portfolio'};
    const section = {component_id: id, component_version: version, schema_id: id, schema_version: 1, payload};
    return renderSnapshotDataText([section], target, directory).content;
}

/** The new fields of a component with the values given, the direction as the last field of each row. */
function withShortFields(component: Component, values: {directions: readonly (string | null)[]; shorts: unknown; count: number | null; text: string | null}): Payload {
    const payload: Record<string, unknown> = {...component.payload};
    if (component.rows) payload[component.rows] = (component.payload[component.rows] as readonly Payload[]).map((row, index) => ({...row, direction: values.directions[index]}));
    if (component.allocations) {
        payload.short_positions = values.shorts;
        payload.currency_coverage = {...COVERAGE, short_position_count: values.count};
    }
    if (component.text) payload[component.text] = values.text;
    return payload;
}

const NO_SHORT = {directions: [null, null], shorts: null, count: null, text: null};
const ONE_SHORT = {directions: ['LONG', 'SHORT'], shorts: {total: eur('-500'), items: [{asset_id: SHORTED_ID, asset_name: 'Shorted Share', value: eur('-500')}]}, count: 1, text: TEXT};

/** The pipe table under `title`, as header-keyed rows, and the columns named right after it as null in every row. */
function table(content: string, title: string): {readonly rows: Record<string, string>[]; readonly omitted: string[]} {
    const lines = content.split('\n');
    const start = lines.indexOf(title);
    expect(start, `a "${title}" line`).toBeGreaterThanOrEqual(0);
    const body: string[][] = [];
    let next = start + 1;
    for (; lines[next]?.startsWith('|'); next += 1) body.push(lines[next].slice(1, -1).split('|'));
    const [header, ...rows] = body;
    const after = lines[next] ?? '';
    return {rows: rows.map((cells) => Object.fromEntries(header.map((column, index) => [column, cells[index]]))), omitted: after.startsWith(OMITTED) ? after.slice(OMITTED.length).split(',') : []};
}

/** The single values of a component: field -> what is printed. */
function summary(content: string): Record<string, string> {
    return Object.fromEntries(table(content, 'SUMMARY').rows.map((row) => [row.field, row.value]));
}

/** The ref the entity directory gives an asset. */
function assetRef(content: string, name: string): string {
    const line = content.split('\n').find((candidate) => candidate.includes(name) && /\bA\d+\b/.test(candidate));
    const ref = line?.match(/\bA\d+\b/)?.[0];
    expect(ref, `a ref for ${name} in the directory`).toBeDefined();
    return ref as string;
}

describe('without a short the prompt is the one of a payload without the fields', () => {
    it.each(COMPONENTS)('$id prints neither a null field about shorts nor its name', (component) => {
        const without = render(component.id, component.version, component.payload);

        // The rendering compared is a real one, and what is null for another reason is still said.
        expect(without).not.toContain(FALLBACK);
        expect(summary(without).unavailable_metric).toBe('null');
        const title = `TABLE ${component.rows ?? (component.id.startsWith('portfolio.') ? 'by_currency' : 'allocation_by_currency')}`;
        expect(table(without, title).rows.length).toBeGreaterThan(0);
        expect(table(without, title).omitted).toEqual(['unavailable_metric']);

        expect(render(component.id, component.version, withShortFields(component, NO_SHORT))).toBe(without);
    });

    it('a table whose only null column is the direction gets no line about left out columns', () => {
        const rows = [{broker_id: BROKER_ID, broker_name: 'First Broker', quantity: '10'}];
        const without = render('asset.positions_by_broker', 3, {asset_id: OWNED_ID, positions: rows});
        expect(without).toContain('TABLE positions');

        expect(render('asset.positions_by_broker', 3, {asset_id: OWNED_ID, positions: rows.map((row) => ({...row, direction: null}))})).toBe(without);
    });

    it('a direction that every lot has stays named when it is null: there it means unavailable', () => {
        const lots = ['L1', 'L2'].map((lot_ref) => ({lot_ref, asset_id: OWNED_ID, original_quantity: '10', direction: null}));

        expect(table(render('portfolio.fifo_lots', 5, {matching_methods: ['FIFO', 'LIFO'], lots}), 'TABLE lots').omitted).toContain('direction');
    });
});

describe('with a short the prompt says it', () => {
    it.each(COMPONENTS.filter((component) => component.rows))('$id prints the direction of every row, once', (component) => {
        const content = render(component.id, component.version, withShortFields(component, ONE_SHORT));

        expect(content).not.toContain(FALLBACK);
        const {rows} = table(content, `TABLE ${component.rows}`);
        expect(rows.map((row) => row.direction)).toEqual(['LONG', 'SHORT']);
        expect(Object.keys(rows[0]).filter((column) => column.includes('direction'))).toEqual(['direction']);
    });

    it.each(COMPONENTS.filter((component) => component.text))('$id prints its text', (component) => {
        const content = render(component.id, component.version, withShortFields(component, ONE_SHORT));

        expect(content).not.toContain(FALLBACK);
        expect(summary(content)[component.text as string]).toBe(TEXT);
    });

    describe.each(COMPONENTS.filter((component) => component.allocations))('$id', (component) => {
        const printed = (shorts: unknown, count: number) => render(component.id, component.version, withShortFields(component, {...ONE_SHORT, shorts, count}));

        it('prints the total, the count and one row for each asset sold short', () => {
            const content = printed(ONE_SHORT.shorts, 1);

            expect(summary(content)).toMatchObject({'short_positions.total.code': 'EUR', 'short_positions.total.amount': '-500', 'currency_coverage.short_position_count': '1'});
            const {rows} = table(content, 'TABLE short_positions.items');
            expect(rows).toHaveLength(1);
            expect(rows[0]).toMatchObject({asset_ref: assetRef(content, 'Shorted Share'), 'value.amount': '-500'});
            expect(content).not.toContain(String(SHORTED_ID));
        });

        it('prints an unknown total, and the unknown value beside a known one, as null', () => {
            const content = printed(
                {
                    total: null,
                    items: [
                        {asset_id: SHORTED_ID, asset_name: 'Shorted Share', value: eur('-500')},
                        {asset_id: OWNED_ID, asset_name: 'Owned ETF', value: null},
                    ],
                },
                2,
            );

            expect(summary(content)['short_positions.total']).toBe('null');
            const values = Object.fromEntries(table(content, 'TABLE short_positions.items').rows.map((row) => [row.asset_ref, row['value.amount']]));
            expect(values).toEqual({[assetRef(content, 'Shorted Share')]: '-500', [assetRef(content, 'Owned ETF')]: 'null'});
        });

        it('says that the values are unavailable when none is known', () => {
            const content = printed({total: null, items: [{asset_id: SHORTED_ID, asset_name: 'Shorted Share', value: null}]}, 1);

            expect(summary(content)['short_positions.total']).toBe('null');
            const items = table(content, 'TABLE short_positions.items');
            expect(items.rows).toHaveLength(1);
            // The rule of every table: a column null in every row is named after it.
            expect(items.omitted).toContain('value');
        });
    });
});
