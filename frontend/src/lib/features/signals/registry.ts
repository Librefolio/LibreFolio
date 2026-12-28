/**
 * Local Signal Registry — Maps comparison and benchmark signal types to constructors.
 * Backend technical indicators use catalog definitions and generic rendering instead.
 */

import {ChartSignal, DEFAULT_SIGNAL_COLORS, type SignalConfig, type SignalDefinition, type SignalStyle} from './ChartSignal';
import {generateUUID} from '$lib/utils/core/uuid';
import {FxPairSignal} from './FxPairSignal';
import {AssetComparisonSignal} from './AssetComparisonSignal';
import {LinearSignal} from './LinearSignal';
import {CompoundSignal} from './CompoundSignal';
import {SineSignal} from './SineSignal';
import {firstFreeSignalColour} from './signalColour';

// Re-export for convenience
export type {SignalConfig};

// ═══════════════════════════════════════════════════════════════════════════════
// REGISTRY MAP: signalType → constructor
// ═══════════════════════════════════════════════════════════════════════════════

// Use `as unknown as typeof ChartSignal` because TS doesn't allow direct
// assignment of concrete subclass constructors to an abstract constructor type.
type SignalConstructor = typeof ChartSignal;

const SIGNAL_REGISTRY = new Map<string, SignalConstructor>([
    [FxPairSignal.signalType, FxPairSignal as unknown as SignalConstructor],
    [AssetComparisonSignal.signalType, AssetComparisonSignal as unknown as SignalConstructor],
    [LinearSignal.signalType, LinearSignal as unknown as SignalConstructor],
    [CompoundSignal.signalType, CompoundSignal as unknown as SignalConstructor],
    [SineSignal.signalType, SineSignal as unknown as SignalConstructor],
]);

// ═══════════════════════════════════════════════════════════════════════════════
// PUBLIC API
// ═══════════════════════════════════════════════════════════════════════════════

export type SignalTypeInfo = SignalDefinition;

const LOCAL_SIGNAL_I18N_KEYS: Record<string, {displayNameKey: string; descriptionKey: string}> = {
    'fx-pair': {
        displayNameKey: 'chartSettings.signals.fxPair',
        descriptionKey: 'chartSettings.signals.fxPairDesc',
    },
    'asset-comparison': {
        displayNameKey: 'chartSettings.signals.assetComparison',
        descriptionKey: 'chartSettings.signals.assetComparisonDesc',
    },
    linear: {
        displayNameKey: 'chartSettings.signals.linear',
        descriptionKey: 'chartSettings.signals.linearDesc',
    },
    compound: {
        displayNameKey: 'chartSettings.signals.compound',
        descriptionKey: 'chartSettings.signals.compoundDesc',
    },
    sine: {
        displayNameKey: 'chartSettings.signals.sine',
        descriptionKey: 'chartSettings.signals.sineDesc',
    },
};

function definitionFromConstructor(Cls: SignalConstructor): SignalDefinition {
    const i18n = LOCAL_SIGNAL_I18N_KEYS[Cls.signalType];
    return {
        type: Cls.signalType,
        displayName: Cls.displayName,
        displayNameKey: i18n?.displayNameKey,
        descriptionKey: i18n?.descriptionKey,
        icon: Cls.icon,
        category: Cls.category,
        paramDescriptors: Cls.paramDescriptors,
        docsPath: Cls.docsPath,
        source: 'local',
        compatibleDomains: ['asset', 'fx'],
    };
}

/** Local-only comparison and benchmark definitions merged with backend catalogs. */
export function getLocalSignalDefinitions(): SignalDefinition[] {
    return [...SIGNAL_REGISTRY.values()].filter((Cls) => Cls.category === 'comparison' || Cls.category === 'benchmark').map(definitionFromConstructor);
}

/** All locally registered signal types. */
export function getRegisteredSignalTypes(): SignalDefinition[] {
    return [...SIGNAL_REGISTRY.values()].map(definitionFromConstructor);
}

/**
 * Create a NEW signal instance with default params and a colour of the signals' list.
 * The colour is the first free position in order (`firstFreeSignalColour`); with none in use, `existingCount`'s.
 * Returns null if signalType is not registered.
 */
export function createSignal(signalType: string, existingCount: number, usedColors: string[] = []): ChartSignal | null {
    const Cls = SIGNAL_REGISTRY.get(signalType);
    if (!Cls) return null;

    const id = generateUUID();
    const defaultWidth = Cls.signalType === 'asset-comparison' ? 2 : 1;
    const defaultLineType: 'solid' | 'dashed' = Cls.category === 'benchmark' ? 'dashed' : 'solid';
    const color = usedColors.length > 0 ? firstFreeSignalColour(usedColors) : DEFAULT_SIGNAL_COLORS[existingCount % DEFAULT_SIGNAL_COLORS.length];
    const style: SignalStyle = {
        color,
        lineWidth: defaultWidth,
        lineType: defaultLineType,
        markerStart: null,
        markerEnd: null,
    };

    const params: Record<string, unknown> = {};
    for (const desc of Cls.paramDescriptors) {
        params[desc.key] = desc.default;
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return new (Cls as any)(id, style, params);
}

export function createSignalConfig(definition: SignalDefinition, existingCount: number, usedColors: string[] = []): SignalConfig {
    if (definition.source === 'local') {
        const localSignal = createSignal(definition.type, existingCount, usedColors);
        if (localSignal) return localSignal.toConfig();
    }

    const color = usedColors.length > 0 ? firstFreeSignalColour(usedColors) : DEFAULT_SIGNAL_COLORS[existingCount % DEFAULT_SIGNAL_COLORS.length];
    const params = Object.fromEntries(definition.paramDescriptors.filter((descriptor) => descriptor.default !== undefined).map((descriptor) => [descriptor.key, descriptor.default]));

    const style: SignalStyle = {
        color,
        lineWidth: 1,
        lineType: definition.category === 'indicator' ? 'dotted' : definition.category === 'benchmark' ? 'dashed' : 'solid',
        markerStart: null,
        markerEnd: null,
    };
    return {
        id: generateUUID(),
        signalType: definition.type,
        params,
        style,
    };
}

/**
 * Recreate a signal instance from a serialized config.
 * Returns null if signalType is not registered.
 */
export function signalFromConfig(config: SignalConfig): ChartSignal | null {
    const Cls = SIGNAL_REGISTRY.get(config.signalType);
    if (!Cls) return null;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return new (Cls as any)(config.id, config.style, config.params);
}
