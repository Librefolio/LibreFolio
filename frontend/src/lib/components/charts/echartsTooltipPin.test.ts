// @vitest-environment jsdom
/**
 * echartsTooltipPin — J-5: a click or a tap keeps the chart's details box where it is.
 *
 * ## What it protects
 *
 * Without the pin the box follows the mouse and leaves with it, and on a phone it flashes under the finger. These cases
 * run the mechanism on a **real** ECharts (SVG renderer), because everything it leans on is ECharts' behaviour: which
 * events move or hide the box, what a redraw does to it, how a box opened by the app differs from one opened by the
 * mouse, and where the box element is when it hangs from the page. A fake chart would only repeat our assumptions, and
 * an upgrade that changes any of them must fail here.
 *
 * ## What is not asserted
 *
 * Pixels and the outline's colour (`echartsTooltipPin.css`: jsdom applies no stylesheet). Real fingers: a touch is
 * simulated, and the developer tries it on a phone.
 */
import {afterEach, describe, expect, it} from 'vitest';
import {attachTooltipPin, isTooltipPinned, type TooltipPin, type TooltipPinOptions} from './echartsTooltipPin';
import {DAY_X, dayOption, pinChart, settle, type PinChart} from './__tests__/tooltipPinChart';

const live: Array<{view: PinChart; pin: TooltipPin}> = [];

function mount(option: Record<string, unknown> = dayOption(), options: TooltipPinOptions = {}): PinChart & {pin: TooltipPin} {
    const view = pinChart();
    const pin = attachTooltipPin(view.chart, view.element, options);
    view.chart.setOption(option);
    live.push({view, pin});
    return {...view, pin};
}

afterEach(() => {
    for (const {view, pin} of live.splice(0)) {
        pin.dispose();
        view.chart.dispose();
    }
    document.body.innerHTML = '';
});

/** A touch event as far as the pin reads it: its type and how many fingers. */
function touch(root: HTMLElement, type: string, fingers = 1): void {
    const event = new Event(type, {bubbles: true, cancelable: true});
    Object.defineProperty(event, 'touches', {value: Array.from({length: fingers}, () => ({clientX: DAY_X.d, clientY: 150}))});
    Object.defineProperty(event, 'targetTouches', {value: []});
    Object.defineProperty(event, 'changedTouches', {value: []});
    root.dispatchEvent(event);
}

/** Whether an event fired on zrender's root still arrives there, or is stopped on the way down. */
function arrives(view: PinChart, type: string, fire: () => void): boolean {
    let seen = false;
    const listener = (): void => {
        seen = true;
    };
    view.root.addEventListener(type, listener);
    fire();
    view.root.removeEventListener(type, listener);
    return seen;
}

describe('J-5 — the wheel', () => {
    const wheel = (view: PinChart, x: number): void => {
        view.root.dispatchEvent(new WheelEvent('wheel', {clientX: x, clientY: 150, deltaY: 100, bubbles: true, cancelable: true}));
    };

    it('on a chart without zoom keeps the pinned box: the page scrolls, ECharts never hears it', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        const reached = arrives(view, 'wheel', () => wheel(view, DAY_X.d));
        await settle();

        expect(reached).toBe(false);
        expect(isTooltipPinned(view.element)).toBe(true);
        expect(view.shown()).toBe('b2');
    });

    it('on a chart whose wheel zooms frees the box and lets the wheel through', async () => {
        const view = mount(dayOption({dataZoom: [{type: 'inside', zoomOnMouseWheel: true}]}));
        await view.click(DAY_X.b);

        const reached = arrives(view, 'wheel', () => wheel(view, DAY_X.d));

        expect(reached).toBe(true);
        expect(view.pin.pinned).toBe(false);
    });

    it('on a chart that roams with the wheel frees the box too', async () => {
        const view = mount({animation: false, tooltip: {trigger: 'item', formatter: '{b}'}, series: [{type: 'treemap', roam: true, left: 0, top: 0, width: '100%', height: '100%', breadcrumb: {show: false}, data: [{name: 'one', value: 1}]}]});
        await view.click(200);
        expect(view.pin.pinned).toBe(true);

        const reached = arrives(view, 'wheel', () => wheel(view, 200));

        expect(reached).toBe(true);
        expect(view.pin.pinned).toBe(false);
    });
});

describe('J-5 — a click keeps the box', () => {
    it('follows the mouse until a click, then stays on that day when the mouse moves on or leaves', async () => {
        const view = mount();
        await view.move(DAY_X.a);
        expect(view.shown()).toBe('a1');
        await view.move(DAY_X.c);
        expect(view.shown()).toBe('c3');

        await view.click(DAY_X.b);
        await view.move(DAY_X.d);
        view.mouse('mouseout', 900, 900);
        await settle(200);

        expect(view.shown()).toBe('b2');
        expect(view.element.dataset.tooltipPinned).toBe('true');
        expect(view.box()?.hasAttribute('data-lf-pinned')).toBe(true);
    });

    it('lets go at a second click on the same point', async () => {
        const view = mount();
        await view.click(DAY_X.b);
        await view.click(DAY_X.b + 3);
        await settle(200);

        expect(view.pin.pinned).toBe(false);
        expect(view.shown()).toBe('');
        expect(view.element.dataset.tooltipPinned).toBeUndefined();
        expect(view.box()?.hasAttribute('data-lf-pinned')).toBe(false);
    });

    it('moves to another point clicked', async () => {
        const view = mount();
        await view.click(DAY_X.b);
        await view.click(DAY_X.d);
        await view.move(DAY_X.a);

        expect(view.shown()).toBe('d4');
        expect(view.pin.pinned).toBe(true);
    });

    it('with the other answer, a click on another point only lets go and the next one pins', async () => {
        const view = mount(dayOption(), {clickElsewhereMoves: false});
        await view.click(DAY_X.b);

        await view.click(DAY_X.d);
        await settle(200);
        expect(view.pin.pinned).toBe(false);
        expect(view.shown()).toBe('');

        await view.click(DAY_X.d);
        expect(view.pin.pinned).toBe(true);
        expect(view.shown()).toBe('d4');
    });

    it('lets go at a click on an empty spot of a chart whose box belongs to an item', async () => {
        const view = mount(dayOption({tooltip: {trigger: 'item', formatter: '{b}{c}'}}));
        await view.click(DAY_X.b, 280);
        expect(view.shown()).toBe('b2');

        await view.click(DAY_X.b, 10);
        await settle(200);

        expect(view.pin.pinned).toBe(false);
        expect(view.shown()).toBe('');
    });

    it('lets go at a drag, which makes no click: the box follows the mouse again', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        view.mouse('mousedown', DAY_X.b);
        await view.move(DAY_X.d);
        view.mouse('mouseup', DAY_X.d);
        await settle();

        expect(view.pin.pinned).toBe(false);
        await view.move(DAY_X.a);
        expect(view.shown()).toBe('a1');
    });
});

describe('J-5 — outside the chart', () => {
    it('lets go at a press outside, not at one on its own box', async () => {
        const outside = document.body.appendChild(document.createElement('button'));
        const view = mount();
        await view.click(DAY_X.b);

        view.box()!.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}));
        expect(view.pin.pinned).toBe(true);

        outside.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}));
        await settle(200);

        expect(view.pin.pinned).toBe(false);
        expect(view.shown()).toBe('');
    });

    it('takes the first Escape for itself, so a dialog around the chart stays open', async () => {
        let closes = 0;
        const dialog = document.body.appendChild(document.createElement('div'));
        dialog.addEventListener('keydown', () => closes++);
        const view = mount();
        const escape = (): void => {
            dialog.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
        };
        await view.click(DAY_X.b);

        escape();
        expect(view.pin.pinned).toBe(false);
        expect(closes).toBe(0);

        escape();
        expect(closes).toBe(1);
    });

    it('gives Escape back when the chart goes away', async () => {
        let closes = 0;
        document.body.addEventListener('keydown', () => closes++, {once: true});
        const view = mount();
        await view.click(DAY_X.b);

        view.pin.dispose();
        document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));

        expect(closes).toBe(1);
        expect(view.element.dataset.tooltipPinned).toBeUndefined();
    });

    it('lets go when the page scrolls under a box that hangs from the page, not under one inside the chart', async () => {
        const inside = mount();
        await inside.click(DAY_X.b);
        window.dispatchEvent(new Event('scroll'));
        expect(inside.pin.pinned).toBe(true);
        inside.pin.release();

        const hung = mount(dayOption({tooltip: {trigger: 'axis', appendTo: 'body', formatter: '{b}'}}));
        await hung.click(DAY_X.b);
        expect(hung.box()?.parentElement).toBe(document.body);
        expect(hung.box()?.hasAttribute('data-lf-pinned')).toBe(true);

        window.dispatchEvent(new Event('scroll'));
        expect(hung.pin.pinned).toBe(false);
    });
});

describe('J-5 — what the app does to a pinned box', () => {
    it('stays through new data, showing the new figure', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        view.chart.setOption(dayOption({}, [5, 6, 7, 8]));
        await settle();

        expect(view.pin.pinned).toBe(true);
        expect(view.shown()).toBe('b6');
    });

    it('stays when the same click redraws an item chart (a click that picks something)', async () => {
        const option = dayOption({tooltip: {trigger: 'item', formatter: '{b}{c}'}});
        const view = mount(option);
        view.chart.getZr().on('click', () => view.chart.setOption(dayOption({tooltip: {trigger: 'item', formatter: '{b}{c}'}}, [1, 9, 3, 4])));

        await view.click(DAY_X.b, 280);
        await settle(200);

        expect(view.pin.pinned).toBe(true);
        expect(view.shown()).toBe('b9');
    });

    it('lets go when the app opens the box somewhere else, and the app’s box stays', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        view.chart.dispatchAction({type: 'showTip', seriesIndex: 0, dataIndex: 3});
        await settle();

        expect(view.pin.pinned).toBe(false);
        expect(view.shown()).toBe('d4');
    });

    it('lets go when the app hides the box', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        view.chart.dispatchAction({type: 'hideTip'});
        await settle(200);

        expect(view.pin.pinned).toBe(false);
        expect(view.element.dataset.tooltipPinned).toBeUndefined();
    });

    it('lets go when the zoom moves, not when a redraw restores the same zoom', async () => {
        const view = mount(dayOption({dataZoom: [{type: 'inside', start: 0, end: 100}]}));
        await view.click(DAY_X.b);

        view.chart.dispatchAction({type: 'dataZoom', start: 0, end: 100});
        await settle();
        expect(view.pin.pinned).toBe(true);

        view.chart.dispatchAction({type: 'dataZoom', start: 0, end: 50});
        await settle();
        expect(view.pin.pinned).toBe(false);
    });

    it('lets go when a legend entry is switched', async () => {
        const view = mount(dayOption({legend: {data: ['one']}, series: [{type: 'bar', name: 'one', data: [1, 2, 3, 4]}]}));
        await view.click(DAY_X.b);

        view.chart.dispatchAction({type: 'legendToggleSelect', name: 'one'});
        await settle();

        expect(view.pin.pinned).toBe(false);
    });

    it('lets go when the chart changes size, not when it is only told to measure again', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        view.chart.resize();
        await settle();
        expect(view.pin.pinned).toBe(true);

        view.chart.resize({width: 500, height: 300});
        await settle();
        expect(view.pin.pinned).toBe(false);
    });
});

describe('J-5 — where a click must not pin', () => {
    it('does not pin while the chart says no, and lets go when it starts saying no', async () => {
        let measuring = true;
        const view = mount(dayOption(), {enabled: () => !measuring});

        await view.click(DAY_X.b);
        expect(view.pin.pinned).toBe(false);
        await view.move(DAY_X.d);
        expect(view.shown()).toBe('d4');

        measuring = false;
        await view.click(DAY_X.b);
        expect(view.pin.pinned).toBe(true);

        measuring = true;
        await view.move(DAY_X.c);
        expect(view.pin.pinned).toBe(false);
        expect(view.shown()).toBe('c3');
    });
});

describe('J-5 — hit targets the chart draws itself', () => {
    /** What a hit target does: opens the box of a day, as the chart's own hover would. */
    const day = (view: PinChart, dataIndex: number) => (): void => view.chart.dispatchAction({type: 'showTip', seriesIndex: 0, dataIndex});

    it('keeps the box a click on one opens, and lets go at a second click on the same one', async () => {
        const view = mount();

        view.pin.hit('b', day(view, 1));
        await settle();
        await view.move(DAY_X.d);
        expect(view.pin.pinned).toBe(true);
        expect(view.shown()).toBe('b2');

        view.pin.hit('b', day(view, 1));
        await settle(200);
        expect(view.pin.pinned).toBe(false);
        expect(view.shown()).toBe('');
    });

    it('moves it to another one clicked, or with the other answer only lets go', async () => {
        const view = mount();
        view.pin.hit('b', day(view, 1));
        view.pin.hit('d', day(view, 3));
        await settle();
        expect(view.pin.pinned).toBe(true);
        expect(view.shown()).toBe('d4');

        const other = mount(dayOption(), {clickElsewhereMoves: false});
        other.pin.hit('b', day(other, 1));
        other.pin.hit('d', day(other, 3));
        await settle(200);
        expect(other.pin.pinned).toBe(false);
    });

    it('stays pinned through the app opening the same box again with keep(), which pins nothing by itself', async () => {
        const view = mount();
        view.pin.keep(day(view, 1));
        expect(view.pin.pinned).toBe(false);

        view.pin.hit('b', day(view, 1));
        view.pin.keep(day(view, 1));
        await view.move(DAY_X.d);

        expect(view.pin.pinned).toBe(true);
        expect(view.shown()).toBe('b2');
    });

    it('does not pin when there is no box to keep', () => {
        const view = mount();

        view.pin.hit('nothing', () => {});

        expect(view.pin.pinned).toBe(false);
    });

    it('does not take a press on one of them for a press outside', async () => {
        const layer = document.body.appendChild(document.createElement('div'));
        const target = layer.appendChild(document.createElement('button'));
        const view = mount(dayOption(), {hitTargets: () => layer});
        view.pin.hit('b', day(view, 1));

        target.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}));
        await settle();
        expect(view.pin.pinned).toBe(true);

        document.body.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}));
        await settle(200);
        expect(view.pin.pinned).toBe(false);
    });
});

describe('J-5 — fingers', () => {
    it('keeps a finger that scrolls over the chart away from ECharts while pinned', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        for (const type of ['touchstart', 'touchmove', 'touchend'])
            expect(
                arrives(view, type, () => touch(view.root, type)),
                type,
            ).toBe(false);

        expect(view.pin.pinned).toBe(true);
    });

    it('lets two fingers through and lets go', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        expect(arrives(view, 'touchstart', () => touch(view.root, 'touchstart', 2))).toBe(true);
        expect(view.pin.pinned).toBe(false);
    });

    it('moves to where a second finger tap lands, through the mouse events the browser makes up for it', async () => {
        const view = mount();
        await view.click(DAY_X.b);

        touch(view.root, 'touchstart');
        touch(view.root, 'touchend');
        await view.click(DAY_X.d);

        expect(view.pin.pinned).toBe(true);
        expect(view.shown()).toBe('d4');
    });

    it('lets fingers through while nothing is pinned', () => {
        const view = mount();

        expect(arrives(view, 'touchstart', () => touch(view.root, 'touchstart'))).toBe(true);
    });
});
