// @vitest-environment jsdom
/**
 * The explicit copies into the draft (`copies.ts`): what a second copy may overwrite, what it leaves to the user, and
 * what each read reports back.
 *
 * The rule under all of them: a copied fact follows LibreFolio only while the user has not changed it.
 *
 * Elsewhere, and not repeated here: positions and their average cost (`copies.positions.test.ts`), a Broker's operating
 * profile (`copies.profile.test.ts`), the issues a re-read reports (`copies.refresh.test.ts`), what the FX step
 * remembers about each pair (`fxRead.test.ts`), the INDEX filter (`copies.index.test.ts`).
 *
 * Snapshots are written as the parser maps them (`source.ts`); nothing here talks to a server. jsdom is here for the
 * compile target of `draft.svelte.ts`, as in `request.test.ts`.
 */
import {describe, expect, it, vi} from 'vitest';

// source.ts and the tool client import the API client. Nothing here talks to a server.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {
    applyAddedAssetClassifications,
    applyAddedAssetPrices,
    applyAwaitingFxRates,
    applyBrokerCopy,
    applyDistribution,
    applyLiquidityCopy,
    copiedOnly,
    distributionProposal,
    draftAssetFromInfo,
    lackingDimensions,
    newCopyRecord,
    ownedAssets,
    plannerAssetClass,
    refreshCopiedFacts,
    refreshPlan,
    resolveConflicts,
    setPriceManual,
    setRateManual,
    type CopyOutcome,
} from './copies';
import {PlannerDraft, type CopyKind, type CopyRecord, type DraftAsset} from './draft.svelte';
import type {PlannerSource, SourceBroker, SourceCash, SourceClassification, SourceCurrentDistribution, SourceCurrentWeight, SourceFxQuote, SourceIssue, SourcePrice} from './source';

const OWNER = 7;
const OTHER = 9;
const PAIR = 'EUR/USD';
const AS_OF = '2026-09-16';

function snapshot(parts: Partial<PlannerSource> = {}): PlannerSource {
    return {asOf: AS_OF, targetCurrency: 'EUR', generatedAt: `${AS_OF}T10:00:00Z`, provenance: [], assets: [], brokers: [], holdings: [], cash: [], prices: [], classifications: [], fxQuotes: [], currentDistribution: null, issues: [], ...parts};
}

function broker(id = OWNER, name = 'Broker probe'): SourceBroker {
    return {broker_id: `broker:${id}`, source_broker_id: id, name, icon_url: null, access_role: 'OWNER', ownership_share: '1', observed_currencies: ['EUR'], active: true, operating_profile_status: 'not_available', operating_profile: null, provenance_id: `p:broker:${id}`};
}

function balance(amount: string, share = '1', currency = 'EUR', id = OWNER): SourceCash {
    return {cash_id: `cash:broker:${id}:${currency}`, broker_id: `broker:${id}`, currency, custody_amount: amount, ownership_share: share, economic_amount: amount, provenance_id: `p:cash:${id}:${currency}`};
}

const assetRow = (id: number, name: string, assetClass = 'ETF') => ({asset_id: `asset:${id}`, source_asset_id: id, name, ticker: null, asset_class: assetClass, icon_url: null, active: true, provenance_id: `p:asset:${id}`});

function quoted(id: number, amount: string | null, currency: string | null = 'EUR', date: string | null = AS_OF): SourcePrice {
    return {price_id: `price:${id}`, asset_id: `asset:${id}`, amount, currency, quote_base_quantity: '1', reference_date: date, source: 'probe', days_before_requested: 0, provenance_id: `p:price:${id}`};
}

function rate(value: string | null): SourceFxQuote {
    return {fx_quote_id: `fx:${PAIR}`, pair: PAIR, rate: value, reference_date: AS_OF, source: 'ECB', days_before_requested: 0, provenance_id: 'p:fx'};
}

function classified(id: number, dimension: SourceClassification['dimension'], category: string | null, weight: string | null): SourceClassification {
    return {classification_id: `class:${id}:${dimension}:${category}`, asset_id: `asset:${id}`, dimension, category_id: category, label: category, weight, provenance_id: `p:class:${id}`};
}

function copyOf(draft: PlannerDraft, kind: CopyKind, source: PlannerSource): CopyRecord {
    return newCopyRecord(draft, kind, source);
}

function liquidity(draft: PlannerDraft, amount: string, share = '1'): {outcome: CopyOutcome; record: CopyRecord} {
    const source = snapshot({brokers: [broker()], cash: [balance(amount, share)]});
    const record = copyOf(draft, 'liquidity', source);
    return {outcome: applyLiquidityCopy(draft, source, record, [OWNER]), record};
}

function emptyDraft(): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional');
    draft.data.asOf = AS_OF;
    return draft;
}

const CASH_KEY = `cash:broker:${OWNER}:EUR`;
const cashRow = (draft: PlannerDraft) => draft.cashRow(CASH_KEY)!;

/** A LibreFolio Asset added from the search: no price, no composition yet. */
function added(draft: PlannerDraft, id: number, name: string): DraftAsset {
    draft.addAsset(draftAssetFromInfo({id, display_name: name, asset_type: 'ETF', active: true}));
    return draft.asset(`asset:${id}`)!;
}

/** The first read of the price of the Assets `ids`, as after adding them. */
function priced(draft: PlannerDraft, ids: number[], prices: SourcePrice[]): CopyOutcome {
    const source = snapshot({assets: ids.map((id) => assetRow(id, `Asset ${id}`)), prices});
    return applyAddedAssetPrices(draft, source, copyOf(draft, 'prices', source), ids);
}

describe('a copy of the liquidity', () => {
    it.each<[string, string, string]>([
        ['a balance: all of it', '100', '100'],
        ['an empty account: all of it, which is zero', '0', '0'],
        ['an overdraft: nothing to use', '-5', ''],
    ])('a first copy proposes to use, for %s', (_case, amount, selected) => {
        const draft = emptyDraft();

        const {outcome} = liquidity(draft, amount);

        expect({applied: outcome.applied, available: cashRow(draft).available, selected: cashRow(draft).selected}).toEqual({applied: 1, available: amount, selected});
    });

    it('a second copy of the same balance counts it unchanged and takes the new copy and share', () => {
        const draft = emptyDraft();
        liquidity(draft, '100');
        cashRow(draft).selected = '40';

        const {outcome, record} = liquidity(draft, '100', '0.5');

        expect({applied: outcome.applied, unchanged: outcome.unchanged, conflicts: outcome.conflicts.length}).toEqual({applied: 0, unchanged: 1, conflicts: 0});
        expect({selected: cashRow(draft).selected, share: cashRow(draft).ownershipShare, copyId: cashRow(draft).stamp?.copyId}).toEqual({selected: '40', share: '0.5', copyId: record.copyId});
    });

    it.each<[string, string, string]>([
        ['«all», which follows the new balance', '100', '250'],
        ['empty, which stays empty', '', ''],
    ])('a changed balance is applied when the amount to use is %s', (_case, before, after) => {
        const draft = emptyDraft();
        liquidity(draft, '100');
        cashRow(draft).selected = before;

        const {outcome} = liquidity(draft, '250', '0.5');

        expect({applied: outcome.applied, conflicts: outcome.conflicts.length}).toEqual({applied: 1, conflicts: 0});
        expect({available: cashRow(draft).available, selected: cashRow(draft).selected, share: cashRow(draft).ownershipShare}).toEqual({available: '250', selected: after, share: '0.5'});
    });

    it('a changed balance under an amount the user chose is a conflict, and nothing moves', () => {
        const draft = emptyDraft();
        const first = liquidity(draft, '100');
        cashRow(draft).selected = '40';

        const {outcome} = liquidity(draft, '250');

        expect(outcome.applied).toBe(0);
        expect(outcome.conflicts).toEqual([expect.objectContaining({cashKey: CASH_KEY, label: 'Broker probe', currency: 'EUR', previous: '100', incoming: '250', selected: '40'})]);
        expect({available: cashRow(draft).available, selected: cashRow(draft).selected, copyId: cashRow(draft).stamp?.copyId}).toEqual({available: '100', selected: '40', copyId: first.record.copyId});
    });

    it.each<['keep' | 'update', string]>([
        ['keep', '100'],
        ['update', '250'],
    ])('resolving a conflict with «%s» leaves %s available and the user’s amount alone', (choice, available) => {
        const draft = emptyDraft();
        const first = liquidity(draft, '100');
        cashRow(draft).selected = '40';
        const second = liquidity(draft, '250', '0.5');

        resolveConflicts(draft, second.record, second.outcome.conflicts, choice);

        const copyId = choice === 'update' ? second.record.copyId : first.record.copyId;
        expect({available: cashRow(draft).available, selected: cashRow(draft).selected, share: cashRow(draft).ownershipShare, copyId: cashRow(draft).stamp?.copyId}).toEqual({available, selected: '40', share: choice === 'update' ? '0.5' : '1', copyId});
    });

    it('a conflict resolved after a later copy of the Broker still points to a copy the draft holds', () => {
        const draft = emptyDraft();
        liquidity(draft, '100');
        cashRow(draft).selected = '40';
        const second = liquidity(draft, '250');
        const later = snapshot({brokers: [broker()]});
        applyBrokerCopy(draft, later, copyOf(draft, 'brokers', later), [OWNER]);
        expect(draft.data.copies[second.record.copyId], 'control: nothing names the second copy any more').toBeUndefined();

        resolveConflicts(draft, second.record, second.outcome.conflicts, 'update');

        expect(cashRow(draft).stamp?.copyId).toBe(second.record.copyId);
        expect(draft.data.copies[second.record.copyId]).toBeDefined();
    });

    it('takes the picked Brokers only, their cash and their problems', () => {
        const draft = emptyDraft();
        const about = (id: number): SourceIssue => ({code: `probe.${id}`, kind: 'missing', severity: 'warning', path: {kind: 'entity', section: 'brokers', entity_kind: 'broker', entity_id: `broker:${id}`}, params: []});
        const general: SourceIssue = {code: 'probe.general', kind: 'info', severity: 'info', path: {kind: 'root'}, params: []};
        const source = snapshot({brokers: [broker(), broker(OTHER, 'Other probe')], cash: [balance('100'), balance('5', '1', 'EUR', OTHER), balance('7', '1', 'EUR', 404)], issues: [about(OWNER), about(OTHER), general]});

        const outcome = applyLiquidityCopy(draft, source, copyOf(draft, 'liquidity', source), [OWNER]);

        expect(draft.data.cash.map((row) => row.key)).toEqual([CASH_KEY]);
        expect(draft.data.brokers.map((row) => row.key)).toEqual([`broker:${OWNER}`]);
        expect(outcome.issues.map((issue) => issue.code)).toEqual([`probe.${OWNER}`, 'probe.general']);
    });
});

describe('the price of a LibreFolio Asset: Auto or Manual', () => {
    /** An Asset whose price was read: 10 EUR. */
    function read(): {draft: PlannerDraft; asset: DraftAsset} {
        const draft = emptyDraft();
        added(draft, 1, 'ETF probe');
        priced(draft, [1], [quoted(1, '10')]);
        return {draft, asset: draft.asset('asset:1')!};
    }

    it('Manual starts from the price on screen; what is typed leaves the copy alone, and Auto puts it back', () => {
        const {draft, asset} = read();

        setPriceManual(draft, asset.key, true, 'USD');
        expect(asset.price).toEqual({amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: AS_OF});
        asset.price!.amount = '12';
        expect(asset.copiedPrice!.amount).toBe('10');

        setPriceManual(draft, asset.key, false, 'USD');
        expect({manual: asset.priceManual, amount: asset.price!.amount}).toEqual({manual: false, amount: '10'});
    });

    it('asking for Auto what is already Auto keeps what is typed', () => {
        const {draft, asset} = read();
        asset.price!.amount = '12';

        setPriceManual(draft, asset.key, false, 'USD');

        expect(asset.price!.amount).toBe('12');
    });

    it('with no price yet, Manual is an empty amount in the currency given, at the scenario date; Auto empties it for the next read', () => {
        const draft = emptyDraft();
        const asset = added(draft, 1, 'ETF probe');

        setPriceManual(draft, asset.key, true, 'USD');
        expect(asset.price).toEqual({amount: '', currency: 'USD', quoteBaseQuantity: '1', referenceDate: AS_OF});

        setPriceManual(draft, asset.key, false, 'USD');
        expect(asset.price).toBeNull();
    });

    it('an Asset typed by hand has no Auto to choose', () => {
        const draft = emptyDraft();
        draft.addAsset({...draftAssetFromInfo({id: 1, display_name: 'Typed probe', active: true}), key: 'manual-asset:1', sourceAssetId: null});

        setPriceManual(draft, 'manual-asset:1', true, 'USD');

        expect({manual: draft.asset('manual-asset:1')!.priceManual, price: draft.asset('manual-asset:1')!.price}).toEqual({manual: false, price: null});
    });
});

describe('the rate of a pair: Auto or Manual', () => {
    /** The FX step's read of the pair, quoting `value`. */
    function readRate(draft: PlannerDraft, value: string | null): CopyOutcome {
        const source = snapshot({fxQuotes: [rate(value)]});
        return applyAwaitingFxRates(draft, source, copyOf(draft, 'fx', source), [PAIR]);
    }

    it('Auto puts the copied rate back over the one typed', () => {
        const draft = emptyDraft();
        readRate(draft, '1.1');
        setRateManual(draft, PAIR, true);
        expect(draft.fx(PAIR)!.rate, 'Manual starts from the rate on screen').toBe('1.1');
        draft.fx(PAIR)!.rate = '1.5';

        setRateManual(draft, PAIR, false);

        expect({manual: draft.fx(PAIR)!.manual, rate: draft.fx(PAIR)!.rate}).toEqual({manual: false, rate: '1.1'});
    });

    it('with no copied rate, Auto empties it for the next read', () => {
        const draft = emptyDraft();
        setRateManual(draft, PAIR, true);
        draft.fx(PAIR)!.rate = '1.5';

        setRateManual(draft, PAIR, false);

        expect(draft.fx(PAIR)!.rate).toBe('');
    });

    it('asking for Auto what is already Auto keeps what is typed', () => {
        const draft = emptyDraft();
        readRate(draft, '1.1');
        draft.fx(PAIR)!.rate = '1.5';

        setRateManual(draft, PAIR, false);

        expect(draft.fx(PAIR)!.rate).toBe('1.5');
    });

    it.each<[string, (draft: PlannerDraft) => void, string]>([
        ['typed while the read was running', (draft) => (draft.ensureFx(PAIR).rate = '9'), '9'],
        ['left to the user, still empty', (draft) => setRateManual(draft, PAIR, true), ''],
    ])('the read leaves a rate %s', (_case, change, expected) => {
        const draft = emptyDraft();
        change(draft);

        const outcome = readRate(draft, '1.1');

        expect({applied: outcome.applied, rate: draft.fx(PAIR)!.rate}).toEqual({applied: 0, rate: expected});
    });

    it('the read names a pair LibreFolio has no rate for, and adds nothing', () => {
        const draft = emptyDraft();

        const outcome = readRate(draft, null);

        expect({applied: outcome.applied, missing: outcome.missing, rows: draft.data.fxRates}).toEqual({applied: 0, missing: [PAIR], rows: []});
    });
});

describe('the reads that follow an added Asset', () => {
    it('the price fills the listed Assets still waiting, and names those LibreFolio has no whole quote for', () => {
        const draft = emptyDraft();
        added(draft, 1, 'Priced probe');
        added(draft, 2, 'No quote probe');
        added(draft, 3, 'No date probe');
        added(draft, 4, 'Not asked probe');
        const typed = added(draft, 5, 'Typed probe');
        typed.price = {amount: '3', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: AS_OF};

        const outcome = priced(draft, [1, 2, 3, 5], [quoted(1, '10'), quoted(3, '10', 'EUR', null), quoted(4, '10'), quoted(5, '99')]);

        expect({applied: outcome.applied, missing: outcome.missing}).toEqual({applied: 1, missing: ['No quote probe', 'No date probe']});
        expect(draft.data.assets.map((asset) => asset.price?.amount ?? null)).toEqual(['10', null, null, null, '3']);
        expect(draft.asset('asset:1')!.copiedPrice).toEqual(draft.asset('asset:1')!.price);
    });

    it('the composition takes the complete rows as percentages, and names the Assets with none', () => {
        const draft = emptyDraft();
        added(draft, 1, 'Classified probe');
        added(draft, 2, 'Unclassified probe');
        const source = snapshot({
            assets: [assetRow(1, 'Classified probe'), assetRow(2, 'Unclassified probe')],
            classifications: [classified(1, 'sector', 'technology', '0.6'), classified(1, 'sector', 'health', '0.4'), classified(1, 'geography', null, null), classified(2, 'sector', null, null)],
        });

        const outcome = applyAddedAssetClassifications(draft, source, copyOf(draft, 'classifications', source), [1, 2]);

        const asset = draft.asset('asset:1')!;
        expect({applied: outcome.applied, missing: outcome.missing}).toEqual({applied: 1, missing: ['Unclassified probe']});
        expect(asset.exposures.map((row) => [row.dimension, row.categoryId, row.weightPercent])).toEqual([
            ['sector', 'technology', '60'],
            ['sector', 'health', '40'],
        ]);
        expect(asset.copiedExposures!.map((row) => row.weightPercent)).toEqual(['60', '40']);
        expect(
            asset.copiedExposures!.map((row) => row.key),
            'the copy has rows of its own, not the ones edited',
        ).not.toEqual(asset.exposures.map((row) => row.key));
        expect([...lackingDimensions(source, [1, 2])]).toEqual([
            [1, ['asset_type', 'geography']],
            [2, ['asset_type', 'sector', 'geography']],
        ]);
    });

    it('a domain Asset type becomes a lowercase code, and no type stays empty', () => {
        expect([plannerAssetClass(' REAL_ESTATE '), plannerAssetClass(null), plannerAssetClass(undefined)]).toEqual(['real_estate', '', '']);
    });
});

/**
 * A draft holding every kind of copied fact: a price in dollars (10), the rate of its pair (1.1), a Broker's euro cash
 * (100). `ids` are the Assets priced; `waiting` adds one that has no price yet.
 */
function copiedScenario({waiting = false} = {}): PlannerDraft {
    const draft = emptyDraft();
    liquidity(draft, '100');
    added(draft, 1, 'Priced probe');
    priced(draft, [1], [quoted(1, '10', 'USD')]);
    if (waiting) added(draft, 2, 'Waiting probe');
    const source = snapshot({fxQuotes: [rate('1.1')]});
    applyAwaitingFxRates(draft, source, copyOf(draft, 'fx', source), [PAIR]);
    return draft;
}

describe('what a calculation reads again', () => {
    it('without an owned Broker, only the copied facts: a first price or rate is left to the calculation to report', () => {
        const draft = copiedScenario({waiting: true});
        const plan = refreshPlan(draft)!;
        expect(plan.assetIds, 'control: both are asked for').toEqual([1, 2]);

        expect(copiedOnly(draft, plan)).toEqual({assetIds: [1], cashBrokerIds: [OWNER], fxPairs: [PAIR], positionKeys: []});
    });

    it('nothing at all when nothing copied is left', () => {
        const draft = emptyDraft();
        added(draft, 2, 'Waiting probe').price = null;

        expect(copiedOnly(draft, refreshPlan(draft)!)).toBeNull();
    });
});

describe('the re-read before «Calculate»: what it changes and what it reports', () => {
    /** Reads `parts` again over `draft`, with the plan the draft asks for. */
    function reread(draft: PlannerDraft, parts: Partial<PlannerSource>) {
        const source = snapshot({assets: [assetRow(1, 'Priced probe'), assetRow(2, 'Waiting probe')], brokers: [broker()], cash: [balance('100')], prices: [quoted(1, '10', 'USD')], fxQuotes: [rate('1.1')], ...parts});
        return refreshCopiedFacts(draft, source, refreshPlan(draft)!);
    }
    const totals = ({prices, fx, cash, unchanged, missing}: ReturnType<typeof reread>) => ({prices, fx, cash, unchanged, missing});

    it('counts what did not change, a newer date on the same quote included', () => {
        const draft = copiedScenario();

        const summary = reread(draft, {prices: [quoted(1, '10', 'USD', '2026-09-17')]});

        expect(totals(summary)).toEqual({prices: 0, fx: 0, cash: 0, unchanged: 3, missing: []});
        expect(draft.asset('asset:1')!.price!.referenceDate).toBe('2026-09-17');
    });

    it('counts and takes a new price, a new rate and a new balance', () => {
        const draft = copiedScenario();

        const summary = reread(draft, {prices: [quoted(1, '11', 'USD')], fxQuotes: [rate('1.2')], cash: [balance('250')]});

        expect(totals(summary)).toEqual({prices: 1, fx: 1, cash: 1, unchanged: 0, missing: []});
        expect([draft.asset('asset:1')!.price!.amount, draft.fx(PAIR)!.rate, cashRow(draft).available, cashRow(draft).selected]).toEqual(['11', '1.2', '250', '250']);
    });

    it('a new ownership share with the same balance is a change too', () => {
        const draft = copiedScenario();

        expect(totals(reread(draft, {cash: [balance('100', '0.5')]}))).toMatchObject({cash: 1, unchanged: 2});
    });

    it('names a copied fact the source no longer publishes, and keeps the copy', () => {
        const draft = copiedScenario();

        const summary = reread(draft, {prices: [quoted(1, null, 'USD')], fxQuotes: [rate(null)], cash: []});

        expect(summary.missing).toEqual(['Priced probe', PAIR, 'Broker probe · EUR']);
        expect([draft.asset('asset:1')!.price!.amount, draft.fx(PAIR)!.rate, cashRow(draft).available]).toEqual(['10', '1.1', '100']);
    });

    it('does not name a first price still not found: the calculation reports it', () => {
        const draft = copiedScenario({waiting: true});

        const summary = reread(draft, {});

        expect(summary.missing).toEqual([]);
        expect(draft.asset('asset:2')!.price).toBeNull();
    });

    it('leaves what the user changed while the read was running', () => {
        const draft = copiedScenario();
        const source = snapshot({assets: [assetRow(1, 'Priced probe')], brokers: [broker()], cash: [balance('250')], prices: [quoted(1, '11', 'USD')], fxQuotes: [rate('1.2')]});
        const plan = refreshPlan(draft)!;
        draft.asset('asset:1')!.price!.amount = '99';
        draft.fx(PAIR)!.rate = '9';
        cashRow(draft).selected = '40';

        const summary = refreshCopiedFacts(draft, source, plan);

        expect({prices: summary.prices, fx: summary.fx}).toEqual({prices: 0, fx: 0});
        expect([draft.asset('asset:1')!.price!.amount, draft.fx(PAIR)!.rate, cashRow(draft).selected]).toEqual(['99', '9', '40']);
    });
});

describe('«Use as targets»: the current distribution', () => {
    function weight(id: number, value: string | null): SourceCurrentWeight {
        return {weight_id: `weight:${id}`, asset_id: `asset:${id}`, held: true, weight: value, valuation_source: 'MARKET_PRICE', valuation_reference_date: AS_OF, valuation_days_before_requested: 0, valuation_stale: false};
    }
    const distribution = (status: SourceCurrentDistribution['status'], rows: SourceCurrentWeight[]): SourceCurrentDistribution => ({status, weight_quantum: '0.0001', as_of: AS_OF, provenance_id: 'p:distribution', rows});

    /** Held at 60%, held with no weight published, not held, typed by hand; and an asked-for target on each but the last. */
    function scenario(status: SourceCurrentDistribution['status']) {
        const draft = emptyDraft();
        added(draft, 1, 'Held probe');
        added(draft, 2, 'Unweighted probe');
        added(draft, 3, 'Not held probe');
        draft.addAsset({...draftAssetFromInfo({id: 4, display_name: 'Typed probe', active: true}), key: 'manual-asset:4', sourceAssetId: null});
        Object.assign(draft.data.targets, {'asset:1': '50', 'asset:2': '30', 'asset:3': 'x', 'manual-asset:4': '0'});
        const source = snapshot({assets: [1, 2, 3].map((id) => assetRow(id, `Asset ${id}`)), currentDistribution: distribution(status, [weight(1, '0.6'), weight(2, null)])});
        return {draft, source, proposal: distributionProposal(draft, source)!};
    }

    it('there is no proposal without the section', () => {
        expect(distributionProposal(emptyDraft(), snapshot())).toBeNull();
    });

    it('gives each Asset its weight as a percentage: none published is none, a typed Asset is zero', () => {
        const {proposal} = scenario('complete');

        expect(proposal.rows.map(({assetKey, weightPercent, held, manual}) => ({assetKey, weightPercent, held, manual}))).toEqual([
            {assetKey: 'asset:1', weightPercent: '60', held: true, manual: false},
            {assetKey: 'asset:2', weightPercent: null, held: true, manual: false},
            {assetKey: 'asset:3', weightPercent: null, held: false, manual: false},
            {assetKey: 'manual-asset:4', weightPercent: '0', held: false, manual: true},
        ]);
        expect(proposal.quantumPercent).toBe('0.01');
    });

    it('lists every target it would overwrite: an unreadable one too, none published counting as zero, an equal one left out', () => {
        const {proposal} = scenario('complete');

        expect(proposal.changes).toEqual([
            {assetKey: 'asset:1', label: 'Held probe', from: '50', to: '60'},
            {assetKey: 'asset:2', label: 'Unweighted probe', from: '30', to: '0'},
            {assetKey: 'asset:3', label: 'Not held probe', from: 'x', to: '0'},
        ]);
    });

    it('does not list an empty target: there is nothing of the user’s to overwrite', () => {
        const {draft, source} = scenario('complete');
        delete draft.data.targets['asset:1'];
        draft.data.targets['asset:2'] = ' ';

        expect(distributionProposal(draft, source)!.changes.map((change) => change.assetKey)).toEqual(['asset:3']);
    });

    it('writes the targets only when asked', () => {
        const {draft, proposal} = scenario('complete');
        expect(draft.data.targets['asset:1'], 'control: proposing writes nothing').toBe('50');

        applyDistribution(draft, proposal);

        expect(draft.data.targets).toEqual({'asset:1': '60', 'asset:2': '0', 'asset:3': '0', 'manual-asset:4': '0'});
    });

    it('an incomplete distribution proposes no change and writes nothing', () => {
        const {draft, proposal} = scenario('incomplete');

        expect(proposal.changes).toEqual([]);
        applyDistribution(draft, proposal);
        expect(draft.data.targets['asset:1']).toBe('50');
    });
});

describe('«Your Assets»: the holdings of the snapshot', () => {
    it('one row per Asset with each Broker once, sorted by name, and counts the holdings it cannot place', () => {
        const holding = (assetId: number, brokerId: number, n: number) => ({holding_id: `holding:${assetId}:${brokerId}:${n}`, asset_id: `asset:${assetId}`, broker_id: `broker:${brokerId}`, provenance_id: 'p:holding', quantity: null});
        const source = snapshot({
            assets: [assetRow(1, 'Zed probe'), assetRow(2, 'Alpha probe')],
            brokers: [broker()],
            holdings: [holding(1, OWNER, 1), holding(1, OWNER, 2), holding(2, OWNER, 1), holding(2, OTHER, 1), holding(404, OWNER, 1)],
        });

        const owned = ownedAssets(source);

        expect(owned.rows.map((row) => [row.asset.name, row.brokerIds, row.positions.length])).toEqual([
            ['Alpha probe', [OWNER], 1],
            ['Zed probe', [OWNER], 2],
        ]);
        expect(owned.unresolved).toBe(2);
    });
});
