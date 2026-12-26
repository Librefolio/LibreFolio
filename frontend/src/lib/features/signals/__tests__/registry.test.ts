import {beforeAll, describe, expect, it} from 'vitest';

import {setupI18n} from '$test/component';
import {AssetComparisonSignal} from '../AssetComparisonSignal';
import {DEFAULT_SIGNAL_COLORS, type SignalDefinition} from '../ChartSignal';
import {LinearSignal} from '../LinearSignal';
import {createSignal, createSignalConfig, getLocalSignalDefinitions, signalFromConfig} from '../registry';

/**
 * Registry behaviour: instance creation, default params, and palette assignment.
 *
 * `localSignalRegression.test.ts` already pins *which* signals are registered.
 * This file pins what the registry *does* with them — the part every "add a
 * signal" click goes through and that no test reached before.
 *
 * The colours are the designer's twenty positions, taken in order (round 5,
 * GR-D8); which position is free and what a saved hex counts as is pinned in
 * `signalColour.svelte.test.ts`. Here: what the two factories hand a new signal.
 */

const [BLUE, CORAL, ORCHID, GOLD] = DEFAULT_SIGNAL_COLORS;

/**
 * A benchmark's label is a catalogue message (T-EN2), and svelte-i18n throws when it formats one before it is
 * initialised: boot it in English, the app's fallback, for the label pinned below.
 */
beforeAll(async () => {
    await setupI18n('en');
});

function definitionFor(type: string): SignalDefinition {
    const definition = getLocalSignalDefinitions().find((candidate) => candidate.type === type);
    if (!definition) throw new Error(`local definition '${type}' is missing`);
    return definition;
}

describe('registry — palette assignment', () => {
    it('takes the position of the count of signals when no colour is in use', () => {
        // Position `existingCount`, from 0, around the twenty of the list.
        expect(createSignal('linear', 0)?.style.color).toBe(BLUE);
        expect(createSignal('linear', 2)?.style.color).toBe(ORCHID);
        expect(createSignal('linear', 20)?.style.color).toBe(BLUE);
        expect(createSignal('linear', 21)?.style.color).toBe(CORAL);
    });

    it('takes the first free position in order once colours are in use', () => {
        expect(createSignal('linear', 0, [BLUE])?.style.color).toBe(CORAL);
        expect(createSignal('linear', 0, [BLUE, ORCHID])?.style.color, 'the gap comes first').toBe(CORAL);
        expect(createSignal('linear', 0, [BLUE, CORAL, ORCHID])?.style.color).toBe(GOLD);
    });

    it('ignores existingCount as soon as a used colour is supplied', () => {
        // The two rules are exclusive: a non-empty usedColors list wins outright.
        expect(createSignal('linear', 7, [BLUE])?.style.color).toBe(CORAL);
    });

    it('gives a backend definition the same colour as a local one', () => {
        const backend: SignalDefinition = {type: 'sma', displayName: 'SMA', icon: 'activity', category: 'indicator', paramDescriptors: [], source: 'backend', visualComponents: []};
        expect(createSignalConfig(backend, 0, [BLUE]).style.color).toBe(CORAL);
    });
});

describe('registry — createSignal', () => {
    it('returns null for a type the registry does not know', () => {
        expect(createSignal('ema', 0)).toBeNull();
    });

    it('builds an instance seeded with every declared default param', () => {
        const signal = createSignal('sine', 0);

        // Defaults come from the class descriptors: amplitude 15, period 45, offset 0.
        expect(signal).toBeInstanceOf(Object);
        expect(signal?.params).toEqual({amplitude: 15, period: 45, offset: 0});
        expect(signal?.getLabel()).toBe('Sine ±15% / 45d');
    });

    it('gives benchmarks a dashed line and comparisons a solid one', () => {
        expect(createSignal('linear', 0)?.style.lineType).toBe('dashed');
        expect(createSignal('compound', 0)?.style.lineType).toBe('dashed');
        expect(createSignal('sine', 0)?.style.lineType).toBe('dashed');
        expect(createSignal('fx-pair', 0)?.style.lineType).toBe('solid');
        expect(createSignal('asset-comparison', 0)?.style.lineType).toBe('solid');
    });

    it('draws asset comparison thicker than every other local signal', () => {
        expect(createSignal('asset-comparison', 0)?.style.lineWidth).toBe(2);
        expect(createSignal('fx-pair', 0)?.style.lineWidth).toBe(1);
        expect(createSignal('linear', 0)?.style.lineWidth).toBe(1);
    });

    it('leaves both endpoint markers off and gives each instance its own id', () => {
        const first = createSignal('linear', 0);
        const second = createSignal('linear', 1);

        expect(first?.style.markerStart).toBeNull();
        expect(first?.style.markerEnd).toBeNull();
        expect(first?.id).not.toBe(second?.id);
        expect(first?.id).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i);
    });
});

describe('registry — createSignalConfig', () => {
    it('routes a local definition through its class, keeping the class defaults', () => {
        const config = createSignalConfig(definitionFor('asset-comparison'), 0);

        // lineWidth 2 is only reachable via AssetComparisonSignal's own rule; the
        // generic fallback below hands out 1 for everything.
        expect(config.signalType).toBe('asset-comparison');
        expect(config.style.lineWidth).toBe(2);
        expect(config.params).toEqual({assetId: ''});
    });

    it('drops the transient _resolvedData key when serialising a local signal', () => {
        const config = createSignalConfig(definitionFor('fx-pair'), 0);

        expect(config.params).toEqual({pairSlug: ''});
        expect(config.params).not.toHaveProperty('_resolvedData');
    });

    it('falls back to the generic shape when a local definition has no class', () => {
        const orphan: SignalDefinition = {
            ...definitionFor('asset-comparison'),
            type: 'asset-comparison-v2',
        };
        const config = createSignalConfig(orphan, 0);

        // Same source and same descriptors, but no constructor behind the type:
        // the config still comes out usable, on the generic width instead of 2.
        expect(config.signalType).toBe('asset-comparison-v2');
        expect(config.style.lineWidth).toBe(1);
        expect(config.params).toEqual({assetId: ''});
    });

    it('picks the line pattern from the category on the generic path', () => {
        const base = definitionFor('linear');
        const patternFor = (category: SignalDefinition['category']) => createSignalConfig({...base, type: `probe-${category}`, source: 'backend', category}, 0).style.lineType;

        expect(patternFor('indicator')).toBe('dotted');
        expect(patternFor('benchmark')).toBe('dashed');
        expect(patternFor('comparison')).toBe('solid');
        expect(patternFor('measure')).toBe('solid');
    });

    it('omits params whose descriptor declares no default', () => {
        const definition: SignalDefinition = {
            ...definitionFor('linear'),
            type: 'probe-partial-defaults',
            source: 'backend',
            paramDescriptors: [
                {key: 'period', label: 'Period', type: 'number', default: 14},
                {key: 'source', label: 'Source', type: 'string', default: undefined},
            ],
        };

        expect(createSignalConfig(definition, 0).params).toEqual({period: 14});
    });

    it('honours the palette rules on the generic path too', () => {
        const definition: SignalDefinition = {...definitionFor('linear'), type: 'probe-colour', source: 'backend'};

        expect(createSignalConfig(definition, 1).style.color).toBe(CORAL);
        expect(createSignalConfig(definition, 0, [BLUE]).style.color).toBe(CORAL);
    });
});

describe('registry — signalFromConfig', () => {
    it('rebuilds the declared class and preserves id, style and params', () => {
        const created = createSignal('linear', 0);
        const restored = signalFromConfig(created!.toConfig());

        expect(restored).toBeInstanceOf(LinearSignal);
        expect(restored?.id).toBe(created!.id);
        expect(restored?.params).toEqual({annualRate: 2, offset: 0});
        expect(restored?.style).toEqual(created!.style);
    });

    it('restores an asset comparison without its injected runtime data', () => {
        const signal = new AssetComparisonSignal('asset-7', {color: BLUE, lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null}, {assetId: '7', _assetDisplayName: 'Acme', _resolvedData: [{date: '2026-01-01', value: 10}]});
        const restored = signalFromConfig(signal.toConfig());

        expect(restored).toBeInstanceOf(AssetComparisonSignal);
        expect(restored?.params).toEqual({assetId: '7', _assetDisplayName: 'Acme'});
        expect(restored?.getLabel()).toBe('Acme');
    });
});
