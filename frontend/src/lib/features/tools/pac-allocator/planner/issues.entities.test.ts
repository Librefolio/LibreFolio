// @vitest-environment jsdom
/**
 * What a refusal of the backend becomes on the page (`issues.ts`): the step its path opens, the name of what it is
 * about, the values of its sentence; the same for the problems of a copy, which may name a row not in the draft yet;
 * and the platform's own errors.
 *
 * Names, steps and keys only: the sentences are the catalogue's. jsdom is here for the compile target of
 * `draft.svelte.ts`, as in `request.test.ts`.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {setupI18n} from '$test/component';

// source.ts and the tool client import the API client. Nothing here talks to a server.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {PlannerDraft, type DraftAsset} from './draft.svelte';
import {formatPlannerMoneyPlain, formatPlannerPlainDecimal} from './format';
import {entityLabel, issueStep, presentIssue, presentIssues, presentSourceIssues, presentToolError, sourceEntityLabel, TOOL_ERROR_KEY_PREFIX} from './issues';
import {otherCashName} from './otherCash';
import type {RequestIdMap} from './request';
import type {PlannerSource, SourceIssue} from './source';
import type {PlannerIssue} from './types';

beforeAll(async () => {
    await setupI18n(); // «All the cash» is named through the catalogue
});

/** A draft with one of each thing a problem can name. */
function named() {
    const draft = new PlannerDraft('EUR', 'proportional');
    const brokerKey = draft.addManualBroker('Broker probe').key;
    const assetKey = 'asset:3';
    draft.addAsset({key: assetKey, name: 'ETF probe', price: {amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: '2026-09-16'}, exposures: []} as unknown as DraftAsset);
    const cash = draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '100', selected: '50'});
    const contribution = draft.addContribution('EUR', 'Saving probe').key;
    const unlabelled = draft.addContribution('EUR', '').key;
    draft.data.positions.push({key: 'position:1', assetKey, brokerKey, brokerName: 'unused'} as never, {key: 'position:2', assetKey: 'asset:404', brokerKey: 'broker:404', brokerName: 'Elsewhere'} as never);
    const ids: RequestIdMap = {
        routes: new Map([
            ['route:1', {assetKey, brokerKey}],
            ['route:2', {assetKey: 'asset:404', brokerKey: 'broker:404'}],
        ]),
        funding: new Map([
            ['funding:1', {brokerKey, fundingKey: 'f1'}],
            ['funding:2', {brokerKey: 'broker:404', fundingKey: 'f2'}],
        ]),
        capabilities: new Map(),
        provenance: new Map(),
    };
    return {draft, ids, brokerKey, assetKey, cash, contribution, unlabelled};
}

describe('issueStep: the step a path opens', () => {
    it.each([
        ['input', 'scenario'],
        ['holdings', 'assets'],
        ['assets', 'assets'],
        ['brokers', 'brokers'],
        ['cash', 'liquidity'],
        ['contributions', 'liquidity'],
        ['liquidity', 'liquidity'],
        ['funding', 'brokers'],
        ['routing', 'routing'],
        ['fx', 'fx'],
        ['targets', 'targets'],
        ['policy', 'strategy'],
        ['tax', 'tax'],
        ['prices', 'assets'],
        ['classifications', 'assets'],
        ['fx_quotes', 'fx'],
        ['cash_balances', 'liquidity'],
        ['current_distribution', 'targets'],
        ['wac_contexts', 'assets'],
        ['proof', null],
        ['result', null],
        ['a section the page does not know', 'review'],
    ])('%s → %s', (section, step) => {
        expect(issueStep({section} as never)).toBe(step);
    });

    it('a path with no section opens no step, and the conversion spread opens FX wherever it is', () => {
        expect(issueStep({} as never)).toBeNull();
        expect(issueStep({section: 'input', field: 'fx_spread_rate'} as never)).toBe('fx');
    });
});

describe('entityLabel: what a problem is about, by the name the user knows', () => {
    const s = named();
    const label = (kind: string, id: string, ids: RequestIdMap | undefined = s.ids) => entityLabel(s.draft, {kind, id}, ids);

    it.each([
        ['an Asset', 'asset', s.assetKey, 'ETF probe'],
        ['an Asset not in the draft', 'asset', 'asset:404', 'asset:404'],
        ['a Broker', 'broker', s.brokerKey, 'Broker probe'],
        ['a Broker not in the draft', 'broker', 'broker:404', 'broker:404'],
        ['a cash row', 'cash', s.cash.key, 'Bank probe · EUR'],
        ['a target entry on a cash cell', 'cash', `${s.brokerKey}:USD`, 'Broker probe · USD'],
        ['a cash cell of a Broker not in the draft', 'cash', 'broker:404:USD', 'broker:404:USD'],
        ['a cash with no Broker in its name', 'cash', 'nothing', 'nothing'],
        ['a position', 'holding', 'position:1', 'ETF probe · Broker probe'],
        ['a position on a Broker and Asset not in the draft', 'holding', 'position:2', 'asset:404 · Elsewhere'],
        ['a position not in the draft', 'holding', 'position:404', 'position:404'],
        ['a contribution', 'contribution', s.contribution, 'Saving probe'],
        ['a contribution with no label', 'contribution', s.unlabelled, s.unlabelled],
        ['a transfer', 'funding_route', 'funding:1', 'Broker probe'],
        ['a transfer to a Broker no longer there', 'funding_route', 'funding:2', 'broker:404'],
        ['a transfer the request did not name', 'funding_route', 'funding:404', 'funding:404'],
        ['an order route', 'order_route', 'route:1', 'ETF probe · Broker probe'],
        ['an order route on things no longer there', 'order_route', 'route:2', 'asset:404 · broker:404'],
        ['an order route the request did not name', 'order_route', 'route:404', 'route:404'],
        ['a rate', 'fx_rate', 'EURUSD', 'EURUSD'],
        ['a currency', 'currency', 'CHF', 'CHF'],
        ['something the page does not know', 'novelty', 'n:1', 'n:1'],
    ])('%s', (_case, kind, id, expected) => {
        expect(label(kind, id)).toBe(expected);
    });

    it.each(['scenario', 'solution', 'order'])('the %s has no name to write', (kind) => {
        expect(label(kind, 'x')).toBeNull();
    });

    it('«All the cash» reads by its own name, and nothing reads as nothing', () => {
        expect(label('other_cash', 'other')).toBe(otherCashName(false));
        expect(entityLabel(s.draft, null)).toBeNull();
    });

    it('without the request’s names a route keeps its id', () => {
        expect(entityLabel(s.draft, {kind: 'order_route', id: 'route:1'})).toBe('route:1');
        expect(entityLabel(s.draft, {kind: 'funding_route', id: 'funding:1'})).toBe('funding:1');
    });
});

const issue = (params: unknown[] = [], extra: Record<string, unknown> = {}) => ({code: 'allocation.probe', severity: 'error', kind: 'input', path: {section: 'assets', entity_kind: 'asset', entity_id: 'asset:3', field: 'price'}, params, ...extra}) as unknown as PlannerIssue;

describe('presentIssue: the sentence and its values', () => {
    afterEach(() => setPrivacyEnabled(false));

    const PARAMS = [
        {name: 'cash', kind: 'money', value: {amount: '1234.5', currency: 'CHF'}},
        {name: 'copy', kind: 'money', amount: '12', currency: 'EUR'},
        {name: 'quantity', kind: 'decimal', value: '1234567.500'},
        {name: 'who', kind: 'entity_ref', entity_id: 'asset:3'},
        {name: 'count', kind: 'integer', value: 4},
    ];

    it('carries the step, the name, the field and each value in its own form, the code among them', () => {
        const presented = presentIssue(issue(PARAMS), named().draft);

        expect({step: presented.step, entity: presented.entity, field: presented.field, severity: presented.severity}).toEqual({step: 'assets', entity: 'ETF probe', field: 'price', severity: 'error'});
        expect(presented.values).toEqual({
            cash: formatPlannerMoneyPlain('1234.5', 'CHF', {minorUnit: true}),
            copy: formatPlannerMoneyPlain('12', 'EUR', {minorUnit: true}),
            quantity: formatPlannerPlainDecimal('1234567.500'),
            who: 'asset:3',
            count: '4',
            code: 'allocation.probe',
        });
    });

    it('masks the money under privacy', () => {
        setPrivacyEnabled(true);
        const {values} = presentIssue(issue(PARAMS), named().draft);

        expect(values.cash).toContain(PRIVACY_PLACEHOLDER);
        expect(values.cash).not.toContain('1');
        expect(values.copy).toContain(PRIVACY_PLACEHOLDER);
    });

    it('says once a problem the backend repeats, and keeps two that differ by a value', () => {
        const {draft} = named();
        const one = issue([{name: 'count', kind: 'integer', value: 1}]);
        const two = issue([{name: 'count', kind: 'integer', value: 2}]);

        expect(presentIssues([one, one, two], draft).map((item) => item.values.count)).toEqual(['1', '2']);
    });
});

describe('the problems of a copy', () => {
    const source = {assets: [{asset_id: 'asset:7', name: 'Copied ETF'}], brokers: [{broker_id: 'broker:9', name: 'Copied Broker'}]} as unknown as PlannerSource;
    const s = named();
    const label = (kind: string, id: string, from: PlannerSource | null = source) => sourceEntityLabel(s.draft, from, {kind, id});

    it.each([
        ['an Asset of the draft', 'asset', s.assetKey, 'ETF probe'],
        ['an Asset the copy brings', 'asset', 'asset:7', 'Copied ETF'],
        ['an Asset neither knows', 'asset', 'asset:404', 'asset:404'],
        ['a price of an Asset', 'price', 'price:asset:7:2026-09-16', 'Copied ETF'],
        ['a Broker the copy brings', 'broker', 'broker:9', 'Copied Broker'],
        ['a Broker neither knows', 'broker', 'broker:404', 'broker:404'],
        ['a cash balance, with its currency', 'cash_balance', 'cash:broker:9:USD', 'Copied Broker · USD'],
        ['an exchange rate, by its pair', 'fx_quote', 'fx:EURUSD:2026-09-16', 'EURUSD'],
        ['an Asset on a Broker', 'holding', 'asset:7:broker:9', 'Copied ETF · Copied Broker'],
        ['a row that names neither', 'row', 'row:1', 'row:1'],
    ])('names %s', (_case, kind, id, expected) => {
        expect(label(kind, id)).toBe(expected);
    });

    it('names by the key without a copy to read, and nothing when there is nothing', () => {
        expect(label('asset', 'asset:7', null)).toBe('asset:7');
        expect(sourceEntityLabel(s.draft, source, null)).toBeNull();
    });

    it('lists each once, with the copy’s name', () => {
        const copy = issue([], {path: {section: 'prices', entity_kind: 'price', entity_id: 'price:asset:7:2026-09-16'}}) as unknown as SourceIssue;

        expect(presentSourceIssues([copy, copy], s.draft, source).map(({entity, step}) => ({entity, step}))).toEqual([{entity: 'Copied ETF', step: 'assets'}]);
    });
});

describe('presentToolError: the platform’s own errors', () => {
    it('reads its sentence by the code, with whether to try again and how many problems it carries', () => {
        expect(presentToolError({code: 'queue_full', retryable: true, issue_count: 3})).toMatchObject({code: 'queue_full', messageKey: `${TOOL_ERROR_KEY_PREFIX}.queue_full`, retryable: true, issueCount: 3});
    });

    it('a code the page does not know falls back to a sentence that names the code', () => {
        const unknown = presentToolError({code: 'novelty', retryable: false, issue_count: 0});

        expect(unknown.messageKey).toBe(`${TOOL_ERROR_KEY_PREFIX}.novelty`);
        expect(unknown.fallback).toContain('{code}');
        expect(presentToolError({code: 'queue_full', retryable: true, issue_count: 0}).fallback).not.toBe(unknown.fallback);
    });
});
