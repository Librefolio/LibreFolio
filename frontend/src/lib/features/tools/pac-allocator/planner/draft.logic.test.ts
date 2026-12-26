// @vitest-environment jsdom
/**
 * The planner's draft (`draft.svelte.ts`): what counts as a new state, the user's order of the cards, what a removal
 * takes with it, which rates the scenario needs and the counts of the summary.
 *
 * Elsewhere, and not repeated here: the request it becomes (`request*.test.ts`), the copies into it (`copies*.test.ts`),
 * cash entries and «All the cash» (`cashEntries.test.ts`, `otherCash.test.ts`). jsdom is here for the compile target:
 * in the node environment a `$derived` is computed once and never again (see `request.test.ts`).
 */
import {afterEach, describe, expect, it, vi} from 'vitest';

// source.ts and the tool client import the API client. Nothing here talks to a server.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {applyAddedAssetClassifications, applyAddedAssetPrices, applyAwaitingFxRates, applyLiquidityCopy, draftAssetFromInfo, newCopyRecord} from './copies';
import {liquidityEntryKey, PlannerDraft, routeKey, type DraftAsset} from './draft.svelte';
import {REBALANCER_PLANNER_PROFILE} from './profile';
import type {PlannerSource} from './source';

const AS_OF = '2026-09-16';
const BEFORE = '2026-09-15';

function emptyDraft(): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional');
    draft.data.asOf = AS_OF;
    return draft;
}

/** A hand-typed Asset priced in `currency`; `null` = no price yet. */
function asset(draft: PlannerDraft, key: string, currency: string | null = 'EUR'): DraftAsset {
    const price = currency === null ? null : {amount: '10', currency, quoteBaseQuantity: '1', referenceDate: AS_OF};
    draft.addAsset({...draftAssetFromInfo({id: 1, display_name: key, asset_type: 'ETF', active: true}), key, origin: 'manual', sourceAssetId: null, price});
    return draft.asset(key)!;
}

afterEach(() => vi.useRealTimers());

describe('what counts as a new state', () => {
    it('an empty draft asks no confirmation to leave; the first thing entered does', () => {
        const draft = emptyDraft();
        expect(draft.dirty).toBe(false);

        draft.addManualBroker('Broker probe');

        expect(draft.dirty).toBe(true);
    });

    it('a changed fact gets a new revision, once; the order of the cards gets none', () => {
        const draft = emptyDraft();
        const first = asset(draft, 'asset:1');
        const second = asset(draft, 'asset:2');
        const revision = draft.revision;

        draft.reorderAssets([second.key, first.key]);
        draft.reorderLiquidity(['cash:anything']);
        draft.customLambdaMemory = '3';
        expect(draft.revision, 'presentation only').toBe(revision);

        draft.data.targets[first.key] = '100';
        expect(draft.revision).toBe(revision + 1);
        expect(draft.revision, 'read again, no new number').toBe(revision + 1);
    });

    it('the fidelity changes the state but asks no new preview', () => {
        const draft = emptyDraft();
        const state = draft.fingerprint;
        const preview = draft.previewFingerprint;

        draft.data.fidelity = {kind: 'level', level: 'faithful'};

        expect(draft.fingerprint).not.toBe(state);
        expect(draft.previewFingerprint).toBe(preview);
    });
});

describe('the order of the cards', () => {
    it('the liquidity cards keep the order they were added in, until the user drags them', () => {
        vi.useFakeTimers();
        const draft = emptyDraft();
        vi.setSystemTime(new Date('2026-09-16T10:00:00Z'));
        const first = draft.addContribution('EUR', 'First probe').key;
        vi.setSystemTime(new Date('2026-09-16T10:00:01Z'));
        const cash = draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '5', selected: '5'}).key;
        vi.setSystemTime(new Date('2026-09-16T10:00:02Z'));
        const last = draft.addContribution('EUR', 'Last probe').key;
        const shown = () => draft.liquidityEntries.map((entry) => entry.key);
        const keys = [liquidityEntryKey('contribution', first), liquidityEntryKey('cash', cash), liquidityEntryKey('contribution', last)];
        expect(shown()).toEqual(keys);

        draft.reorderLiquidity([keys[2], keys[0]]);
        expect(shown(), 'the dragged ones first, the rest after').toEqual([keys[2], keys[0], keys[1]]);

        draft.removeContribution(last);
        expect(draft.liquidityOrder, 'a removed card loses its place').toEqual([keys[0]]);
        draft.removeCash(cash);
        expect(shown()).toEqual([keys[0]]);
    });

    it('the Assets and their routes follow the user’s order, and a removed one leaves it', () => {
        const draft = emptyDraft();
        const broker = draft.addManualBroker('Broker probe').key;
        ['asset:1', 'asset:2', 'asset:3'].forEach((key) => asset(draft, key));
        const assets = () => draft.orderedAssets.map((item) => item.key);
        const routes = () => draft.routesOfBroker(broker).map((route) => route.assetKey);

        draft.reorderAssets(['asset:3', 'asset:2']);
        expect(assets()).toEqual(['asset:3', 'asset:2', 'asset:1']);
        expect(routes()).toEqual(['asset:3', 'asset:2', 'asset:1']);

        draft.removeAsset('asset:3');
        expect(draft.assetOrder).toEqual(['asset:2']);
        expect(assets()).toEqual(['asset:2', 'asset:1']);
    });
});

describe('the order mode of a route', () => {
    /** A Broker with a euro mode and a dollar mode. */
    function twoModes() {
        const draft = emptyDraft();
        // The draft's own (reactive) Broker, not the object `addManualBroker` built.
        const broker = draft.broker(draft.addManualBroker('Broker probe').key)!;
        broker.modes.push({...broker.modes[0], key: 'mode:usd', currency: 'USD'});
        const eur = broker.modes[0].key;
        const modeOf = (assetKey: string) => draft.modeFor(assetKey, broker.key)?.key ?? null;
        return {draft, broker, eur, modeOf};
    }

    it('is the mode of the price’s currency, and none without one', () => {
        const {draft, modeOf} = twoModes();
        asset(draft, 'asset:usd', 'USD');
        asset(draft, 'asset:chf', 'CHF');

        expect([modeOf('asset:usd'), modeOf('asset:chf')]).toEqual(['mode:usd', null]);
    });

    it('with no price yet: the valuation currency’s, else the first', () => {
        const {draft, eur, modeOf} = twoModes();
        asset(draft, 'asset:1', null);
        expect(modeOf('asset:1')).toBe(eur);

        draft.data.valuationCurrency = 'USD';
        expect(modeOf('asset:1'), 'the valuation currency’s, though not the first').toBe('mode:usd');

        draft.data.valuationCurrency = 'CHF';
        expect(modeOf('asset:1'), 'none in that currency: the first').toBe(eur);
    });

    it('a Broker that only funds has none, whatever modes it kept', () => {
        const {draft, broker} = twoModes();
        asset(draft, 'asset:1');
        expect(draft.modeFor('asset:1', broker.key), 'control: operative, it has one').not.toBeNull();

        broker.fundingOnly = true;

        expect(draft.modeFor('asset:1', broker.key)).toBeNull();
    });
});

describe('what a removal takes with it', () => {
    /** An operative Broker, a manual account that funds it, a contribution and one Asset with a target and a limit. */
    function scenario() {
        const draft = emptyDraft();
        const broker = draft.addManualBroker('Broker probe').key;
        const cash = draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '100', selected: '50'});
        const contribution = draft.addContribution('EUR', 'Saving probe').key;
        asset(draft, 'asset:1');
        draft.data.targets['asset:1'] = '100';
        draft.setLimit('asset:1', 'minimum', '5');
        const sources = () =>
            draft
                .broker(broker)!
                .funding.map((item) => (item.source.kind === 'cash' ? item.source.cashKey : item.source.contributionKey))
                .sort();
        return {draft, broker, cash, contribution, sources};
    }

    it('a contribution or a cash row takes the transfers it fed', () => {
        const {draft, cash, contribution, sources} = scenario();
        expect(sources(), 'control: both feed the Broker').toEqual([cash.key, contribution].sort());

        draft.removeContribution(contribution);
        expect(sources()).toEqual([cash.key]);

        draft.removeCash(cash.key);
        expect(sources()).toEqual([]);
    });

    it('a Broker takes its cash, its cash entries, its routes and the transfers its cash fed elsewhere', () => {
        const {draft, broker, cash, contribution, sources} = scenario();
        const account = cash.brokerKey;
        draft.addCashEntry(account, 'EUR');

        const impact = draft.brokerRemovalImpact(account);
        expect({cash: impact.cash.map((row) => row.key), funding: impact.funding.map((row) => row.broker.key), entries: impact.cashEntries?.length}).toEqual({cash: [cash.key], funding: [broker], entries: 1});
        expect(draft.brokerRemovalImpact(broker).routes.map((route) => route.assetKey)).toEqual(['asset:1']);

        draft.removeBroker(account);
        expect({cash: draft.data.cash, entries: draft.data.cashEntries, sources: sources()}).toEqual({cash: [], entries: [], sources: [contribution]});

        draft.removeBroker(broker);
        expect(Object.keys(draft.data.routes)).toEqual([]);
    });

    it('an Asset takes its routes, its target and its limit', () => {
        const {draft, broker} = scenario();
        expect(draft.assetRemovalImpact('asset:1')).toMatchObject({target: true, routes: [expect.objectContaining({brokerKey: broker})]});

        draft.removeAsset('asset:1');

        expect({routes: draft.data.routes, targets: draft.data.targets, limits: draft.data.limits}).toEqual({routes: {}, targets: {}, limits: {}});
    });

    it('a limit with both fields cleared is no limit', () => {
        const {draft} = scenario();
        draft.setLimit('asset:1', 'maximum', '10%');
        draft.setLimit('asset:1', 'minimum', ' ');
        expect(draft.data.limits['asset:1']).toEqual({minimum: ' ', maximum: '10%'});

        draft.setLimit('asset:1', 'maximum', '');

        expect(draft.data.limits).toEqual({});
    });

    it('a tax basket takes the choices and the carried losses that named it', () => {
        const draft = emptyDraft();
        const gone = draft.addBasket('Gone probe').key;
        const kept = draft.addBasket('Kept probe').key;
        draft.setAssetTax('asset:1', {gainBasket: gone, lossBasket: gone});
        draft.setAssetTax('asset:2', {gainBasket: kept, lossBasket: kept});
        draft.setCarriedLoss('scope', gone, '5');
        draft.setCarriedLoss('scope', kept, '7');

        draft.removeBasket(gone);

        expect(draft.data.tax.baskets.map((basket) => basket.key)).toEqual([kept]);
        expect(draft.data.tax.assets).toEqual({'asset:1': {}, 'asset:2': {gainBasket: kept, lossBasket: kept}});
        expect([draft.carriedLoss('scope', gone), draft.carriedLoss('scope', kept)]).toEqual(['', '7']);
    });

    it('replacing a Broker or an Asset the draft does not hold adds nothing', () => {
        const {draft, broker} = scenario();
        const state = draft.fingerprint;

        draft.replaceBroker({...draft.broker(broker)!, key: 'broker:404'});
        draft.replaceAsset({...draft.asset('asset:1')!, key: 'asset:404'});

        expect(draft.fingerprint).toBe(state);
    });
});

describe('the rates the scenario needs', () => {
    /** One dollar Asset, bought by a euro-valued scenario whose money is in euro. */
    function dollars() {
        const draft = emptyDraft();
        const broker = draft.broker(draft.addManualBroker('Broker probe').key)!;
        broker.modes[0].currency = 'USD';
        const cash = draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '100', selected: '50'});
        asset(draft, 'asset:usd', 'USD');
        return {draft, broker: broker.key, cash};
    }

    it('one pair that both values and converts', () => {
        const {draft} = dollars();

        expect(draft.requiredPairs).toEqual(['EUR/USD']);
        expect(draft.fxPurpose('EUR/USD')).toBe('both');
        expect(draft.fxNeeded).toBe(true);
    });

    it('only values once no route would convert', () => {
        const {draft, broker} = dollars();
        draft.data.routes[routeKey('asset:usd', broker)].enabled = false;

        expect({needed: draft.requiredPairs, purpose: draft.fxPurpose('EUR/USD')}).toEqual({needed: ['EUR/USD'], purpose: 'valuation'});
    });

    it('only converts between two currencies that are not the valuation one', () => {
        const {draft} = dollars();
        draft.data.cash[0].currency = 'CHF';

        expect(draft.requiredPairs).toEqual(['CHF/EUR', 'CHF/USD', 'EUR/USD']);
        expect([draft.fxPurpose('CHF/USD'), draft.fxPurpose('CHF/EUR'), draft.fxPurpose('EUR/USD')]).toEqual(['conversion', 'valuation', 'valuation']);
    });

    it('money of a transfer switched off is not converted at that Broker', () => {
        const {draft, broker} = dollars();
        draft.broker(broker)!.funding.forEach((item) => (item.enabled = false));

        expect(draft.conversionPairs).toEqual([]);
    });

    it('with none needed, the FX step leaves the wizard', () => {
        const draft = emptyDraft();
        draft.addManualBroker('Broker probe');
        asset(draft, 'asset:1');

        expect({needed: draft.fxNeeded, step: draft.visibleSteps.includes('fx')}).toEqual({needed: false, step: false});

        draft.asset('asset:1')!.price!.currency = 'USD';
        expect(draft.visibleSteps.includes('fx')).toBe(true);
    });

    it('the Tax step is there only when the plan may sell', () => {
        const draft = new PlannerDraft('EUR', 'invest_only', REBALANCER_PLANNER_PROFILE);
        expect(draft.visibleSteps.includes('tax')).toBe(false);

        draft.data.policy = 'invest_and_sell';

        expect(draft.visibleSteps.includes('tax')).toBe(true);
    });
});

describe('the counts of the summary: copied, modified, by hand, stale', () => {
    function snapshot(parts: Partial<PlannerSource> = {}): PlannerSource {
        return {asOf: AS_OF, targetCurrency: 'EUR', generatedAt: `${AS_OF}T10:00:00Z`, provenance: [], assets: [], brokers: [], holdings: [], cash: [], prices: [], classifications: [], fxQuotes: [], currentDistribution: null, issues: [], ...parts};
    }

    /** All copied, quoted on `date`: a Broker with its cash, one dollar Asset with its composition, and their rate. */
    function copied(date: string): PlannerDraft {
        const draft = emptyDraft();
        const source = snapshot({
            assets: [{asset_id: 'asset:1', source_asset_id: 1, name: 'ETF probe', ticker: null, asset_class: 'ETF', icon_url: null, active: true, provenance_id: 'p:asset'}],
            brokers: [{broker_id: 'broker:7', source_broker_id: 7, name: 'Broker probe', icon_url: null, access_role: 'OWNER', ownership_share: '1', observed_currencies: ['EUR'], active: true, operating_profile_status: 'not_available', operating_profile: null, provenance_id: 'p:broker'}],
            cash: [{cash_id: 'cash:broker:7:EUR', broker_id: 'broker:7', currency: 'EUR', custody_amount: '100', ownership_share: '1', economic_amount: '100', provenance_id: 'p:cash'}],
            prices: [{price_id: 'price:1', asset_id: 'asset:1', amount: '10', currency: 'USD', quote_base_quantity: '1', reference_date: date, source: 'probe', days_before_requested: 0, provenance_id: 'p:price'}],
            classifications: [{classification_id: 'class:1', asset_id: 'asset:1', dimension: 'sector', category_id: 'technology', label: 'Technology', weight: '1', provenance_id: 'p:class'}],
            fxQuotes: [{fx_quote_id: 'fx:1', pair: 'EUR/USD', rate: '1.1', reference_date: date, source: 'ECB', days_before_requested: 0, provenance_id: 'p:fx'}],
        });
        applyLiquidityCopy(draft, source, newCopyRecord(draft, 'liquidity', source), [7]);
        draft.addAsset(draftAssetFromInfo({id: 1, display_name: 'ETF probe', asset_type: 'ETF', active: true}));
        applyAddedAssetPrices(draft, source, newCopyRecord(draft, 'prices', source), [1]);
        applyAddedAssetClassifications(draft, source, newCopyRecord(draft, 'classifications', source), [1]);
        applyAwaitingFxRates(draft, source, newCopyRecord(draft, 'fx', source), ['EUR/USD']);
        return draft;
    }

    it('everything copied today: the Broker, the cash, the price, the composition and the rate', () => {
        expect(copied(AS_OF).factCounts).toEqual({copied: 5, manual: 0, modified: 0, stale: 0});
    });

    it('a price and a rate of an earlier day are stale', () => {
        expect(copied(BEFORE).factCounts).toEqual({copied: 5, manual: 0, modified: 0, stale: 2});
    });

    it('a copied figure the user changes counts as modified, and no longer as stale', () => {
        const draft = copied(BEFORE);
        draft.asset('asset:1')!.price!.amount = '12';
        draft.asset('asset:1')!.exposures[0].weightPercent = '50';
        draft.fx('EUR/USD')!.rate = '1.2';

        expect(draft.factCounts).toEqual({copied: 2, manual: 0, modified: 3, stale: 0});
    });

    it('what the user types counts as by hand', () => {
        const draft = emptyDraft();
        draft.addManualBroker('Broker probe');
        draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '5', selected: '5'});
        draft.addContribution('EUR', 'Saving probe');
        asset(draft, 'asset:1', 'USD').exposures.push({key: 'exposure:1', dimension: 'sector', categoryId: 'technology', label: 'Technology', weightPercent: '100', provenanceId: null});
        draft.ensureFx('EUR/USD').rate = '1.1';
        draft.ensureFx('CHF/EUR').rate = '1';

        // Two Brokers, the cash, the contribution, the price, the composition and the one rate the scenario needs.
        expect(draft.factCounts).toEqual({copied: 0, manual: 7, modified: 0, stale: 0});
    });
});
