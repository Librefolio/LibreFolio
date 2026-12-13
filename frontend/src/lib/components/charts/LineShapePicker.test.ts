// @vitest-environment jsdom
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import LineShapePicker from './LineShapePicker.svelte';

beforeAll(async () => {
    await setupI18n();
});

describe('LineShapePicker (Y2 FB-3)', () => {
    it('offers the three shapes and marks the one in force', () => {
        render(LineShapePicker, {value: 'steps', onchange: vi.fn()});
        expect(screen.getByTestId('line-shape')).toHaveAttribute('data-value', 'steps');
        expect(screen.getByTestId('line-shape-segments')).toHaveAttribute('aria-pressed', 'false');
        expect(screen.getByTestId('line-shape-steps')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('line-shape-spline')).toHaveAttribute('aria-pressed', 'false');
    });

    it('is controlled: a click calls onchange with the shape and does not move the mark itself', async () => {
        const onchange = vi.fn();
        render(LineShapePicker, {value: 'segments', onchange});
        await fireEvent.click(screen.getByTestId('line-shape-spline'));
        expect(onchange).toHaveBeenCalledExactlyOnceWith('spline');
        expect(screen.getByTestId('line-shape-segments')).toHaveAttribute('aria-pressed', 'true');
    });

    it('takes a test id prefix of the page that uses it', () => {
        render(LineShapePicker, {value: 'segments', onchange: vi.fn(), testIdPrefix: 'preference-line-shape-picker'});
        expect(screen.getByTestId('preference-line-shape-picker-steps')).toBeInTheDocument();
    });

    // 85 BTN-3: off, each button is natively disabled, so a browser sends it no click. jsdom dispatches a click to a
    // disabled button anyway (and Svelte's delegated handler runs), so a click here would test jsdom, not the picker: the
    // contract is the native attribute.
    it('does not answer a click when disabled: every button is natively disabled', () => {
        render(LineShapePicker, {value: 'segments', onchange: vi.fn(), disabled: true});
        for (const shape of ['segments', 'steps', 'spline']) expect(screen.getByTestId(`line-shape-${shape}`)).toHaveAttribute('disabled');
    });
});

/**
 * 85 BTN-3: the picker is a ButtonGroup of pressed standard Buttons. The group is named `chartSettings.lineShape`, each
 * shape by its catalogue word; off, each button is natively disabled (no pointer-events trick on the group).
 */
describe('LineShapePicker — a group of pressed Buttons (85 BTN-3)', () => {
    const SHAPES = [
        ['segments', 'chartSettings.lineShapeSegments'],
        ['steps', 'chartSettings.lineShapeSteps'],
        ['spline', 'chartSettings.lineShapeSpline'],
    ] as const;

    it('a group named after the line shape, each button named by its shape', () => {
        render(LineShapePicker, {value: 'spline', onchange: vi.fn()});
        const group = screen.getByRole('group', {name: get(_)('chartSettings.lineShape')});
        expect(group).toHaveAttribute('data-testid', 'line-shape');
        for (const [shape, key] of SHAPES) {
            const button = within(group).getByTestId(`line-shape-${shape}`);
            expect(button.tagName).toBe('BUTTON');
            expect(button).toHaveAccessibleName(get(_)(key));
            expect(button).toHaveAttribute('aria-pressed', shape === 'spline' ? 'true' : 'false');
        }
    });

    it('disabled: every button natively disabled, the group itself takes no pointer-events or opacity trick', () => {
        render(LineShapePicker, {value: 'segments', onchange: vi.fn(), disabled: true});
        const group = screen.getByTestId('line-shape');
        for (const [shape] of SHAPES) expect(screen.getByTestId(`line-shape-${shape}`)).toBeDisabled();
        expect(group.className).not.toMatch(/pointer-events-none|opacity-40/);
    });

    it('enabled: no button is disabled, and a click on the one pressed calls onchange with it too', async () => {
        const onchange = vi.fn();
        render(LineShapePicker, {value: 'segments', onchange});
        for (const [shape] of SHAPES) expect(screen.getByTestId(`line-shape-${shape}`)).toBeEnabled();
        await fireEvent.click(screen.getByTestId('line-shape-segments'));
        expect(onchange).toHaveBeenCalledExactlyOnceWith('segments');
    });
});
