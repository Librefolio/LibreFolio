// @vitest-environment jsdom
/**
 * SignalVisualLegend — the colour of an indicator's parts and slices (round 5, GR-D8).
 *
 * A saved colour (the signal's, a part's, a slice's) that is a proposed one shows with the value of the theme in use; a
 * part that takes a role colour keeps it, even where it equals an old proposed colour (the dark warning is the old amber);
 * an edit writes the saved hex back, never the one shown.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import type {SignalConfig, SignalDefinition, SignalStyle} from '$lib/features/signals';
import SignalVisualLegend from './SignalVisualLegend.svelte';

const tr = (key: string) => get(_)(key);
const style = (color: string): SignalStyle => ({color, lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null});

const DEFINITION: SignalDefinition = {
    type: 'backend-signal',
    displayName: 'Backend signal',
    icon: 'activity',
    category: 'indicator',
    paramDescriptors: [],
    source: 'backend',
    visualComponents: [
        {key: 'macd', labelKey: 'signals.macd', kind: 'line', aggregationProfile: 'last_with_range', style: {colorRole: 'primary', lineWidthDelta: 0, opacity: 1, fillOpacity: 0.2}, fullyPartitioned: false},
        {key: 'signal', labelKey: 'signals.signal', kind: 'line', aggregationProfile: 'last_with_range', style: {colorRole: 'secondary', lineWidthDelta: 0, opacity: 1, fillOpacity: 0.2}, fullyPartitioned: false},
    ],
};

function config(extra: Partial<SignalConfig> = {}): SignalConfig {
    return {id: 's', signalType: 'backend-signal', params: {}, style: style('#3b82f6'), ...extra};
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => document.documentElement.classList.remove('dark'));

const part = (key: string) => screen.getByTestId(`signal-component-style-${key}`);
const picker = (key: string) => part(key).querySelector<HTMLInputElement>('input[type="color"]');
const stroke = (key: string) => part(key).querySelector('svg line')?.getAttribute('stroke');

function mount(signal: SignalConfig) {
    const oncomponentstylechange = vi.fn();
    render(SignalVisualLegend, {definition: DEFINITION, signalName: 'Backend', config: signal, oncomponentstylechange});
    return {oncomponentstylechange};
}

describe('SignalVisualLegend — colours in the theme in use', () => {
    it('shows the light values in light', () => {
        mount(config());
        expect(picker('macd')?.value).toBe('#1a5bb8');
        expect(stroke('macd')).toBe('#1A5BB8');
    });

    it('shows the dark value of the saved colour, and leaves the role colour of another part alone', () => {
        document.documentElement.classList.add('dark');
        mount(config());
        expect(picker('macd')?.value, 'the old blue, position 1').toBe('#64a0f8');
        expect(stroke('macd')).toBe('#64A0F8');
        // The secondary part takes the dark --lf-warning, #f59e0b: the old amber, and a role, so it stays.
        expect(picker('signal')?.value).toBe('#f59e0b');
        expect(stroke('signal')).toBe('#f59e0b');
    });

    it('shows a part’s own saved colour with the theme’s value, the old amber too', () => {
        document.documentElement.classList.add('dark');
        mount(config({componentStyles: {signal: style('#f59e0b')}}));
        expect(picker('signal')?.value).toBe('#e6c65a');
    });

    it('writes back the saved colour, not the shown one, when another choice changes', async () => {
        document.documentElement.classList.add('dark');
        const {oncomponentstylechange} = mount(config());
        await fireEvent.click(within(part('macd')).getByRole('button', {name: tr('chartSettings.style.lineType')}));
        const widths = within(screen.getByTestId('signal-style-popover')).getByRole('radiogroup', {name: tr('chartSettings.style.width')});
        await fireEvent.click(within(widths).getAllByRole('radio')[3]);

        expect(oncomponentstylechange).toHaveBeenCalledExactlyOnceWith('macd', expect.objectContaining({color: '#3b82f6', lineWidth: 4}));
    });
});
