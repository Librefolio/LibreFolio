/**
 * fxDetailCalendarStates.ts — the pure parts of the FX pair page's rolling return (X5-F1): which pairs its signals compare,
 * and the compared lines by the state of their view.
 *
 * @module features/fx/detail/fxDetailCalendarStates
 */

import type {SignalConfig} from '$lib/features/signals';
import type {CalendarReturnView} from '$lib/features/signals/calendarReturn';

/** A pair compared by an `fx-pair` signal, the way its signal shows it. */
export interface FxPairTarget {
    configId: string;
    pairSlug: string;
    inverted: boolean;
}

/** The compared lines by the state of their rolling return; a view still loading (or idle) is in none. */
export type ViewsByState<K> = Record<'ready' | 'partial' | 'unavailable' | 'error', K[]>;

/** The FX pairs the page's `fx-pair` signals compare, each the way its signal shows it. */
export function fxPairTargets(configs: readonly SignalConfig[]): FxPairTarget[] {
    return configs.filter((config) => config.signalType === 'fx-pair' && config.params.pairSlug).map((config) => ({configId: config.id, pairSlug: String(config.params.pairSlug), inverted: Boolean(config.params._inverted)}));
}

function byViewState<K>(entries: Iterable<readonly [K, CalendarReturnView['state'] | undefined]>): ViewsByState<K> {
    const byState: ViewsByState<K> = {ready: [], partial: [], unavailable: [], error: []};
    for (const [key, state] of entries) {
        if (state === 'ready' || state === 'partial' || state === 'unavailable' || state === 'error') byState[state].push(key);
    }
    return byState;
}

/** The compared assets by the state of their view (asset ids, ascending). */
export function fxAssetViewStates(views: ReadonlyMap<number, Pick<CalendarReturnView, 'state'>>): ViewsByState<number> {
    const byState = byViewState(Array.from(views, ([assetId, view]) => [assetId, view.state] as const));
    for (const ids of Object.values(byState)) ids.sort((left, right) => left - right);
    return byState;
}

/** The `fx-pair` signals by the state of their view (config ids); a signal on the page's own pair draws nothing. */
export function fxPairViewStates(targets: readonly FxPairTarget[], views: ReadonlyMap<string, Pick<CalendarReturnView, 'state'>>, ownSlug: string): ViewsByState<string> {
    return byViewState(targets.filter((target) => target.pairSlug !== ownSlug).map((target) => [target.configId, views.get(target.configId)?.state] as const));
}
