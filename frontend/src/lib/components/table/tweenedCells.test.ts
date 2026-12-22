// @vitest-environment jsdom
/**
 * DF-8h-5: an animated amount of a table (`TweenedCell`) is compact, its frames drawn from the double's decimal text,
 * its whole value in the copy — never while privacy masks it.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {setupI18n} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import * as cells from './tweenedCells';
import TweenedCell from './TweenedCell.svelte';

type TweenedOut = {component: unknown; props: {currency: string; format: (shown: number) => string; copyText: string | null; class: string}};
const tweenedAmountCell = (value: number, code: string, opts?: Record<string, unknown>, classes?: string) => (cells as unknown as {tweenedAmountCell: (v: number, c: string, o?: Record<string, unknown>, k?: string) => TweenedOut}).tweenedAmountCell(value, code, opts, classes);

beforeAll(async () => {
    await setupI18n('en');
});

describe('tweenedAmountCell — an animated amount of a table, compact (DF-8h-5)', () => {
    afterEach(() => setPrivacyEnabled(false));

    it('draws compact frames from the double’s decimal text, the currency apart, the whole value to copy', () => {
        const cell = tweenedAmountCell(1100.256, 'EUR');
        expect(cell.component).toBe(TweenedCell);
        expect(cell.props.currency).toBe('EUR');
        expect(cell.props.format(0.0034567)).toBe('0.0035');
        expect(cell.props.format(1100.256)).toBe('1,100.26');
        expect(cell.props.copyText).toBe('1,100.256');
    });

    it('no digit dropped: no copy text; showSign and the classes pass through', () => {
        const cell = tweenedAmountCell(12.5, 'EUR', {showSign: true}, 'font-medium');
        expect(cell.props.format(12.5)).toBe('+12.50');
        expect(cell.props.copyText).toBeNull();
        expect(cell.props.class).toContain('font-medium');
    });

    it('the frames and the copy take the currency’s decimals (FMT-1)', () => {
        expect(tweenedAmountCell(1000, 'JPY').props.format(1000)).toBe('1,000');
        expect(tweenedAmountCell(12.5, 'KWD').props.format(12.3456)).toBe('12.346');
        expect(tweenedAmountCell(12.3456, 'KWD').props.copyText).toBe('12.3456');
        expect(tweenedAmountCell(2345.5, 'JPY').props.format(2345.5)).toBe('2,346');
        expect(tweenedAmountCell(2345.5, 'JPY').props.copyText).toBe('2,345.5');
    });

    it('under privacy a personal amount is masked and copies nothing; a public one keeps its copy', () => {
        setPrivacyEnabled(true);
        expect(tweenedAmountCell(1100.256, 'EUR').props.copyText).toBeNull();
        expect(tweenedAmountCell(1100.256, 'EUR').props.format(1100.256)).not.toMatch(/\d/);
        expect(tweenedAmountCell(0.0034567, 'EUR', {sensitivity: 'public'}).props.copyText).toBe('0.0034567');
    });
});
