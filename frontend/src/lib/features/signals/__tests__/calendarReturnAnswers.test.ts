/**
 * The rolling-return answers the pages keep (PERF-4): what is held and what is still to ask, for the conversions of
 * the FX list (`splitHeldConversions`), for the pairs the asset pages compare (`splitHeldComparedPairs`) and for the
 * compared assets (`splitHeldComparedAssets`).
 *
 * The requests are the pages' own (`buildFxCalendarQuery`, `buildListFxPairComparisonQuery`,
 * `buildListAssetComparisonQuery`), and a held answer is read the way a page reads it: through the entries it comes
 * with, by `request_index` for a conversion and by asset for a compared asset. The portfolio bus, the client session
 * and the FX stores are the real ones.
 */
import {beforeEach, describe, expect, it} from 'vitest';
import {getFxStore, getRegisteredPairs, removeFxStore} from '$lib/features/fx/fxStoreRegistry';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {buildFxCalendarQuery, type FxCalendarCardInput, type FxCalendarEntry} from '$lib/utils/reducedFxQuery';
import {CALENDAR_RETURN_INSTANCE_ID, CALENDAR_RETURN_SIGNAL_CODE, extractCalendarReturnView} from '../calendarReturn';
import {forgetCalendarConversions, forgetComparedAssetReturns, splitHeldComparedAssets, splitHeldComparedPairs, splitHeldConversions} from '../calendarReturnAnswers';
import {buildListAssetComparisonQuery, buildListFxPairComparisonQuery, listAssetComparisonViews, listFxPairComparisonViews, type ListAssetCard, type ListAssetEntry, type ListFxPairCard, type ListFxPairEntry} from '../crossTypeCalendar';

const RANGE = {start: '2026-03-01', end: '2026-03-05'};
const DAY = '2026-03-02';
const STORES = ['EUR-USD', 'GBP-USD', 'CHF-USD', 'JPY-USD'];

/** One signal of an answer; `value` is what a reader of the held answer must find again. */
type Spoil = 'missing' | 'failed' | 'invalid';
function signal(value: number, spoil?: Exclude<Spoil, 'missing'>) {
    const identity = {instance_id: CALENDAR_RETURN_INSTANCE_ID, signal_code: CALENDAR_RETURN_SIGNAL_CODE};
    if (spoil === 'failed') return {...identity, status: 'failed'};
    const point = {date: DAY, value, provenance: {status: 'available', reference_target_date: '2026-02-23', current_price_date: DAY, current_price_days_back: 0, reference_price_date: '2026-02-23', reference_price_days_back: 0}};
    // `invalid`: it says ok and carries no point.
    return {...identity, status: 'ok', series: [{key: 'calendar_return', points: spoil === 'invalid' ? [] : [point]}]};
}

// ── conversions ──────────────────────────────────────────────────────────────

type Requested = {request: {from_amount: {code: string}; to: string; date_range: {start: string; end: string}; signals: Array<{params: {window_days: number}}>}};
const pairName = (entry: Requested) => `${entry.request.from_amount.code}>${entry.request.to} ${entry.request.signals[0].params.window_days}d`;

/** The answer of one call that carried `entries`: `request_index` is local to it. */
function conversionAnswer<E extends Requested>(entries: readonly E[], values: Record<string, number>, spoilt: Record<string, Spoil> = {}) {
    return {
        results: [],
        signal_results: entries.flatMap((entry, index) => {
            const spoil = spoilt[pairName(entry)];
            return spoil === 'missing' ? [] : [{request_index: index, signals: [signal(values[pairName(entry)], spoil)]}];
        }),
    };
}

const card = (over: Partial<FxCalendarCardInput> & {slug: string}): FxCalendarCardInput => {
    const [base, quote] = over.slug.split('-');
    return {base, quote, inverted: false, plotWidthPx: 300, start: RANGE.start, end: RANGE.end, windowDays: 7, pairTargets: [], ...over};
};
const eurCard = (over: Partial<FxCalendarCardInput> = {}) => card({slug: 'EUR-USD', pairTargets: [{configId: 'gbp', pairSlug: 'GBP-USD', inverted: false}], ...over});
/** Shown swapped: it asks USD>CHF of the pair stored as CHF-USD. */
const chfCard = (over: Partial<FxCalendarCardInput> = {}) => card({slug: 'CHF-USD', inverted: true, ...over});
/** The FX list's request: a card with a compared pair (one group of two) and a card alone. Built anew at each call. */
const listEntries = (eur: Partial<FxCalendarCardInput> = {}, chf: Partial<FxCalendarCardInput> = {}) => buildFxCalendarQuery([eurCard(eur), chfCard(chf)]);
const VALUES = {'EUR>USD 7d': 11, 'GBP>USD 7d': 12, 'USD>CHF 7d': 13};
const EUR_GROUP = ['EUR>USD 7d', 'GBP>USD 7d'];

const split = (entries: FxCalendarEntry[]) =>
    splitHeldConversions(
        entries,
        (entry) => entry.request,
        (entry) => entry.group,
    );

/** Asks everything still missing in one call and keeps what it answers. */
function answerMissing(asking: ReturnType<typeof split>, spoilt: Record<string, Spoil> = {}) {
    asking.keep([{entries: asking.missing, answer: conversionAnswer(asking.missing, VALUES, spoilt)}]);
}

const prime = (entries = listEntries()) => answerMissing(split(entries));

/** What a split holds (each entry with the return its held answer gives it) and what it still asks. */
function look<E extends Requested>(asking: {held: Array<{entries: readonly E[]; answer: unknown}>; missing: E[]}) {
    const held: Record<string, number | undefined> = {};
    for (const part of asking.held) {
        for (const entry of part.entries) held[pairName(entry)] = undefined;
        for (const group of (part.answer as {signal_results: Array<{request_index: number; signals: unknown}>}).signal_results) {
            held[pairName(part.entries[group.request_index])] = extractCalendarReturnView(group.signals).points[0]?.value;
        }
    }
    return {held, missing: asking.missing.map(pairName)};
}

const ALL_HELD = {held: VALUES, missing: [] as string[]};
const ALL_MISSING = {held: {}, missing: ['EUR>USD 7d', 'GBP>USD 7d', 'USD>CHF 7d']};
const EUR_GROUP_MISSING = {held: {'USD>CHF 7d': 13}, missing: EUR_GROUP};
const CHF_MISSING = {held: {'EUR>USD 7d': 11, 'GBP>USD 7d': 12}, missing: ['USD>CHF 7d']};

// ── compared assets ──────────────────────────────────────────────────────────

const assetCard = (over: Partial<ListAssetCard> = {}): ListAssetCard => ({cardKey: 'one', start: RANGE.start, end: RANGE.end, windowDays: 7, assetIds: [7, 8], ...over});
/** Two cards: asset 7 over two windows (so over two rounds) and asset 8. Built anew at each call. */
const assetEntries = (one: Partial<ListAssetCard> = {}) => buildListAssetComparisonQuery([assetCard(one), assetCard({cardKey: 'two', windowDays: 14, assetIds: [7]})]);
const assetName = (entry: ListAssetEntry) => `asset ${entry.assetId} ${entry.item.signals[0].params.window_days}d`;
const ASSET_VALUES: Record<string, number> = {'asset 7 7d': 71, 'asset 8 7d': 81, 'asset 7 14d': 72};

function assetAnswer(entries: readonly ListAssetEntry[], spoilt: Record<string, Spoil> = {}) {
    return {
        items: entries.flatMap((entry) => {
            const spoil = spoilt[assetName(entry)];
            return spoil === 'missing' ? [] : [{asset_id: entry.assetId, signals: [signal(ASSET_VALUES[assetName(entry)], spoil)]}];
        }),
    };
}

/** Asks what is missing, a call per round as the page does, and keeps what the answered rounds say. */
function answerAssets(asking: ReturnType<typeof splitHeldComparedAssets>, {spoilt = {}, unanswered = [] as number[]}: {spoilt?: Record<string, Spoil>; unanswered?: number[]} = {}) {
    const rounds = [...new Set(asking.missing.map((entry) => entry.round))].filter((round) => !unanswered.includes(round));
    asking.keep(
        rounds.map((round) => {
            const entries = asking.missing.filter((entry) => entry.round === round);
            return {entries, answer: assetAnswer(entries, spoilt)};
        }),
    );
}

const primeAssets = () => answerAssets(splitHeldComparedAssets(assetEntries()));

function lookAssets(asking: ReturnType<typeof splitHeldComparedAssets>) {
    const held: Record<string, number | undefined> = {};
    for (const part of asking.held) {
        const views = listAssetComparisonViews([part]);
        for (const entry of part.entries) held[assetName(entry)] = views.get(entry.owners[0])?.get(entry.assetId)?.points[0]?.value;
    }
    return {held, missing: asking.missing.map(assetName).sort()};
}

const ASSETS_HELD = {held: ASSET_VALUES, missing: [] as string[]};
const ASSETS_MISSING = {held: {}, missing: ['asset 7 14d', 'asset 7 7d', 'asset 8 7d']};

// ── the bus, as the interceptor feeds it ─────────────────────────────────────

const write = (method: string, path: string) => () => notifyPortfolioMutation(method, path);
const rateWrite = write('POST', '/api/v1/fx/currencies/rate');
const assetWrite = write('PATCH', '/api/v1/assets');
const livePoll = write('POST', '/api/v1/assets/prices/current');
const transactionCommit = write('POST', '/api/v1/transactions/commit');
let session = 0;
const otherAccount = () => transitionClientSession(`perf4-account-${++session}`);

beforeEach(() => {
    otherAccount();
    requestPortfolioRefresh();
    for (const slug of STORES) removeFxStore(slug);
});

describe('rolling-return conversions — held and still to ask', () => {
    beforeEach(() => {
        // The FX list holds a store for each of its pairs.
        for (const slug of STORES) getFxStore(slug);
    });

    it('with nothing kept, every entry is still to ask, in order, the very objects given', () => {
        const entries = listEntries();

        const asking = split(entries);

        expect(look(asking)).toEqual(ALL_MISSING);
        asking.missing.forEach((entry, index) => expect(entry).toBe(entries[index]));
    });

    it('what a call answered is held for equal requests, each with its own answer and the entries of this time', () => {
        prime();
        const again = listEntries();

        const asking = split(again);

        expect(look(asking)).toEqual(ALL_HELD);
        const heldEntries = asking.held.flatMap((part) => part.entries);
        expect(heldEntries).toHaveLength(again.length);
        for (const entry of heldEntries) expect(again, 'a held entry is one of those just given: the page reads whose it is on it').toContain(entry);
    });

    it('a request_index is read in the call that carried it, whatever the order of the calls', () => {
        const asking = split(listEntries());
        const [first, second, third] = asking.missing;

        asking.keep([[third], [first, second]].map((entries) => ({entries, answer: conversionAnswer(entries, VALUES)})));

        expect(look(split(listEntries()))).toEqual(ALL_HELD);
    });

    it('an entry whose call did not come back is still to ask, the others are held', () => {
        const asking = split(listEntries());
        const answered = asking.missing.filter((entry) => entry.group === 'fx:EUR-USD');

        asking.keep([{entries: answered, answer: conversionAnswer(answered, VALUES)}]);

        expect(look(split(listEntries()))).toEqual(CHF_MISSING);
    });

    it.each([
        {what: 'only the compared pair’s request', eur: {pairTargets: [{configId: 'gbp', pairSlug: 'GBP-USD', inverted: true}]}, missing: ['EUR>USD 7d', 'USD>GBP 7d']},
        {what: 'only the card’s own request', eur: {plotWidthPx: 600}, missing: EUR_GROUP},
    ])('when $what of a group changed, the whole group is asked again', ({eur, missing}) => {
        prime();

        expect(look(split(listEntries(eur)))).toEqual({held: {'USD>CHF 7d': 13}, missing});
    });

    it.each([
        {what: 'window', chf: {windowDays: 14}},
        {what: 'first day', chf: {start: '2026-02-28'}},
        {what: 'last day', chf: {end: '2026-03-06'}},
        {what: 'number of points', chf: {plotWidthPx: 600}},
        {what: 'direction', chf: {inverted: false}},
    ])('a request that differs by its $what is not the one held', ({chf}) => {
        prime();
        const changed = listEntries({}, chf);

        expect(look(split(changed))).toEqual({held: {'EUR>USD 7d': 11, 'GBP>USD 7d': 12}, missing: [pairName(changed[2])]});
    });

    it.each<{what: string; spoilt: Record<string, Spoil>}>([
        {what: 'the answer lacks the compared pair’s signals', spoilt: {'GBP>USD 7d': 'missing'}},
        {what: 'the compared pair’s signal failed', spoilt: {'GBP>USD 7d': 'failed'}},
        {what: 'the compared pair’s signal says ok and cannot be read', spoilt: {'GBP>USD 7d': 'invalid'}},
        {what: 'the card’s own signal failed', spoilt: {'EUR>USD 7d': 'failed'}},
    ])('when $what, nothing of the group is kept; the sound group is', ({spoilt}) => {
        answerMissing(split(listEntries()), spoilt);

        expect(look(split(listEntries()))).toEqual(EUR_GROUP_MISSING);
    });

    it('a request from `min` is never kept', () => {
        prime(listEntries({start: 'min'}));

        expect(look(split(listEntries({start: 'min'})))).toEqual(EUR_GROUP_MISSING);
    });
});

describe('compared pairs of the asset pages — each alone, in a cache of their own', () => {
    const pairCard = (over: Partial<ListFxPairCard> = {}): ListFxPairCard => ({
        cardKey: '7',
        ...RANGE,
        windowDays: 7,
        pairTargets: [
            {configId: 'eur', pairSlug: 'EUR-USD', inverted: false},
            {configId: 'gbp', pairSlug: 'GBP-USD', inverted: false},
        ],
        ...over,
    });
    const splitPairs = (entries: ListFxPairEntry[]) => splitHeldComparedPairs(entries, (entry) => entry.request);
    const entriesNow = () => buildListFxPairComparisonQuery([pairCard()]);
    const keepAll = (asking: ReturnType<typeof splitPairs>, values: Record<string, number> = VALUES) => asking.keep([{entries: asking.missing, answer: conversionAnswer(asking.missing, values)}]);
    const primePairs = () => keepAll(splitPairs(entriesNow()));
    const PAIRS_HELD = {held: {'EUR>USD 7d': 11, 'GBP>USD 7d': 12}, missing: [] as string[]};
    const PAIRS_MISSING = {held: {}, missing: ['EUR>USD 7d', 'GBP>USD 7d']};

    it('they are held without any pair being registered: the «Add pair» dialog reads the registry', () => {
        expect(getRegisteredPairs(), 'precondition: no pair has a store').toEqual([]);

        primePairs();
        const asking = splitPairs(buildListFxPairComparisonQuery([pairCard()]));

        expect(look(asking)).toEqual({held: {'EUR>USD 7d': 11, 'GBP>USD 7d': 12}, missing: []});
        expect(getRegisteredPairs()).toEqual([]);
    });

    it('without a group, an entry is held or asked on its own', () => {
        primePairs();
        const turned = pairCard({
            pairTargets: [
                {configId: 'eur', pairSlug: 'EUR-USD', inverted: false},
                {configId: 'gbp', pairSlug: 'GBP-USD', inverted: true},
            ],
        });

        expect(look(splitPairs(buildListFxPairComparisonQuery([turned])))).toEqual({held: {'EUR>USD 7d': 11}, missing: ['USD>GBP 7d']});
    });

    it('a held answer is read on the entries of this time: another card that compares the same pair gets it', () => {
        primePairs();

        const asking = splitPairs(buildListFxPairComparisonQuery([pairCard({cardKey: '9'})]));

        const views = listFxPairComparisonViews(asking.held);
        expect([...views.keys()]).toEqual(['9']);
        expect(views.get('9')!.get('gbp')!.points[0].value).toBe(12);
    });

    // The asset pages create the stores of the compared pairs only after their first question.
    it('an answer stays held when its pairs get their stores after it was asked', () => {
        expect(getRegisteredPairs(), 'precondition: no pair has a store').toEqual([]);
        primePairs();

        getFxStore('EUR-USD');
        getFxStore('GBP-USD');

        expect(look(splitPairs(entriesNow()))).toEqual(PAIRS_HELD);
    });

    // The declared limit: a reload of one pair on an FX page that writes nothing does not ask the asset pages again.
    it('invalidating the store of a pair does not ask it again', () => {
        getFxStore('EUR-USD');
        getFxStore('GBP-USD');
        primePairs();
        expect(look(splitPairs(entriesNow())), 'precondition: all held').toEqual(PAIRS_HELD);

        getFxStore('GBP-USD').invalidateAll();

        expect(look(splitPairs(entriesNow()))).toEqual(PAIRS_HELD);
    });

    it.each([
        {what: 'a refresh or sync of an asset page', act: () => forgetCalendarConversions(), after: PAIRS_MISSING},
        {what: 'a write under /api/v1/fx/', act: rateWrite, after: PAIRS_MISSING},
        {what: 'another account', act: otherAccount, after: PAIRS_MISSING},
        {what: 'the live price poll', act: livePoll, after: PAIRS_HELD},
    ])('$what: what is held and what is asked again', ({act, after}) => {
        primePairs();
        expect(look(splitPairs(entriesNow())), 'precondition: all held').toEqual(PAIRS_HELD);

        act();

        expect(look(splitPairs(entriesNow()))).toEqual(after);
    });

    it('an answer asked before a refresh of an asset page, and landing after it, is not held', () => {
        const asking = splitPairs(entriesNow());

        forgetCalendarConversions();
        keepAll(asking);

        expect(look(splitPairs(entriesNow()))).toEqual(PAIRS_MISSING);
    });

    it('the same requests kept for the FX list and for the asset pages do not evict one another', () => {
        // The FX list holds a store for each of its pairs.
        getFxStore('EUR-USD');
        getFxStore('GBP-USD');
        const splitList = () => splitHeldConversions(entriesNow(), (entry) => entry.request);
        const list = splitList();
        list.keep([{entries: list.missing, answer: conversionAnswer(list.missing, VALUES)}]);
        const pages = splitPairs(entriesNow());
        expect(look(pages), 'the asset pages do not read what the FX list holds').toEqual(PAIRS_MISSING);

        keepAll(pages, {'EUR>USD 7d': 21, 'GBP>USD 7d': 22});

        expect(look(splitList()), 'what the FX list holds').toEqual(PAIRS_HELD);
        expect(look(splitPairs(entriesNow())), 'what the asset pages hold').toEqual({held: {'EUR>USD 7d': 21, 'GBP>USD 7d': 22}, missing: []});
    });
});

describe('rolling-return conversions of the FX list — a pair without a store', () => {
    it('asking and keeping them registers no pair: the «Add pair» dialog reads the registry', () => {
        expect(getRegisteredPairs(), 'precondition: no pair has a store').toEqual([]);

        prime();

        expect(look(split(listEntries()))).toEqual(ALL_HELD);
        expect(getRegisteredPairs()).toEqual([]);
    });
});

describe('rolling-return conversions — when they are asked again', () => {
    beforeEach(() => {
        for (const slug of STORES) getFxStore(slug);
    });

    const FORGOTTEN = [
        {what: 'a rate written', act: rateWrite},
        {what: 'a route written', act: write('POST', '/api/v1/fx/providers/routes')},
        {what: '«Aggiorna»', act: () => requestPortfolioRefresh()},
        {what: 'a price catch-up', act: () => notifyPricesCaughtUp()},
        {what: 'another account', act: otherAccount},
    ];

    it.each([...FORGOTTEN, {what: 'a refresh or sync of an asset page', act: () => forgetCalendarConversions()}])('after $what, all are asked', ({act}) => {
        prime();
        expect(look(split(listEntries())), 'precondition: all held').toEqual(ALL_HELD);

        act();

        expect(look(split(listEntries()))).toEqual(ALL_MISSING);
    });

    it.each([
        {what: 'the compared pair’s store invalidated', act: () => getFxStore('GBP-USD').invalidateAll(), left: EUR_GROUP_MISSING},
        {what: 'a range of the card’s store invalidated', act: () => getFxStore('EUR-USD').invalidateRange(RANGE.start, RANGE.end), left: EUR_GROUP_MISSING},
        {what: 'the compared pair’s store marked stale', act: () => getFxStore('GBP-USD').markStale(), left: EUR_GROUP_MISSING},
        {what: 'the store of a pair asked swapped invalidated', act: () => getFxStore('CHF-USD').invalidateRange(RANGE.start, RANGE.end), left: CHF_MISSING},
        {what: 'the store of a pair nobody asked invalidated', act: () => getFxStore('JPY-USD').invalidateAll(), left: ALL_HELD},
    ])('after $what, only the groups that asked that pair are asked', ({act, left}) => {
        prime();

        act();

        expect(look(split(listEntries()))).toEqual(left);
    });

    it.each([
        {what: 'the live price poll', act: livePoll},
        {what: 'a transaction commit', act: transactionCommit},
    ])('$what leaves them held', ({act}) => {
        prime();

        act();

        expect(look(split(listEntries()))).toEqual(ALL_HELD);
    });

    it.each([...FORGOTTEN.map((row) => ({...row, left: ALL_MISSING})), {what: 'the compared pair’s store invalidated', act: () => getFxStore('GBP-USD').invalidateAll(), left: EUR_GROUP_MISSING}])('an answer that was asked before $what and lands after it does not come back', ({act, left}) => {
        const asking = split(listEntries());

        act();
        answerMissing(asking);

        expect(look(split(listEntries()))).toEqual(left);
    });
});

describe('compared assets — held and still to ask', () => {
    it('with nothing kept, every entry is still to ask', () => {
        expect(lookAssets(splitHeldComparedAssets(assetEntries()))).toEqual(ASSETS_MISSING);
    });

    it('what the calls answered is held, an asset asked over two windows with each its own answer', () => {
        primeAssets();

        expect(lookAssets(splitHeldComparedAssets(assetEntries()))).toEqual(ASSETS_HELD);
    });

    it('a held answer is read on the entries of this time: whoever asks the same item now gets it', () => {
        primeAssets();

        const asking = splitHeldComparedAssets(buildListAssetComparisonQuery([assetCard({cardKey: 'preview'})]));

        const views = listAssetComparisonViews(asking.held);
        expect(asking.missing).toEqual([]);
        expect([...views.keys()]).toEqual(['preview']);
        expect([views.get('preview')!.get(7)!.points[0].value, views.get('preview')!.get(8)!.points[0].value]).toEqual([71, 81]);
    });

    it('an item that changed is asked, alone', () => {
        primeAssets();

        const asking = splitHeldComparedAssets(assetEntries({assetIds: [7, 9]}));

        expect(lookAssets(asking)).toEqual({held: {'asset 7 7d': 71, 'asset 7 14d': 72}, missing: ['asset 9 7d']});
    });

    it('an entry whose call did not come back is still to ask, the others are held', () => {
        answerAssets(splitHeldComparedAssets(assetEntries()), {unanswered: [1]});

        expect(lookAssets(splitHeldComparedAssets(assetEntries()))).toEqual({held: {'asset 7 7d': 71, 'asset 8 7d': 81}, missing: ['asset 7 14d']});
    });

    it.each<{what: string; spoil: Spoil}>([
        {what: 'is not in the answer', spoil: 'missing'},
        {what: 'has a failed signal', spoil: 'failed'},
        {what: 'has a signal that says ok and cannot be read', spoil: 'invalid'},
    ])('an item that $what is not kept; the others are', ({spoil}) => {
        answerAssets(splitHeldComparedAssets(assetEntries()), {spoilt: {'asset 8 7d': spoil}});

        expect(lookAssets(splitHeldComparedAssets(assetEntries()))).toEqual({held: {'asset 7 7d': 71, 'asset 7 14d': 72}, missing: ['asset 8 7d']});
    });

    it('an item from `min` is never kept', () => {
        answerAssets(splitHeldComparedAssets(assetEntries({start: 'min'})));

        expect(lookAssets(splitHeldComparedAssets(assetEntries({start: 'min'})))).toEqual({held: {'asset 7 14d': 72}, missing: ['asset 7 7d', 'asset 8 7d']});
    });
});

describe('compared assets — when they are asked again', () => {
    const FORGOTTEN = [
        {what: 'an asset written', act: assetWrite},
        {what: 'prices written', act: write('POST', '/api/v1/assets/prices')},
        {what: 'events written', act: write('POST', '/api/v1/assets/events')},
        {what: '«Aggiorna»', act: () => requestPortfolioRefresh()},
        {what: 'a price catch-up', act: () => notifyPricesCaughtUp()},
        {what: 'another account', act: otherAccount},
    ];

    it.each([...FORGOTTEN, {what: '«Reload All» of the FX list', act: () => forgetComparedAssetReturns()}])('after $what, all are asked', ({act}) => {
        primeAssets();
        expect(lookAssets(splitHeldComparedAssets(assetEntries())), 'precondition: all held').toEqual(ASSETS_HELD);

        act();

        expect(lookAssets(splitHeldComparedAssets(assetEntries()))).toEqual(ASSETS_MISSING);
    });

    it.each([
        {what: 'the live price poll', act: livePoll},
        {what: 'a transaction commit', act: transactionCommit},
    ])('$what leaves them held', ({act}) => {
        primeAssets();

        act();

        expect(lookAssets(splitHeldComparedAssets(assetEntries()))).toEqual(ASSETS_HELD);
    });

    it.each(FORGOTTEN)('an answer that was asked before $what and lands after it does not come back', ({act}) => {
        const asking = splitHeldComparedAssets(assetEntries());

        act();
        answerAssets(asking);

        expect(lookAssets(splitHeldComparedAssets(assetEntries()))).toEqual(ASSETS_MISSING);
    });
});
