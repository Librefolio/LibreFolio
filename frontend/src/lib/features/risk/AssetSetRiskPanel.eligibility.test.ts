// @vitest-environment jsdom
/**
 * AssetSetRiskPanel — the eligibility questions go through the risk store's session cache (PERF-3).
 *
 * The laboratory asks Risk's engine twice: about the page's whole list, and about the selection alone. Both are
 * `queryEligibility`'s now, so a panel mounted again asks nothing while the answers are fresh; a portfolio write makes
 * it ask again, and another account never gets the previous one's answers. The toolbar's «Reload All»
 * (`reload()`) forgets the risk cache while a question may be under way: the panel asks it again rather than waiting
 * for an answer that was discarded.
 *
 * Every asset is ruled out by the stubbed engine, so no section mounts and no other question is asked of Risk: what the
 * panel shows once a verdict is in is its empty state. All ids and figures are invented.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const eligibility = vi.hoisted(() => vi.fn());
/** The Broker list request: answered empty, unless a case fails it. */
const brokerList = vi.hoisted(() => vi.fn());

vi.mock('$lib/api', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/api')>();
    return {
        ...actual,
        zodiosApi: new Proxy(
            {},
            {
                get: (_target, name) => {
                    if (name === 'asset_eligibility_api_v1_risk_eligibility_post') return eligibility;
                    if (name === 'list_brokers_api_v1_brokers_get') return brokerList;
                    return vi.fn(async () => ({items: []}));
                },
            },
        ),
    };
});

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation} from '$lib/stores/portfolio/portfolioMutation';
import AssetSetRiskPanel from './AssetSetRiskPanel.svelte';
import {writePersistedSelection} from './assetSetSelection';
import {invalidateRisk} from './riskStore.svelte';

const ASSETS = [
    {id: 1, display_name: 'Invented fund one', currency: 'EUR'},
    {id: 2, display_name: 'Invented fund two', currency: 'EUR'},
];

interface Sent {
    asset_ids: number[];
}

/** The engine's answer ruling every asked asset out. */
function ruledOut(sent: Sent) {
    return {items: sent.asset_ids.map((asset_id) => ({asset_id, level: 'ineligible', reasons: ['no_prices'], first_quote: null, last_quote: null, quotes_in_period: 0})), min_quotes: 20, stale_days: 7};
}

const askedIds = () => eligibility.mock.calls.map(([sent]) => (sent as Sent).asset_ids.join(','));

function openPanel(userId: number) {
    transitionClientSession(userId);
    writePersistedSelection([1]);
    return render(AssetSetRiskPanel, {props: {assets: ASSETS, dateStart: '2025-01-01', dateEnd: '2025-12-31', targetCurrency: 'EUR'}});
}

/** The verdicts landed: with every asset ruled out, the panel has nothing to analyse. */
const settled = () => screen.findByTestId('risk-asset-set-empty', undefined, {timeout: 3_000});

beforeAll(async () => {
    await setupI18n('en');
});

/** The page's `localStorage`, where the panel restores its selection from: Node's own answers `undefined`. */
const stored = new Map<string, string>();

beforeEach(() => {
    stored.clear();
    vi.stubGlobal('localStorage', {getItem: (key: string) => stored.get(key) ?? null, setItem: (key: string, value: string) => void stored.set(key, value), removeItem: (key: string) => void stored.delete(key)});
    invalidateRisk();
    eligibility.mockReset().mockImplementation(async (sent: Sent) => ruledOut(sent));
    brokerList.mockReset().mockResolvedValue({items: [], inaccessible: []});
});

afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
});

describe('AssetSetRiskPanel — the eligibility questions are asked once per session', () => {
    it('asks about the list and about the selection once, and a panel mounted again asks nothing', async () => {
        const first = openPanel(41);
        await settled();
        await waitFor(() => expect(askedIds().sort()).toEqual(['1', '1,2']));
        first.unmount();

        openPanel(41);
        await settled();

        expect(askedIds().sort(), 'a second visit asked the engine the same questions again').toEqual(['1', '1,2']);
    });

    it('asks both again after a portfolio write', async () => {
        const first = openPanel(42);
        await settled();
        await waitFor(() => expect(eligibility).toHaveBeenCalledTimes(2));
        first.unmount();

        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        openPanel(42);
        await settled();

        await waitFor(() => expect(eligibility).toHaveBeenCalledTimes(4));
    });

    it('never answers another account from the previous one’s verdicts', async () => {
        const first = openPanel(43);
        await settled();
        await waitFor(() => expect(eligibility).toHaveBeenCalledTimes(2));
        first.unmount();

        openPanel(44);
        await settled();

        await waitFor(() => expect(eligibility).toHaveBeenCalledTimes(4));
    });

    it('settles when «Reload All» discards the question under way', async () => {
        const held: (() => void)[] = [];
        let holding = true;
        eligibility.mockImplementation((sent: Sent) => (holding ? new Promise((resolve) => held.push(() => resolve(ruledOut(sent)))) : Promise.resolve(ruledOut(sent))));
        const panel = openPanel(45);
        await waitFor(() => expect(eligibility).toHaveBeenCalledTimes(2), {timeout: 3_000});

        panel.component.reload();
        holding = false;
        held.forEach((release) => release());

        await settled();
    });
});

describe('AssetSetRiskPanel — a Broker list that could not be read (BRK-2)', () => {
    beforeEach(() => {
        vi.spyOn(console, 'warn').mockImplementation(() => {});
    });

    it('says so as something missing, without «these data are incomplete»: no figure here depends on the list', async () => {
        brokerList.mockRejectedValue(new Error('server-down'));
        openPanel(46);
        const notice = await screen.findByTestId('broker-list-failed');
        expect(notice).toHaveAttribute('data-incomplete', 'false');
        expect(notice).toHaveAttribute('data-tone', 'warning');
    });

    it('«Retry» reads the list again and the notice goes', async () => {
        brokerList.mockRejectedValue(new Error('server-down'));
        openPanel(47);
        await screen.findByTestId('broker-list-failed');
        brokerList.mockResolvedValue({items: [], inaccessible: []});
        await fireEvent.click(screen.getByTestId('broker-list-retry'));
        await waitFor(() => expect(screen.queryByTestId('broker-list-failed')).toBeNull());
    });

    it('a user who really has no Broker sees no notice', async () => {
        openPanel(48);
        await settled();
        await waitFor(() => expect(brokerList).toHaveBeenCalled());
        expect(screen.queryByTestId('broker-list-failed')).toBeNull();
    });
});
