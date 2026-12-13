/**
 * The recent volatility beside the long one: `portfolio.recent_volatility` (78 R4) is a version 1 component, so it
 * takes the generic compact renderer. What this file pins:
 * - every volatility is an annualized percentage under a public name that says so, and can pass 100% unclipped;
 * - the reading threshold is a percentage too, beside the window it belongs to;
 * - holdings are A# refs, never database ids: in the rows and among the holdings that shortened a window;
 * - a withheld cell is an explicit null, its reason beside it;
 * - nothing falls back to YAML.
 */
import {describe, expect, it} from 'vitest';

import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

function window(window: string, measure: string, extra: Record<string, unknown> = {}) {
    return {
        window,
        measure,
        status: 'ok',
        reason_code: null,
        message: null,
        requested_start: window === 'long' ? '2025-11-23' : '2026-09-25',
        requested_end: '2026-11-23',
        analyzed_start: window === 'long' ? '2025-11-24' : '2026-09-25',
        analyzed_end: '2026-11-23',
        n_observations: window === 'long' ? 250 : 42,
        annualization_factor: 252,
        window_shortened_by: [],
        ...extra,
    };
}

function section() {
    return {
        component_id: 'portfolio.recent_volatility',
        component_version: 1,
        schema_id: 'portfolio.recent_volatility',
        schema_version: 1,
        payload: {
            status: 'ok',
            mode: 'current_composition',
            composition_as_of: '2026-11-23',
            calculation_currency: 'EUR',
            recent_window_days: 60,
            long_window_months: 12,
            min_quotes: 20,
            noise_reading_threshold_ratio: 0.25,
            comparable_long_window_multiple: 3,
            windows: [window('long', 'portfolio', {window_shortened_by: [{asset_id: 9002}]}), window('recent', 'portfolio'), window('long', 'holdings'), window('recent', 'holdings')],
            portfolio_long_volatility_ratio: 0.18,
            portfolio_recent_volatility_ratio: 1.35,
            portfolio_windows_comparable: true,
            portfolio_comparability_reason_code: null,
            holdings_windows_comparable: true,
            holdings_comparability_reason_code: null,
            rows: [
                {asset_id: 9001, long_volatility_ratio: 0.2, recent_volatility_ratio: 0.35, long_quotes: 250, recent_quotes: 42, long_notes: [], recent_notes: []},
                {asset_id: 9002, long_volatility_ratio: 0.6, recent_volatility_ratio: null, long_quotes: 52, recent_quotes: 9, long_notes: [], recent_notes: ['too_few_quotes']},
            ],
            excluded_assets: [],
            volatility_semantics: 'Annualized volatility of daily returns.',
            cell_semantics: 'A blocking reason withholds the figure.',
            noise_semantics: 'A reading threshold, not a measurement.',
        },
    };
}

const directory = {
    assets: [
        {asset_id: 9001, display_name: 'Daily Stock', ticker: 'DLY', currency: 'EUR', asset_type: 'STOCK', quote_base_quantity: 1},
        {asset_id: 9002, display_name: 'Weekly Fund', ticker: 'WKF', currency: 'EUR', asset_type: 'FUND', quote_base_quantity: 1},
    ],
    brokers: [],
    fx_pairs: [],
};

describe('78 R4: the recent volatility beside the long one', () => {
    const content = () => renderSnapshotDataText([section()], {kind: 'portfolio'}, directory).content;

    it('renders compactly, never as YAML', () => {
        expect(content()).toContain('COMPONENT portfolio.recent_volatility');
        expect(content()).not.toContain('PAYLOAD YAML FALLBACK');
    });

    it('prints every volatility as an annualized percentage, unclipped past 100%', () => {
        const text = content();
        expect(text).toContain('|portfolio_long_volatility_annualized_percent|18%|');
        expect(text).toContain('|portfolio_recent_volatility_annualized_percent|135%|');
        expect(text).toMatch(/\|row\|asset_ref\|long_volatility_annualized_percent\|recent_volatility_annualized_percent\|/);
        expect(text).not.toMatch(/_volatility_ratio/);
    });

    it('prints the reading threshold as a percentage', () => {
        expect(content()).toContain('|noise_reading_threshold_percent|25%|');
    });

    it('names holdings by A# ref, and a withheld cell is null with its reason', () => {
        const text = content();
        expect(text).not.toMatch(/\b900[12]\b/);
        expect(text).toContain('|2|A2|60%|null|52|9|[]|["too_few_quotes"]|');
    });
});
