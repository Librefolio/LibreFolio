// @vitest-environment jsdom
/**
 * CouponMonthBars — the bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37).
 *
 * Pinned:
 * - it draws (ECharts' `setOption` is called) and publishes the chosen month on its root (`data-selected`);
 * - the months on screen (`data-zoom`) follow the chart's measured width (`clientWidth` and `ResizeObserver` are stubbed:
 *   jsdom has neither size), and the user's zoom survives a resize and a redraw, until the opening window itself changes;
 * - a click on a month goes out through `onpick(key)`, a click on the chosen month through `onpick(null)`;
 * - privacy: the money axis and the tooltip are masked while it is on (no digit of an amount, the mask instead), and the
 *   chart is drawn again, with the digits, when it goes off.
 *
 * How it is tested: the real component; only `echarts` is replaced by a recorder (as `CouponCalendar.test.ts` does).
 *
 * THE CONTRACT THE TEST FIXES (the stub's docstring leaves it open):
 * - a click is delivered the way ECharts delivers a click on a bar: every `chart.on('click', …)` listener is called with
 *   `{componentType: 'series', dataIndex}`, `dataIndex` being the position of the month in the `bars` prop (the series data
 *   hold every bar, the window is a `dataZoom`);
 * - the money axis is the `yAxis` (an object, or the first of an array) with `axisLabel.formatter(value)` returning a string;
 * - the tooltip is `tooltip.formatter(params)` returning a string; `params` is `[{dataIndex, axisValue}]` for an axis
 *   trigger, as ECharts passes it.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

type Listener = (params: unknown) => void;

interface FakeChart {
    getOption: () => Record<string, unknown>;
    setOptionCalls: {option: Record<string, unknown>; opts: unknown}[];
    listeners: Map<string, Listener[]>;
    zrListeners: Map<string, Listener[]>;
}

const {charts, echartsModule} = vi.hoisted(() => {
    const charts: FakeChart[] = [];

    function createFakeChart(dom: HTMLElement) {
        let disposed = false;
        let merged: Record<string, unknown> = {};
        const chart = {
            setOptionCalls: [] as FakeChart['setOptionCalls'],
            listeners: new Map<string, Listener[]>(),
            zrListeners: new Map<string, Listener[]>(),
            setOption(option: Record<string, unknown>, opts?: unknown) {
                chart.setOptionCalls.push({option, opts});
                merged = {...merged, ...option};
            },
            getOption: () => merged,
            on(event: string, queryOrListener: unknown, listener?: unknown) {
                const handler = typeof queryOrListener === 'function' ? queryOrListener : listener;
                if (typeof handler !== 'function') throw new Error(`on('${event}') was called without a handler`);
                chart.listeners.set(event, [...(chart.listeners.get(event) ?? []), handler as Listener]);
                return chart;
            },
            off(event: string, listener?: Listener) {
                chart.listeners.set(event, listener ? (chart.listeners.get(event) ?? []).filter((entry) => entry !== listener) : []);
                return chart;
            },
            dispatchAction: () => {},
            getZr: () => ({
                on(event: string, handler: Listener) {
                    chart.zrListeners.set(event, [...(chart.zrListeners.get(event) ?? []), handler]);
                },
                off(event: string, handler?: Listener) {
                    chart.zrListeners.set(event, handler ? (chart.zrListeners.get(event) ?? []).filter((entry) => entry !== handler) : []);
                },
            }),
            resize: () => {},
            getDom: () => dom,
            getWidth: () => 900,
            getHeight: () => 200,
            isDisposed: () => disposed,
            dispose: () => {
                disposed = true;
                chart.listeners.clear();
                chart.zrListeners.clear();
            },
        };
        charts.push(chart);
        return chart;
    }

    return {charts, echartsModule: {init: (dom: HTMLElement) => createFakeChart(dom), graphic: {clipRectByRect: (rect: unknown) => rect}}};
});

vi.mock('echarts', () => echartsModule);

import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {setRoleReader} from '$lib/theme/roleColors';
import {invented} from './portfolioCoupons.fixture';
import {MONTH_SLOT_PX, monthBars, PLOT_MARGIN_PX, type MonthBar} from './couponMonthBars';
import CouponMonthBars from './CouponMonthBars.svelte';

const WAIT = {timeout: 2_000};

/** Invented, distinctive amounts: no other number on screen may contain their digits. */
const COLLECTED = '7345.65';
const EXPECTED = '8123.40';

function bars(): MonthBar[] {
    const calendar = invented();
    calendar.months = calendar.months!.map((entry) => (entry.year === 2026 && entry.month === 12 ? {...entry, collected: COLLECTED, expected: EXPECTED} : entry));
    return monthBars(calendar);
}

const DECEMBER = () => bars().findIndex((bar) => bar.key === '2026-12');

function mount(props: Record<string, unknown> = {}) {
    return render(CouponMonthBars, {bars: bars(), currency: 'EUR', reference: '2026-12-15', testId: 'bars', ...props});
}

const root = () => screen.getByTestId('bars');
const last = () => charts[0].setOptionCalls[charts[0].setOptionCalls.length - 1].option;

async function firstDraw(): Promise<FakeChart> {
    await waitFor(() => expect(charts[0]?.setOptionCalls.length ?? 0, 'the bars never called setOption').toBeGreaterThan(0), WAIT);
    return charts[0];
}

/** A click on a bar's month, as ECharts delivers it. */
function clickMonth(chart: FakeChart, dataIndex: number): void {
    for (const listener of [...(chart.listeners.get('click') ?? [])]) listener({componentType: 'series', dataIndex});
}

function axisFormatter(option: Record<string, unknown>): (value: number) => string {
    const axis = option.yAxis as {axisLabel?: {formatter?: (value: number) => string}} | {axisLabel?: {formatter?: (value: number) => string}}[];
    const first = Array.isArray(axis) ? axis[0] : axis;
    const formatter = first?.axisLabel?.formatter;
    if (typeof formatter !== 'function') throw new Error('the money axis has no axisLabel.formatter function');
    return formatter;
}

function tooltipText(option: Record<string, unknown>, dataIndex: number): string {
    const formatter = (option.tooltip as {formatter?: (params: unknown) => string} | undefined)?.formatter;
    if (typeof formatter !== 'function') throw new Error('the tooltip has no formatter function');
    return String(formatter([{dataIndex, axisValue: bars()[dataIndex].key}]));
}

const digitsOf = (text: string) => text.replace(/\D/g, '');

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    charts.length = 0;
    setRoleReader(null);
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
    setRoleReader(null);
});

describe('CouponMonthBars — drawing and choosing', () => {
    it('draws: ECharts is given an option', async () => {
        mount();
        const chart = await firstDraw();
        expect(chart.setOptionCalls.length).toBeGreaterThan(0);
    });

    it('publishes the chosen month on its root, and nothing when none is', async () => {
        const {rerender} = mount();
        await firstDraw();
        expect(root()).toHaveAttribute('data-selected', '');
        await rerender({bars: bars(), currency: 'EUR', reference: '2026-12-15', testId: 'bars', selected: '2026-12'});
        expect(root()).toHaveAttribute('data-selected', '2026-12');
    });

    it('a click on a month calls onpick with its key', async () => {
        const onpick = vi.fn();
        mount({onpick});
        const chart = await firstDraw();
        clickMonth(chart, DECEMBER());
        expect(onpick).toHaveBeenCalledTimes(1);
        expect(onpick).toHaveBeenCalledWith('2026-12');
    });

    it('a click on the chosen month calls onpick with null', async () => {
        const onpick = vi.fn();
        mount({onpick, selected: '2026-12'});
        const chart = await firstDraw();
        clickMonth(chart, DECEMBER());
        expect(onpick).toHaveBeenCalledWith(null);
    });

    it('a click on another month moves the choice to it', async () => {
        const onpick = vi.fn();
        mount({onpick, selected: '2026-12'});
        const chart = await firstDraw();
        clickMonth(
            chart,
            bars().findIndex((bar) => bar.key === '2027-02'),
        );
        expect(onpick).toHaveBeenCalledWith('2027-02');
    });
});

describe('CouponMonthBars — privacy', () => {
    it('masks the money axis and the tooltip while privacy is on', async () => {
        setPrivacyEnabled(true);
        mount();
        await firstDraw();
        const option = last();

        const label = axisFormatter(option)(Number(COLLECTED));
        expect(label).toContain(PRIVACY_PLACEHOLDER);
        expect(label, 'no digit, no k/M suffix: the scale would show').not.toMatch(/[0-9kM]/);

        const tip = tooltipText(option, DECEMBER());
        expect(tip).toContain(PRIVACY_PLACEHOLDER);
        expect(digitsOf(tip)).not.toContain('7345');
        expect(digitsOf(tip)).not.toContain('8123');
    });

    it('draws again with the digits when privacy goes off', async () => {
        setPrivacyEnabled(true);
        mount();
        const chart = await firstDraw();
        const drawn = chart.setOptionCalls.length;

        setPrivacyEnabled(false);

        await waitFor(() => expect(chart.setOptionCalls.length, 'privacy off did not redraw the bars').toBeGreaterThan(drawn), WAIT);
        const option = last();
        expect(axisFormatter(option)(Number(COLLECTED))).toMatch(/\d/);
        expect(digitsOf(tooltipText(option, DECEMBER()))).toContain('7345');
    });

    it('draws again with the mask when privacy goes on', async () => {
        mount();
        const chart = await firstDraw();
        const drawn = chart.setOptionCalls.length;

        setPrivacyEnabled(true);

        await waitFor(() => expect(chart.setOptionCalls.length, 'privacy on did not redraw the bars').toBeGreaterThan(drawn), WAIT);
        expect(tooltipText(last(), DECEMBER())).toContain(PRIVACY_PLACEHOLDER);
    });
});

describe('CouponMonthBars — the months on screen', () => {
    /** The chart's width, as jsdom would not measure it, and the observers to tell when it changes. */
    let width = 0;
    const observers = new Set<() => void>();
    const widthFor = (months: number) => PLOT_MARGIN_PX + months * MONTH_SLOT_PX;

    class FakeResizeObserver {
        private readonly notify: () => void;
        constructor(callback: ResizeObserverCallback) {
            this.notify = () => callback([], this as unknown as ResizeObserver);
        }
        observe() {
            observers.add(this.notify);
        }
        unobserve() {}
        disconnect() {
            observers.delete(this.notify);
        }
    }

    beforeEach(() => {
        vi.stubGlobal('ResizeObserver', FakeResizeObserver);
        vi.spyOn(Element.prototype, 'clientWidth', 'get').mockImplementation(() => width);
        vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockImplementation(() => 220);
    });

    afterEach(() => {
        observers.clear();
        vi.unstubAllGlobals();
        vi.restoreAllMocks();
    });

    function resize(next: number): void {
        width = next;
        for (const notify of [...observers]) notify();
    }

    type Zoom = {startValue: number; endValue: number};
    const zoomOf = (option: Record<string, unknown>) => (option.dataZoom as Zoom[])[0];

    it('opens on the months that fit its width, and follows the width', async () => {
        // Eight bars: 2026-01, -06, -11, -12, 2027-01, -02, -03, -06
        width = widthFor(6);
        mount();
        await firstDraw();
        // Not all eight fit: from last month before «a» (2026-11), filled back from the last bar when needed
        await waitFor(() => expect(root()).toHaveAttribute('data-zoom', '2026-11/2027-06'), WAIT);
        await waitFor(() => expect(zoomOf(last())).toMatchObject({startValue: 2, endValue: 7}), WAIT);

        resize(widthFor(3));
        await waitFor(() => expect(root()).toHaveAttribute('data-zoom', '2026-11/2027-01'), WAIT);
        await waitFor(() => expect(zoomOf(last())).toMatchObject({startValue: 2, endValue: 4}), WAIT);

        resize(widthFor(30));
        await waitFor(() => expect(root()).toHaveAttribute('data-zoom', '2026-01/2027-06'), WAIT);
    });

    it('keeps the user’s zoom through a resize and a redraw, until the opening window changes', async () => {
        width = widthFor(6);
        const {rerender} = mount();
        const chart = await firstDraw();
        await waitFor(() => expect(root()).toHaveAttribute('data-zoom', '2026-11/2027-06'), WAIT);

        // The user zooms: ECharts moves its own window, then says so
        Object.assign(zoomOf(chart.getOption()), {startValue: 1, endValue: 3});
        for (const listener of [...(chart.listeners.get('datazoom') ?? [])]) listener({});
        await waitFor(() => expect(root()).toHaveAttribute('data-zoom', '2026-06/2026-12'), WAIT);

        resize(widthFor(3));
        const drawn = chart.setOptionCalls.length;
        setPrivacyEnabled(true);
        await waitFor(() => expect(chart.setOptionCalls.length).toBeGreaterThan(drawn), WAIT);
        expect(root()).toHaveAttribute('data-zoom', '2026-06/2026-12');
        expect(zoomOf(last())).toMatchObject({startValue: 1, endValue: 3});

        // Another period: the zoom is the new opening window's, at the width of now
        await rerender({bars: bars(), currency: 'EUR', reference: '2026-12-15', testId: 'bars', open: {from: '2026-12', to: '2027-06'}});
        await waitFor(() => expect(root()).toHaveAttribute('data-zoom', '2026-11/2027-01'), WAIT);
    });
});
