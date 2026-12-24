/**
 * AI Export v2 bump (wave 6, AIX): the components whose version moves 1 → 2 for T-U9, MF-C2, F-AI (b) and TJ-P0b.
 *
 * WHAT IS UNDER TEST. `portfolio.allocations_cash`, `broker.concentration_context` and
 * `broker.concentration_comparison` keep their schema-1 payload shape; v2 only makes a slice percent `null` when the
 * slices sum to zero or less (MF-C2), moves the shares through `percent_of` and splits the `reason_code` of an
 * unavailable comparison (T-U9). `portfolio.performance` and `broker.performance` v2 (TJ-P0b) keep their shape too: their
 * return and index count from the period's opening, 0 and 100, not from the first TWRR point. A version the compact
 * renderer does not list silently falls back to YAML, so the list in `templates/snapshot/componentVersions.ts` must carry
 * the new number: this file pins that, without freezing any prompt wording.
 */
import {describe, expect, it} from 'vitest';

import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

const FALLBACK = 'PAYLOAD YAML FALLBACK';

const directory = {assets: [], brokers: [{broker_id: 5, display_name: 'Named Broker'}], fx_pairs: []};

function section(componentId: string, componentVersion: number, payload: Record<string, unknown>) {
    return {component_id: componentId, component_version: componentVersion, schema_id: componentId, schema_version: 1, payload};
}

function render(componentId: string, componentVersion: number, payload: Record<string, unknown>) {
    const target = componentId.startsWith('broker.') ? {kind: 'broker', broker_id: 5} : {kind: 'portfolio'};
    return renderSnapshotDataText([section(componentId, componentVersion, payload)], target, directory).content;
}

const EUR = (amount: string) => ({code: 'EUR', amount});

/** One bucket of a period that opens with a loss of 2 %. */
const PERFORMANCE = {
    period_start: '2024-01-01',
    period_end: '2024-01-01',
    target_currency: 'EUR',
    twrr_percent: '-0.02',
    path_return_basis: 'historical_twrr',
    bucket_count: 1,
    buckets: [{index: 0, start_date: '2024-01-01', end_date: '2024-01-01', has_data: true, end_value: EUR('98'), return_percent: null, normalized_index_base_100: '98', return_from_first_ratio: '-0.02'}],
    contributors: [],
};

const V2_SECTIONS: ReadonlyArray<[string, Record<string, unknown>]> = [
    ['portfolio.allocations_cash', {by_type: [{name: 'ETF', percent: null, amount: EUR('100'), emoji: null}], by_sector: [], by_geography: []}],
    [
        'broker.concentration_context',
        {
            broker_id: 5,
            as_of: '2024-12-31',
            target_currency: 'EUR',
            position_count: 1,
            allocation_by_type: [{name: 'ETF', percent: null, amount: EUR('100'), emoji: null}],
            allocation_by_sector: [],
            allocation_by_geography: [],
            allocation_by_currency: [],
        },
    ],
    ['broker.concentration_comparison', {status: 'unavailable', reason_code: 'broker_has_no_positions', message: 'placeholder', broker_id: 5, target_currency: 'EUR'}],
    [
        'portfolio.flows_income',
        {
            period_start: '2024-01-01',
            period_end: '2024-12-31',
            target_currency: 'EUR',
            unallocated: [],
            income_effects: [],
            fx_on_cash_effects: [{description: 'FX on cash', code: 'fx_on_cash', category: 'Other', period_pnl: EUR('-30'), broker_id: 5, broker_name: 'Named Broker'}],
        },
    ],
    ['portfolio.fees_taxes', {period_start: '2024-01-01', period_end: '2024-12-31', target_currency: 'EUR', unallocated: [], cost_effects: []}],
    ['broker.flows_income_costs', {broker_id: 5, period_start: '2024-01-01', period_end: '2024-12-31', target_currency: 'EUR', unallocated: [], effects: []}],
    ['portfolio.performance', PERFORMANCE],
    ['broker.performance', {broker_id: 5, ...PERFORMANCE}],
];

/** The first version the renderer does not know: 3, except where a later bump moved the component on (78 L10b). */
function nextUnknownVersion(componentId: string): number {
    // 78 L10b: the comparison at v3; 78 L6 S7: the allocations with the cash per broker at v3; R7 (EX-B3): the Liquidity
    // sentence moves the allocations to v4 and the concentration context to v3
    if (componentId === 'portfolio.allocations_cash') return 5;
    return componentId === 'broker.concentration_comparison' || componentId === 'broker.concentration_context' ? 4 : 3;
}

describe('AI Export v2 bump — T-U9, MF-C2, F-AI (b) and TJ-P0b', () => {
    it.each(V2_SECTIONS)('%s v2 renders compactly, not as YAML', (componentId, payload) => {
        expect(render(componentId, 2, payload)).not.toContain(FALLBACK);
    });

    it.each(V2_SECTIONS)('%s: the version after the current one is unknown to the renderer and falls back to YAML', (componentId, payload) => {
        expect(render(componentId, nextUnknownVersion(componentId), payload)).toContain(FALLBACK);
    });

    // 78 L10b: the comparison's portfolio side became the owned brokers, whole (v3); the payload keeps its shape.
    it('broker.concentration_comparison v3 renders compactly, not as YAML', () => {
        const [, payload] = V2_SECTIONS.find(([componentId]) => componentId === 'broker.concentration_comparison')!;
        expect(render('broker.concentration_comparison', 3, payload)).not.toContain(FALLBACK);
    });

    it('keeps a null slice percent as the literal null, never 0', () => {
        const [, payload] = V2_SECTIONS[0];
        const content = render('portfolio.allocations_cash', 2, payload);
        expect(content).toContain('null');
    });
});

/** AX-4: a ratio that may now be unavailable (a zero total, an incomplete coverage) or a converted amount. */
const AX4_BUMPS: ReadonlyArray<[string, number]> = [
    ['portfolio.technical_coverage', 2],
    ['broker.technical_coverage', 2],
    ['portfolio.technical_breadth', 2],
    ['broker.technical_breadth', 2],
    ['portfolio.technical_indicators', 3],
    ['broker.technical_indicators', 3],
    ['asset.performance', 2],
    ['fx.exposure_base_quote', 2],
];

describe('AI Export version bumps of AX-4', () => {
    it.each(AX4_BUMPS)('%s v%i renders compactly, not as YAML', (componentId, version) => {
        expect(render(componentId, version, {states: [], assets: [], rows: []})).not.toContain(FALLBACK);
    });

    it.each(AX4_BUMPS)('%s: the version after v%i falls back to YAML', (componentId, version) => {
        expect(render(componentId, version + 1, {states: [], assets: [], rows: []})).toContain(FALLBACK);
    });
});
