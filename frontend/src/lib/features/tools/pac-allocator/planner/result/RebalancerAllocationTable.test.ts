// @vitest-environment jsdom
/**
 * The Rebalancer's allocation table (F4a of project 67, step 3; contract §6.2): before, target and after for every Asset,
 * every cash entry and the «uninvested» row.
 *
 * The fixtures are engine answers, never edited:
 *   - `rebalancer-browser.json`, the G5 browser scenario: seven Assets, two cash entries with a target, no limit;
 *   - `rebalancer-t11-limits.json`, specification case T11 with a minimum on the Asset and a maximum on the cash.
 *   - `rebalancer-sales.json`, a plan that sells, invented data (lot PN-F4b of release 1.5): four Assets sold, one bought.
 * Every cell is a published field, compared with the planner's own formatter: nothing is computed and no translated
 * sentence is read. The minimum and maximum columns exist only when an entry carries a limit.
 */
import {get} from 'svelte/store';
import {flushSync} from 'svelte';
import {beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {render, screen, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft} from '../draft.svelte';
import {catalogCurrencyDigits, formatExactMoneyPlain, formatExactPercent} from '../format';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE} from '../profile';
import type {PlannerReadyResult, RebalancerSolution} from '../types';
import pacNoroad from './__fixtures__/pac-noroad-100.json';
import browser from './__fixtures__/rebalancer-browser.json';
import sales from './__fixtures__/rebalancer-sales.json';
import t11 from './__fixtures__/rebalancer-t11-limits.json';
import {resultNames} from './model';
import RebalancerAllocationTable from './RebalancerAllocationTable.svelte';

beforeAll(async () => {
    await setupI18n();
});

const contract = toolContractMap.portfolio_rebalancer['2.1.0'];

function mounted(fixture: {result: unknown}): RebalancerSolution {
    const result = contract.output.parse(fixture.result) as unknown as PlannerReadyResult;
    const solution = (result as unknown as {primary_solution: RebalancerSolution}).primary_solution;
    const draft = new PlannerDraft('EUR', 'invest_only', REBALANCER_PLANNER_PROFILE);
    render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerAllocationTable, childProps: {solution, names: resultNames(result), digits: catalogCurrencyDigits(result.catalogs.currencies), draft}}});
    flushSync();
    return solution;
}

const cellText = (rowId: string, column: string) => document.querySelector(`tr[data-row-id="${rowId}"] td[data-column-id="${column}"]`)?.textContent?.trim() ?? null;

describe('the Rebalancer allocation table', () => {
    it('one row per Asset, per cash entry, then the uninvested row’s two parts (TL-5)', () => {
        const solution = mounted(browser);
        expect(screen.getByTestId('rebalancer-planner-allocation-table')).toBeTruthy();
        const ids = [...document.querySelectorAll('tbody tr[data-row-id]')].map((row) => row.getAttribute('data-row-id'));
        expect(ids).toEqual([...solution.asset_rows.map((row) => row.asset_id), ...solution.cash_rows.map((row) => `cash:${row.broker_id}:${row.currency}`), 'untargeted_cash', 'costs']);
        expect([...document.querySelectorAll('[data-testid="rebalancer-planner-allocation-uninvested-note"]')].map((note) => note.getAttribute('data-kind'))).toEqual(['untargeted_cash', 'costs']);
    });

    it('before, target and after are the published fields, for an Asset, a cash entry and the uninvested row’s parts', () => {
        const solution = mounted(browser);
        const asset = solution.asset_rows[0];
        expect(cellText(asset.asset_id, 'beforeShare')).toBe(formatExactPercent(asset.before_weight));
        expect(cellText(asset.asset_id, 'beforeValue')).toBe(formatExactMoneyPlain(asset.before_value));
        expect(cellText(asset.asset_id, 'target')).toBe(formatExactPercent(asset.target_weight));
        expect(cellText(asset.asset_id, 'targetValue')).toBe(formatExactMoneyPlain(asset.target_value));
        expect(cellText(asset.asset_id, 'finalValue')).toBe(formatExactMoneyPlain(asset.final_value));
        expect(cellText(asset.asset_id, 'bought')).toBe(formatExactMoneyPlain(asset.buy_mid_value));
        const cash = solution.cash_rows[0];
        const cashId = `cash:${cash.broker_id}:${cash.currency}`;
        expect(cellText(cashId, 'beforeValue')).toBe(formatExactMoneyPlain(cash.before_value));
        expect(cellText(cashId, 'finalValue')).toBe(formatExactMoneyPlain(cash.final_value));
        expect(cellText(cashId, 'residual')).toBe(formatExactMoneyPlain(cash.residual, {signed: true}));
        // TL-5: the cash with no target (8 200,00 € → 321,73 € in the G5 answer) and the costs (0 → 0,02 €), each its published part.
        for (const kind of ['untargeted_cash', 'costs'] as const) {
            const part = solution.uninvested_row[kind];
            expect(cellText(kind, 'beforeShare'), kind).toBe(formatExactPercent(part.before_weight));
            expect(cellText(kind, 'beforeValue'), kind).toBe(formatExactMoneyPlain(part.before_value));
            expect(cellText(kind, 'finalValue'), kind).toBe(formatExactMoneyPlain(part.final_value));
            expect(cellText(kind, 'final'), kind).toBe(formatExactPercent(part.final_weight));
            // No target: the target cells are empty, never a computed zero.
            expect(cellText(kind, 'target'), kind).toBe('');
            expect(cellText(kind, 'targetValue'), kind).toBe('');
            expect(cellText(kind, 'residual'), kind).toBe('');
        }
        expect(formatExactMoneyPlain(solution.uninvested_row.untargeted_cash.before_value), 'PREMISE: the figures of the developer’s answer').toBe(formatExactMoneyPlain({value: {kind: 'finite_decimal', value: '8200'}, currency: 'EUR'}));
        expect(formatExactMoneyPlain(solution.uninvested_row.untargeted_cash.final_value)).toBe(formatExactMoneyPlain({value: {kind: 'finite_decimal', value: '321.73'}, currency: 'EUR'}));
    });

    it('the minimum and maximum columns appear only when an entry carries a limit', () => {
        mounted(browser);
        expect(screen.queryByTestId('dt-header-minimum')).toBeNull();
        expect(screen.queryByTestId('dt-header-maximum')).toBeNull();
    });

    it('a limit on an Asset and on a cash entry shows in its column', () => {
        document.body.innerHTML = '';
        const solution = mounted(t11);
        const asset = solution.asset_rows[0];
        const cash = solution.cash_rows[0];
        expect(screen.getByTestId('dt-header-minimum')).toBeTruthy();
        expect(screen.getByTestId('dt-header-maximum')).toBeTruthy();
        expect(cellText(asset.asset_id, 'minimum')).toBe(formatExactMoneyPlain(asset.minimum!));
        expect(cellText(`cash:${cash.broker_id}:${cash.currency}`, 'maximum')).toBe(formatExactMoneyPlain(cash.maximum!));
        expect(cellText(asset.asset_id, 'maximum')).toBe('');
    });
});

describe('the value sold (lot PN-F4b)', () => {
    it('a plan that sells has a column for it: the published value on every Asset, none on the other rows', () => {
        const solution = mounted(sales);
        expect(solution.asset_rows.filter((row) => formatExactMoneyPlain(row.sell_mid_value) !== formatExactMoneyPlain(row.buy_mid_value)).length, 'PREMISE: sold and bought differ').toBe(solution.asset_rows.length);
        expect(screen.getByTestId('dt-header-sold').textContent).toContain(get(t)('tools.portfolioRebalancer.planner.result.allocation.sold'));
        for (const row of solution.asset_rows) {
            expect(cellText(row.asset_id, 'sold'), row.asset_id).toBe(formatExactMoneyPlain(row.sell_mid_value));
            expect(cellText(row.asset_id, 'bought'), row.asset_id).toBe(formatExactMoneyPlain(row.buy_mid_value));
        }
        expect(cellText('costs', 'sold')).toBe('');
    });

    it('a plan that only buys has no such column', () => {
        mounted(browser);
        expect(screen.getByTestId('dt-header-bought')).toBeTruthy();
        expect(screen.queryByTestId('dt-header-sold')).toBeNull();
    });

    it('nor has the PAC, not even among the columns it hides', () => {
        const result = toolContractMap.pac_allocator['2.1.0'].output.parse(pacNoroad.result) as unknown as PlannerReadyResult;
        const solution = (result as unknown as {primary_solution: RebalancerSolution}).primary_solution;
        const draft = new PlannerDraft('EUR', 'invest_only', PAC_PLANNER_PROFILE);
        render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: RebalancerAllocationTable, childProps: {solution, names: resultNames(result), digits: catalogCurrencyDigits(result.catalogs.currencies), draft}}});
        flushSync();
        expect(screen.getByTestId('dt-header-target')).toBeTruthy();
        expect(screen.queryByTestId('dt-header-sold')).toBeNull();
    });
});

describe('the PAC’s cash rows (PN-CASSA of release 1.5)', () => {
    /**
     * No engine answer with a weighted PAC cash is among the fixtures: a row with a weight has the Rebalancer's form (the
     * contract's union), so one is put, in memory, on the first cash cell of a PAC answer.
     */
    function pacMounted(weighted: number, allTheCash: object | null = null): RebalancerSolution {
        const answer = structuredClone(pacNoroad.result) as unknown as {primary_solution: {cash_rows: Array<{broker_id: string; currency: string}>; other_cash_row: object | null}};
        answer.primary_solution.other_cash_row = allTheCash;
        const rows = answer.primary_solution.cash_rows;
        for (let index = 0; index < weighted; index += 1) {
            rows[index] = {...structuredClone(browser.result.primary_solution.cash_rows[0]), broker_id: rows[index].broker_id, currency: rows[index].currency};
        }
        const result = toolContractMap.pac_allocator['2.1.0'].output.parse(answer) as unknown as PlannerReadyResult;
        const solution = (result as unknown as {primary_solution: RebalancerSolution}).primary_solution;
        const draft = new PlannerDraft('EUR', 'invest_only', PAC_PLANNER_PROFILE);
        render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: RebalancerAllocationTable, childProps: {solution, names: resultNames(result), digits: catalogCurrencyDigits(result.catalogs.currencies), draft}}});
        flushSync();
        return solution;
    }

    const id = (row: {broker_id: string; currency: string}) => `cash:${row.broker_id}:${row.currency}`;

    it('a cash with a weight shows its target and weights; the note stays while another has limits alone', () => {
        const solution = pacMounted(1);
        const [weighted, limited] = solution.cash_rows;
        expect(cellText(id(weighted), 'target')).toBe(formatExactPercent(weighted.target_weight));
        expect(cellText(id(weighted), 'targetValue')).toBe(formatExactMoneyPlain(weighted.target_value));
        expect(cellText(id(weighted), 'finalValue')).toBe(formatExactMoneyPlain(weighted.final_value));
        expect(cellText(id(limited), 'target')).toBe('—');
        expect(screen.getByTestId('pac-planner-allocation-cash-note')).toBeTruthy();
    });

    it('no note when every cash row has a weight: each is a part of the 100 %', () => {
        pacMounted(2);
        expect(screen.queryByTestId('pac-planner-allocation-cash-note')).toBeNull();
    });

    it('«All the cash» with limits alone brings the note too, one only (§9.68)', () => {
        pacMounted(2, {final_value: browser.result.primary_solution.cash_rows[0].final_value, minimum: null, maximum: null});
        expect(screen.getAllByTestId('pac-planner-allocation-cash-note')).toHaveLength(1);
        expect(screen.queryByTestId('pac-planner-allocation-other-cash-note')).toBeNull();
    });
});

describe('the row of «All the cash» (release 1.5)', () => {
    /** The G5 answer with «All the cash»: its first cash row's figures, or its final value and a minimum alone. */
    function withAllTheCash(weighted: boolean) {
        const result = structuredClone(browser.result) as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
        const solution = result.primary_solution;
        const {broker_id, currency, ...row} = solution.cash_rows[0];
        solution.other_cash_row = weighted ? row : {final_value: row.final_value, minimum: row.final_value, maximum: null};
        return {result};
    }
    const ids = () => [...document.querySelectorAll('tbody tr[data-row-id]')].map((item) => item.getAttribute('data-row-id'));
    const notes = () => [...document.querySelectorAll('[data-testid="rebalancer-planner-allocation-uninvested-note"]')].map((note) => note.getAttribute('data-kind'));

    it('with a target it takes the place of the cash with no target, its row and its note', () => {
        const solution = mounted(withAllTheCash(true));
        const row = solution.other_cash_row as Extract<NonNullable<RebalancerSolution['other_cash_row']>, {target_weight: unknown}>;
        expect(ids()).toEqual([...solution.asset_rows.map((item) => item.asset_id), ...solution.cash_rows.map((item) => `cash:${item.broker_id}:${item.currency}`), 'other_cash', 'costs']);
        expect(notes()).toEqual(['costs']);
        expect(cellText('other_cash', 'item')).toContain(get(t)('tools.portfolioRebalancer.planner.targets.otherCashRest'));
        expect(cellText('other_cash', 'target')).toBe(formatExactPercent(row.target_weight));
        expect(cellText('other_cash', 'finalValue')).toBe(formatExactMoneyPlain(row.final_value));
        // It is a part of the 100 % here: no line says otherwise.
        expect(screen.queryByTestId('rebalancer-planner-allocation-other-cash-note')).toBeNull();
    });

    it('with limits alone it shows its value and limits, «—» elsewhere, beside the cash with no target', () => {
        const solution = mounted(withAllTheCash(false));
        const value = formatExactMoneyPlain(solution.other_cash_row!.final_value);
        expect(ids().slice(-3)).toEqual(['other_cash', 'untargeted_cash', 'costs']);
        expect(cellText('other_cash', 'finalValue')).toBe(value);
        expect(cellText('other_cash', 'minimum')).toBe(value);
        expect(cellText('other_cash', 'maximum')).toBe('');
        for (const column of ['beforeShare', 'target', 'final', 'beforeValue', 'targetValue', 'residual']) expect(cellText('other_cash', column), column).toBe('—');
        // §9.68: one line under the table says it repeats the cash with no target, naming both as the table does.
        const values = {name: get(t)('tools.portfolioRebalancer.planner.targets.otherCashRest'), untargeted: get(t)('tools.portfolioRebalancer.planner.result.allocation.untargetedCash')};
        expect(screen.getByTestId('rebalancer-planner-allocation-other-cash-note').textContent?.trim()).toBe(get(t)('tools.portfolioRebalancer.planner.result.allocation.otherCashNote', {values}));
        expect(screen.queryByTestId('rebalancer-planner-allocation-cash-note'), 'the PAC’s line is the PAC’s').toBeNull();
    });
});
