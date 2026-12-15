/**
 * pageSignalHelpers.ts — what the asset and FX pages share about saved signals.
 *
 * The four «twin» pages (asset list and detail, FX list and pair) each decide the same three things; they are decided
 * here once. Pure: a page passes in what it holds, nothing here reads a store.
 *
 * @module features/signals/pageSignalHelpers
 */

import {CALENDAR_RETURN_PRESETS, calendarReturnWindowDays, type CalendarReturnPresetKey, type CalendarReturnWindowSelection, type CalendarReturnWindowUnit} from '$lib/components/charts/calendarReturnWindow';
import {buildBackendSignalRequestPlan} from './requestBuilder';
import type {SignalConfig, SignalDefinition} from './ChartSignal';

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
