/**
 * cardViews.ts — which view each card of the asset list and of the FX list shows, and what follows when it changes.
 *
 * A card in the rolling-return view draws other data than in the price views, so a card that enters or leaves it asks its
 * data again; between the two price views nothing is asked.
 *
 * @module features/signals/cardViews
 */

import {formatSignalProblem} from './components/chartSignalsHelpers';
import {emptyCalendarReturnView, type CalendarReturnView} from './calendarReturn';
import {problemTranslator} from './pageSignalHelpers';
import {getSettingsForPair, getSettingsVersion, setItemPrimaryView, setScopePrimaryView, type ChartPrimaryView} from '$lib/stores/chartSettingsStore.svelte';

export function createCardViews<Id>(deps: {
    scope: 'assets' | 'fx';
    /** The key a card's settings are saved under. */
    settingsKey(id: Id): string;
    /** The cards on the list. */
    ids(): Id[];
    /** Reads again what these cards draw. */
    reload(ids: Set<Id>): void;
}) {
    /** The view a card shows: its own saved one, else the list's (Y-40). */
    function cardPrimaryView(id: Id): ChartPrimaryView {
        void getSettingsVersion();
        return getSettingsForPair(deps.settingsKey(id), deps.scope).primaryView;
    }

    /** The top bar (V-3 a): every card takes the view; the cards that enter or leave the rolling return ask their data again. */
    function handleListPrimaryView(view: ChartPrimaryView) {
        const toCalendar = view === 'calendar-return';
        const changed = new Set(deps.ids().filter((id) => (cardPrimaryView(id) === 'calendar-return') !== toCalendar));
        setScopePrimaryView(view, deps.scope);
        if (changed.size > 0) deps.reload(changed);
    }

    /** A card's button (V-1 a): that card keeps the view; entering or leaving the rolling return, it asks its data again. */
    function handleCardPrimaryView(id: Id, view: ChartPrimaryView) {
        const wasCalendar = cardPrimaryView(id) === 'calendar-return';
        setItemPrimaryView(deps.settingsKey(id), view, deps.scope);
        if (wasCalendar !== (view === 'calendar-return')) deps.reload(new Set([id]));
    }

    return {cardPrimaryView, handleListPrimaryView, handleCardPrimaryView};
}

/** A card's rolling return, with the detail's message when the backend has none (V-7 a). */
export function cardCalendarReturnOf(own: CalendarReturnView | undefined, translate: Parameters<typeof problemTranslator>[0]) {
    const view = own ?? emptyCalendarReturnView('loading');
    const problemMessage = view.problem ? formatSignalProblem(view.problem, problemTranslator(translate), (field) => translate(`signals.dataFields.${field}`)) : view.state === 'error' ? translate('chartSettings.signalResultsUnavailable') : null;
    return {state: view.state, points: view.points, problemCode: view.problem?.code ?? null, problemMessage};
}
