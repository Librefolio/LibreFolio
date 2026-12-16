// @vitest-environment jsdom
/**
 * What the cards of the asset and FX lists do alike about their view (Y-40), without the pages: the view each card
 * shows, the list's top bar and a card's own button, which cards are read again, and the rolling return a card is given.
 * The chart settings store is the real one and the whole file shares it: every test uses cards of its own and sets the
 * view of its scope first. Invented data.
 */
import {describe, expect, it, vi} from 'vitest';
import type {SignalConfig} from './ChartSignal';
import {emptyCalendarReturnView} from './calendarReturn';
import {cardCalendarReturnOf, createCardViews} from './cardViews';
import type {SignalProblem} from './signalProblem';
import {getGlobalSettings, getSettingsForPair, setGlobalSettings, setItemPrimaryView, setScopePrimaryView, type ChartPrimaryView} from '$lib/stores/chartSettingsStore.svelte';

type Scope = 'assets' | 'fx';

let counter = 0;

/**
 * A list of cards of its own, as its page would hand it over: the asset list names a card by a number and keeps its
 * settings under `asset-<id>`, the FX list names it by the pair's slug. The whole scope starts in `start`.
 */
function mount(scope: Scope, count: number, start: ChartPrimaryView = 'absolute') {
    const run = ++counter;
    setScopePrimaryView(start, scope);
    const ids: Array<number | string> = Array.from({length: count}, (_, index) => (scope === 'assets' ? run * 100 + index : `V${run}X${index}-V${run}Y${index}`));
    const settingsKey = (id: number | string) => (scope === 'assets' ? `asset-${id}` : String(id));
    /** The view each asked card already had when the page was told to read it again. */
    const viewsAtReload: ChartPrimaryView[][] = [];
    const reload = vi.fn((asked: Set<number | string>) => {
        viewsAtReload.push([...asked].map((id) => getSettingsForPair(settingsKey(id), scope).primaryView));
    });
    const views = createCardViews<number | string>({scope, settingsKey, ids: () => ids, reload});
    const stored = (id: number | string) => getSettingsForPair(settingsKey(id), scope).primaryView;
    const save = (id: number | string, view: ChartPrimaryView) => setItemPrimaryView(settingsKey(id), view, scope);
    return {ids, settingsKey, reload, viewsAtReload, stored, save, ...views};
}

describe.each(['assets', 'fx'] as const)('createCardViews — the list of %s', (scope) => {
    describe('the view a card shows', () => {
        it('is the one saved for it, else the one of its scope', () => {
            const list = mount(scope, 2, 'percentage');
            const [saved, untouched] = list.ids;
            list.save(saved, 'calendar-return');

            expect(list.cardPrimaryView(saved)).toBe('calendar-return');
            expect(list.cardPrimaryView(untouched)).toBe('percentage');
        });
    });

    describe('the top bar', () => {
        it('reads again every card that follows the scope into the rolling return, and out of it', () => {
            const list = mount(scope, 2, 'absolute');

            list.handleListPrimaryView('calendar-return');
            expect(list.reload.mock.calls).toEqual([[new Set(list.ids)]]);
            expect(list.viewsAtReload, 'the view is saved before the page reads').toEqual([['calendar-return', 'calendar-return']]);
            expect(list.ids.map(list.cardPrimaryView)).toEqual(['calendar-return', 'calendar-return']);

            list.reload.mockClear();
            list.handleListPrimaryView('percentage');
            expect(list.reload.mock.calls).toEqual([[new Set(list.ids)]]);
            expect(list.ids.map(list.cardPrimaryView)).toEqual(['percentage', 'percentage']);
        });

        it('reads only the cards that were not in the rolling return when it enters it', () => {
            const list = mount(scope, 3, 'absolute');
            const [already, percentage, following] = list.ids;
            list.save(already, 'calendar-return');
            list.save(percentage, 'percentage');

            list.handleListPrimaryView('calendar-return');

            expect(list.reload.mock.calls).toEqual([[new Set([percentage, following])]]);
            expect(list.ids.map(list.stored)).toEqual(['calendar-return', 'calendar-return', 'calendar-return']);
        });

        it('reads only the cards that were in the rolling return when it leaves it', () => {
            const list = mount(scope, 2, 'percentage');
            const [calendar, other] = list.ids;
            list.save(calendar, 'calendar-return');

            list.handleListPrimaryView('absolute');

            expect(list.reload.mock.calls).toEqual([[new Set([calendar])]]);
            expect([list.stored(calendar), list.stored(other)]).toEqual(['absolute', 'absolute']);
        });

        it('reads nothing between two views of prices, and nothing when every card is already in the view', () => {
            const list = mount(scope, 2, 'absolute');

            list.handleListPrimaryView('percentage');
            expect(list.ids.map(list.stored)).toEqual(['percentage', 'percentage']);
            expect(list.reload).not.toHaveBeenCalled();

            list.handleListPrimaryView('calendar-return');
            list.reload.mockClear();
            list.handleListPrimaryView('calendar-return');
            expect(list.reload).not.toHaveBeenCalled();
        });

        it('leaves the other list where it was', () => {
            const otherScope: Scope = scope === 'assets' ? 'fx' : 'assets';
            const other = mount(otherScope, 1, 'percentage');
            const list = mount(scope, 1, 'absolute');

            list.handleListPrimaryView('calendar-return');

            expect(other.cardPrimaryView(other.ids[0])).toBe('percentage');
        });
    });

    describe('a card’s own button', () => {
        it('keeps the view for that card alone', () => {
            const list = mount(scope, 2, 'absolute');
            const [card, neighbour] = list.ids;

            list.handleCardPrimaryView(card, 'percentage');

            expect(list.stored(card)).toBe('percentage');
            expect(list.cardPrimaryView(card)).toBe('percentage');
            expect(list.stored(neighbour)).toBe('absolute');
        });

        it('reads the card again only when it enters or leaves the rolling return', () => {
            const list = mount(scope, 2, 'absolute');
            const [card] = list.ids;

            list.handleCardPrimaryView(card, 'percentage');
            expect(list.reload).not.toHaveBeenCalled();

            list.handleCardPrimaryView(card, 'calendar-return');
            expect(list.reload.mock.calls).toEqual([[new Set([card])]]);

            list.handleCardPrimaryView(card, 'calendar-return');
            expect(list.reload).toHaveBeenCalledTimes(1);

            list.handleCardPrimaryView(card, 'absolute');
            expect(list.reload.mock.calls).toEqual([[new Set([card])], [new Set([card])]]);
            expect(list.viewsAtReload, 'the view is saved before the page reads').toEqual([['calendar-return'], ['absolute']]);
        });

        it('starts a card’s own settings from those of its scope', () => {
            const kept = {id: `scope-signal-${scope}`, signalType: 'linear', params: {annualRate: 2}, style: {color: '#000', lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null}} as SignalConfig;
            setGlobalSettings({...getGlobalSettings(scope), primaryView: 'absolute', signals: [kept]}, scope);
            const list = mount(scope, 1, 'absolute');

            list.handleCardPrimaryView(list.ids[0], 'percentage');

            expect(getSettingsForPair(list.settingsKey(list.ids[0]), scope).signals.map((signal) => signal.id)).toEqual([kept.id]);
            setGlobalSettings({...getGlobalSettings(scope), signals: []}, scope);
        });
    });
});

describe('cardCalendarReturnOf — the rolling return a card is given', () => {
    /** Answers with the key, followed by the values it was given. */
    const translator = () => vi.fn((key: string, options?: {values: Record<string, string | number>}) => (options ? `${key} ${JSON.stringify(options.values)}` : key));

    const problem: SignalProblem = {
        code: 'missing_input_fields',
        status: 'unavailable',
        missingPriceFields: ['high', 'low'],
        missingEventTypes: [],
        fieldCoverage: {},
        availablePoints: null,
        requestedPoints: null,
        minimumPoints: null,
        warmupUsedPoints: null,
        warmupRequiredPoints: null,
        missingPoints: null,
        maxConsecutiveMissingPoints: null,
        coverageRatio: null,
        coveragePercent: null,
        selectedStartDate: null,
        selectedEndDate: null,
        excludedPoints: null,
        unavailablePoints: null,
        unavailableStart: null,
        unavailableEnd: null,
        resyncStart: null,
        resyncEnd: null,
        message: null,
    };
    const points = [{date: '2030-01-02', value: 1.5}];

    it('is «loading», with no points and no message, before there is an answer', () => {
        const translate = translator();

        expect(cardCalendarReturnOf(undefined, translate)).toEqual({state: 'loading', points: [], problemCode: null, problemMessage: null});
        expect(translate).not.toHaveBeenCalled();
    });

    it.each(['idle', 'loading', 'ready', 'partial', 'unavailable'] as const)('has no message in the state «%s» without a problem', (state) => {
        expect(cardCalendarReturnOf({...emptyCalendarReturnView(state), points}, translator())).toEqual({state, points, problemCode: null, problemMessage: null});
    });

    it.each(['partial', 'unavailable', 'error'] as const)('words the problem of a view in the state «%s», naming its fields', (state) => {
        const translate = translator();

        const card = cardCalendarReturnOf({...emptyCalendarReturnView(state, problem), points}, translate);

        expect(card).toEqual({
            state,
            points,
            problemCode: 'missing_input_fields',
            problemMessage: 'chartSettings.signalProblems.missingInputFields {"fields":"signals.dataFields.high, signals.dataFields.low"}',
        });
    });

    it('says the results are unavailable for an error that names no problem', () => {
        expect(cardCalendarReturnOf(emptyCalendarReturnView('error'), translator())).toEqual({state: 'error', points: [], problemCode: null, problemMessage: 'chartSettings.signalResultsUnavailable'});
    });
});
