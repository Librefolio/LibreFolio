// @vitest-environment jsdom
/**
 * AllocationDimensionSelect — Sector, Area, Type, Asset: four buttons with an icon each, at every width (86 ICONE, developer
 * 02/12). The name goes beside the icon while the four fit in their room, measured: jsdom lays nothing out, so here the names
 * show and the fold itself is pinned in the E2E (`allocation-tab`, 375 and 430 px). What is pinned here: the icon, the name a
 * reader hears, the ids, the click, and that the phone's select is gone.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import {_} from '$lib/i18n';
import AllocationDimensionSelect from './AllocationDimensionSelect.svelte';
import {DIMENSION_FACE} from './dimensionFace';

const DIMENSIONS = ['sector', 'geography', 'type', 'asset'] as const;

beforeAll(async () => {
    await setupI18n();
});
afterEach(cleanup);

describe('the dimension buttons (86 ICONE)', () => {
    it('are four buttons, the chosen one pressed, and a click asks for that dimension', async () => {
        const onchange = vi.fn();
        render(AllocationDimensionSelect, {value: 'sector', onchange, testId: 'd'});
        expect(DIMENSIONS.map((id) => screen.getByTestId(`d-${id}`).getAttribute('aria-pressed'))).toEqual(['true', 'false', 'false', 'false']);
        await fireEvent.click(screen.getByTestId('d-geography'));
        expect(onchange).toHaveBeenCalledWith('geography');
    });

    it('are the same on a phone: no select any more', () => {
        render(AllocationDimensionSelect, {value: 'type', onchange: vi.fn(), testId: 'd'});
        expect(screen.queryByTestId('d-select-button')).toBeNull();
        for (const id of DIMENSIONS) expect(screen.getByTestId(`d-${id}`)).toBeInTheDocument();
    });

    it('each carries its icon and names its dimension for a reader, the name the word would show', () => {
        render(AllocationDimensionSelect, {value: 'sector', onchange: vi.fn(), testId: 'd'});
        const t = get(_);
        for (const id of DIMENSIONS) {
            const button = screen.getByTestId(`d-${id}`);
            expect(button.querySelector('svg'), `${id}: an icon`).not.toBeNull();
            expect(button.getAttribute('aria-label'), `${id}: the name of its dimension`).toBe(t(DIMENSION_FACE[id].labelKey));
        }
    });

    it('a different icon for each dimension', () => {
        expect(new Set(DIMENSIONS.map((id) => DIMENSION_FACE[id].icon)).size).toBe(DIMENSIONS.length);
    });

    it('publishes whether the names show, and the measuring copy adds no second button', () => {
        render(AllocationDimensionSelect, {value: 'sector', onchange: vi.fn(), testId: 'd'});
        // Nothing is laid out here: the names show (what a first frame does too).
        expect(screen.getByTestId('d-room')).toHaveAttribute('data-labels', 'shown');
        expect(screen.getAllByTestId('d-sector')).toHaveLength(1);
        expect(screen.getAllByRole('button', {pressed: true}), 'the hidden copy is out of reach').toHaveLength(1);
    });
});
