/**
 * @vitest-environment node
 *
 * EX-L1 (DEC-2 of release 1.5): the return of the lots the user selects is one rule, for the table and the chart.
 *
 * Σ gains ÷ Σ costs of the lots with a real cost (`KNOWN`), in the view the user chose. A free reward (`FREE_REWARD`: an
 * airdrop, a reward that arrived where nothing of the asset was held the day before) is left out of the ratio and its
 * gain is given apart; a lot whose cost is not known (`UNKNOWN`) makes the ratio unknown. The worked example of the
 * study: lot A, 10 coins bought at 100 (1 000), worth 110 today.
 */
import {describe, expect, it} from 'vitest';
import {aggregateReturnPoints, type LotValueSeriesPoint} from './lotComparisonChartHelpers';
import type {HtmlCell} from '$lib/components/table/types';
import {createLotCells} from './unifiedLotsCells';
import {buildLotRows, groupCostBasis, groupHeadRow, type DisplayRow, type LotSummarySchema, type RewardLotGroupSchema} from './unifiedLotsRows';
import {selectionReturn, type LotCostBasisKind, type SelectionReturnLot} from './unifiedLotsTableHelpers';

interface CaseLot extends SelectionReturnLot {
    lotId: number;
}

const DAY = '2026-06-01';

function lot(lotId: number, gain: number | null, cost: number | null, costBasis: LotCostBasisKind): CaseLot {
    return {lotId, gain, cost, costBasis};
}

const A = lot(1, 100, 1000, 'KNOWN');

/** The chart's view of the same lots on one day: the gain is the FIFO P&L plus the income, here all in the P&L. */
function chartReturn(lots: readonly CaseLot[]) {
    const points = new Map<number, LotValueSeriesPoint[]>(lots.map((item) => [item.lotId, [{date: DAY, proceeds: 0, openValue: 0, originalCost: item.cost, pnl: item.gain, income: 0, fees: 0, taxes: 0}]]));
    const bases = new Map(lots.map((item): [number, LotCostBasisKind] => [item.lotId, item.costBasis ?? 'KNOWN']));
    const [point] = aggregateReturnPoints(
        lots.map((item) => item.lotId),
        bases,
        points,
    );
    return {ratio: point.totalReturn, freeRewardGain: point.freeRewardGain};
}

const CASES: ReadonlyArray<{name: string; lots: CaseLot[]; ratio: number | null; freeRewardGain: number | null}> = [
    {name: 'staking, own lot: A +150 (its price and the reward income), B cost 50 +5', lots: [lot(1, 150, 1000, 'KNOWN'), lot(2, 5, 50, 'KNOWN')], ratio: 155 / 1050, freeRewardGain: null},
    {name: 'staking, spread: A 10.5 coins, cost 1 000, +155', lots: [lot(1, 155, 1000, 'KNOWN')], ratio: 0.155, freeRewardGain: null},
    {name: 'airdrop, own lot: X costs its arrival value, 50, and gains 60', lots: [A, lot(2, 60, 50, 'FREE_REWARD')], ratio: 0.1, freeRewardGain: 60},
    {name: 'airdrop, spread: X opens at 0 and gains 60', lots: [A, lot(2, 60, 0, 'FREE_REWARD')], ratio: 0.1, freeRewardGain: 60},
    {name: 'missing cost: Y has no cost and no gain', lots: [A, lot(2, null, null, 'UNKNOWN')], ratio: null, freeRewardGain: null},
    {name: 'a known zero cost still counts: its gain joins the ratio', lots: [A, lot(2, 10, 0, 'KNOWN')], ratio: 0.11, freeRewardGain: null},
];

describe('selectionReturn: the three cases of the study', () => {
    it.each(CASES)('$name', ({lots, ratio, freeRewardGain}) => {
        const result = selectionReturn(lots);
        expect(result.freeRewardGain).toBe(freeRewardGain);
        if (ratio == null) expect(result.ratio).toBeNull();
        else expect(result.ratio).toBeCloseTo(ratio, 12);
    });

    it('has no ratio for a selection of free rewards only, and still their gain', () => {
        expect(selectionReturn([lot(2, 60, 50, 'FREE_REWARD'), lot(3, 5, 0, 'FREE_REWARD')])).toEqual({ratio: null, freeRewardGain: 65});
    });

    it('reads a lot with no cost basis as a known cost', () => {
        expect(selectionReturn([{gain: 100, cost: 1000, costBasis: undefined}]).ratio).toBe(0.1);
    });

    it('keeps a missing gain of a free reward unknown, as every other sum', () => {
        expect(selectionReturn([A, lot(2, null, 50, 'FREE_REWARD')])).toEqual({ratio: 0.1, freeRewardGain: null});
    });

    it('has nothing for no lots', () => {
        expect(selectionReturn([])).toEqual({ratio: null, freeRewardGain: null});
    });
});

describe('the table and the chart give the same return', () => {
    it.each(CASES)('$name', ({lots}) => {
        const table = selectionReturn(lots);
        const chart = chartReturn(lots);
        expect(chart.freeRewardGain).toBe(table.freeRewardGain);
        if (table.ratio == null) expect(chart.ratio).toBeNull();
        else expect(chart.ratio).toBeCloseTo(table.ratio, 12);
    });
});

describe('the table: a group row and the footer follow the same rule', () => {
    /** A lot as the backend sends it, with only what the rows read. */
    function summary(lotId: number, totalPnl: string | null, originalCost: string | null, costBasis: LotCostBasisKind): LotSummarySchema {
        return {
            lot_id: lotId,
            opening_broker_id: 1,
            opening_date: DAY,
            direction: 'LONG',
            states: ['OPEN'],
            current_custody: [],
            original_cost: originalCost,
            total_pnl: totalPnl,
            net_total_pnl: totalPnl,
            cost_basis: costBasis,
        } as unknown as LotSummarySchema;
    }

    const rowsOf = (lots: LotSummarySchema[]): DisplayRow[] => buildLotRows(lots, {brokerName: () => 'Broker', inTransitLabel: () => 'In transit', entriesByLot: new Map()});

    const cells = createLotCells({
        label: (_key, fallback) => fallback,
        translate: () => (key) => key,
        currency: () => 'EUR',
        quoteBaseQuantity: () => 1,
        brokers: () => [],
        brokerName: () => 'Broker',
        isGroupOpen: () => false,
        isEntryListOpen: () => false,
        toggleGroup: () => undefined,
        toggleEntries: () => undefined,
        openCustody: () => undefined,
    });

    const html = (cell: unknown): string => (typeof cell === 'string' ? cell : (cell as HtmlCell).html);

    it("reads a group row's return, cost basis and free rewards gain from the backend (selection_return)", () => {
        const figures = {first_date: DAY, last_date: DAY, total_pnl: '160', total_return: '0.1', cost_basis: 'KNOWN', free_reward_gain: '60'} as unknown as RewardLotGroupSchema;
        const head = groupHeadRow('g', rowsOf([summary(1, '100', '1000', 'KNOWN'), summary(2, '60', '50', 'FREE_REWARD')]), figures);
        expect(head.totalReturn).toBe(0.1);
        expect(head.freeRewardGain).toBe(60);
        expect(head.costBasis).toBe('KNOWN');
    });

    it('marks a group of free rewards only as such, and one with an unknown cost as unknown', () => {
        expect(groupCostBasis(rowsOf([summary(2, '60', '50', 'FREE_REWARD'), summary(3, '5', '0', 'FREE_REWARD')]))).toBe('FREE_REWARD');
        expect(groupCostBasis(rowsOf([summary(1, '100', '1000', 'KNOWN'), summary(2, null, null, 'UNKNOWN')]))).toBe('UNKNOWN');
    });

    it('shows the free rewards gain apart under the footer return', () => {
        const footer = cells.buildFooterCells(rowsOf([summary(1, '100', '1000', 'KNOWN'), summary(2, '60', '50', 'FREE_REWARD')]));
        expect(html(footer['total-return'])).toContain('data-testid="lot-free-reward-gain"');
    });

    it('shows «—» with its reason in the footer when a lot has no known cost', () => {
        const footer = cells.buildFooterCells(rowsOf([summary(1, '100', '1000', 'KNOWN'), summary(2, null, null, 'UNKNOWN')]));
        expect(html(footer['total-return'])).toContain('data-cost-basis="UNKNOWN"');
        expect(html(footer['total-pnl'])).toContain('data-cost-basis="UNKNOWN"');
        expect((footer['total-return'] as HtmlCell).tooltip?.text).toBeTruthy();
    });

    it("shows a free reward lot's gain and «—» with its reason for its return", () => {
        const [row] = rowsOf([summary(2, '60', '50', 'FREE_REWARD')]);
        expect(html(cells.gainCell(row.totalPnl, row.costBasis))).not.toContain('data-cost-basis');
        expect(html(cells.returnCell(row.totalReturn, row.costBasis))).toContain('data-cost-basis="FREE_REWARD"');
    });
});
