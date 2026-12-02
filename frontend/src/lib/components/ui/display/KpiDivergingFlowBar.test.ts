// @vitest-environment jsdom
/**
 * KpiDivergingFlowBar — component test (Vitest + jsdom).
 *
 * This bar was promoted out of `components/dashboard/` into `ui/display/` and
 * gained optional props on the way (`signedPct`, colours, height, layout,
 * `testId`). Both halves of that sentence are dangerous, and this file pins
 * them:
 *
 *   1. THE DEFAULTS MUST STILL RENDER THE DASHBOARD BAR. The dashboard feeds
 *      the bar with `depositPct`/`withdrawPct` (and, since ANIM, its value as a
 *      number to tween). If a future prop changes what a flow pair alone
 *      produces, the move stopped being invisible and the change is wrong.
 *   2. `width` MUST SURVIVE A NON-FINITE INPUT. `width: NaN%` is invalid CSS,
 *      so the declaration is discarded and the fill silently keeps its previous
 *      width — showing a stale figure as a current one. The test asserts the
 *      rendered `style.width`, which is exactly where that failure appears:
 *      `''` when the declaration was dropped, `'0%'` when it was clamped.
 *
 * Asserted on rendered geometry and on classes that carry meaning — never on a
 * translated string.
 */
import {describe, expect, it} from 'vitest';
import {render, screen, setupI18n, waitFor} from '$test/component';
import {TWEEN_HYDRATION_CONTEXT} from '$lib/components/ui/TweenedValue.svelte';

import KpiDivergingFlowBar from './KpiDivergingFlowBar.svelte';

/**
 * The two fills, selected structurally — left (negative) then right (positive).
 *
 * Deliberately NOT selected via `[style*="width"]`: when the width is invalid
 * the declaration is rejected outright and the element would vanish from such a
 * query, turning a precise "the width was dropped" failure into a vague "an
 * element is missing" one. Selecting on the rounding classes keeps the fill
 * findable no matter what happened to its width, so the assertion can name the
 * real symptom.
 */
function fills(container: HTMLElement): {left: HTMLElement; right: HTMLElement} {
    const left = container.querySelector<HTMLElement>('div.absolute.rounded-l-full');
    const right = container.querySelector<HTMLElement>('div.absolute.rounded-r-full');
    if (!left || !right) throw new Error(`Fill elements not found (left: ${!!left}, right: ${!!right}).`);
    return {left, right};
}

function track(container: HTMLElement): HTMLElement {
    const node = container.querySelector<HTMLElement>('div.flex.relative, div.relative.flex');
    if (!node) throw new Error('Track element not found.');
    return node;
}

describe('KpiDivergingFlowBar', () => {
    describe('the dashboard rendering, which the promotion must not disturb', () => {
        it('renders the historical stacked geometry from a flow pair alone', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Net flow', value: '+120', depositPct: 60, withdrawPct: 25}});

            const {left, right} = fills(container);
            expect(right.style.width).toBe('60%');
            expect(left.style.width).toBe('25%');

            // The colours and the height are the visible identity of this bar. The colours are the
            // gain and loss roles, which take their value from the theme: no `dark:` half to pin.
            expect(right.className).toContain('bg-lf-gain');
            expect(left.className).toContain('bg-lf-loss');
            expect(track(container).className).toContain('h-1.5');
        });

        it('stacks label above bar by default, with the value on the label row', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Net flow', value: '+120', depositPct: 10, withdrawPct: 0, testId: 'flow'}});

            const root = screen.getByTestId('flow');
            expect(root.className).toContain('flex-col');
            expect(root.className).not.toContain('grid');
            expect(root).toHaveTextContent('+120');
            expect(fills(container).right.style.width).toBe('10%');
        });
    });

    describe('signedPct — one signed magnitude instead of two', () => {
        it('fills the right side for a positive value', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Contribution', value: '+18%', signedPct: 18}});

            const {left, right} = fills(container);
            expect(right.style.width).toBe('18%');
            expect(left.style.width).toBe('0%');
        });

        it('fills the left side for a negative value', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Contribution', value: '-18%', signedPct: -18}});

            const {left, right} = fills(container);
            expect(left.style.width).toBe('18%');
            expect(right.style.width).toBe('0%');
        });

        it('lets an explicit flow pair win, rather than guessing from the other prop', async () => {
            await setupI18n();
            // A caller that supplies one flow AND a signed value gets the flow it
            // wrote and a zero opposite it — the bar renders what was asked for.
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Mixed', value: 'x', depositPct: 30, signedPct: -90}});

            const {left, right} = fills(container);
            expect(right.style.width).toBe('30%');
            expect(left.style.width).toBe('0%');
        });
    });

    describe('inputs that should not be able to break the geometry', () => {
        it('clamps above 100 and below 0', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Clamp', value: 'x', depositPct: 420, withdrawPct: -50}});

            const {left, right} = fills(container);
            expect(right.style.width).toBe('100%');
            expect(left.style.width).toBe('0%');
        });

        it('renders 0% for a non-finite percentage instead of dropping the declaration', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Broken', value: 'x', depositPct: Number.NaN, withdrawPct: 40}});

            const {left, right} = fills(container);
            // Without the guard this is '' — `width: NaN%` is rejected by the CSS
            // parser, the declaration never lands, and the fill keeps whatever
            // width it had, which reads as real data.
            expect(right.style.width).toBe('0%');
            expect(right.style.width).not.toBe('');
            expect(left.style.width).toBe('40%');
        });

        it('survives a non-finite signed value the same way', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Broken', value: 'x', signedPct: Number.NaN}});

            const {left, right} = fills(container);
            expect(right.style.width).toBe('0%');
            expect(left.style.width).toBe('0%');
        });
    });

    describe('the props the risk panels needed', () => {
        it('puts testId on the root element', async () => {
            await setupI18n();
            render(KpiDivergingFlowBar, {props: {label: 'Row', value: 'x', signedPct: 5, testId: 'risk-contribution-row-7'}});

            expect(screen.getByTestId('risk-contribution-row-7')).toBeInTheDocument();
        });

        it('lays label, bar and value on one grid row when layout is inline', async () => {
            await setupI18n();
            render(KpiDivergingFlowBar, {props: {label: 'Row', value: '-3.20%', signedPct: -12, layout: 'inline', testId: 'row'}});

            const root = screen.getByTestId('row');
            expect(root.className).toContain('grid');
            expect(root.style.gridTemplateColumns).not.toBe('');
            expect(root).toHaveTextContent('-3.20%');
        });

        it('can name the value element apart from the row, in both layouts', async () => {
            // The root carries the label too, so a caller asserting the exact
            // text of the number cannot use it: `toHaveText` would be comparing
            // against "Apple Inc.+60.0pp". Selecting the value alone is what
            // spares such a caller from rendering the number a second time
            // beside the bar — and two copies of one number is how the two
            // start disagreeing.
            //
            // The figure is round and invented: a measured gap integrates over
            // the window it came from, and a fixture copied from a measurement
            // gets read later as a reference value.
            await setupI18n();
            const inline = render(KpiDivergingFlowBar, {
                props: {label: 'Apple Inc.', value: '+60.0pp', signedPct: 60, layout: 'inline', testId: 'l2-row-1', valueTestId: 'l2-divergence-1'},
            });

            expect(screen.getByTestId('l2-divergence-1')).toHaveTextContent(/^\+60\.0pp$/);
            expect(screen.getByTestId('l2-row-1')).toHaveTextContent('Apple Inc.');
            inline.unmount();

            render(KpiDivergingFlowBar, {props: {label: 'Apple Inc.', value: '+60.0pp', signedPct: 60, valueTestId: 'stacked-value'}});
            expect(screen.getByTestId('stacked-value')).toHaveTextContent(/^\+60\.0pp$/);
        });

        it('leaves the value unlabelled when no valueTestId is given', async () => {
            // A caller that passes neither id gets none, and an attribute that
            // appears without being asked for is how a "no-op" prop stops being one.
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Net flow', value: '+120', depositPct: 10, withdrawPct: 0}});

            expect(container.querySelectorAll('[data-testid]')).toHaveLength(0);
        });

        it('honours overridden colours and height without touching the geometry', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {
                props: {label: 'Row', value: 'x', signedPct: 44, positiveColor: 'bg-blue-500', negativeColor: 'bg-red-500', barHeight: 'h-5'},
            });

            const {right} = fills(container);
            expect(right.className).toContain('bg-blue-500');
            // Replaced, not joined: the default gain role must be gone from the fill.
            expect(right.className).not.toContain('bg-lf-gain');
            expect(right.style.width).toBe('44%');
            expect(track(container).className).toContain('h-5');
        });
    });

    // F-7: the row of «Sono diversificato come credo?» is stacked in a narrow box and inline in a wide one. A container
    // query is a stylesheet's business and jsdom has none, so what is pinned here is what the markup must carry for it
    // to work — the one markup that serves both, the cells that carry the bar and the figure, the scrolling name.
    describe('layout="responsive" (F-7)', () => {
        it('is one markup with the name, the bar and the value in it, and publishes its layout', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Row', value: '+9.0pp', signedPct: 9, layout: 'responsive', testId: 'row', valueTestId: 'row-value'}});

            expect(screen.getByTestId('row').getAttribute('data-layout')).toBe('responsive');
            expect(screen.getByTestId('row-value')).toHaveTextContent('+9.0pp');
            expect(fills(container).right.style.width).toBe('9%');
            // The root is the query container: without it the width the row answers to is the page's, not its own.
            expect(screen.getByTestId('row').className).toContain('@container');
        });

        it('puts the bar on a line of its own in a narrow box and beside the name from the threshold up', async () => {
            await setupI18n();
            const {container} = render(KpiDivergingFlowBar, {props: {label: 'Row', value: 'x', signedPct: 9, layout: 'responsive'}});

            const barCell = track(container).parentElement as HTMLElement;
            expect(barCell.className).toContain('col-span-2');
            expect(barCell.className).toContain('row-start-2');
            expect(barCell.className).toContain('@[26rem]:row-start-1');
        });

        it('scrolls a long name instead of cutting it, when asked, and keeps the full name in the title', async () => {
            await setupI18n();
            const long = 'Amundi MSCI Semiconductors UCITS ETF Acc';
            const scrolling = render(KpiDivergingFlowBar, {props: {label: long, value: 'x', signedPct: 1, layout: 'responsive', scrollLabel: true}});

            const name = scrolling.getByTitle(long);
            expect(name.className).toContain('overflow-scroll-marquee');
            expect(name.className).not.toContain('truncate');
            scrolling.unmount();

            const cut = render(KpiDivergingFlowBar, {props: {label: long, value: 'x', signedPct: 1, layout: 'responsive'}});
            expect(cut.getByTitle(long).className).toContain('truncate');
        });
    });

    /**
     * ANIM (01/12/2026) — after a refresh the figure moves to its new value instead of jumping, as `KpiMetricBar`'s does.
     * `numericValue` with `formatValue` puts a `TweenedValue` where `value` was; without them `value` is drawn as before.
     * Mounted under the hydration context the page sets, so the first frame already holds the figure: a read right after
     * a change still sees the old one (no animation frame has run), and the new one arrives after the tween.
     */
    describe('numericValue — the figure moves to a new value instead of jumping (ANIM)', () => {
        const format = (v: number) => `${v.toFixed(2)} u`;
        const hydrated = () => new Map([[TWEEN_HYDRATION_CONTEXT, () => true]]);

        it.each(['stacked', 'inline', 'responsive'] as const)('%s: draws the formatted numericValue in place of value', async (layout) => {
            await setupI18n();
            render(KpiDivergingFlowBar, {props: {label: 'Net flow', value: 'not this', numericValue: 120, formatValue: format, signedPct: 10, layout, valueTestId: 'flow-value'}, context: hydrated()});

            expect(screen.getByTestId('flow-value')).toHaveTextContent(/^120\.00 u$/);
        });

        it('moves from the old figure to the new one when the value changes', async () => {
            await setupI18n();
            const props = (numericValue: number) => ({label: 'Net flow', value: 'not this', numericValue, formatValue: format, signedPct: 10, valueTestId: 'flow-value'});
            const {rerender} = render(KpiDivergingFlowBar, {props: props(100), context: hydrated()});
            expect(screen.getByTestId('flow-value'), 'precondition: the first figure is on screen at once').toHaveTextContent(/^100\.00 u$/);

            await rerender(props(300));

            expect(screen.getByTestId('flow-value'), 'the figure jumped to its new value: no animation').toHaveTextContent(/^100\.00 u$/);
            await waitFor(() => expect(screen.getByTestId('flow-value')).toHaveTextContent(/^300\.00 u$/), {timeout: 3000});
        });
    });
});
