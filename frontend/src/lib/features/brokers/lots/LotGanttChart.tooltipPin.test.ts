// @vitest-environment jsdom
/**
 * LotGanttChart — J-5: a click on a bar or a mark picks the lot, as before, and keeps its details box there.
 *
 * ## What it protects
 *
 * The bars and the marks are HTML buttons over the chart: ECharts never hears their clicks, and their own hover opens
 * and closes the box. So the pin the host gives every chart does not reach them by itself: the component hands the click
 * to it, holds its hover back while a box is pinned, and opens the box again on the same lot after each redraw (picking a
 * lot redraws the chart and its hit targets).
 *
 * A real ECharts (SVG renderer, a fixed size): the box, what a redraw does to it, and where the hit targets go are
 * ECharts' own. What is not asserted: pixels, and a browser's own events around a tap.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/components/charts/chartPixelRatio', () => ({chartInitOptions: () => ({renderer: 'svg', width: 1200, height: 400})}));
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get() {
                return vi.fn(async () => ({items: []}));
            },
        },
    ),
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import LotGanttChart from './LotGanttChart.svelte';

const brokers = [{id: 1, name: 'Broker One'}];

const lot = (id: number, day: string) => ({
    lot_id: id,
    asset_id: 9,
    direction: 'LONG',
    opening_broker_id: 1,
    opening_transaction_id: id,
    opening_date: day,
    original_quantity: '10',
    open_quantity: '10',
    states: ['OPEN'],
    original_cost: '100',
    open_value: '110',
    total_value: '110',
    total_pnl: '10',
    total_return: '0.1',
    opening_unit_price: '10',
});
const segment = (id: number, day: string) => ({fragment_id: `f${id}`, lot_id: id, direction: 'LONG', custody_type: 'BROKER', broker_id: 1, quantity: '10', unit_price: '10', start_date: day, end_date: null});

const LOTS = [lot(1, '2026-01-05'), lot(2, '2026-01-12')];
const SEGMENTS = [segment(1, '2026-01-05'), segment(2, '2026-01-12')];
/** How each lot's box names it. */
const FIRST = 'Lot 01/05/26';
const SECOND = 'Lot 01/12/26';

const RANGE = {min: '2026-01-02', max: '2026-01-31'};
const PROPS = {lots: LOTS, segments: SEGMENTS, events: [], brokers, currency: 'EUR', xAxisRange: RANGE, selectedLotIds: [] as number[]};

const settle = (ms = 80): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

/** What the box on screen says, wherever it hangs; `''` when none shows. */
function shown(): string {
    const boxes = [...document.querySelectorAll('div')].filter((element) => (element as unknown as {domBelongToZr?: boolean}).domBelongToZr && element.parentElement === document.body);
    const open = boxes.find((element) => element.style.display !== 'none' && element.style.visibility !== 'hidden' && element.style.opacity !== '0');
    return open?.textContent ?? '';
}

async function drawn(props: Partial<typeof PROPS> = {}) {
    const onSelectionChange = vi.fn();
    const view = render(LotGanttChart, {props: {...PROPS, ...props, onSelectionChange} as never});
    const first = await screen.findByTestId('lot-gantt-segment-1', {}, {timeout: 5_000});
    const second = screen.getByTestId('lot-gantt-segment-2');
    await settle(200);
    const chart = screen.getByTestId('lot-gantt-echart');
    const pinned = (): boolean => chart.dataset.tooltipPinned === 'true';
    return {view, first, second, pinned, onSelectionChange};
}

/** A mouse click on a hit target, as a browser delivers it: the hover, the press, then the click. */
async function click(target: HTMLElement, detail = 1): Promise<void> {
    await fireEvent.mouseEnter(target, {clientX: 100, clientY: 40});
    await fireEvent.mouseDown(target);
    await fireEvent.mouseUp(target);
    await fireEvent.click(target, {detail, clientX: 100, clientY: 40});
    await settle();
}

async function hover(target: HTMLElement): Promise<void> {
    await fireEvent.mouseEnter(target, {clientX: 300, clientY: 80});
    await fireEvent.mouseMove(target, {clientX: 300, clientY: 80});
    await settle();
}

beforeAll(async () => {
    await setupI18n();
});
afterEach(async () => {
    setPrivacyEnabled(false);
    cleanup();
    await settle();
    document.body.innerHTML = '';
});

describe('LotGanttChart — a click on a bar keeps its box (J-5)', () => {
    it('picks the lot as before, and pins its box', async () => {
        const {first, pinned, onSelectionChange} = await drawn();

        await click(first);

        expect(onSelectionChange).toHaveBeenCalledWith([1]);
        expect(pinned()).toBe(true);
        await waitFor(() => expect(shown()).toContain(FIRST));
    });

    it('neither moves nor closes it while the mouse goes over the bars and leaves, or focus moves off', async () => {
        const {first, second, pinned} = await drawn();
        await click(first);

        await hover(second);
        await fireEvent.mouseLeave(second);
        await fireEvent.mouseLeave(first);
        await fireEvent.blur(first);
        await settle(200);

        expect(pinned()).toBe(true);
        expect(shown()).toContain(FIRST);
    });

    it('moves it to another bar clicked, and lets go at a second click on the same one', async () => {
        const {first, second, pinned} = await drawn();
        await click(first);

        await click(second);
        expect(pinned()).toBe(true);
        await waitFor(() => expect(shown()).toContain(SECOND));

        // Past the toggle's debounce: a second click of its own.
        await settle(300);
        await click(second);

        expect(pinned()).toBe(false);
        await waitFor(() => expect(shown()).toBe(''));
    });

    it('leaves the second half of a double click to the double click', async () => {
        const {first, pinned, onSelectionChange} = await drawn();
        await click(first);

        await click(first, 2);

        expect(pinned()).toBe(true);
        expect(onSelectionChange).toHaveBeenCalledTimes(1);
    });
});

describe('LotGanttChart — the pinned box through redraws (J-5)', () => {
    it('stays on the lot clicked when picking it redraws the chart', async () => {
        const {view, first, second, pinned} = await drawn();
        await click(second);

        await view.rerender({selectedLotIds: [2]} as never);
        await settle(200);

        expect(pinned()).toBe(true);
        expect(shown()).toContain(SECOND);
        expect(first).toBeInTheDocument();
    });

    it('lets go when its lot leaves the data', async () => {
        const {view, second, pinned} = await drawn();
        await click(second);

        await view.rerender({lots: [LOTS[0]], segments: [SEGMENTS[0]]} as never);

        await waitFor(() => expect(pinned()).toBe(false));
        await waitFor(() => expect(shown()).not.toContain(SECOND));
    });

    it('lets go when the range changes', async () => {
        const {view, first, pinned} = await drawn();
        await click(first);

        await view.rerender({xAxisRange: {min: '2026-01-01', max: '2026-03-31'}} as never);

        await waitFor(() => expect(pinned()).toBe(false));
    });
});

describe('LotGanttChart — a mark, and letting go (J-5)', () => {
    it("keeps a mark's box the same way", async () => {
        const events = [{lot_id: 2, fragment_id: 'f2', date: '2026-01-20', kind: 'DIVIDEND', broker_id: 1}];
        const {first, pinned, onSelectionChange} = await drawn({events} as never);
        const mark = await screen.findByTestId('lot-gantt-marker-2');

        await click(mark);
        await hover(first);

        expect(onSelectionChange).toHaveBeenCalledWith([2]);
        expect(pinned()).toBe(true);
        // The mark's own box, by its day; not the bar's under the pointer since.
        expect(shown()).toContain('Jan 20, 2026');
        expect(shown()).not.toContain(FIRST);
    });

    it('does not open the box again, at the next redraw, after a press outside closed it', async () => {
        const {view, first, pinned} = await drawn();
        const outside = document.body.appendChild(document.createElement('button'));
        await click(first);

        await fireEvent.mouseDown(outside);
        await settle(200);
        await view.rerender({selectedLotIds: [1]} as never);
        await settle(200);

        expect(pinned()).toBe(false);
        expect(shown()).toBe('');
    });

    it('does not open the box again, at the next redraw, after a drag on the drawing let go of it', async () => {
        const {view, first, pinned} = await drawn();
        await click(first);

        const drawing = screen.getByTestId('lot-gantt-echart').firstElementChild!;
        await fireEvent.mouseDown(drawing, {clientX: 1100, clientY: 380});
        await fireEvent.mouseMove(drawing, {clientX: 900, clientY: 380});
        await fireEvent.mouseUp(drawing, {clientX: 900, clientY: 380});
        await settle(300);
        await view.rerender({selectedLotIds: [1]} as never);
        await settle(200);

        expect(pinned()).toBe(false);
        expect(shown()).toBe('');
    });

    it('writes the kept box again when the chart is redrawn: privacy turned on masks it, on the same lot', async () => {
        const {second, pinned} = await drawn();
        await click(second);
        expect(shown()).not.toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(true);

        await waitFor(() => expect(shown()).toContain(PRIVACY_PLACEHOLDER));
        expect(pinned()).toBe(true);
        expect(shown()).toContain(SECOND);
    });
});
