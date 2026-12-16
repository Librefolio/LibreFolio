// @vitest-environment jsdom
/**
 * The chart card of the two detail pages, in what the card itself decides, mostly in the shape the asset page gives it
 * (the FX shape is `fx/detail/FxDetailChartSection.test.ts`): the ids it takes from `idPrefix`, what it puts above the
 * empty state and under the chart, what it hands the chart, what it calls back and which guide anchors it holds. The
 * page's own handlers are not under test; the chart and the aesthetics panel are stand-ins (no canvas), and the chart's
 * stand-in keeps the props it was handed.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {createRawSnippet, tick, type ComponentProps} from 'svelte';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {CALENDAR_RETURN_PRESETS, DEFAULT_CALENDAR_RETURN_WINDOW} from '$lib/components/charts/calendarReturnWindow';
import {guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
import {getSettingsForPair} from '$lib/stores/chartSettingsStore.svelte';
import DetailChartSection, {type DetailRollingReturn} from './DetailChartSection.svelte';

const chart = vi.hoisted(() => ({props: undefined as Record<string, unknown> | undefined}));

// A component is a function of its anchor and its props: this one draws nothing and keeps the (live) props.
vi.mock('$lib/components/charts/PriceChartFull.svelte', () => ({
    default: (_anchor: unknown, props: Record<string, unknown>) => {
        chart.props = props;
    },
}));
vi.mock('$lib/components/charts/ChartAestheticsSection.svelte', () => ({default: () => {}}));

type Props = ComponentProps<typeof DetailChartSection>;

const CHART_ANCHOR = 'test.detail.chart';
const EDITOR_ANCHOR = 'test.detail.editor';
const LOADING_LABEL = 'test: the prices are on their way';
const EDIT_LABEL = 'test: open the editor';
const EDIT_TEST_ID = 'asset-detail-editdata-btn';

const emptyState = createRawSnippet(() => ({render: () => '<p data-testid="test-empty-state">empty</p>'}));
const belowChart = createRawSnippet(() => ({render: () => '<p data-testid="test-below-chart">below</p>'}));

function rollingReturn(over: Partial<DetailRollingReturn> = {}): DetailRollingReturn {
    return {
        primaryMode: 'price',
        returnView: {state: 'idle', points: []} as unknown as DetailRollingReturn['returnView'],
        windowSelection: {...DEFAULT_CALENDAR_RETURN_WINDOW},
        chartState: 'loading',
        customAmount: DEFAULT_CALENDAR_RETURN_WINDOW.customAmount,
        customUnit: DEFAULT_CALENDAR_RETURN_WINDOW.customUnit,
        customEditing: false,
        setPrimaryMode: vi.fn(),
        setCalendarPreset: vi.fn(),
        setCalendarCustom: vi.fn(),
        ...over,
    };
}

/** The rolling return in its own view, with a line to draw unless `over` says otherwise. */
function inReturnView(over: Partial<DetailRollingReturn> = {}): DetailRollingReturn {
    return rollingReturn({primaryMode: 'calendar-return', chartState: 'ready', returnView: {state: 'ready', points: [{date: '2030-01-02', value: 3}]} as unknown as DetailRollingReturn['returnView'], ...over});
}

function mount(over: Partial<Props> = {}) {
    const calls = {
        ontogglemeasure: vi.fn(),
        ontoggleeditor: vi.fn(),
        ontoggleaesthetics: vi.fn(),
        oncloseaesthetics: vi.fn(),
    };
    const props: Props = {
        idPrefix: 'asset',
        guideAnchorId: CHART_ANCHOR,
        editorAnchorId: EDITOR_ANCHOR,
        rollingReturn: rollingReturn(),
        settings: getSettingsForPair('asset-7', 'asset'),
        viewMode: 'percentage',
        loading: false,
        loadingLabel: LOADING_LABEL,
        hasPrices: true,
        showAesthetics: false,
        showDataEditor: false,
        editLabel: EDIT_LABEL,
        editTestId: EDIT_TEST_ID,
        measureActive: false,
        aestheticsAxisRows: [],
        primaryAxisScale: {mode: 'auto'},
        priceOverlaySignals: [],
        calendarOverlaySignals: [],
        priceEventMarkers: [],
        overlaySignalInfoMap: new Map(),
        calendarOverlaySignalInfoMap: new Map(),
        chartProps: {data: [{date: '2030-01-02', value: 1}]},
        emptyState,
        onlineshapechange: vi.fn(),
        onaestheticschange: vi.fn(),
        onaxischange: vi.fn(),
        ...calls,
        ...over,
    };
    return {calls, props, ...render(DetailChartSection, {props})};
}

const card = () => screen.getByTestId('asset-detail-chart');
const chartPropsNow = () => {
    expect(chart.props, 'the chart was never drawn').toBeDefined();
    return chart.props!;
};
const follows = (first: Element, second: Element) => Boolean(first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING);

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    chart.props = undefined;
});

describe('the ids and attributes of the card, as the asset page gives them', () => {
    it('names the card, its controls and its pencil after the page', () => {
        mount({showAesthetics: true});

        expect(card()).toHaveAttribute('data-primary-mode', 'price');
        expect(card()).toHaveAttribute('data-view-mode', 'percentage');
        for (const testId of ['asset-chart-primary-controls', 'asset-chart-primary-price', 'asset-chart-primary-calendar-return', 'asset-detail-aesthetics-panel', 'asset-detail-measure-btn', 'asset-detail-aesthetics-toggle']) {
            expect(within(card()).getByTestId(testId)).toBeInTheDocument();
        }
        expect(screen.getByTestId(EDIT_TEST_ID)).toHaveAccessibleName(EDIT_LABEL);
        expect(screen.queryByTestId('asset-detail-edit-btn')).toBeNull();
        expect(screen.queryAllByTestId(/^fx-/)).toEqual([]);
    });

    it('lands the page’s data attributes on the card, and none for an absent value', () => {
        mount({dataAttributes: {'data-series-state': 'ready', 'data-calendar-range-days': 365, 'data-window-kind': 'custom', 'data-window-unit': undefined}});

        expect(card()).toHaveAttribute('data-series-state', 'ready');
        expect(card()).toHaveAttribute('data-calendar-range-days', '365');
        expect(card()).toHaveAttribute('data-window-kind', 'custom');
        expect(card()).not.toHaveAttribute('data-window-unit');
    });
});

describe('the toolbar', () => {
    it('calls back for the ruler, the pencil, the gear and the ✕ of the panel', async () => {
        const {calls} = mount({showAesthetics: true});

        await fireEvent.click(screen.getByTestId('asset-detail-measure-btn'));
        await fireEvent.click(screen.getByTestId(EDIT_TEST_ID));
        await fireEvent.click(screen.getByTestId('asset-detail-aesthetics-toggle'));
        // The panel's own content is a stand-in: its only button is the ✕.
        await fireEvent.click(within(screen.getByTestId('asset-detail-aesthetics-panel')).getByRole('button'));

        expect(calls.ontogglemeasure).toHaveBeenCalledTimes(1);
        expect(calls.ontoggleeditor).toHaveBeenCalledTimes(1);
        expect(calls.ontoggleaesthetics).toHaveBeenCalledTimes(1);
        expect(calls.oncloseaesthetics).toHaveBeenCalledTimes(1);
    });

    it('presses the toggles the page says are on', () => {
        mount({measureActive: true, showDataEditor: true});

        expect(screen.getByTestId('asset-detail-measure-btn')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId(EDIT_TEST_ID)).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('asset-detail-aesthetics-toggle')).toHaveAttribute('aria-pressed', 'false');
    });

    it('asks the page for the other mode, a window preset and a custom window', async () => {
        const returns = inReturnView();
        mount({rollingReturn: returns});

        await fireEvent.click(screen.getByTestId('asset-chart-primary-price'));
        await fireEvent.click(screen.getByTestId(`asset-calendar-window-${CALENDAR_RETURN_PRESETS[0].key}`));
        await fireEvent.click(screen.getByTestId('asset-calendar-window-custom'));

        expect(returns.setPrimaryMode).toHaveBeenCalledWith('price');
        expect(returns.setCalendarPreset).toHaveBeenCalledWith(CALENDAR_RETURN_PRESETS[0].key);
        // The custom editor's state is the page's: the card writes it back.
        expect(returns.customEditing).toBe(true);
        expect(returns.setCalendarCustom).toHaveBeenCalledWith(DEFAULT_CALENDAR_RETURN_WINDOW.customAmount, DEFAULT_CALENDAR_RETURN_WINDOW.customUnit);
    });

    it('keeps the ruler on the rolling return when the page measures there, never the pencil', async () => {
        const {calls} = mount({rollingReturn: inReturnView(), measureInReturnView: true});

        await fireEvent.click(screen.getByTestId('asset-detail-measure-btn'));

        expect(calls.ontogglemeasure).toHaveBeenCalledTimes(1);
        expect(screen.queryByTestId(EDIT_TEST_ID)).toBeNull();
    });

    it('has neither on the rolling return when the page does not', () => {
        mount({rollingReturn: inReturnView()});

        expect(screen.getByTestId('asset-detail-aesthetics-toggle')).toBeInTheDocument();
        expect(screen.queryByTestId('asset-detail-measure-btn')).toBeNull();
        expect(screen.queryByTestId(EDIT_TEST_ID)).toBeNull();
    });
});

describe('with no price line', () => {
    it('keeps the mode toggle above the empty state when the page asks for it', async () => {
        const returns = rollingReturn();
        mount({hasPrices: false, toggleWhenEmpty: true, rollingReturn: returns});

        expect(follows(screen.getByTestId('asset-chart-primary-controls'), screen.getByTestId('test-empty-state'))).toBe(true);
        await fireEvent.click(screen.getByTestId('asset-chart-primary-calendar-return'));
        expect(returns.setPrimaryMode).toHaveBeenCalledWith('calendar-return');
    });

    it('has the empty state alone otherwise', () => {
        mount({hasPrices: false, belowChart});

        expect(screen.getByTestId('test-empty-state')).toBeInTheDocument();
        expect(screen.queryByTestId('asset-chart-primary-controls')).toBeNull();
        expect(screen.queryByTestId('test-below-chart')).toBeNull();
        expect(chart.props).toBeUndefined();
    });

    it('says the page’s loading text while the prices load', () => {
        mount({hasPrices: false, loading: true, toggleWhenEmpty: true, belowChart});

        expect(screen.getByText(LOADING_LABEL)).toBeInTheDocument();
        expect(screen.queryByTestId('test-empty-state')).toBeNull();
        expect(screen.queryByTestId('asset-chart-primary-controls')).toBeNull();
        expect(screen.queryByTestId('test-below-chart')).toBeNull();
        expect(chart.props).toBeUndefined();
    });

    it('keeps the line it has on screen while a new one loads', () => {
        mount({loading: true});

        expect(screen.queryByText(LOADING_LABEL)).toBeNull();
        expect(chart.props).toBeDefined();
    });
});

describe('under the chart', () => {
    it.each([
        ['prices', rollingReturn()],
        ['the rolling return', inReturnView()],
    ])('draws the page’s own lines below a chart of %s', (_name, returns) => {
        mount({rollingReturn: returns, belowChart});

        expect(chart.props).toBeDefined();
        expect(follows(screen.getByTestId('asset-detail-aesthetics-toggle'), screen.getByTestId('test-below-chart'))).toBe(true);
    });

    it.each(['loading', 'unavailable', 'error'] as const)('draws nothing below while the rolling return is %s', (chartState) => {
        mount({rollingReturn: inReturnView({chartState}), belowChart});

        expect(screen.getByTestId(`asset-calendar-return-${chartState}`)).toBeInTheDocument();
        expect(screen.queryByTestId('test-below-chart')).toBeNull();
        expect(chart.props).toBeUndefined();
    });
});

describe('what reaches the chart', () => {
    const priceLine = [{date: '2030-01-02', value: 1}];
    const priceOverlay: Props['priceOverlaySignals'] = [];
    const returnOverlay: Props['calendarOverlaySignals'] = [];
    const markers = [{date: '2030-01-02'}] as unknown as Props['priceEventMarkers'];
    const both: Partial<Props> = {priceOverlaySignals: priceOverlay, calendarOverlaySignals: returnOverlay, priceEventMarkers: markers, showDataEditor: true};

    it('hands it what only the page knows, as given', () => {
        const onDblClick = vi.fn();
        mount({chartProps: {data: priceLine, disableCandlestick: true, onDblClick}});

        expect(chartPropsNow().data).toBe(priceLine);
        expect(chartPropsNow().disableCandlestick).toBe(true);
        expect(chartPropsNow().onDblClick).toBe(onDblClick);
    });

    it('draws prices in the page’s view, editable, with their overlays and events', () => {
        mount(both);

        const props = chartPropsNow();
        expect(props.hideToolbar).toBe(true);
        expect(props.valueUnit).toBe('price');
        expect(props.hideViewModeToggle).toBe(false);
        expect(props.externalViewMode).toBe('percentage');
        expect(props.showMainDelta).toBe(true);
        expect(props.editMode).toBe(true);
        expect(props.overlaySignals).toBe(priceOverlay);
        expect(props.eventMarkers).toBe(markers);
    });

    it('draws the rolling return as percentages, with no view toggle, no edit and no events', () => {
        mount({...both, rollingReturn: inReturnView()});

        const props = chartPropsNow();
        expect(props.hideToolbar).toBe(true);
        expect(props.valueUnit).toBe('percentage');
        expect(props.hideViewModeToggle).toBe(true);
        expect(props.externalViewMode).toBe('absolute');
        expect(props.showMainDelta).toBe(false);
        expect(props.editMode).toBe(false);
        expect(props.overlaySignals).toBe(returnOverlay);
        expect(props.eventMarkers).toEqual([]);
    });
});

describe('the guide’s anchors', () => {
    /**
     * Whether the registry still holds `element` under `id`. The registry answers null for any element out of the
     * document, released or not, so the element is put back before asking.
     */
    function stillHeld(id: string, element: HTMLElement): boolean {
        expect(element.isConnected, 'the element is still on screen: nothing was removed').toBe(false);
        document.body.appendChild(element);
        const held = guideAnchors.get(id) === element;
        element.remove();
        return held;
    }

    it('sees an anchor nobody released, once its element has left (control)', () => {
        const element = document.createElement('div');
        const release = guideAnchors.register('test.detail.control', element);

        expect(stillHeld('test.detail.control', element)).toBe(true);
        release();
    });

    it('registers the card and the pencil, and releases both when it goes', () => {
        const {unmount} = mount();
        const cardElement = card();
        const pencil = screen.getByTestId(EDIT_TEST_ID);
        expect(guideAnchors.get(CHART_ANCHOR)).toBe(cardElement);
        expect(guideAnchors.get(EDITOR_ANCHOR)).toBe(pencil);

        unmount();

        expect(stillHeld(CHART_ANCHOR, cardElement)).toBe(false);
        expect(stillHeld(EDITOR_ANCHOR, pencil)).toBe(false);
    });

    it('releases the pencil’s anchor when the pencil leaves with the price view', async () => {
        const {rerender, props} = mount();
        const pencil = screen.getByTestId(EDIT_TEST_ID);
        expect(guideAnchors.get(EDITOR_ANCHOR)).toBe(pencil);

        await rerender({...props, rollingReturn: inReturnView()});
        await tick();

        expect(stillHeld(EDITOR_ANCHOR, pencil)).toBe(false);
        expect(guideAnchors.get(CHART_ANCHOR)).toBe(card());
    });
});
