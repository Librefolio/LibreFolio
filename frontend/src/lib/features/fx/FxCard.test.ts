// @vitest-environment jsdom
/**
 * FxCard — component test (Vitest + jsdom): the FX list card's rate keeps its significant digits, whichever way round
 * the card shows the pair (C-97c-4, decision D-C97c-1 of the coordinator, 17/10).
 *
 * The card of a pair on the FX list shows its last rate the way the card shows the pair: as stored, or inverted by the
 * swap button (`fx-swap-btn`, remembered in `fxCardInversionStore`). The rate is written with four fixed decimals —
 * `formatFixed(lastRate, 4)` (FxCard.svelte) — so a weak currency read against a strong one loses its digits: LBP→USD
 * (≈ 0.0000112) reads `0.0000`, IDR→USD (≈ 0.0000625) `0.0001`, USD-VND swapped to VND→USD (≈ 0.0000412) `0.0000`. The
 * contract: `formatPrice(lastRate, {minDecimals: 4})` — four decimals at least, as many as the first four significant
 * digits need (`priceFractionDigits`, formatFixed.ts), at most twelve. Markup and classes unchanged.
 *
 * Reds on HEAD, because the site still writes `formatFixed(lastRate, 4)`: LBP-USD at 0.0000112 (today `0.0000`), IDR-USD
 * at 0.0000625 (today `0.0001`), USD-VND at 24272 swapped to VND→USD, 1/24272 ≈ 0.0000411997 (today `0.0000`). Guards,
 * green today and after: EUR-USD at 1.0823 (`1.0823`), and USD-VND before the swap (`24,272.0000`).
 *
 * Premises, checked in each case before the card is read: the cure's formatter writes the expected text
 * (`formatPrice(x, {minDecimals: 4})`, the oracle: the typed strings are its own, not guesses) and the site's formatter
 * today writes what the card shows today (`formatFixed(x, 4)`, the barrier). A red after them is the site's.
 *
 * The harness. The real card, with real i18n and the real inversion store, emptied after each case (the swap writes it,
 * and it outlives the card). As in `FxMissingRate.test.ts`, `goto` is a spy and the currency store, which would ask the
 * API, answers a fixed flag. The mini chart is stood in, as `AssetSetRiskReturnSection.test.ts` stands in its scatter:
 * the real one draws through ECharts on a canvas jsdom does not have, and it is not the subject. The stand-in renders
 * nothing, so it adds no figure to the card.
 *
 * Reading. The rate has no handle of its own: its span carries no `data-testid` — only the card (`fx-card-<slug>`), the
 * pair label (`fx-pair-label`), the swap button (`fx-swap-btn`) and the Δ (`fx-range-delta`) have one. As
 * `AssetTable.test.ts` reads the asset card's live price, the rate is read in its card, mounted with no Δ so that the
 * rate is the only figure there, and matched as a whole number token. The way round is read off the pair label: its
 * currency codes, in order. English UI on jsdom's en-US browser, checked before each case: the digits are typed.
 *
 * Registered in `front_component_unit` (`scripts/test_runner/_frontend_utility.py`, action `component-unit`), next to
 * `FxMissingRate.test.ts`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

/**
 * The mini chart, stood in. A compiled Svelte 5 component is a function of `(anchor, props)`; this one renders nothing,
 * so the card's text holds no figure of the chart's.
 */
vi.mock('$lib/components/charts/PriceChartCompact.svelte', () => ({default: function PriceChartCompactStandIn(): void {}}));
vi.mock('$app/navigation', () => ({goto: vi.fn()}));
vi.mock('$lib/stores/reference/currencyStore', async () => ({
    ensureCurrenciesLoaded: vi.fn(),
    getCurrencyInfo: (code: string) => ({code, flag_emoji: '🏳️'}),
    currencyStoreVersion: (await import('svelte/store')).writable(0),
}));

import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {goto} from '$app/navigation';
import {_ as t} from '$lib/i18n';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {clearCardInversions, setCardInverted} from '$lib/features/fx/fxCardInversionStore';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import {guardedFxSync, resetFxSyncGuard} from '$lib/features/fx/fxSyncGuard.svelte';
import {formatFixed, formatPrice} from '$lib/utils/core/formatFixed';
import type {RangeDelta} from '$lib/utils/rangeChange';
import {SIGN_TEXT} from '$lib/theme/toneClasses';
import FxCard from './FxCard.svelte';

/**
 * The premise of a case: the cure, `formatPrice(value, {minDecimals: 4})`, writes `cure`, and the site's formatter today,
 * `formatFixed(value, 4)`, writes `today`. Checked before the card is read, so a red after them is the site's.
 */
function premise(value: number, cure: string, today: string): void {
    expect(formatPrice(value, {minDecimals: 4}), `control: the cure, formatPrice(${value}, {minDecimals: 4}), writes ${cure}`).toBe(cure);
    expect(formatFixed(value, 4), `barrier: the site today, formatFixed(${value}, 4), writes ${today}`).toBe(today);
}

/** `digits` as a whole number in a text: no digit, decimal mark, group separator or sign glued to either side. */
function numberToken(digits: string): RegExp {
    return new RegExp(`(?<![\\d.,+\\-\\u2212])${digits.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![.,]?\\d)`);
}

/** Mount the card of the pair `base`-`quote`, stored at `rate` on the last day of the range, with no Δ; answer its root. */
/**
 * The card of `base`-`quote` stored at `rate`; `inverseRate` is the backend's `inverse_rate`, one over it at 15
 * significant digits, which the swapped card shows (DF-8h-7): the fixture writes it, the card never divides.
 */
function mountCard(base: string, quote: string, rate: number, inverseRate: number | null = null): HTMLElement {
    const slug = `${base}-${quote}`;
    const {container} = render(FxCard, {base, quote, slug, data: [{date: '2026-10-16', rate, inverseRate, backwardFillInfo: null}]});
    return within(container).getByTestId(`fx-card-${slug}`);
}

/** The currency codes of the card's pair label, in the order the card shows them. */
function pairOf(card: HTMLElement): string[] {
    return (within(card).getByTestId('fx-pair-label').textContent ?? '').match(/\b[A-Z]{3}\b/g) ?? [];
}

/** The card's text, whitespace runs collapsed: mounted with no Δ, its rate is the only figure in it. */
function textOf(card: HTMLElement): string {
    return (card.textContent ?? '').replace(/\s+/g, ' ').trim();
}

beforeAll(async () => {
    await setupI18n();
});

describe('FxCard — the rate keeps its significant digits, either way round (C-97c-4, D-C97c-1)', () => {
    beforeEach(() => {
        // The expected digits are typed: the premise that the card writes en-US, checked.
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
    });

    afterEach(() => {
        // The swap writes the module-level inversion store, which outlives the card: empty it for the next case.
        clearCardInversions();
    });

    it('LBP→USD at 0.0000112 reads 0.0000112, not 0.0000', () => {
        premise(0.0000112, '0.0000112', '0.0000');
        const card = mountCard('LBP', 'USD', 0.0000112);

        expect(pairOf(card), 'barrier: the card shows the pair as stored').toEqual(['LBP', 'USD']);
        expect(textOf(card), 'the rate (today 0.0000)').toMatch(numberToken('0.0000112'));
    });

    it('IDR→USD at 0.0000625 reads 0.0000625, not 0.0001 — 60 % off', () => {
        premise(0.0000625, '0.0000625', '0.0001');
        const card = mountCard('IDR', 'USD', 0.0000625);

        expect(pairOf(card), 'barrier: the card shows the pair as stored').toEqual(['IDR', 'USD']);
        expect(textOf(card), 'the rate (today 0.0001)').toMatch(numberToken('0.0000625'));
    });

    it('USD-VND at 24272, swapped to VND→USD, reads 1/24272 as 0.0000412, not 0.0000', async () => {
        premise(24272, '24,272.0000', '24,272.0000');
        premise(1 / 24272, '0.0000412', '0.0000');
        const card = mountCard('USD', 'VND', 24272, 0.0000411997363216875);
        expect(pairOf(card), 'barrier: the card opens on the pair as stored').toEqual(['USD', 'VND']);
        expect(textOf(card), 'guard: USD→VND, before the swap, reads 24,272.0000 as today').toMatch(numberToken('24,272.0000'));

        await fireEvent.click(within(card).getByTestId('fx-swap-btn'));

        expect(pairOf(card), 'barrier: the swap shows the pair the other way round').toEqual(['VND', 'USD']);
        expect(textOf(card), 'the rate, VND→USD (today 0.0000)').toMatch(numberToken('0.0000412'));
    });

    it('guard: EUR→USD at 1.0823 reads 1.0823 — four decimals, as today', () => {
        premise(1.0823, '1.0823', '1.0823');
        const card = mountCard('EUR', 'USD', 1.0823);

        expect(pairOf(card), 'barrier: the card shows the pair as stored').toEqual(['EUR', 'USD']);
        expect(textOf(card), 'the rate').toMatch(numberToken('1.0823'));
    });
});

// 81 U35: one sync per pair at a time. A card whose pair is syncing has its sync button off, with the reason; the button of
// another pair is untouched, and the card is as before when the sync ends.
describe('FxCard — the sync button of a pair that is syncing (81 U35)', () => {
    afterEach(() => {
        resetFxSyncGuard();
    });

    it('is off, and says which pair is syncing, while that pair syncs; on again when it ends', async () => {
        const onsync = vi.fn();
        const {container} = render(FxCard, {base: 'EUR', quote: 'USD', slug: 'EUR-USD', data: [{date: '2026-10-16', rate: 1.08, inverseRate: 0.925925925925926, backwardFillInfo: null}], onsync});
        const button = within(container).getByTestId('fx-pair-sync-EUR-USD');
        expect(button).toBeEnabled();

        let end!: () => void;
        const running = guardedFxSync(['EUR-USD'], () => new Promise<void>((resolve) => (end = resolve)));
        await waitFor(() => expect(button).toBeDisabled());
        expect(button).toHaveAttribute('data-syncing', 'true');
        expect(button, 'the button is off with no reason').toHaveAttribute('data-disabled-reason', 'pair-syncing');
        await fireEvent.click(button);
        expect(onsync).not.toHaveBeenCalled();
        // The reason shows in the Button's tooltip at the click (85: a Button has no `title`); only the pair is asserted.
        const tip = document.querySelector<HTMLElement>('[role="tooltip"]');
        expect(tip, 'the click on the button that is off shows no reason').not.toBeNull();
        expect(tip?.textContent, 'the reason does not name the pair').toContain('EUR/USD');

        end();
        await running;
        await waitFor(() => expect(button).toBeEnabled());
        await fireEvent.click(button);
        expect(onsync).toHaveBeenCalledTimes(1);
    });

    it('leaves the card of another pair alone', async () => {
        const {container} = render(FxCard, {base: 'EUR', quote: 'GBP', slug: 'EUR-GBP', data: [{date: '2026-10-16', rate: 0.85, inverseRate: 1.17647058823529, backwardFillInfo: null}]});
        let end!: () => void;
        const running = guardedFxSync(['EUR-USD'], () => new Promise<void>((resolve) => (end = resolve)));
        expect(within(container).getByTestId('fx-pair-sync-EUR-GBP')).toBeEnabled();
        end();
        await running;
    });
});

describe('FxCard — its footer', () => {
    it('draws settings, sync, reload and delete in this order; each hands the page the pair and never opens the detail', async () => {
        resetFxSyncGuard();
        const calls = {onsettings: vi.fn(), onsync: vi.fn(), onrefresh: vi.fn(), ondelete: vi.fn()};
        const {container} = render(FxCard, {base: 'EUR', quote: 'CHF', slug: 'EUR-CHF', data: [], ...calls});
        const card = within(container).getByTestId('fx-card-EUR-CHF');
        const footer = [...card.querySelectorAll('button')].filter((button) => !['fx-swap-btn', 'fx-card-view-toggle'].includes(button.dataset.testid ?? ''));

        expect(footer.map((button) => [button.dataset.testid, button.getAttribute('aria-label')])).toEqual([
            ['fx-card-settings', get(t)('chartSettings.title')],
            ['fx-pair-sync-EUR-CHF', get(t)('fx.card.syncFromProvider')],
            [undefined, get(t)('common.refresh')],
            [undefined, get(t)('fx.deletePair')],
        ]);
        expect(footer[1]).toHaveAttribute('data-syncing', 'false');
        vi.mocked(goto).mockClear();

        for (const button of footer) await fireEvent.click(button);

        expect(calls.onsettings.mock.calls).toEqual([[{slug: 'EUR-CHF'}]]);
        expect(calls.onsync.mock.calls).toEqual([[{slug: 'EUR-CHF', base: 'EUR', quote: 'CHF'}]]);
        expect(calls.onrefresh.mock.calls).toEqual([[{slug: 'EUR-CHF'}]]);
        expect(calls.ondelete.mock.calls).toEqual([[{base: 'EUR', quote: 'CHF', slug: 'EUR-CHF'}]]);
        expect(goto).not.toHaveBeenCalled();
    });

    it('its Sync is off for a pair with no provider but the manual one', async () => {
        const onsync = vi.fn();
        const {container} = render(FxCard, {base: 'EUR', quote: 'CHF', slug: 'EUR-CHF', data: [], manualOnly: true, onsync});
        const button = within(container).getByTestId('fx-pair-sync-EUR-CHF');

        expect(button).toHaveAttribute('data-disabled-reason', 'manual-only');
        await fireEvent.click(button);
        expect(onsync).not.toHaveBeenCalled();
    });
});

describe('FxCard — the arrow says the direction, the figure has no sign (FM-1)', () => {
    const NO_DELTA: RangeDelta = {pct: null, abs: null};

    it.each([
        {what: 'a rise', delta: 1.25, text: '▲ 1.25%', direction: 'up', word: 'trend.up'},
        {what: 'a fall', delta: -1.25, text: '▼ 1.25%', direction: 'down', word: 'trend.down'},
        {what: 'no change', delta: 0, text: '0.00%', direction: 'flat', word: null},
        {what: 'a change under the two decimals', delta: -0.001, text: '0.00%', direction: 'flat', word: null},
    ])('$what reads $text, and the name of the card says it in words', ({delta, text, direction, word}) => {
        const {container} = render(FxCard, {base: 'EUR', quote: 'USD', slug: 'EUR-USD', data: [{date: '2026-10-16', rate: 1.08, inverseRate: null, backwardFillInfo: null}], rangeDeltas: {direct: {...NO_DELTA, pct: delta}, inverse: NO_DELTA}});
        const card = within(container).getByTestId('fx-card-EUR-USD');
        const shown = within(card).getByTestId('fx-range-delta');

        expect(textOf(shown)).toBe(text);
        expect(shown).toHaveAttribute('data-direction', direction);
        expect(shown).toHaveClass(SIGN_TEXT.market[direction === 'up' ? 'gain' : direction === 'down' ? 'loss' : 'zero']);
        expect(card, 'the arrow is not read out').not.toHaveAccessibleName(/[▲▼]/);
        if (word) expect(card).toHaveAccessibleName(new RegExp(`1\\.25%\\s+${get(t)(word)}`));
        else for (const key of ['trend.up', 'trend.down']) expect(card.textContent).not.toContain(get(t)(key));
    });
});

describe('FxCard — the day the change is measured from (CF-4)', () => {
    const DIRECT_DAY = '2026-01-05';
    /** Not what the server sends (one day for both orientations): two days show which orientation the card reads. */
    const INVERSE_DAY = '2026-01-06';
    const DATED = {direct: {abs: 0.02, pct: 1.5, referenceDate: DIRECT_DAY}, inverse: {abs: -0.011, pct: -1.48, referenceDate: INVERSE_DAY}};

    afterEach(() => {
        clearCardInversions();
    });

    function mountDated(rangeDeltas: {direct: RangeDelta; inverse: RangeDelta}): HTMLElement {
        const {container} = render(FxCard, {base: 'EUR', quote: 'USD', slug: 'EUR-USD', data: [{date: '2026-10-16', rate: 1.08, inverseRate: 0.925925925925926, backwardFillInfo: null}], rangeDeltas});
        return within(container).getByTestId('fx-card-EUR-USD');
    }

    const sentence = (day: string) => get(t)('assets.rangeChangeSince', {values: {date: formatDay(day)}});

    it('publishes the day on the change and names it in its tooltip', async () => {
        const delta = within(mountDated(DATED)).getByTestId('fx-range-delta');
        expect(delta).toHaveAttribute('data-reference-date', DIRECT_DAY);

        await fireEvent.mouseEnter(delta.closest('.tooltip-wrapper') as HTMLElement);

        expect(await screen.findByRole('tooltip')).toHaveTextContent(sentence(DIRECT_DAY));
    });

    it('a card shown inverted names the day of the orientation it shows', () => {
        setCardInverted('EUR-USD', true);

        expect(within(mountDated(DATED)).getByTestId('fx-range-delta')).toHaveAttribute('data-reference-date', INVERSE_DAY);
    });

    it('leaves a click on the change to the card, which opens the pair', async () => {
        const card = mountDated(DATED);
        vi.mocked(goto).mockClear();

        await fireEvent.click(within(card).getByTestId('fx-range-delta'));

        expect(goto).toHaveBeenCalledTimes(1);
    });

    it('draws no tooltip without a day', () => {
        const delta = within(mountDated({direct: {abs: 0.02, pct: 1.5}, inverse: {abs: -0.011, pct: -1.48}})).getByTestId('fx-range-delta');

        expect(delta).not.toHaveAttribute('data-reference-date');
        expect(delta.closest('.tooltip-wrapper')).toBeNull();
    });
});
