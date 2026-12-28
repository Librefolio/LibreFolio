// @vitest-environment jsdom
/**
 * The chart card of the asset detail page: the attributes its E2E read, what it offers when there is nothing to draw, and
 * the rolling return's problem under the chart. The page's own handlers are not under test; the chart and the aesthetics
 * panel are stand-ins (no canvas); the chart's stand-in writes the two currency flags it receives. Invented data.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {DEFAULT_CALENDAR_RETURN_WINDOW} from '$lib/components/charts/calendarReturnWindow';
import {getSettingsForPair} from '$lib/stores/chartSettingsStore.svelte';
import {currencyStoreVersion} from '$lib/stores/reference/currencyStore';
import AssetDetailChartSection from './AssetDetailChartSection.svelte';

const stub = vi.hoisted(() => () => ({default: () => {}}));
/** The flags the currency list holds: empty until a case says the list has arrived. */
const flags = vi.hoisted(() => new Map<string, string>());

vi.mock('$lib/components/charts/PriceChartFull.svelte', async () => ({default: (await import('$test/harness/CurrencyFlagsProbe.svelte')).default}));
vi.mock('$lib/components/charts/ChartAestheticsSection.svelte', stub);
vi.mock('$lib/stores/reference/currencyStore', async (importOriginal) => {
    const original = await importOriginal<typeof import('$lib/stores/reference/currencyStore')>();
    return {...original, getCurrencyInfo: (code: string) => ({...original.getCurrencyInfo(code), flag_emoji: flags.get(code) ?? '🏳️'})};
});

type Props = ComponentProps<typeof AssetDetailChartSection>;
type RollingReturn = Props['rollingReturn'];

const noStates = {ready: [], partial: [], unavailable: [], error: []};

function rollingReturn(over: Partial<Record<keyof RollingReturn, unknown>> = {}): RollingReturn {
    return {
        primaryMode: 'price',
        returnView: {state: 'idle', points: []},
        windowDays: 30,
        rangeDays: 120,
        windowSelection: {...DEFAULT_CALENDAR_RETURN_WINDOW},
        chartState: 'loading',
        customAmount: DEFAULT_CALENDAR_RETURN_WINDOW.customAmount,
        customUnit: DEFAULT_CALENDAR_RETURN_WINDOW.customUnit,
        customEditing: false,
        setPrimaryMode: vi.fn(),
        setCalendarPreset: vi.fn(),
        setCalendarCustom: vi.fn(),
        ...over,
    } as unknown as RollingReturn;
}

function mount(over: Partial<Props> = {}) {
    const calls = {oninsertmanually: vi.fn(), oneditasset: vi.fn(), onsync: vi.fn()};
    const props = {
        rollingReturn: rollingReturn(),
        settings: getSettingsForPair('asset-41', 'assets'),
        viewMode: 'percentage',
        chartType: 'line',
        loading: false,
        seriesState: 'ready',
        lineData: [{date: '2030-01-02', value: 1}],
        calendarChartData: [],
        asset: {id: 41, display_name: 'Invented asset', currency: 'CHF'},
        displayCurrency: 'CHF',
        comparisonState: noStates,
        pairComparisonState: noStates,
        showAesthetics: false,
        showDataEditor: false,
        measureActive: false,
        isManualOnly: false,
        isParametric: false,
        aestheticsAxisRows: [],
        disabledFields: new Set<string>(),
        primaryAxisScale: {mode: 'auto'},
        priceOverlaySignals: [],
        calendarOverlaySignals: [],
        priceEventMarkers: [],
        overlaySignalInfoMap: new Map(),
        calendarOverlaySignalInfoMap: new Map(),
        ontogglemeasure: vi.fn(),
        ontoggleeditor: vi.fn(),
        ontoggleaesthetics: vi.fn(),
        oncloseaesthetics: vi.fn(),
        onlineshapechange: vi.fn(),
        onaestheticschange: vi.fn(),
        onaxischange: vi.fn(),
        onmeasureclick: vi.fn(),
        onmeasurehover: vi.fn(),
        oncharttypechange: vi.fn(),
        onviewmodechange: vi.fn(),
        oneditordate: vi.fn(),
        ...calls,
        ...over,
    } as unknown as Props;
    render(AssetDetailChartSection, {props});
    return calls;
}

const card = () => screen.getByTestId('asset-detail-chart');

beforeAll(async () => {
    await setupI18n();
});

describe('the attributes of the card', () => {
    it('publish the series state and the period, and the window only in the rolling return', () => {
        mount();

        expect(card()).toHaveAttribute('data-series-state', 'ready');
        expect(card()).toHaveAttribute('data-calendar-range-days', '120');
        expect(card()).not.toHaveAttribute('data-window-days');
    });

    it('publish the window, a custom one with its length, and the compared lines by state in the rolling return', () => {
        const windowSelection = {...DEFAULT_CALENDAR_RETURN_WINDOW, kind: 'custom', customAmount: 5, customUnit: 'weeks'};
        mount({
            rollingReturn: rollingReturn({primaryMode: 'calendar-return', chartState: 'ready', returnView: {state: 'ready', points: []}, windowDays: 35, windowSelection}),
            comparisonState: {...noStates, ready: [7, 9]},
            pairComparisonState: {...noStates, error: ['sig-1']},
        });

        expect(card()).toHaveAttribute('data-window-days', '35');
        expect(card()).toHaveAttribute('data-window-kind', 'custom');
        expect(card()).toHaveAttribute('data-window-amount', '5');
        expect(card()).toHaveAttribute('data-window-unit', 'weeks');
        expect(card()).toHaveAttribute('data-calendar-comparison-ready', '7,9');
        expect(card()).toHaveAttribute('data-calendar-pair-comparison-error', 'sig-1');
    });
});

describe('with no prices', () => {
    it('offers to sync or to type the prices of an asset with a provider', async () => {
        const calls = mount({lineData: []});

        await fireEvent.click(screen.getByTestId('asset-detail-add-prices-manually'));

        expect(calls.oninsertmanually).toHaveBeenCalledTimes(1);
    });

    it('offers no sync for an asset typed by hand', () => {
        mount({lineData: [], isManualOnly: true});

        expect(screen.queryByTestId('asset-detail-add-prices-manually')).toBeNull();
    });
});

describe('under the rolling return', () => {
    it('names its problem, with its code and status', () => {
        const blank = {missingPriceFields: [], missingEventTypes: [], fieldCoverage: {}, message: null};
        const numbers = Object.fromEntries(['availablePoints', 'requestedPoints', 'minimumPoints', 'warmupUsedPoints', 'warmupRequiredPoints', 'missingPoints', 'maxConsecutiveMissingPoints', 'coverageRatio', 'coveragePercent', 'excludedPoints', 'unavailablePoints'].map((key) => [key, null]));
        const days = Object.fromEntries(['selectedStartDate', 'selectedEndDate', 'unavailableStart', 'unavailableEnd', 'resyncStart', 'resyncEnd'].map((key) => [key, null]));
        const problem = {...blank, ...numbers, ...days, code: 'insufficient_history', status: 'partial'};
        mount({rollingReturn: rollingReturn({primaryMode: 'calendar-return', chartState: 'ready', returnView: {state: 'ready', points: [{date: '2030-01-02', value: 1}], problem}})});

        const line = screen.getByTestId('asset-calendar-primary-problem');
        expect(line).toHaveAttribute('data-problem-code', 'insufficient_history');
        expect(line).toHaveAttribute('data-problem-status', 'partial');
    });

    it('says a partial answer is partial', () => {
        mount({rollingReturn: rollingReturn({primaryMode: 'calendar-return', chartState: 'partial', returnView: {state: 'partial', points: [{date: '2030-01-02', value: 1}]}})});

        expect(screen.getByTestId('asset-calendar-return-partial')).toBeInTheDocument();
    });
});

describe('the currency flags', () => {
    it('follow the currency list when it arrives after the card is on screen (a page opened directly)', async () => {
        mount({displayCurrency: 'EUR'});
        const probe = () => screen.getByTestId('currency-flags-probe');
        expect(probe(), 'precondition: the list is not there yet').toHaveAttribute('data-main', '🏳️');

        flags.set('CHF', '🇨🇭').set('EUR', '🇪🇺');
        currencyStoreVersion.update((version) => version + 1);

        await waitFor(() => expect(probe()).toHaveAttribute('data-main', '🇨🇭'));
    });
});
