/**
 * fxDetailCalendarStates.ts — the pure parts of the FX pair page's rolling return (X5-F1): which pairs its signals compare,
 * and the compared lines by the state of their view.
 *
 * @module features/fx/detail/fxDetailCalendarStates
 */

import type {SignalConfig} from '$lib/features/signals';
import type {CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {assetViewStates, byViewState, type ViewsByState} from '$lib/features/signals/detailSignalViews';

/** A pair compared by an `fx-pair` signal, the way its signal shows it. */
export interface FxPairTarget {
    configId: string;
    pairSlug: string;
    inverted: boolean;
}

/** The FX pairs the page's `fx-pair` signals compare, each the way its signal shows it. */
export function fxPairTargets(configs: readonly SignalConfig[]): FxPairTarget[] {
    return configs.filter((config) => config.signalType === 'fx-pair' && config.params.pairSlug).map((config) => ({configId: config.id, pairSlug: String(config.params.pairSlug), inverted: Boolean(config.params._inverted)}));
}

/** The compared assets by the state of their view (asset ids, ascending). */
export function fxAssetViewStates(views: ReadonlyMap<number, Pick<CalendarReturnView, 'state'>>): ViewsByState<number> {
    return assetViewStates(views);
}

/** The `fx-pair` signals by the state of their view (config ids); a signal on the page's own pair draws nothing. */
export function fxPairViewStates(targets: readonly FxPairTarget[], views: ReadonlyMap<string, Pick<CalendarReturnView, 'state'>>, ownSlug: string): ViewsByState<string> {
    return byViewState(targets.filter((target) => target.pairSlug !== ownSlug).map((target) => [target.configId, views.get(target.configId)?.state] as const));
}
