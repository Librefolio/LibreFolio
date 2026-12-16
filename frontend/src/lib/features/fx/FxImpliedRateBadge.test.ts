// @vitest-environment jsdom
/**
 * The one chip of a conversion's implied rate (H2-4): the transaction form, the bulk editor and the import preview draw
 * it, with the same tooltip and the same spread (`computeSpread`).
 *
 * DF-8h-8: the rate is decimal text, never a float. From the two amounts the user types (form, Bulk) the chip computes
 * `|to| / |from|` at 15 significant digits and shows every digit, four decimals at least; in the import preview it
 * draws the rate the parse computed (`parsed`), compact as a table number (DF-8 Q2) with its whole value in `data-rate`.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import FxImpliedRateBadge from './FxImpliedRateBadge.svelte';

const from = {code: 'USD', amount: '-4.08'};
const to = {code: 'EUR', amount: '3.49'};
/** 3.49 / 4.08 at 15 significant digits, half-even: the backend's `fx_rates.implied_rate` gives the same. */
const IMPLIED = '0.855392156862745';
const market = {date: '2026-03-02', rate: 0.85, inverseRate: 1.17647058823529, backwardFillInfo: null};

const props = {from, to, marketPoint: undefined, variant: 'pair' as const, chipClass: '', testId: 'rate'};
const chip = () => screen.getByTestId('rate');
const tooltip = () => screen.getByRole('tooltip');

beforeAll(async () => {
    await setupI18n();
});

describe('FxImpliedRateBadge', () => {
    it('the pair chip names the two currencies before «@ rate», the form chip shows the rate alone; every digit', () => {
        const pair = render(FxImpliedRateBadge, props);
        for (const piece of ['USD', 'EUR', `@ ${IMPLIED}`]) expect(chip().textContent).toContain(piece);
        expect(chip().dataset.rate).toBe(IMPLIED);
        pair.unmount();

        render(FxImpliedRateBadge, {...props, variant: 'icon'});
        expect(chip().textContent?.trim()).toBe(IMPLIED);
    });

    it('a round rate keeps four decimals at least, and a small one every digit: 1.0850, 0.0000412', () => {
        const round = render(FxImpliedRateBadge, {...props, from: {code: 'EUR', amount: '1000'}, to: {code: 'USD', amount: '1085'}, variant: 'icon'});
        expect(chip().textContent?.trim()).toBe('1.0850');
        round.unmount();

        render(FxImpliedRateBadge, {...props, from: {code: 'VND', amount: '-1000000'}, to: {code: 'USD', amount: '41.2'}, variant: 'icon'});
        expect(chip().textContent?.trim()).toBe('0.0000412');
    });

    it.each([
        {why: 'one currency', to: {code: 'USD', amount: '3'}},
        {why: 'a zero amount', to: {code: 'EUR', amount: '0'}},
        {why: 'an amount that is no decimal text', to: {code: 'EUR', amount: ''}},
    ])('draws nothing when the amounts imply no rate: $why', ({to}) => {
        render(FxImpliedRateBadge, {...props, to});

        expect(screen.queryByTestId('rate')).toBeNull();
    });

    it('draws the rate the parse computed, never one divided here; compact on screen, whole in data-rate', () => {
        // Amounts that would divide to something else: the chip must show the parse's rate.
        render(FxImpliedRateBadge, {...props, from: {code: 'USD', amount: '-1'}, to: {code: 'EUR', amount: '1'}, parsed: {impliedRate: IMPLIED, base: 'USD', quote: 'EUR'}, compact: true});

        expect(chip().dataset.rate).toBe(IMPLIED);
        expect(chip().textContent).toMatch(/@\s*0\.86\b/);
        expect(chip().querySelector('[data-copy-text]')?.getAttribute('data-copy-text')).toBe(IMPLIED);
    });

    it('draws nothing when the parse gave no rate for the pair', () => {
        render(FxImpliedRateBadge, {...props, parsed: null});

        expect(screen.queryByTestId('rate')).toBeNull();
    });

    it('asks its caller for the rate when the tooltip opens, says «loading» until it arrives, then the spread', async () => {
        const onopen = vi.fn();
        const view = render(FxImpliedRateBadge, {...props, loading: true, onopen});
        expect(onopen).not.toHaveBeenCalled();

        await fireEvent.click(chip());
        expect(onopen).toHaveBeenCalled();
        expect(tooltip().textContent).toContain(get(t)('transactions.fxInfo.loading'));

        const placedAgain = vi.spyOn(window, 'requestAnimationFrame');
        await view.rerender({marketPoint: market, loading: false});

        // 0.855392156862745 - 0.85 = +0.005392156862745, +0.634371395617059 % → +0.63%
        expect(tooltip().textContent).toContain('+0.005392156862745 (+0.63%)');
        expect(tooltip().textContent).toContain(IMPLIED);
        expect(tooltip().textContent).not.toContain(get(t)('transactions.fxInfo.loading'));
        expect(placedAgain, 'a body that grew while open is placed again').toHaveBeenCalled();
        placedAgain.mockRestore();
    });

    it('without a loading flag, a missing rate reads as not available', async () => {
        render(FxImpliedRateBadge, props);
        await fireEvent.click(chip());

        expect(tooltip().textContent).toContain(get(t)('transactions.fxInfo.marketNotAvailable'));
    });

    it('a rate of an earlier day marks the chip', () => {
        render(FxImpliedRateBadge, {...props, marketPoint: {...market, backwardFillInfo: {actualRateDate: '2026-02-27', daysBack: 3}}});

        expect(chip().textContent).toContain('⚠️');
    });
});
