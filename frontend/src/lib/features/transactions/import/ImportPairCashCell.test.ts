// @vitest-environment jsdom
/**
 * The import preview's cash cell of a converted pair (H2-4): the market rate is asked for only when the rate's tooltip
 * opens, once per pair and day, and the tooltip then says the spread. The rate is the one the parse computed for the pair
 * (`pair_rates`, DF-8h-8), never one divided in the browser, while the two legs keep the amounts the parse read. Once the
 * user changed one (a leg split into a trade and its charges in «Fix flagged rows»), the rate follows the amounts in the
 * table, computed exactly as the transaction form does (coordinator's decision, 16/12).
 *
 * Registered in `scripts/test_runner/_frontend_transaction.py`.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import type {Component} from 'svelte';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {createFxMarketLookup} from '$lib/features/fx/fxMarketLookup';
import {buildReviewColumns, type ReviewColumnsContext} from './reviewColumns';
import type {MergedTx} from './importTypes';

const lookup = vi.hoisted(() => vi.fn());
vi.mock('$lib/features/fx/fxStoreRegistry', async (importOriginal) => ({...(await importOriginal<object>()), lookupFxRate: lookup}));

function row(index: number, code: string, amount: string, link: string): MergedTx {
    const tx = {type: 'FX_CONVERSION', date: '2026-03-02', cash: {code, amount}, link_uuid: link};
    return {index, tx, sourceFileId: 'f1', sourceIndex: index, selected: true, todos: [], duplicateStatus: 'unique'} as unknown as MergedTx;
}

/** The parse's rates of the two pairs (DF-8h-8): 3.49 / 4.08 at 15 significant digits; the second pair has none. */
const PAIR_RATES = [{link_uuid: 'L1', from_currency: 'USD', to_currency: 'EUR', implied_rate: '0.855392156862745'}];

/**
 * The cash cells of two conversions of the same pair and day, drawn as the review table draws them. `edited` replaces a
 * leg's amount in the table after the parse, which keeps the amount it read.
 */
function renderPairCells(pairRates = PAIR_RATES, edited: Record<number, string> = {}) {
    const parsed = [row(0, 'USD', '-4.08', 'L1'), row(1, 'EUR', '3.49', 'L1'), row(2, 'USD', '-8.16', 'L2'), row(3, 'EUR', '6.98', 'L2')];
    const legs = parsed.map((leg) => (leg.index in edited ? row(leg.index, (leg.tx.cash as {code: string}).code, edited[leg.index], String(leg.tx.link_uuid)) : leg));
    const secondRate = [{link_uuid: 'L2', from_currency: 'USD', to_currency: 'EUR', implied_rate: '0.855392156862745'}];
    const ctx = {
        assetResolutions: [],
        beforeHistoryIndices: new Set(),
        representedNoAccountIndices: new Set(),
        beforeOpeningIndices: new Set(),
        brokers: [],
        mergedByIndex: new Map(legs.map((leg) => [leg.index, leg])),
        mergedTransactions: legs,
        pairs: {partnerOf: new Map(), hidden: new Set()},
        parseResults: [{fileId: 'f1', response: {transactions: parsed.map((leg) => leg.tx), pair_rates: [...pairRates, ...secondRate]}}],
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
    lookup.mockResolvedValue({date: '2026-03-02', rate: 0.85, inverseRate: 1.17647058823529, backwardFillInfo: null});
});

describe('the cash cell of a converted pair', () => {
    it('keeps the From/To lines and the rate chip', () => {
        renderPairCells();

        const [cell] = screen.getAllByTestId('import-tx-pair-cash');
        expect(cell.querySelectorAll('hr')).toHaveLength(1);
        expect(screen.getAllByTestId('import-tx-pair-rate')[0].textContent).toContain('@ ');
    });

    it('draws the rate the parse computed for the pair: compact on screen, whole in data-rate and to copy', () => {
        renderPairCells();

        const [chip] = screen.getAllByTestId('import-tx-pair-rate');
        expect(chip.dataset.rate).toBe('0.855392156862745');
        expect(chip.textContent).toMatch(/@\s*0\.86\b/);
        expect(chip.querySelector('[data-copy-text]')?.getAttribute('data-copy-text')).toBe('0.855392156862745');
    });

    it('a leg whose amount changed after the parse: the rate follows the amounts in the table, exact', () => {
        // The USD leg split into a trade of 4.00 and a fee of 0.08: 3.49 / 4.00, not the parse's 3.49 / 4.08.
        renderPairCells(PAIR_RATES, {0: '-4.00'});

        const [chip] = screen.getAllByTestId('import-tx-pair-rate');
        expect(chip.dataset.rate).toBe('0.8725');
        expect(chip.textContent).toMatch(/@\s*0\.87\b/);
    });

    it("a sign changed by a retype keeps the parse's rate: the rate reads the two amounts without their sign", () => {
        renderPairCells(PAIR_RATES, {0: '4.08'});

        expect(screen.getAllByTestId('import-tx-pair-rate')[0].dataset.rate).toBe('0.855392156862745');
    });

    it('shows no rate for a pair the parse gave none, or gave with other currencies', () => {
        renderPairCells([{link_uuid: 'L1', from_currency: 'EUR', to_currency: 'USD', implied_rate: '1.16904'}]);

        expect(screen.getAllByTestId('import-tx-pair-cash')).toHaveLength(2);
        expect(screen.getAllByTestId('import-tx-pair-rate')).toHaveLength(1);
    });

    it('asks for no rate until a tooltip opens, then once for the pair and day, and shows the spread', async () => {
        renderPairCells();
        const [first, second] = screen.getAllByTestId('import-tx-pair-rate');
        expect(lookup).not.toHaveBeenCalled();

        await fireEvent.click(first);
        // 0.855392156862745 against 0.85: +0.005392156862745, +0.63 %
        await waitFor(() => expect(screen.getByRole('tooltip').textContent).toContain('+0.005392156862745 (+0.63%)'));
        await fireEvent.click(second);

        expect(lookup.mock.calls).toEqual([['USD', 'EUR', '2026-03-02']]);
    });
});
