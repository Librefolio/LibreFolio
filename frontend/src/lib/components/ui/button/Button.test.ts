// @vitest-environment jsdom
/**
 * Button — the standard button (project 85, BTN-0): the recipe and the behaviour (`pressable`) together.
 *
 * The behaviour table is the header of `pressable.svelte.ts`; this file drives it with synthetic pointer sequences.
 * jsdom has no `PointerEvent`, so a pointer event is a `MouseEvent` of the pointer type's name with `pointerType`
 * defined on it — `pressable` reads nothing else. The clock is faked: the long press (500 ms), the mouse rest (500 ms)
 * and the click window after a long press (400 ms) are stepped exactly, never slept.
 *
 * - Touch: a tap acts on the click and shows nothing; a long press shows the name, marks the press (`lf-pressing`)
 *   while it lasts, and drops the click that follows inside the window; a move over 10 px is a scroll; a
 *   `pointercancel` ends the press like a release.
 * - Mouse: a rest shows the name when the word is not in view (or a help); a click hides it and keeps it quiet until
 *   the pointer leaves and comes back; a right click goes up as always.
 * - Keyboard: a focus brought by Tab shows the name, a programmatic one does not; Esc closes it.
 * - Off: with a `reason` (or an icon `disabled`, or `busy`) the button stays reachable (`aria-disabled`, never the
 *   native attribute) and drops the click — a `submit` included; a text button `disabled` is natively disabled.
 * - ARIA: `aria-pressed`, `aria-haspopup`/`aria-expanded`, `aria-busy`, `aria-label` only when the word is not the label.
 *
 * Every text asserted here is a prop the test passed: no catalogue string is read.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {createRawSnippet, flushSync} from 'svelte';
import {Pencil, Trash2} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import Button from './Button.svelte';
import LegacyButtonHost from './__tests__/LegacyButtonHost.svelte';
import ButtonGroupHarness from './__tests__/ButtonGroupHarness.svelte';
import PressableHarness from './__tests__/PressableHarness.svelte';
import CloseButton from './CloseButton.svelte';
import {buttonClasses} from './buttonClasses';
import {HOVER_DELAY_MS, LONG_PRESS_CLICK_WINDOW_MS, LONG_PRESS_MS, MOVE_TOLERANCE_PX, pressable, tipHtml, type PressableOptions} from './pressable.svelte';

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.useFakeTimers();
});

afterEach(async () => {
    // The Tab flag of pressable is module state reset by a 0 ms timer: run what is pending on this clock before it goes.
    vi.runOnlyPendingTimers();
    cleanup();
    vi.useRealTimers();
});

type Pointer = 'touch' | 'mouse' | 'pen';

/** A pointer event as pressable reads it: a MouseEvent of that name, with `pointerType`. */
function pointer(element: Element, type: string, pointerType: Pointer, x = 10, y = 10): MouseEvent {
    const bubbles = type !== 'pointerenter' && type !== 'pointerleave';
    const event = new MouseEvent(type, {bubbles, cancelable: true, clientX: x, clientY: y});
    Object.defineProperty(event, 'pointerType', {value: pointerType});
    element.dispatchEvent(event);
    flushSync();
    return event;
}

/** The browser's click that follows a release (or a mouse button). `false` when a listener cancelled it. */
function click(element: Element): boolean {
    const event = new MouseEvent('click', {bubbles: true, cancelable: true, clientX: 10, clientY: 10});
    const notCancelled = element.dispatchEvent(event);
    flushSync();
    return notCancelled;
}

async function advance(ms: number) {
    await vi.advanceTimersByTimeAsync(ms);
    flushSync();
}

const tooltips = () => document.querySelectorAll('[role="tooltip"]');
const tooltip = () => document.querySelector<HTMLElement>('[role="tooltip"]');

/** Every caller passes `label` (mandatory): `props` stays open so each case names only what it is about. */
function renderButton(props: {label: string} & Record<string, unknown>) {
    const onclick = vi.fn();
    const view = render(Button, {props: {onclick, 'data-testid': 'probe-btn', ...props}});
    return {onclick, button: screen.getByTestId('probe-btn'), ...view};
}

const iconButton = (props: Record<string, unknown> = {}) => renderButton({label: 'Edit row', icon: Pencil, display: 'icon', ...props});

describe('Button — a plain click', () => {
    it('acts once on a click with no pointer sequence (a test, a screen reader, element.click())', async () => {
        const {onclick, button} = iconButton();
        await fireEvent.click(button);
        expect(onclick).toHaveBeenCalledTimes(1);
        expect(tooltip()).toBeNull();
    });
});

describe('Button — touch', () => {
    it('a tap (released before 500 ms) acts on the click and shows no name', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS - 200);
        pointer(button, 'pointerup', 'touch');
        expect(click(button)).toBe(true);
        expect(onclick).toHaveBeenCalledTimes(1);
        await advance(LONG_PRESS_MS + 100);
        expect(tooltip(), 'a tap never opens the name, even later').toBeNull();
    });

    it('a long press shows the name, marks the press while it lasts, and drops the click that follows', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'touch');
        expect(button.classList.contains('lf-pressing'), 'the press is marked while the finger rests').toBe(true);
        await advance(LONG_PRESS_MS - 1);
        expect(tooltip(), 'not before 500 ms').toBeNull();
        await advance(1);
        expect(tooltip()).not.toBeNull();
        expect(tooltip()?.textContent?.trim()).toBe('Edit row');
        expect(tooltip()?.querySelector('strong')?.textContent).toBe('Edit row');
        expect(button.classList.contains('lf-pressing'), 'the mark ends with the long press').toBe(false);

        pointer(button, 'pointerup', 'touch');
        await advance(LONG_PRESS_CLICK_WINDOW_MS - 100);
        expect(click(button), 'the click of the release is cancelled').toBe(false);
        expect(onclick).not.toHaveBeenCalled();
        expect(tooltip(), 'the name stays after the release').not.toBeNull();
    });

    it('a click after the window acts', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS);
        expect(tooltip()).not.toBeNull();
        pointer(button, 'pointerup', 'touch');
        await advance(LONG_PRESS_CLICK_WINDOW_MS + 1);
        expect(click(button)).toBe(true);
        expect(onclick).toHaveBeenCalledTimes(1);
    });

    it(`a finger that moves more than ${MOVE_TOLERANCE_PX} px is a scroll: no name, and a later click acts`, async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'touch', 10, 10);
        pointer(button, 'pointermove', 'touch', 10 + MOVE_TOLERANCE_PX + 5, 10);
        expect(button.classList.contains('lf-pressing')).toBe(false);
        await advance(LONG_PRESS_MS + 100);
        expect(tooltip()).toBeNull();
        pointer(button, 'pointerup', 'touch', 10 + MOVE_TOLERANCE_PX + 5, 10);
        expect(click(button)).toBe(true);
        expect(onclick).toHaveBeenCalledTimes(1);
    });

    it('a move within the tolerance keeps the long press', async () => {
        const {button} = iconButton();
        pointer(button, 'pointerdown', 'touch', 10, 10);
        pointer(button, 'pointermove', 'touch', 10 + MOVE_TOLERANCE_PX - 2, 10);
        await advance(LONG_PRESS_MS);
        expect(tooltip()).not.toBeNull();
    });

    it('a pointercancel after the long press fired keeps the window: a late click is still dropped', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS);
        expect(tooltip()).not.toBeNull();
        pointer(button, 'pointercancel', 'touch');
        await advance(LONG_PRESS_CLICK_WINDOW_MS - 100);
        expect(click(button)).toBe(false);
        expect(onclick).not.toHaveBeenCalled();
    });

    it('a pointercancel before 500 ms (the browser took a scroll) clears the press: no name, a later click acts', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'touch');
        await advance(200);
        pointer(button, 'pointercancel', 'touch');
        expect(button.classList.contains('lf-pressing')).toBe(false);
        await advance(LONG_PRESS_MS);
        expect(tooltip()).toBeNull();
        expect(click(button)).toBe(true);
        expect(onclick).toHaveBeenCalledTimes(1);
    });

    it('a pen behaves as a finger', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'pen');
        await advance(LONG_PRESS_MS);
        expect(tooltip()).not.toBeNull();
        pointer(button, 'pointerup', 'pen');
        expect(click(button)).toBe(false);
        expect(onclick).not.toHaveBeenCalled();
    });

    it('the contextmenu of a touch press is cancelled and stops at the button; a mouse right click goes up', async () => {
        const {button, container} = iconButton();
        const parent = vi.fn();
        container.addEventListener('contextmenu', parent);

        pointer(button, 'pointerdown', 'touch');
        const touchMenu = new MouseEvent('contextmenu', {bubbles: true, cancelable: true});
        button.dispatchEvent(touchMenu);
        expect(touchMenu.defaultPrevented, 'no browser menu over the name').toBe(true);
        expect(parent, 'a row around the button must not open its menu').not.toHaveBeenCalled();
        pointer(button, 'pointerup', 'touch');
        click(button);

        pointer(button, 'pointerdown', 'mouse');
        const mouseMenu = new MouseEvent('contextmenu', {bubbles: true, cancelable: true});
        button.dispatchEvent(mouseMenu);
        expect(mouseMenu.defaultPrevented).toBe(false);
        expect(parent).toHaveBeenCalledTimes(1);
    });
});

describe('Button — mouse', () => {
    it(`a rest of ${HOVER_DELAY_MS} ms on an icon button shows its name`, async () => {
        const {button} = iconButton();
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS - 1);
        expect(tooltip()).toBeNull();
        await advance(1);
        expect(tooltip()?.textContent?.trim()).toBe('Edit row');
    });

    it('a rest on a text button with no help shows nothing: the word is the name', async () => {
        const {button} = renderButton({label: 'Save', display: 'text'});
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS + 200);
        expect(tooltip()).toBeNull();
    });

    it('a rest on a text button with a help shows the help', async () => {
        const {button} = renderButton({label: 'Compare', display: 'text', help: 'Shows both providers side by side.'});
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(tooltip()?.textContent).toContain('Shows both providers side by side.');
    });

    it('a click hides the name, and none shows on hover until the pointer leaves and comes back', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(tooltip()).not.toBeNull();

        pointer(button, 'pointerdown', 'mouse');
        pointer(button, 'pointerup', 'mouse');
        expect(click(button)).toBe(true);
        expect(onclick).toHaveBeenCalledTimes(1);
        expect(tooltip(), 'the click closes the name').toBeNull();

        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS + 200);
        expect(tooltip(), 'quiet until the pointer leaves').toBeNull();

        pointer(button, 'pointerleave', 'mouse');
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(tooltip(), 'back after a leave and an enter').not.toBeNull();
    });

    it('a mouse pointerdown never marks a long press', async () => {
        const {onclick, button} = iconButton();
        pointer(button, 'pointerdown', 'mouse');
        expect(button.classList.contains('lf-pressing')).toBe(false);
        await advance(LONG_PRESS_MS + 100);
        expect(tooltip()).toBeNull();
        pointer(button, 'pointerup', 'mouse');
        expect(click(button)).toBe(true);
        expect(onclick).toHaveBeenCalledTimes(1);
    });
});

describe('Button — keyboard', () => {
    it('a focus brought by Tab shows the name at once; Esc closes it', async () => {
        const {button} = iconButton();
        await fireEvent.keyDown(document, {key: 'Tab'});
        button.focus();
        flushSync();
        expect(tooltip()?.textContent?.trim()).toBe('Edit row');
        await fireEvent.keyDown(document, {key: 'Escape'});
        expect(tooltip()).toBeNull();
    });

    it('a programmatic focus (a dialog giving it back) shows nothing', async () => {
        const {button} = iconButton();
        // Positive control in the same file: the Tab case above opens it. Here no Tab, and any earlier Tab has expired.
        await advance(1);
        button.focus();
        flushSync();
        expect(document.activeElement).toBe(button);
        expect(tooltip()).toBeNull();
    });
});

describe('Button — off with a reason', () => {
    const REASON = 'Select at least one row first.';

    it('is reachable: aria-disabled, never natively disabled, the reason code published', () => {
        const {button} = renderButton({label: 'Delete selected', icon: Trash2, reason: REASON, reasonCode: 'no_selection'});
        expect(button).toHaveAttribute('aria-disabled', 'true');
        expect(button.hasAttribute('disabled')).toBe(false);
        expect(button.tabIndex).toBe(0);
        expect(button).toHaveAttribute('data-disabled-reason', 'no_selection');
        expect(button).toBeDisabled();
    });

    it('a click does not act, is cancelled, and shows the reason alone: the label is in view', () => {
        const {onclick, button} = renderButton({label: 'Delete selected', icon: Trash2, reason: REASON, reasonCode: 'no_selection'});
        expect(click(button)).toBe(false);
        expect(onclick).not.toHaveBeenCalled();
        expect(tooltip()?.textContent).toBe(REASON);
    });

    it('a touch tap shows the reason too, and does not act', async () => {
        const {onclick, button} = renderButton({label: 'Delete selected', icon: Trash2, reason: REASON});
        pointer(button, 'pointerdown', 'touch');
        await advance(100);
        pointer(button, 'pointerup', 'touch');
        expect(click(button)).toBe(false);
        expect(onclick).not.toHaveBeenCalled();
        expect(tooltip()?.textContent).toContain(REASON);
    });

    it('a Tab focus shows the reason', async () => {
        const {button} = renderButton({label: 'Delete selected', reason: REASON});
        await fireEvent.keyDown(document, {key: 'Tab'});
        button.focus();
        flushSync();
        expect(tooltip()?.textContent).toContain(REASON);
    });

    it('a submit button with a reason inside a form does not submit; a live one does (positive control)', () => {
        const form = document.body.appendChild(document.createElement('form'));
        const submitted = vi.fn((event: Event) => event.preventDefault());
        form.addEventListener('submit', submitted);
        try {
            const blocked = vi.fn();
            render(Button, {target: form, props: {label: 'Send', type: 'submit', reason: REASON, onclick: blocked, 'data-testid': 'probe-off-submit'}});
            render(Button, {target: form, props: {label: 'Send now', type: 'submit', 'data-testid': 'probe-live-submit'}});

            screen.getByTestId('probe-live-submit').click();
            flushSync();
            expect(submitted, 'barrier: a live submit button submits this form in jsdom').toHaveBeenCalledTimes(1);

            expect(click(screen.getByTestId('probe-off-submit'))).toBe(false);
            expect(submitted, 'the off button does not submit').toHaveBeenCalledTimes(1);
            expect(blocked).not.toHaveBeenCalled();
        } finally {
            cleanup();
            form.remove();
        }
    });
});

describe('Button — disabled without a reason', () => {
    it('a text button is natively disabled', () => {
        const {onclick, button} = renderButton({label: 'Save', disabled: true});
        expect(button).toHaveAttribute('disabled');
        expect(button.hasAttribute('aria-disabled')).toBe(false);
        expect(button).toBeDisabled();
        button.click();
        expect(onclick).not.toHaveBeenCalled();
    });

    it.each(['icon', 'auto'] as const)('a display="%s" button stays reachable (aria-disabled, tab order) and shows its name instead of acting', async (display) => {
        const {onclick, button} = renderButton({label: 'Edit row', icon: Pencil, display, disabled: true});
        expect(button).toHaveAttribute('aria-disabled', 'true');
        expect(button.hasAttribute('disabled')).toBe(false);
        expect(button.tabIndex).toBe(0);
        expect(button).toBeDisabled();
        expect(click(button), 'the click is cancelled').toBe(false);
        expect(onclick).not.toHaveBeenCalled();
        expect(tooltip()?.querySelector('strong')?.textContent).toBe('Edit row');
    });

    it('an off icon shows its name to a Tab focus', async () => {
        const {button} = iconButton({disabled: true});
        await fireEvent.keyDown(document, {key: 'Tab'});
        button.focus();
        flushSync();
        expect(tooltip()?.textContent?.trim()).toBe('Edit row');
    });
});

describe('Button — busy', () => {
    it('is aria-busy and aria-disabled, never natively disabled, spins, shows the busy word and drops clicks', () => {
        const {onclick, button} = renderButton({label: 'Save', icon: Pencil, busy: true, busyLabel: 'Saving…'});
        expect(button).toHaveAttribute('aria-busy', 'true');
        expect(button).toHaveAttribute('aria-disabled', 'true');
        expect(button.hasAttribute('disabled')).toBe(false);
        // `lf-btn-spin` is the recipe's own contract (button.css): the busy icon that turns in place.
        expect(button.querySelector('.lf-btn-spin')).not.toBeNull();
        expect(button.textContent).toContain('Saving…');
        expect(click(button)).toBe(false);
        expect(onclick).not.toHaveBeenCalled();
    });

    it('the same button idle has no spinner and acts', async () => {
        const {onclick, button} = renderButton({label: 'Save', icon: Pencil, busy: false, busyLabel: 'Saving…'});
        expect(button.hasAttribute('aria-busy')).toBe(false);
        expect(button.querySelector('.lf-btn-spin')).toBeNull();
        expect(button.textContent).toContain('Save');
        expect(button.textContent).not.toContain('Saving…');
        await fireEvent.click(button);
        expect(onclick).toHaveBeenCalledTimes(1);
    });

    it('a busy submit button inside a form does not submit (the implicit submission clicks it)', () => {
        const form = document.body.appendChild(document.createElement('form'));
        const submitted = vi.fn((event: Event) => event.preventDefault());
        form.addEventListener('submit', submitted);
        try {
            render(Button, {target: form, props: {label: 'Save', type: 'submit', busy: true, 'data-testid': 'probe-busy-submit'}});
            const button = screen.getByTestId('probe-busy-submit');
            // Enter in a field of the form fires a click on the default button: the click is what must be stopped.
            expect(click(button)).toBe(false);
            button.click();
            flushSync();
            expect(submitted).not.toHaveBeenCalled();
        } finally {
            cleanup();
            form.remove();
        }
    });
});

describe('Button — ARIA and markup', () => {
    it('pressed → aria-pressed true or false; absent otherwise', async () => {
        const {button, rerender} = renderButton({label: 'Favourite', pressed: true});
        expect(button).toHaveAttribute('aria-pressed', 'true');
        await rerender({label: 'Favourite', pressed: false, 'data-testid': 'probe-btn'});
        expect(screen.getByTestId('probe-btn')).toHaveAttribute('aria-pressed', 'false');
        cleanup();
        const plain = renderButton({label: 'Favourite'});
        expect(plain.button.hasAttribute('aria-pressed')).toBe(false);
    });

    it('a menu → aria-haspopup="menu", and aria-expanded toggles with the click, the menu rendered while open', async () => {
        const menu = createRawSnippet(() => ({render: () => '<div data-testid="probe-menu">menu</div>'}));
        const {onclick, button} = renderButton({label: 'More', menu});
        expect(button).toHaveAttribute('aria-haspopup', 'menu');
        expect(button).toHaveAttribute('aria-expanded', 'false');
        expect(screen.queryByTestId('probe-menu')).toBeNull();
        await fireEvent.click(button);
        expect(button).toHaveAttribute('aria-expanded', 'true');
        expect(screen.getByTestId('probe-menu')).toBeInTheDocument();
        expect(onclick).toHaveBeenCalledTimes(1);
        await fireEvent.click(button);
        expect(button).toHaveAttribute('aria-expanded', 'false');
        expect(screen.queryByTestId('probe-menu')).toBeNull();
    });

    it('href → an <a> with the same test id, no <button>', () => {
        render(Button, {props: {label: 'Docs', href: '#docs', variant: 'link', 'data-testid': 'probe-link'}});
        const link = screen.getByTestId('probe-link');
        expect(link.tagName).toBe('A');
        expect(link).toHaveAttribute('href', '#docs');
        expect(document.querySelector('button')).toBeNull();
    });

    it('data-testid and every data-* land on the <button> itself', () => {
        render(Button, {props: {label: 'Go', 'data-testid': 'probe-btn', 'data-row': 'r1'}});
        const button = screen.getByTestId('probe-btn');
        expect(button.tagName).toBe('BUTTON');
        expect(button).toHaveAttribute('data-row', 'r1');
    });

    it('aria-label is the label for an icon button, absent for a text button whose word is the label', () => {
        const icon = iconButton();
        expect(icon.button).toHaveAttribute('aria-label', 'Edit row');
        cleanup();
        const text = renderButton({label: 'Save', display: 'text'});
        expect(text.button.hasAttribute('aria-label')).toBe(false);
        expect(text.button.textContent?.trim()).toBe('Save');
        cleanup();
        const short = renderButton({label: 'Edit selected (3)', shortLabel: 'Edit', icon: Pencil});
        expect(short.button, 'a short word is not the name: the label is').toHaveAttribute('aria-label', 'Edit selected (3)');
    });
});

describe('Button — one name at a time', () => {
    it('opening the name of a second button closes the first', async () => {
        render(Button, {props: {label: 'First', icon: Pencil, display: 'icon', 'data-testid': 'probe-a'}});
        render(Button, {props: {label: 'Second', icon: Trash2, display: 'icon', 'data-testid': 'probe-b'}});
        pointer(screen.getByTestId('probe-a'), 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(tooltips()).toHaveLength(1);
        expect(tooltip()?.textContent?.trim()).toBe('First');

        await fireEvent.keyDown(document, {key: 'Tab'});
        screen.getByTestId('probe-b').focus();
        flushSync();
        expect(tooltips()).toHaveLength(1);
        expect(tooltip()?.textContent?.trim()).toBe('Second');
    });
});

describe('Button — inside a legacy (non-runes) parent', () => {
    it('the onclick a Svelte 4 component passes fires once', async () => {
        const onpress = vi.fn();
        render(LegacyButtonHost, {props: {onpress}});
        await fireEvent.click(screen.getByTestId('legacy-host-button'));
        expect(onpress).toHaveBeenCalledTimes(1);
    });
});

describe('Button — a disclosure and a menu: aria-expanded and the turning chevron (BTN-2·0, C6)', () => {
    const chevron = (button: HTMLElement) => button.querySelector('[data-lf-chevron]');

    it('expanded false/true → aria-expanded, and the chevron turns while open', async () => {
        const {button, rerender} = renderButton({label: 'Details', expanded: false});
        expect(button).toHaveAttribute('aria-expanded', 'false');
        expect(chevron(button)).not.toBeNull();
        expect(chevron(button)?.classList.contains('rotate-180')).toBe(false);
        await rerender({label: 'Details', expanded: true, 'data-testid': 'probe-btn'});
        expect(screen.getByTestId('probe-btn')).toHaveAttribute('aria-expanded', 'true');
        expect(chevron(screen.getByTestId('probe-btn'))?.classList.contains('rotate-180')).toBe(true);
    });

    it('without expanded or menu there is no aria-expanded and no chevron', () => {
        const {button} = renderButton({label: 'Save'});
        expect(button.hasAttribute('aria-expanded')).toBe(false);
        expect(chevron(button)).toBeNull();
    });

    it('a menu: the chevron turns with open', async () => {
        const menu = createRawSnippet(() => ({render: () => '<div data-testid="probe-menu">menu</div>'}));
        const {button} = renderButton({label: 'More', menu});
        expect(chevron(button)?.classList.contains('rotate-180')).toBe(false);
        await fireEvent.click(button);
        expect(button).toHaveAttribute('aria-expanded', 'true');
        expect(chevron(button)?.classList.contains('rotate-180')).toBe(true);
    });

    it('wrap and truncate together: mounting throws (C17)', () => {
        expect(() => render(Button, {props: {label: 'Both', wrap: true, truncate: true}})).toThrow(/wrap/);
    });

    it('menu and expanded together: mounting throws', () => {
        const menu = createRawSnippet(() => ({render: () => '<div>menu</div>'}));
        expect(() => render(Button, {props: {label: 'Both', menu, expanded: false}})).toThrow(/expanded/);
    });
});

describe('Button — leading and children (BTN-2·0)', () => {
    const leading = createRawSnippet(() => ({render: () => '<span data-testid="probe-flag">🇮🇹</span>'}));
    const rich = createRawSnippet(() => ({render: () => '<span data-testid="probe-rich"><b>12</b> rows</span>'}));

    it('leading replaces the icon, hidden from readers', () => {
        const {button} = renderButton({label: 'Italy', icon: Pencil, leading});
        const box = button.querySelector('[data-lf-leading]');
        expect(box).not.toBeNull();
        expect(box).toHaveAttribute('aria-hidden', 'true');
        expect(within(box as HTMLElement).getByTestId('probe-flag')).toBeInTheDocument();
        expect(button.querySelectorAll('svg'), 'the icon is replaced').toHaveLength(0);
    });

    it('busy: the spinner takes the leading’s place', () => {
        const {button} = renderButton({label: 'Italy', leading, busy: true});
        expect(button.querySelector('[data-lf-leading]')).toBeNull();
        expect(button.querySelector('.lf-btn-spin')).not.toBeNull();
    });

    it('children replace the word, and the label stays the name (aria-label)', () => {
        const {button} = renderButton({label: 'Show 12 rows', children: rich});
        expect(within(button).getByTestId('probe-rich')).toBeInTheDocument();
        expect(button).toHaveAttribute('aria-label', 'Show 12 rows');
        expect(button.querySelector('[data-lf-word]')?.textContent?.trim()).toBe('12 rows');
    });

    it('busy with a busy word: the busy word, not the children', () => {
        const {button} = renderButton({label: 'Show 12 rows', children: rich, busy: true, busyLabel: 'Loading…'});
        expect(within(button).queryByTestId('probe-rich')).toBeNull();
        expect(button.textContent).toContain('Loading…');
    });
});

describe('Button — inside a ButtonGroup: a segment (BTN-2·0, C2)', () => {
    it('the group is a named group; its buttons are segments, toggles with aria-pressed; one outside is not', () => {
        render(ButtonGroupHarness, {props: {mode: 'list'}});
        const group = screen.getByTestId('probe-group');
        expect(group).toHaveAttribute('role', 'group');
        expect(group).toHaveAttribute('aria-label', 'View');
        // C18: the group bounds its segments with the quiet border and divides them; a field's border is a field's.
        for (const name of ['border', 'border-lf-subtle', 'divide-x', 'divide-lf-subtle']) expect(group.classList.contains(name), name).toBe(true);
        expect(group.classList.contains('border-lf-input')).toBe(false);
        for (const id of ['probe-grid', 'probe-list']) {
            const segment = screen.getByTestId(id);
            expect(group.contains(segment)).toBe(true);
            expect(segment.className).toBe(buttonClasses({segment: true, joined: true, pressed: id === 'probe-list'}));
            expect(segment.classList.contains('lf-btn-segment')).toBe(true);
        }
        expect(screen.getByTestId('probe-list')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('probe-grid')).toHaveAttribute('aria-pressed', 'false');
        expect(screen.getByTestId('probe-outside').classList.contains('lf-btn-segment'), 'the context stops at the group').toBe(false);
    });
});

describe('CloseButton — variant and tint (BTN-2·0)', () => {
    it('variant="bar-ghost" draws the bar’s ✕; tint="warning" the ✕ on a warning fill', () => {
        render(CloseButton, {props: {variant: 'bar-ghost', 'data-testid': 'probe-bar-close'}});
        expect(screen.getByTestId('probe-bar-close').className).toBe(buttonClasses({variant: 'bar-ghost', size: 'md', shape: 'icon'}));
        render(CloseButton, {props: {tint: 'warning', 'data-testid': 'probe-tint-close'}});
        expect(screen.getByTestId('probe-tint-close').className).toBe(buttonClasses({variant: 'ghost', size: 'md', shape: 'icon', tint: 'warning'}));
    });
});

describe('Button — a cut word shows the name (BTN-2·0, C7)', () => {
    function cutWord(button: HTMLElement, scroll: number, client: number) {
        const word = button.querySelector<HTMLElement>('[data-lf-word]')!;
        expect(word.classList.contains('truncate'), 'truncate cuts the word').toBe(true);
        Object.defineProperty(word, 'scrollWidth', {configurable: true, value: scroll});
        Object.defineProperty(word, 'clientWidth', {configurable: true, value: client});
    }

    it('a word wider than its box: a mouse rest shows the name', async () => {
        const {button} = renderButton({label: 'A rather long portfolio name', truncate: true});
        cutWord(button, 240, 120);
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(tooltip()?.textContent?.trim()).toBe('A rather long portfolio name');
    });

    it('a word that fits: nothing, the word is the name', async () => {
        const {button} = renderButton({label: 'A rather long portfolio name', truncate: true});
        cutWord(button, 120, 120);
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS + 200);
        expect(tooltip()).toBeNull();
    });
});

describe('Button — hideWord, compact and a segment alone (BTN-2d, C16)', () => {
    const word = (button: HTMLElement) => button.querySelector('[data-lf-word]');

    it('hideWord hides the word of display="auto" (the parent measured its room); the name stays', async () => {
        const {button, rerender} = renderButton({label: 'Export', icon: Pencil, display: 'auto', hideWord: false});
        expect(word(button)?.classList.contains('hidden')).toBe(false);
        await rerender({label: 'Export', icon: Pencil, display: 'auto', hideWord: true, 'data-testid': 'probe-btn'});
        const hidden = screen.getByTestId('probe-btn');
        expect(word(hidden)?.classList.contains('hidden')).toBe(true);
        expect(hidden).toHaveAttribute('aria-label', 'Export');
    });

    it('a hidden word leaves the name to the tooltip: a rest shows it', async () => {
        const {button} = renderButton({label: 'Export', icon: Pencil, display: 'auto', hideWord: true});
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(tooltip()?.textContent?.trim()).toBe('Export');
    });

    it('hideWord does nothing to a word that is not auto', () => {
        const {button} = renderButton({label: 'Export', icon: Pencil, display: 'icon-text', hideWord: true});
        expect(word(button)?.classList.contains('hidden')).toBe(false);
    });

    it('compact is height, not the word: the recipe’s compact, the word still in view', () => {
        const {button} = renderButton({label: 'Export', size: 'sm', compact: true, display: 'auto', icon: Pencil});
        expect(button.className).toBe(buttonClasses({size: 'sm', compact: true}));
        expect(button.className, 'one step lower than the plain one').not.toBe(buttonClasses({size: 'sm'}));
        expect(word(button)?.classList.contains('hidden')).toBe(false);
    });

    it.each([true, false])('a segment alone, pressed %s: the recipe’s segment, not joined, a toggle', (pressed) => {
        const {button} = renderButton({label: '1Y', size: 'sm', compact: true, segment: true, pressed});
        expect(button.className).toBe(buttonClasses({size: 'sm', compact: true, segment: true, pressed}));
        expect(button.classList.contains('lf-btn-segment'), 'only a group joins it').toBe(false);
        expect(button).toHaveAttribute('aria-pressed', String(pressed));
    });
});

/**
 * 85, testlist 02/12 item 2.6: on a phone a long press on a hand-written control (a TabBar tab, a SearchSelect option, a
 * route row of FxProviderSelect, a row of AssetPickerPanel, a tab of AssetPickerModal) selected its words and opened the
 * iOS callout, because the no-selection rules lived only on `.lf-btn`. Every element with `use:pressable` is marked
 * `data-lf-press` for as long as the behaviour is on it, and `button.css` gives the mark the rules of `.lf-btn`. An
 * attribute, not a class: Svelte rewrites `className` whole on an element with a dynamic `class={…}` (the rows'
 * highlight), and a class added by the action would vanish at the next move.
 *
 * jsdom computes no style from the stylesheet, so these tests read the mark; the phone E2E
 * (`e2e/press-no-select.spec.ts`) reads the computed `user-select` the mark produces.
 */
describe('pressable — the mark that makes a pressable element unselectable (85, 2.6)', () => {
    it('an element with use:pressable carries data-lf-press once mounted; one without the behaviour does not', () => {
        render(PressableHarness, {props: {highlighted: false}});
        // The control first: the reading tells a marked element from an unmarked one.
        expect(screen.getByTestId('probe-plain').hasAttribute('data-lf-press'), 'control: an element without pressable is not marked').toBe(false);
        expect(screen.getByTestId('probe-press-row').hasAttribute('data-lf-press'), 'the pressable row is marked').toBe(true);
    });

    it("the mark survives a re-render that rewrites the element's dynamic class (a row highlighted, then not)", async () => {
        const view = render(PressableHarness, {props: {highlighted: false}});
        const row = screen.getByTestId('probe-press-row');

        await view.rerender({highlighted: true});
        flushSync();
        // The barrier: the class really was rewritten, so the mark is read after the rewrite.
        expect(row.classList.contains('probe-highlighted'), 'premise: the re-render rewrote the class').toBe(true);
        expect(row.classList.contains('probe-idle')).toBe(false);
        expect(row.hasAttribute('data-lf-press'), 'still marked after the class was rewritten').toBe(true);

        await view.rerender({highlighted: false});
        flushSync();
        expect(row.classList.contains('probe-idle'), 'premise: the class was rewritten back').toBe(true);
        expect(row.hasAttribute('data-lf-press'), 'still marked after a second rewrite').toBe(true);
    });

    it('the action marks the element it is given, and takes the mark away on destroy', () => {
        const element = document.createElement('button');
        element.textContent = 'Tab';
        document.body.appendChild(element);
        try {
            const action = pressable(element, {label: 'Tab', wordVisible: () => true});
            if (!action?.destroy) throw new Error('pressable returns its destroy');
            expect(element.hasAttribute('data-lf-press'), 'marked while the behaviour is on').toBe(true);
            action.destroy();
            // The positive half was read above on this very element: the absence is not "never marked".
            expect(element.hasAttribute('data-lf-press'), 'the mark goes with the behaviour').toBe(false);
        } finally {
            element.remove();
        }
    });
});

/**
 * `partTips` (85 BTN-0c, D16): a row whose badges and ⚠ carry hover-only tooltips of their own. The action is used
 * straight on an element, as the rows do (`use:pressable`).
 */
describe('pressable — a row whose parts carry their own tips', () => {
    function row(options: Partial<PressableOptions> = {}) {
        const element = document.createElement('button');
        element.textContent = 'Alpha';
        document.body.appendChild(element);
        const onpress = vi.fn();
        const full = (more: Partial<PressableOptions>): PressableOptions => ({label: 'Alpha', partTips: true, wordVisible: () => true, onpress, ...more});
        const action = pressable(element, full(options));
        if (!action?.update || !action.destroy) throw new Error('pressable returns its update and destroy');
        return {
            element,
            onpress,
            update: (more: Partial<PressableOptions>) => action.update!(full(more)),
            destroy: () => {
                action.destroy!();
                element.remove();
            },
        };
    }

    it('a long press shows the help and drops the click; the mouse rest shows nothing from the row', async () => {
        const {element, onpress, destroy} = row({help: 'A note'});
        pointer(element, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS * 2);
        expect(tooltip(), 'the parts answer the mouse').toBeNull();
        pointer(element, 'pointerleave', 'mouse');

        pointer(element, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS);
        expect(tooltip()?.textContent).toBe('A note');
        pointer(element, 'pointerup', 'touch');
        click(element);
        expect(onpress).not.toHaveBeenCalled();
        destroy();
    });

    it('with no help a long press is an ordinary press: no tip, and the click acts', async () => {
        const {element, onpress, destroy} = row();
        pointer(element, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS);
        expect(tooltip()).toBeNull();
        pointer(element, 'pointerup', 'touch');
        click(element);
        expect(onpress).toHaveBeenCalledTimes(1);
        destroy();
    });

    it('the help is the description, out of the name, beside the caller’s own; it follows the help and goes with the element', () => {
        const {element, update, destroy} = row({help: 'A note'});
        expect(element).toHaveAccessibleDescription('A note');
        expect(element).toHaveAccessibleName('Alpha');
        update({help: 'Another'});
        expect(element).toHaveAccessibleDescription('Another');
        const id = element.getAttribute('aria-describedby')!;
        update({});
        expect(element).not.toHaveAttribute('aria-describedby');
        expect(document.getElementById(id)).toBeNull();
        element.setAttribute('aria-describedby', 'caller-own');
        update({help: 'Back'});
        expect(element.getAttribute('aria-describedby')).toMatch(/^caller-own lf-described-\d+$/);
        const back = element.getAttribute('aria-describedby')!.split(' ')[1];
        destroy();
        expect(element).toHaveAttribute('aria-describedby', 'caller-own');
        expect(document.getElementById(back), 'nothing is left in the page').toBeNull();
    });
});

/**
 * A button with an explanation (85, the developer's rule R2): one bubble, the label on the first line only when it is out
 * of view; a screen reader gets the label as the name and the help as the description.
 */
describe('Button — a help', () => {
    const HELP = 'Shows both providers side by side.';

    for (const {display, text} of [
        {display: 'text', text: HELP},
        {display: 'icon', text: `Compare\n${HELP}`},
    ] as const) {
        it(`a long press on a button shown as ${display} writes ${display === 'icon' ? 'the label, then the help' : 'the help alone: the label is in view'}, and drops the click`, async () => {
            const {button, onclick} = renderButton({label: 'Compare', icon: Pencil, display, help: HELP});
            pointer(button, 'pointerdown', 'touch');
            await advance(LONG_PRESS_MS);
            expect(tooltip()?.textContent).toBe(text);
            pointer(button, 'pointerup', 'touch');
            click(button);
            expect(onclick).not.toHaveBeenCalled();
        });
    }

    it('a long press on a button whose label is in view, with no help, shows nothing and still does not act', async () => {
        const {button, onclick} = renderButton({label: 'Compare', display: 'text'});
        pointer(button, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS);
        expect(tooltip()).toBeNull();
        pointer(button, 'pointerup', 'touch');
        click(button);
        expect(onclick).not.toHaveBeenCalled();
    });

    it('a reason follows the same rule: an icon-only button writes its label first', () => {
        const {button} = renderButton({label: 'Compare', icon: Pencil, display: 'icon', reason: 'Nothing to compare.'});
        click(button);
        expect(tooltip()?.textContent).toBe('Compare\nNothing to compare.');
    });

    it('the label is the name and the help the description, on a text and on an icon-only button', () => {
        for (const display of ['text', 'icon'] as const) {
            const {button, unmount} = renderButton({label: 'Compare', icon: Pencil, display, help: HELP});
            expect(button, display).toHaveAccessibleName('Compare');
            expect(button, display).toHaveAccessibleDescription(HELP);
            unmount();
        }
    });
});

/**
 * 85 BTN-9 — three options of `pressable`, used straight on an element as a table head does:
 * - `explainOnly` (R1): a text that only explains. A click opens the tooltip and the next one closes it; a tap does the
 *   same at its release (the press that closes an open tip marks it, so the release's click does not open it again);
 *   Enter or Space (a click with `detail` 0) toggle it too. A tip a resting mouse opened is pinned by the click: it stays
 *   after the pointer leaves, until a second click, a press elsewhere or Escape. Nothing else runs.
 * - `onlongpress`: the long press runs it instead of the tooltip, and the release's click is dropped.
 * - `guide`: the tooltip ends with a link (`tip-guide-link`); its body is then a `group` named by the label, not a
 *   `tooltip`. A click on the link opens the guide in a new tab and closes the tip; Shift+Enter on the element opens it
 *   too, announced by `aria-keyshortcuts`, which pressable removes only when it set it.
 * A tap's click is dispatched with `detail` 1, as a browser does; a click with `detail` 0 is the keyboard's.
 */
describe('pressable — explaining texts, a long press of their own, a guide (85 BTN-9)', () => {
    const HELP = 'What this column holds.';
    const GUIDE = {href: 'https://example.com/guide', label: 'Guide'};

    function host(options: Partial<PressableOptions> = {}) {
        const element = document.createElement('button');
        element.textContent = 'Yield';
        document.body.appendChild(element);
        const onpress = vi.fn();
        const full = (more: Partial<PressableOptions>): PressableOptions => ({label: 'Yield', help: HELP, wordVisible: () => true, ...more});
        const action = pressable(element, full(options));
        if (!action?.update || !action.destroy) throw new Error('pressable returns its update and destroy');
        element.addEventListener('click', onpress);
        let destroyed = false;
        const destroy = () => {
            if (destroyed) return;
            destroyed = true;
            action.destroy!();
            element.remove();
        };
        hosts.push(destroy);
        return {element, onpress, update: (more: Partial<PressableOptions>) => action.update!(full(more)), destroy};
    }

    const hosts: Array<() => void> = [];
    afterEach(() => {
        while (hosts.length) hosts.pop()!();
    });

    /** The tooltip body, whatever its role. */
    const body = () => document.querySelector<HTMLElement>('[data-testid="tooltip-content"]');

    /** A browser's click with a click count: a tap or a mouse button. `false` when a listener cancelled it. */
    function clickAt(element: Element, detail = 1): boolean {
        const event = new MouseEvent('click', {bubbles: true, cancelable: true, clientX: 10, clientY: 10, detail});
        const notCancelled = element.dispatchEvent(event);
        flushSync();
        return notCancelled;
    }

    function tap(element: Element) {
        pointer(element, 'pointerdown', 'touch');
        pointer(element, 'pointerup', 'touch');
        clickAt(element);
    }

    function mouseClick(element: Element) {
        pointer(element, 'pointerdown', 'mouse');
        pointer(element, 'pointerup', 'mouse');
        clickAt(element);
    }

    describe('explainOnly', () => {
        it('a tap opens the help, the next tap closes it, the third opens it again', async () => {
            const {element} = host({explainOnly: true});
            tap(element);
            expect(tooltip()?.textContent).toBe(HELP);
            tap(element);
            expect(tooltip(), 'the press closed it and its release did not reopen it').toBeNull();
            tap(element);
            expect(tooltip()?.textContent).toBe(HELP);
        });

        it('a mouse click opens it, pinned: it stays after the pointer leaves; the next click closes it', async () => {
            const {element} = host({explainOnly: true});
            pointer(element, 'pointerenter', 'mouse');
            mouseClick(element);
            expect(tooltip()?.textContent).toBe(HELP);
            pointer(element, 'pointerleave', 'mouse');
            await advance(HOVER_DELAY_MS * 2);
            expect(tooltip(), 'pinned: the leave does not close it').not.toBeNull();
            pointer(element, 'pointerenter', 'mouse');
            mouseClick(element);
            expect(tooltip()).toBeNull();
            // Closed by a click, quiet until the pointer leaves: a rest does not reopen it under the cursor.
            await advance(HOVER_DELAY_MS * 2);
            expect(tooltip()).toBeNull();
        });

        it('a tip a resting mouse opened is pinned by a click: it does not close then, nor when the pointer leaves', async () => {
            const {element} = host({explainOnly: true});
            pointer(element, 'pointerenter', 'mouse');
            await advance(HOVER_DELAY_MS);
            expect(tooltip()?.textContent, 'barrier: the rest opened it').toBe(HELP);
            mouseClick(element);
            expect(tooltip(), 'the click pins it').not.toBeNull();
            pointer(element, 'pointerleave', 'mouse');
            await advance(HOVER_DELAY_MS * 2);
            expect(tooltip()).not.toBeNull();
            mouseClick(element);
            expect(tooltip(), 'a second click closes it').toBeNull();
        });

        it('a rest alone stays a rest: the tip goes when the pointer leaves', async () => {
            const {element} = host({explainOnly: true});
            pointer(element, 'pointerenter', 'mouse');
            await advance(HOVER_DELAY_MS);
            expect(tooltip()).not.toBeNull();
            pointer(element, 'pointerleave', 'mouse');
            await advance(HOVER_DELAY_MS);
            expect(tooltip()).toBeNull();
        });

        it('a pinned tip closes on a press elsewhere and on Escape', async () => {
            const {element} = host({explainOnly: true});
            mouseClick(element);
            expect(tooltip()).not.toBeNull();
            pointer(document.body, 'pointerdown', 'mouse');
            expect(tooltip()).toBeNull();
            mouseClick(element);
            expect(tooltip()).not.toBeNull();
            await fireEvent.keyDown(document.body, {key: 'Escape'});
            expect(tooltip()).toBeNull();
        });

        it('Enter or Space (a click with detail 0) open it and close it again; it closes when the focus leaves', () => {
            const {element} = host({explainOnly: true});
            clickAt(element, 0);
            expect(tooltip()?.textContent).toBe(HELP);
            clickAt(element, 0);
            expect(tooltip()).toBeNull();
            element.focus();
            clickAt(element, 0);
            expect(tooltip()).not.toBeNull();
            element.blur();
            flushSync();
            expect(tooltip()).toBeNull();
        });

        it('a long press shows the help, and its release’s click does not close it again', async () => {
            const {element} = host({explainOnly: true});
            pointer(element, 'pointerdown', 'touch');
            await advance(LONG_PRESS_MS);
            expect(tooltip()?.textContent).toBe(HELP);
            pointer(element, 'pointerup', 'touch');
            expect(clickAt(element), 'the release’s click is dropped').toBe(false);
            expect(tooltip()).not.toBeNull();
        });

        it('there is no action: the click goes on to the element’s own listeners, which decide nothing here', () => {
            const {element, onpress} = host({explainOnly: true, onpress: vi.fn()});
            tap(element);
            expect(tooltip()).not.toBeNull();
            expect(onpress, 'the element’s listener heard the click (not cancelled)').toHaveBeenCalledTimes(1);
        });

        it('without explainOnly a click is the action’s: it closes a tip and shows none', async () => {
            const onpressOption = vi.fn();
            const {element} = host({onpress: onpressOption});
            pointer(element, 'pointerenter', 'mouse');
            await advance(HOVER_DELAY_MS);
            expect(tooltip()).not.toBeNull();
            mouseClick(element);
            expect(onpressOption).toHaveBeenCalledTimes(1);
            expect(tooltip()).toBeNull();
        });
    });

    /**
     * One Escape, one layer (the rule of `ModalBase.escapeLayers.test.ts`): a tip the user asked for — a long press, the
     * reason of an off button on a click, the toggle of an explaining text (a tap, a click, Enter) — stops the key; one
     * that opened by itself — a resting mouse, a Tab focus — closes and lets the key go on.
     */
    describe('Escape: a chosen tip stops the key, one that opened by itself does not', () => {
        /** Escape at the element; returns whether a listener after it (the dialog, the page) heard it. */
        async function escapeHeard(element: HTMLElement): Promise<boolean> {
            const outer = vi.fn();
            document.body.addEventListener('keydown', outer);
            try {
                element.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true, cancelable: true}));
                flushSync();
            } finally {
                document.body.removeEventListener('keydown', outer);
            }
            expect(body(), 'Escape closes the tip either way').toBeNull();
            return outer.mock.calls.length > 0;
        }

        it('a long press: stopped', async () => {
            const {element} = host({});
            pointer(element, 'pointerdown', 'touch');
            await advance(LONG_PRESS_MS);
            pointer(element, 'pointerup', 'touch');
            expect(body(), 'barrier').not.toBeNull();
            expect(await escapeHeard(element)).toBe(false);
        });

        it('the reason of an off button, on a click: stopped', async () => {
            const {element} = host({reason: 'Not now.'});
            clickAt(element);
            expect(body(), 'barrier').not.toBeNull();
            expect(await escapeHeard(element)).toBe(false);
        });

        it.each([
            {how: 'a tap', open: (element: HTMLElement) => tap(element)},
            {how: 'a click', open: (element: HTMLElement) => mouseClick(element)},
            {how: 'Enter', open: (element: HTMLElement) => void clickAt(element, 0)},
        ])('an explaining text opened by $how: stopped', async ({open}) => {
            const {element} = host({explainOnly: true});
            open(element);
            expect(body(), 'barrier').not.toBeNull();
            expect(await escapeHeard(element)).toBe(false);
        });

        it('a rest that a click then pinned (an explaining text): stopped', async () => {
            const {element} = host({explainOnly: true});
            pointer(element, 'pointerenter', 'mouse');
            await advance(HOVER_DELAY_MS);
            mouseClick(element);
            expect(body(), 'barrier').not.toBeNull();
            expect(await escapeHeard(element)).toBe(false);
        });

        it('a resting mouse: the key goes on', async () => {
            const {element} = host({});
            pointer(element, 'pointerenter', 'mouse');
            await advance(HOVER_DELAY_MS);
            expect(body(), 'barrier').not.toBeNull();
            expect(await escapeHeard(element)).toBe(true);
        });

        it('a Tab focus: the key goes on', async () => {
            const {element} = host({});
            document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Tab', bubbles: true}));
            element.focus();
            flushSync();
            expect(body(), 'barrier').not.toBeNull();
            expect(await escapeHeard(element)).toBe(true);
        });

        it('with no tip open, Escape is left alone', () => {
            const {element} = host({});
            const outer = vi.fn();
            document.body.addEventListener('keydown', outer);
            element.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
            document.body.removeEventListener('keydown', outer);
            expect(outer).toHaveBeenCalledTimes(1);
        });
    });

    describe('onlongpress', () => {
        it('the long press runs it instead of the tip, once, and drops the release’s click', async () => {
            const onlongpress = vi.fn();
            const onpressOption = vi.fn();
            const {element} = host({onlongpress, onpress: onpressOption});
            pointer(element, 'pointerdown', 'touch');
            await advance(LONG_PRESS_MS - 1);
            expect(onlongpress).not.toHaveBeenCalled();
            await advance(1);
            expect(onlongpress).toHaveBeenCalledTimes(1);
            expect(tooltip()).toBeNull();
            pointer(element, 'pointerup', 'touch');
            expect(clickAt(element)).toBe(false);
            expect(onpressOption).not.toHaveBeenCalled();
            expect(onlongpress).toHaveBeenCalledTimes(1);
        });

        it('on an explaining text: the long press runs it, and the release opens no tip', async () => {
            const onlongpress = vi.fn();
            const {element} = host({explainOnly: true, onlongpress});
            pointer(element, 'pointerdown', 'touch');
            await advance(LONG_PRESS_MS);
            pointer(element, 'pointerup', 'touch');
            clickAt(element);
            expect(onlongpress).toHaveBeenCalledTimes(1);
            expect(tooltip()).toBeNull();
            // A tap is still the explanation's.
            await advance(LONG_PRESS_CLICK_WINDOW_MS);
            tap(element);
            expect(tooltip()?.textContent).toBe(HELP);
            expect(onlongpress).toHaveBeenCalledTimes(1);
        });

        it('a tap, a scroll and a mouse do not run it', async () => {
            const onlongpress = vi.fn();
            const {element} = host({explainOnly: true, onlongpress});
            tap(element);
            pointer(element, 'pointerdown', 'touch', 10, 10);
            pointer(element, 'pointermove', 'touch', 10, 10 + MOVE_TOLERANCE_PX + 1);
            await advance(LONG_PRESS_MS);
            pointer(element, 'pointerup', 'touch');
            pointer(element, 'pointerdown', 'mouse');
            await advance(LONG_PRESS_MS * 2);
            pointer(element, 'pointerup', 'mouse');
            expect(onlongpress).not.toHaveBeenCalled();
        });

        it('off with a reason: the long press shows the reason, never runs it', async () => {
            const onlongpress = vi.fn();
            const {element} = host({onlongpress, reason: 'Not now.'});
            pointer(element, 'pointerdown', 'touch');
            await advance(LONG_PRESS_MS);
            expect(onlongpress).not.toHaveBeenCalled();
            expect(tooltip()?.textContent).toBe('Not now.');
            pointer(element, 'pointerup', 'touch');
        });
    });

    describe('guide', () => {
        let open: ReturnType<typeof vi.spyOn>;
        beforeEach(() => {
            open = vi.spyOn(window, 'open').mockImplementation(() => null);
        });
        afterEach(() => open.mockRestore());

        it('the tip ends with the link; its body is a group named by the label, not a tooltip', () => {
            const {element} = host({explainOnly: true, guide: GUIDE});
            tap(element);
            const tip = body()!;
            expect(tip).toHaveAttribute('role', 'group');
            expect(tip).toHaveAttribute('aria-label', 'Yield');
            const link = within(tip).getByTestId('tip-guide-link');
            expect(link).toHaveAttribute('href', GUIDE.href);
            expect(link).toHaveAttribute('data-lf-tip-guide');
            expect(link.textContent).toBe(`${GUIDE.label} ↗`);
            expect(tip.textContent).toBe(`${HELP}\n${GUIDE.label} ↗`);
            expect(tooltips(), 'no role=tooltip around an active element').toHaveLength(0);
        });

        it('without a guide the body stays a tooltip, with no label and no link', () => {
            const {element} = host({explainOnly: true});
            tap(element);
            expect(body()).toHaveAttribute('role', 'tooltip');
            expect(body()).not.toHaveAttribute('aria-label');
            expect(screen.queryByTestId('tip-guide-link')).toBeNull();
        });

        it('a press on the link keeps the tip; its click opens the guide in a new tab, once, and closes the tip', () => {
            const {element, onpress} = host({explainOnly: true, guide: GUIDE});
            tap(element);
            onpress.mockClear();
            const link = screen.getByTestId('tip-guide-link');
            pointer(link, 'pointerdown', 'mouse');
            expect(body(), 'a press inside the tip is not a press elsewhere').not.toBeNull();
            expect(clickAt(link), 'the link is not followed by the page itself').toBe(false);
            expect(open).toHaveBeenCalledExactlyOnceWith(GUIDE.href, '_blank', 'noopener,noreferrer');
            expect(body()).toBeNull();
            expect(onpress).not.toHaveBeenCalled();
        });

        it('a click elsewhere with the tip open opens no guide', () => {
            const {element} = host({explainOnly: true, guide: GUIDE});
            tap(element);
            pointer(document.body, 'pointerdown', 'mouse');
            clickAt(document.body);
            expect(open).not.toHaveBeenCalled();
            expect(body()).toBeNull();
        });

        it('Shift+Enter on the element opens the guide; Enter alone does not', async () => {
            const {element} = host({guide: GUIDE});
            const plain = new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true});
            element.dispatchEvent(plain);
            expect(plain.defaultPrevented).toBe(false);
            expect(open).not.toHaveBeenCalled();
            const shifted = new KeyboardEvent('keydown', {key: 'Enter', shiftKey: true, bubbles: true, cancelable: true});
            element.dispatchEvent(shifted);
            expect(shifted.defaultPrevented, 'no click of the button follows').toBe(true);
            expect(open).toHaveBeenCalledExactlyOnceWith(GUIDE.href, '_blank', 'noopener,noreferrer');
        });

        it('without a guide Shift+Enter is left alone', () => {
            const {element} = host({});
            const shifted = new KeyboardEvent('keydown', {key: 'Enter', shiftKey: true, bubbles: true, cancelable: true});
            element.dispatchEvent(shifted);
            expect(shifted.defaultPrevented).toBe(false);
            expect(open).not.toHaveBeenCalled();
        });

        it('aria-keyshortcuts: set with the guide, removed when the guide goes and on destroy', () => {
            const {element, update, destroy} = host({guide: GUIDE});
            expect(element).toHaveAttribute('aria-keyshortcuts', 'Shift+Enter');
            update({});
            expect(element).not.toHaveAttribute('aria-keyshortcuts');
            update({guide: GUIDE});
            expect(element).toHaveAttribute('aria-keyshortcuts', 'Shift+Enter');
            destroy();
            expect(element).not.toHaveAttribute('aria-keyshortcuts');
        });

        it('aria-keyshortcuts of the caller’s own is never touched', () => {
            const element = document.createElement('button');
            element.setAttribute('aria-keyshortcuts', 'Alt+G');
            document.body.appendChild(element);
            const action = pressable(element, {label: 'Yield', help: HELP, guide: GUIDE});
            expect(element).toHaveAttribute('aria-keyshortcuts', 'Alt+G');
            action!.update!({label: 'Yield', help: HELP});
            expect(element).toHaveAttribute('aria-keyshortcuts', 'Alt+G');
            action!.destroy!();
            expect(element).toHaveAttribute('aria-keyshortcuts', 'Alt+G');
            element.remove();
        });

        it('a reason takes the place of the help, without the link', () => {
            const {element} = host({guide: GUIDE, reason: 'Not now.'});
            clickAt(element);
            expect(body()).toHaveAttribute('role', 'tooltip');
            expect(body()?.textContent).toBe('Not now.');
            expect(screen.queryByTestId('tip-guide-link')).toBeNull();
        });
    });

    describe('tipHtml', () => {
        it('the link closes the help, after the name line when the word is out of view; never with a reason or off', () => {
            const link = `<a href="${GUIDE.href}" class="lf-tip-guide" data-lf-tip-guide data-testid="tip-guide-link">${GUIDE.label} ↗</a>`;
            expect(tipHtml({label: 'Yield', help: HELP, guide: GUIDE}, true)).toBe(`${HELP}\n${link}`);
            expect(tipHtml({label: 'Yield', help: HELP, guide: GUIDE}, false)).toBe(`<strong>Yield</strong>\n${HELP}\n${link}`);
            expect(tipHtml({label: 'Yield', help: HELP, guide: GUIDE, reason: 'Not now.'}, true)).toBe('Not now.');
            expect(tipHtml({label: 'Yield', guide: GUIDE, off: true}, false)).toBe('<strong>Yield</strong>');
            // A link alone is nothing worth showing.
            expect(tipHtml({label: 'Yield', guide: GUIDE}, true)).toBe('');
        });

        it('escapes the guide’s address and words', () => {
            const html = tipHtml({label: 'Y', help: 'h', guide: {href: 'https://x.test/?a=1&b="2"', label: '<b>G</b>'}}, true);
            expect(html).toContain('href="https://x.test/?a=1&amp;b=&quot;2&quot;"');
            expect(html).toContain('&lt;b&gt;G&lt;/b&gt; ↗');
        });
    });
});

/** 85: `spread` — the word takes the row (flex-1, to the left), so the ▾ of a disclosure sits at the right edge. */
describe('Button — spread', () => {
    const word = (button: HTMLElement) => button.querySelector<HTMLElement>('[data-lf-word]')!;

    it('off: centred, the word not stretched', () => {
        const {button} = renderButton({label: 'Options'});
        expect(button.classList.contains('justify-center')).toBe(true);
        expect(button.classList.contains('justify-start')).toBe(false);
        expect(word(button).classList.contains('flex-1')).toBe(false);
    });

    it('on: justify-start, the word flex-1 and text-left', () => {
        const {button} = renderButton({label: 'Options', spread: true, class: 'w-full'});
        expect(button.classList.contains('justify-start')).toBe(true);
        expect(button.classList.contains('justify-center')).toBe(false);
        expect(button.classList.contains('w-full'), 'the width stays the caller’s').toBe(true);
        expect(word(button).classList.contains('flex-1')).toBe(true);
        expect(word(button).classList.contains('text-left')).toBe(true);
    });

    it('with expanded: the chevron comes after the word', () => {
        const {button} = renderButton({label: 'Options', spread: true, expanded: false});
        const chevron = button.querySelector('[data-lf-chevron]');
        expect(chevron, 'barrier: a disclosure draws its chevron').not.toBeNull();
        expect(word(button).compareDocumentPosition(chevron!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    it('with truncate: the word keeps both truncate and flex-1', () => {
        const {button} = renderButton({label: 'A rather long option name', spread: true, truncate: true});
        expect(word(button).classList.contains('truncate')).toBe(true);
        expect(word(button).classList.contains('flex-1')).toBe(true);
    });
});
