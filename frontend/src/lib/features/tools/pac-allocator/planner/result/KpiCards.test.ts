// @vitest-environment jsdom
/**
 * The Rebalancer's key figures (F4a of project 67, step 4; contract §6.1, X14): «Worth today», «Worth after», «Money
 * lost» with its entries, «Largest gap from target» after and before, «Uninvested», «Orders».
 *
 * Every figure is a published field. The test proves it on a variant built here from the engine's G5 answer
 * (`rebalancer-browser.json`, the file untouched): today's value, the value after, the money lost and its entries, the two
 * deviations and the uninvested are set so that none can be rebuilt from the others. The entries do not add up to the
 * total, the value after is not today's less the loss, and no row's gap is the largest deviation. A tile that showed a sum,
 * a difference or a maximum would differ from its field. The variant is passed to the component as it is, never through
 * the codec, which would refuse it.
 *
 * Also: on the T5 answer (nothing to do) all six tiles are there, with their zeros; money is masked in privacy mode and
 * unmasked again, while points and counts stay public. Figures are compared with the planner's own formatters; no
 * translated sentence is read.
 */
import {get} from 'svelte/store';
import {flushSync, tick} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, render, screen, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {catalogCurrencyDigits, formatExactMoneyPlain, formatExactPercent, formatExactPoints} from '../format';
import {resultNames} from './model';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE} from '../profile';
import type {PlannerReadyResult} from '../types';
import browser from './__fixtures__/rebalancer-browser.json';
import sales from './__fixtures__/rebalancer-sales.json';
import t5 from './__fixtures__/rebalancer-t5.json';
import targetFirst from './__fixtures__/rebalancer-t4-target-first.json';
import contribution from './__fixtures__/rebalancer-t4-contribution.json';
import topUp from './__fixtures__/rebalancer-y-top-up.json';
import pacNoroad from './__fixtures__/pac-noroad-100.json';
import pacTopUp from './__fixtures__/pac-top-up-noroad.json';
import KpiCards from './KpiCards.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const P = 'rebalancer-planner';
const METRICS = {
    queue_wait_ms: 1,
    startup_ms: 240,
    input_validation_ms: 2,
    compute_ms: 51,
    output_validation_ms: 0,
    serialization_ms: 1,
    execution_ms: 850,
    cleanup_ms: 70,
    total_ms: 920,
};

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
const money = (value: string) => ({value: {kind: 'finite_decimal', value}, currency: 'EUR'});
const share = (value: string) => ({kind: 'finite_decimal', value});

/** The G5 answer with every key figure set apart from the others (module docstring). */
function unrelated(): Json {
    const result = structuredClone(browser.result) as Json;
    const solution = result.primary_solution;
    solution.plan_accounts.initial_wealth = money('1000');
    solution.plan_accounts.final_wealth = money('900');
    solution.plan_accounts.final_cash = money('58');
    for (const key of Object.keys(solution.plan_accounts.money_lost)) solution.plan_accounts.money_lost[key] = money('0');
    solution.plan_accounts.money_lost.buy_fees = money('7');
    solution.plan_accounts.money_lost.rounding = money('0.5');
    solution.score.wealth_loss = money('3');
    solution.score.largest_deviation_before = share('0.4321');
    solution.score.largest_deviation_after = share('0.0123');
    solution.uninvested_row.final_weight = share('0.0042');
    solution.accounting.current_invested = money('600');
    solution.accounting.selected_funding = money('350');
    return result;
}

function mounted(result: Json): Json {
    const solution = result.primary_solution;
    render(ProfileHarness, {
        props: {
            profile: REBALANCER_PLANNER_PROFILE,
            child: KpiCards,
            childProps: {solution, result: result as unknown as PlannerReadyResult, metrics: METRICS, digits: catalogCurrencyDigits(result.catalogs.currencies)},
        },
    });
    flushSync();
    return solution;
}

const tile = (kpi: string) => document.querySelector(`[data-testid="${P}-kpi-item"][data-kpi="${kpi}"]`) as HTMLElement | null;
const value = (kpi: string) => tile(kpi)?.querySelector(`[data-testid="${P}-kpi-value"]`)?.textContent?.trim() ?? null;
const chip = (kpi: string, id: string) => tile(kpi)?.querySelector(`[data-testid="${P}-kpi-chip"][data-chip="${id}"]`)?.textContent?.replace(/\s+/g, ' ').trim() ?? null;
const KPIS = ['value_today', 'value_after', 'money_lost', 'largest_deviation', 'final_cash', 'orders'];

describe('the Rebalancer key figures', () => {
    it('key figures read published fields, largest deviation included', () => {
        const solution = mounted(unrelated());
        expect([...document.querySelectorAll(`[data-testid="${P}-kpi-item"]`)].map((item) => item.getAttribute('data-kpi'))).toEqual(KPIS);
        expect(value('value_today')).toBe(formatExactMoneyPlain(solution.plan_accounts.initial_wealth));
        expect(chip('value_today', 'assets')).toContain(formatExactMoneyPlain(solution.accounting.current_invested));
        expect(chip('value_today', 'cash')).toContain(formatExactMoneyPlain(solution.accounting.selected_funding));
        expect(value('value_after')).toBe(formatExactMoneyPlain(solution.plan_accounts.final_wealth));
        // The total is the score's F − W, not the sum of the entries (7 + 0.5).
        expect(value('money_lost')).toBe(formatExactMoneyPlain(solution.score.wealth_loss));
        expect(chip('money_lost', 'buy_fees')).toContain(formatExactMoneyPlain(solution.plan_accounts.money_lost.buy_fees));
        expect(chip('money_lost', 'rounding')).toContain(formatExactMoneyPlain(solution.plan_accounts.money_lost.rounding));
        expect(chip('money_lost', 'sell_fees')).toBeNull();
        // The deviation is the score's, after the plan as the value, before it as an entry.
        expect(value('largest_deviation')).toContain(formatExactPoints(solution.score.largest_deviation_after));
        expect(chip('largest_deviation', 'before')).toContain(formatExactPoints(solution.score.largest_deviation_before));
        // TL-5: «Left in cash» is all the cash at the end, a published field; N and its share are no longer a tile.
        expect(value('final_cash')).toBe(formatExactMoneyPlain(solution.plan_accounts.final_cash));
        expect(tile('final_cash')?.querySelectorAll(`[data-testid="${P}-kpi-chip"]`)).toHaveLength(0);
        expect(value('orders')).toBe(String(solution.order_rows.length));
        expect(chip('orders', 'transfers')).toContain(String(solution.transfers.length));
    });

    it('the largest gap names its item, after and before, with its share and its target (X14: published references)', () => {
        // On the G5 answer the engine names the EUR cash of broker:1 before the plan and asset:6 after it. The tile reads the
        // two references and the rows they point to: no gap is computed here.
        const result = structuredClone(browser.result) as Json;
        const solution = mounted(result);
        const names = resultNames(result as unknown as PlannerReadyResult);
        const before = solution.score.largest_deviation_before_item;
        const after = solution.score.largest_deviation_after_item;
        expect([before.kind, after.kind], 'PREMISE: a cash item before, an Asset after').toEqual(['cash', 'asset']);
        const assetRow = solution.asset_rows.find((row: Json) => row.asset_id === after.asset_id);
        const cashRow = solution.cash_rows.find((row: Json) => row.broker_id === before.broker_id && row.currency === before.currency);
        const afterChip = chip('largest_deviation', 'after_item');
        expect(afterChip).toContain(names.asset(after.asset_id));
        expect(afterChip).toContain(formatExactPercent(assetRow.final_weight));
        expect(afterChip).toContain(formatExactPercent(assetRow.target_weight));
        const beforeChip = chip('largest_deviation', 'before');
        expect(beforeChip).toContain(formatExactPoints(solution.score.largest_deviation_before));
        expect(beforeChip).toContain(names.broker(before.broker_id));
        expect(beforeChip).toContain(before.currency);
        expect(beforeChip).toContain(formatExactPercent(cashRow.before_weight));
        expect(beforeChip).toContain(formatExactPercent(cashRow.target_weight));
    });

    it('with no item off its target the gap names none', () => {
        const result = structuredClone(browser.result) as Json;
        result.primary_solution.score.largest_deviation_after_item = null;
        result.primary_solution.score.largest_deviation_before_item = null;
        const solution = mounted(result);
        expect(chip('largest_deviation', 'after_item')).toBeNull();
        expect(chip('largest_deviation', 'before')).toContain(formatExactPoints(solution.score.largest_deviation_before));
    });

    it('a plan with nothing to do still shows every figure', () => {
        const solution = mounted(structuredClone(t5.result) as Json);
        expect([...document.querySelectorAll(`[data-testid="${P}-kpi-item"]`)].map((item) => item.getAttribute('data-kpi'))).toEqual(KPIS);
        expect(value('money_lost')).toBe(formatExactMoneyPlain(solution.score.wealth_loss));
        expect(chip('money_lost', 'none')).not.toBeNull();
        expect(value('orders')).toBe('0');
    });

    it('money is masked in privacy mode and unmasked again; points and counts stay public', async () => {
        const solution = mounted(unrelated());
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        for (const kpi of ['value_today', 'value_after', 'money_lost', 'final_cash']) expect(value(kpi), kpi).toContain(PRIVACY_PLACEHOLDER);
        for (const row of cashRows('final_cash')) expect(row.text, row.currency ?? undefined).toContain(PRIVACY_PLACEHOLDER);
        expect(value('largest_deviation')).toContain(formatExactPoints(solution.score.largest_deviation_after));
        expect(value('largest_deviation')).not.toContain(PRIVACY_PLACEHOLDER);
        expect(value('orders')).toBe(String(solution.order_rows.length));
        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(value('value_today')).toBe(formatExactMoneyPlain(solution.plan_accounts.initial_wealth));
    });
});

/** The cash rows of a tile (TL-5): the currency and the text of each, in the order shown. */
function cashRows(kpi: string, prefix = P): {currency: string | null; text: string; unused: string | null}[] {
    const item = document.querySelector(`[data-testid="${prefix}-kpi-item"][data-kpi="${kpi}"]`);
    return [...(item?.querySelectorAll(`[data-testid="${prefix}-kpi-cash-row"]`) ?? [])].map((row) => ({
        currency: row.getAttribute('data-currency'),
        text: row.textContent?.replace(/\s+/g, ' ').trim() ?? '',
        unused: row.querySelector(`[data-testid="${prefix}-kpi-cash-unused"]`)?.textContent?.replace(/\s+/g, ' ').trim() ?? null,
    }));
}

const eur = (value: string) => formatExactMoneyPlain({value: {kind: 'finite_decimal', value}, currency: 'EUR'});

/**
 * TL-5 of project 67 (the developer's answers of 24/11, the consultant REB's of the same day): «Left in cash», all the cash
 * at the end in the valuation currency, and under it the cash of every currency in its own, at the start and at the end,
 * with the contributions not used. Every figure is published (`plan_accounts.final_cash`, `cash_by_currency`).
 */
describe('the cash left, currency by currency (TL-5)', () => {
    it('the G5 answer: two currencies, each in its own, the valuation currency first', () => {
        const solution = mounted(structuredClone(browser.result) as Json);
        const published = solution.plan_accounts.cash_by_currency as Json[];
        expect(
            published.map((row) => [row.currency, formatExactMoneyPlain(row.initial), formatExactMoneyPlain(row.final)]),
            'PREMISE: the figures of the consultant’s answer',
        ).toEqual([
            ['EUR', eur('25550'), eur('6582.73')],
            ['USD', formatExactMoneyPlain({value: {kind: 'finite_decimal', value: '5344.53'}, currency: 'USD'}), formatExactMoneyPlain({value: {kind: 'finite_decimal', value: '7012.73'}, currency: 'USD'})],
        ]);
        expect(value('final_cash')).toBe(formatExactMoneyPlain(solution.plan_accounts.final_cash));
        const rows = cashRows('final_cash');
        expect(rows.map((row) => row.currency)).toEqual(['EUR', 'USD']);
        published.forEach((row, index) => {
            expect(rows[index].text).toContain(formatExactMoneyPlain(row.initial));
            expect(rows[index].text).toContain(formatExactMoneyPlain(row.final));
            expect(rows[index].unused, 'every contribution used').toBeNull();
        });
    });

    it('a contribution not deposited stays at the end, and says so', () => {
        const solution = mounted(structuredClone(contribution.result) as Json);
        expect(value('final_cash')).toBe(eur('70'));
        const [row, ...others] = cashRows('final_cash');
        expect(others).toEqual([]);
        expect(row.currency).toBe('EUR');
        expect(row.text).toContain(eur('500'));
        expect(row.text).toContain(eur('70'));
        expect(row.unused).toContain(formatExactMoneyPlain(solution.plan_accounts.cash_by_currency[0].unused_contributions));
    });

    it('a rounding top-up: the cash ends a cent below zero, shown as it is', () => {
        mounted(structuredClone(topUp.result) as Json);
        expect(value('final_cash')).toBe(eur('-0.01'));
        expect(cashRows('final_cash')[0].text).toContain(eur('-0.01'));
    });
});

/**
 * SLIP-D2b of project 67 (the developer, 03/12: «rendiamolo uniforme al ribilanciatore»): the PAC's cash tile is the
 * Rebalancer's, «Left in cash», all the cash at the end of the plan (`plan_accounts.final_cash`), with the cash of every
 * currency under it. The old «Not invested» tile (`accounting.shortfall`) is gone. The chips under it (the free cash and
 * the base's costs) are gone too, as in the Rebalancer (the developer, 03/12): the allocation table shows both rows.
 */
describe('the PAC’s «Left in cash» (SLIP-D2b)', () => {
    const pac = 'pac-planner';
    const mountPac = (result: Json) => {
        render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: KpiCards, childProps: {solution: result.primary_solution, result: result as unknown as PlannerReadyResult, metrics: METRICS, digits: catalogCurrencyDigits(result.catalogs.currencies)}}});
        flushSync();
    };
    const pacTile = (kpi: string) => document.querySelector(`[data-testid="${pac}-kpi-item"][data-kpi="${kpi}"]`);
    const chips = () => [...document.querySelectorAll(`[data-testid="${pac}-kpi-item"][data-kpi="final_cash"] [data-testid="${pac}-kpi-chip"]`)];

    it('shows all the cash at the end of the plan, with the cash of each currency, and no «Not invested»', () => {
        const result = structuredClone(pacNoroad.result) as Json;
        const solution = result.primary_solution;
        // PREMISE: the cash with no road stays in cash, so the final cash is far above the free cash.
        const digits = catalogCurrencyDigits(result.catalogs.currencies);
        expect(formatExactMoneyPlain(solution.plan_accounts.final_cash, {digits})).not.toBe(formatExactMoneyPlain(solution.accounting.free_cash, {digits}));
        mountPac(result);
        expect(pacTile('final_cash')?.querySelector(`[data-testid="${pac}-kpi-value"]`)?.textContent?.trim()).toBe(formatExactMoneyPlain(solution.plan_accounts.final_cash, {digits}));
        expect(cashRows('final_cash', pac).map((row) => row.currency)).toEqual(solution.plan_accounts.cash_by_currency.map((row: Json) => row.currency));
        expect(pacTile('shortfall')).toBeNull();
    });

    it('has no chips under it, as in the Rebalancer, even with free cash and costs of the base', () => {
        const result = structuredClone(pacTopUp.result) as Json;
        const solution = result.primary_solution;
        // PREMISE: the top-up case, the free cash at −0.01 and the base's costs at 0.01: both would have had a chip.
        expect([solution.accounting.free_cash.value.value, solution.uninvested_row.costs.final_value.value.value]).toEqual(['-0.01', '0.01']);
        mountPac(result);
        expect(pacTile('final_cash')).not.toBeNull();
        expect(chips()).toEqual([]);
    });
});

/**
 * SLIP-D3 of project 67: the PAC's cascade is the Rebalancer's since A2b, and so is the count. On the engine's answer
 * `pac-noroad-100.json` the three stages closed: one objective of one, the two tie-breaks apart.
 */
describe('the PAC «Objectives closed»', () => {
    it('counts the score, not the tie-breaks', () => {
        const result = structuredClone(pacNoroad.result) as Json;
        expect(
            result.solver_evidence.stages.map((stage: Json) => [stage.objective_code, stage.status]),
            'PREMISE',
        ).toEqual([
            ['plan_score', 'finished'],
            ['operation_count', 'finished'],
            ['route_priority', 'finished'],
        ]);
        render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: KpiCards, childProps: {solution: result.primary_solution, result: result as unknown as PlannerReadyResult, metrics: METRICS, digits: catalogCurrencyDigits(result.catalogs.currencies)}}});
        flushSync();
        const row = document.querySelector('[data-testid="pac-planner-kpi-compute-row"][data-row="objectives"] dd');
        expect([row?.getAttribute('data-closed'), row?.getAttribute('data-total')]).toEqual(['1', '1']);
    });
});

/**
 * SLIP-D3b of project 67: the PAC's «Costs and fees» tile is the score's money lost (`score.wealth_loss`, rounding
 * included), the same figure as the Rebalancer's; its parts are the published `plan_accounts.money_lost`, which close to
 * it. Before, the tile read the stage `explicit_cost`, gone with A2b, and showed «—».
 */
describe('the PAC «Costs and fees» (SLIP-D3b)', () => {
    it('shows the money lost, with its parts, rounding included', () => {
        const result = structuredClone(pacNoroad.result) as Json;
        const solution = result.primary_solution;
        const digits = catalogCurrencyDigits(result.catalogs.currencies);
        render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: KpiCards, childProps: {solution, result: result as unknown as PlannerReadyResult, metrics: METRICS, digits}}});
        flushSync();
        const item = document.querySelector('[data-testid="pac-planner-kpi-item"][data-kpi="explicit_cost"]');
        expect(item?.querySelector('[data-testid="pac-planner-kpi-value"]')?.textContent?.trim()).toBe(formatExactMoneyPlain(solution.score.wealth_loss, {digits}));
        const chips = [...(item?.querySelectorAll('[data-testid="pac-planner-kpi-chip"]') ?? [])].map((chip) => chip.getAttribute('data-chip'));
        // PREMISE: on this answer the plan loses the exchange spread and a rounding, nothing else.
        const lost = Object.entries(solution.plan_accounts.money_lost as Record<string, Json>).filter(([, money]) => !(money.value.kind === 'finite_decimal' && money.value.value === '0'));
        expect(lost.map(([field]) => field)).toEqual(['fx_spread_loss', 'rounding']);
        expect(chips).toEqual(['fx_spread_loss', 'rounding']);
    });
});

/**
 * The rounds of a search that paused (lot PN-P3 of release 1.5), as the engine reports them on its stages: a setting
 * `rounds`, from the second on. The variant is the engine's answer with the setting added here.
 */
describe('the rounds of the search', () => {
    const rounds = (rows: Json, value: string | null, tool: 'pac' | 'rebalancer') => {
        const result = structuredClone(rows) as Json;
        if (value !== null) for (const stage of result.solver_evidence.stages) stage.settings.push({name: 'rounds', value});
        const profile = tool === 'pac' ? PAC_PLANNER_PROFILE : REBALANCER_PLANNER_PROFILE;
        render(ProfileHarness, {props: {profile, child: KpiCards, childProps: {solution: result.primary_solution, result: result as unknown as PlannerReadyResult, metrics: METRICS, digits: catalogCurrencyDigits(result.catalogs.currencies)}}});
        flushSync();
        const row = (name: string) => document.querySelector(`[data-testid="${profile.testIdPrefix}-kpi-compute-row"][data-row="${name}"]`);
        expect(row('budget'), 'PREMISE: the box of the calculation is drawn').not.toBeNull();
        return row('rounds');
    };

    it.each([
        ['pac', pacNoroad.result],
        ['rebalancer', browser.result],
    ] as const)('%s: a search of three rounds says so', (tool, result) => {
        expect(rounds(result, '3', tool)?.querySelector('dd')?.textContent?.trim()).toBe('3');
    });

    it.each([null, '1'])('one round (%s) has no row', (value) => {
        expect(rounds(pacNoroad.result, value, 'pac')).toBeNull();
    });
});

/**
 * A plan that sells (lot PN-F4b of release 1.5): under «Orders», how many sales and how many purchases. On
 * `rebalancer-sales.json`, an engine answer to a scenario with invented data, never edited: four sales and a purchase.
 */
describe('the orders of a Rebalancer plan that sells', () => {
    const count = (id: 'sells' | 'buys', value: number) => get(t)(`tools.portfolioRebalancer.planner.result.kpi.${id}`, {values: {count: value}});

    it('counts the sales and the purchases apart, under all the orders', () => {
        mounted(structuredClone(sales.result) as Json);
        expect(value('orders')).toBe('5');
        expect(chip('orders', 'sells')).toBe(count('sells', 4));
        expect(chip('orders', 'buys')).toBe(count('buys', 1));
        expect(chip('orders', 'sells')).toContain('4');
    });

    it('a plan that only buys has neither: its orders are its purchases', () => {
        mounted(structuredClone(browser.result) as Json);
        expect(chip('orders', 'transfers')).not.toBeNull();
        expect(chip('orders', 'sells')).toBeNull();
        expect(chip('orders', 'buys')).toBeNull();
    });
});

describe('the largest gap on «All the cash» (release 1.5)', () => {
    /** The G5 answer with its first cash row's figures on «All the cash», and the gap after the plan naming it. */
    function gapOnAllTheCash(weighted: boolean): Json {
        const result = structuredClone(browser.result) as Json;
        const solution = result.primary_solution;
        const {broker_id, currency, ...row} = solution.cash_rows[0];
        solution.other_cash_row = weighted ? row : {final_value: row.final_value, minimum: row.minimum, maximum: row.maximum};
        solution.score.largest_deviation_after_item = {kind: 'other_cash'};
        return result;
    }

    it('names the entry with its share and target, as what is left when another cash has a target', () => {
        const solution = mounted(gapOnAllTheCash(true));
        const text = chip('largest_deviation', 'after_item');
        expect(text).toContain(get(t)('tools.portfolioRebalancer.planner.targets.otherCashRest'));
        expect(text).toContain(formatExactPercent(solution.other_cash_row.final_weight));
        expect(text).toContain(formatExactPercent(solution.other_cash_row.target_weight));
    });

    it('with limits alone it is no item of the distance, so the gap names none', () => {
        mounted(gapOnAllTheCash(false));
        expect(chip('largest_deviation', 'after_item')).toBeNull();
    });
});

/*
 * Plan §9.69: the taxes the user sets aside stay on the Broker and are not in «Left in cash». The card's help says so,
 * under today's sentence, only for a plan that sets some aside.
 */
describe('the help of «Left in cash» and the taxes set aside (plan §9.69)', () => {
    const KEY = 'tools.portfolioRebalancer.planner.result.kpi';
    /** A card's help is its trigger's description, out of its name. */
    const helpOf = (kpi: string) => {
        const trigger = tile(kpi)?.querySelector('[aria-describedby]');
        const ids = (trigger?.getAttribute('aria-describedby') ?? '').split(' ').filter(Boolean);
        return ids
            .map((id) => document.getElementById(id)?.textContent ?? '')
            .join(' ')
            .trim();
    };

    it('adds the sentence when the plan sets taxes aside', () => {
        const solution = mounted(structuredClone(sales.result) as Json);
        // PREMISE: this plan sells, and reserves part of what the sales bring.
        expect(Number(solution.plan_accounts.money_lost.self_reserved_tax.value.value)).toBeGreaterThan(0);
        expect(helpOf('final_cash')).toBe(`${get(t)(`${KEY}.finalCashHelp`)} ${get(t)(`${KEY}.finalCashHelpReservedTax`)}`);
    });

    it('keeps the help as it is when no tax is set aside', () => {
        const solution = mounted(structuredClone(t5.result) as Json);
        expect(Number(solution.plan_accounts.money_lost.self_reserved_tax.value.value)).toBe(0);
        expect(helpOf('final_cash')).toBe(get(t)(`${KEY}.finalCashHelp`));
    });
});
