// @vitest-environment jsdom
/**
 * TweenedValue — the reader's reduced motion (D-24, 01/12/2026). A value that changes travels to its new figure; when
 * the system asks for less motion, it jumps there. Read at each change (`prefersReducedMotion`).
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import {cleanup, render, screen} from '$test/component';

import TweenedValue from './TweenedValue.svelte';

afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
});

function reducedMotion(reduce: boolean): void {
    vi.stubGlobal('matchMedia', (query: string) => ({matches: reduce && query.includes('reduce'), media: query, addEventListener: () => {}, removeEventListener: () => {}}));
}

async function changedOnce(reduce: boolean): Promise<string> {
    reducedMotion(reduce);
    const {rerender} = render(TweenedValue, {props: {value: 10, format: (value: number) => value.toFixed(2), duration: 600}});
    await new Promise((resolve) => setTimeout(resolve, 700));
    await rerender({value: 20, format: (value: number) => value.toFixed(2), duration: 600});
    await tick();
    return document.body.textContent?.trim() ?? '';
}

describe('TweenedValue and reduced motion', () => {
    it('travels to a new value by default: right after the change it is not there yet', async () => {
        expect(await changedOnce(false)).not.toBe('20.00');
    });

    it('jumps to a new value when the reader asked for less motion', async () => {
        expect(await changedOnce(true)).toBe('20.00');
        expect(screen.getByText('20.00')).toBeInTheDocument();
    });
});
