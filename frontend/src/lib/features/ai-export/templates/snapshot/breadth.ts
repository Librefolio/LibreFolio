// Breadth state tables.
import {normalizedRatioPercent} from './cells';
import {pipeTable} from './tables';
import {type JsonRecord, type MutableSnapshotFormatDiagnostics, records} from './types';

export function renderBreadth(payload: JsonRecord, diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
    const states = records(payload.states);
    if (!states) return undefined;
    return [
        'SUMMARY',
        pipeTable(
            ['period_position_leg_count', 'period_contributor_asset_count', 'eligible_asset_count', 'covered_asset_count', 'eligible_portfolio_weight_percent', 'covered_portfolio_weight_percent', 'covered_weight_ratio_percent'],
            [
                [
                    payload.period_position_leg_count,
                    payload.period_contributor_asset_count,
                    payload.eligible_asset_count,
                    payload.covered_asset_count,
                    normalizedRatioPercent(payload.eligible_portfolio_weight_ratio, diagnostics),
                    normalizedRatioPercent(payload.covered_portfolio_weight_ratio, diagnostics),
                    normalizedRatioPercent(payload.covered_weight_ratio, diagnostics),
                ],
            ],
            diagnostics,
        ),
        'WEIGHT SEMANTICS',
        'portfolio_weight_percent and *_portfolio_weight_percent use gross absolute open-position market value. technical_normalized_weight_percent sums to 100% across each covered signal/output universe.',
        'STATES',
        pipeTable(
            ['signal_code', 'output_key', 'state', 'covered_asset_count', 'covered_portfolio_weight_percent', 'unweighted_count', 'unweighted_ratio_percent', 'technical_normalized_weight_percent'],
            states.map((state) => [
                state.signal_code,
                state.output_key,
                state.state,
                state.covered_asset_count,
                normalizedRatioPercent(state.covered_portfolio_weight_ratio, diagnostics),
                state.unweighted_count,
                normalizedRatioPercent(state.unweighted_ratio, diagnostics),
                normalizedRatioPercent(state.technical_normalized_weight_ratio, diagnostics),
            ]),
            diagnostics,
        ),
    ].join('\n');
}
