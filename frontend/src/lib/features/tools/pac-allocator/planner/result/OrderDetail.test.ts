// @vitest-environment jsdom
/**
 * The detail of one order of a planner result (`OrderDetail.svelte`): the dialog opened from the operational plan's
 * «Detail» action.
 *
 * The orders are engine answers (`pac-noroad-100.json`, `rebalancer-browser.json`, `rebalancer-t4.json`, never edited),
 * each request and result parsed by its Tool's own codec as the run does: the codec is what fills a route's `cap`,
 * `minimum_if_active`, `priority` and `execution_margin_rate` defaults the component reads. What no fixture holds (a
 * route with a cap and a minimum, no route at all, no quote, a numbered and an automatic conversion on the same cash, a
 * copy with a source label, a provenance id that resolves to nothing) is set on a clone of the parsed order, or through
 * a lookup wrapped around the real one.
 *
 * The engine's figures repeat (52.4 five times on the PAC order), so the order a figure test reads has every figure
 * set apart first: a row showing the wrong field would show a different number. Figures are compared with the planner's
 * own formatters; a sentence is compared with the catalogue at its key, never with a literal in one language.
 *
 * A sell order is not covered: `PlannerOrderRow` is the buy row, and the Rebalancer's sell row has no `cash_debit`,
 * which the title reads. Selling is off in the planner until F3b (`request.ts` always sends `invest_only`).
 */
import {get} from 'svelte/store';
import {flushSync, tick} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, setupI18n, waitFor} from '$test/component';
import {t} from '$lib/i18n';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {catalogCurrencyDigits, formatExactFxRate, formatExactMoneyPlain, formatExactPricePlain, formatPlannerMoneyPlain, formatPlannerQuantity, formatPlannerTimestamp, type CurrencyDigits} from '../format';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import type {PlannerOrderRow, PlannerReadyResult, PlannerResolvedRequest} from '../types';
import {planLookup, resultNames, type PlanLookup, type PlannerProvenanceRow, type ResultNames} from './model';
import {economicQuantityText, instructionStepText, instructionText, ratePercentText, routeCapText, routeMinimumText} from './text';
import pacNoroad from './__fixtures__/pac-noroad-100.json';
import browser from './__fixtures__/rebalancer-browser.json';
import t4 from './__fixtures__/rebalancer-t4.json';
import OrderDetail from './OrderDetail.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
});

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

const KEY = 'tools.pacAllocator.planner.result.detail';
const PAC = 'pac-planner';
const REB = 'rebalancer-planner';
/** Whitespace collapsed as `text()` collapses it: a formatter may write U+00A0 or U+202F where the DOM read has a space. */
const norm = (value: string) => value.replace(/\s+/g, ' ').trim();
/** A sentence at its catalogue key, as written (the title is compared unnormalised, to see a stray space). */
const rawTr = (key: string, values?: Record<string, unknown>) => get(t)(key, values ? {values: values as Record<string, string | number>} : undefined);
const tr = (key: string, values?: Record<string, unknown>) => norm(rawTr(key, values));

interface Answer {
    result: PlannerReadyResult;
    solution: Json;
    names: ResultNames;
    lookup: PlanLookup;
    digits: CurrencyDigits;
}

/** An engine answer read as the run reads it: both halves through the Tool's codecs. */
function answer(fixture: {request: unknown; result: unknown}, toolCode: 'pac_allocator' | 'portfolio_rebalancer'): Answer {
    // Both codecs are called the same way; the union of their types is not callable as one.
    const contract = toolContractMap[toolCode]['2.0.0'] as unknown as {input: {parse: (value: unknown) => unknown}; output: {parse: (value: unknown) => unknown}};
    const result = contract.output.parse(fixture.result) as unknown as PlannerReadyResult;
    const request = contract.input.parse(fixture.request) as unknown as PlannerResolvedRequest;
    const names = resultNames(result);
    return {result, solution: (result as unknown as Json).primary_solution, names, lookup: planLookup(result, request, names), digits: catalogCurrencyDigits(result.catalogs.currencies)};
}

const decimal = (value: string) => ({kind: 'finite_decimal' as const, value});

/** The PAC order with every figure set apart (module docstring): the source price stays the engine's 52.4. */
function pacOrder(base: Answer): Json {
    const order = structuredClone(base.solution.order_rows[0]) as Json;
    order.mid_price = {...order.mid_price, value: decimal('52.35')};
    order.charge_price = {...order.charge_price, value: decimal('52.61')};
    order.mid_value = {value: decimal('104.7'), currency: 'EUR'};
    order.execution_margin_cost = {value: decimal('0.42'), currency: 'EUR'};
    order.cash_debit = {amount: '105.22', currency: 'EUR'};
    order.fee = {amount: '1.95', currency: 'EUR'};
    return order;
}

interface MountProps {
    order: Json | null;
    conversions?: readonly Json[];
    names: ResultNames;
    lookup: PlanLookup;
    digits: CurrencyDigits;
}

function mount(props: MountProps, profile: PlannerProfile = PAC_PLANNER_PROFILE) {
    const onclose = vi.fn();
    const childProps = (next: MountProps) => ({conversions: [], ...next, onclose});
    const view = render(ProfileHarness, {props: {profile, child: OrderDetail, childProps: childProps(props)}});
    flushSync();
    return {
        onclose,
        /** The parent's `selectedOrder` changing: the same dialog, another order (or none). */
        async show(order: Json | null) {
            await view.rerender({childProps: childProps({...props, order})});
            flushSync();
            await tick();
        },
    };
}

const byTestId = (suffix: string, prefix = PAC) => document.querySelector<HTMLElement>(`[data-testid="${prefix}-${suffix}"]`);
const allByTestId = (suffix: string, prefix = PAC) => [...document.querySelectorAll<HTMLElement>(`[data-testid="${prefix}-${suffix}"]`)];
const text = (element: Element | null | undefined) => element?.textContent?.replace(/\s+/g, ' ').trim() ?? null;

/** The `<dd>` of a fact without its own test id, found by its `<dt>` at its catalogue key. */
function fact(label: string, prefix = PAC): HTMLElement {
    const facts = byTestId('order-detail-facts', prefix);
    expect(facts, 'the facts list').not.toBeNull();
    const name = tr(`${KEY}.${label}`);
    const term = [...facts!.querySelectorAll('dt')].find((dt) => text(dt) === name);
    expect(term, `the «${label}» fact`).toBeDefined();
    return term!.nextElementSibling as HTMLElement;
}

describe('the order detail dialog', () => {
    // Pins `open={order !== null}` and `{#if order}`: no order, no dialog and no facts.
    it('is closed with no order', () => {
        const base = answer(pacNoroad, 'pac_allocator');
        mount({order: null, names: base.names, lookup: base.lookup, digits: base.digits});
        expect(byTestId('order-detail')).toBeNull();
        expect(byTestId('order-detail-facts')).toBeNull();
    });

    // Pins the `assetLabel` filter (a missing ticker leaves no leading space) and each row reading its own field.
    it('a whole-unit buy: the title and every figure read from their own field', () => {
        const base = answer(pacNoroad, 'pac_allocator');
        const order = pacOrder(base);
        const {digits} = base;
        expect(base.names.ticker(order.asset_id), 'PREMISE: a manual Asset with no ticker').toBeNull();
        mount({order, conversions: base.solution.conversions, names: base.names, lookup: base.lookup, digits});

        expect(byTestId('order-detail')).not.toBeNull();
        const title = byTestId('order-detail-panel')?.querySelector('h2');
        expect(title?.textContent).toBe(rawTr(`${KEY}.title`, {sequence: order.sequence, asset: base.names.asset(order.asset_id), broker: base.names.broker(order.broker_id), currency: 'EUR'}));

        const typed = order as unknown as PlannerOrderRow;
        expect(text(byTestId('order-detail-instruction'))).toBe(norm(`${instructionText(typed, get(t), digits)} · ${instructionStepText(typed, get(t), digits)}`));
        expect(text(fact('economicQuantity'))).toBe(norm(economicQuantityText(typed.economic_quantity, get(t))));
        expect(text(fact('sourcePrice'))).toContain(norm(formatExactPricePlain(typed.source_price, digits)));
        expect(text(fact('midPrice'))).toBe(norm(formatExactPricePlain(typed.mid_price, digits)));
        expect(text(fact('midValue'))).toBe(norm(formatExactMoneyPlain(typed.mid_value, {digits})));
        expect(text(fact('marginCost'))).toBe(norm(formatExactMoneyPlain(typed.execution_margin_cost, {digits})));
        expect(text(fact('cashDebit'))).toBe(norm(formatPlannerMoneyPlain('105.22', 'EUR', {digits})));
        expect(text(fact('fee'))).toBe(norm(formatPlannerMoneyPlain('1.95', 'EUR', {digits})));
    });

    // Pins `{#if quoteOrigin}` with a manual quote, and the route branches with the codec's defaults: a route found
    // (charge price with its margin), `cap.kind === 'none'` and `minimum_if_active.kind === 'none'`.
    it('a route with no cap and no minimum, and a manual quote', () => {
        const base = answer(pacNoroad, 'pac_allocator');
        const order = pacOrder(base);
        const route = base.lookup.route(order.route_id)!;
        expect([route.cap.kind, route.minimum_if_active.kind, route.execution_margin_rate], 'PREMISE: the codec defaults').toEqual(['none', 'none', '0']);
        mount({order, names: base.names, lookup: base.lookup, digits: base.digits});

        expect(fact('sourcePrice').querySelector('[data-origin]')?.getAttribute('data-origin')).toBe('manual');
        expect(text(fact('chargePrice'))).toBe(tr(`${KEY}.chargeWithMargin`, {price: formatExactPricePlain(order.charge_price, base.digits), margin: ratePercentText('0')}));
        expect(text(byTestId('order-detail-route'))).toBe(tr(`${KEY}.routeFactsNoCap`, {priority: route.priority}));
        expect(text(byTestId('order-detail-minimums'))).toBe(tr('tools.pacAllocator.planner.result.text.none'));
    });

    // Pins the `{:else}` of the route (a cap) and of the minimums (a minimum), and the margin read from the route.
    it('a route with a unit cap, a unit minimum and a margin', () => {
        const base = answer(pacNoroad, 'pac_allocator');
        const order = pacOrder(base);
        const route = {
            ...base.lookup.route(order.route_id)!,
            priority: 3,
            execution_margin_rate: '0.00125',
            cap: {kind: 'quantity', quantity: '40', unit: 'asset_unit'},
            minimum_if_active: {kind: 'whole_quantity', quantity: '5', unit: 'asset_unit'},
        } as unknown as NonNullable<ReturnType<PlanLookup['route']>>;
        mount({order, names: base.names, lookup: {...base.lookup, route: () => route}, digits: base.digits});

        const routeText = text(byTestId('order-detail-route'));
        expect(routeText).toBe(tr(`${KEY}.routeFacts`, {priority: 3, cap: routeCapText(route.cap, get(t), base.digits)}));
        expect(routeText).toContain(norm(formatPlannerQuantity('40')));
        const minimums = text(byTestId('order-detail-minimums'));
        expect(minimums).toBe(tr(`${KEY}.minimumFacts`, {ifActive: routeMinimumText(route.minimum_if_active, get(t), base.digits)}));
        expect(minimums).toContain(norm(formatPlannerQuantity('5')));
        expect(text(fact('chargePrice'))).toContain(norm(ratePercentText('0.00125')));
    });

    // Pins the same two `{:else}` with money: a notional cap and a monetary minimum, each in its own currency figure.
    it('a route with a money cap and a money minimum', () => {
        const base = answer(pacNoroad, 'pac_allocator');
        const order = pacOrder(base);
        const route = {
            ...base.lookup.route(order.route_id)!,
            cap: {kind: 'notional', amount: {amount: '2500', currency: 'EUR'}},
            minimum_if_active: {kind: 'monetary_amount', amount: {amount: '150', currency: 'EUR'}},
        } as unknown as NonNullable<ReturnType<PlanLookup['route']>>;
        mount({order, names: base.names, lookup: {...base.lookup, route: () => route}, digits: base.digits});

        expect(text(byTestId('order-detail-route'))).toContain(norm(formatPlannerMoneyPlain('2500', 'EUR', {digits: base.digits})));
        expect(text(byTestId('order-detail-minimums'))).toContain(norm(formatPlannerMoneyPlain('150', 'EUR', {digits: base.digits})));
    });

    // Pins `{#if !route}` twice (a dash for route and minimums), the charge price with no margin, and no badge on the
    // source price when the request holds no quote for the Asset.
    it('no route and no quote: dashes, a bare charge price, no origin badge', () => {
        const base = answer(pacNoroad, 'pac_allocator');
        const order = pacOrder(base);
        mount({order, names: base.names, lookup: {...base.lookup, route: () => null, quote: () => null}, digits: base.digits});

        expect(text(byTestId('order-detail-route'))).toBe('—');
        expect(text(byTestId('order-detail-minimums'))).toBe('—');
        expect(text(fact('chargePrice'))).toBe(norm(formatExactPricePlain(order.charge_price, base.digits)));
        expect(fact('sourcePrice').querySelector('[data-origin]')).toBeNull();
    });

    // Pins the `copied` side of the quote's badge, the ticker joined to the name in the title, and the profile's prefix.
    it('a Rebalancer order: copied quote, ticker in the title, the Rebalancer’s test ids', () => {
        const base = answer(browser, 'portfolio_rebalancer');
        const order = base.solution.order_rows[0] as Json;
        const ticker = base.names.ticker(order.asset_id);
        expect(ticker, 'PREMISE: a market Asset with a ticker').toBeTruthy();
        mount({order, conversions: base.solution.conversions, names: base.names, lookup: base.lookup, digits: base.digits}, REBALANCER_PLANNER_PROFILE);

        expect(byTestId('order-detail')).toBeNull();
        expect(byTestId('order-detail', REB)).not.toBeNull();
        expect(byTestId('order-detail-panel', REB)?.querySelector('h2')?.textContent).toBe(rawTr(`${KEY}.title`, {sequence: order.sequence, asset: `${ticker} ${base.names.asset(order.asset_id)}`, broker: base.names.broker(order.broker_id), currency: order.cash_debit.currency}));
        expect(fact('sourcePrice', REB).querySelector('[data-origin]')?.getAttribute('data-origin')).toBe('copied');
    });

    // Pins the monetary-amount instruction (a buy for an amount, with its amount step) next to the whole-unit one.
    it('a buy for an amount', () => {
        const base = answer(t4, 'portfolio_rebalancer');
        const order = base.solution.order_rows[0] as Json;
        expect(order.instruction.kind, 'PREMISE').toBe('monetary_amount');
        mount({order, names: base.names, lookup: base.lookup, digits: base.digits}, REBALANCER_PLANNER_PROFILE);

        const instruction = text(byTestId('order-detail-instruction', REB));
        const typed = order as unknown as PlannerOrderRow;
        expect(instruction).toBe(norm(`${instructionText(typed, get(t), base.digits)} · ${instructionStepText(typed, get(t), base.digits)}`));
        expect(instruction).toContain(norm(formatPlannerMoneyPlain(order.instruction.amount.amount, order.instruction.amount.currency, {digits: base.digits})));
    });
});

describe('the conversions that credit the order’s cash', () => {
    // Pins `{#each related}` empty: the PAC answer's only conversion is on another Broker and currency.
    it('none when no conversion credits this Broker in this currency', () => {
        const base = answer(pacNoroad, 'pac_allocator');
        const order = pacOrder(base);
        expect(
            base.solution.conversions.map((c: Json) => [c.broker_id, c.destination_credit.currency]),
            'PREMISE',
        ).not.toContainEqual([order.broker_id, order.cash_debit.currency]);
        mount({order, conversions: base.solution.conversions, names: base.names, lookup: base.lookup, digits: base.digits});
        expect(allByTestId('order-detail-conversion')).toHaveLength(0);
    });

    // Pins `{#if action.sequence !== null}` both ways (a numbered action, an automatic one) and the whole spread loss of
    // each, read from its own field; two conversions on another Broker or another currency are not listed.
    it('a numbered conversion and an automatic one, each with its rate and spread loss', () => {
        const base = answer(browser, 'portfolio_rebalancer');
        const order = base.solution.order_rows[0] as Json;
        const manual: Json = {...(structuredClone(base.solution.conversions[0]) as Json), spread_loss: {value: decimal('12.34'), currency: 'EUR'}};
        expect([manual.mode, manual.sequence, manual.broker_id, manual.destination_credit.currency], 'PREMISE').toEqual(['manual', 2, order.broker_id, order.cash_debit.currency]);
        const automatic: Json = {
            ...structuredClone(manual),
            conversion_id: 'conversion:automatic',
            mode: 'automatic',
            sequence: null,
            effective_rate: {...manual.effective_rate, value: decimal('1.0987')},
            spread_loss: {value: decimal('3.21'), currency: 'EUR'},
        };
        const otherBroker = {...structuredClone(manual), conversion_id: 'conversion:other-broker', broker_id: 'broker:99'};
        const otherCurrency = {...structuredClone(manual), conversion_id: 'conversion:other-currency', destination_credit: {amount: '10', currency: 'GBP'}};
        mount({order, conversions: [manual, automatic, otherBroker, otherCurrency], names: base.names, lookup: base.lookup, digits: base.digits}, REBALANCER_PLANNER_PROFILE);

        const rows = allByTestId('order-detail-conversion', REB);
        expect(rows.map((row) => row.getAttribute('data-mode'))).toEqual(['manual', 'automatic']);
        const rate = (action: Json) => formatExactFxRate(action.effective_rate.value);
        expect(text(rows[0])).toBe(tr(`${KEY}.conversionAction`, {sequence: 2, source: 'EUR', destination: 'USD', rate: rate(manual)}));
        expect(text(rows[1])).toBe(tr(`${KEY}.conversionAuto`, {source: 'EUR', destination: 'USD', rate: rate(automatic)}));
        expect(text(rows[1])).toContain(norm(rate(automatic)));
        // The spread loss is the `<dd>` after the conversion's own `<dt>`/`<dd>` pair and the spread loss's `<dt>`.
        const spread = (row: HTMLElement) => text(row.nextElementSibling?.nextElementSibling);
        expect(spread(rows[0])).toBe(norm(formatExactMoneyPlain(manual.spread_loss, {digits: base.digits})));
        expect(spread(rows[1])).toBe(norm(formatExactMoneyPlain(automatic.spread_loss, {digits: base.digits})));
    });
});

describe('the provenance of the order', () => {
    const labelled: PlannerProvenanceRow = {
        kind: 'domain_copy',
        provenance_id: 'copy:labelled',
        domain: 'broker',
        source_ref: 'enc:labelled',
        source_label: 'Broker statement',
        captured_at: '2026-11-15T08:00:00Z',
    } as unknown as PlannerProvenanceRow;

    function setup() {
        const base = answer(browser, 'portfolio_rebalancer');
        const order = structuredClone(base.solution.order_rows[0]) as Json;
        order.provenance_ids = [...order.provenance_ids, 'copy:labelled', 'missing:provenance'];
        const lookup: PlanLookup = {...base.lookup, provenance: (id) => (id === labelled.provenance_id ? labelled : base.lookup.provenance(id))};
        return {base, order, lookup};
    }

    // Pins the toggle (`showProvenance` both ways), the filter that drops an id the result does not hold, and both
    // helpers: `provenanceLabel` (a manual label, a copy's source label, a copy's domain at its catalogue key) and
    // `provenanceWhen` (a manual row's `entered_at`, a copy's `captured_at`).
    it('is closed at first, opens with the toggle, one row per known source, and closes again', async () => {
        const {base, order, lookup} = setup();
        mount({order, names: base.names, lookup, digits: base.digits}, REBALANCER_PLANNER_PROFILE);
        const toggle = byTestId('order-detail-provenance-toggle', REB)!;
        expect(toggle.getAttribute('aria-expanded')).toBe('false');
        expect(byTestId('order-detail-provenance', REB)).toBeNull();

        await fireEvent.click(toggle);
        expect(toggle.getAttribute('aria-expanded')).toBe('true');
        const list = byTestId('order-detail-provenance', REB)!;
        const rows = [...list.querySelectorAll<HTMLElement>('li[data-provenance]')];
        expect(rows.map((row) => row.getAttribute('data-provenance'))).toEqual(['copy:23/source:market-data', 'manual:route:11', 'copy:labelled']);

        const row = (id: string) => rows.find((item) => item.getAttribute('data-provenance') === id)!;
        const badge = (id: string) => row(id).querySelector('[data-origin]');
        const label = (id: string) => text(row(id).lastElementChild);
        const copy = base.lookup.provenance('copy:23/source:market-data') as Json;
        const manual = base.lookup.provenance('manual:route:11') as Json;
        expect([copy.kind, copy.source_label, manual.kind], 'PREMISE').toEqual(['domain_copy', null, 'manual']);

        expect(badge('copy:23/source:market-data')?.getAttribute('data-origin')).toBe('copied');
        expect(text(badge('copy:23/source:market-data'))).toContain(norm(formatPlannerTimestamp(copy.captured_at)));
        expect(label('copy:23/source:market-data')).toBe(tr(`tools.pacAllocator.planner.result.domains.${copy.domain}`));

        expect(badge('manual:route:11')?.getAttribute('data-origin')).toBe('manual');
        expect(text(badge('manual:route:11'))).toContain(norm(formatPlannerTimestamp(manual.entered_at)));
        expect(label('manual:route:11')).toBe(manual.label);

        expect(badge('copy:labelled')?.getAttribute('data-origin')).toBe('copied');
        expect(text(badge('copy:labelled'))).toContain(norm(formatPlannerTimestamp('2026-11-15T08:00:00Z')));
        expect(label('copy:labelled')).toBe('Broker statement');

        await fireEvent.click(toggle);
        expect(toggle.getAttribute('aria-expanded')).toBe('false');
        expect(byTestId('order-detail-provenance', REB)).toBeNull();
    });

    // Pins the `$effect` that closes the provenance when the order goes: the next order opens with it closed.
    it('an order closed and another opened starts with the provenance closed', async () => {
        const {base, order, lookup} = setup();
        const view = mount({order, names: base.names, lookup, digits: base.digits}, REBALANCER_PLANNER_PROFILE);
        await fireEvent.click(byTestId('order-detail-provenance-toggle', REB)!);
        expect(byTestId('order-detail-provenance', REB)).not.toBeNull();

        await view.show(null);
        await waitFor(() => expect(byTestId('order-detail-facts', REB)).toBeNull());

        await view.show(structuredClone(base.solution.order_rows[1]) as Json);
        await waitFor(() => expect(byTestId('order-detail-facts', REB)).not.toBeNull());
        expect(byTestId('order-detail-provenance-toggle', REB)?.getAttribute('aria-expanded')).toBe('false');
        expect(byTestId('order-detail-provenance', REB)).toBeNull();
    });
});

describe('closing the dialog', () => {
    // Pins the footer's «Close» and the dialog's own close button, both wired to `onclose`.
    it('the footer button and the close button both ask the parent to close', async () => {
        const base = answer(pacNoroad, 'pac_allocator');
        const {onclose} = mount({order: pacOrder(base), names: base.names, lookup: base.lookup, digits: base.digits});
        await fireEvent.click(byTestId('order-detail-done')!);
        expect(onclose).toHaveBeenCalledTimes(1);
        await fireEvent.click(byTestId('order-detail-close')!);
        expect(onclose).toHaveBeenCalledTimes(2);
    });
});
