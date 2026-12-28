// @vitest-environment jsdom
/**
 * CouponMonthBars — the bars «per mese» of the holder's coupon calendar (plan PF, PF-C6, PF-D37).
 *
 * Pinned:
 * - it draws (ECharts' `setOption` is called) and publishes the chosen month on its root (`data-selected`);
 * - the months on screen (`data-zoom`) follow the chart's measured width (`clientWidth` and `ResizeObserver` are stubbed:
 *   jsdom has neither size), and the user's zoom survives a resize and a redraw, until the opening window itself changes;
 * - a click on a month goes out through `onpick(key)`, a click on the chosen month through `onpick(null)`;
 * - a month is drawn by the series `months` (GR-7b): its pieces stand where `monthStack` puts them, each kind drawn its own
 *   way, with «!» and «?» and, where there is room, the month's total as the route gives it;
 * - the bars ask for the list of currencies, and are drawn again when it arrives after them: the total is written on the
 *   canvas, so its symbol would stay the code for good;
 * - the tooltip writes a row only when it has something to say, and the total in it is the route's;
 * - privacy: the money axis and the tooltip are masked while it is on (no digit of an amount, the mask instead), no text drawn
 *   on any month has a digit, and the chart is drawn again, with the digits, when it goes off.
 *
 * How it is tested: the real component; only `echarts` is replaced by a recorder (as `CouponCalendar.test.ts` does).
 *
 * THE CONTRACT THE TEST FIXES (the stub's docstring leaves it open):
 * - a click is delivered the way ECharts delivers a click on a bar: every `chart.on('click', …)` listener is called with
 *   `{componentType: 'series', dataIndex}`, `dataIndex` being the position of the month in the `bars` prop (the series data
 *   hold every bar, the window is a `dataZoom`);
 * - the money axis is the `yAxis` (an object, or the first of an array) with `axisLabel.formatter(value)` returning a string;
 * - the tooltip is `tooltip.formatter(params)` returning a string; `params` is `[{dataIndex, axisValue}]` for an axis
 *   trigger, as ECharts passes it;
 * - `renderItem` of the series `months` is called as ECharts calls it, over a plain linear scale, with `dataIndex`, `coordSys`,
 *   `api.coord` and `api.size` only: anything else it reads fails here.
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
import {spyOnApi} from '$test/spyOnApi';
import {get} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {_} from '$lib/i18n';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
import {mixOklab} from '$lib/theme/chartShades';
import {chartRoles, setRoleReader} from '$lib/theme/roleColors';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {invented} from './portfolioCoupons.fixture';
import {axisTop, MONTH_SLOT_PX, monthBars, monthStack, monthTotalText, PLOT_MARGIN_PX, type MonthBar} from './couponMonthBars';
import CouponMonthBars from './CouponMonthBars.svelte';

const WAIT = {timeout: 2_000};

/** Invented, distinctive amounts: no other number on screen may contain their digits. */
const COLLECTED = '7345.65';
const EXPECTED = '8123.40';
const TOTAL = '15469.05';

type Month = NonNullable<ReturnType<typeof invented>['months']>[number];

/** The section's bars, one month changed. */
function barsWith(year: number, month: number, patch: Partial<Month>): MonthBar[] {
    const calendar = invented();
    calendar.months = calendar.months!.map((entry) => (entry.year === year && entry.month === month ? {...entry, ...patch} : entry));
    return monthBars(calendar);
}

const bars = (): MonthBar[] => barsWith(2026, 12, {collected: COLLECTED, expected: EXPECTED, total: TOTAL});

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

const CURRENCIES = 'list_currencies_api_v1_utilities_currencies_get';

beforeEach(async () => {
    // The currency list is module state and has no reset: asking for it in another language drops what a test loaded. Every
    // test starts with an empty list already there, so the bars have nothing to ask and no late answer to draw again for.
    spyOnApi(zodiosApi, CURRENCIES).mockResolvedValue({items: []});
    await ensureCurrenciesLoaded('none');
    await ensureCurrenciesLoaded('en');

    charts.length = 0;
    setRoleReader(null);
    // jsdom has no 2D context: this one measures a text at 6 px a character and draws nothing
    const drawing: Record<string | symbol, unknown> = {measureText: (text: string) => ({width: text.length * 6})};
    const context = new Proxy(drawing, {get: (target, key) => (key in target ? target[key] : () => undefined)});
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(context as never);
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
    setRoleReader(null);
    vi.restoreAllMocks();
});

// ─── a month as `renderItem` draws it ───────────────────────────────────────────────────────────────────────────────

interface Drawn {
    type: string;
    shape?: {x: number; y: number; width: number; height: number};
    style?: {text?: string; fill?: unknown; stroke?: unknown; lineDash?: unknown};
    children?: Drawn[];
}

interface MonthsSeries {
    id: string;
    type: string;
    silent?: boolean;
    data: unknown[];
    renderItem: (params: unknown, api: unknown) => Drawn;
}

const seriesOf = (option: Record<string, unknown>) => option.series as MonthsSeries[];

function monthsSeries(option: Record<string, unknown>): MonthsSeries {
    const series = seriesOf(option).find((entry) => entry.id === 'months');
    if (typeof series?.renderItem !== 'function') throw new Error('the chart has no series «months» with a renderItem');
    return series;
}

const PLOT = {x: 40, y: 12, height: 180};
/** Room for any total, whatever it is measured with. */
const ROOMY = 150;

/** Month `index` drawn over a linear scale, `slot` px a month: its elements, flat, and the heights of that scale. */
function drawMonth(option: Record<string, unknown>, given: readonly MonthBar[], index: number, slot = ROOMY) {
    const series = monthsSeries(option);
    const declared = (option.yAxis as {max?: unknown}).max;
    const top = typeof declared === 'number' ? declared : axisTop(given, PLOT.height, true);
    const heightOf = (amount: number) => (amount / top) * PLOT.height;
    const group = series.renderItem(
        {dataIndex: index, coordSys: {type: 'cartesian2d', x: PLOT.x, y: PLOT.y, width: slot * given.length, height: PLOT.height}},
        {coord: ([month, value]: [number, number]) => [PLOT.x + (month + 0.5) * slot, PLOT.y + PLOT.height - heightOf(value)], size: ([months, value]: [number, number]) => [months * slot, heightOf(value)]},
    );
    expect(group.type).toBe('group');
    const flat = (element: Drawn): Drawn[] => [element, ...(element.children ?? []).flatMap(flat)];
    const elements = (group.children ?? []).flatMap(flat);
    return {
        texts: elements.filter((element) => element.type === 'text').map((element) => String(element.style?.text ?? '')),
        rects: elements.filter((element) => element.type === 'rect' && (element.shape?.height ?? 0) > 0),
        heightOf,
    };
}

/** Every text drawn on every month. */
const allTexts = (option: Record<string, unknown>, given: readonly MonthBar[]) => given.flatMap((_bar, index) => drawMonth(option, given, index).texts);

/** November 2026 with a piece of every kind. Its total is not the sum of the parts: only the route's can be written. */
const MIXED = {collected: '300.00', not_recorded: '200.00', expected: '100.00', unknown: 1, not_recorded_unknown: 2, total: '640.00'};
const mixedBars = () => barsWith(2026, 11, MIXED);
const indexOf = (given: readonly MonthBar[], key: string) => given.findIndex((bar) => bar.key === key);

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

describe('CouponMonthBars — a month in pieces', () => {
    it('has two series: the click target and the months, one datum a bar', async () => {
        mount();
        await firstDraw();
        const series = seriesOf(last());
        expect(series.map((entry) => entry.id)).toEqual(['hit', 'months']);
        expect(series[0].silent, 'the whole column is the target').not.toBe(true);
        expect(series[1]).toMatchObject({type: 'custom', silent: true});
        for (const entry of series) expect(entry.data, entry.id).toHaveLength(bars().length);
    });

    it('draws the pieces of a mixed month where `monthStack` puts them, each kind its own way', async () => {
        const given = mixedBars();
        const november = indexOf(given, '2026-11');
        mount({bars: given});
        await firstDraw();
        const {rects, texts, heightOf} = drawMonth(last(), given, november);
        const width = Math.max(...rects.map((rect) => rect.shape!.width));
        const {pieces} = monthStack(given[november], heightOf, width);
        expect(
            pieces.map((piece) => piece.kind),
            'precondition: every kind is in it',
        ).toEqual(['collected', 'notRecorded', 'expected', 'unknown']);

        const looks = pieces.map((piece) => {
            // 2 px of tolerance: a piece with a border is drawn half a border inside
            const bottom = PLOT.y + PLOT.height - piece.bottom;
            const drawn = rects.filter(({shape}) => Math.abs(shape!.y + shape!.height - bottom) <= 2 && Math.abs(shape!.height - piece.height) <= 2);
            expect(drawn.length, `${piece.kind}: a rectangle ${piece.height} px high, ${piece.bottom} px above the axis`).toBeGreaterThan(0);
            return drawn.map(({style}) => [typeof style?.fill === 'string' ? style.fill : style?.fill ? 'hatch' : 'none', style?.stroke ?? 'none', style?.lineDash ? 'dashed' : 'solid'].join('|')).join(' + ');
        });
        expect(new Set(looks).size, looks.join('\n')).toBe(pieces.length);

        // In its own month: 150 px a slot
        const [from, to] = [PLOT.x + november * ROOMY, PLOT.x + (november + 1) * ROOMY];
        for (const {shape} of rects) {
            expect(shape!.x).toBeGreaterThanOrEqual(from);
            expect(shape!.x + shape!.width).toBeLessThanOrEqual(to);
        }
        expect(texts.filter((text) => text === '!' || text === '?').sort()).toEqual(['!', '?']);
    });

    it('writes the month’s total as the route gives it', async () => {
        const given = mixedBars();
        mount({bars: given});
        await firstDraw();
        const total = monthTotalText(given[indexOf(given, '2026-11')], 'EUR')!;
        expect(digitsOf(total), 'precondition: the route’s 640, not the 600 of its parts').toBe('640');
        expect(drawMonth(last(), given, indexOf(given, '2026-11')).texts).toContain(total);
    });

    it('draws nothing on an empty month, and only the «?» on one with a coupon to be fixed', async () => {
        const given = bars();
        mount();
        await firstDraw();
        expect(drawMonth(last(), given, indexOf(given, '2027-01'))).toMatchObject({rects: [], texts: []});
        const march = drawMonth(last(), given, indexOf(given, '2027-03'));
        expect(march.rects.length).toBeGreaterThan(0);
        expect(march.texts).toEqual(['?']);
    });
});

describe('GR-D31 — an expected amount is tinted 28 %', () => {
    it.each([{theme: 'light'}, {theme: 'dark'}])('of the coupons’ colour, the rest the card, $theme theme', async ({theme}) => {
        const dark = theme === 'dark';
        document.documentElement.classList.toggle('dark', dark);
        try {
            const given = bars();
            mount();
            await firstDraw();
            const roles = chartRoles(dark);
            // February 2027: 30 expected, nothing else
            const {rects} = drawMonth(last(), given, indexOf(given, '2027-02'));
            expect(rects.map(({style}) => style?.fill)).toEqual([mixOklab(roles.color('--lf-surface-card'), roles.color('--lf-cat-stock'), 0.28)]);
        } finally {
            document.documentElement.classList.remove('dark');
        }
    });
});

describe('CouponMonthBars — the currency list', () => {
    let request: ReturnType<typeof spyOnApi>;
    let answer: (list: {items: unknown[]}) => void;
    const EURO = {code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []};

    beforeEach(async () => {
        // No list yet in the language of the page, and a server that answers when the test says so
        await ensureCurrenciesLoaded('none');
        request = spyOnApi(zodiosApi, CURRENCIES);
        request.mockClear();
        request.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    });

    // A request left open would be handed to the next test, which would wait for it for ever
    afterEach(() => answer({items: []}));

    it('asks for the list when the bars are mounted, once', async () => {
        const {rerender} = mount();
        await firstDraw();
        await waitFor(() => expect(request).toHaveBeenCalledTimes(1), WAIT);

        answer({items: [EURO]});
        await ensureCurrenciesLoaded('en');
        await rerender({bars: mixedBars(), currency: 'EUR', reference: '2026-12-15', testId: 'bars'});
        expect(request, 'the list is there: nothing more to ask').toHaveBeenCalledTimes(1);
    });

    it('draws again when the list arrives after the first draw: the total takes the symbol, the code goes', async () => {
        const given = mixedBars();
        const totals = () => allTexts(last(), given).filter((text) => /\d/.test(text));
        mount({bars: given});
        const chart = await firstDraw();
        expect(totals().join(' '), 'precondition: no list, only the code').toMatch(/640 EUR/);
        const drawn = chart.setOptionCalls.length;

        // Whoever asked for it (the bars, or another part of the page): the request is one, and here it is answered
        const arrived = ensureCurrenciesLoaded('en');
        answer({items: [EURO]});
        await arrived;

        await waitFor(() => expect(chart.setOptionCalls.length, 'the list arrived and the bars were not drawn again').toBeGreaterThan(drawn), WAIT);
        await waitFor(() => expect(totals().join(' ')).toMatch(/640 €/), WAIT);
        expect(totals().filter((text) => text.includes('EUR'))).toEqual([]);
    });
});

describe('CouponMonthBars — the tooltip', () => {
    type Row = 'collected' | 'notRecorded' | 'notRecordedUnknown' | 'expected' | 'toBeFixed' | 'total';
    const ROWS: Row[] = ['collected', 'notRecorded', 'notRecordedUnknown', 'expected', 'toBeFixed', 'total'];

    /** A message of the calendar in the language of the test; a key the catalogue lacks is a failure, not a text. */
    function message(key: string, values?: Record<string, string>): string {
        const text = get(_)(`couponCalendar.mine.tip.${key}`, values ? {values} : undefined);
        expect(text, 'not in the catalogue').not.toContain('couponCalendar.');
        return text;
    }
    const rowText = (row: Row, value: string) => message('row', {label: message(row), value});
    /** What a row says before its value: one row's name begins another's, the name alone would not tell them apart. */
    const lead = (row: Row) => rowText(row, '§').split('§')[0];
    const money = (amount: number) => formatCurrencyAmountPlain(amount, 'EUR', {sensitivity: 'personal'});

    /** The tooltip of a month as it is read: its text. */
    async function tipOf(given: MonthBar[], key: string): Promise<string> {
        mount({bars: given});
        await firstDraw();
        const box = document.createElement('div');
        box.innerHTML = tooltipText(last(), indexOf(given, key));
        return box.textContent ?? '';
    }
    const rowsIn = (text: string) => ROWS.filter((row) => text.includes(lead(row)));

    it('says every figure of a mixed month, in the order of the bar, the total as the route gives it', async () => {
        const text = await tipOf(mixedBars(), '2026-11');
        const rows = [rowText('collected', money(300)), rowText('notRecorded', money(200)), rowText('notRecordedUnknown', '2'), rowText('expected', money(100)), rowText('toBeFixed', '1'), rowText('total', money(640))];
        for (const row of rows) expect(text).toContain(row);
        const places = rows.map((row) => text.indexOf(row));
        expect(places).toEqual([...places].sort((a, b) => a - b));
    });

    it('leaves out the rows that have nothing to say', async () => {
        // February 2027: 30 expected, nothing else
        const text = await tipOf(bars(), '2027-02');
        expect(rowsIn(text)).toEqual(['collected', 'expected', 'total']);
        expect(text).toContain(rowText('total', money(30)));
    });

    it('writes no total on a month with no amount', async () => {
        expect(rowsIn(await tipOf(bars(), '2027-03'))).toEqual(['collected', 'expected', 'toBeFixed']);
    });

    it('tells the other currencies in two parts, in three when some of it is not recorded', async () => {
        const two = await tipOf(bars(), '2026-12');
        expect(two).toContain(message('otherCurrencies', {collected: money(0), expected: money(14.5)}));
        cleanup();
        charts.length = 0;

        const three = await tipOf(barsWith(2026, 11, {other_currencies_not_recorded: '12.25'}), '2026-11');
        expect(three).toContain(message('otherCurrenciesNotRecorded', {collected: money(14.5), notRecorded: money(12.25), expected: money(0)}));
        expect(three, 'said once').not.toContain(message('otherCurrencies', {collected: money(14.5), expected: money(0)}));
    });
});

describe('CouponMonthBars — privacy', () => {
    it('draws no digit on any month while privacy is on, the symbols stay, and the totals come back when it goes off', async () => {
        const given = mixedBars();
        mount({bars: given});
        const chart = await firstDraw();
        expect(allTexts(last(), given).join(' '), 'precondition: the totals are drawn').toMatch(/640/);

        for (const on of [true, false]) {
            const drawn = chart.setOptionCalls.length;
            setPrivacyEnabled(on);
            await waitFor(() => expect(chart.setOptionCalls.length, `privacy ${on ? 'on' : 'off'} did not redraw the bars`).toBeGreaterThan(drawn), WAIT);
            const texts = allTexts(last(), given);
            if (on) expect(texts.filter((text) => /\d/.test(text))).toEqual([]);
            else expect(texts.join(' ')).toMatch(/640/);
            expect(texts).toEqual(expect.arrayContaining(['!', '?']));
        }
    });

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
        expect(digitsOf(tip), 'nor the total').not.toContain('15469');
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
        expect(digitsOf(tooltipText(option, DECEMBER()))).toContain('15469');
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

describe('GR-D30 — the totals, from the tallest column down', () => {
    /** Months in a row on screen, `MONTH_SLOT_PX` each. */
    const SHOWN = 6;
    const HEIGHT = 220;

    beforeEach(() => {
        // The plot the component measures is the one the months are drawn in below: six months, 180 px high
        vi.spyOn(Element.prototype, 'clientWidth', 'get').mockImplementation(() => PLOT_MARGIN_PX + SHOWN * MONTH_SLOT_PX);
        vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockImplementation(() => HEIGHT);
    });

    /** Months from January 2026 on, each with this much collected. */
    const collected = (...amounts: number[]): MonthBar[] => {
        const [blank] = barsWith(2026, 1, {});
        return amounts.map((amount, index) => ({...blank, key: `${2026 + Math.floor(index / 12)}-${String((index % 12) + 1).padStart(2, '0')}`, year: 2026 + Math.floor(index / 12), month: (index % 12) + 1, collected: amount, total: amount}));
    };
    const openOn = (given: MonthBar[], first = 0) => ({from: given[first].key, to: given[Math.min(first + SHOWN, given.length) - 1].key});

    /** The months from `first` to `last` drawn side by side, as ECharts draws the ones on screen: the texts and the columns of each. */
    function drawScreen(option: Record<string, unknown>, first: number, last: number) {
        const series = monthsSeries(option);
        const top = (option.yAxis as {max: number}).max;
        const heightOf = (amount: number) => (amount / top) * PLOT.height;
        const width = MONTH_SLOT_PX * (last - first + 1);
        const months = new Map<number, {texts: {text: string; x: number; y: number}[]; rects: Drawn[]}>();
        for (let index = first; index <= last; index += 1) {
            const group = series.renderItem(
                {dataIndex: index, coordSys: {type: 'cartesian2d', x: PLOT.x, y: PLOT.y, width, height: PLOT.height}},
                {coord: ([month, value]: [number, number]) => [PLOT.x + (month - first + 0.5) * MONTH_SLOT_PX, PLOT.y + PLOT.height - heightOf(value)], size: ([count, value]: [number, number]) => [count * MONTH_SLOT_PX, heightOf(value)]},
            );
            const elements = group.children ?? [];
            months.set(index, {
                texts: elements.filter(({type}) => type === 'text').map(({style}) => ({text: String(style?.text), x: (style as {x: number}).x, y: (style as {y: number}).y})),
                rects: elements.filter(({type}) => type === 'rect'),
            });
        }
        return months;
    }
    /** The months whose total is written. */
    const written = (months: ReturnType<typeof drawScreen>) => [...months].filter(([, {texts}]) => texts.some(({text}) => /\d/.test(text))).map(([index]) => index);

    async function screenOf(given: MonthBar[]) {
        mount({bars: given, open: openOn(given), reference: '2026-02-15'});
        const chart = await firstDraw();
        await waitFor(() => expect(root()).toHaveAttribute('data-zoom', `${given[0].key}/${given[Math.min(SHOWN, given.length) - 1].key}`), WAIT);
        return {chart, months: () => drawScreen(last(), 0, Math.min(SHOWN, given.length) - 1)};
    }

    it('writes the total of the tallest month, also when it is wider than its month', async () => {
        const given = collected(20, 30, 900, 40, 30, 20);
        const {months} = await screenOf(given);
        expect(monthTotalText(given[2], 'EUR')!.length * 6, 'precondition: wider than a month').toBeGreaterThan(MONTH_SLOT_PX);
        expect(written(months())).toContain(2);
        expect(
            months()
                .get(2)!
                .texts.map(({text}) => text),
        ).toContain(monthTotalText(given[2], 'EUR'));
    });

    it('writes no total on a column, nor on another total', async () => {
        const given = collected(40, 700, 650, 60, 500, 80);
        const {months} = await screenOf(given);
        const drawn = months();
        const columns = [...drawn.values()].flatMap(({rects}) => rects.map(({shape}) => shape!));
        const totals = [...drawn.values()].flatMap(({texts}) => texts.filter(({text}) => /\d/.test(text))).map(({text, x, y}) => ({left: x - text.length * 3, right: x + text.length * 3, top: y - 7, bottom: y + 7}));
        expect(written(drawn), 'barrier: some are written').toEqual([1, 4]);
        totals.forEach((total, index) => {
            const over = columns.filter((column) => column.x < total.right && column.x + column.width > total.left && column.y < total.bottom - 3 && column.y + column.height > total.top);
            expect(over, `total ${index} on a column`).toEqual([]);
            const touching = totals.filter((other, at) => at !== index && other.left < total.right && other.right > total.left && other.top < total.bottom && other.bottom > total.top);
            expect(touching, `total ${index} on another`).toEqual([]);
        });
    });

    it('a total cut by the edge is not written, and nobody takes its place', async () => {
        // Six equal months: one yes and one no from the first, and the first is too close to the edge
        const given = collected(50, 50, 50, 50, 50, 50);
        const {months} = await screenOf(given);
        expect(monthTotalText(given[0], 'EUR')!.length * 6, 'precondition: half of it is wider than half a month').toBeGreaterThan(MONTH_SLOT_PX);
        expect(written(months())).toEqual([2, 4]);
    });

    it('chooses over every month, not only the ones on screen: moving the window changes no choice', async () => {
        const given = collected(...Array.from({length: 12}, () => 50));
        const {chart, months} = await screenOf(given);
        expect(written(months())).toEqual([2, 4]);

        // Three months further: the first on screen is one that has no total
        Object.assign((chart.getOption().dataZoom as object[])[0], {startValue: 3, endValue: 8});
        for (const listener of [...(chart.listeners.get('datazoom') ?? [])]) listener({});
        await waitFor(() => expect((last().dataZoom as {startValue: number}[])[0].startValue).toBe(3), WAIT);
        expect(written(drawScreen(last(), 3, 8))).toEqual([4, 6]);
    });
});
