// EX-S1 S3: the technical coverage of a portfolio or a broker, one row per asset.
import {type JsonRecord, isRecord, records} from './types';

/** The coverage of one asset over the signals asked for it. */
export type AssetCoverage = 'complete' | 'partial' | 'none';

function count(value: unknown): number {
    return typeof value === 'number' && Number.isFinite(value) ? value : 0;
}

function coverageOf(row: JsonRecord): AssetCoverage {
    if (count(row.included_signal_count) === 0) return 'none';
    if (count(row.included_partial_signal_count) > 0 || count(row.omitted_signal_count) > 0) return 'partial';
    return 'complete';
}

/** «reason n/requested», the partial reasons first, then the omitted ones; '' for a complete asset (an empty cell). */
function reasonsOf(row: JsonRecord, coverage: AssetCoverage): string {
    if (coverage === 'complete') return '';
    const requested = count(row.requested_signal_count);
    const parts: string[] = [];
    for (const field of ['partial_reasons', 'omission_reasons'] as const) {
        const reasons = row[field];
        if (!isRecord(reasons)) continue;
        for (const [reason, n] of Object.entries(reasons)) parts.push(`${reason} ${count(n)}/${requested}`);
    }
    return parts.join('; ');
}

/**
 * The payload of `portfolio.technical_coverage` / `broker.technical_coverage` as the prompt prints it: the summary as it
 * is; `entities` one row per asset with its coverage and reasons, and without an asset already in
 * `excluded_current_entities`; no `signals` table (the per-instance counts add nothing a reader can act on). The
 * backend payload is unchanged: this is presentation only.
 */
export function universeCoverageForPrompt(payload: JsonRecord): JsonRecord {
    const excluded = new Set((records(payload.excluded_current_entities) ?? []).map((row) => row.entity_id));
    const shaped: JsonRecord = {};
    for (const [key, value] of Object.entries(payload)) {
        if (key === 'signals') continue;
        if (key !== 'entities') {
            shaped[key] = value;
            continue;
        }
        shaped.entities = (records(value) ?? [])
            .filter((row) => !excluded.has(row.entity_id))
            .map((row) => {
                const coverage = coverageOf(row);
                return {
                    entity_id: row.entity_id,
                    coverage,
                    reason: reasonsOf(row, coverage),
                    available_start: row.available_start,
                    available_end: row.available_end,
                    observation_count: row.observation_count,
                    staleness_days: row.staleness_days,
                };
            });
    }
    return shaped;
}

/** A portfolio or broker coverage: a universe of assets. The coverage of one asset or one FX pair keeps its signal list. */
export function isUniverseCoverage(componentId: string): boolean {
    return componentId === 'portfolio.technical_coverage' || componentId === 'broker.technical_coverage';
}
