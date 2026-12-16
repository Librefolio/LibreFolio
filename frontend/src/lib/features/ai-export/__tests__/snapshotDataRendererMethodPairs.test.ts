import {describe, expect, it} from 'vitest';

import {METHOD_PAIRS_FORMAT_LINE, METHOD_PAIR_EQUAL, isMethodPair} from '../templates/snapshot/methodPairs';
import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

/**
 * EX-B1 (release 1.5): the lot components give every lot in both matching methods. A field a method can change is a
 * pair `{fifo, lifo}`, an amount `{code, fifo, lifo}`; the renderer prints a pair as adjacent columns `<field>.fifo`
 * and `<field>.lifo` (`<field>.code` first for an amount), each side printed as the field itself (refs, never ids),
 * and `=` in the lifo cell when both sides are the same known value. A null side stays null: unknown is never «=».
 *
 * Tables are read by column header and rows found by what they hold; no prompt wording is pinned but the `=` sign and
 * the one format line that explains it.
 */
describe('lot tables with FIFO and LIFO side by side (EX-B1)', () => {
    // Database ids no rendered cell may carry: distinctive, so a leak cannot hide among the figures.
    const ASSET_ID = 5571;
    const OTHER_BROKER_ID = 5572;
    const BROKER_ID = 5573;
    const directory = {
        assets: [{asset_id: ASSET_ID, display_name: 'Studio ETF'}],
        brokers: [
            {broker_id: BROKER_ID, display_name: 'First Broker'},
            {broker_id: OTHER_BROKER_ID, display_name: 'Second Broker'},
        ],
        fx_pairs: [],
    };
    const pair = (fifo: unknown, lifo: unknown) => ({fifo, lifo});
    const eur = (fifo: string | null, lifo: string | null) => ({code: 'EUR', fifo, lifo});
    const custody = (brokerId: number, quantity: string) => [{broker_id: brokerId, custody_type: 'BROKER', quantity}];

    /** A lot: the common fields once, the rest as pairs; `sides` overrides the pairs of the case. */
    function lot(lotRef: string, sides: Record<string, unknown> = {}) {
        return {
            lot_ref: lotRef,
            asset_id: ASSET_ID,
            asset_name: 'Studio ETF',
            asset_ticker: null,
            opening_broker_id: BROKER_ID,
            direction: 'LONG',
            opening_date: '2025-02-03',
            opening_unit_price: {code: 'EUR', amount: '100'},
            original_quantity: '10',
            original_cost: {code: 'EUR', amount: '1000'},
            status: pair('OPEN', 'OPEN'),
            closing_date: pair(null, null),
            open_quantity: pair('10', '10'),
            realized_quantity: pair('0', '0'),
            residual_cost_basis: eur('1000', '1000'),
            cumulative_proceeds: eur('0', '0'),
            open_value: eur('1300', '1300'),
            realized_pnl: eur('0', '0'),
            unrealized_pnl: eur('300', '300'),
            total_pnl: eur('300', '300'),
            net_total_pnl: eur('300', '300'),
            income: eur('0', '0'),
            fees: eur('0', '0'),
            taxes: eur('0', '0'),
            value_source: pair('MARKET_PRICE', 'MARKET_PRICE'),
            net_metrics_status: pair('AVAILABLE', 'AVAILABLE'),
            states: pair(['OPEN'], ['OPEN']),
            current_custody: pair(custody(BROKER_ID, '10'), custody(BROKER_ID, '10')),
            ...sides,
        };
    }

    function fifoLotsSection(componentVersion: number, lots: readonly Record<string, unknown>[]) {
        return {
            component_id: 'portfolio.fifo_lots',
            component_version: componentVersion,
            schema_id: 'portfolio.fifo_lots',
            schema_version: 1,
            payload: {
                period_start: '2025-02-01',
                period_end: '2025-12-31',
                target_currency: 'EUR',
                matching_methods: ['FIFO', 'LIFO'],
                cost_allocation_semantics: 'cost allocation semantics placeholder',
                lot_count: lots.length,
                unavailable_amount_lot_count: 0,
                failed_reconstruction_asset_count: 0,
                failed_lot_reconstructions: [],
                lots,
            },
        };
    }

    function fifoSummarySection() {
        return {
            component_id: 'broker.fifo_summary',
            component_version: 4,
            schema_id: 'broker.fifo_summary',
            schema_version: 1,
            payload: {
                broker_id: BROKER_ID,
                period_start: '2025-02-01',
                period_end: '2025-12-31',
                target_currency: 'EUR',
                matching_methods: ['FIFO', 'LIFO'],
                cost_allocation_semantics: 'cost allocation semantics placeholder',
                asset_count: 1,
                total_open_lots: pair(1, 2),
                total_partial_lots: pair(1, 0),
                total_closed_lots: pair(0, 0),
                total_residual_cost_basis: eur('1200', '1000'),
                failed_reconstruction_asset_count: 0,
                failed_lot_reconstructions: [],
                assets: [
                    {
                        asset_id: ASSET_ID,
                        asset_name: 'Studio ETF',
                        asset_ticker: null,
                        original_quantity: '20',
                        original_cost: {code: 'EUR', amount: '2200'},
                        realized_pnl: eur('300', '100'),
                        residual_cost_basis: eur('1200', '1000'),
                        broker_ids: pair([BROKER_ID, OTHER_BROKER_ID], [BROKER_ID, OTHER_BROKER_ID]),
                    },
                ],
            },
        };
    }

    /** The pipe table on the lines right after `marker`: its header, and one header-keyed map per data row. */
    function pipeTableAfter(content: string, marker: string): {readonly header: readonly string[]; readonly rows: Map<string, string>[]} {
        const lines = content.split('\n');
        const start = lines.indexOf(marker);
        expect(start, `a "${marker}" line`).toBeGreaterThanOrEqual(0);
        const table: string[][] = [];
        for (const line of lines.slice(start + 1)) {
            if (!line.startsWith('|')) break;
            table.push(line.slice(1, -1).split(/(?<!\\)\|/));
        }
        const [header = [], ...rows] = table;
        return {header, rows: rows.map((cells) => new Map(header.map((column, index): [string, string] => [column, cells[index]])))};
    }

    function rowWhere(rows: readonly Map<string, string>[], column: string, value: string): Map<string, string> {
        const matches = rows.filter((row) => row.get(column) === value);
        expect(matches, `rows whose ${column} is ${value}`).toHaveLength(1);
        return matches[0];
    }

    // A lot whose every side is known, beside the case under test: a column null in every row leaves the table.
    const KNOWN_COMPANION = lot('L9', {closing_date: pair('2025-10-01', '2025-11-01')});

    function blockOf(rendered: ReturnType<typeof renderSnapshotDataText>, componentId: string): string {
        const block = rendered.blocks.find((candidate) => candidate.id === componentId);
        if (block === undefined) throw new Error(`no block for ${componentId}`);
        return block.content;
    }

    it('recognises a pair only by its keys: fifo and lifo, and at most a currency code', () => {
        expect(isMethodPair({fifo: 1, lifo: 2})).toBe(true);
        expect(isMethodPair({code: 'EUR', fifo: '1', lifo: null})).toBe(true);
        expect(isMethodPair({code: 'EUR', amount: '1'})).toBe(false);
        expect(isMethodPair({fifo: 1})).toBe(false);
        expect(isMethodPair({fifo: 1, lifo: 1, other: 1})).toBe(false);
    });

    it('prints a lot never sold in both methods with = in every lifo column, and explains = once', () => {
        const rendered = renderSnapshotDataText([fifoLotsSection(5, [lot('L1')])], {kind: 'portfolio'}, directory);
        const block = blockOf(rendered, 'portfolio.fifo_lots');

        expect(block).not.toContain('PAYLOAD YAML FALLBACK');
        expect(rendered.formatPreamble).toContain(METHOD_PAIRS_FORMAT_LINE);
        const {header, rows} = pipeTableAfter(block, 'TABLE lots');
        const row = rowWhere(rows, 'lot_ref', 'L1');
        const lifoColumns = header.filter((column) => column.endsWith('.lifo'));
        expect(lifoColumns).toEqual(expect.arrayContaining(['status.lifo', 'open_quantity.lifo', 'residual_cost_basis.lifo', 'current_custody.lifo']));
        // closing_date is null on both sides: unknown, never «=»; every known lifo cell is «=».
        for (const column of lifoColumns.filter((name) => name !== 'closing_date.lifo')) expect(row.get(column), column).toBe(METHOD_PAIR_EQUAL);
        // An amount keeps its currency once, before its two sides; the common fields stay single columns.
        expect(header.indexOf('residual_cost_basis.code')).toBe(header.indexOf('residual_cost_basis.fifo') - 1);
        expect(row.get('residual_cost_basis.code')).toBe('EUR');
        expect(row.get('original_quantity')).toBe('10');
        expect(header).not.toContain('original_quantity.fifo');
    });

    it('prints each method its own value for a lot the methods close differently', () => {
        const sold = lot('L2', {
            status: pair('CLOSED', 'OPEN'),
            closing_date: pair('2025-09-01', null),
            open_quantity: pair('0', '10'),
            realized_pnl: eur('300', '0'),
            residual_cost_basis: eur('0', '1000'),
            current_custody: pair([], custody(BROKER_ID, '10')),
        });
        const block = blockOf(renderSnapshotDataText([fifoLotsSection(5, [sold, KNOWN_COMPANION])], {kind: 'portfolio'}, directory), 'portfolio.fifo_lots');
        const row = rowWhere(pipeTableAfter(block, 'TABLE lots').rows, 'lot_ref', 'L2');

        expect(row.get('status.fifo')).toBe('CLOSED');
        expect(row.get('status.lifo')).toBe('OPEN');
        expect(row.get('open_quantity.fifo')).toBe('0');
        expect(row.get('open_quantity.lifo')).toBe('10');
        expect(row.get('realized_pnl.fifo')).toBe('300');
        expect(row.get('realized_pnl.lifo')).toBe('0');
        expect(row.get('closing_date.lifo')).toBe('null');
        // Custody keeps its broker refs on both sides: the side printed as the field, never raw ids.
        expect(row.get('current_custody.fifo')).toBe('[]');
        expect(row.get('current_custody.lifo')).toContain('broker_ref');
        expect(block).not.toContain(String(BROKER_ID));
    });

    it('never prints = for a side whose amount is unknown', () => {
        const unknown = lot('L3', {open_value: eur('1300', null), net_total_pnl: eur(null, null)});
        const block = blockOf(renderSnapshotDataText([fifoLotsSection(5, [unknown, KNOWN_COMPANION])], {kind: 'portfolio'}, directory), 'portfolio.fifo_lots');
        const row = rowWhere(pipeTableAfter(block, 'TABLE lots').rows, 'lot_ref', 'L3');

        expect(row.get('open_value.fifo')).toBe('1300');
        expect(row.get('open_value.lifo')).toBe('null');
        expect(row.get('net_total_pnl.fifo')).toBe('null');
        expect(row.get('net_total_pnl.lifo')).toBe('null');
    });

    it('prints = when two decimals differ only in their trailing zeros', () => {
        const padded = lot('L4', {open_quantity: pair('10.000000', '10')});
        const block = blockOf(renderSnapshotDataText([fifoLotsSection(5, [padded])], {kind: 'portfolio'}, directory), 'portfolio.fifo_lots');

        expect(rowWhere(pipeTableAfter(block, 'TABLE lots').rows, 'lot_ref', 'L4').get('open_quantity.lifo')).toBe(METHOD_PAIR_EQUAL);
    });

    it('pairs the summary scope totals and keeps the asset row broker refs as refs', () => {
        const rendered = renderSnapshotDataText([fifoSummarySection()], {kind: 'broker', broker_id: BROKER_ID}, directory);
        const block = blockOf(rendered, 'broker.fifo_summary');

        expect(block).not.toContain('PAYLOAD YAML FALLBACK');
        const summary = pipeTableAfter(block, 'SUMMARY').rows;
        expect(rowWhere(summary, 'field', 'total_open_lots.fifo').get('value')).toBe('1');
        expect(rowWhere(summary, 'field', 'total_open_lots.lifo').get('value')).toBe('2');
        expect(rowWhere(summary, 'field', 'total_closed_lots.lifo').get('value')).toBe(METHOD_PAIR_EQUAL);
        expect(rowWhere(summary, 'field', 'total_residual_cost_basis.fifo').get('value')).toBe('1200');
        expect(rowWhere(summary, 'field', 'total_residual_cost_basis.lifo').get('value')).toBe('1000');

        const {header, rows} = pipeTableAfter(block, 'TABLE assets');
        expect(header).toEqual(expect.arrayContaining(['broker_refs.fifo', 'broker_refs.lifo']));
        expect(header).not.toContain('broker_ids.fifo');
        const [assetRow] = rows;
        expect(assetRow.get('broker_refs.fifo')).toMatch(/^\["B\d+","B\d+"\]$/);
        expect(assetRow.get('broker_refs.lifo')).toBe(METHOD_PAIR_EQUAL);
        expect(assetRow.get('realized_pnl.fifo')).toBe('300');
        expect(assetRow.get('realized_pnl.lifo')).toBe('100');
        expect(block).not.toContain(String(OTHER_BROKER_ID));
    });

    it('adds no pair line to a snapshot without lot pairs', () => {
        const provenance = {component_id: 'portfolio.provenance', component_version: 5, schema_id: 'portfolio.provenance', schema_version: 1, payload: {fifo_methodology: 'placeholder'}};
        const rendered = renderSnapshotDataText([provenance], {kind: 'portfolio'}, directory);

        expect(rendered.formatPreamble).not.toContain(METHOD_PAIRS_FORMAT_LINE);
    });
});
