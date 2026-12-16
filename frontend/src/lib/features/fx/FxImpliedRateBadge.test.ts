// @vitest-environment jsdom
/**
 * The one chip of a conversion's implied rate (H2-4): the transaction form, the bulk editor and the import preview draw
 * it, with the same tooltip and the same spread (`computeSpread`).
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import {formatFixed} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {computeSpread} from './fxConversionHelper';
import FxImpliedRateBadge from './FxImpliedRateBadge.svelte';

const from = {code: 'USD', amount: -4.08};
const to = {code: 'EUR', amount: 3.49};
const implied = 3.49 / 4.08;
const market = {date: '2026-03-02', rate: 0.85, inverseRate: null, backwardFillInfo: null};
const spread = formatPercent(computeSpread(implied, market.rate)!.percent);

const props = {from, to, marketPoint: undefined, variant: 'pair' as const, chipClass: '', testId: 'rate'};
const chip = () => screen.getByTestId('rate');
const tooltip = () => screen.getByRole('tooltip');

beforeAll(async () => {
    await setupI18n();
});

describe('FxImpliedRateBadge', () => {
    it('the pair chip names the two currencies before «@ rate», the form chip shows the rate alone', () => {
        const pair = render(FxImpliedRateBadge, props);
        for (const piece of ['USD', 'EUR', `@ ${formatFixed(implied, 4)}`]) expect(chip().textContent).toContain(piece);
        pair.unmount();

        render(FxImpliedRateBadge, {...props, variant: 'icon'});
        expect(chip().textContent?.trim()).toBe(formatFixed(implied, 4));
    });

    it.each([
        {why: 'one currency', to: {code: 'USD', amount: 3}},
        {why: 'a zero amount', to: {code: 'EUR', amount: 0}},
    ])('draws nothing when the amounts imply no rate: $why', ({to}) => {
        render(FxImpliedRateBadge, {...props, to});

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

        expect(tooltip().textContent).toContain(spread);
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
