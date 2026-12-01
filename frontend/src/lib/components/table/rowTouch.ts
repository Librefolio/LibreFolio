/**
 * A finger on a table row (85 BTN-0d): one gesture for every table — a long press opens the row menu.
 *
 * - **500 ms within 10 px** open the menu, from this timer and not from the browser's `contextmenu` (iOS sends none, and
 *   Android's threshold is the user's). Android's `contextmenu` may come before (it opens the same menu and stops the
 *   timer) or after (it finds the menu open and opens nothing): never two menus.
 * - **A move over 10 px** is a scroll, and **a second finger** is a pinch: both stop the press.
 * - **On a standard button** (`lf-btn`) the long press is the button's own (its name, 85 D6); **on a field** it is the
 *   browser's («Paste», 81 U15). Neither opens the menu.
 * - **The click of the release** is dropped on the table and on the menu until a new press or 400 ms after the lift: it
 *   would open the row, or choose the item that happens to lie under the finger.
 * - The row listens in the capture phase: a cell's `Tooltip` stops its `touchstart`, and under it the row saw no finger.
 *   The tooltip that same touch opened closes when the menu opens.
 *
 * `isFinger()` says whether the gesture going on is a finger's, until 100 ms after the lift (some browsers send
 * `contextmenu` around it).
 */
import {LONG_PRESS_CLICK_WINDOW_MS, LONG_PRESS_MS, MOVE_TOLERANCE_PX} from '$lib/components/ui/button/pressable.svelte';

/** The controls inside a row whose own long press wins over the row's (85 D6): the standard buttons (`lf-btn`, `<button>`
 *  or `<a>`), whose long press shows their name. A hand-written button joins when its area migrates to `Button`. */
export const ROW_TOUCH_CONTROLS = '.lf-btn';

/** What keeps the browser's own context menu inside a row: the places where the user pastes or edits text. */
export const NATIVE_MENU_FIELDS = 'input, textarea, select, [contenteditable]:not([contenteditable="false"])';

/** A late `contextmenu` still belongs to the finger for this long after the lift. */
const FINGER_LINGER_MS = 100;

export interface RowPress<T> {
    row: T;
    rowElement: HTMLElement;
    target: Element | null;
    x: number;
    y: number;
}

export interface RowTouchHost<T> {
    /** Whether a finger's long press on this row opens a menu. */
    hasMenu: (row: T, rowElement: HTMLElement) => boolean;
    openMenu: (press: RowPress<T>) => void;
    /** A finger rests on a row with a menu (and for a moment after): no text selection there. */
    setTouching: (on: boolean) => void;
}

export interface RowTouch<T> {
    start: (row: T, event: TouchEvent) => void;
    move: (event: TouchEvent) => void;
    end: () => void;
    isFinger: () => boolean;
    /** The menu of this press is open already. */
    opened: () => boolean;
    /** The browser's `contextmenu` came before the timer and opens the menu: the timer stops, and the rest is done as when
     *  the timer opens it (the release's click dropped, the cell's tooltip closed). */
    claim: () => void;
    destroy: () => void;
}

export function isOnRowControl(target: EventTarget | null): boolean {
    return target instanceof Element && target.closest(ROW_TOUCH_CONTROLS) !== null;
}

export function isOnNativeMenuField(target: EventTarget | null): boolean {
    return target instanceof Element && target.closest(NATIVE_MENU_FIELDS) !== null;
}

export function createRowTouch<T>(host: RowTouchHost<T>): RowTouch<T> {
    let press: RowPress<T> | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let lingerTimer: ReturnType<typeof setTimeout> | null = null;
    let finger = false;
    let menuOpened = false;
    let clickTimer: ReturnType<typeof setTimeout> | null = null;
    let droppingClicks = false;

    function stopTimer() {
        if (timer !== null) clearTimeout(timer);
        timer = null;
    }

    function stopLinger() {
        if (lingerTimer !== null) clearTimeout(lingerTimer);
        lingerTimer = null;
    }

    function dropClick(event: MouseEvent) {
        const target = event.target instanceof Element ? event.target : null;
        if (!target?.closest('.datatable-container, [role="menu"]')) return;
        event.preventDefault();
        event.stopPropagation();
        stopDroppingClicks();
    }

    function startDroppingClicks() {
        stopDroppingClicks();
        droppingClicks = true;
        window.addEventListener('click', dropClick, true);
        // A new press is a new gesture: its click is the user's.
        window.addEventListener('pointerdown', stopDroppingClicks, true);
    }

    function stopDroppingClicks() {
        if (clickTimer !== null) clearTimeout(clickTimer);
        clickTimer = null;
        if (!droppingClicks) return;
        droppingClicks = false;
        window.removeEventListener('click', dropClick, true);
        window.removeEventListener('pointerdown', stopDroppingClicks, true);
    }

    function start(row: T, event: TouchEvent) {
        stopTimer();
        stopLinger();
        press = null;
        menuOpened = false;
        if ((event.touches?.length ?? 0) > 1) return;
        finger = true;
        const rowElement = event.currentTarget as HTMLElement;
        const hasMenu = host.hasMenu(row, rowElement);
        host.setTouching(hasMenu);
        if (!hasMenu || isOnRowControl(event.target) || isOnNativeMenuField(event.target)) return;
        const point = event.touches?.[0];
        const current: RowPress<T> = {
            row,
            rowElement,
            target: event.target instanceof Element ? event.target : null,
            x: point?.clientX ?? 0,
            y: point?.clientY ?? 0,
        };
        press = current;
        timer = setTimeout(() => {
            timer = null;
            opening();
            host.openMenu(current);
        }, LONG_PRESS_MS);
    }

    /** What opening the menu by a finger takes, whoever opens it: the timer or the browser's `contextmenu`. */
    function opening() {
        stopTimer();
        menuOpened = true;
        startDroppingClicks();
        // A cell's Tooltip opened on this touch (its own `touchstart`): a touch anywhere outside closes it.
        document.dispatchEvent(new Event('touchstart'));
    }

    function move(event: TouchEvent) {
        if (!press || timer === null) return;
        const point = event.touches?.[0];
        if (point && Math.hypot(point.clientX - press.x, point.clientY - press.y) <= MOVE_TOLERANCE_PX) return;
        stopTimer();
        press = null;
    }

    function end() {
        stopTimer();
        press = null;
        if (droppingClicks && clickTimer === null) clickTimer = setTimeout(stopDroppingClicks, LONG_PRESS_CLICK_WINDOW_MS);
        stopLinger();
        lingerTimer = setTimeout(() => {
            lingerTimer = null;
            finger = false;
            menuOpened = false;
            host.setTouching(false);
        }, FINGER_LINGER_MS);
    }

    return {
        start,
        move,
        end,
        isFinger: () => finger,
        opened: () => menuOpened,
        claim: opening,
        destroy() {
            stopTimer();
            stopLinger();
            stopDroppingClicks();
        },
    };
}

/** Whether a non-empty text selection of the page touches `element`. */
export function textSelectionTouches(element: Element): boolean {
    const selection = typeof window === 'undefined' ? null : window.getSelection();
    if (!selection || selection.isCollapsed || selection.rangeCount === 0 || selection.toString().trim() === '') return false;
    return selection.getRangeAt(0).intersectsNode(element);
}
