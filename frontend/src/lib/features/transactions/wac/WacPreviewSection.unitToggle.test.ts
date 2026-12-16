// @vitest-environment jsdom
/**
 * WacPreviewSection — the «Total / Per unit» switch of the cost basis.
 *
 * The value the component reports is always per unit: it is what gets saved in `cost_basis_override`, and the backend
 * refuses (never rounds) a value past 12 decimals or 15 significant digits. So a cost typed as a total must come out
 * divided exactly and inside those limits, the total shown must be the one typed, and leaving the field without a change
 * must report nothing. Every figure here is invented.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';

vi.mock('$lib/api', () => ({zodiosApi: new Proxy({}, {get: () => vi.fn(async () => ({items: []}))})}));

import WacPreviewSection from './WacPreviewSection.svelte';

type Cash = {code: string; amount: string} | null;

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    globalThis.localStorage?.clear();
});

async function mountInTotalMode(props: {quantity: string; value?: Cash; mode?: 'manual' | 'auto'}) {
    const onChange = vi.fn<(v: Cash) => void>();
    const onModeChange = vi.fn<(m: 'manual' | 'auto') => void>();
    render(WacPreviewSection, {props: {value: props.value ?? null, mode: props.mode ?? 'manual', quantity: props.quantity, onChange, onModeChange, testid: 'wac'}});
    await fireEvent.click(screen.getByTestId('wac-unit-toggle-total'));
    const amount = screen.getByTestId('wac-input-amount') as HTMLInputElement;
    return {amount, onChange, onModeChange};
}

const lastAmount = (onChange: ReturnType<typeof vi.fn>): string | undefined => (onChange.mock.lastCall?.[0] as Cash | undefined)?.amount;

describe('WacPreviewSection — a cost typed as a total is saved per unit inside the backend limits', () => {
    it.each([
        ['3', '100', '33.3333333333333'],
        ['3', '10000', '3333.33333333333'],
        ['7', '123456789.123456', '17636684.1604937'],
        ['-4', '100', '25'],
    ])('quantity %s, total %s → %s per unit', async (quantity, total, perUnit) => {
        const {amount, onChange} = await mountInTotalMode({quantity});
        await fireEvent.input(amount, {target: {value: total}});
        expect(lastAmount(onChange)).toBe(perUnit);
    });

    it('keeps the sign of a negative total, so the field and the backend can still refuse it', async () => {
        const {amount, onChange} = await mountInTotalMode({quantity: '3'});
        await fireEvent.input(amount, {target: {value: '-100'}});
        expect(lastAmount(onChange)).toBe('-33.3333333333333');
    });
});

describe('WacPreviewSection — the total shown', () => {
    it('stays the one typed while the field is being written, even when the per-unit cost cannot give it back', async () => {
        const onChange = vi.fn<(v: Cash) => void>();
        const props = {value: null as Cash, mode: 'manual' as const, quantity: '3000000', onChange, testid: 'wac'};
        const {rerender} = render(WacPreviewSection, {props});
        await fireEvent.click(screen.getByTestId('wac-unit-toggle-total'));
        const amount = screen.getByTestId('wac-input-amount') as HTMLInputElement;
        await fireEvent.input(amount, {target: {value: '100'}});
        expect(lastAmount(onChange)).toBe('0.0000333333333333333');
        await rerender({...props, value: onChange.mock.lastCall![0]});
        expect(amount.value).toBe('100');
    });

    it('is the exact product of the saved per-unit cost, at its 15 significant digits (DF-8)', async () => {
        const {amount} = await mountInTotalMode({quantity: '3', value: {code: 'EUR', amount: '3333.33333333333'}});
        expect(amount.value).toBe('9999.99999999999');
    });

    it('leaving the field untouched reports nothing', async () => {
        const {amount, onChange} = await mountInTotalMode({quantity: '7', value: {code: 'EUR', amount: '170.326112275798'}});
        await fireEvent.blur(amount);
        expect(onChange).not.toHaveBeenCalled();
    });

    it('leaving the field untouched keeps the average cost on «Auto»', async () => {
        const {amount, onChange, onModeChange} = await mountInTotalMode({quantity: '7', mode: 'auto', value: {code: 'EUR', amount: '170.326112275798'}});
        await fireEvent.blur(amount);
        expect(onModeChange).not.toHaveBeenCalled();
        expect(onChange).not.toHaveBeenCalled();
    });
});
