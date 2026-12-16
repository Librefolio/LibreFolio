// @vitest-environment jsdom
/**
 * The numbers the import preview's tables show are compact, the whole value rides along for «Copy» (DF-8e rule).
 *
 * A table cell shows `max(2, decimals for two significant digits)` decimals; when that drops digits the whole value is in
 * `data-copy-text`, what «Copy cell» and «Copy row» copy, and nothing is rounded on the way (the text is never a float).
 * Only the display changes: the stored value and the detail stay whole. Proved on the two tables of the import wizard that
 * show a quantity or an amount, the review table and the duplicate resolver's, by what the cell says (`data-copy-text`
 * present when digits were dropped, absent when none were) and by the shared helper's own output, never by a translated
 * or locale-dependent word.
 *
 * Registered in `scripts/test_runner/_frontend_transaction.py`.
 */
import {beforeEach, describe, expect, it} from 'vitest';
import {setupI18n} from '$test/component';
import {formatCompactCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';
import {buildReviewColumns, type ReviewColumnsContext} from './reviewColumns';
import {buildResolverMemberColumns, type ResolverColumnsContext} from './duplicateColumns';
import type {DuplicateGroup, MergedTx} from './importTypes';

const key = (s: string) => s;

function row(index: number, tx: Record<string, unknown>): MergedTx {
    return {index, tx, sourceFileId: 'f1', selected: true, todos: [], duplicateStatus: 'unique'} as unknown as MergedTx;
}

function reviewContext(rows: MergedTx[], partner?: (mt: MergedTx) => MergedTx | undefined): ReviewColumnsContext {
    return {
        assetResolutions: [],
        beforeHistoryIndices: new Set(),
        representedNoAccountIndices: new Set(),
        beforeOpeningIndices: new Set(),
        brokers: [],
        mergedByIndex: new Map(rows.map((r) => [r.index, r])),
        mergedTransactions: rows,
        pairs: {partnerOf: new Map(), hidden: new Set()},
        parseResults: [],
        reviewChargeCounts: new Map(),
        reviewChargeParents: new Map(),
        step4HasCharges: false,
        setRowSelected: () => {},
        getAssetDisplayName: () => '',
        getBrokerIdForTx: () => null,
        openBadgeCompare: () => {},
        openBrokerOpeningEdit: () => {},
        pairPartner: partner ?? (() => undefined),
    } as unknown as ReviewColumnsContext;
}

function cellOf(columns: {id: string; cell?: unknown}[], id: string, mt: MergedTx) {
    const column = columns.find((c) => c.id === id) as {cell: (mt: MergedTx) => {type: string; html: string; props: {linesHtml: string}}} | undefined;
    if (!column) throw new Error(`no column ${id}`);
    return column.cell(mt);
}

function htmlOf(columns: {id: string; cell?: unknown}[], id: string, mt: MergedTx): string {
    const cell = cellOf(columns, id, mt);
    if (cell.type !== 'html') throw new Error(`cell ${id} is ${cell.type}`);
    return cell.html;
}

const COPY = 'data-copy-text';

beforeEach(async () => {
    await setupI18n();
});

describe('the review table', () => {
    it('a quantity that has more digits than the compact rule keeps carries the whole value for copy', () => {
        const mt = row(0, {type: 'BUY', quantity: '0.123456789012', cash: {code: 'EUR', amount: '-10.50'}});
        const columns = buildReviewColumns(key, reviewContext([mt]));

        expect(htmlOf(columns, 'quantity', mt)).toContain(COPY);
    });

    it('a quantity with nothing to drop has no copy attribute', () => {
        const mt = row(0, {type: 'BUY', quantity: '12.5', cash: {code: 'EUR', amount: '-10.50'}});
        const columns = buildReviewColumns(key, reviewContext([mt]));

        expect(htmlOf(columns, 'quantity', mt)).not.toContain(COPY);
    });

    it('an amount is the shared compact helper’s, the sign shown, the whole value kept for copy', () => {
        const mt = row(0, {type: 'SELL', quantity: '1', cash: {code: 'USD', amount: '-0.026009961'}});
        const columns = buildReviewColumns(key, reviewContext([mt]));

        const html = htmlOf(columns, 'cash', mt);
        expect(html).toBe(formatCompactCurrencyAmountHtml('-0.026009961', 'USD', {showSign: true}));
        expect(html).toContain(COPY);
    });

    it('padded zeros are no dropped digits: a plugin’s 5.000000 and 100.500000 carry no copy attribute', () => {
        const mt = row(0, {type: 'BUY', quantity: '5.000000', cash: {code: 'EUR', amount: '100.500000'}});
        const columns = buildReviewColumns(key, reviewContext([mt]));

        expect(htmlOf(columns, 'quantity', mt)).not.toContain(COPY);
        expect(htmlOf(columns, 'cash', mt)).not.toContain(COPY);
    });

    it('an amount of two decimals has no copy attribute', () => {
        const mt = row(0, {type: 'SELL', quantity: '1', cash: {code: 'EUR', amount: '100.50'}});
        const columns = buildReviewColumns(key, reviewContext([mt]));

        expect(htmlOf(columns, 'cash', mt)).not.toContain(COPY);
    });

    it('a converted pair shows both legs compact, each with its whole value', () => {
        const from = row(0, {type: 'FX_CONVERSION', cash: {code: 'USD', amount: '-100.123456'}});
        const to = row(1, {type: 'FX_CONVERSION', cash: {code: 'EUR', amount: '92.987654321'}});
        const columns = buildReviewColumns(
            key,
            reviewContext([from, to], (mt) => (mt === from ? to : undefined)),
        );

        // A converted pair draws a component: its From and To lines are the HTML it receives.
        const cell = cellOf(columns, 'cash', from);
        expect(cell.type).toBe('custom');
        expect(cell.props.linesHtml.split(COPY).length - 1).toBe(2);
    });
});

describe('the duplicate resolver', () => {
    const group = {rows: []} as unknown as DuplicateGroup;
    const ctx = {
        applyDuplicateResolverChoice: () => {},
        defaultKeeperIndices: () => new Set<number>(),
        getSourceFileName: () => 'f',
        resolverGroupMembers: () => [] as MergedTx[],
        resolverSelectionFor: () => true,
    } as unknown as ResolverColumnsContext;

    it('an amount is compact with its whole value for copy', () => {
        const mt = row(3, {type: 'DEPOSIT', cash: {code: 'EUR', amount: '0.000123456'}});
        const columns = buildResolverMemberColumns(key, ctx, group);

        const html = htmlOf(columns, 'cash', mt);
        expect(html).toContain(formatCompactCurrencyAmountHtml('0.000123456', 'EUR', {showSign: true}));
        expect(html).toContain(COPY);
    });

    it('members that differ past the second decimal are flagged, as the table now shows them different', () => {
        const odd = row(1, {type: 'DEPOSIT', cash: {code: 'EUR', amount: '-0.026'}});
        const same1 = row(2, {type: 'DEPOSIT', cash: {code: 'EUR', amount: '-0.03'}});
        const same2 = row(3, {type: 'DEPOSIT', cash: {code: 'EUR', amount: '-0.03'}});
        const members = [odd, same1, same2];
        const columns = buildResolverMemberColumns(key, {...ctx, resolverGroupMembers: () => members} as ResolverColumnsContext, group);

        expect(htmlOf(columns, 'cash', odd)).toContain('bg-lf-warning-soft');
        expect(htmlOf(columns, 'cash', same1)).not.toContain('bg-lf-warning-soft');
    });
});
