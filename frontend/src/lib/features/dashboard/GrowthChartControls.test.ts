// @vitest-environment jsdom
/**
 * GrowthChartControls: the buttons the growth chart lays over its plot are readable at rest.
 *
 * A phone has no hover, so what a button looks like at rest is what it looks like. The contrast is computed on the
 * roles the button wears and on the opacity its boxes give it, over the card the chart is drawn on, in both themes.
 *
 * Registered in `front_component_unit` (`scripts/test_runner/_frontend_utility.py`, action `component-unit`).
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {fadedContrast, restingOpacity, roleOf, THEMES, utilityColour} from '$test/roleContrast';
import {cleanup, render, screen, setupI18n} from '$test/component';
import GrowthChartControls from './GrowthChartControls.svelte';

const resolution = {
    currentResolution: '1d' as const,
    availableCandleWidths: ['1W', '1M'] as const,
    candleWidth: '1W' as const,
    candleWidthLabel: (width: string) => width,
    plotLeftPx: 48,
    plotTopPx: 40,
};

const BUTTONS = ['growth-pnl-submode-line', 'growth-pnl-submode-candles', 'growth-pnl-submode-income', 'growth-candle-width-1w', 'growth-candle-width-1m'];

beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => {
    cleanup();
});

describe('GrowthChartControls — readable over the chart, without a hover', () => {
    it('every button, chosen or not, keeps 4.5:1 between its words and its fill, in both themes', () => {
        render(GrowthChartControls, {props: {viewMode: 'pnl', pnlSubmode: 'line', ladderActive: true, resolution, containerWidthPx: 800, selectSubmode: () => {}, selectCandleWidth: () => {}} as never});

        for (const testId of BUTTONS) {
            const button = screen.getByTestId(testId);
            const text = roleOf(button, 'text');
            const fill = roleOf(button, 'bg');
            expect(text, `${testId}: no text role`).toBeDefined();
            expect(fill, `${testId}: no fill role`).toBeDefined();
            for (const theme of THEMES) {
                const ratio = fadedContrast(utilityColour(text!, theme), utilityColour(fill!, theme), utilityColour('card', theme), restingOpacity(button));
                expect(ratio, `${testId}, ${theme}`).toBeGreaterThanOrEqual(4.5);
            }
        }
    });
});
