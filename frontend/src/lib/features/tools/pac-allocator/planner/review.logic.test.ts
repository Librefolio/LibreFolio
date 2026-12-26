// @vitest-environment jsdom
/**
 * The Review step (`review.ts`): the counts of each section and the list of facts the calculation receives, each with
 * where it comes from and how old it is.
 *
 * Ids, counts, origins and dates only; no amount is formatted and no sentence is read. The Rebalancer's positions and
 * average costs are in `review.rebalancer.test.ts`. jsdom is here for the compile target of `draft.svelte.ts`, as in
 * `request.test.ts`.
 */
import {describe, expect, it, vi} from 'vitest';

// source.ts and the tool client import the API client. Nothing here talks to a server.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {applyAddedAssetPrices, applyAwaitingFxRates, applyLiquidityCopy, draftAssetFromInfo, newCopyRecord, setPriceManual, setRateManual} from './copies';
import {PlannerDraft} from './draft.svelte';
import {factOriginState, sectionCounts, snapshotFacts, type FactKind, type SnapshotFact} from './review';
import type {PlannerSource} from './source';

const OWNER = 7;
const PAIR = 'EUR/USD';
const AS_OF = '2026-09-16';
const BEFORE = '2026-09-15';

function snapshot(parts: Partial<PlannerSource> = {}): PlannerSource {
    return {asOf: AS_OF, targetCurrency: 'EUR', generatedAt: `${AS_OF}T10:00:00Z`, provenance: [], assets: [], brokers: [], holdings: [], cash: [], prices: [], classifications: [], fxQuotes: [], currentDistribution: null, issues: [], ...parts};
}

/** Reads the euro cash (100) of the owned Broker into the draft. */
function copyCash(draft: PlannerDraft): void {
    const source = snapshot({
        brokers: [{broker_id: `broker:${OWNER}`, source_broker_id: OWNER, name: 'Broker probe', icon_url: null, access_role: 'OWNER', ownership_share: '1', observed_currencies: ['EUR'], active: true, operating_profile_status: 'not_available', operating_profile: null, provenance_id: 'p:broker'}],
        cash: [{cash_id: `cash:broker:${OWNER}:EUR`, broker_id: `broker:${OWNER}`, currency: 'EUR', custody_amount: '100', ownership_share: '1', economic_amount: '100', provenance_id: 'p:cash'}],
    });
    applyLiquidityCopy(draft, source, newCopyRecord(draft, 'liquidity', source), [OWNER]);
}

/** Adds Asset `id` from LibreFolio and reads its price: 10 dollars, quoted on `date`. */
function copyAsset(draft: PlannerDraft, id: number, name: string, date: string, ticker = ''): void {
    draft.addAsset(draftAssetFromInfo({id, display_name: name, identifier_ticker: ticker, asset_type: 'ETF', active: true}));
    const source = snapshot({
        assets: [{asset_id: `asset:${id}`, source_asset_id: id, name, ticker: ticker || null, asset_class: 'ETF', icon_url: null, active: true, provenance_id: 'p:asset'}],
        prices: [{price_id: `price:${id}`, asset_id: `asset:${id}`, amount: '10', currency: 'USD', quote_base_quantity: '1', reference_date: date, source: 'probe', days_before_requested: 0, provenance_id: `p:price:${id}`}],
    });
    applyAddedAssetPrices(draft, source, newCopyRecord(draft, 'prices', source), [id]);
}

function copyRate(draft: PlannerDraft, date: string): void {
    const source = snapshot({fxQuotes: [{fx_quote_id: 'fx:probe', pair: PAIR, rate: '1.1', reference_date: date, source: 'ECB', days_before_requested: 0, provenance_id: 'p:fx'}]});
    applyAwaitingFxRates(draft, source, newCopyRecord(draft, 'fx', source), [PAIR]);
}

/** Everything copied from LibreFolio: cash, one Asset priced in dollars and the rate, all of the given date. */
function copied(date = AS_OF): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional');
    draft.data.asOf = AS_OF;
    copyCash(draft);
    copyAsset(draft, 1, 'ETF probe', date, 'PRB');
    copyRate(draft, date);
    return draft;
}

const factsOf = (draft: PlannerDraft, kind: FactKind): SnapshotFact[] => snapshotFacts(draft).filter((fact) => fact.kind === kind);
function factOf(draft: PlannerDraft, kind: FactKind): SnapshotFact {
    const found = factsOf(draft, kind);
    expect(found, `control: one ${kind} fact`).toHaveLength(1);
    return found[0];
}
const provenance = (fact: SnapshotFact) => ({origin: fact.origin, modified: fact.modified, referenceDate: fact.referenceDate, stale: fact.stale, shown: factOriginState(fact)});
const untouched = (referenceDate: string | null = AS_OF, stale = false) => ({origin: 'copied', modified: false, referenceDate, stale, shown: 'librefolio'});

describe('factOriginState', () => {
    it.each<['copied' | 'manual', boolean, 'librefolio' | 'manual' | 'modified']>([
        ['copied', false, 'librefolio'],
        ['manual', false, 'manual'],
        ['copied', true, 'modified'],
        ['manual', true, 'modified'],
    ])('a %s fact, modified %s, reads «%s»', (origin, modified, shown) => {
        expect(factOriginState({origin, modified})).toBe(shown);
    });
});

describe('a copied price and rate: origin and age', () => {
    it.each<[string, string, boolean]>([
        ['of the scenario’s day are not stale', AS_OF, false],
        ['of the day before are stale', BEFORE, true],
    ])('quotes %s', (_case, date, stale) => {
        const draft = copied(date);

        expect(provenance(factOf(draft, 'price'))).toEqual(untouched(date, stale));
        expect(provenance(factOf(draft, 'fx'))).toEqual(untouched(date, stale));
        expect({prices: sectionCounts(draft).assets.stale, fx: sectionCounts(draft).fx.stale}).toEqual({prices: stale ? 1 : 0, fx: stale ? 1 : 0});
    });

    it('a quote with no date is not stale', () => {
        const draft = copied(AS_OF);
        draft.asset('asset:1')!.price!.referenceDate = '';
        draft.asset('asset:1')!.copiedPrice!.referenceDate = '';

        expect(provenance(factOf(draft, 'price'))).toEqual(untouched(null, false));
    });

    it('edited, they read modified, and lose the date and the age of the copy', () => {
        const draft = copied(BEFORE);
        draft.asset('asset:1')!.price!.amount = '12';
        draft.fx(PAIR)!.rate = '1.2';

        const changed = {origin: 'copied', modified: true, referenceDate: null, stale: false, shown: 'modified'};
        expect(provenance(factOf(draft, 'price'))).toEqual(changed);
        expect(provenance(factOf(draft, 'fx'))).toEqual(changed);
        expect({prices: sectionCounts(draft).assets.stale, fx: sectionCounts(draft).fx.stale}).toEqual({prices: 0, fx: 0});
    });

    it('turned to Manual, they are the user’s own and read modified even at the same figure', () => {
        const draft = copied(BEFORE);
        setPriceManual(draft, 'asset:1', true, 'USD');
        setRateManual(draft, PAIR, true);

        const own = {origin: 'manual', modified: true, referenceDate: null, stale: false, shown: 'modified'};
        expect(provenance(factOf(draft, 'price'))).toEqual(own);
        expect(provenance(factOf(draft, 'fx'))).toEqual(own);
    });
});

describe('snapshotFacts: what the calculation receives', () => {
    it('lists each fact under its step, with what it is about and its value as typed', () => {
        const draft = copied();
        const facts = snapshotFacts(draft);

        expect(facts.map((fact) => [fact.id, fact.step, fact.entity])).toEqual([
            [`broker|broker:${OWNER}`, 'brokers', 'Broker probe'],
            [`cash|cash:broker:${OWNER}:EUR`, 'liquidity', 'Broker probe'],
            ['price|asset:1', 'assets', 'PRB ETF probe'],
            [`fx|${PAIR}`, 'fx', PAIR],
        ]);
        expect(facts.map((fact) => fact.subject)).toEqual([
            {type: 'broker', brokerKey: `broker:${OWNER}`},
            {type: 'cash', brokerKey: `broker:${OWNER}`, currency: 'EUR'},
            {type: 'asset', assetKey: 'asset:1'},
            {type: 'pair', base: 'EUR', quote: 'USD'},
        ]);
        expect(facts.map((fact) => fact.value)).toEqual([
            {kind: 'modes', currencies: ['EUR'], fundingOnly: false},
            {kind: 'money', amount: '100', currency: 'EUR', selected: '100'},
            {kind: 'price', amount: '10', currency: 'USD', units: '1'},
            {kind: 'rate', rate: '1.1'},
        ]);
    });

    it('a cash row with nothing to use carries no amount to use; a contribution is the user’s own', () => {
        const draft = copied();
        draft.cashRow(`cash:broker:${OWNER}:EUR`)!.selected = ' ';
        draft.addContribution('EUR', 'Saving probe');
        // Written on the draft's own row: the object `addContribution` returns is not the one the draft holds.
        draft.data.contributions[0].amount = '25';

        expect(factOf(draft, 'cash').value).toEqual({kind: 'money', amount: '100', currency: 'EUR', selected: null});
        const fact = factOf(draft, 'contribution');
        expect({entity: fact.entity, value: fact.value, subject: fact.subject, shown: factOriginState(fact)}).toEqual({entity: 'Saving probe', value: {kind: 'money', amount: '25', currency: 'EUR', selected: null}, subject: {type: 'contribution', currency: 'EUR'}, shown: 'manual'});
    });

    it('a pair with no rate has no rate fact, and an Asset with no price no price fact', () => {
        const draft = copied();
        const kinds = () => snapshotFacts(draft).map((fact) => fact.kind);

        draft.fx(PAIR)!.rate = ' ';
        expect(draft.requiredPairs, 'control: the pair is still needed').toEqual([PAIR]);
        expect(kinds()).toEqual(['broker', 'cash', 'price']);

        draft.asset('asset:1')!.price = null;
        expect(kinds()).toEqual(['broker', 'cash']);
    });

    it('a price typed for an Asset typed by hand is manual, under the name alone', () => {
        const draft = copied();
        draft.addAsset({...draftAssetFromInfo({id: 2, display_name: 'Typed probe', active: true}), key: 'manual-asset:2', sourceAssetId: null, price: {amount: '3', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: BEFORE}});

        const typed = factsOf(draft, 'price').find((fact) => fact.id === 'price|manual-asset:2')!;

        expect({entity: typed.entity, ...provenance(typed)}).toEqual({entity: 'Typed probe', origin: 'manual', modified: false, referenceDate: null, stale: false, shown: 'manual'});
    });

    it('a copied Broker whose modes the user changed reads modified', () => {
        const draft = copied();
        const broker = draft.data.brokers[0];
        broker.copiedModes = [{...broker.modes[0]}];
        expect(factOriginState(factOf(draft, 'broker')), 'control: same modes as the copy').toBe('librefolio');

        broker.modes[0].step = '2';

        expect(factOriginState(factOf(draft, 'broker'))).toBe('modified');
    });
});

describe('sectionCounts: a count per section, no amount', () => {
    it('counts the money the plan uses, not the rows left empty, and each currency once', () => {
        const draft = copied();
        draft.addContribution('USD', 'Saving probe');
        draft.data.contributions[0].amount = '25';
        draft.addContribution('CHF', 'Empty probe');
        draft.addContribution('EUR', 'Second probe');
        draft.data.contributions[2].amount = '5';

        expect(sectionCounts(draft).liquidity).toEqual({sources: 3, cash: 1, contributions: 2, currencies: ['EUR', 'USD']});

        draft.cashRow(`cash:broker:${OWNER}:EUR`)!.selected = '';
        expect(sectionCounts(draft).liquidity).toEqual({sources: 2, cash: 0, contributions: 2, currencies: ['EUR', 'USD']});
    });

    it('counts the Brokers by role, their order modes and the transfers on', () => {
        const draft = copied();
        draft.addManualBroker('Second probe');
        draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '50', selected: '50'});
        draft.data.brokers[0].modes.push({...draft.data.brokers[0].modes[0], key: 'mode:usd', currency: 'USD'});
        const transfers = draft.data.brokers.reduce((n, broker) => n + broker.funding.filter((item) => item.enabled).length, 0);

        expect(sectionCounts(draft).brokers).toEqual({operative: 2, fundingOnly: 1, modes: 3, fundingRoutes: transfers, positionsOnly: 0});
        expect(transfers, 'control: there are transfers to count').toBeGreaterThan(0);
        draft.data.brokers[0].funding.forEach((item) => (item.enabled = false));
        expect(sectionCounts(draft).brokers.fundingRoutes).toBeLessThan(transfers);
    });

    it('counts the Assets priced, missing a price and classified, and the routes switched on', () => {
        const draft = copied();
        copyAsset(draft, 2, 'Second probe', AS_OF);
        draft.asset('asset:2')!.price = null;
        draft.asset('asset:2')!.exposures.push({key: 'exposure:probe', dimension: 'sector', categoryId: 'technology', label: 'Technology', weightPercent: '100', provenanceId: null});

        expect(sectionCounts(draft).assets).toEqual({count: 2, priced: 1, missing: 1, stale: 0, withExposures: 1, positions: 0});
        draft.addManualBroker('Second probe');
        expect(sectionCounts(draft).routing, 'two Brokers buy each Asset').toEqual({enabled: 4, assetsWithRoute: 2});

        const routesOfSecond = Object.values(draft.data.routes).filter((route) => route.assetKey === 'asset:2');
        routesOfSecond[0].enabled = false;
        expect(sectionCounts(draft).routing).toEqual({enabled: 3, assetsWithRoute: 2});
        routesOfSecond[1].enabled = false;
        expect(sectionCounts(draft).routing).toEqual({enabled: 2, assetsWithRoute: 1});
    });

    it('a cash entry of the PAC counts among the targets only with a weight; a limit counts on any row', () => {
        const draft = copied();
        draft.data.targets['asset:1'] = '100';
        const entry = draft.addCashEntry(`broker:${OWNER}`, 'EUR');
        draft.setLimit(entry.key, 'minimum', '5');

        expect(sectionCounts(draft).targets).toEqual({entries: 1, count: 1, limited: 1});

        draft.data.targets[entry.key] = '10';
        expect(sectionCounts(draft).targets).toEqual({entries: 2, count: 2, limited: 1});
    });

    it('counts the pairs needed, rated and missing, the conversions and the spread typed', () => {
        const draft = copied();
        draft.data.fxSpreadPercent = '0.5';
        const needed = draft.requiredPairs.length;

        expect(sectionCounts(draft).fx).toMatchObject({needed, pairs: 1, missing: needed - 1, spreadPercent: '0.5', conversions: draft.conversionPairs.length});

        draft.fx(PAIR)!.rate = ' ';
        expect(sectionCounts(draft).fx).toMatchObject({pairs: 0, missing: needed});
    });

    it('says the strategy and the fidelity chosen, and no sale for the PAC', () => {
        const draft = copied();

        const counts = sectionCounts(draft);

        expect(counts.scenario).toEqual({currency: 'EUR'});
        expect(counts.strategy).toEqual({policy: 'proportional', fidelity: draft.data.fidelity});
        expect(counts.tax).toMatchObject({brokers: 0, saleRoutes: 0});
    });
});
