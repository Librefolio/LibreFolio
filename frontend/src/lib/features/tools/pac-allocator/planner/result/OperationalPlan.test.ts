// @vitest-environment jsdom
/**
 * The Rebalancer's operational plan (F4a of project 67, step 2; contract §6.3, M12).
 *
 * The fixture is the engine's answer to the G5 browser scenario (`rebalancer-browser.json`, never edited): under the cash
 * rule (lot CR) a transfer of euros between Brokers (1), the currency exchange it pays for on the receiving Broker (2), then
 * the purchases. The plan shows the numbered
 * steps in the backend's counter, transfers as steps of their own, and the purchases in one «Purchases on {broker}»
 * section per Broker, each order keeping its counter number. Figures are compared with the planner's own formatter and the
 * heading with the catalogue at its key: nothing reads a translated sentence.
 *
 * The sales (lot PN-F4b of release 1.5): `rebalancer-sales.json`, an engine answer to a scenario with invented data, never
 * edited. What it lacks is set on a clone of the parsed solution, given to the component as it is.
 */
import {get} from 'svelte/store';
import {flushSync} from 'svelte';
import {beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {t} from '$lib/i18n';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft} from '../draft.svelte';
import {catalogCurrencyDigits, formatExactMoneyPlain, formatPlannerMoneyPlain} from '../format';
import {REBALANCER_PLANNER_PROFILE} from '../profile';
import type {PlannerReadyResult, PlannerResolvedRequest, RebalancerSellRow, RebalancerSolution} from '../types';
import browser from './__fixtures__/rebalancer-browser.json';
import sales from './__fixtures__/rebalancer-sales.json';
import {planLookup, resultNames} from './model';
import OperationalPlan from './OperationalPlan.svelte';

beforeAll(async () => {
    await setupI18n();
});

const contract = toolContractMap.portfolio_rebalancer['2.1.0'];
const P = 'rebalancer-planner';

function mounted(fixture: {request: unknown; result: unknown} = browser, change: (solution: RebalancerSolution) => void = () => {}): {solution: RebalancerSolution; names: ReturnType<typeof resultNames>; onorder: ReturnType<typeof vi.fn>} {
    const result = contract.output.parse(fixture.result) as unknown as PlannerReadyResult;
    const request = contract.input.parse(fixture.request) as unknown as PlannerResolvedRequest;
    const solution = structuredClone((result as unknown as {primary_solution: RebalancerSolution}).primary_solution);
    change(solution);
    const onorder = vi.fn();
    const names = resultNames(result);
    const lookup = planLookup(result, request, names);
    const draft = new PlannerDraft('EUR', 'invest_only', REBALANCER_PLANNER_PROFILE);
    render(ProfileHarness, {
        props: {
            profile: REBALANCER_PLANNER_PROFILE,
            child: OperationalPlan,
            childProps: {solution, names, lookup, digits: catalogCurrencyDigits(result.catalogs.currencies), draft, onorder},
        },
    });
    flushSync();
    return {solution, names, onorder};
}

describe('the Rebalancer operational plan', () => {
    it('numbers the steps on the backend counter, transfers as steps of their own', () => {
        const {solution} = mounted();
        const steps = screen.getAllByTestId(`${P}-plan-step`);
        expect(steps.map((step) => [step.getAttribute('data-kind'), step.getAttribute('data-sequence')])).toEqual([
            ['transfer', '1'],
            ['conversion', '2'],
        ]);
        // A transfer says where the money goes, and how much, through the planner's formatter.
        const first = solution.transfers.find((transfer) => transfer.sequence === 1)!;
        const sentence = within(steps[0]).getByTestId(`${P}-plan-sentence`);
        expect(sentence.getAttribute('data-broker')).toBe(first.destination_broker_id);
        expect(sentence.getAttribute('data-source-broker')).toBe(first.source_broker_id);
        expect(sentence.getAttribute('data-currency')).toBe(first.amount.currency);
        expect(within(steps[0]).getByTestId(`${P}-plan-amount`).textContent).toBe(formatPlannerMoneyPlain(first.amount.amount, first.amount.currency));
    });

    it('orders are grouped in a buys section per broker, each keeping its counter number', () => {
        const {solution, names} = mounted();
        const sections = screen.getAllByTestId(`${P}-plan-orders`);
        const brokers = [...new Set(solution.order_rows.map((order) => order.broker_id))];
        expect(sections.map((section) => section.getAttribute('data-broker'))).toEqual(brokers);
        for (const section of sections) {
            const brokerId = section.getAttribute('data-broker')!;
            const title = within(section).getByTestId(`${P}-plan-orders-title`).textContent?.trim() ?? '';
            expect(title).toBe(get(t)('tools.portfolioRebalancer.planner.result.plan.buysAt', {values: {broker: names.broker(brokerId)}}));
            // Not the raw key on both sides: the catalogue resolved it, with the Broker's name in it.
            expect(title).toContain(names.broker(brokerId));
            expect(title).not.toContain('buysAt');
            const cells = within(section).getAllByTestId(`${P}-plan-order`);
            const expected = solution.order_rows.filter((order) => order.broker_id === brokerId).sort((a, b) => a.sequence - b.sequence);
            expect(cells.map((cell) => cell.getAttribute('data-order'))).toEqual(expected.map((order) => order.order_id));
            expect(cells.map((cell) => cell.textContent?.trim().split(/\s/)[0])).toEqual(expected.map((order) => String(order.sequence)));
        }
    });
});

describe('the sales of the Rebalancer plan (lot PN-F4b)', () => {
    const S = 'tools.portfolioRebalancer.planner.result';
    const tr = (key: string, values?: Record<string, string>) => {
        const sentence = get(t)(key, values ? {values} : undefined);
        // Not the raw key on both sides of a comparison: the catalogue holds it.
        expect(sentence, key).not.toBe(key);
        return sentence.replace(/\s+/g, ' ').trim();
    };
    const text = (element: Element | null | undefined) => element?.textContent?.replace(/\s+/g, ' ').trim() ?? null;
    const sellRows = (solution: RebalancerSolution) => (solution.order_rows as readonly {kind: string}[]).filter((row): row is RebalancerSellRow => row.kind === 'sell');
    const saleOf = (solution: RebalancerSolution, assetId: string) => sellRows(solution).find((row) => row.asset_id === assetId)!;
    const sections = () => screen.getAllByTestId(`${P}-plan-sales`);
    const sectionAt = (brokerId: string) => sections().find((section) => section.getAttribute('data-broker') === brokerId)!;
    const cells = (section: HTMLElement) => within(section).getAllByTestId(`${P}-plan-order`);
    /** The Asset cell of a sale, and the table row it is in. */
    const cellOf = (order: RebalancerSellRow) => screen.getAllByTestId(`${P}-plan-order`).find((cell) => cell.getAttribute('data-order') === order.order_id)!;
    const rowOf = (order: RebalancerSellRow) => cellOf(order).closest('tr') as HTMLElement;
    const offset = (order: RebalancerSellRow) => rowOf(order).querySelector(`[data-testid="${P}-plan-order-offset"]`);

    it('steps and sales follow the counter, and the purchases come last', () => {
        mounted(sales);
        const shown = [...document.querySelectorAll<HTMLElement>(['plan-step', 'plan-sales', 'plan-orders'].map((id) => `[data-testid="${P}-${id}"]`).join(', '))];
        expect(shown.map((element) => [element.dataset.testid?.slice(P.length + 1), element.dataset.sequence ?? element.dataset.broker])).toEqual([
            ['plan-step', '1'],
            ['plan-sales', 'broker-x'],
            ['plan-sales', 'broker-y'],
            ['plan-step', '6'],
            ['plan-step', '7'],
            ['plan-step', '8'],
            ['plan-orders', 'broker-y'],
        ]);
    });

    it('one section of sales per Broker, named, each sale with its number, its gain and its reason', () => {
        const {solution, names} = mounted(sales);
        expect(sections()).toHaveLength(2);
        for (const section of sections()) {
            const brokerId = section.getAttribute('data-broker')!;
            expect(text(within(section).getByTestId(`${P}-plan-sales-title`))).toBe(tr(`${S}.plan.sellsAt`, {broker: names.broker(brokerId)}));
            const expected = sellRows(solution).filter((order) => order.broker_id === brokerId);
            expect(cells(section).map((cell) => cell.getAttribute('data-order'))).toEqual(expected.map((order) => order.order_id));
            expect(cells(section).map((cell) => text(cell)?.split(' ')[0])).toEqual(expected.map((order) => String(order.sequence)));
            expect(cells(section).map((cell) => [cell.dataset.kind, cell.dataset.reason])).toEqual(expected.map((order) => ['sell', order.reason]));
            for (const order of expected) expect(text(rowOf(order).querySelector(`[data-testid="${P}-plan-sale-gain"]`)), order.asset_id).toBe(formatExactMoneyPlain(order.realized_gain, {signed: true}).replace(/\s+/g, ' '));
        }
        expect(cells(sectionAt('broker-x')).map((cell) => cell.dataset.gain)).toEqual(['minus', 'plus', 'plus']);
    });

    it('a sale with neither gain nor loss is a zero', () => {
        const {solution} = mounted(sales, (plan) => {
            saleOf(plan, 'etf-y').realized_gain = {value: {kind: 'finite_decimal', value: '0'}, currency: 'EUR'};
        });
        expect(cellOf(saleOf(solution, 'etf-y')).dataset.gain).toBe('zero');
    });

    it('the purchases stay in their own section, which holds no sale', () => {
        const {solution} = mounted(sales);
        const purchases = screen.getAllByTestId(`${P}-plan-orders`).flatMap(cells);
        expect(purchases.map((cell) => cell.getAttribute('data-order'))).toEqual(solution.order_rows.filter((order) => order.kind === 'buy').map((order) => order.order_id));
        expect(purchases.filter((cell) => cell.dataset.kind === 'sell')).toEqual([]);
    });

    it('sales are listed in the backend’s order: a gain numbered before a loss stays first', () => {
        const {solution} = mounted(sales, (plan) => {
            saleOf(plan, 'stock-loss').sequence = 3;
            saleOf(plan, 'fund').sequence = 2;
        });
        expect(cells(sectionAt('broker-x')).map((cell) => cell.getAttribute('data-order'))).toEqual(['fund', 'stock-loss', 'stock-us'].map((asset) => saleOf(solution, asset).order_id));
    });

    it('the offsetting badge is on the sale the backend says offsets', () => {
        const {solution} = mounted(sales);
        expect(sellRows(solution).map((order) => [order.asset_id, offset(order) !== null])).toEqual([
            ['stock-loss', true],
            ['fund', false],
            ['stock-us', false],
            ['etf-y', false],
        ]);
        expect(text(offset(saleOf(solution, 'stock-loss')))).toContain(tr(`${S}.plan.offset`));
    });

    // The reason is the backend's: a sale at a loss may be there for the targets, and the sign of the gain says nothing of it.
    it('the badge reads the reason, never the sign of the gain', () => {
        const {solution} = mounted(sales, (plan) => {
            saleOf(plan, 'stock-loss').reason = 'rebalancing';
            saleOf(plan, 'fund').reason = 'loss_offset';
        });
        expect(cellOf(saleOf(solution, 'stock-loss')).dataset.gain).toBe('minus');
        expect(offset(saleOf(solution, 'stock-loss'))).toBeNull();
        expect(cellOf(saleOf(solution, 'fund')).dataset.gain).toBe('plus');
        expect(offset(saleOf(solution, 'fund'))).not.toBeNull();
    });

    it('the note on the currencies is on the Broker whose sales carry its key', () => {
        mounted(sales);
        expect(text(within(sectionAt('broker-x')).getByTestId(`${P}-plan-sales-currencies-note`))).toBe(tr(`${S}.plan.taxCurrenciesNote`));
        expect(within(sectionAt('broker-y')).queryByTestId(`${P}-plan-sales-currencies-note`)).toBeNull();
    });

    it('with no sale carrying the key there is no note, whatever the tax scopes say', () => {
        const {solution} = mounted(sales, (plan) => {
            for (const order of sellRows(plan)) order.explanation_keys = [];
        });
        expect(
            solution.tax_scope_rows.some((row) => row.nets_across_currencies),
            'PREMISE',
        ).toBe(true);
        expect(sections()).toHaveLength(2);
        expect(screen.queryByTestId(`${P}-plan-sales-currencies-note`)).toBeNull();
    });

    it('a plan that sells has its own hint, and says once that the losses come first', () => {
        mounted(sales);
        expect(text(screen.getByTestId(`${P}-plan-losses-first`))).toBe(tr(`${S}.plan.lossesFirst`));
        const plan = text(screen.getByTestId(`${P}-plan`));
        expect(plan).toContain(tr(`${S}.plan.sequenceHintSales`));
        expect(plan).not.toContain(tr(`${S}.plan.sequenceHint`));
    });

    it('a plan that only buys keeps its hint, with nothing about sales', () => {
        mounted();
        expect(screen.getAllByTestId(`${P}-plan-orders`).length).toBeGreaterThan(0);
        expect(text(screen.getByTestId(`${P}-plan`))).toContain(tr(`${S}.plan.sequenceHint`));
        expect(screen.queryByTestId(`${P}-plan-sales`)).toBeNull();
        expect(screen.queryByTestId(`${P}-plan-losses-first`)).toBeNull();
    });

    it('«Detail» of a sale gives that sale to the parent', async () => {
        const {solution, onorder} = mounted(sales);
        const sale = saleOf(solution, 'stock-us');
        // jsdom has no layout: the menu closes on an anchor of no size.
        const kebab = within(rowOf(sale)).getByTestId(/^row-actions-/);
        vi.spyOn(kebab, 'getBoundingClientRect').mockReturnValue(new DOMRect(10, 10, 24, 24));
        await fireEvent.click(kebab);
        flushSync();
        await fireEvent.click(await screen.findByTestId(`${P}-plan-order-detail`));
        expect(onorder).toHaveBeenCalledTimes(1);
        expect(onorder.mock.calls[0][0]).toMatchObject({kind: 'sell', order_id: sale.order_id});
    });
});
