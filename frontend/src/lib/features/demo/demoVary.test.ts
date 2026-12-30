/**
 * How the recorder multiplies the questions a page asked (`scripts/demo/vary.mjs`): the same question for other brokers,
 * another currency or another first day, and the analyses of a portfolio asked many at a time.
 */
import {describe, expect, it} from 'vitest';
import {fitQuestion} from '../../../../scripts/demo/fit.mjs';
import {packRisk, unpackRisk, vary} from '../../../../scripts/demo/vary.mjs';

const FROM = {brokers: [1, 2, 3], currency: 'EUR', start: '2026-11-11'};
const REPORT = {broker_ids: [3, 1, 2], date_range: {start: '2026-11-11', end: '2027-02-11'}, target_currency: 'EUR', include_history: true};
const post = (body: unknown) => ({method: 'POST', url: '/api/v1/portfolio/report', body});

describe('a question for another choice', () => {
    it('has the other brokers, currency and first day, and nothing else changes', () => {
        expect(vary(post(REPORT), FROM, {brokers: [2], currency: 'USD', start: 'min'})).toEqual(post({...REPORT, broker_ids: [2], date_range: {start: 'min', end: '2027-02-11'}, target_currency: 'USD'}));
    });

    it('is changed wherever the page wrote them, and not where another value stood', () => {
        const risk = {
            scope: {kind: 'portfolio', broker_ids: [1, 2, 3]},
            date_range: {start: '2026-11-11', end: '2027-02-11'},
            target_currency: 'EUR',
            analytics: [{parameters: {replay_range: {start: '2026-11-11', end: '2027-02-11'}}}, {parameters: {replay_range: {start: '2020-02-19', end: '2020-03-23'}}}],
        };
        expect(vary(post(risk), FROM, {brokers: [1], start: '2026-02-11'}).body).toMatchObject({scope: {broker_ids: [1]}, target_currency: 'EUR', analytics: [{parameters: {replay_range: {start: '2026-02-11'}}}, {parameters: {replay_range: {start: '2020-02-19'}}}]});
        expect(vary(post([{broker_ids: [1], target_currency: 'GBP'}]), FROM, {brokers: [2], currency: 'USD'}).body).toEqual([{broker_ids: [1], target_currency: 'GBP'}]);
    });

    it('has another index of comparison only where the page had one', () => {
        const analytics = (id: number) => [
            {analytic_code: 'comparison', parameters: {comparison_asset_id: id}},
            {analytic_code: 'kpi', parameters: {}},
        ];
        expect(vary(post({analytics: analytics(9)}), {...FROM, benchmark: 9}, {benchmark: 4}).body).toEqual({analytics: analytics(4)});
        expect(vary(post({analytics: analytics(9)}), FROM, {benchmark: 4}).body).toEqual({analytics: analytics(9)});
    });

    it('leaves the question of the page as it was', () => {
        const asked = structuredClone(REPORT);
        vary(post(asked), FROM, {brokers: [2], currency: 'USD', start: 'min'});
        expect(asked).toEqual(REPORT);
    });
});

describe('a question of the laboratory, for the assets that can be measured in its period', () => {
    const body = {scope: {kind: 'asset_set', asset_ids: [7, 2, 9]}, date_range: {start: '2025-02-11', end: '2027-02-11'}, target_currency: 'EUR', analytics: [{analytic_code: 'correlation', parameters: {}}]};

    it('leaves out the others, and nothing else changes', () => {
        const asked = structuredClone(body);
        expect(fitQuestion(post(asked), new Set([2, 40]))).toEqual(post({...body, scope: {kind: 'asset_set', asset_ids: [7, 9]}}));
        expect(asked).toEqual(body);
    });

    it('is not asked again when none is left out, nor asked at all when none is left', () => {
        for (const unfit of [[], [40], [2, 7, 9]]) expect(fitQuestion(post(body), new Set(unfit)), unfit.join()).toBeNull();
    });

    it('of anything that is not a set of assets there is none', () => {
        for (const other of [REPORT, null, [body], {...body, scope: {kind: 'portfolio', broker_ids: [2]}}]) expect(fitQuestion(post(other), new Set([2]))).toBeNull();
    });
});

describe('the analyses asked many at a time', () => {
    const risk = (start: string, codes: string[], mode = 'historical') => ({
        method: 'POST',
        url: '/api/v1/risk/query',
        body: {scope: {broker_ids: [1]}, date_range: {start}, target_currency: 'EUR', mode, analytics: codes.map((analytic_code) => ({instance_id: 'bars', analytic_code, parameters: {}})).map((one, index) => ({...one, instance_id: `${one.instance_id}-${index}`}))},
    });
    interface Body {
        analytics: Array<{instance_id: string; analytic_code: string}>;
        mode: string;
    }
    const answer = (body: unknown) => ({as_of: '2027-02-11', items: (body as Body).analytics.map(({instance_id, analytic_code}) => ({instance_id, analytic_code, mode: (body as Body).mode}))});

    it('come back as if each question had been asked alone', () => {
        const asked = [risk('a', ['kpi', 'var']), risk('b', ['kpi']), risk('a', ['kpi']), risk('a', ['stress'], 'current_composition')];
        const packs = packRisk(asked, 32);
        expect(packs.map(({members}) => members)).toEqual([[0, 2], [1], [3]]);
        for (const pack of packs) {
            const ids = (pack.request.body as Body).analytics.map(({instance_id}) => instance_id);
            expect(new Set(ids).size).toBe(ids.length);
            unpackRisk(pack, asked, answer(pack.request.body)).forEach((one, index) => expect(one).toEqual(answer(asked[pack.members[index]].body)));
        }
    });

    it('never beside another index, nor beside an analysis that reads days of its own: the days of the others would change', () => {
        const against = (...ids: number[]) => ({...risk('a', []), body: {...risk('a', []).body, analytics: ids.map((id) => ({instance_id: 'c', analytic_code: 'comparison', parameters: {comparison_asset_id: id}}))}});
        const asked = [risk('a', ['kpi']), against(4), against(7), against(4), risk('a', ['var']), risk('a', ['yearly_returns']), risk('a', ['trajectory_positions'])];
        expect(packRisk(asked, 32).map(({members}) => members)).toEqual([[0, 4], [1, 3], [2], [5, 6]]);
    });

    it('never more than the route takes, and a question is never split', () => {
        const packs = packRisk([risk('a', ['1', '2', '3']), risk('a', ['4', '5']), risk('a', ['6'])], 4);
        expect(packs.map(({members}) => members)).toEqual([[0], [1, 2]]);
        expect(() => packRisk([risk('a', ['1', '2', '3'])], 2)).toThrow(/2/);
    });

    it('an answer with other analyses than those asked stops the recording', () => {
        const asked = [risk('a', ['kpi']), risk('a', ['var'])];
        const [pack] = packRisk(asked, 32);
        const whole = answer(pack.request.body);
        expect(() => unpackRisk(pack, asked, {...whole, items: whole.items.slice(1)})).toThrow(/analyses/);
    });
});
