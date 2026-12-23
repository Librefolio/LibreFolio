/** demoParts: the lots and the planners' copy, recorded whole. Each case asks a part, against an invented whole answer. */
import {describe, expect, it} from 'vitest';
import type {Json} from './demoKey';
import {cutLots, cutSource, isSourceCut, wholeLotsBody, wholeSourceBody} from './demoParts';
import {readQuestion} from './demoQuestion';

const FRAME = {recordedOn: '2027-02-11', periods: []};
const keyOf = (url: string, body: Json) => readQuestion({method: 'POST', url, body}, FRAME).pieces[0].key;

describe('the lots', () => {
    const ofLots = (name: string) => [1, 2, 3].map((lot_id) => ({lot_id, name}));
    const method = (name: string) => ({
        lots: ofLots(`${name} lot`),
        reward_lot_groups: [{group: name}],
        gantt_segments: ofLots(`${name} segment`),
        lot_events: ofLots(`${name} event`),
        value_history: ofLots(`${name} value`),
        return_history: ofLots(`${name} return`),
        income_events: [{asset_event: name}],
    });
    const WHOLE = {
        asset_id: 5,
        market_price_history: [{date: '2027-02-11'}],
        broker_wac_history: [{broker_id: 1}],
        cumulative_wac_history: [{date: '2027-02-10'}],
        calculation_metadata: {computed_date_to: '2027-02-11', selected_lot_ids: null, requested_analyses: ['ALL'], matching_methods: ['FIFO', 'LIFO']},
        methods: {FIFO: method('FIFO'), LIFO: method('LIFO')},
    };
    const ask = (more: Json) => ({asset_id: 5, broker_ids: [1], ...more});
    const cut = (more: Json) => cutLots(WHOLE, ask(more)) as typeof WHOLE;

    it('of the first view: every lot, by the two methods, without what was not asked', () => {
        const answer = cut({requested_analyses: ['LOT_SUMMARY', 'EVENT_HISTORY', 'BROKER_WAC_HISTORY'], matching_methods: ['LIFO', 'FIFO']});
        expect(Object.keys(answer.methods)).toEqual(['LIFO', 'FIFO']);
        expect(answer.methods.FIFO).toEqual({...method('FIFO'), gantt_segments: null, value_history: null, return_history: null, income_events: null});
        expect(answer).toMatchObject({asset_id: 5, market_price_history: null, broker_wac_history: WHOLE.broker_wac_history, cumulative_wac_history: null});
    });

    it('of some lots ticked: their rows only, by the method asked', () => {
        const answer = cut({requested_analyses: ['VALUE_HISTORY', 'RETURN_HISTORY'], matching_methods: ['LIFO'], selected_lot_ids: [3, 1]});
        expect(answer.methods).toEqual({LIFO: {lots: null, reward_lot_groups: null, gantt_segments: null, lot_events: null, income_events: null, value_history: [ofLots('LIFO value')[0], ofLots('LIFO value')[2]], return_history: [ofLots('LIFO return')[0], ofLots('LIFO return')[2]]}});
        expect(answer.calculation_metadata).toEqual({computed_date_to: '2027-02-11', selected_lot_ids: [3, 1], requested_analyses: ['VALUE_HISTORY', 'RETURN_HISTORY'], matching_methods: ['LIFO']});
    });

    it('a method not named is FIFO, as on the route', () => {
        expect(Object.keys(cut({requested_analyses: ['LOT_SUMMARY']}).methods)).toEqual(['FIFO']);
    });

    it('have no answer for a lot, an analysis or a method the recording does not hold', () => {
        expect(cut({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [1, 99]})).toBeNull();
        expect(cut({requested_analyses: ['WRITTEN_TOMORROW']})).toBeNull();
        expect(cut({requested_analyses: ['LOT_SUMMARY'], matching_methods: ['HIFO']})).toBeNull();
        expect(cut({requested_analyses: ['LOT_SUMMARY'], selected_lot_ids: [1]}), 'the sums of some lots are not in it').toBeNull();
    });

    it('are one question, which the recorder asks whole', () => {
        const url = '/api/v1/portfolio/lots/analysis';
        const first = ask({requested_analyses: ['LOT_SUMMARY'], matching_methods: ['FIFO', 'LIFO']});
        const whole = wholeLotsBody(ask({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [1]}));
        expect(new Set([first, whole, ask({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [1]})].map((body) => keyOf(url, body))).size).toBe(1);
        expect(whole.selected_lot_ids).toBeUndefined();
        expect(cutLots(WHOLE, whole)).toMatchObject({methods: WHOLE.methods});
        expect(keyOf(url, {...first, reward_allocation: 'spread'})).not.toBe(keyOf(url, first));
    });

    it('leave the recorded answer whole for the next question', () => {
        const before = structuredClone(WHOLE);
        cut({requested_analyses: ['VALUE_HISTORY'], selected_lot_ids: [2]});
        expect(WHOLE).toEqual(before);
    });
});

describe('what the planners copy', () => {
    const asset = (id: number, active = true) => ({asset_id: `asset:${id}`, source_asset_id: id, active});
    const broker = (id: number) => ({broker_id: `broker:${id}`, source_broker_id: id});
    const holding = (asset_id: number, broker_id: number) => ({holding_id: `holding:asset:${asset_id}:broker:${broker_id}`, asset_id: `asset:${asset_id}`, broker_id: `broker:${broker_id}`});
    const issue = (section: string, entity_id: string) => ({code: 'x', path: {section, entity_id}});
    const pair = (name: string) => ({fx_quote_id: `fx:${name}:2027-02-11:aa`, pair: name});
    /** Asset 3 is off and held at broker 2; asset 4 is off and held nowhere; asset 12 must not be taken for 1. */
    const WHOLE = {
        snapshot: {as_of: '2027-02-11', requested_sections: ['ALL']},
        assets: [asset(1), asset(2), asset(3, false), asset(4, false), asset(12)],
        brokers: [broker(1), broker(2)],
        holdings: [holding(1, 1), holding(1, 2), holding(3, 2)],
        cash_balances: [
            {cash_id: 'cash:broker:1:EUR', broker_id: 'broker:1'},
            {cash_id: 'cash:broker:2:EUR', broker_id: 'broker:2'},
        ],
        prices: [1, 2, 3, 4, 12].map((id) => ({price_id: `price:asset:${id}:2027-02-11`, asset_id: `asset:${id}`})),
        classifications: [{asset_id: 'asset:1'}, {asset_id: 'asset:12'}],
        wac_contexts: [{...holding(1, 1), wac_id: 'wac:asset:1:broker:1:2027-02-11:EUR'}],
        fx_quotes: [pair('EUR/USD'), pair('EUR/GBP')],
        current_distribution: null,
        issues: [issue('assets', 'asset:4'), issue('brokers', 'broker:1'), issue('brokers', 'broker:2'), issue('holdings', 'holding:asset:1:broker:2'), issue('fx_quotes', 'fx:EUR/GBP:2027-02-11:missing'), issue('prices', 'price:asset:12:2027-02-11'), {code: 'general', path: {}}],
    };
    const ask = (more: Json) => ({as_of: '2027-02-11', target_currency: 'EUR', requested_sections: ['assets', 'brokers', 'holdings', 'cash_balances', 'prices'], broker_ids: [1, 2], asset_ids: [1], fx_pairs: [], ...more});
    const cut = (more: Json) => cutSource(WHOLE, ask(more)) as typeof WHOLE;
    const ids = (rows: unknown[], field: string) => rows.map((row) => (row as Json)[field]);

    it('are the rows of the assets and brokers asked, with their issues', () => {
        const answer = cut({broker_ids: [1]});
        expect(ids(answer.assets, 'source_asset_id')).toEqual([1]);
        expect(ids(answer.brokers, 'source_broker_id')).toEqual([1]);
        expect(ids(answer.holdings, 'holding_id')).toEqual(['holding:asset:1:broker:1']);
        expect(ids(answer.cash_balances, 'cash_id')).toEqual(['cash:broker:1:EUR']);
        expect(ids(answer.prices, 'price_id')).toEqual(['price:asset:1:2027-02-11']);
        expect(answer.issues).toEqual([issue('brokers', 'broker:1'), {code: 'general', path: {}}]);
    });

    it('a section not asked is empty, and the answer says which were', () => {
        const answer = cut({requested_sections: ['holdings']});
        expect(answer.snapshot).toEqual({as_of: '2027-02-11', requested_sections: ['holdings']});
        expect([answer.assets, answer.brokers, answer.prices, answer.fx_quotes]).toEqual([[], [], [], []]);
        expect(answer.issues).toEqual([issue('holdings', 'holding:asset:1:broker:2'), {code: 'general', path: {}}]);
    });

    it('with no asset named: the active ones, and those held in the brokers asked', () => {
        expect(ids(cut({asset_ids: null, broker_ids: [1]}).assets, 'source_asset_id')).toEqual([1, 2, 12]);
        expect(ids(cut({asset_ids: null, broker_ids: [2]}).assets, 'source_asset_id')).toEqual([1, 2, 3, 12]);
    });

    it('the rates are those of the pairs asked', () => {
        const answer = cut({requested_sections: ['fx_quotes'], fx_pairs: ['EUR/GBP']});
        expect(ids(answer.fx_quotes, 'pair')).toEqual(['EUR/GBP']);
        expect(answer.issues).toHaveLength(2);
        expect(cut({requested_sections: ['fx_quotes'], fx_pairs: ['EUR/USD']}).issues).toHaveLength(1);
    });

    it.each([
        ['an asset', {asset_ids: [1, 99]}],
        ['a broker', {broker_ids: [1, 9]}],
        ['a pair', {fx_pairs: ['EUR/SEK']}],
    ])('have no answer for %s the recording does not hold', (_case, more) => {
        expect(cut(more)).toBeNull();
    });

    it('are one question; the weights of today depend on the assets asked, and are another each time', () => {
        const url = '/api/v1/portfolio/allocation-source';
        const whole = wholeSourceBody(ask({}), [1, 2], ['EUR/USD', 'EUR/GBP']);
        expect(new Set([ask({}), ask({asset_ids: null, broker_ids: [1]}), whole].map((body) => keyOf(url, body))).size).toBe(1);
        expect(keyOf(url, ask({target_currency: 'USD'}))).not.toBe(keyOf(url, ask({})));
        const weights = (asset_ids: number[]) => ask({requested_sections: ['assets', 'current_distribution'], asset_ids});
        expect(isSourceCut(weights([1]))).toBe(false);
        expect(keyOf(url, weights([1]))).not.toBe(keyOf(url, weights([2])));
    });
});
