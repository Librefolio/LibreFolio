// @vitest-environment jsdom
/**
 * scrollOnOverflow — the marquee and the system's «reduce motion» preference.
 *
 * A text wider than its box is marked `data-overflowing` and, after a pause, scrolls by itself. With
 * `prefers-reduced-motion: reduce` it keeps the mark and never moves.
 *
 * jsdom has no layout: the node is given its widths. The clock and the animation frames are Vitest's fake ones.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {attachOverflowMarqueeToDescendants, scrollOnOverflow} from './scrollOnOverflow';

/**
 * The preference, installed before the imports: one stable MediaQueryList-like object per query, `matches` read live,
 * so whoever holds on to the list, at import time or later, sees what the case set.
 */
const motion = vi.hoisted(() => {
    const state = {reduced: false};
    const lists = new Map<string, MediaQueryList>();
    window.matchMedia = (query: string): MediaQueryList => {
        let list = lists.get(query);
        if (!list) {
            list = Object.defineProperties(new EventTarget(), {
                media: {value: query},
                matches: {get: () => query === '(prefers-reduced-motion: reduce)' && state.reduced},
                onchange: {value: null, writable: true},
                addListener: {value: () => {}},
                removeListener: {value: () => {}},
            }) as MediaQueryList;
            lists.set(query, list);
        }
        return list;
    };
    return state;
});

/** A single line of text, 300 px wide in a box of 100 px. */
function overflowingNode(): HTMLElement {
    const node = document.createElement('span');
    node.textContent = 'a name far longer than its box';
    Object.defineProperties(node, {
        scrollWidth: {value: 300},
        clientWidth: {value: 100},
        scrollLeft: {value: 0, writable: true},
    });
    document.body.appendChild(node);
    return node;
}

/** Well past the 2 s pause before the first scroll, short of the end of the 200 px of overflow (about 7 s). */
const PAST_THE_START_MS = 3000;

let marquee: {destroy: () => void} | undefined;

beforeEach(() => {
    motion.reduced = false;
    vi.useFakeTimers();
    vi.stubGlobal(
        'ResizeObserver',
        class {
            observe() {}
            unobserve() {}
            disconnect() {}
        },
    );
});

afterEach(() => {
    marquee?.destroy();
    marquee = undefined;
    document.body.replaceChildren();
    vi.useRealTimers();
    vi.unstubAllGlobals();
});

/** `data-scrolling` marks the text on the move: the shared classes show the ellipsis only without it, since a browser hides
 * what scrolls past an ellipsis. */
describe('scrollOnOverflow — the ellipsis mark', () => {
    it('shows the ellipsis at rest and drops it only while the text moves', () => {
        const node = overflowingNode();

        marquee = scrollOnOverflow(node);

        expect(node.hasAttribute('data-scrolling')).toBe(false);
        vi.advanceTimersByTime(PAST_THE_START_MS);
        expect(node.getAttribute('data-scrolling')).toBe('true');
        // Past the end (about 7 s of travel), the pause there and the jump back: at rest again, with the ellipsis.
        vi.advanceTimersByTime(7_600);
        expect(node.scrollLeft).toBe(0);
        expect(node.hasAttribute('data-scrolling')).toBe(false);
    });

    it('marks a name inside a table cell built as HTML the same way', () => {
        const cell = document.createElement('div');
        const name = overflowingNode();
        name.className = 'overflow-scroll-marquee';
        cell.append(name);

        const detach = attachOverflowMarqueeToDescendants(cell);

        expect(name.hasAttribute('data-scrolling')).toBe(false);
        vi.advanceTimersByTime(PAST_THE_START_MS);
        expect(name.getAttribute('data-scrolling')).toBe('true');
        detach();
        expect(name.hasAttribute('data-scrolling'), 'a detached name rests with its ellipsis').toBe(false);
    });

    it('keeps the ellipsis under prefers-reduced-motion: reduce', () => {
        motion.reduced = true;
        const node = overflowingNode();

        marquee = scrollOnOverflow(node);
        vi.advanceTimersByTime(PAST_THE_START_MS);

        expect(node.hasAttribute('data-scrolling')).toBe(false);
    });
});

describe('scrollOnOverflow — reduce motion', () => {
    it('scrolls an overflowing text after its pause when no preference is set', () => {
        const node = overflowingNode();

        marquee = scrollOnOverflow(node);

        expect(node.getAttribute('data-overflowing')).toBe('true');
        expect(vi.getTimerCount()).toBeGreaterThan(0);
        vi.advanceTimersByTime(PAST_THE_START_MS);
        expect(node.scrollLeft).toBeGreaterThan(0);
    });

    it('marks it and schedules no scroll under prefers-reduced-motion: reduce', () => {
        motion.reduced = true;
        const node = overflowingNode();

        marquee = scrollOnOverflow(node);

        expect(node.getAttribute('data-overflowing')).toBe('true');
        expect(vi.getTimerCount()).toBe(0);
        vi.advanceTimersByTime(PAST_THE_START_MS);
        expect(node.scrollLeft).toBe(0);
    });
});
