// @vitest-environment jsdom
/**
 * «Use as target»: the dialog that reads today's distribution of the plan's Assets and writes it into the targets.
 *
 * The Broker scope answers two owned Brokers and the allocation source one distribution, as the backend serialises it.
 * What is read, what is shown and what is written are followed through the dialog; the proposal itself is
 * `distributionProposal` (`copies.logic.test.ts`). Driven through test ids, never a translated sentence.
 */
import {flushSync} from 'svelte';
import {get} from 'svelte/store';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const allocationSource = vi.hoisted(() => vi.fn());

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: (_target, key) => (key === 'get_portfolio_allocation_source_api_v1_portfolio_allocation_source_post' ? allocationSource : vi.fn(async () => undefined))}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));
vi.mock('../scope', () => ({
    loadCopyScope: vi.fn(async () => [7, 8].map((id) => ({id, name: `Broker ${id}`, role: 'OWNER', share: null, active: true, selectable: true, iconUrl: null, portalIconUrl: null, pluginCode: null}))),
    selectableIds: (scope: {id: number; selectable: boolean}[]) => scope.filter((broker) => broker.selectable).map((broker) => broker.id),
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {t} from '$lib/i18n';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {draftAssetFromInfo} from '../copies';
import {PlannerDraft} from '../draft.svelte';
import {formatPlannerDate, formatPlannerPercentUnits} from '../format';
import DistributionDialog from './DistributionDialog.svelte';

const GENERATED = '2026-11-14T09:30:00Z';
const ID = 'pac-planner-distribution';
const TYPED = 'manual-asset:3';

type Status = 'complete' | 'incomplete' | 'no_holdings';

/** The snapshot the backend answers: Asset 1 at 60%, Asset 2 at 40% (no weight when the distribution is not complete). */
function response(status: Status = 'complete') {
    const complete = status === 'complete';
    const weight = (id: number, value: string, valuation: string) => ({
        weight_id: `weight:${id}`,
        asset_id: `asset:${id}`,
        held: status !== 'no_holdings',
        weight: complete ? value : null,
        valuation_source: valuation,
        valuation_reference_date: '2026-11-13',
        valuation_days_before_requested: 1,
        valuation_stale: false,
    });
    return {
        snapshot: {as_of: '2026-11-14', target_currency: 'EUR', generated_at: GENERATED},
        provenance: [{provenance_id: 'source:portfolio', kind: 'domain_copy', domain: 'portfolio', source_ref: 'engine', source_label: null, captured_at: GENERATED}],
        assets: [1, 2].map((id) => ({asset_id: `asset:${id}`, source_asset_id: id, name: `ETF ${id}`, ticker: null, asset_class: 'ETF', icon_url: null, active: true, provenance_id: 'source:portfolio'})),
        brokers: [],
        holdings: [],
        cash_balances: [],
        prices: [],
        classifications: [],
        fx_quotes: [],
        current_distribution: {status, weight_quantum: '0.0001', as_of: '2026-11-14', provenance_id: 'source:portfolio', rows: [weight(1, '0.6', 'MARKET_PRICE'), weight(2, '0.4', 'LAST_TRADE_PRICE')]},
        issues: [],
    };
}

beforeAll(async () => {
    await setupI18n();
});

let nextUser = 500;

beforeEach(() => {
    allocationSource.mockReset();
    allocationSource.mockResolvedValue(response());
    transitionClientSession(++nextUser);
});

afterEach(() => cleanup());

/** Two LibreFolio Assets and one typed by hand. */
function planDraft(targets: Record<string, string> = {}): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional');
    for (const id of [1, 2]) draft.addAsset(draftAssetFromInfo({id, display_name: `ETF ${id}`, asset_type: 'ETF', active: true}));
    draft.addAsset({...draftAssetFromInfo({id: 3, display_name: 'Typed probe', active: true}), key: TYPED, origin: 'manual', sourceAssetId: null});
    Object.assign(draft.data.targets, targets);
    return draft;
}

const byId = (suffix: string) => screen.getByTestId(`${ID}-${suffix}`);
const body = () => byId('body');
const apply = () => byId('apply');
const row = (assetKey: string) => document.querySelector(`tr[data-row-id="${assetKey}"]`) as HTMLElement | null;

async function open(draft: PlannerDraft = planDraft()) {
    const onclose = vi.fn();
    render(DistributionDialog, {props: {draft, accountGeneration: getClientSessionGeneration(), onclose}});
    await waitFor(() => expect(body().getAttribute('data-state')).not.toMatch(/idle|loading/));
    flushSync();
    return {draft, onclose};
}

describe('what the dialog reads', () => {
    it('the distribution of the plan’s LibreFolio Assets over every owned Broker', async () => {
        await open();

        expect(allocationSource).toHaveBeenCalledOnce();
        expect(allocationSource.mock.calls[0][0]).toMatchObject({requested_sections: ['assets', 'current_distribution'], broker_ids: [7, 8], asset_ids: [1, 2], target_currency: 'EUR'});
    });

    it('with no Broker ticked, nothing read stays applicable', async () => {
        await open();
        const [first, second] = within(byId('scope')).getAllByTestId(`${ID}-scope-check`);

        await fireEvent.click(first);
        await waitFor(() => expect(allocationSource).toHaveBeenCalledTimes(2));
        expect(allocationSource.mock.calls[1][0].broker_ids, 'read again for the Brokers left').toEqual([8]);
        await fireEvent.click(second);
        flushSync();

        expect({status: body().getAttribute('data-status'), rows: [row('asset:1'), row(TYPED)], reads: allocationSource.mock.calls.length}).toEqual({status: '', rows: [null, null], reads: 2});
        expect(apply()).toBeDisabled();
    });

    it('says a failed read, and offers nothing to apply', async () => {
        allocationSource.mockRejectedValue(new Error('down'));

        await open();

        expect(body().getAttribute('data-state')).toBe('error');
        expect(byId('error')).toBeInTheDocument();
        expect(screen.queryByTestId(`${ID}-table`)).toBeNull();
        expect(apply()).toBeDisabled();
    });
});

describe('what it shows', () => {
    it('one row per Asset of the plan with its weight, the typed one at zero, and the total', async () => {
        await open();

        for (const [assetKey, weight] of [
            ['asset:1', '60'],
            ['asset:2', '40'],
            [TYPED, '0'],
        ]) {
            expect(row(assetKey)!.textContent, assetKey).toContain(formatPlannerPercentUnits(weight));
        }
        expect(screen.getByTestId('dt-footer-weight').textContent).toContain(formatPlannerPercentUnits('100'));
    });

    it('draws each weight against the largest one', async () => {
        await open();

        const widths = screen.getAllByTestId(`${ID}-bar`).map((bar) => [bar.getAttribute('data-asset-key'), Math.round(parseFloat((bar.firstElementChild as HTMLElement).style.width))]);
        expect(widths).toEqual([
            ['asset:1', 100],
            ['asset:2', 67],
            [TYPED, 0],
        ]);
    });

    /** The sentence of the catalogue, never a translated text written here. */
    const sentence = (key: string) => get(t)(`tools.pacAllocator.planner.distribution.${key}`, {values: {date: formatPlannerDate('2026-11-13')}});

    it.each<[string, boolean, string, string]>([
        ['a market price', true, 'MARKET_PRICE', 'marketPrice'],
        ['the last trade’s price', true, 'LAST_TRADE_PRICE', 'lastTrade'],
        ['its cost, with no price', true, 'ESTIMATED_AT_COST', 'valuedAtCost'],
        ['neither price nor rate', true, 'MISSING', 'missing'],
        ['nothing: it is not held', false, 'MARKET_PRICE', 'notHeld'],
    ])('says an Asset is valued at %s', async (_case, held, source, key) => {
        const answer = response();
        Object.assign(answer.current_distribution.rows[0], {held, valuation_source: source});
        allocationSource.mockResolvedValue(answer);

        await open();

        expect(row('asset:1')!.textContent).toContain(sentence(key));
        expect(row(TYPED)!.textContent, 'a typed Asset is not in the portfolio').toContain(sentence('manual'));
    });

    it.each<[Status, string]>([
        ['incomplete', 'incomplete'],
        ['no_holdings', 'no-holdings'],
    ])('a distribution «%s» publishes no weight, says why, and applies nothing', async (status, notice) => {
        allocationSource.mockResolvedValue(response(status));

        await open();

        expect(body().getAttribute('data-status')).toBe(status);
        expect(byId(notice)).toBeInTheDocument();
        expect(screen.queryAllByTestId(`${ID}-bar`).map((bar) => bar.getAttribute('data-asset-key'))).toEqual([TYPED]);
        expect(apply()).toBeDisabled();
    });
});

describe('«Use as target»', () => {
    const targetsOf = (draft: PlannerDraft) => ({...draft.data.targets});
    const WEIGHTS = {'asset:1': '60', 'asset:2': '40', [TYPED]: '0'};

    it('with no target of the user’s to replace, writes at once and closes', async () => {
        const {draft, onclose} = await open();

        await fireEvent.click(apply());

        expect(targetsOf(draft)).toEqual(WEIGHTS);
        expect(onclose).toHaveBeenCalledOnce();
        expect(screen.queryByTestId(`${ID}-confirm-table`)).toBeNull();
    });

    it('with targets to replace, lists each one as typed, an unreadable one too, and writes nothing yet', async () => {
        const {draft, onclose} = await open(planDraft({'asset:1': '50', 'asset:2': '-', [TYPED]: '0'}));

        await fireEvent.click(apply());

        const changes = screen.getAllByTestId(`${ID}-confirm-change`).map((change) => [change.getAttribute('data-asset-key'), within(change).getByTestId(`${ID}-confirm-from`).textContent, within(change).getByTestId(`${ID}-confirm-to`).textContent]);
        expect(changes).toEqual([
            ['asset:1', formatPlannerPercentUnits('50'), formatPlannerPercentUnits('60')],
            // Text that is no number shows as the empty mark, as any unreadable figure does.
            ['asset:2', formatPlannerPercentUnits('-'), formatPlannerPercentUnits('40')],
        ]);
        expect(targetsOf(draft)).toEqual({'asset:1': '50', 'asset:2': '-', [TYPED]: '0'});
        expect(onclose).not.toHaveBeenCalled();
    });

    it('«Cancel» in the confirmation keeps the targets; «Replace» writes them and closes', async () => {
        const {draft, onclose} = await open(planDraft({'asset:1': '50'}));
        await fireEvent.click(apply());

        await fireEvent.click(byId('confirm-cancel'));
        flushSync();
        expect(screen.queryByTestId(`${ID}-confirm-table`)).toBeNull();
        expect(targetsOf(draft)).toEqual({'asset:1': '50'});
        expect(onclose).not.toHaveBeenCalled();

        await fireEvent.click(apply());
        await fireEvent.click(byId('confirm-apply'));

        expect(targetsOf(draft)).toEqual(WEIGHTS);
        expect(onclose).toHaveBeenCalledOnce();
    });

    it('«Cancel» on the dialog writes nothing', async () => {
        const {draft, onclose} = await open(planDraft({'asset:1': '50'}));

        await fireEvent.click(byId('cancel'));

        expect(targetsOf(draft)).toEqual({'asset:1': '50'});
        expect(onclose).toHaveBeenCalledOnce();
    });
});
