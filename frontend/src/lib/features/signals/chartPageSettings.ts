/**
 * The chart settings handlers the Asset and FX detail pages share (FS-D3): the aesthetics, the shape of the lines, the
 * scale of each axis and the list of signals, each written to the chart's own key in `chartSettingsStore` (`asset-<id>`
 * for an asset, the canonical slug for an FX pair). The two pages differed only in that key.
 *
 * Also `trackWhenAsked`, the busy token of a chart load (N64, Q1): the pages' `trackChartLoad` and
 * `trackComparisonLoad` open one only when the load asked the server, never for one the caches answered.
 */
import {DEFAULT_AXIS_SCALE, getGlobalLineShape, normalizeAxisScaleSettings, setPairSettings, type AxisScaleSettings, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import type {LineShape} from '$lib/components/charts/lineShape';
import type {SignalConfig} from './ChartSignal';

/** What the aesthetics section hands back that a detail page saves (its y-axis fields go through `setAxisScale`). */
export type ChartAestheticsValues = Pick<ChartSettings, 'colorByBaseline' | 'areaFill' | 'gridLines' | 'staleGradient'>;

/** The page's chart, read at each write: a page that switches asset or pair writes the new key. */
export interface ChartPageSettingsSource {
    /** The chart's key in `chartSettingsStore`: `asset-<id>` or the pair's canonical slug. */
    key: () => string;
    /** The chart's settings in force. */
    settings: () => ChartSettings;
    /** The page's signals in force. */
    signals: () => SignalConfig[];
}

export interface ChartPageSettings {
    /** Writes `patch` over the settings in force, the page's signals kept unless the patch carries its own. */
    save(patch: Partial<ChartSettings>): void;
    setAesthetics(values: ChartAestheticsValues): void;
    /** A shape equal to the global one is no override: the chart keeps following the global choice (FB-3). */
    setLineShape(shape: LineShape): void;
    /** `primary:absolute`, `primary:percentage`, or the key of a secondary axis. */
    setAxisScale(key: string, scale: AxisScaleSettings): void;
    /**
     * Saves a new list of signals. The caller passes a copy it no longer changes (`$state.snapshot` of the panel's list):
     * the store keeps its own copy as well.
     */
    saveSignals(signals: SignalConfig[]): void;
}

export function createChartPageSettings(source: ChartPageSettingsSource): ChartPageSettings {
    function save(patch: Partial<ChartSettings>): void {
        setPairSettings(source.key(), {...source.settings(), signals: [...source.signals()], ...patch});
    }

    return {
        save,
        setAesthetics(values) {
            save({colorByBaseline: values.colorByBaseline, areaFill: values.areaFill, gridLines: values.gridLines, staleGradient: values.staleGradient});
        },
        setLineShape(shape) {
            save({lineShape: shape === getGlobalLineShape() ? undefined : shape});
        },
        setAxisScale(key, scale) {
            const normalized = normalizeAxisScaleSettings(scale, DEFAULT_AXIS_SCALE);
            const current = source.settings().axisScales;
            const axisScales = {absolute: {...current.absolute}, percentage: {...current.percentage}, secondary: {...current.secondary}};
            if (key === 'primary:absolute') {
                axisScales.absolute = normalized;
            } else if (key === 'primary:percentage') {
                axisScales.percentage = normalized;
            } else {
                axisScales.secondary[key] = normalized;
            }
            save({axisScales});
        },
        saveSignals(signals) {
            save({signals});
        },
    };
}

type BusyTrack = (label: string, work: () => Promise<void>) => Promise<void>;

/**
 * N64 (Q1): `running` under the page's busy token only when it asked the server; one the caches answered runs without.
 * `askedServer` is read after the load has started, when the load has said whether it asks.
 */
export function trackWhenAsked(label: string, running: Promise<void>, askedServer: () => boolean, track: BusyTrack = (l, work) => pageBusy.track(l, work)): Promise<void> {
    return askedServer() ? track(label, () => running) : running;
}
