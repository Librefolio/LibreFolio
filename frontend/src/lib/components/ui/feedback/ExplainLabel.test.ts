// @vitest-environment jsdom
/**
 * ExplainLabel — a text that explains (85 BTN-9, R1; consultant C20–C22). A `<button>` with `pressable` in `explainOnly`
 * mode, the text in `[data-explain-text]` with the dotted sign under it.
 *
 * - Names: the name is the text, or `name` for a symbol; the help is the description. One Tab stop.
 * - Gestures: a click opens the help pinned and a second click closes it; Enter and Space too (a click with `detail` 0);
 *   Escape closes it and, a help the user asked for, stops the key; a tap opens at its release (never at `touchstart`)
 *   and a second tap closes; a finger that moves over 10 px opens nothing; a resting mouse opens it.
 * - The guide (`guideHref`): the long press opens it once in a new tab (`noopener,noreferrer`) and drops the release's
 *   click; Shift+Enter opens it; the bubble ends with the link (`tip-guide-link`), its words `common.guide`. Without a
 *   guide the long press shows the help.
 * - The bubble's first line (the name, bold): never for a text in view, always for `name`, for a truncated text only when
 *   it is cut — measured at opening (jsdom has no layout: scrollWidth and clientWidth are stubbed).
 * - The sign (`border-b border-dotted border-lf-input`) is on the text, not on the button; maths is typeset.
 *
 * Pointer events are MouseEvents of that name with `pointerType`, what `pressable` reads; a browser's click carries its
 * click count (`detail` 1), the keyboard's none (0). The clock is faked and stepped. Texts are the test's own props;
 * `common.guide` is read from the catalogue by key.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';
import {get} from 'svelte/store';
import {cleanup, render, screen, setupI18n, within} from '$test/component';
import {_} from '$lib/i18n';
import {HOVER_DELAY_MS, LONG_PRESS_MS, MOVE_TOLERANCE_PX} from '$lib/components/ui/button/pressable.svelte';
import ExplainLabel from './ExplainLabel.svelte';
import {loadKatex} from '$lib/utils/katexLoader.svelte';

const TEXT = 'Device pixel ratio';
const HELP = 'Physical pixels per CSS pixel on this screen.';
const GUIDE = 'https://example.com/guide';

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.useFakeTimers();
});

afterEach(() => {
    vi.runOnlyPendingTimers();
    cleanup();
    vi.useRealTimers();
    vi.restoreAllMocks();
});

function mount(props: Record<string, unknown> = {}) {
    render(ExplainLabel, {props: {text: TEXT, help: HELP, testId: 'probe-explain', ...props}});
    return screen.getByTestId((props.testId as string | undefined) ?? 'probe-explain');
}

const body = () => document.querySelector<HTMLElement>('[data-testid="tooltip-content"]');
/** The bubble's lines: its text split where its html breaks it. */
const lines = () => (body()?.textContent ?? '').split('\n');

function pointer(element: Element, type: string, pointerType: 'touch' | 'mouse', x = 10, y = 10) {
    const event = new MouseEvent(type, {bubbles: type !== 'pointerenter' && type !== 'pointerleave', cancelable: true, clientX: x, clientY: y});
    Object.defineProperty(event, 'pointerType', {value: pointerType});
    element.dispatchEvent(event);
    flushSync();
}

/** A browser's click; `false` when a listener cancelled it. */
function clickAt(element: Element, detail = 1): boolean {
    const notCancelled = element.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, detail}));
    flushSync();
    return notCancelled;
}

function mouseClick(element: Element) {
    pointer(element, 'pointerdown', 'mouse');
    pointer(element, 'pointerup', 'mouse');
    clickAt(element);
}

async function advance(ms: number) {
    await vi.advanceTimersByTimeAsync(ms);
    flushSync();
}

/** Escape at the element; returns whether a listener after it (a dialog, the page) heard it. */
function escapeHeard(element: HTMLElement): boolean {
    const outer = vi.fn();
    document.body.addEventListener('keydown', outer);
    element.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true, cancelable: true}));
    flushSync();
    document.body.removeEventListener('keydown', outer);
    return outer.mock.calls.length > 0;
}

describe('ExplainLabel — names', () => {
    it('a button named by its text, described by its help; one Tab stop', () => {
        const button = mount();
        expect(button.tagName).toBe('BUTTON');
        expect(button).toHaveAttribute('type', 'button');
        expect(button).toHaveAccessibleName(TEXT);
        expect(button).toHaveAccessibleDescription(HELP);
        expect(button).not.toHaveAttribute('aria-label');
        const stops = [...document.body.querySelectorAll<HTMLElement>('a[href], input, select, textarea, button, [tabindex]')].filter((el) => el.tabIndex >= 0 && !el.matches(':disabled'));
        expect(stops).toEqual([button]);
        expect(button).not.toBeDisabled();
    });

    it('a symbol is named by `name`, never by its glyphs', () => {
        const button = mount({text: '12↓', name: 'Downloaded: 12'});
        expect(button).toHaveAccessibleName('Downloaded: 12');
        expect(button).toHaveAccessibleDescription(HELP);
    });

    it('the dotted sign is on the text, not on the button', () => {
        const button = mount();
        const shown = button.querySelector<HTMLElement>('[data-explain-text]')!;
        expect(shown.textContent).toBe(TEXT);
        for (const sign of ['border-b', 'border-dotted', 'border-lf-input']) {
            expect(shown.classList.contains(sign), `the text carries ${sign}`).toBe(true);
            expect(button.classList.contains(sign), `the button does not carry ${sign}`).toBe(false);
        }
    });

    it('truncate: the text is one cut line (block truncate); without it the text wraps', () => {
        const cut = mount({truncate: true, testId: 'probe-cut'});
        expect(cut.querySelector('[data-explain-text]')!.classList.contains('truncate')).toBe(true);
        cleanup();
        const wrapping = mount();
        expect(wrapping.querySelector('[data-explain-text]')!.classList.contains('truncate')).toBe(false);
    });
});

describe('ExplainLabel — the mouse and the keyboard', () => {
    it('a click opens the help pinned: it stays when the pointer leaves; a second click closes it', async () => {
        const button = mount();
        pointer(button, 'pointerenter', 'mouse');
        mouseClick(button);
        expect(body()?.textContent).toBe(HELP);
        pointer(button, 'pointerleave', 'mouse');
        await advance(HOVER_DELAY_MS * 2);
        expect(body(), 'pinned').not.toBeNull();
        pointer(button, 'pointerenter', 'mouse');
        mouseClick(button);
        expect(body()).toBeNull();
    });

    it('a resting mouse opens it, and it goes when the pointer leaves', async () => {
        const button = mount();
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS - 1);
        expect(body()).toBeNull();
        await advance(1);
        expect(body()?.textContent).toBe(HELP);
        pointer(button, 'pointerleave', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(body()).toBeNull();
    });

    it('Enter and Space (a click with detail 0) open it and close it again', () => {
        const button = mount();
        clickAt(button, 0);
        expect(body()?.textContent).toBe(HELP);
        clickAt(button, 0);
        expect(body()).toBeNull();
    });

    it('Escape closes it and stops the key: a help the user asked for is a layer', () => {
        const button = mount();
        clickAt(button, 0);
        expect(body(), 'barrier').not.toBeNull();
        expect(escapeHeard(button)).toBe(false);
        expect(body()).toBeNull();
        expect(escapeHeard(button), 'closed, the next Escape goes on').toBe(true);
    });

    it('a help a resting mouse opened: Escape closes it and the key goes on', async () => {
        const button = mount();
        pointer(button, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(body(), 'barrier').not.toBeNull();
        expect(escapeHeard(button)).toBe(true);
        expect(body()).toBeNull();
    });
});

describe('ExplainLabel — a finger', () => {
    it('a tap opens at its release, never at the touch; a second tap closes', () => {
        const button = mount();
        pointer(button, 'pointerdown', 'touch');
        button.dispatchEvent(new Event('touchstart', {bubbles: true}));
        flushSync();
        expect(body(), 'nothing at the touch').toBeNull();
        pointer(button, 'pointerup', 'touch');
        clickAt(button);
        expect(body()?.textContent).toBe(HELP);

        pointer(button, 'pointerdown', 'touch');
        pointer(button, 'pointerup', 'touch');
        clickAt(button);
        expect(body(), 'the second tap closes, and its release does not reopen').toBeNull();
    });

    it('a finger that moves over 10 px opens nothing, even held 500 ms', async () => {
        const button = mount();
        pointer(button, 'pointerdown', 'touch', 10, 10);
        pointer(button, 'pointermove', 'touch', 10, 10 + MOVE_TOLERANCE_PX + 1);
        await advance(LONG_PRESS_MS * 2);
        pointer(button, 'pointerup', 'touch');
        expect(body()).toBeNull();
    });

    it('without a guide, a long press shows the help, and its release’s click does not close it', async () => {
        const open = vi.spyOn(window, 'open').mockImplementation(() => null);
        const button = mount();
        pointer(button, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS);
        expect(body()?.textContent).toBe(HELP);
        pointer(button, 'pointerup', 'touch');
        expect(clickAt(button), 'the click is dropped').toBe(false);
        expect(body()).not.toBeNull();
        expect(open).not.toHaveBeenCalled();
    });
});

describe('ExplainLabel — the guide', () => {
    it('a long press opens the guide once, in a new tab with noopener; no help, and the click is dropped', async () => {
        const open = vi.spyOn(window, 'open').mockImplementation(() => null);
        const button = mount({guideHref: GUIDE});
        pointer(button, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS - 1);
        expect(open).not.toHaveBeenCalled();
        await advance(1);
        expect(open).toHaveBeenCalledExactlyOnceWith(GUIDE, '_blank', 'noopener,noreferrer');
        expect(body()).toBeNull();
        pointer(button, 'pointerup', 'touch');
        expect(clickAt(button)).toBe(false);
        expect(body(), 'the release opened no help').toBeNull();
        expect(open).toHaveBeenCalledTimes(1);
    });

    it('Shift+Enter opens the guide, announced by aria-keyshortcuts; Enter alone does not', () => {
        const open = vi.spyOn(window, 'open').mockImplementation(() => null);
        const button = mount({guideHref: GUIDE});
        expect(button).toHaveAttribute('aria-keyshortcuts', 'Shift+Enter');
        const plain = new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true});
        button.dispatchEvent(plain);
        expect(plain.defaultPrevented).toBe(false);
        expect(open).not.toHaveBeenCalled();
        const shifted = new KeyboardEvent('keydown', {key: 'Enter', shiftKey: true, bubbles: true, cancelable: true});
        button.dispatchEvent(shifted);
        expect(shifted.defaultPrevented).toBe(true);
        expect(open).toHaveBeenCalledExactlyOnceWith(GUIDE, '_blank', 'noopener,noreferrer');
    });

    it('the bubble ends with the link, its words common.guide; the body is a group named by the text', () => {
        const open = vi.spyOn(window, 'open').mockImplementation(() => null);
        const button = mount({guideHref: GUIDE});
        mouseClick(button);
        const tip = body()!;
        expect(tip).toHaveAttribute('role', 'group');
        expect(tip).toHaveAttribute('aria-label', TEXT);
        const link = within(tip).getByTestId('tip-guide-link');
        expect(link).toHaveAttribute('href', GUIDE);
        expect(link.textContent).toBe(`${get(_)('common.guide')} ↗`);
        expect(lines()[0]).toBe(HELP);
        expect(clickAt(link)).toBe(false);
        expect(open).toHaveBeenCalledExactlyOnceWith(GUIDE, '_blank', 'noopener,noreferrer');
    });

    it('without a guide: no link, no shortcut', () => {
        const button = mount();
        expect(button).not.toHaveAttribute('aria-keyshortcuts');
        mouseClick(button);
        expect(screen.queryByTestId('tip-guide-link')).toBeNull();
        expect(body()).toHaveAttribute('role', 'tooltip');
    });
});

describe('ExplainLabel — the bubble’s first line', () => {
    function cut(button: HTMLElement, scrollWidth: number, clientWidth: number) {
        const shown = button.querySelector<HTMLElement>('[data-explain-text]')!;
        Object.defineProperty(shown, 'scrollWidth', {configurable: true, value: scrollWidth});
        Object.defineProperty(shown, 'clientWidth', {configurable: true, value: clientWidth});
    }

    it('a text in view: the help alone, no name line', () => {
        mouseClick(mount());
        expect(body()?.querySelector('strong')).toBeNull();
        expect(lines()).toEqual([HELP]);
    });

    it('a symbol: always the name first, in bold', () => {
        mouseClick(mount({text: '12↓', name: 'Downloaded: 12'}));
        expect(body()?.querySelector('strong')?.textContent).toBe('Downloaded: 12');
        expect(lines()).toEqual(['Downloaded: 12', HELP]);
    });

    it('a truncated text that is cut: the name first', () => {
        const button = mount({truncate: true});
        cut(button, 240, 96);
        mouseClick(button);
        expect(lines()).toEqual([TEXT, HELP]);
    });

    it('a truncated text that fits: the help alone (measured at opening)', () => {
        const button = mount({truncate: true});
        cut(button, 96, 96);
        mouseClick(button);
        expect(lines()).toEqual([HELP]);
        mouseClick(button);
        expect(body(), 'closed').toBeNull();
        // The same label, cut now (a narrower cell): the next opening measures again.
        cut(button, 240, 96);
        mouseClick(button);
        expect(lines()).toEqual([TEXT, HELP]);
    });
});

describe('ExplainLabel — maths', () => {
    beforeAll(() => loadKatex()); // KaTeX comes with the first formula (FS-A2): here it has arrived

    it('a formula in the help is typeset, never shown raw', () => {
        mouseClick(mount({help: 'Ratio $\\frac{x}{z}$ per year', math: true}));
        expect(body()?.querySelector('.katex')).not.toBeNull();
        expect(body()?.textContent).not.toContain('$');
    });
});

describe('ExplainLabel — a formula’s description', () => {
    beforeAll(() => loadKatex());

    it('a screen reader hears the formula as words, not its TeX source', () => {
        const button = mount({help: 'Ratio $\\frac{x}{z}$ per year', math: true});
        expect(button).toHaveAccessibleDescription(/^Ratio .* per year$/);
        expect(button).not.toHaveAccessibleDescription(/\$|\\frac/);
    });
});
