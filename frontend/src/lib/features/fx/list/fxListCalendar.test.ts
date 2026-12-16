// @vitest-environment jsdom
/**
 * The rolling return of the cards of the FX list, without the page: the view each card shows, what it asks the server
 * when a card enters that view, and what a card is given while it waits, when it fails and when the server has no answer.
 * Invented data; every test uses pairs of its own, because the chart settings are shared by the whole file.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {CALENDAR_RETURN_INSTANCE_ID} from '$lib/features/signals/calendarReturn';
import {getSettingsForPair, setPairSettings, type ChartPrimaryView} from '$lib/stores/chartSettingsStore.svelte';
import {createFxListCalendar, type FxListCalendarDeps} from './fxListCalendar.svelte';

const {convert} = vi.hoisted(() => ({convert: vi.fn()}));

vi.mock('$lib/api', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/api')>()), zodiosApi: {convert_currency_bulk_api_v1_fx_currencies_convert_post: convert}}));

let counter = 0;

function save(slug: string, primaryView: ChartPrimaryView) {
    setPairSettings(slug, {...getSettingsForPair(slug, 'fx'), primaryView, signals: []});
}

/** A list of two pairs of its own, a period and a translator that answers with the key. */
function mount() {
    const id = ++counter;
    const slugs = [`L${id}A-L${id}B`, `L${id}C-L${id}D`];
    const page = {pairs: slugs.map((slug) => ({config: {slug, base: slug.split('-')[0], quote: slug.split('-')[1]}})), alive: true};
    const labels: string[] = [];
    const deps: FxListCalendarDeps = {
        pairs: () => page.pairs,
        period: () => ({start: '2030-01-01', end: '2030-03-31', maxPending: false}),
        alive: () => page.alive,
        t: () => ((key: string) => key) as never,
        assets: () => [],
        settingsTarget: () => null,
        track: (label, load) => {
            labels.push(label);
            return load();
        },
    };
    return {slugs, page, labels, calendar: createFxListCalendar(deps)};
}

/** What the server answers for one card whose rolling return it cannot compute. */
const failedAnswer = () => ({signal_results: [{request_index: 0, signals: [{instance_id: CALENDAR_RETURN_INSTANCE_ID, signal_code: 'calendar_return', status: 'failed'}]}]});

beforeEach(() => {
    convert.mockReset();
});

describe('the view of a card', () => {
    it('is the one saved for it', () => {
        const {calendar, slugs} = mount();
        save(slugs[0], 'calendar-return');
        save(slugs[1], 'percentage');
        expect(calendar.cardPrimaryView(slugs[0])).toBe('calendar-return');
        expect(calendar.cardPrimaryView(slugs[1])).toBe('percentage');
    });

    it('is asked of the server when a card enters the rolling return, and by no card that stays where it was', async () => {
        const {calendar, slugs, labels} = mount();
        for (const slug of slugs) save(slug, 'absolute');
        convert.mockResolvedValue(failedAnswer());
        calendar.handleCardPrimaryView(slugs[0], 'percentage');
        expect(labels).toEqual([]);
        calendar.handleCardPrimaryView(slugs[0], 'calendar-return');
        expect(labels).toEqual(['fx-view']);
        await vi.waitFor(() => expect(convert).toHaveBeenCalledTimes(1));
        expect(calendar.cardPrimaryView(slugs[0])).toBe('calendar-return');
    });

    it('is taken by every card from the top bar, and only the cards that change ask the server', async () => {
        const {calendar, slugs, labels} = mount();
        save(slugs[0], 'calendar-return');
        save(slugs[1], 'absolute');
        convert.mockResolvedValue(failedAnswer());
        calendar.handleListPrimaryView('calendar-return');
        expect(labels).toEqual(['fx-view']);
        await vi.waitFor(() => expect(convert).toHaveBeenCalled());
        const asked = convert.mock.calls.flatMap((call) => call[0] as Array<{from_amount: {code: string}}>);
        expect(asked.every((request) => request.from_amount.code === slugs[1].split('-')[0])).toBe(true);
    });
});

describe('what a card is given', () => {
    it('is «loading» before anything is asked', () => {
        const {calendar, slugs} = mount();
        expect(calendar.cardCalendarReturn(slugs[0]).state).toBe('loading');
        expect(calendar.cardCalendarOverlays(slugs[0])).toEqual([]);
    });

    it('is an error with the catalogue message when the server cannot compute the return, and the load ends', async () => {
        const {calendar, slugs} = mount();
        save(slugs[0], 'calendar-return');
        save(slugs[1], 'absolute');
        convert.mockResolvedValue(failedAnswer());
        await calendar.fetchCalendarReturns();
        const card = calendar.cardCalendarReturn(slugs[0]);
        expect(card.state).toBe('error');
        expect(card.problemMessage).toBe('chartSettings.signalResultsUnavailable');
        expect(calendar.loading).toBe(false);
    });

    it('is dropped for a card that is not in that view any more', async () => {
        const {calendar, slugs} = mount();
        save(slugs[0], 'calendar-return');
        save(slugs[1], 'absolute');
        convert.mockResolvedValue(failedAnswer());
        await calendar.fetchCalendarReturns();
        save(slugs[0], 'absolute');
        await calendar.fetchCalendarReturns(new Set([slugs[0]]));
        expect(calendar.cardCalendarReturn(slugs[0]).state).toBe('loading');
    });

    it('asks nothing when the page is not on screen', async () => {
        const {calendar, slugs, page} = mount();
        save(slugs[0], 'calendar-return');
        page.alive = false;
        await calendar.fetchCalendarReturns();
        expect(convert).not.toHaveBeenCalled();
    });
});

describe('the settings preview', () => {
    it('draws nothing from an empty curve when the list’s own settings are open', async () => {
        const {calendar} = mount();
        await expect(calendar.resolveCalendarPreview(30, [], [])).resolves.toBeNull();
    });
});
