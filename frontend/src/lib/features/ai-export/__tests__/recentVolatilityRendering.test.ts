/**
 * The recent volatility beside the long one: `portfolio.recent_volatility` (78 R4, version 2 since TJ-P3) takes the
 * generic compact renderer. What this file pins:
 * - the portfolio is a table of two rows, its history and today's holdings, each with its pair and its own verdict;
 * - every volatility is an annualized percentage under a public name that says so, and can pass 100% unclipped;
 * - the reading threshold is a percentage too, beside the window it belongs to;
 * - holdings are A# refs, never database ids: in the rows and among the holdings that shortened a window;
 * - a withheld cell is an explicit null, its reason beside it;
 * - nothing falls back to YAML.
 */
import {describe, expect, it} from 'vitest';

import {renderSnapshotDataText} from '../templates/snapshotDataRenderer';

function window(measuredOn: string, window: string, extra: Record<string, unknown> = {}) {
    return {
        measured_on: measuredOn,
        window,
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

/** The portfolio opened a hundred days ago: its history is too short to compare, today's holdings are not. */
const PORTFOLIO_ROWS = [
    {measured_on: 'portfolio_history', long_volatility_ratio: 0.11, recent_volatility_ratio: 1.35, windows_comparable: false, comparability_reason_code: 'long_window_too_short'},
    {measured_on: 'todays_holdings', long_volatility_ratio: 0.18, recent_volatility_ratio: 0.3, windows_comparable: true, comparability_reason_code: null},
];

function section(portfolioRows: Record<string, unknown>[] = PORTFOLIO_ROWS) {
    return {
        component_id: 'portfolio.recent_volatility',
        component_version: 2,
        schema_id: 'portfolio.recent_volatility',
        schema_version: 1,
        payload: {
            composition_as_of: '2026-11-23',
            calculation_currency: 'EUR',
            recent_window_days: 60,
            long_window_months: 12,
            min_quotes: 20,
            noise_reading_threshold_ratio: 0.25,
            comparable_long_window_multiple: 3,
            windows: [
                window('portfolio_history', 'long', {analyzed_start: '2026-08-16', n_observations: 70}),
                window('portfolio_history', 'recent'),
                window('todays_holdings', 'long', {window_shortened_by: [{asset_id: 9002}]}),
                window('todays_holdings', 'recent'),
                window('each_holding', 'long'),
                window('each_holding', 'recent'),
            ],
            portfolio_rows: portfolioRows,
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

const directory = {
    assets: [
        {asset_id: 9001, display_name: 'Daily Stock', ticker: 'DLY', currency: 'EUR', asset_type: 'STOCK', quote_base_quantity: 1},
        {asset_id: 9002, display_name: 'Weekly Fund', ticker: 'WKF', currency: 'EUR', asset_type: 'FUND', quote_base_quantity: 1},
    ],
    brokers: [],
    fx_pairs: [],
};

describe('78 R4: the recent volatility beside the long one', () => {
    const content = (portfolioRows?: Record<string, unknown>[]) => renderSnapshotDataText([section(portfolioRows)], {kind: 'portfolio'}, directory).content;
    const COMPONENT = 'portfolio.recent_volatility';

    it('renders compactly, never as YAML', () => {
        expect(content()).toContain('COMPONENT portfolio.recent_volatility');
        expect(content()).not.toContain('PAYLOAD YAML FALLBACK');
    });

    it('prints every volatility as an annualized percentage, unclipped past 100%', () => {
        const text = content();
        expect(table(text, COMPONENT, 'portfolio_rows')).toEqual([
            {row: '1', measured_on: 'portfolio_history', long_volatility_annualized_percent: '11%', recent_volatility_annualized_percent: '135%', windows_comparable: 'false', comparability_reason_code: 'long_window_too_short'},
            {row: '2', measured_on: 'todays_holdings', long_volatility_annualized_percent: '18%', recent_volatility_annualized_percent: '30%', windows_comparable: 'true', comparability_reason_code: 'null'},
        ]);
        expect(text).toMatch(/\|row\|asset_ref\|long_volatility_annualized_percent\|recent_volatility_annualized_percent\|/);
        expect(text).not.toMatch(/_ratio\b/);
    });

    it('prints a volatility of 0 as 0% and a missing one as null', () => {
        const [history, today] = table(
            content([
                {...PORTFOLIO_ROWS[0], long_volatility_ratio: 0},
                {...PORTFOLIO_ROWS[1], recent_volatility_ratio: null, windows_comparable: false, comparability_reason_code: 'recent_window_unavailable'},
            ]),
            COMPONENT,
            'portfolio_rows',
        );
        expect([history.long_volatility_annualized_percent, history.recent_volatility_annualized_percent]).toEqual(['0%', '135%']);
        expect([today.long_volatility_annualized_percent, today.recent_volatility_annualized_percent]).toEqual(['18%', 'null']);
    });

    it('states each window on its own row, by what it was measured on, with the holding that shortened it', () => {
        const rows = table(content(), COMPONENT, 'windows');
        expect(rows.map((row) => [row.measured_on, row.window, row.analyzed_start, row.n_observations])).toEqual([
            ['portfolio_history', 'long', '2026-08-16', '70'],
            ['portfolio_history', 'recent', '2026-09-25', '42'],
            ['todays_holdings', 'long', '2025-11-24', '250'],
            ['todays_holdings', 'recent', '2026-09-25', '42'],
            ['each_holding', 'long', '2025-11-24', '250'],
            ['each_holding', 'recent', '2026-09-25', '42'],
        ]);
        expect(rows.map((row) => row.window_shortened_by.includes('A2'))).toEqual([false, false, true, false, false, false]);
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
