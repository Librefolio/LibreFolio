// @vitest-environment jsdom
/**
 * buttonsFit — the buttons of a footer on one row, or in a column when they do not fit (lane 66, DLG-2). The contract
 * is the module's header:
 *
 *   - `fitsInRow(widths, gap, available)`: the natural widths plus the gaps against the room of the footer;
 *   - `columnOrder(buttons)`: «Cancel» first, then from the least to the most destructive tone (primary, warning,
 *     danger), ties in the order given;
 *   - `buttonsFit(node, {onchange})`: measures the footer's buttons at their natural width (shrink off, whatever the
 *     layout they are drawn in) and reports `row` or `column` — at once, then on every resize, and when its
 *     parameters change. Without `ResizeObserver` (no layout engine) it reports nothing and the caller keeps `row`.
 *
 * jsdom has no layout: the widths are given to each element (`offsetWidth`, `clientWidth`) by the test.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {buttonsFit, columnOrder, fitsInRow} from './buttonsFit';

describe('fitsInRow — the widths against the room', () => {
    it('the sum of the widths and the gaps within the room: a row', () => {
        expect(fitsInRow([80, 100, 120], 12, 80 + 100 + 120 + 24)).toBe(true);
    });

    it('one pixel over: a column', () => {
        expect(fitsInRow([80, 100, 120], 12, 80 + 100 + 120 + 24 - 1.5)).toBe(false);
    });

    it('a rounding hair (under one pixel) still fits', () => {
        // 301.2 + 24 = 325.2 against 325: 0.2 px over.
        expect(fitsInRow([80.4, 100.4, 120.4], 12, 325)).toBe(true);
    });

    it('no room measured (no layout): a row, never a column', () => {
        expect(fitsInRow([80, 100], 12, 0)).toBe(true);
    });

    it('a single button always fits', () => {
        expect(fitsInRow([500], 12, 100)).toBe(true);
    });
});

describe('columnOrder — «Cancel» first, then from the least to the most destructive', () => {
    it('the role-break window: Cancel, Unlink (warning), Delete… (danger)', () => {
        const order = columnOrder([
            {id: 'extra', tone: 'danger'},
            {id: 'cancel', tone: 'cancel'},
            {id: 'confirm', tone: 'warning'},
        ]);
        expect(order.map((b) => b.id)).toEqual(['cancel', 'confirm', 'extra']);
    });

    it('unsaved changes (FIX-1): Cancel, Apply and go (primary), Discard (warning)', () => {
        const order = columnOrder([
            {id: 'extra', tone: 'primary'},
            {id: 'cancel', tone: 'cancel'},
            {id: 'confirm', tone: 'warning'},
        ]);
        expect(order.map((b) => b.id)).toEqual(['cancel', 'extra', 'confirm']);
    });

    it('📌 two buttons of one tone keep the order given', () => {
        const order = columnOrder([
            {id: 'confirm', tone: 'danger'},
            {id: 'extra', tone: 'danger'},
            {id: 'cancel', tone: 'cancel'},
        ]);
        expect(order.map((b) => b.id)).toEqual(['cancel', 'confirm', 'extra']);
    });
});

describe('buttonsFit — the action', () => {
    /** A footer of `widths` buttons in `room` pixels (padding 0, gap 12), as a browser would measure them. */
    function footer(widths: number[], room: number): {node: HTMLElement; buttons: HTMLElement[]; setRoom: (px: number) => void} {
        const node = document.createElement('div');
        node.style.columnGap = '12px';
        let width = room;
        Object.defineProperty(node, 'clientWidth', {get: () => width});
        const buttons = widths.map((w) => {
            const button = document.createElement('button');
            // The natural width only while the action measures (shrink off): any other read is the drawn width.
            Object.defineProperty(button, 'offsetWidth', {get: () => (button.style.width === 'max-content' ? w : 1)});
            node.appendChild(button);
            return button;
        });
        document.body.appendChild(node);
        return {node, buttons, setRoom: (px) => (width = px)};
    }

    let observers: Array<{cb: ResizeObserverCallback; targets: Element[]}> = [];
    afterEach(() => {
        vi.unstubAllGlobals();
        observers = [];
        document.body.innerHTML = '';
    });
    function stubResizeObserver() {
        vi.stubGlobal(
            'ResizeObserver',
            class {
                entry: {cb: ResizeObserverCallback; targets: Element[]};
                constructor(cb: ResizeObserverCallback) {
                    this.entry = {cb, targets: []};
                    observers.push(this.entry);
                }
                observe(target: Element) {
                    this.entry.targets.push(target);
                }
                unobserve() {}
                disconnect() {
                    this.entry.targets = [];
                }
            },
        );
        vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => {
            cb(0);
            return 1;
        });
        vi.stubGlobal('cancelAnimationFrame', () => undefined);
    }

    it('measures the natural widths (shrink off), reports row or column at once, and leaves the styles as they were', () => {
        stubResizeObserver();
        const {node, buttons} = footer([80, 100, 120], 200);
        buttons[0].style.width = '100%';
        const onchange = vi.fn();
        const action = buttonsFit(node, {onchange});
        expect(onchange).toHaveBeenCalledWith('column');
        expect(buttons[0].style.width, 'the style it found is back').toBe('100%');
        expect(buttons[1].style.width).toBe('');
        expect(node.style.flexWrap).toBe('');
        action?.destroy?.();
    });

    it('a resize that gives room: row; reported once per change, not on every resize', () => {
        stubResizeObserver();
        const {node, setRoom} = footer([80, 100, 120], 200);
        const onchange = vi.fn();
        buttonsFit(node, {onchange});
        expect(onchange).toHaveBeenLastCalledWith('column');
        expect(observers[0]?.targets, 'the footer is observed').toContain(node);

        setRoom(400);
        observers[0].cb([], observers[0] as never);
        expect(onchange).toHaveBeenLastCalledWith('row');
        observers[0].cb([], observers[0] as never);
        expect(onchange, 'the same layout is not reported twice').toHaveBeenCalledTimes(2);
    });

    it('new parameters (a label changed): measured again', () => {
        stubResizeObserver();
        const {node} = footer([80, 100, 120], 400);
        const onchange = vi.fn();
        const action = buttonsFit(node, {onchange, key: 'a'});
        expect(onchange).toHaveBeenLastCalledWith('row');
        const wide = document.createElement('button');
        Object.defineProperty(wide, 'offsetWidth', {get: () => (wide.style.width === 'max-content' ? 300 : 1)});
        node.appendChild(wide);
        action?.update?.({onchange, key: 'b'});
        expect(onchange).toHaveBeenLastCalledWith('column');
    });

    it('no ResizeObserver (no layout engine): nothing reported, the caller keeps its row', () => {
        vi.stubGlobal('ResizeObserver', undefined);
        const {node} = footer([80, 100, 120], 10);
        const onchange = vi.fn();
        buttonsFit(node, {onchange});
        expect(onchange).not.toHaveBeenCalled();
    });
});
