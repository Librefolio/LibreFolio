// @vitest-environment jsdom
/**
 * A money amount in the planner's tables wraps when its column is too narrow and is never cut. It breaks between the
 * number with its symbol (`449.00 $`) and the flag with the code (`🇺🇸 USD`); the first half breaks inside only when
 * it alone is wider than the cell, the second never.
 *
 * jsdom lays nothing out, so each cell type is held to the structure the browser breaks by: each half is one unit
 * (`data-money-part`), one plain space stands between them, and the cell's text is the formatter's, unchanged.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';
import {get} from 'svelte/store';

// The currency store asks the API for its catalogue: two currencies answer, one with a symbol and one without.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get: () =>
                vi.fn(async () => ({
                    items: [
                        {code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: '🇺🇸'},
                        {code: 'CHF', name: 'Swiss Franc', symbol: 'CHF', flag_emoji: '🇨🇭'},
                    ],
                })),
        },
    ),
}));

import {cleanup, render, screen, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import type {PlannerDraft} from '../draft.svelte';
import {catalogCurrencyDigits, formatExactMoneyPlain, formatPlannerMoneyPlain, formatPlannerPricePlain} from '../format';
import type {PlannerPreview} from '../preview.svelte';
import ResultCell, {type ResultCellContent} from '../result/ResultCell.svelte';
import {instructionText, priceText} from '../result/text';
import type {PlannerAnyOrderRow, PlannerExactPrice} from '../types';
import PositionGainCell from './PositionGainCell.svelte';
import PositionValueCell from './PositionValueCell.svelte';
import ReviewCell, {type ReviewCellContent} from './ReviewCell.svelte';

const USD = '🇺🇸 USD';
const digits = catalogCurrencyDigits([
    {currency: 'USD', minor_unit: '0.01'},
    {currency: 'CHF', minor_unit: '0.01'},
]);

beforeAll(async () => {
    await setupI18n();
    await ensureCurrenciesLoaded('en');
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

/** The units a cell draws its amounts as: which half each is, and its text. */
const units = (node: Element) => [...node.querySelectorAll<HTMLElement>('[data-money-part]')].map((unit) => [unit.dataset.moneyPart, unit.textContent]);

/** The two units a formatted amount must be drawn as. */
function halves(text: string, currency = USD): string[][] {
    expect(text.endsWith(` ${currency}`), `control: «${text}» ends with the currency`).toBe(true);
    return [
        ['amount', text.slice(0, -currency.length - 1)],
        ['currency', currency],
    ];
}

function result(cell: ResultCellContent): HTMLElement {
    const {container} = render(ResultCell, {cell});
    flushSync();
    return container;
}

describe('a money amount breaks only between the number with its symbol and the flag with its code', () => {
    it('unless the number with its symbol alone is wider than the cell: then that half breaks too, as a last resort', () => {
        const node = result({type: 'money', amount: '449', currency: 'USD', digits});
        const [amount, currency] = [...node.querySelectorAll<HTMLElement>('[data-money-part]')];

        // jsdom lays nothing out: what can be held here is the classes the browser acts on. An inline block moves to the
        // next line whole and breaks inside only when it cannot fit a line of its own.
        expect([...amount.classList]).toEqual(expect.arrayContaining(['inline-block', 'max-w-full', '[overflow-wrap:anywhere]']));
        expect([...amount.classList]).not.toContain('whitespace-nowrap');
        expect([...currency.classList]).toContain('whitespace-nowrap');
    });

    it('a posted amount (sales, purchases, ledger)', () => {
        const node = result({type: 'money', amount: '449', currency: 'USD', digits});
        const text = formatPlannerMoneyPlain('449', 'USD', {digits});

        expect(units(node)).toEqual(halves(text));
        expect(units(node)[0][1], 'the symbol stays with the number').toMatch(/449.*\$$/);
        expect(node.textContent?.trim()).toBe(text);
    });

    it('a computed amount (gain, allocation, taxes), with its «≈» and its sign', () => {
        const money = {currency: 'USD', value: {kind: 'exact_ratio' as const, numerator: '2000', denominator: '3', display_decimal: '666.666667', display_scale: 6, display_authority: 'non_authoritative' as const}};
        const node = result({type: 'exactMoney', money, digits, signed: true, testid: 'gain'});
        const text = formatExactMoneyPlain(money, {digits, signed: true});

        expect(text.startsWith('≈+'), 'control: rounded and signed').toBe(true);
        expect(units(screen.getByTestId('gain'))).toEqual(halves(text));
        expect(screen.getByTestId('gain').textContent).toBe(text);
        expect(node.querySelectorAll('[data-testid="gain"]')).toHaveLength(1);
    });

    it('a currency with no symbol of its own, a masked amount, and no amount', () => {
        const chf = result({type: 'money', amount: '449', currency: 'CHF', digits});
        expect(units(chf)).toEqual(halves(formatPlannerMoneyPlain('449', 'CHF', {digits}), '🇨🇭 CHF'));
        cleanup();

        setPrivacyEnabled(true);
        const masked = result({type: 'money', amount: '449', currency: 'USD', digits});
        expect(units(masked)[0][1]).toContain(PRIVACY_PLACEHOLDER);
        expect(units(masked)).toEqual(halves(formatPlannerMoneyPlain('449', 'USD', {digits})));
        cleanup();

        const none = result({type: 'money', amount: null, currency: 'USD', digits});
        expect(units(none)).toEqual([]);
        expect(none.textContent?.trim()).toBe('—');
    });

    it.each([
        ['for one unit', '1'],
        ['inside its sentence, for more than one', '100'],
    ])('a price %s', (_label, quoteBase) => {
        const price = {value: {kind: 'finite_decimal', value: '430'}, currency: 'USD', quote_base_quantity: quoteBase} as unknown as PlannerExactPrice;
        const node = result({type: 'price', price, digits});

        expect(units(node)).toEqual(halves(formatPlannerPricePlain('430', 'USD', digits)));
        expect(node.textContent?.trim()).toBe(priceText(price, get(t), digits));
    });

    it('an amount inside an order’s instruction', () => {
        const order = {kind: 'sell', instruction: {kind: 'amount', amount: {amount: '1500', currency: 'USD'}}} as unknown as PlannerAnyOrderRow;
        result({type: 'instruction', order, digits});
        const sentence = screen.getByTestId('pac-planner-plan-instruction');

        expect(units(sentence)).toEqual(halves(formatPlannerMoneyPlain('1500', 'USD', {digits})));
        expect(sentence.textContent).toBe(instructionText(order, get(t), digits));
    });

    it('the amounts of the review', () => {
        const review = (value: unknown) => {
            const {container} = render(ReviewCell, {cell: {type: 'value', fact: {value}} as unknown as ReviewCellContent});
            flushSync();
            return container;
        };

        const money = review({kind: 'money', amount: '800', currency: 'USD', selected: '500'});
        expect(units(money)).toEqual([...halves(formatPlannerMoneyPlain('500', 'USD')), ...halves(formatPlannerMoneyPlain('800', 'USD'))]);
        cleanup();

        const price = review({kind: 'price', amount: '430', currency: 'USD', units: '1'});
        expect(units(price)).toEqual(halves(formatPlannerPricePlain('430', 'USD')));
    });

    it('a position’s value on the Assets step', () => {
        const draft = {
            data: {positions: [{key: 'p', assetKey: 'a', quantity: '2'}], valuationCurrency: 'USD'},
            asset: () => ({price: {amount: '645', currency: 'USD', quoteBaseQuantity: '1'}}),
        } as unknown as PlannerDraft;
        render(PositionValueCell, {draft, positionKey: 'p'});
        const value = screen.getByTestId('pac-planner-position-value');
        const text = formatPlannerMoneyPlain('1290', 'USD', {minorUnit: true});

        expect(units(value)).toEqual(halves(text));
        expect(value.textContent).toBe(text);
    });

    it('a position’s gain on the Assets step', () => {
        const gain = {currency: 'USD', value: {kind: 'finite_decimal', value: '-50'}};
        const preview = {positions: [{holding_id: 'p', unrealized_gain: {kind: 'available', value: gain}}], positionsStale: false} as unknown as PlannerPreview;
        render(PositionGainCell, {preview, positionKey: 'p'});
        const cell = screen.getByTestId('pac-planner-position-gain');
        const text = formatExactMoneyPlain(gain as never, {signed: true});

        expect(units(cell)).toEqual(halves(text));
        expect(cell.textContent?.trim()).toBe(text);
    });
});
