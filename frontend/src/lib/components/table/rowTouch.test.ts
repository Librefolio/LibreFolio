// @vitest-environment jsdom
/**
 * rowTouch — the finger's one gesture on a table row (85 BTN-0d), without a table.
 *
 * `createRowTouch` is given a host (does this row have a menu, open it, mark the touch) and the touch events of a row:
 *   - 500 ms at rest open the menu once, with the row, its element, the touched element and the point;
 *   - within 10 px the press goes on, over 10 px it is a scroll; a second finger and `touchcancel` (the table hands it
 *     to `end`) stop it;
 *   - on a standard button (`.lf-btn`) and on a field no timer starts; a hand-written `<button>` is the row's;
 *   - `claim` (Android's `contextmenu` came first) does what the timer does — the menu marked open, the release's click
 *     dropped, the cell's tooltip closed — and the timer then opens nothing more;
 *   - after a timer-opened menu the release's click is dropped, once, on `.datatable-container` and on `[role=menu]`,
 *     until a new `pointerdown` or 400 ms after the lift; a click anywhere else passes;
 *   - `destroy` leaves no timer and no listener.
 *
 * The clock is faked and stepped. The touch events are the real objects the row would get (a target inside the row,
 * `currentTarget` the row), dispatched on a row element built here.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import '$test/component';
import {LONG_PRESS_CLICK_WINDOW_MS, LONG_PRESS_MS, MOVE_TOLERANCE_PX} from '$lib/components/ui/button/pressable.svelte';
import {createRowTouch, isOnNativeMenuField, isOnRowControl, textSelectionTouches, type RowPress, type RowTouch} from './rowTouch';

interface Row {
    id: string;
}

const ROW: Row = {id: 'r1'};
const FINGER_LINGER_MS = 100;

let touch: RowTouch<Row>;
const hasMenu = vi.fn<(row: Row, rowElement: HTMLElement) => boolean>();
const openMenu = vi.fn<(press: RowPress<Row>) => void>();
const setTouching = vi.fn<(on: boolean) => void>();

/** The page: a table row with a plain cell, a standard button, a hand-written one and a field; a menu; something else. */
function page(): void {
    document.body.innerHTML = `
        <div class="datatable-container"><table><tbody><tr id="row">
            <td id="cell"><span id="text">Word</span></td>
            <td><button id="std" class="lf-btn"><i id="std-icon"></i></button><button id="raw">Raw</button></td>
            <td><input id="field" /></td>
        </tr></tbody></table></div>
        <div role="menu"><button role="menuitem" id="item">Item</button></div>
        <button id="elsewhere">Elsewhere</button>`;
}

const el = (id: string): HTMLElement => {
    const found = document.getElementById(id);
    if (!found) throw new Error(`#${id} is not in the page`);
    return found;
};

/** A touch event of the row: `type` on `target`, with the fingers at `points`. */
function fire(type: 'touchstart' | 'touchmove' | 'touchend' | 'touchcancel', target: HTMLElement, points: {x: number; y: number}[] = []): void {
    const event = new Event(type, {bubbles: true, cancelable: true});
    Object.defineProperty(event, 'touches', {value: points.map(({x, y}) => ({clientX: x, clientY: y}))});
    target.dispatchEvent(event);
}

const down = (id = 'text', x = 100, y = 200) => fire('touchstart', el(id), [{x, y}]);
const moveTo = (x: number, y: number) => fire('touchmove', el('text'), [{x, y}]);
const lift = () => fire('touchend', el('text'));

/** Wire the row as the table does: every handler in the capture phase, `touchcancel` to `end`. */
function wire(): void {
    const row = el('row');
    row.addEventListener('touchstart', (event) => touch.start(ROW, event as TouchEvent), true);
    row.addEventListener('touchmove', (event) => touch.move(event as TouchEvent), true);
    row.addEventListener('touchend', () => touch.end(), true);
    row.addEventListener('touchcancel', () => touch.end(), true);
}

/** Clicks `id` and says whether the click reached it and was left uncancelled. */
function click(id: string): {reached: boolean; cancelled: boolean} {
    const heard = vi.fn();
    el(id).addEventListener('click', heard, {once: true});
    const cancelled = !el(id).dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true}));
    el(id).removeEventListener('click', heard);
    return {reached: heard.mock.calls.length > 0, cancelled};
}

const DROPPED = {reached: false, cancelled: true};
const PASSED = {reached: true, cancelled: false};

beforeEach(() => {
    vi.useFakeTimers();
    hasMenu.mockReset();
    hasMenu.mockReturnValue(true);
    openMenu.mockReset();
    setTouching.mockReset();
    page();
    touch = createRowTouch<Row>({hasMenu, openMenu, setTouching});
    wire();
});

afterEach(() => {
    touch.destroy();
    vi.useRealTimers();
    document.body.innerHTML = '';
});

describe('rowTouch — the timer', () => {
    it('opens the menu at 500 ms and not before, once, with the row, its element, the touched element and the point', () => {
        down('text', 100, 200);
        vi.advanceTimersByTime(LONG_PRESS_MS - 1);
        expect(openMenu).not.toHaveBeenCalled();
        expect(touch.opened()).toBe(false);
        vi.advanceTimersByTime(1);
        expect(openMenu).toHaveBeenCalledExactlyOnceWith({row: ROW, rowElement: el('row'), target: el('text'), x: 100, y: 200});
        expect(touch.opened()).toBe(true);
        vi.advanceTimersByTime(5_000);
        expect(openMenu).toHaveBeenCalledTimes(1);
    });

    it('a lift before 500 ms (a tap) opens nothing', () => {
        down();
        vi.advanceTimersByTime(LONG_PRESS_MS - 1);
        lift();
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
    });

    it('touchcancel stops the press', () => {
        down();
        vi.advanceTimersByTime(200);
        fire('touchcancel', el('text'));
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
    });

    it('a press after a cancelled one starts over: a full 500 ms', () => {
        down();
        vi.advanceTimersByTime(400);
        fire('touchcancel', el('text'));
        down();
        vi.advanceTimersByTime(LONG_PRESS_MS - 1);
        expect(openMenu).not.toHaveBeenCalled();
        vi.advanceTimersByTime(1);
        expect(openMenu).toHaveBeenCalledTimes(1);
    });

    it('asks for the menu of the row under the finger, with the row and its element', () => {
        down();
        expect(hasMenu).toHaveBeenCalledExactlyOnceWith(ROW, el('row'));
    });

    it('a row with no menu arms nothing and marks no touch; the gesture is a finger’s all the same', () => {
        hasMenu.mockReturnValue(false);
        down();
        expect(touch.isFinger()).toBe(true);
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
        expect(setTouching).toHaveBeenCalledExactlyOnceWith(false);
    });

    it('claim (a contextmenu came first): the menu is this press’s, and the timer opens nothing more', () => {
        down();
        vi.advanceTimersByTime(200);
        expect(touch.opened()).toBe(false);
        touch.claim();
        expect(touch.opened()).toBe(true);
        expect(touch.isFinger()).toBe(true);
        vi.advanceTimersByTime(2_000);
        expect(openMenu, 'the caller opened the menu; the timer must not open it again').not.toHaveBeenCalled();
    });

    it('claim closes the tooltip this touch opened, as the timer does: a touchstart reaches the document', () => {
        const heard = vi.fn();
        document.addEventListener('touchstart', heard);
        try {
            down();
            heard.mockClear();
            touch.claim();
            expect(heard).toHaveBeenCalledTimes(1);
            expect((heard.mock.calls[0][0] as Event).target).toBe(document);
            vi.advanceTimersByTime(2_000);
            expect(heard, 'and only once').toHaveBeenCalledTimes(1);
        } finally {
            document.removeEventListener('touchstart', heard);
        }
    });

    it('closes the tooltip this touch opened: a touchstart reaches the document when the menu opens, and only then', () => {
        const heard = vi.fn();
        document.addEventListener('touchstart', heard);
        try {
            fire('touchstart', el('elsewhere'), [{x: 1, y: 1}]);
            expect(heard, 'barrier: the listener hears a touch').toHaveBeenCalledTimes(1);
            heard.mockClear();
            down();
            heard.mockClear();
            vi.advanceTimersByTime(LONG_PRESS_MS);
            expect(heard).toHaveBeenCalledTimes(1);
            expect((heard.mock.calls[0][0] as Event).target, 'outside every tooltip').toBe(document);
        } finally {
            document.removeEventListener('touchstart', heard);
        }
    });
});

describe('rowTouch — a move and a second finger', () => {
    it.each([
        {name: 'across', dx: MOVE_TOLERANCE_PX, dy: 0},
        {name: 'up', dx: 0, dy: -MOVE_TOLERANCE_PX},
        {name: 'on a diagonal (8, 6)', dx: 8, dy: 6},
    ])('10 px $name keep the press', ({dx, dy}) => {
        down('text', 100, 200);
        vi.advanceTimersByTime(300);
        moveTo(100 + dx, 200 + dy);
        vi.advanceTimersByTime(200);
        expect(openMenu).toHaveBeenCalledTimes(1);
        // The point is where the finger went down.
        expect(openMenu.mock.calls[0][0]).toMatchObject({x: 100, y: 200});
    });

    it.each([
        {name: 'across', dx: MOVE_TOLERANCE_PX + 1, dy: 0},
        {name: 'down', dx: 0, dy: MOVE_TOLERANCE_PX + 1},
        {name: 'on a diagonal (8, 8)', dx: 8, dy: 8},
    ])('over 10 px $name is a scroll', ({dx, dy}) => {
        down('text', 100, 200);
        vi.advanceTimersByTime(300);
        moveTo(100 + dx, 200 + dy);
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
    });

    it('a scroll that comes back to the point stays a scroll', () => {
        down('text', 100, 200);
        moveTo(100, 260);
        moveTo(100, 200);
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
    });

    it('a second finger stops the press (a pinch)', () => {
        down();
        vi.advanceTimersByTime(300);
        fire('touchstart', el('text'), [
            {x: 100, y: 200},
            {x: 160, y: 260},
        ]);
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
        // The gesture after it is a press like any other.
        lift();
        down();
        vi.advanceTimersByTime(LONG_PRESS_MS);
        expect(openMenu).toHaveBeenCalledTimes(1);
    });
});

describe('rowTouch — the controls of a row', () => {
    it.each(['std', 'std-icon', 'field'])('a press on #%s opens no menu', (id) => {
        down(id);
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
        expect(touch.isFinger(), 'and it is a finger all the same').toBe(true);
    });

    it('a press on a hand-written button opens it', () => {
        down('raw');
        vi.advanceTimersByTime(LONG_PRESS_MS);
        expect(openMenu).toHaveBeenCalledTimes(1);
    });

    it.each(['<button class="lf-btn"></button>', '<a class="lf-btn"></a>'])('isOnRowControl: %s is one', (html) => {
        el('cell').innerHTML = html;
        expect(isOnRowControl(el('cell').firstElementChild)).toBe(true);
    });

    it('isOnRowControl: a plain cell, a hand-written button and no element are not', () => {
        expect(isOnRowControl(el('cell'))).toBe(false);
        expect(isOnRowControl(el('raw'))).toBe(false);
        expect(isOnRowControl(document)).toBe(false);
        expect(isOnRowControl(null)).toBe(false);
    });

    it.each(['<input />', '<textarea></textarea>', '<select></select>', '<div contenteditable="true"></div>', '<div contenteditable=""></div>'])('isOnNativeMenuField: %s is one', (html) => {
        el('cell').innerHTML = html;
        expect(isOnNativeMenuField(el('cell').firstElementChild)).toBe(true);
    });

    it('isOnNativeMenuField: a plain cell and contenteditable="false" are not', () => {
        expect(isOnNativeMenuField(el('cell'))).toBe(false);
        el('cell').innerHTML = '<div contenteditable="false"></div>';
        expect(isOnNativeMenuField(el('cell').firstElementChild)).toBe(false);
    });
});

describe('rowTouch — the finger and its mark', () => {
    it('is a finger’s from the touch until 100 ms after the lift, and the mark follows', () => {
        expect(touch.isFinger()).toBe(false);
        down();
        expect(touch.isFinger()).toBe(true);
        expect(setTouching).toHaveBeenLastCalledWith(true);
        lift();
        vi.advanceTimersByTime(FINGER_LINGER_MS - 1);
        expect(touch.isFinger(), 'a late contextmenu is still a finger’s').toBe(true);
        expect(setTouching).toHaveBeenLastCalledWith(true);
        vi.advanceTimersByTime(1);
        expect(touch.isFinger()).toBe(false);
        expect(setTouching).toHaveBeenLastCalledWith(false);
    });

    it('a new touch within the 100 ms keeps it, and its own menu is not opened yet', () => {
        down();
        vi.advanceTimersByTime(LONG_PRESS_MS);
        lift();
        expect(touch.opened()).toBe(true);
        vi.advanceTimersByTime(FINGER_LINGER_MS / 2);
        down();
        expect(touch.opened(), 'a new press has opened nothing').toBe(false);
        vi.advanceTimersByTime(FINGER_LINGER_MS);
        expect(touch.isFinger()).toBe(true);
        expect(setTouching).not.toHaveBeenCalledWith(false);
    });
});

describe('rowTouch — the click of the release', () => {
    function longPress() {
        down();
        vi.advanceTimersByTime(LONG_PRESS_MS);
        expect(openMenu, 'barrier: the menu opened').toHaveBeenCalledTimes(1);
    }

    it.each(['text', 'item'])('on #%s it is dropped, once: the next click is the user’s', (id) => {
        longPress();
        lift();
        expect(click(id)).toEqual(DROPPED);
        expect(click(id)).toEqual(PASSED);
    });

    it('outside the table and the menu it passes, and the window stays open for the release’s own', () => {
        longPress();
        lift();
        expect(click('elsewhere')).toEqual(PASSED);
        expect(click('text')).toEqual(DROPPED);
    });

    it('a new pointerdown ends the window: its click is the user’s', () => {
        longPress();
        lift();
        el('item').dispatchEvent(new Event('pointerdown', {bubbles: true}));
        expect(click('item')).toEqual(PASSED);
    });

    it('the window ends 400 ms after the lift', () => {
        longPress();
        lift();
        vi.advanceTimersByTime(LONG_PRESS_CLICK_WINDOW_MS - 1);
        expect(click('text')).toEqual(DROPPED);

        openMenu.mockReset();
        longPress();
        lift();
        vi.advanceTimersByTime(LONG_PRESS_CLICK_WINDOW_MS);
        expect(click('text')).toEqual(PASSED);
    });

    it('it counts from the lift, not from the menu: a finger held for seconds still drops its click', () => {
        longPress();
        vi.advanceTimersByTime(5_000);
        lift();
        expect(click('text')).toEqual(DROPPED);
    });

    it('after claim (a menu opened by contextmenu) the release’s click is dropped too, once', () => {
        down();
        vi.advanceTimersByTime(200);
        touch.claim();
        lift();
        expect(click('text')).toEqual(DROPPED);
        expect(click('text')).toEqual(PASSED);
    });

    it('a tap and a scroll drop no click', () => {
        down();
        lift();
        expect(click('text'), 'a tap').toEqual(PASSED);
        down();
        moveTo(100, 300);
        vi.advanceTimersByTime(LONG_PRESS_MS);
        lift();
        expect(click('text'), 'a scroll').toEqual(PASSED);
    });
});

describe('rowTouch — destroy', () => {
    it('during a press: no menu comes, no timer is left', () => {
        down();
        expect(vi.getTimerCount(), 'barrier: the press is timed').toBeGreaterThan(0);
        touch.destroy();
        expect(vi.getTimerCount()).toBe(0);
        vi.advanceTimersByTime(2_000);
        expect(openMenu).not.toHaveBeenCalled();
    });

    it('after a menu opened: no listener drops a click any more, no timer is left', () => {
        down();
        vi.advanceTimersByTime(LONG_PRESS_MS);
        lift();
        expect(vi.getTimerCount(), 'barrier: the lift’s timers run').toBeGreaterThan(0);
        touch.destroy();
        expect(vi.getTimerCount()).toBe(0);
        expect(click('text')).toEqual(PASSED);
    });
});

describe('rowTouch — textSelectionTouches', () => {
    function select(id: string): void {
        const range = document.createRange();
        range.selectNodeContents(el(id));
        window.getSelection()!.removeAllRanges();
        window.getSelection()!.addRange(range);
    }

    afterEach(() => window.getSelection()?.removeAllRanges());

    it('is true for an element the selected text is in, false for one it is not', () => {
        select('text');
        expect(window.getSelection()!.toString(), 'barrier: some text is selected').toBe('Word');
        expect(textSelectionTouches(el('row'))).toBe(true);
        expect(textSelectionTouches(el('elsewhere'))).toBe(false);
    });

    it('is false with no selection, with a caret, and with blank text alone', () => {
        expect(textSelectionTouches(el('row'))).toBe(false);
        window.getSelection()!.collapse(el('text').firstChild, 1);
        expect(textSelectionTouches(el('row'))).toBe(false);
        el('text').textContent = '   ';
        select('text');
        expect(textSelectionTouches(el('row'))).toBe(false);
    });
});
