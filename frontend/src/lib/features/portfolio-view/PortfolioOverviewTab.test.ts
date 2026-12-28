// @vitest-environment jsdom
/**
 * PortfolioOverviewTab — the Overview tab moved out of the portfolio view (Y6-7, delivery 2; Vitest + jsdom).
 *
 * The tab shows what the data controller holds and asks nothing itself. What the browser specs reach only through a whole
 * page is pinned here: the cash balances sit in the order of their size, the largest first, whatever order the report
 * lists them in; none says so instead of an empty box; and the chart's request for the P&L candles is the view's own
 * callback, handed down untouched. The three sections (KPIs, growth chart, allocation) are replaced by no-op components:
 * they have their own specs.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';
import {TWEEN_HYDRATION_CONTEXT} from '$lib/components/ui/TweenedValue.svelte';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';

const mocks = vi.hoisted(() => ({noop: () => {}, allocation: vi.fn()}));
vi.mock('$lib/features/dashboard/KpiSection.svelte', () => ({default: mocks.noop}));
vi.mock('$lib/features/dashboard/GrowthChart.svelte', () => ({default: mocks.noop}));
vi.mock('$lib/features/dashboard/AllocationPanel.svelte', () => ({default: mocks.allocation}));

import PortfolioOverviewTab from './PortfolioOverviewTab.svelte';
import type {PortfolioDataState} from './portfolioData';

beforeAll(async () => {
    await setupI18n();
});

function snapshot(cashBalances: {code: string; amount: string}[] | undefined): PortfolioDataState {
    return {
        summary: cashBalances ? ({cash_balances: cashBalances} as unknown as PortfolioDataState['summary']) : null,
        history: [],
        range: null,
        mwrrLine: [],
        brokerPnlHistory: [],
        incomeHistory: undefined,
        costHistory: undefined,
        depositHistory: undefined,
        acquisitionFunding: undefined,
        allocationHistory: null,
        positionsContribution: null,
        groupedSummary: null,
        pnlCandles: null,
        appliedCurrency: 'EUR',
        appliedBrokerIds: null,
        reportLoading: false,
        reportFailed: false,
        contributionLoading: false,
        contributionRefreshing: false,
        contributionInBackground: false,
        pnlCandlesLoading: false,
        liveState: 'stopped',
    };
}

const dashboardIds = {overviewTab: 'dashboard-overview-tab', cashBalances: 'dashboard-cash-balances', cashBalance: 'dashboard-cash-balance'};
const props = (state: PortfolioDataState, testIds = dashboardIds) => ({snapshot: state, displayCurrency: 'EUR', brokerIds: [1], onRequestPnlCandles: () => {}, testIds});
/** The context the page sets once it holds a report: every tweened figure starts at its value (ANIM, 01/12/2026). */
const hydrated = () => new Map([[TWEEN_HYDRATION_CONTEXT, () => true]]);

describe('PortfolioOverviewTab — cash balances', () => {
    it('lists them largest first, whatever order the report gives', () => {
        render(PortfolioOverviewTab, {
            props: props(
                snapshot([
                    {code: 'USD', amount: '20'},
                    {code: 'EUR', amount: '900'},
                    {code: 'CHF', amount: '300'},
                ]),
            ),
            context: hydrated(),
        });
        const chips = screen.getAllByTestId('dashboard-cash-balance');
        expect(chips.map((chip) => (chip.textContent ?? '').replace(/\D/g, '').replace(/0{2}$/, ''))).toEqual(['900', '300', '20']);
    });

    // The chip is a flex row: pieces of the amount put straight into it lose the spaces between them («1.234,56€🇪🇺EUR»).
    // jsdom lays nothing out, so what is pinned is the shape that keeps the spaces: one element in the chip.
    it('draws the amount and its currency as one piece of the chip, so their spaces survive', () => {
        render(PortfolioOverviewTab, {props: props(snapshot([{code: 'EUR', amount: '1234.56'}])), context: hydrated()});
        const chip = screen.getByTestId('dashboard-cash-balance');
        expect(chip.children).toHaveLength(1);
        expect(chip.textContent).toMatch(/\s(\S+\s)?EUR\s*$/);
    });

    it('says there is none instead of drawing an empty box', () => {
        render(PortfolioOverviewTab, props(snapshot([])));
        expect(screen.queryAllByTestId('dashboard-cash-balance')).toHaveLength(0);
        expect(screen.getByTestId('dashboard-cash-balances').querySelector('p')).not.toBeNull();
    });

    it('shows the same empty line before the first report has arrived', () => {
        render(PortfolioOverviewTab, props(snapshot(undefined)));
        expect(screen.getByTestId('dashboard-cash-balances').querySelector('p')).not.toBeNull();
    });

    it('wears the test ids of the page that mounts it: a broker page keeps its own', () => {
        render(PortfolioOverviewTab, props(snapshot([{code: 'EUR', amount: '5'}]), {overviewTab: 'broker-overview-tab', cashBalances: 'broker-cash-balances', cashBalance: 'broker-cash-balance'}));
        expect(screen.getByTestId('broker-overview-tab')).toBeInTheDocument();
        expect(screen.getByTestId('broker-cash-balances')).toBeInTheDocument();
        expect(screen.getAllByTestId('broker-cash-balance')).toHaveLength(1);
        expect(screen.queryByTestId('dashboard-overview-tab')).toBeNull();
    });
});

/**
 * ANIM (01/12/2026, the developer's) — after a refresh a balance moves from the amount on screen to its new one instead of
 * jumping, and it moves in its own chip: the chips are sorted by size, so a refresh can reorder them, and a chip that kept
 * its place in the list would start from another currency's amount. Each chip names its currency (`data-currency`).
 *
 * Mounted under the page's hydration context, so the first frame holds every amount; right after the change no animation
 * frame has run, so a chip that already reads the new amount jumped. Amounts compared with the app's formatter.
 */
describe('PortfolioOverviewTab — after a refresh each balance moves in its own chip (ANIM)', () => {
    const norm = (text: string | null | undefined): string => (text ?? '').replace(/\s+/g, ' ').trim();
    const chips = () => screen.getAllByTestId('dashboard-cash-balance');
    const chip = (code: string) => chips().find((element) => element.getAttribute('data-currency') === code);
    const amountOf = (code: string) => norm(chip(code)?.textContent);
    const money = (amount: number, code: string) => norm(formatCurrencyAmountPlain(amount, code, {sensitivity: 'personal'}));

    afterEach(() => setPrivacyEnabled(false));

    it('keeps each chip with its currency when the order changes, and moves its amount to the new one', async () => {
        const {rerender} = render(PortfolioOverviewTab, {
            props: props(
                snapshot([
                    {code: 'EUR', amount: '900'},
                    {code: 'USD', amount: '20'},
                ]),
            ),
            context: hydrated(),
        });
        expect(
            chips().map((element) => element.getAttribute('data-currency')),
            'precondition: each chip names its currency',
        ).toEqual(['EUR', 'USD']);
        expect({EUR: amountOf('EUR'), USD: amountOf('USD')}, 'precondition: the amounts are on screen at once').toEqual({EUR: money(900, 'EUR'), USD: money(20, 'USD')});
        expect(chip('EUR')?.querySelector('.currency-code')?.textContent, 'the currency keeps its markup (symbol, flag, code)').toBe('EUR');

        await rerender(
            props(
                snapshot([
                    {code: 'EUR', amount: '900'},
                    {code: 'USD', amount: '2000'},
                ]),
            ),
        );

        expect(
            chips().map((element) => element.getAttribute('data-currency')),
            'the largest comes first',
        ).toEqual(['USD', 'EUR']);
        expect({EUR: amountOf('EUR'), USD: amountOf('USD')}, 'a chip jumped, or took another currency’s amount').toEqual({EUR: money(900, 'EUR'), USD: money(20, 'USD')});
        await waitFor(() => expect({EUR: amountOf('EUR'), USD: amountOf('USD')}).toEqual({EUR: money(900, 'EUR'), USD: money(2000, 'USD')}), {timeout: 3000});
    });

    it('masks the amount under privacy and keeps the currency', () => {
        setPrivacyEnabled(true);
        render(PortfolioOverviewTab, {props: props(snapshot([{code: 'EUR', amount: '900'}])), context: hydrated()});

        expect(amountOf('EUR')).toContain(PRIVACY_PLACEHOLDER);
        expect(amountOf('EUR')).toContain('EUR');
        expect(amountOf('EUR')).not.toContain('900');
    });
});

describe('PortfolioOverviewTab — the Allocation card', () => {
    it("hands the view's «Analyze →» callback down untouched, and none when the view gives none", () => {
        const onAnalyzeAllocation = vi.fn();
        mocks.allocation.mockClear();
        render(PortfolioOverviewTab, {...props(snapshot([])), onAnalyzeAllocation});
        expect((mocks.allocation.mock.calls.at(-1)?.[1] as {onAnalyze?: unknown}).onAnalyze).toBe(onAnalyzeAllocation);
        cleanup();

        mocks.allocation.mockClear();
        render(PortfolioOverviewTab, props(snapshot([])));
        expect((mocks.allocation.mock.calls.at(-1)?.[1] as {onAnalyze?: unknown}).onAnalyze).toBeUndefined();
    });
});
