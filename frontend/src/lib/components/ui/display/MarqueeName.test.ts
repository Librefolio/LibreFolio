// @vitest-environment jsdom
/**
 * MarqueeName (C21 of project 85, 67 BTN-1): the name in a `title` only while it is not all in view. The measure is the
 * still container (the span whose box stays put while the text scrolls inside it), never the moving text: its
 * `scrollWidth` against its `clientWidth`. jsdom lays nothing out, so the two widths are stubbed.
 */
import {afterEach, describe, expect, it} from 'vitest';
import {cleanup, render, screen} from '$test/component';
import MarqueeName from './MarqueeName.svelte';

const NAME = 'Cash · A broker with a long name · EUR';

function widths(scroll: number, client: number): () => void {
    const proto = HTMLElement.prototype;
    const saved = [Object.getOwnPropertyDescriptor(proto, 'scrollWidth'), Object.getOwnPropertyDescriptor(proto, 'clientWidth')];
    Object.defineProperty(proto, 'scrollWidth', {configurable: true, get: () => scroll});
    Object.defineProperty(proto, 'clientWidth', {configurable: true, get: () => client});
    return () => {
        for (const [key, descriptor] of [
            ['scrollWidth', saved[0]],
            ['clientWidth', saved[1]],
        ] as const) {
            if (descriptor) Object.defineProperty(proto, key, descriptor);
            else delete (proto as unknown as Record<string, unknown>)[key];
        }
    };
}

let restore: (() => void) | null = null;
afterEach(() => {
    restore?.();
    restore = null;
    cleanup();
});

describe('MarqueeName', () => {
    it('a name cut by its container carries the whole name in its title', () => {
        restore = widths(240, 120);
        render(MarqueeName, {text: NAME});
        expect(screen.getByText(NAME)).toHaveAttribute('title', NAME);
    });

    it('a name all in view has no title: nothing more to show', () => {
        restore = widths(120, 120);
        render(MarqueeName, {text: NAME});
        expect(screen.getByText(NAME)).not.toHaveAttribute('title');
    });
});
