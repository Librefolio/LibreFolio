// @vitest-environment jsdom
/**
 * The chart card of the FX pair page: what it draws for each state the page holds, and that each of its controls calls
 * back. The page's own handlers are not under test; the chart and the aesthetics panel are stand-ins (no canvas).
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {fireEvent, render, screen, setupI18n} from '$test/component';
import {DEFAULT_CALENDAR_RETURN_WINDOW} from '$lib/components/charts/calendarReturnWindow';
import {getSettingsForPair} from '$lib/stores/chartSettingsStore.svelte';
import FxDetailChartSection from './FxDetailChartSection.svelte';

const stub = vi.hoisted(() => () => ({default: () => {}}));

vi.mock('$lib/components/charts/PriceChartFull.svelte', stub);
vi.mock('$lib/components/charts/ChartAestheticsSection.svelte', stub);

type Props = ComponentProps<typeof FxDetailChartSection>;
type RollingReturn = Props['rollingReturn'];

const noStates = {ready: [], partial: [], unavailable: [], error: []};

function rollingReturn(over: Partial<Record<keyof RollingReturn, unknown>> = {}): RollingReturn {
    return {
        primaryMode: 'price',
        returnView: {state: 'idle', points: []},
        windowDays: 30,
        windowSelection: {...DEFAULT_CALENDAR_RETURN_WINDOW},
        chartState: 'loading',
        comparisonState: noStates,
        assetComparisonState: noStates,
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
    const calls = {
        ontogglemeasure: vi.fn(),
        ontoggleeditor: vi.fn(),
        ontoggleaesthetics: vi.fn(),
        oncloseaesthetics: vi.fn(),
        oninsertmanually: vi.fn(),
        onsync: vi.fn(),
    };
    const props: Props = {
        rollingReturn: rollingReturn(),
        settings: getSettingsForPair('CHF-SEK', 'fx'),
        viewMode: 'percentage',
        loading: false,
        seriesState: 'ready',
        lineData: [{date: '2030-01-02', value: 1}],
        displayBase: 'CHF',
        displayQuote: 'SEK',
        baseFlag: '',
        quoteFlag: '',
        canonicalSlug: 'CHF-SEK',
        showAesthetics: false,
        showDataEditor: false,
        measureMode: false,
        isManualOnly: false,
        pairSyncing: false,
        aestheticsAxisRows: [],
        primaryAxisScale: {mode: 'auto'},
        priceOverlaySignals: [],
        calendarOverlaySignals: [],
        priceEventMarkers: [],
        overlaySignalInfoMap: new Map(),
        calendarOverlaySignalInfoMap: new Map(),
        onviewmodechange: vi.fn(),
        onmeasureclick: vi.fn(),
        onmeasurehover: vi.fn(),
        onpointclick: vi.fn(),
        onlineshapechange: vi.fn(),
        onaestheticschange: vi.fn(),
        onaxischange: vi.fn(),
        ...calls,
        ...over,
    } as Props;
    render(FxDetailChartSection, {props});
    return calls;
}

const card = () => screen.getByTestId('fx-detail-chart');

beforeAll(async () => {
    await setupI18n();
});

describe('the toolbar of the price chart', () => {
    it('calls back for the ruler, the pencil and the aesthetics gear', async () => {
        const calls = mount();

        await fireEvent.click(screen.getByTestId('fx-detail-measure-btn'));
        await fireEvent.click(screen.getByTestId('fx-detail-edit-btn'));
        await fireEvent.click(screen.getByTestId('fx-detail-aesthetics-toggle'));

        expect(calls.ontogglemeasure).toHaveBeenCalledTimes(1);
        expect(calls.ontoggleeditor).toHaveBeenCalledTimes(1);
        expect(calls.ontoggleaesthetics).toHaveBeenCalledTimes(1);
    });

    it('shows the aesthetics panel when the page says so', () => {
        mount({showAesthetics: true});

        expect(screen.getByTestId('fx-detail-aesthetics-panel')).toBeInTheDocument();
    });

    it('keeps the ruler and the pencil for prices only', () => {
        mount({rollingReturn: rollingReturn({primaryMode: 'calendar-return', chartState: 'ready', returnView: {state: 'ready', points: []}})});

        expect(screen.queryByTestId('fx-detail-measure-btn')).toBeNull();
        expect(screen.queryByTestId('fx-detail-edit-btn')).toBeNull();
        expect(screen.getByTestId('fx-detail-aesthetics-toggle')).toBeInTheDocument();
        expect(card()).toHaveAttribute('data-primary-mode', 'calendar-return');
        expect(card()).toHaveAttribute('data-window-days', '30');
    });
});

describe('with nothing to draw', () => {
    it('offers to sync or to type the rates of a pair with a provider', async () => {
        const calls = mount({lineData: []});

        await fireEvent.click(screen.getByTestId('fx-detail-add-rates-manually'));

        expect(calls.oninsertmanually).toHaveBeenCalledTimes(1);
        expect(screen.queryByTestId('fx-chart-primary-controls')).toBeNull();
    });

    it('offers only to type the rates of a manual pair', () => {
        mount({lineData: [], isManualOnly: true});

        expect(screen.queryByTestId('fx-detail-add-rates-manually')).toBeNull();
    });

    it('waits, with no control, while the prices load', () => {
        mount({lineData: [], loading: true});

        expect(screen.queryByTestId('fx-chart-primary-controls')).toBeNull();
        expect(screen.queryByTestId('fx-detail-add-rates-manually')).toBeNull();
    });
});

describe('the rolling return with no line yet', () => {
    it.each([
        ['loading', 'fx-calendar-return-loading'],
        ['unavailable', 'fx-calendar-return-unavailable'],
        ['error', 'fx-calendar-return-error'],
    ])('says it is %s, with its controls still there', (chartState, testId) => {
        mount({lineData: [], rollingReturn: rollingReturn({primaryMode: 'calendar-return', chartState})});

        expect(screen.getByTestId(testId)).toBeInTheDocument();
        expect(screen.getByTestId('fx-chart-primary-calendar-return')).toBeInTheDocument();
    });
});
