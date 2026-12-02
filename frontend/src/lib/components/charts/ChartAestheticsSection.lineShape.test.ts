// @vitest-environment jsdom
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import ChartAestheticsSection from './ChartAestheticsSection.svelte';

/** Y2 FB-3: the line shape is a parameter of the chart's settings where the page keeps one shape per chart (the asset and FX details). */

beforeAll(async () => {
    await setupI18n();
});

describe('ChartAestheticsSection — line shape row (Y2 FB-3)', () => {
    it('is not shown on a page that keeps no shape per chart', () => {
        render(ChartAestheticsSection, {});
        expect(screen.queryByTestId('chart-aesthetic-line-shape-row')).toBeNull();
    });

    it('shows the shape in force and tells the page which one the user picks', async () => {
        const onlineshapechange = vi.fn();
        render(ChartAestheticsSection, {lineShape: 'steps', onlineshapechange});
        expect(screen.getByTestId('chart-aesthetic-line-shape')).toHaveAttribute('data-value', 'steps');
        await fireEvent.click(screen.getByTestId('chart-aesthetic-line-shape-spline'));
        expect(onlineshapechange).toHaveBeenCalledExactlyOnceWith('spline');
    });

    it('badges the row Global while the shape follows the global choice, and only then', async () => {
        const {rerender} = render(ChartAestheticsSection, {lineShape: 'segments', lineShapeFollowsGlobal: true, onlineshapechange: vi.fn()});
        expect(screen.getByTestId('chart-aesthetic-line-shape-badge-global')).toHaveAttribute('data-source', 'global');

        await rerender({lineShape: 'segments', lineShapeFollowsGlobal: false, onlineshapechange: vi.fn()});
        expect(screen.queryByTestId('chart-aesthetic-line-shape-badge-global')).toBeNull();
    });

    it('shows no badge by default', () => {
        render(ChartAestheticsSection, {lineShape: 'steps', onlineshapechange: vi.fn()});
        expect(screen.queryByTestId('chart-aesthetic-line-shape-badge-global')).toBeNull();
    });
});

/** 85 BTN-3: the y-axis scale is a ButtonGroup of pressed Buttons, named `chartSettings.yAxisScale`; a click picks the mode. */
describe('ChartAestheticsSection — the y-axis scale group (85 BTN-3)', () => {
    const MODES = [
        ['auto', 'chartSettings.yAxisAuto'],
        ['include0', 'chartSettings.yAxisInclude0'],
        ['custom', 'common.custom'],
    ] as const;

    it('a group named after the scale, its buttons named by their mode, the one in force pressed', () => {
        render(ChartAestheticsSection, {yAxisMode: 'include0', onchange: vi.fn()});
        const group = screen.getByRole('group', {name: get(_)('chartSettings.yAxisScale')});
        for (const [mode, key] of MODES) {
            const button = within(group).getByTestId(`chart-axis-legacy-${mode}`);
            expect(button).toHaveAccessibleName(get(_)(key));
            expect(button).toHaveAttribute('aria-pressed', mode === 'include0' ? 'true' : 'false');
        }
    });

    it('a click picks the mode, which then reads as pressed', async () => {
        const onchange = vi.fn();
        render(ChartAestheticsSection, {yAxisMode: 'auto', onchange});
        await fireEvent.click(screen.getByTestId('chart-axis-legacy-custom'));
        expect(onchange).toHaveBeenLastCalledWith(expect.objectContaining({yAxisMode: 'custom'}));
        expect(screen.getByTestId('chart-axis-legacy-custom')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('chart-axis-legacy-auto')).toHaveAttribute('aria-pressed', 'false');
    });
});
