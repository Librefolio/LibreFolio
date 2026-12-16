// @vitest-environment jsdom
/**
 * The import preview's cash cell of a converted pair (H2-4): the market rate is asked for only when the rate's tooltip
 * opens, once per pair and day, and the tooltip then says the spread.
 *
 * Registered in `scripts/test_runner/_frontend_transaction.py`.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import type {Component} from 'svelte';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {createFxMarketLookup} from '$lib/features/fx/fxMarketLookup';
import {computeSpread} from '$lib/features/fx/fxConversionHelper';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {buildReviewColumns, type ReviewColumnsContext} from './reviewColumns';
import type {MergedTx} from './importTypes';

const lookup = vi.hoisted(() => vi.fn());
vi.mock('$lib/features/fx/fxStoreRegistry', async (importOriginal) => ({...(await importOriginal<object>()), lookupFxRate: lookup}));

function row(index: number, code: string, amount: string): MergedTx {
    const tx = {type: 'FX_CONVERSION', date: '2026-03-02', cash: {code, amount}};
    return {index, tx, sourceFileId: 'f1', selected: true, todos: [], duplicateStatus: 'unique'} as unknown as MergedTx;
}

/** The cash cells of two conversions of the same pair and day, drawn as the review table draws them. */
function renderPairCells() {
    const legs = [row(0, 'USD', '-4.08'), row(1, 'EUR', '3.49'), row(2, 'USD', '-8.16'), row(3, 'EUR', '6.98')];
    const ctx = {
        assetResolutions: [],
        beforeHistoryIndices: new Set(),
        representedNoAccountIndices: new Set(),
        beforeOpeningIndices: new Set(),
        brokers: [],
        mergedByIndex: new Map(legs.map((leg) => [leg.index, leg])),
        mergedTransactions: legs,
        pairs: {partnerOf: new Map(), hidden: new Set()},
        parseResults: [],
        reviewChargeCounts: new Map(),
        reviewChargeParents: new Map(),
        step4HasCharges: false,
        fxRates: createFxMarketLookup(),
        setRowSelected: () => {},
        getAssetDisplayName: () => '',
        getBrokerIdForTx: () => null,
        openBadgeCompare: () => {},
        openBrokerOpeningEdit: () => {},
        pairPartner: (mt: MergedTx) => legs[mt.index + 1],
    } as unknown as ReviewColumnsContext;
    const column = buildReviewColumns((key) => key, ctx).find((c) => c.id === 'cash');
    for (const leg of [legs[0], legs[2]]) {
        const cell = column?.cell(leg);
        if (typeof cell !== 'object' || cell.type !== 'custom') throw new Error('a converted pair draws a component in its cash cell');
        render(cell.component as Component<Record<string, unknown>>, cell.props as Record<string, unknown>);
    }
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    lookup.mockReset();
    // A constant, not a literal in the call: a field the point's type may not list yet is not an excess property.
    const point = {date: '2026-03-02', rate: 0.85, inverseRate: null, backwardFillInfo: null};
    lookup.mockResolvedValue(point);
});

describe('the cash cell of a converted pair', () => {
    it('keeps the From/To lines and the rate chip', () => {
        renderPairCells();

        const [cell] = screen.getAllByTestId('import-tx-pair-cash');
        expect(cell.querySelectorAll('hr')).toHaveLength(1);
        expect(screen.getAllByTestId('import-tx-pair-rate')[0].textContent).toContain('@ ');
    });

    it('asks for no rate until a tooltip opens, then once for the pair and day, and shows the spread', async () => {
        renderPairCells();
        const [first, second] = screen.getAllByTestId('import-tx-pair-rate');
        expect(lookup).not.toHaveBeenCalled();

        await fireEvent.click(first);
        const spread = formatPercent(computeSpread(3.49 / 4.08, 0.85)!.percent);
        await waitFor(() => expect(screen.getByRole('tooltip').textContent).toContain(spread));
        await fireEvent.click(second);

        expect(lookup.mock.calls).toEqual([['USD', 'EUR', '2026-03-02']]);
    });
});
