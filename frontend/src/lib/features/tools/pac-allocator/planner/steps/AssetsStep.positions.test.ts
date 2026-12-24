// @vitest-environment jsdom
/**
 * The Assets step, the positions and their exchange rates (F3a of project 67, step 5): under the Rebalancer's profile each Asset's card shows
 * its positions table; under the PAC's it never does, whatever the draft holds. Mounted below a Tool wrapper in miniature
 * (`../../__tests__/ProfileHarness.svelte`). The Asset is a manual one, so the step reads nothing from LibreFolio; the
 * asset catalogue answers empty. Driven through test ids.
 *
 * The rates (PN §9.10): the step reads the pending ones with the FX step's reader, so a position in another currency has
 * its gain on the first pass. The allocation-source endpoint answers the queued snapshot through the real reader, loader
 * and parser; the Broker scope answers one owned Broker.
 */
import {flushSync} from 'svelte';
import {get, writable} from 'svelte/store';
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
vi.mock('$lib/stores/reference/assetStore', () => ({
    assetStoreVersion: writable(0),
    ensureAssetsLoaded: vi.fn(async () => undefined),
    getAllAssets: () => [],
    getAssetInfo: () => undefined,
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import PreviewFollowHarness from '../../__tests__/PreviewFollowHarness.svelte';
import {PlannerDraft, type DraftAsset} from '../draft.svelte';
import {formatExactMoneyPlain} from '../format';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import {PlannerPreview} from '../preview.svelte';
import {loadCopyScope} from '../scope';
import {t} from '$lib/i18n';
import AssetsStep from './AssetsStep.svelte';

beforeAll(async () => {
    await setupI18n();
});

let nextUser = 700;

beforeEach(() => {
    allocationSource.mockReset();
    vi.mocked(loadCopyScope).mockClear();
    transitionClientSession(++nextUser);
});

afterEach(() => cleanup());

function draftWithAPosition(profile: PlannerProfile): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional', profile);
    const asset: DraftAsset = {
        key: 'asset:probe',
        origin: 'manual',
        sourceAssetId: null,
        name: 'Probe Asset',
        ticker: 'PRB',
        assetClass: 'STOCK',
        iconUrl: null,
        active: true,
        price: {amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: '2026-11-14'},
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
    draft.data.positions.push({
        key: 'holding:probe:broker:7',
        assetKey: asset.key,
        brokerKey: 'broker:7',
        sourceBrokerId: 7,
        brokerName: 'Broker probe',
        brokerIconUrl: null,
        custody: '20',
        ownershipShare: '1',
        quantity: '20',
        copiedQuantity: '20',
        copiedCostBasis: null,
        typedCostBasis: null,
        costBasisStamp: null,
        accessRole: 'OWNER',
        stamp: {copyId: 'copy:1', provenanceId: 'source:portfolio-ledger'},
        enteredAt: '2026-11-14T10:00:00Z',
    });
    return draft;
}

function mount(profile: PlannerProfile | null): void {
    render(ProfileHarness, {props: {profile, child: AssetsStep, childProps: {draft: draftWithAPosition(profile ?? PAC_PLANNER_PROFILE), accountGeneration: 0}}});
    flushSync();
}

describe('the Assets step and the positions', () => {
    it('the Rebalancer shows the positions under the Asset', () => {
        mount(REBALANCER_PLANNER_PROFILE);

        expect(screen.getByTestId('rebalancer-planner-asset')).toBeTruthy();
        expect(screen.getByTestId('rebalancer-planner-positions').getAttribute('data-asset-key')).toBe('asset:probe');
    });

    it('the PAC never shows a positions table', () => {
        mount(null);

        expect(screen.getByTestId('pac-planner-asset')).toBeTruthy();
        expect(screen.queryByTestId('pac-planner-positions')).toBeNull();
    });
});

describe('the Assets step and a preview that could not be asked (PN-PL)', () => {
    it('says why, and only while there is no gain to show', () => {
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'error';
        preview.reason = 'incomplete';
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: AssetsStep, childProps: {draft: draftWithAPosition(REBALANCER_PLANNER_PROFILE), accountGeneration: 0, preview}}});
        flushSync();
        const line = () => screen.queryByTestId('rebalancer-planner-assets-preview-reason');

        expect(line()?.getAttribute('data-reason')).toBe('incomplete');
        preview.positions = [];
        flushSync();
        expect(line()).toBeNull();
    });

    it('a scenario past the size limit is told in the words of the calculation (PN §9.30)', () => {
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'error';
        preview.reason = 'input_limit_exceeded';
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: AssetsStep, childProps: {draft: draftWithAPosition(REBALANCER_PLANNER_PROFILE), accountGeneration: 0, preview}}});
        flushSync();

        const line = screen.getByTestId('rebalancer-planner-assets-preview-reason').textContent?.trim();
        expect(line).toBe(get(t)('tools.pacAllocator.planner.toolErrors.input_limit_exceeded'));
        expect(line).not.toBe(get(t)('tools.pacAllocator.planner.targets.previewUnavailable'));
    });
});

describe('the Assets step and the exchange rates (PN §9.10)', () => {
    const PAIR = 'EUR/USD';
    const POSITION = 'holding:probe:broker:7';

    /** The saved EUR/USD rate, or none, as the backend serialises it. */
    function answer(rate: string | null) {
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
            fx_quotes: [{fx_quote_id: `fx:${PAIR}:probe`, pair: PAIR, rate, reference_date: rate === null ? null : '2026-11-13', source: rate === null ? null : 'ECB', days_before_requested: rate === null ? null : 1, provenance_id: 'source:saved-fx'}],
            current_distribution: null,
            issues: [],
        };
    }

    /** A read that waits until the test answers it. */
    function heldRead(): (rate: string | null) => void {
        let release: (value: unknown) => void = () => {};
        allocationSource.mockImplementationOnce(() => new Promise((resolve) => (release = resolve)));
        return (rate) => release(answer(rate));
    }

    function setup(currency = 'USD', profile: PlannerProfile = REBALANCER_PLANNER_PROFILE) {
        const draft = draftWithAPosition(profile);
        draft.asset('asset:probe')!.price!.currency = currency;
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'ready';
        preview.positions = [{holding_id: POSITION, unrealized_gain: {kind: 'unavailable', reason: 'allocation.fx_rate_missing'}}];
        render(ProfileHarness, {props: {profile, child: AssetsStep, childProps: {draft, accountGeneration: getClientSessionGeneration(), preview}}});
        flushSync();
        return {draft, preview};
    }

    const cell = () => screen.getByTestId('rebalancer-planner-position-gain');
    const step = () => screen.getByTestId('rebalancer-planner-assets');
    const read = () => waitFor(() => expect(step().getAttribute('data-busy')).toBe('false'), {timeout: 3_000});

    it('a position in another currency gets its rate on the first pass, without the FX step', async () => {
        allocationSource.mockResolvedValueOnce(answer('1.0950'));

        const {draft} = setup();

        await waitFor(() => expect(draft.fx(PAIR)?.rate).toBe('1.0950'), {timeout: 3_000});
        expect(allocationSource).toHaveBeenCalledTimes(1);
        expect(allocationSource.mock.calls[0][0].fx_pairs).toEqual([PAIR]);
    });

    it('«missing rate» is said only once the read found none: until then the cell waits', async () => {
        const release = heldRead();
        const {preview} = setup();

        await waitFor(() => expect(allocationSource).toHaveBeenCalledTimes(1), {timeout: 3_000});
        expect(step().getAttribute('data-busy')).toBe('true');
        expect(cell().hasAttribute('data-reason'), 'not before the read ends').toBe(false);
        expect(cell().getAttribute('data-stale')).toBe('true');

        release(null);
        await read();
        expect(cell().getAttribute('data-reason')).toBe('allocation.fx_rate_missing');
        expect(cell().getAttribute('data-stale')).toBe('false');

        // An answer about an older draft says nothing about this one: no reason while the next one is awaited.
        preview.state = 'waiting';
        flushSync();
        expect(cell().hasAttribute('data-reason')).toBe(false);
    });

    it('once the read ends, the gain arrives by itself with the next preview: no user action', async () => {
        const release = heldRead();
        const draft = draftWithAPosition(REBALANCER_PLANNER_PROFILE);
        draft.asset('asset:probe')!.price!.currency = 'USD';
        // A request the preview can send: the position's source record, a known type, at a Broker of the plan that trades in the price currency.
        draft.data.copies['copy:1'] = {copyId: 'copy:1', kind: 'positions', asOf: '2026-11-14', capturedAt: '2026-11-14T10:00:00Z', provenance: [{provenance_id: 'source:portfolio-ledger', domain: 'portfolio', source_ref: 'transactions', source_label: null, captured_at: '2026-11-14T10:00:00Z'}]};
        draft.asset('asset:probe')!.assetClass = 'stock';
        const broker = draft.addManualBroker('Broker probe');
        broker.modes.push({...broker.modes[0], key: 'mode:usd', currency: 'USD'});
        draft.data.positions[0].brokerKey = broker.key;
        draft.data.policy = 'invest_only';
        const gain = {value: {kind: 'finite_decimal' as const, value: '12'}, currency: 'EUR'};
        /** The server in miniature: a gain only once the request carries the rate. */
        const call = vi.fn(async (request: Record<string, unknown>) => ({
            kind: 'answer' as const,
            result: {
                operation: 'preview',
                result_state: 'preview_ready',
                availability: 'ready',
                valuation_currency: 'EUR',
                total: gain,
                issues: [],
                limit_problems: [],
                items: [],
                positions: [{holding_id: POSITION, unrealized_gain: request.fx_rates ? {kind: 'available', value: gain} : {kind: 'unavailable', reason: 'allocation.fx_rate_missing'}}],
            },
        }));
        const preview = new PlannerPreview({call, blocked: () => false});
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: PreviewFollowHarness, childProps: {draft, accountGeneration: getClientSessionGeneration(), preview}}});
        flushSync();

        // The preview answers first, without the rate: nothing to show yet, and no reason.
        await waitFor(() => expect(preview.positions).not.toBeNull(), {timeout: 3_000});
        expect(cell().hasAttribute('data-reason')).toBe(false);
        expect(cell().textContent?.trim()).toBe('—');

        release('1.0950');

        await waitFor(() => expect(cell().textContent).toContain(formatExactMoneyPlain(gain, {signed: true})), {timeout: 3_000});
        expect(cell().getAttribute('data-stale')).toBe('false');
        expect(call).toHaveBeenCalledTimes(2);
    });

    it('a figure on screen is shown as waiting while a rate is read', async () => {
        const release = heldRead();
        const {preview} = setup();
        preview.positions = [{holding_id: POSITION, unrealized_gain: {kind: 'available', value: {value: {kind: 'finite_decimal', value: '12'}, currency: 'EUR'}}}];
        flushSync();
        await waitFor(() => expect(allocationSource).toHaveBeenCalledTimes(1), {timeout: 3_000});
        expect(cell().getAttribute('data-stale')).toBe('true');

        release('1.0950');
        await read();
        expect(cell().getAttribute('data-stale')).toBe('false');
    });

    it('a pair that appears while the step is open is read too', async () => {
        allocationSource.mockResolvedValueOnce(answer('1.0950'));
        const {draft} = setup('EUR');
        expect(draft.requiredPairs).toEqual([]);
        expect(loadCopyScope, 'no pair, no read').not.toHaveBeenCalled();

        draft.asset('asset:probe')!.price!.currency = 'USD';
        flushSync();

        await waitFor(() => expect(draft.fx(PAIR)?.rate).toBe('1.0950'), {timeout: 3_000});
    });

    it('a read that fails says so with «Retry», and is not repeated on its own', async () => {
        allocationSource.mockRejectedValueOnce(new Error('probe'));
        const {draft} = setup();
        await waitFor(() => expect(screen.getByTestId('rebalancer-planner-assets-price-error')).toBeTruthy(), {timeout: 3_000});
        expect(cell().getAttribute('data-reason'), 'the read could not run: the reason stands').toBe('allocation.fx_rate_missing');

        // Another contribution in USD: the pairs are counted again and are the same, so nothing is read.
        draft.addContribution('USD', 'Savings probe');
        flushSync();
        expect(draft.requiredPairs).toEqual([PAIR]);
        expect(loadCopyScope).toHaveBeenCalledTimes(1);

        allocationSource.mockResolvedValueOnce(answer('1.0950'));
        await fireEvent.click(screen.getByTestId('rebalancer-planner-assets-read-retry'));
        await waitFor(() => expect(draft.fx(PAIR)?.rate).toBe('1.0950'), {timeout: 3_000});
        expect(screen.queryByTestId('rebalancer-planner-assets-price-error')).toBeNull();
    });

    it('a new pair after a failed read takes the failed one with it: the error never leaves a pair behind', async () => {
        allocationSource.mockRejectedValueOnce(new Error('probe'));
        const {draft} = setup();
        await waitFor(() => expect(screen.getByTestId('rebalancer-planner-assets-price-error')).toBeTruthy(), {timeout: 3_000});

        allocationSource.mockResolvedValueOnce(answer('1.0950'));
        draft.addContribution('CHF', 'Savings probe');
        flushSync();

        await waitFor(() => expect(draft.fx(PAIR)?.rate).toBe('1.0950'), {timeout: 3_000});
        expect([...allocationSource.mock.calls[1][0].fx_pairs].sort()).toEqual(['CHF/EUR', PAIR]);
    });

    it('the PAC reads no rate here', () => {
        const {draft} = setup('USD', PAC_PLANNER_PROFILE);

        expect(draft.requiredPairs, 'a pair is waiting').toEqual([PAIR]);
        expect(loadCopyScope, 'and the step starts no read for it').not.toHaveBeenCalled();
        expect(screen.getByTestId('pac-planner-assets').getAttribute('data-busy')).toBe('false');
    });
});
