// @vitest-environment jsdom
/**
 * The Targets step and the exchange rates (PN §9.73). The step comes before the FX step, so it reads the stored rates it
 * needs itself, with the FX step's reader: «An exchange rate is missing» is said only once a read ended without it.
 *
 * The allocation-source endpoint answers through the real reader, loader and parser; the Broker scope answers one owned
 * Broker. The preview is a real `PlannerPreview` following the draft as in `PlannerShell`, over a server in miniature
 * that counts the plan only once the request carries every rate. Driven through test ids.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const allocationSource = vi.hoisted(() => vi.fn());
const OWNED = vi.hoisted(() => ({id: 7, name: 'Broker probe', role: 'OWNER', share: null, active: true, selectable: true, iconUrl: null, portalUrl: null, pluginCode: null}));

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: (_target, key) => (key === 'get_portfolio_allocation_source_api_v1_portfolio_allocation_source_post' ? allocationSource : vi.fn(async () => undefined))}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));
vi.mock('../scope', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../scope')>()),
    loadCopyScope: vi.fn(async () => [OWNED]),
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import PreviewFollowHarness from '../../__tests__/PreviewFollowHarness.svelte';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft, type DraftAsset} from '../draft.svelte';
import {formatExactMoneyPlain} from '../format';
import {FxRateReader} from '../fxRead.svelte';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import {PlannerPreview} from '../preview.svelte';
import TargetsStep from './TargetsStep.svelte';

beforeAll(async () => {
    await setupI18n();
});

let nextUser = 900;

beforeEach(() => {
    allocationSource.mockReset();
    transitionClientSession(++nextUser);
});

afterEach(() => cleanup());

const TOTAL = {value: {kind: 'finite_decimal' as const, value: '1228.31'}, currency: 'EUR'};
const MISSING = 'allocation.fx_rate_missing';

/** One manual Asset in `currency` at 100 %, a Broker that buys it in EUR, one account per cash given. */
function scenario(profile: PlannerProfile, currency: string, cash: Record<string, string>): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional', profile);
    const broker = draft.addManualBroker('Broker probe');
    broker.modes.push({...broker.modes[0], key: 'mode:usd', currency: 'USD'});
    for (const [code, amount] of Object.entries(cash)) draft.addManualAccount({name: `Bank ${code}`, currency: code, available: amount, selected: amount});
    const asset: DraftAsset = {
        key: 'asset:probe',
        origin: 'manual',
        sourceAssetId: null,
        name: 'ETF probe',
        ticker: 'PRB',
        assetClass: 'etf',
        iconUrl: null,
        active: true,
        price: {amount: '10', currency, quoteBaseQuantity: '1', referenceDate: '2026-11-14'},
        priceManual: false,
        copiedPrice: null,
        priceStamp: null,
        priceSource: null,
        exposures: [],
        copiedExposures: null,
        exposureStamp: null,
        enteredAt: '2026-11-14T10:00:00Z',
    };
    draft.addAsset(asset);
    draft.data.targets[asset.key] = '100';
    if (profile.positions) draft.data.policy = 'invest_only';
    return draft;
}

/** The stored rates of the pairs asked, `null` for none saved, as the backend serialises them. */
function answer(rates: Record<string, string | null>) {
    const at = '2026-11-14T09:30:00Z';
    return {
        snapshot: {as_of: '2026-11-14', target_currency: 'EUR', generated_at: at},
        provenance: [{provenance_id: 'source:saved-fx', kind: 'domain_copy', domain: 'fx', source_ref: 'fx_rates', source_label: null, captured_at: at}],
        assets: [],
        brokers: [],
        holdings: [],
        cash_balances: [],
        prices: [],
        classifications: [],
        fx_quotes: Object.entries(rates).map(([pair, rate]) => ({fx_quote_id: `fx:${pair}:probe`, pair, rate, reference_date: rate === null ? null : '2026-11-13', source: rate === null ? null : 'ECB', days_before_requested: rate === null ? null : 1, provenance_id: 'source:saved-fx'})),
        current_distribution: null,
        issues: [],
    };
}

/** A read that waits until the test answers it. */
function heldRead(): {release: (rates: Record<string, string | null>) => void; fail: () => void} {
    let resolve: (value: unknown) => void = () => {};
    let reject: (error: unknown) => void = () => {};
    allocationSource.mockImplementationOnce(
        () =>
            new Promise((ok, no) => {
                resolve = ok;
                reject = no;
            }),
    );
    return {release: (rates) => resolve(answer(rates)), fail: () => reject(new Error('probe'))};
}

/** The server in miniature: it counts the plan only once the request carries `needs` rates. */
function server(needs: number) {
    return vi.fn(async (request: Record<string, unknown>) => ({
        kind: 'answer' as const,
        result:
            Object.keys((request.fx_rates as object | undefined) ?? {}).length >= needs
                ? {operation: 'preview', result_state: 'preview_ready', availability: 'ready', valuation_currency: 'EUR', total: TOTAL, issues: [], limit_problems: [], items: []}
                : {operation: 'preview', result_state: 'preview_needs_input', issues: [{code: MISSING}]},
    }));
}

/** Whether the reason's line has been on screen at any moment since this call: read after every change of the page. */
function watchReason(prefix: string): () => boolean {
    let seen = false;
    const look = () => {
        seen ||= screen.queryByTestId(`${prefix}-targets-preview-reason`) !== null;
    };
    const observer = new MutationObserver(look);
    observer.observe(document.body, {subtree: true, childList: true, attributes: true});
    return () => {
        look();
        observer.disconnect();
        return seen;
    };
}

/** The step with the preview following the draft, as on the page. */
function mount(profile: PlannerProfile, draft: PlannerDraft, preview: PlannerPreview) {
    const ongoto = vi.fn();
    render(ProfileHarness, {props: {profile, child: PreviewFollowHarness, childProps: {draft, accountGeneration: getClientSessionGeneration(), preview, child: TargetsStep, extra: {ongoto}}}});
    flushSync();
    return {ongoto};
}

const WAIT = {timeout: 3_000};

describe('the Targets step and the exchange rates (PN §9.73)', () => {
    it('cash in another currency with a saved rate: the total arrives here, and «missing rate» is never said', async () => {
        const read = heldRead();
        const draft = scenario(PAC_PLANNER_PROFILE, 'EUR', {EUR: '1000', USD: '250'});
        const preview = new PlannerPreview({call: server(1), blocked: () => false});
        const reasonSeen = watchReason('pac-planner');
        mount(PAC_PLANNER_PROFILE, draft, preview);

        await waitFor(() => expect(allocationSource).toHaveBeenCalledTimes(1), WAIT);
        expect(allocationSource.mock.calls[0][0].fx_pairs).toEqual(['EUR/USD']);
        // The preview answers first, without the rate: the read is still running, so nothing is said.
        await waitFor(() => expect(preview.reason).toBe(MISSING), WAIT);
        expect(screen.getByTestId('pac-planner-targets').getAttribute('data-busy')).toBe('true');
        expect(screen.queryByTestId('pac-planner-targets-preview-reason')).toBeNull();
        expect(screen.queryByTestId('pac-planner-targets-preview-goto')).toBeNull();

        read.release({'EUR/USD': '1.0950'});

        await waitFor(() => expect(screen.getByTestId('pac-planner-targets-limits-percent').textContent).toContain(formatExactMoneyPlain(TOTAL)), WAIT);
        expect(screen.getByTestId('pac-planner-targets').getAttribute('data-busy')).toBe('false');
        expect(reasonSeen()).toBe(false);
    });

    it('a preview refused on an earlier step says nothing while this one reads', async () => {
        heldRead();
        const draft = scenario(PAC_PLANNER_PROFILE, 'USD', {EUR: '1000'});
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'error';
        preview.reason = MISSING;
        render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: TargetsStep, childProps: {draft, accountGeneration: getClientSessionGeneration(), preview}}});

        expect(screen.queryByTestId('pac-planner-targets-preview-reason'), 'not even before the read starts').toBeNull();
        flushSync();
        await waitFor(() => expect(allocationSource).toHaveBeenCalledTimes(1), WAIT);
        expect(screen.queryByTestId('pac-planner-targets-preview-reason')).toBeNull();
    });

    it('no saved rate: once the read ends, the line says so and leads to the FX step', async () => {
        const read = heldRead();
        const draft = scenario(PAC_PLANNER_PROFILE, 'EUR', {EUR: '1000', USD: '250'});
        const preview = new PlannerPreview({call: server(1), blocked: () => false});
        const {ongoto} = mount(PAC_PLANNER_PROFILE, draft, preview);
        await waitFor(() => expect(preview.reason).toBe(MISSING), WAIT);
        expect(screen.queryByTestId('pac-planner-targets-preview-reason')).toBeNull();

        read.release({'EUR/USD': null});

        await waitFor(() => expect(screen.getByTestId('pac-planner-targets-preview-reason').getAttribute('data-reason')).toBe(MISSING), WAIT);
        const goto = screen.getByTestId('pac-planner-targets-preview-goto');
        expect(goto.getAttribute('data-goto')).toBe('fx');
        await fireEvent.click(goto);
        expect(ongoto).toHaveBeenCalledWith('fx');
    });

    it('a read that fails leaves the line, is not repeated here, and the FX step reads the pair again', async () => {
        const read = heldRead();
        const draft = scenario(PAC_PLANNER_PROFILE, 'EUR', {EUR: '1000', USD: '250'});
        const preview = new PlannerPreview({call: server(1), blocked: () => false});
        mount(PAC_PLANNER_PROFILE, draft, preview);
        await waitFor(() => expect(preview.reason).toBe(MISSING), WAIT);

        read.fail();

        await waitFor(() => expect(screen.getByTestId('pac-planner-targets-preview-reason').getAttribute('data-reason')).toBe(MISSING), WAIT);
        expect(screen.getByTestId('pac-planner-targets-preview-goto').getAttribute('data-goto')).toBe('fx');
        await waitFor(() => expect(preview.state).toBe('error'), WAIT);
        expect(allocationSource).toHaveBeenCalledTimes(1);
        // What the FX step reads when it opens.
        expect(new FxRateReader().pending(draft)).toEqual(['EUR/USD']);
    });

    it('the Rebalancer reads a conversion that only the routes ask for', async () => {
        const read = heldRead();
        // CHF held at the Broker that buys the Asset in USD: the two rates to EUR are there, CHF/USD comes from the route alone.
        const draft = scenario(REBALANCER_PLANNER_PROFILE, 'USD', {});
        draft.data.cash.push({key: 'cash:probe', origin: 'manual', brokerKey: draft.data.brokers[0].key, currency: 'CHF', available: '500', ownershipShare: null, economicAmount: null, stamp: null, selected: '500', enteredAt: '2026-11-14T10:00:00Z'});
        for (const pair of draft.valuationPairs) Object.assign(draft.ensureFx(pair), {rate: '1.1', manual: true});
        const conversionOnly = draft.conversionPairs.filter((pair) => !draft.valuationPairs.includes(pair));
        expect(conversionOnly, 'a pair the valuation does not ask for').toEqual(['CHF/USD']);
        const preview = new PlannerPreview({call: server(draft.requiredPairs.length), blocked: () => false});
        const reasonSeen = watchReason('rebalancer-planner');
        mount(REBALANCER_PLANNER_PROFILE, draft, preview);

        await waitFor(() => expect(allocationSource).toHaveBeenCalledTimes(1), WAIT);
        expect(allocationSource.mock.calls[0][0].fx_pairs).toEqual(['CHF/USD']);
        await waitFor(() => expect(preview.reason).toBe(MISSING), WAIT);

        read.release({'CHF/USD': '1.2000'});

        await waitFor(() => expect(screen.getByTestId('rebalancer-planner-targets-limits-percent').textContent).toContain(formatExactMoneyPlain(TOTAL)), WAIT);
        expect(reasonSeen()).toBe(false);
    });
});
