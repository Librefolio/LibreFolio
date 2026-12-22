// @vitest-environment jsdom
/**
 * TweenedCell — a figure of a table that moves to its new value (86 ANIM step 2, the developer's decision of 01/12/2026).
 *
 * - It starts at its value: a table that is drawn, sorted or paged never counts up from zero.
 * - A new value of the same figure moves from the old one; a new `jumpKey` (another currency, another figure) jumps.
 * - The table decides whether its figures may move (`setTableMotion`, 50 rows in view at most); «reduce motion» too.
 *
 * «Moves» is read right after the change: no animation frame has run yet, so a figure that already reads its new value
 * jumped. jsdom has no `matchMedia`: the default here is motion, a case that asks for less sets its own.
 */
import {afterEach, describe, expect, it} from 'vitest';
import {tick} from 'svelte';
import {cleanup, render, screen, waitFor} from '$test/component';
import {cellScreenText} from './rowCopyText';
import TweenedCell, {TABLE_MOTION_CONTEXT} from './TweenedCell.svelte';

const format = (value: number) => value.toFixed(2);
const shown = () => screen.getByTestId('figure').textContent ?? '';

function mount(props: Record<string, unknown>, motion?: () => boolean) {
    const context = motion ? new Map([[TABLE_MOTION_CONTEXT, motion]]) : undefined;
    return render(TweenedCell, {props: {value: 10, format, testId: 'figure', ...props}, context});
}

afterEach(() => {
    cleanup();
    delete (window as {matchMedia?: unknown}).matchMedia;
});

describe('TweenedCell', () => {
    it('starts at its value, never from zero', () => {
        mount({value: 1234.5});
        expect(shown()).toBe('1234.50');
    });

    it('moves to a new value of the same figure, and ends on it', async () => {
        const {rerender} = mount({value: 10});
        await rerender({value: 20, format, testId: 'figure'});
        await tick();
        expect(shown(), 'right after the change the figure is still on its way').not.toBe('20.00');
        await waitFor(() => expect(shown()).toBe('20.00'), {timeout: 3000});
    });

    it('jumps when the figure is another one (a new jump key: another currency)', async () => {
        const {rerender} = mount({value: 10, jumpKey: 'EUR'});
        await rerender({value: 20, format, testId: 'figure', jumpKey: 'USD'});
        await tick();
        expect(shown()).toBe('20.00');
    });

    it('jumps when its table says its figures do not move (too many rows in view)', async () => {
        const {rerender} = mount({value: 10}, () => false);
        await rerender({value: 20, format, testId: 'figure'});
        await tick();
        expect(shown()).toBe('20.00');
    });

    it('moves when its table lets it', async () => {
        const {rerender} = mount({value: 10}, () => true);
        await rerender({value: 20, format, testId: 'figure'});
        await tick();
        expect(shown()).not.toBe('20.00');
    });

    it('jumps when the reader asked for less motion', async () => {
        window.matchMedia = ((query: string) => ({matches: query.includes('prefers-reduced-motion'), media: query, addEventListener() {}, removeEventListener() {}})) as unknown as typeof window.matchMedia;
        const {rerender} = mount({value: 10});
        await rerender({value: 20, format, testId: 'figure'});
        await tick();
        expect(shown()).toBe('20.00');
    });

    it('a new format (privacy turned on) is drawn at once, with no movement', async () => {
        const {rerender} = mount({value: 10});
        await rerender({value: 10, format: () => '•••', testId: 'figure'});
        await tick();
        expect(shown()).toBe('•••');
    });

    it('carries the caller’s data attributes on the number’s span (the risk table’s data-measured)', () => {
        mount({attributes: {'data-measured': 'true'}});
        expect(screen.getByTestId('figure').getAttribute('data-measured')).toBe('true');
    });
});

/**
 * DF-8h-0: a TweenedCell draws a frame of its animation, or the end value rounded by `format`; «Copy cell» and «Copy row»
 * read the screen. `copyText` is the whole value: on the number's span (`.currency-amount` for an amount, so the copy
 * keeps the currency written after it), and absent when the caller gives none — null while privacy masks the amount.
 */
describe('TweenedCell — the whole value to copy (DF-8h-0)', () => {
    it('an amount carries copyText on its .currency-amount span', () => {
        mount({value: 0.026, currency: 'EUR', copyText: '0.02600996'});
        const amount = screen.getByTestId('figure').querySelector('.currency-amount');
        expect(amount?.getAttribute('data-copy-text')).toBe('0.02600996');
    });

    it('a number without a currency carries it on the cell span', () => {
        mount({value: 12.3456, copyText: '12.3456'});
        expect(screen.getByTestId('figure').getAttribute('data-copy-text')).toBe('12.3456');
    });

    it('no copyText, or a null one (privacy), writes no attribute', async () => {
        const {rerender} = mount({value: 10, currency: 'EUR', copyText: '10.004'});
        await rerender({value: 10, format, testId: 'figure', currency: 'EUR', copyText: null});
        await tick();
        expect(screen.getByTestId('figure').querySelector('[data-copy-text]')).toBeNull();
    });
});

/**
 * COPY-TW: while the figure moves the screen shows a frame of the movement, a number it never had. «Copy» takes the
 * figure it is moving to, as `format` draws it (so masked where the formatter masks); at rest the DOM says it itself.
 */
describe('TweenedCell — a copy while the figure moves (COPY-TW)', () => {
    const copied = () => cellScreenText(screen.getByTestId('figure').parentElement!);

    it('takes the figure it is moving to, never the frame on screen, and writes nothing once it rests', async () => {
        const {rerender} = mount({value: 10});
        await rerender({value: 20, format, testId: 'figure'});
        await tick();
        expect(shown(), 'the figure is still on its way').not.toBe('20.00');
        expect(copied()).toBe('20.00');
        // The last frames already read «20.00»: the movement is over when the attribute goes, not when the text does.
        await waitFor(() => expect(screen.getByTestId('figure').hasAttribute('data-copy-text')).toBe(false), {timeout: 3000});
        expect(shown()).toBe('20.00');
    });

    it('an amount keeps the currency written after the number', async () => {
        const {rerender} = mount({value: 10, currency: 'EUR'});
        await rerender({value: 20, format, testId: 'figure', currency: 'EUR'});
        await tick();
        expect(shown()).not.toContain('20.00');
        expect(copied()).toMatch(/^20\.00 \S/);
        await waitFor(() => expect(copied()).toContain('20.00'), {timeout: 3000});
        await waitFor(() => expect(screen.getByTestId('figure').querySelector('[data-copy-text]')).toBeNull(), {timeout: 3000});
    });

    it('the caller’s whole value still wins while it moves', async () => {
        const {rerender} = mount({value: 10, copyText: '10'});
        await rerender({value: 20, format, testId: 'figure', copyText: '20.004'});
        await tick();
        expect(copied()).toBe('20.004');
    });
});
