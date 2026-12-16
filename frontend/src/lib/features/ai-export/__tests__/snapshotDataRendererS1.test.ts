/**
 * @vitest-environment node
 *
 * EX-S1 (release 1.5) — two renderer cuts of the portfolio and broker overview, same payloads, same component versions.
 *
 * S3: `portfolio.technical_coverage` / `broker.technical_coverage` print one row per asset — its coverage
 * (`complete`, `partial`, `none`) and the reasons with their counts over the signals asked for that asset — and no
 * longer the table of every signal instance. An asset excluded from the technical universe stays in
 * `excluded_current_entities` only. S4: `portfolio.asset_market_context` / `broker.asset_market_context` print each
 * event's description once, in a legend keyed by a column the event rows already carry.
 * Pins structure only: never a wording the backend writes.
 */
import {describe, expect, it} from 'vitest';

import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

const FALLBACK = 'PAYLOAD YAML FALLBACK';
const directory = {
    assets: [
        {asset_id: 1, display_name: 'First ETF'},
        {asset_id: 2, display_name: 'Second ETF'},
        {asset_id: 3, display_name: 'Third Share'},
        {asset_id: 4, display_name: 'Unpriced Bond'},
    ],
    brokers: [{broker_id: 5, display_name: 'First Broker'}],
    fx_pairs: [],
};

function render(componentId: string, componentVersion: number, payload: Record<string, unknown>, target: Record<string, unknown>) {
    const section = {component_id: componentId, component_version: componentVersion, schema_id: componentId, schema_version: 1, payload};
    return renderSnapshotDataText([section], target, directory).content;
}

/** The pipe table printed under `TABLE <name>`, as header → cells rows. */
function table(content: string, name: string): Record<string, string>[] {
    const lines = content.split('\n');
    const start = lines.indexOf(`TABLE ${name}`);
    expect(start, `TABLE ${name} in the rendering`).toBeGreaterThanOrEqual(0);
    const body: string[] = [];
    for (const line of lines.slice(start + 1)) {
        if (!line.startsWith('|')) break;
        body.push(line);
    }
    const cells = (line: string) => line.slice(1, -1).split('|');
    const [header, ...rows] = body.map(cells);
    return rows.map((row) => Object.fromEntries(header.map((column, index) => [column, row[index]])));
}

function entity(assetId: number, counts: {requested: number; included: number; partial: number; omitted: number}, reasons: {partial?: Record<string, number>; omission?: Record<string, number>} = {}) {
    return {
        entity_id: `asset:${assetId}`,
        observation_count: counts.included ? 250 : 0,
        available_start: counts.included ? '2026-01-02' : null,
        available_end: counts.included ? '2026-12-14' : null,
        staleness_days: counts.included ? 0 : null,
        requested_signal_count: counts.requested,
        included_signal_count: counts.included,
        included_partial_signal_count: counts.partial,
        omitted_signal_count: counts.omitted,
        omission_reasons: reasons.omission ?? {},
        partial_reasons: reasons.partial ?? {},
    };
}

function coveragePayload() {
    return {
        period_position_leg_count: 4,
        period_contributor_asset_count: 4,
        eligible_asset_count: 3,
        covered_asset_count: 2,
        eligible_portfolio_weight_ratio: 1,
        covered_portfolio_weight_ratio: 0.8,
        covered_weight_ratio: 0.8,
        entities: [
            entity(1, {requested: 20, included: 20, partial: 0, omitted: 0}),
            entity(2, {requested: 20, included: 18, partial: 12, omitted: 2}, {partial: {incomplete_warmup: 12}, omission: {insufficient_history: 2}}),
            entity(3, {requested: 20, included: 0, partial: 0, omitted: 20}, {omission: {no_price_history: 20}}),
            // Excluded from the technical universe: printed in excluded_current_entities, never twice.
            entity(4, {requested: 20, included: 0, partial: 0, omitted: 20}, {omission: {no_price_history: 20}}),
        ],
        current_position_asset_count: 4,
        current_scope_valued_asset_count: 4,
        current_scope_unvalued_asset_count: 0,
        eligible_current_scope_weight_ratio: 0.9,
        covered_current_scope_weight_ratio: 0.8,
        excluded_current_scope_weight_ratio: 0.1,
        excluded_current_asset_count: 1,
        excluded_current_entities: [{entity_id: 'asset:4', reason_code: 'unpriced_bond'}],
        signals: [
            {instance_id: 'ema_200', signal_code: 'EMA', ok_count: 1, partial_count: 2, unavailable_count: 0, failed_count: 0, omission_reasons: {}, partial_reasons: {incomplete_warmup: 2}},
            {instance_id: 'rsi_14', signal_code: 'RSI', ok_count: 3, partial_count: 0, unavailable_count: 0, failed_count: 0, omission_reasons: {}, partial_reasons: {}},
        ],
    };
}

describe('EX-S1 S3: technical coverage in one row per asset', () => {
    it.each([
        ['portfolio.technical_coverage', {kind: 'portfolio'}],
        ['broker.technical_coverage', {kind: 'broker', broker_id: 5}],
    ] as const)('%s prints coverage and reasons per asset, and no signal table', (componentId, target) => {
        const content = render(componentId, 2, coveragePayload(), target);

        expect(content).not.toContain(FALLBACK);
        expect(content).not.toContain('TABLE signals');
        const rows = table(content, 'entities');
        expect(rows.map((row) => row.entity_ref)).toEqual(['A1', 'A2', 'A3']);
        const byRef = Object.fromEntries(rows.map((row) => [row.entity_ref, row]));
        expect(byRef.A1.coverage).toBe('complete');
        expect(byRef.A1.reason).toBe('');
        // A partial asset with two reasons, each over the signals asked for that asset.
        expect(byRef.A2.coverage).toBe('partial');
        expect(byRef.A2.reason).toBe('incomplete_warmup 12/20; insufficient_history 2/20');
        expect(byRef.A3.coverage).toBe('none');
        expect(byRef.A3.reason).toBe('no_price_history 20/20');
        // The counts the coverage and reason replace are gone from the row.
        expect(Object.keys(rows[0])).not.toContain('requested_signal_count');
        expect(content).not.toContain('partial_reasons');
        // The excluded asset is in one place only.
        expect(table(content, 'excluded_current_entities').map((row) => row.entity_ref)).toEqual(['A4']);
        // The summary is untouched.
        expect(content).toContain('|covered_asset_count|2|');
    });

    it('leaves the single-entity coverage of an asset as it is: its signal list is the detail of that one asset', () => {
        const payload = {
            selected_entity_count: 1,
            eligible_entity_count: 1,
            covered_entity_count: 1,
            entities: [entity(1, {requested: 20, included: 20, partial: 0, omitted: 0})],
            signals: coveragePayload().signals,
        };
        const content = render('asset.technical_coverage', 1, payload, {kind: 'asset', asset_id: 1});
        expect(content).toContain('TABLE signals');
    });
});

function marketContext(events: readonly Record<string, unknown>[]) {
    return {policy_code: 'portfolio_asset_snapshot_v2', entities: [{entity_id: 'asset:1', value_unit: 'EUR', observation_count: 63, current_value: 100.5}], latest_events: events};
}

function event(assetId: number, key: string, signalCode: string, description: string, date: string) {
    return {entity_id: `asset:${assetId}`, date, direction: 'up', key, signal_code: signalCode, signal_category: 'trend', semantic_description: description, values: {difference: 1, left: 101, right: 100}};
}

describe('EX-S1 S4: one legend for the event descriptions', () => {
    const EMA = 'Smooths prices with greater weight on recent observations. (line_crossover: ema_20_ema_50)';
    const MACD = 'Compares fast and slow exponential price trends. (threshold_crossing: macd_histogram_zero)';

    it.each([
        ['portfolio.asset_market_context', {kind: 'portfolio'}],
        ['broker.asset_market_context', {kind: 'broker', broker_id: 5}],
    ] as const)('%s prints each description once, keyed by the event key', (componentId, target) => {
        const events = [event(1, 'ema_20_ema_50', 'EMA', EMA, '2026-11-24'), event(2, 'ema_20_ema_50', 'EMA', EMA, '2026-12-14'), event(3, 'macd_histogram_zero', 'MACD', MACD, '2026-12-09')];
        const content = render(componentId, 2, marketContext(events), target);

        expect(content).not.toContain(FALLBACK);
        // Two events of the same signal: the description printed once.
        expect(content.split(EMA)).toHaveLength(2);
        expect(content.split(MACD)).toHaveLength(2);
        const rows = table(content, 'latest_events');
        expect(rows).toHaveLength(3);
        expect(Object.keys(rows[0])).not.toContain('semantic_description');
        const legend = table(content, 'latest_events_legend');
        expect(legend.map(({key, semantic_description}) => ({key, semantic_description}))).toEqual([
            {key: 'ema_20_ema_50', semantic_description: EMA},
            {key: 'macd_histogram_zero', semantic_description: MACD},
        ]);
        // Every key of the legend is a value the event rows carry in their own column.
        expect(new Set(rows.map((row) => row.key))).toEqual(new Set(legend.map((row) => row.key)));
    });

    it('prints no legend when there is no event', () => {
        const content = render('portfolio.asset_market_context', 2, marketContext([]), {kind: 'portfolio'});
        expect(content).not.toContain('latest_events_legend');
    });
});
