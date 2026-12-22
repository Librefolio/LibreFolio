// @vitest-environment jsdom
/**
 * «Taxes of the plan» (`TaxSummary.svelte`, lot PN-F4b of release 1.5): the taxes of a Rebalancer plan that sells.
 *
 * The base is `rebalancer-sales.json`, an engine answer (`plan_rebalancing`) to a scenario with invented data, never edited,
 * read through the Rebalancer's own codecs as the run does. It has one basket row (Broker X), one amount to set aside
 * (Broker Y), three Asset types (one of them without a type) and a foreign withholding on one sale. What it lacks (no tax to pay, a
 * loss left over, the Brokers declared together, two amounts to set aside) is set on a clone of the parsed solution and given
 * to the component as it is.
 *
 * Every figure is a published field. One clone proves it: its rows do not add up to its totals, nor its totals to anything
 * else shown, so a component that summed would show another number. Figures are compared with the planner's own formatters
 * and sentences with the catalogue at their key: nothing reads a translated text.
 */
import {get} from 'svelte/store';
import {flushSync, tick} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, render, screen, setupI18n, within} from '$test/component';
import {t} from '$lib/i18n';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {catalogCurrencyDigits, formatExactMoneyPlain, formatPlannerMoneyPlain} from '../format';
import {REBALANCER_PLANNER_PROFILE} from '../profile';
import type {PlannerExactMoney, PlannerReadyResult, PlannerResolvedRequest, RebalancerSolution} from '../types';
import {planLookup, resultNames, type ResultNames} from './model';
import sales from './__fixtures__/rebalancer-sales.json';
import TaxSummary from './TaxSummary.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

const P = 'rebalancer-planner-taxes';
const S = 'tools.portfolioRebalancer.planner.result.taxes';
const TOTALS = ['broker_withheld_tax', 'self_reserved_tax', 'foreign_withholding_tax'] as const;
const contract = toolContractMap.portfolio_rebalancer['2.1.0'];
const digits = catalogCurrencyDigits([
    {currency: 'EUR', minor_unit: '0.01'},
    {currency: 'USD', minor_unit: '0.01'},
]);

/** Whitespace collapsed, on both sides: a formatter may write a no-break space where the DOM read has a space. */
const norm = (value: string) => value.replace(/\s+/g, ' ').trim();
const text = (element: Element | null | undefined) => (element ? norm(element.textContent ?? '') : null);
const money = (value: string): PlannerExactMoney => ({value: {kind: 'finite_decimal', value}, currency: 'EUR'});
const shown = (value: PlannerExactMoney) => norm(formatExactMoneyPlain(value, {digits}));
const eur = (value: string) => shown(money(value));

function tr(key: string): string {
    const sentence = get(t)(key);
    // Not the raw key on both sides of a comparison: the catalogue holds it.
    expect(sentence, key).not.toBe(key);
    return norm(sentence);
}

/** The engine's answer, with a clone of its solution changed by the case. */
function mounted(change: (solution: Json) => void = () => {}): {solution: RebalancerSolution; names: ResultNames} {
    const result = contract.output.parse(sales.result) as unknown as PlannerReadyResult;
    const request = contract.input.parse(sales.request) as unknown as PlannerResolvedRequest;
    const solution = structuredClone((result as unknown as Json).primary_solution) as Json;
    change(solution);
    const names = resultNames(result);
    render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: TaxSummary, childProps: {solution, names, lookup: planLookup(result, request, names), digits}}});
    flushSync();
    return {solution: solution as unknown as RebalancerSolution, names};
}

const total = (field: (typeof TOTALS)[number]) => text(screen.getAllByTestId(`${P}-total`).find((item) => item.getAttribute('data-total') === field));
/** The basket cell of a scope (a Broker, or `declared`), and the figures of its row by their test id. */
const basket = (scope: string) => screen.getAllByTestId(`${P}-basket`).find((cell) => cell.getAttribute('data-scope') === scope)!;
const figures = (scope: string) => Object.fromEntries(['gains', 'losses', 'carried', 'taxable', 'tax', 'left'].map((id) => [id, text(within(basket(scope).closest('tr') as HTMLElement).getByTestId(`${P}-${id}`))]));
const types = () => screen.getAllByTestId(`${P}-type`);

describe('the taxes of a Rebalancer plan', () => {
    it('says they are estimates, and shows the three totals of the money lost', () => {
        const {solution} = mounted();
        expect(text(screen.getByTestId(`${P}-disclaimer`))).toBe(tr(`${S}.disclaimer`));
        expect(screen.getAllByTestId(`${P}-total`).map((item) => item.getAttribute('data-total'))).toEqual([...TOTALS]);
        for (const field of TOTALS) expect(total(field), field).toContain(shown(solution.plan_accounts.money_lost[field]));
    });

    it('one row per basket: where it is, its name, and its six published figures', () => {
        const {solution, names} = mounted();
        const [row] = solution.tax_basket_rows;
        expect(screen.getAllByTestId(`${P}-basket`)).toHaveLength(1);
        const cell = basket('broker-x');
        expect(cell.getAttribute('data-basket')).toBe('basket:1');
        expect(text(cell)).toContain(names.broker('broker-x'));
        expect(text(cell)).toContain(sales.request.tax.baskets[0].name);
        expect(figures('broker-x')).toEqual({
            gains: shown(row.weighted_gains),
            losses: shown(row.weighted_losses),
            carried: shown(row.carried_losses_used),
            taxable: shown(row.taxable),
            tax: shown(row.tax),
            left: shown(row.loss_left),
        });
    });

    it('losses that cover the gains: no tax, nothing left, and the totals at zero still shown (specification case T8)', () => {
        mounted((solution) => {
            Object.assign(solution.tax_basket_rows[0], {weighted_gains: money('500'), weighted_losses: money('500'), carried_losses_used: money('0'), taxable: money('0'), tax: money('0'), loss_left: money('0')});
            for (const field of TOTALS) solution.plan_accounts.money_lost[field] = money('0');
        });
        expect(figures('broker-x')).toMatchObject({taxable: eur('0'), tax: eur('0'), left: eur('0')});
        for (const field of TOTALS) expect(total(field), field).toContain(eur('0'));
    });

    // The gain of 300 goes to no basket, so it is taxed in full: its 78 are in the total only, and the loss stays whole.
    it('a gain without a basket beside a loss of 300: a tax of 78 in the total, the loss left on its row (specification case T9)', () => {
        mounted((solution) => {
            Object.assign(solution.tax_basket_rows[0], {weighted_gains: money('0'), weighted_losses: money('300'), carried_losses_used: money('0'), taxable: money('0'), tax: money('0'), loss_left: money('300')});
            solution.plan_accounts.money_lost.broker_withheld_tax = money('78');
        });
        expect(total('broker_withheld_tax')).toContain(eur('78'));
        expect(figures('broker-x')).toEqual({gains: eur('0'), losses: eur('300'), carried: eur('0'), taxable: eur('0'), tax: eur('0'), left: eur('300')});
    });

    it('the Brokers you declare yourself are one scope, with a name of its own, on a row beside a Broker’s', () => {
        mounted((solution) => {
            solution.tax_basket_rows.push({...structuredClone(solution.tax_basket_rows[0]), scope: {kind: 'declared'}, tax: money('78')});
        });
        expect(screen.getAllByTestId(`${P}-basket`)).toHaveLength(2);
        expect(figures('declared').tax).toBe(eur('78'));
        expect(figures('broker-x').tax).not.toBe(eur('78'));
        expect(text(basket('declared'))).toContain(tr('tools.portfolioRebalancer.planner.tax.carriedDeclared'));
        expect(text(basket('declared'))).toContain(sales.request.tax.baskets[0].name);
    });

    it('the tax the Broker withholds and the withholding abroad are two totals, never one', () => {
        mounted((solution) => {
            solution.plan_accounts.money_lost.broker_withheld_tax = money('234');
            solution.plan_accounts.money_lost.foreign_withholding_tax = money('100');
        });
        expect(total('broker_withheld_tax')).toContain(eur('234'));
        expect(total('foreign_withholding_tax')).toContain(eur('100'));
        expect(text(screen.getByTestId(P))).not.toContain(eur('334'));
    });

    it('with no basket there is no table, and the note on the gains without one stays', () => {
        mounted((solution) => {
            solution.tax_basket_rows = [];
        });
        const root = screen.getByTestId(P);
        expect(text(within(root).getByTestId(`${P}-no-basket-note`))).toBe(tr(`${S}.noBasketNote`));
        expect(root.querySelector('table')).toBeNull();
        expect(screen.queryByTestId(`${P}-basket`)).toBeNull();
    });

    it('with a basket the note on the gains without one is there too', () => {
        mounted();
        expect(screen.getAllByTestId(`${P}-basket`)).toHaveLength(1);
        expect(screen.getByTestId(`${P}-no-basket-note`)).toBeTruthy();
    });

    it('gains, losses and tax by Asset type, an Asset with no type included', () => {
        const {solution} = mounted();
        expect(types().map((item) => item.getAttribute('data-asset-class'))).toEqual(['bond', 'stock', '']);
        const labels = ['assets.types.BOND', 'assets.types.STOCK', `${S}.noType`];
        solution.asset_type_tax_rows.forEach((row, index) => {
            const tile = within(types()[index]);
            expect(text(types()[index])).toContain(tr(labels[index]));
            expect(text(tile.getByTestId(`${P}-type-gain`)), 'gain').toContain(shown(row.realized_gain));
            expect(text(tile.getByTestId(`${P}-type-loss`)), 'loss').toContain(shown(row.realized_loss));
            expect(text(tile.getByTestId(`${P}-type-tax`)), 'tax').toContain(shown(row.tax));
        });
    });

    it('says under the Asset types that the foreign withholding is in the detail of each sale', () => {
        const {solution} = mounted();
        expect(
            solution.order_rows.filter((order) => order.kind === 'sell' && order.foreign_withholding_tax.amount !== '0').map((order) => order.asset_id),
            'PREMISE: one sale with a withholding',
        ).toEqual(['stock-us']);
        const note = screen.getByTestId(`${P}-withholding-note`);
        expect(text(note)).toBe(tr(`${S}.withholdingInSales`));
        expect(types().at(-1)!.compareDocumentPosition(note) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    it('and says nothing of it when no sale has one, whatever the total says', () => {
        const {solution} = mounted((plan) => {
            for (const order of plan.order_rows) if (order.kind === 'sell') order.foreign_withholding_tax.amount = '0';
        });
        expect(solution.plan_accounts.money_lost.foreign_withholding_tax, 'PREMISE: the total is untouched').toEqual(money('44.24'));
        expect(types()).toHaveLength(3);
        expect(screen.queryByTestId(`${P}-withholding-note`)).toBeNull();
    });

    it('what to set aside, per Broker and currency, each in its own', () => {
        const {solution, names} = mounted((plan) => {
            plan.tax_reserves.push({broker_id: 'broker-y', amount: {amount: '12.5', currency: 'USD'}});
        });
        const rows = screen.getAllByTestId(`${P}-reserve`);
        expect(rows.map((row) => [row.getAttribute('data-broker'), row.getAttribute('data-currency')])).toEqual([
            ['broker-y', 'EUR'],
            ['broker-y', 'USD'],
        ]);
        solution.tax_reserves.forEach((reserve, index) => {
            expect(text(rows[index])).toContain(names.broker(reserve.broker_id));
            expect(text(rows[index])).toContain(norm(formatPlannerMoneyPlain(reserve.amount.amount, reserve.amount.currency, {digits})));
        });
        expect(screen.queryByTestId(`${P}-no-reserves`)).toBeNull();
    });

    it('with nothing to set aside it says so', () => {
        mounted((solution) => {
            solution.tax_reserves = [];
        });
        expect(text(screen.getByTestId(`${P}-no-reserves`))).toBe(tr(`${S}.noReserves`));
        expect(screen.queryByTestId(`${P}-reserve`)).toBeNull();
    });

    it('every figure is the published one, never a sum: rows that do not add up to the totals', () => {
        mounted((solution) => {
            const lost = solution.plan_accounts.money_lost;
            Object.assign(lost, {broker_withheld_tax: money('1000'), self_reserved_tax: money('2000'), foreign_withholding_tax: money('4000')});
            // Gains less losses less earlier losses is not the taxable amount, and no rate turns that into the tax.
            Object.assign(solution.tax_basket_rows[0], {weighted_gains: money('11'), weighted_losses: money('13'), carried_losses_used: money('17'), taxable: money('19'), tax: money('23'), loss_left: money('29')});
            solution.asset_type_tax_rows.forEach((row: Json, index: number) => Object.assign(row, {realized_gain: money(`${31 + index}`), realized_loss: money(`${41 + index}`), tax: money(`${51 + index}`)}));
            solution.tax_reserves[0].amount.amount = '61';
        });
        expect(total('broker_withheld_tax')).toContain(eur('1000'));
        expect(total('self_reserved_tax')).toContain(eur('2000'));
        expect(total('foreign_withholding_tax')).toContain(eur('4000'));
        expect(figures('broker-x')).toEqual({gains: eur('11'), losses: eur('13'), carried: eur('17'), taxable: eur('19'), tax: eur('23'), left: eur('29')});
        types().forEach((tile, index) => {
            expect(text(within(tile).getByTestId(`${P}-type-gain`))).toContain(eur(`${31 + index}`));
            expect(text(within(tile).getByTestId(`${P}-type-loss`))).toContain(eur(`${41 + index}`));
            expect(text(within(tile).getByTestId(`${P}-type-tax`))).toContain(eur(`${51 + index}`));
        });
        expect(text(screen.getByTestId(`${P}-reserve`))).toContain(eur('61'));
    });

    it('every amount is masked with privacy on, and shown again with it off', async () => {
        const {solution} = mounted();
        const amounts = () => ['total', 'gains', 'losses', 'carried', 'taxable', 'tax', 'left', 'type-gain', 'type-loss', 'type-tax', 'reserve'].flatMap((id) => screen.getAllByTestId(`${P}-${id}`).map((element) => [id, text(element) ?? ''] as const));
        const published = shown(solution.plan_accounts.money_lost.self_reserved_tax);
        expect(total('self_reserved_tax')).toContain(published);

        setPrivacyEnabled(true);
        flushSync();
        await tick();
        // Three totals, six figures of the basket, three per Asset type, one amount to set aside.
        expect(amounts()).toHaveLength(3 + 6 + 9 + 1);
        for (const [id, value] of amounts()) {
            expect(value, id).toContain(PRIVACY_PLACEHOLDER);
            expect(value, `${id}: no digit left`).not.toMatch(/\d/);
        }

        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(total('self_reserved_tax')).toContain(published);
    });
});
