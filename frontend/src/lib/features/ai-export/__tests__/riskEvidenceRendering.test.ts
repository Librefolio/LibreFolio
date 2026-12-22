/**
 * The risk evidence: `portfolio.risk_concentration`, `portfolio.tail_risk` (78 L8a, both version 2 since TJ-P3) and
 * `portfolio.correlated_pairs` (78 L8b, version 1) take the generic compact renderer. What this file pins:
 * - the bad month is a table of two rows, the portfolio's history and today's holdings, each with its own figures and window;
 *   a loss of 0 is printed as 0%, a figure that is missing as null, with its reason on the row;
 * - every ratio is a percentage under a public name that says what it is («loss» for a loss written as a positive number,
 *   «return» for the worst window, which keeps its sign);
 * - a holding's share of risk and an annualized volatility can pass 100% and are not clipped;
 * - holdings are A# refs, never database ids: in the rows, in the pairs, in the holdings that shortened the window and in
 *   those left out, also inside a row of the bad month;
 * - a correlation stays a number between -1 and 1, never a percentage; the pairs' risk share threshold is a percentage;
 * - nothing falls back to YAML;
 * - the internal dataset is not one of the public Export Data choices.
 */
import {describe, expect, it} from 'vitest';

import {AI_EXPORT_DATASET_IDS} from '../catalog/shared';
import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

const WINDOW = {
    status: 'ok',
    mode: 'current_composition',
    composition_as_of: '2026-11-23',
    requested_start: '2025-11-23',
    requested_end: '2026-11-23',
    analyzed_start: '2026-02-02',
    analyzed_end: '2026-11-23',
    n_observations: 210,
    coverage_ratio: 0.98,
    calculation_currency: 'EUR',
    window_semantics: 'Measured on today’s holdings over the analyzed window.',
    weight_basis: 'Shares of the net worth of the exported scope.',
    warning_codes: ['short_history'],
    window_shortened_by: [{asset_id: 9002}],
    excluded_assets: [{asset_id: 9017, reason: 'no_price_source'}],
};

const HISTORY = {
    measured_on: 'portfolio_history',
    status: 'ok',
    reason_code: null,
    message: null,
    value_at_risk_loss_ratio: 0,
    expected_shortfall_loss_ratio: 0,
    worst_window_return_ratio: 0.004,
    worst_window_start: '2026-07-01',
    worst_window_end: '2026-07-30',
    horizon_observations: 22,
    overlapping_windows: 118,
    analyzed_start: '2026-05-04',
    analyzed_end: '2026-11-23',
    n_observations: 140,
    coverage_ratio: 0.91,
    warning_codes: [],
    window_shortened_by: [],
    excluded_assets: [],
};

/** The history of a portfolio open for fifty days: too short for a bad month. */
const HISTORY_TOO_SHORT = {
    ...HISTORY,
    status: 'unavailable',
    reason_code: 'insufficient_history',
    message: 'The bad-month loss is unavailable.',
    ...Object.fromEntries(
        ['value_at_risk_loss_ratio', 'expected_shortfall_loss_ratio', 'worst_window_return_ratio', 'worst_window_start', 'worst_window_end', 'horizon_observations', 'overlapping_windows', 'analyzed_start', 'analyzed_end', 'n_observations', 'coverage_ratio'].map((name) => [name, null]),
    ),
};

const TODAY = {
    measured_on: 'todays_holdings',
    status: 'ok',
    reason_code: null,
    message: null,
    value_at_risk_loss_ratio: 0.07,
    expected_shortfall_loss_ratio: 0.09,
    worst_window_return_ratio: -0.12,
    worst_window_start: '2026-03-02',
    worst_window_end: '2026-03-30',
    horizon_observations: 21,
    overlapping_windows: 190,
    analyzed_start: '2026-02-02',
    analyzed_end: '2026-11-23',
    n_observations: 210,
    coverage_ratio: 0.98,
    warning_codes: ['short_history'],
    window_shortened_by: [{asset_id: 9002}],
    excluded_assets: [{asset_id: 9017, reason: 'no_price_source'}],
};

function sections(history: Record<string, unknown> = HISTORY) {
    return [
        {
            component_id: 'portfolio.risk_concentration',
            component_version: 2,
            schema_id: 'portfolio.risk_concentration',
            schema_version: 1,
            payload: {
                ...WINDOW,
                todays_holdings_volatility_ratio: 1.25,
                effective_number_of_assets: 2.6,
                diversification_multiple: 1.3,
                cash_weight_ratio: 0.4,
                excluded_weight_ratio: 0.05,
                rows: [
                    {asset_id: 9001, weight_ratio: 0.3, risk_share_ratio: 1.12},
                    {asset_id: 9002, weight_ratio: 0.15, risk_share_ratio: -0.12},
                ],
            },
        },
        {
            component_id: 'portfolio.tail_risk',
            component_version: 2,
            schema_id: 'portfolio.tail_risk',
            schema_version: 1,
            payload: {
                composition_as_of: '2026-11-23',
                requested_start: '2025-11-23',
                requested_end: '2026-11-23',
                calculation_currency: 'EUR',
                confidence_level: 0.95,
                horizon_days: 30,
                rows: [history, TODAY],
                window_semantics: 'Two rows over the same requested window.',
                weight_basis: 'Losses are shares of the value measured.',
                bad_month_semantics: 'Overlapping 30-day windows.',
            },
        },
        {
            component_id: 'portfolio.correlated_pairs',
            component_version: 1,
            schema_id: 'portfolio.correlated_pairs',
            schema_version: 1,
            payload: {
                ...WINDOW,
                min_risk_share_ratio: 0.02,
                min_correlation: 0.8,
                max_high_pairs: 8,
                pairs_semantics: 'Pearson correlation of daily returns.',
                considered_asset_count: 3,
                considered_pair_count: 3,
                high_pairs: [{first_asset_id: 9001, second_asset_id: 9002, correlation: 0.9123}],
                low_pairs: [{first_asset_id: 9002, second_asset_id: 9003, correlation: -0.2345}],
            },
        },
    ];
}

/** The rows of one pipe table of one component, by column name. */
function table(content: string, componentId: string, name: string): Record<string, string>[] {
    const component = content.split('COMPONENT ').find((block) => block.startsWith(`${componentId}\n`));
    if (!component) throw new Error(`no component ${componentId} in the rendered text`);
    const lines = component.split('\n');
    const start = lines.indexOf(`TABLE ${name}`);
    if (start < 0) throw new Error(`no table ${name} in ${componentId}`);
    const cells = (line: string) => line.split('|').slice(1, -1);
    const header = cells(lines[start + 1]);
    const rows: Record<string, string>[] = [];
    for (const line of lines.slice(start + 2)) {
        if (!line.startsWith('|')) break;
        rows.push(Object.fromEntries(cells(line).map((cell, index) => [header[index], cell])));
    }
    return rows;
}

function render(history?: Record<string, unknown>): string {
    // The backend's entity directory names every `*asset_id` of the payloads (`runtime_service._collect_entity_ids`),
    // `first_asset_id` and `second_asset_id` included; the renderer's own walk reads only `asset_id`.
    const names: Record<number, string> = {9001: 'Alpha Corp', 9002: 'Beta Fund', 9003: 'Gamma Coin', 9017: 'Delta Stock'};
    const entityDirectory = {assets: Object.entries(names).map(([id, name]) => ({asset_id: Number(id), display_name: name})), brokers: []};
    return renderSnapshotDataText(sections(history), {kind: 'portfolio', broker_scope: []}, entityDirectory).content;
}

describe('AI Export risk evidence rendering (78 L8a)', () => {
    it('keeps portfolio.risk_evidence out of the public Export Data choices', () => {
        expect(AI_EXPORT_DATASET_IDS).not.toContain('portfolio.risk_evidence');
    });

    it('prints every component compactly, never as YAML', () => {
        const rendered = render();
        for (const id of ['portfolio.risk_concentration', 'portfolio.tail_risk', 'portfolio.correlated_pairs']) expect(rendered).toContain(`COMPONENT ${id}\n`);
        expect(rendered).not.toContain('PAYLOAD YAML FALLBACK');
    });

    it('prints the bad month as two rows of named losses, a signed worst-window return and their own window; no loss is 0%', () => {
        const rendered = render();
        const rows = table(rendered, 'portfolio.tail_risk', 'rows');
        expect(rows).toHaveLength(2);
        expect(rows[0]).toMatchObject({
            measured_on: 'portfolio_history',
            status: 'ok',
            value_at_risk_loss_percent: '0%',
            expected_shortfall_loss_percent: '0%',
            worst_window_return_percent: '0.4%',
            overlapping_windows: '118',
            analyzed_start: '2026-05-04',
            n_observations: '140',
            coverage_percent: '91%',
        });
        expect(rows[1]).toMatchObject({
            measured_on: 'todays_holdings',
            status: 'ok',
            value_at_risk_loss_percent: '7%',
            expected_shortfall_loss_percent: '9%',
            worst_window_return_percent: '-12%',
            overlapping_windows: '190',
            analyzed_start: '2026-02-02',
            n_observations: '210',
            coverage_percent: '98%',
        });
        expect(rendered).toContain('|confidence_level|0.95|');
        expect(rendered).toContain('|horizon_days|30|');
    });

    it('prints a missing bad month as null with its reason, and leaves the other row whole', () => {
        const [history, today] = table(render(HISTORY_TOO_SHORT), 'portfolio.tail_risk', 'rows');
        expect(history).toMatchObject({measured_on: 'portfolio_history', status: 'unavailable', reason_code: 'insufficient_history', value_at_risk_loss_percent: 'null', expected_shortfall_loss_percent: 'null', worst_window_return_percent: 'null', analyzed_start: 'null'});
        expect(today).toMatchObject({measured_on: 'todays_holdings', status: 'ok', value_at_risk_loss_percent: '7%'});
    });

    it('names by A# ref the holdings inside a row of the bad month', () => {
        const rendered = render();
        const [history, today] = table(rendered, 'portfolio.tail_risk', 'rows');
        const refOf = (name: string) => {
            const ref = new RegExp(`\\|(A\\d+)\\|${name}\\|`).exec(rendered)?.[1];
            if (!ref) throw new Error(`${name} has no ref in the entity directory`);
            return ref;
        };
        expect(today.window_shortened_by).toContain(refOf('Beta Fund'));
        expect(today.excluded_assets).toContain(refOf('Delta Stock'));
        expect(today.excluded_assets).toContain('no_price_source');
        expect([history.window_shortened_by, history.excluded_assets]).toEqual(['[]', '[]']);
    });

    it('prints weights, cash and exclusions as percentages, and neither clips nor rescales a share of risk or a volatility', () => {
        const rendered = render();
        expect(rendered).toContain('|todays_holdings_volatility_annualized_percent|125%|');
        expect(rendered).toContain('|cash_weight_percent|40%|');
        expect(rendered).toContain('|excluded_weight_percent|5%|');
        expect(rendered).toContain('|coverage_percent|98%|');
        expect(rendered).toContain('|diversification_multiple|1.3|');
        expect(rendered).toContain('112%');
        expect(rendered).toContain('-12%');
        expect(rendered).toContain('weight_percent');
        expect(rendered).toContain('risk_share_percent');
        expect(rendered).not.toMatch(/_ratio\b/);
    });

    it('prints a correlation as a number and the weight threshold of the pairs as a percentage', () => {
        const rendered = render();
        expect(rendered).toContain('|min_risk_share_percent|2%|');
        expect(rendered).toContain('|min_correlation|0.8|');
        expect(rendered).toContain('0.9123');
        expect(rendered).toContain('-0.2345');
        expect(rendered).not.toContain('91.23%');
    });

    it('names every holding by its A# ref and never by its database id', () => {
        const rendered = render();
        for (const id of ['9001', '9002', '9003', '9017']) expect(rendered).not.toContain(id);
        expect(rendered).not.toContain('asset_unmapped');
        expect(rendered).toMatch(/\bA1\b/);
        expect(rendered).toMatch(/\bA3\b/);
    });
});
