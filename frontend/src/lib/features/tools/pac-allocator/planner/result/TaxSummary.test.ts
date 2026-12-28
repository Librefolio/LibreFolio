// @vitest-environment jsdom
/**
 * «Taxes of the plan» (`TaxSummary.svelte`, lot PN-F4b of release 1.5): the taxes of a Rebalancer plan that sells.
 *
 * The base is `rebalancer-sales.json`, an engine answer (`plan_rebalancing`) to a scenario with invented data, never edited,
 * read through the Rebalancer's own codecs as the run does. It has two tax rows (the basket of Broker X, and the gains of the
 * Brokers you declare yourself, which go to no basket), one amount to set aside (Broker Y), three Asset types (one of them
 * without a type) and a foreign withholding on one sale. What it lacks (no tax to pay, a loss left over, a basket of the
 * declared Brokers, a Broker's gains with no basket, two amounts to set aside) is set on a clone of the parsed solution and
 * given to the component as it is.
 *
 * The gains of a scope that go to no basket have a row of their own, with `basket_id: null`, after the scope's baskets: their
 * tax is seen where it is owed. Losses do not reach that row, so its three loss cells read «—», not the zero published.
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
import {toPlannerId} from '../source';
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
function mounted(change: (solution: Json) => void = () => {}, answer: unknown = sales.result): {solution: RebalancerSolution; names: ResultNames} {
    const result = contract.output.parse(answer) as unknown as PlannerReadyResult;
    const request = contract.input.parse(sales.request) as unknown as PlannerResolvedRequest;
    const solution = structuredClone((result as unknown as Json).primary_solution) as Json;
    change(solution);
    const names = resultNames(result);
    render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: TaxSummary, childProps: {solution, names, lookup: planLookup(result, request, names), digits}}});
    flushSync();
    return {solution: solution as unknown as RebalancerSolution, names};
}

const total = (field: (typeof TOTALS)[number]) => text(screen.getAllByTestId(`${P}-total`).find((item) => item.getAttribute('data-total') === field));
/** The first cell of a scope's row (a Broker, or `declared`) for one basket; `null` is its row of the gains with no basket. */
const basket = (scope: string, id: string | null = 'basket:1') => {
    const found = screen.getAllByTestId(`${P}-basket`).filter((cell) => cell.getAttribute('data-scope') === scope && cell.getAttribute('data-basket') === (id ?? ''));
    expect(found, `one row for ${scope}, ${id ?? 'no basket'}`).toHaveLength(1);
    return found[0];
};
/** The figures of that row, by their test id. */
const figures = (scope: string, id: string | null = 'basket:1') => Object.fromEntries(['gains', 'losses', 'carried', 'taxable', 'tax', 'left'].map((name) => [name, text(within(basket(scope, id).closest('tr') as HTMLElement).getByTestId(`${P}-${name}`))]));
/** The rows shown, in their order: the scope and the basket of each. */
const rowsShown = () => screen.getAllByTestId(`${P}-basket`).map((cell) => [cell.getAttribute('data-scope'), cell.getAttribute('data-basket')]);
const BROKER_X = {kind: 'broker', broker_id: 'broker-x'};
/** The row of a scope's gains with no basket, as the contract publishes it: its gains taxed in full, its losses at zero. */
const noBasketRow = (scope: Json, gains: string, tax: string) => ({scope, basket_id: null, weighted_gains: money(gains), weighted_losses: money('0'), carried_losses_used: money('0'), taxable: money(gains), tax: money(tax), loss_left: money('0')});
/** What that row shows: a loss is never its matter. */
const noBasketFigures = (gains: string, tax: string) => ({gains: eur(gains), losses: '—', carried: '—', taxable: eur(gains), tax: eur(tax), left: '—'});
const types = () => screen.getAllByTestId(`${P}-type`);

describe('the taxes of a Rebalancer plan', () => {
    it('says they are estimates, and shows the three totals of the money lost', () => {
        const {solution} = mounted();
        expect(text(screen.getByTestId(`${P}-disclaimer`))).toBe(tr(`${S}.disclaimer`));
        expect(screen.getAllByTestId(`${P}-total`).map((item) => item.getAttribute('data-total'))).toEqual([...TOTALS]);
        for (const field of TOTALS) expect(total(field), field).toContain(shown(solution.plan_accounts.money_lost[field]));
    });

    it('one row per basket, and one for the gains with no basket: where it is, its name, and its published figures', () => {
        const {solution, names} = mounted();
        const [row, outside] = solution.tax_basket_rows;
        expect(rowsShown()).toEqual([
            ['broker-x', 'basket:1'],
            ['declared', ''],
        ]);
        const cell = basket('broker-x');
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
        expect(text(basket('declared', null))).toContain(tr('tools.portfolioRebalancer.planner.tax.carriedDeclared'));
        expect(text(basket('declared', null))).toContain(tr(`${S}.noBasket`));
        expect(figures('declared', null)).toEqual({gains: shown(outside.weighted_gains), losses: '—', carried: '—', taxable: shown(outside.taxable), tax: shown(outside.tax), left: '—'});
    });

    it('losses that cover the gains: no tax, nothing left, and the totals at zero still shown (specification case T8)', () => {
        mounted((solution) => {
            const [row] = solution.tax_basket_rows;
            solution.tax_basket_rows = [{...row, weighted_gains: money('500'), weighted_losses: money('500'), carried_losses_used: money('0'), taxable: money('0'), tax: money('0'), loss_left: money('0')}];
            for (const field of TOTALS) solution.plan_accounts.money_lost[field] = money('0');
        });
        expect(rowsShown()).toEqual([['broker-x', 'basket:1']]);
        expect(figures('broker-x')).toEqual({gains: eur('500'), losses: eur('500'), carried: eur('0'), taxable: eur('0'), tax: eur('0'), left: eur('0')});
        for (const field of TOTALS) expect(total(field), field).toContain(eur('0'));
    });

    // The gain of 300 goes to no basket, so it is taxed in full on a row of its own; the loss stays whole on its basket's.
    it('a gain without a basket beside a loss of 300: a row with a tax of 78, the loss left on the other (specification case T9)', () => {
        mounted((solution) => {
            const [row] = solution.tax_basket_rows;
            const loss = {...row, weighted_gains: money('0'), weighted_losses: money('300'), carried_losses_used: money('0'), taxable: money('0'), tax: money('0'), loss_left: money('300')};
            solution.tax_basket_rows = [loss, noBasketRow(BROKER_X, '300', '78')];
            solution.plan_accounts.money_lost.broker_withheld_tax = money('78');
        });
        expect(total('broker_withheld_tax')).toContain(eur('78'));
        expect(rowsShown()).toEqual([
            ['broker-x', 'basket:1'],
            ['broker-x', ''],
        ]);
        // A zero of a basket is a figure, shown as such; only the row with no basket has cells that say nothing.
        expect(figures('broker-x')).toEqual({gains: eur('0'), losses: eur('300'), carried: eur('0'), taxable: eur('0'), tax: eur('0'), left: eur('300')});
        expect(figures('broker-x', null)).toEqual(noBasketFigures('300', '78'));
    });

    it('the Brokers you declare yourself are one scope, with a name of its own, on a row beside a Broker’s', () => {
        const {solution} = mounted((plan) => {
            // A scope's baskets come before its row of the gains with no basket.
            const [row, outside] = plan.tax_basket_rows;
            plan.tax_basket_rows = [row, {...structuredClone(row), scope: {kind: 'declared'}, tax: money('78')}, outside];
        });
        const [row, , outside] = solution.tax_basket_rows;
        expect(rowsShown()).toEqual([
            ['broker-x', 'basket:1'],
            ['declared', 'basket:1'],
            ['declared', ''],
        ]);
        expect(figures('broker-x').tax).toBe(shown(row.tax));
        expect(figures('declared').tax).toBe(eur('78'));
        expect(figures('declared', null).tax).toBe(shown(outside.tax));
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

    it('gains with no basket alone, the default «no offsetting»: a table of one row, named by its Broker', () => {
        const {names} = mounted((solution) => {
            solution.tax_basket_rows = [noBasketRow(BROKER_X, '500', '130')];
        });
        expect(screen.getByTestId(P).querySelectorAll('table')).toHaveLength(1);
        expect(rowsShown()).toEqual([['broker-x', '']]);
        expect(text(basket('broker-x', null))).toContain(names.broker('broker-x'));
        expect(text(basket('broker-x', null))).toContain(tr(`${S}.noBasket`));
        expect(figures('broker-x', null)).toEqual(noBasketFigures('500', '130'));
    });

    it('gains with no basket taxed at 0 %: the row is there, its tax a zero amount and not «—»', () => {
        mounted((solution) => {
            solution.tax_basket_rows = [noBasketRow(BROKER_X, '100', '0')];
        });
        expect(rowsShown()).toEqual([['broker-x', '']]);
        expect(figures('broker-x', null)).toEqual({gains: eur('100'), losses: '—', carried: '—', taxable: eur('100'), tax: eur('0'), left: '—'});
    });

    it('a scope with a basket and gains outside it has both rows, in the published order, the declared Brokers too', () => {
        const declared = {kind: 'declared'};
        const {solution} = mounted((plan) => {
            const [row] = plan.tax_basket_rows;
            plan.tax_basket_rows = [row, noBasketRow(BROKER_X, '500', '130'), {...structuredClone(row), scope: declared, tax: money('78')}, noBasketRow(declared, '1127', '293.02')];
        });
        expect(rowsShown()).toEqual([
            ['broker-x', 'basket:1'],
            ['broker-x', ''],
            ['declared', 'basket:1'],
            ['declared', ''],
        ]);
        expect(figures('broker-x').tax).toBe(shown(solution.tax_basket_rows[0].tax));
        expect(figures('broker-x', null)).toEqual(noBasketFigures('500', '130'));
        expect(figures('declared').tax).toBe(eur('78'));
        expect(figures('declared', null)).toEqual(noBasketFigures('1127', '293.02'));
        expect(text(basket('declared', null))).toContain(tr('tools.portfolioRebalancer.planner.tax.carriedDeclared'));
        expect(text(basket('declared', null))).toContain(tr(`${S}.noBasket`));
    });

    it('with no row there is no table', () => {
        mounted((solution) => {
            solution.tax_basket_rows = [];
        });
        expect(types(), 'the rest of the section is there').toHaveLength(3);
        expect(screen.getByTestId(P).querySelector('table')).toBeNull();
        expect(screen.queryByTestId(`${P}-basket`)).toBeNull();
    });

    // The rows say it now, each where its tax is owed.
    it.each([
        ['with a basket row', (solution: Json) => [solution.tax_basket_rows[0]]],
        ['with a row of gains outside every basket', () => [noBasketRow(BROKER_X, '500', '130')]],
        ['with no row', () => []],
    ])('has no fixed note on the gains without a basket: %s', (_name, rows) => {
        mounted((solution) => {
            solution.tax_basket_rows = rows(solution);
        });
        expect(screen.getAllByTestId(`${P}-total`)).toHaveLength(3);
        expect(screen.queryByTestId(`${P}-no-basket-note`)).toBeNull();
        expect(text(screen.getByTestId(P))).not.toContain('noBasketNote');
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

    // A type is the composition's category id as the run carried it: the catalogue's in upper case, a name of the user's encoded.
    it('reads an answer that files the sales under catalogue types and a name of the user', () => {
        const answer = structuredClone(sales.result) as unknown as Json;
        const [first, second, none] = answer.primary_solution.asset_type_tax_rows;
        answer.primary_solution.asset_type_tax_rows = [{...first, asset_class: 'REAL_ESTATE'}, {...second, asset_class: 'STOCK'}, {...second, asset_class: toPlannerId('My type')}, none];
        mounted(() => {}, answer);
        expect(types().map((item) => item.getAttribute('data-asset-class'))).toEqual(['REAL_ESTATE', 'STOCK', 'enc:My_20type', '']);
        const names = [tr('assets.types.REAL_ESTATE'), tr('assets.types.STOCK'), 'My type', tr(`${S}.noType`)];
        names.forEach((name, index) => expect(text(types()[index].querySelector('p'))).toBe(name));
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
        // Read from the file, not pinned: each run of the engine may answer with an equivalent plan of slightly other amounts.
        const published = sales.result.primary_solution.plan_accounts.money_lost.foreign_withholding_tax;
        expect(solution.plan_accounts.money_lost.foreign_withholding_tax, 'PREMISE: the total is untouched').toEqual(published);
        expect(published, 'PREMISE: and it is not zero').not.toEqual(money('0'));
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
            // The amount has a handle of its own: a Broker's name may hold digits, which a reader of the whole row would join to it.
            expect(text(within(rows[index]).getByTestId(`${P}-reserve-amount`))).toBe(norm(formatPlannerMoneyPlain(reserve.amount.amount, reserve.amount.currency, {digits})));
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
            const [row, outside] = solution.tax_basket_rows;
            Object.assign(row, {weighted_gains: money('11'), weighted_losses: money('13'), carried_losses_used: money('17'), taxable: money('19'), tax: money('23'), loss_left: money('29')});
            Object.assign(outside, {weighted_gains: money('67'), taxable: money('71'), tax: money('73')});
            solution.asset_type_tax_rows.forEach((row: Json, index: number) => Object.assign(row, {realized_gain: money(`${31 + index}`), realized_loss: money(`${41 + index}`), tax: money(`${51 + index}`)}));
            solution.tax_reserves[0].amount.amount = '61';
        });
        expect(total('broker_withheld_tax')).toContain(eur('1000'));
        expect(total('self_reserved_tax')).toContain(eur('2000'));
        expect(total('foreign_withholding_tax')).toContain(eur('4000'));
        expect(figures('broker-x')).toEqual({gains: eur('11'), losses: eur('13'), carried: eur('17'), taxable: eur('19'), tax: eur('23'), left: eur('29')});
        expect(figures('declared', null)).toEqual({gains: eur('67'), losses: '—', carried: '—', taxable: eur('71'), tax: eur('73'), left: '—'});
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
        // Three totals, six cells on each of the two tax rows, three per Asset type, one amount to set aside.
        expect(amounts()).toHaveLength(3 + 6 * 2 + 9 + 1);
        // The three loss cells of the row with no basket hold no amount: they still read «—». The other 22 are masked.
        expect(figures('declared', null)).toMatchObject({losses: '—', carried: '—', left: '—'});
        const masked = amounts().filter(([, value]) => value !== '—');
        expect(masked).toHaveLength(22);
        for (const [id, value] of masked) {
            expect(value, id).toContain(PRIVACY_PLACEHOLDER);
            expect(value, `${id}: no digit left`).not.toMatch(/\d/);
        }

        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(total('self_reserved_tax')).toContain(published);
    });

    it('on the row with no basket privacy masks the three amounts, and «—» stays «—»', async () => {
        mounted((solution) => {
            solution.tax_basket_rows = [noBasketRow(BROKER_X, '500', '130')];
        });
        expect(figures('broker-x', null)).toEqual(noBasketFigures('500', '130'));
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        const masked = figures('broker-x', null);
        for (const id of ['gains', 'taxable', 'tax']) {
            expect(masked[id], id).toContain(PRIVACY_PLACEHOLDER);
            expect(masked[id], `${id}: no digit left`).not.toMatch(/\d/);
        }
        expect(masked).toMatchObject({losses: '—', carried: '—', left: '—'});
    });
});
