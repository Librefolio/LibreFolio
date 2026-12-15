// @vitest-environment jsdom
/**
 * The rolling return of the FX pair page, without the page: the mode it opens in and saves, the answer it drops once the
 * user is back on prices, and the window fields. Invented data.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {getSettingsForPair, setPairSettings, type ChartPrimaryView} from '$lib/stores/chartSettingsStore.svelte';
import {createFxDetailRollingReturn} from './fxDetailRollingReturn.svelte';

const {convert} = vi.hoisted(() => ({convert: vi.fn()}));

vi.mock('$lib/api', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/api')>()), zodiosApi: {convert_currency_bulk_api_v1_fx_currencies_convert_post: convert}}));

const PAIR = {canonicalSlug: 'CHF-SEK', urlBase: 'CHF', urlQuote: 'SEK'};

function saved(primaryView: ChartPrimaryView) {
    setPairSettings(PAIR.canonicalSlug, {...getSettingsForPair(PAIR.canonicalSlug, 'fx'), primaryView, signals: []});
}

const savedView = () => getSettingsForPair(PAIR.canonicalSlug, 'fx').primaryView;

function mount() {
    const labels: string[] = [];
    const loads: Promise<void>[] = [];
    const stopMeasure = vi.fn();
    const rollingReturn = createFxDetailRollingReturn({
        pair: () => PAIR,
        settings: () => getSettingsForPair(PAIR.canonicalSlug, 'fx'),
        signals: () => [],
        period: () => ({start: '2030-01-01', end: '2030-03-31'}),
        mounted: () => true,
        track: (label, load) => {
            labels.push(label);
            const running = load();
            loads.push(running);
            return running;
        },
        stopMeasure,
    });
    return {rollingReturn, labels, loads, stopMeasure};
}

/** An answer the test settles when it wants. */
function pendingAnswer() {
    let fail!: (reason: Error) => void;
    convert.mockReturnValueOnce(new Promise((_resolve, reject) => (fail = reject)));
    return {fail: () => fail(new Error('no answer'))};
}

beforeEach(() => {
    convert.mockReset();
    saved('percentage');
});

afterEach(() => vi.restoreAllMocks());

describe('the mode of the rolling return', () => {
    it('opens in the rolling return only when that is the view saved for the pair', () => {
        const {rollingReturn} = mount();

        rollingReturn.open();
        expect(rollingReturn.primaryMode).toBe('price');

        saved('calendar-return');
        rollingReturn.open();
        expect(rollingReturn.primaryMode).toBe('calendar-return');
    });

    it('saves the mode, asks the return, and gives the pair its price view back', () => {
        pendingAnswer();
        const {rollingReturn, labels, stopMeasure} = mount();
        rollingReturn.open();

        rollingReturn.setPrimaryMode('calendar-return');
        expect(savedView()).toBe('calendar-return');
        expect(labels).toEqual(['fx-detail-mode']);
        expect(stopMeasure).toHaveBeenCalledTimes(1);
        expect(rollingReturn.chartState).toBe('loading');

        rollingReturn.setPrimaryMode('price');
        expect(savedView()).toBe('percentage');
    });

    it('takes a failed answer while the page is still in the rolling return', async () => {
        vi.spyOn(console, 'error').mockImplementation(() => {});
        const answer = pendingAnswer();
        const {rollingReturn, loads} = mount();
        rollingReturn.open();
        rollingReturn.setPrimaryMode('calendar-return');

        answer.fail();
        await loads[0];

        expect(rollingReturn.chartState).toBe('error');
    });

    it('drops an answer that lands after the user went back to prices', async () => {
        const answer = pendingAnswer();
        const {rollingReturn, loads} = mount();
        rollingReturn.open();
        rollingReturn.setPrimaryMode('calendar-return');
        rollingReturn.setPrimaryMode('price');

        answer.fail();
        await loads[0];

        expect(rollingReturn.returnView.state).toBe('loading');
    });

    it('drops the answer of the first visit once the user is in the rolling return again', async () => {
        const first = pendingAnswer();
        pendingAnswer();
        const {rollingReturn, loads} = mount();
        rollingReturn.open();
        rollingReturn.setPrimaryMode('calendar-return');
        rollingReturn.setPrimaryMode('price');
        rollingReturn.setPrimaryMode('calendar-return');

        first.fail();
        await loads[0];

        expect(rollingReturn.chartState).toBe('loading');
    });
});

describe('the window fields', () => {
    it('take the saved window once per pair, so what the user types stays', () => {
        const {rollingReturn} = mount();
        const {customAmount} = getSettingsForPair(PAIR.canonicalSlug, 'fx').calendarReturnWindow;

        rollingReturn.hydrateCalendarWindow();
        expect(rollingReturn.customAmount).toBe(customAmount);

        rollingReturn.customAmount = customAmount + 3;
        rollingReturn.hydrateCalendarWindow();
        expect(rollingReturn.customAmount).toBe(customAmount + 3);
    });
});
