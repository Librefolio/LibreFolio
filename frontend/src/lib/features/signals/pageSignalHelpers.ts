/**
 * pageSignalHelpers.ts — what the asset and FX pages share about saved signals.
 *
 * What the four «twin» pages (asset list and detail, FX list and pair) decide alike is decided here once. A page passes in
 * what it holds, nothing here reads a store; `previewBackendSignals` alone asks the server.
 *
 * @module features/signals/pageSignalHelpers
 */

import {zodiosApi} from '$lib/api';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {CALENDAR_RETURN_PRESETS, calendarReturnWindowDays, type CalendarReturnPresetKey, type CalendarReturnWindowSelection, type CalendarReturnWindowUnit} from '$lib/components/charts/calendarReturnWindow';
import {buildBackendSignalRequestPlan} from './requestBuilder';
import {renderBackendResults} from './chartSignalRendering';
import {mapSignalInstanceResults} from './resultMapper';
import type {RenderedSignal, SignalConfig, SignalDefinition, SignalDomain} from './ChartSignal';

/**
 * The identity of what the backend is asked for by these saved signals: two settings with the same fingerprint need no
 * new request, so a change of colour or of a local signal does not reload the page.
 */
export function backendRequestFingerprint(configs: SignalConfig[], definitions: SignalDefinition[]): string {
    return JSON.stringify(
        buildBackendSignalRequestPlan(configs, definitions)
            .requests.map((request) => `${request.signal_code}:${JSON.stringify(request.params ?? {})}`)
            .sort(),
    );
}

/**
 * The translator `formatSignalProblem` takes, over the page's `$t`. Build it where it is used, inside the `$derived` or
 * the function that reads it, so that `$t` is read then and a language change is seen.
 */
export function problemTranslator(translate: (key: string, options?: {values: Record<string, string | number>}) => string): (key: string, values?: Record<string, string | number>) => string {
    return (key, values) => (values ? translate(key, {values}) : translate(key));
}

/** The window after a preset was picked; `null` when nothing changes (unknown preset, or the one already on). */
export function presetWindowSelection(current: CalendarReturnWindowSelection, preset: CalendarReturnPresetKey): CalendarReturnWindowSelection | null {
    if (!CALENDAR_RETURN_PRESETS.some((candidate) => candidate.key === preset)) return null;
    if (current.kind === 'preset' && current.preset === preset) return null;
    return {...current, kind: 'preset', preset};
}

/**
 * The window after a custom length was typed; `null` when it is not a usable length. `changed` says whether the window
 * differs from the current one: it is saved either way (a window typed by hand is chosen), but only a change reloads.
 */
export function customWindowSelection(current: CalendarReturnWindowSelection, customAmount: number, customUnit: CalendarReturnWindowUnit): {selection: CalendarReturnWindowSelection; changed: boolean} | null {
    const selection: CalendarReturnWindowSelection = {...current, kind: 'custom', customAmount, customUnit};
    if (calendarReturnWindowDays(selection) === null) return null;
    return {selection, changed: current.kind !== 'custom' || current.customAmount !== customAmount || current.customUnit !== customUnit};
}

/**
 * The saved backend signals computed over a series the page holds, for the preview of the signal settings. Nothing to
 * compute, or nothing to compute it on: the server is not asked.
 */
export async function previewBackendSignals(input: {
    domain: SignalDomain;
    configs: SignalConfig[];
    definitions: SignalDefinition[];
    definitionsByType: Map<string, SignalDefinition>;
    points: LineDataPoint[];
    viewMode: 'absolute' | 'percentage';
    translate: (key: string) => string;
}): Promise<RenderedSignal[]> {
    const plan = buildBackendSignalRequestPlan(input.configs, input.definitions);
    if (plan.requests.length === 0 || input.points.length === 0) return [];
    const response = await zodiosApi.compute_signal_preview_api_v1_signals_preview_post({
        domain: input.domain,
        points: input.points.map((point) => ({date: point.date, value: point.value})),
        signals: plan.requests,
    });
    const mapped = mapSignalInstanceResults(input.configs, plan, response.signals ?? []);
    return renderBackendResults(input.configs, mapped, input.definitionsByType, input.points, input.viewMode, input.translate);
}
