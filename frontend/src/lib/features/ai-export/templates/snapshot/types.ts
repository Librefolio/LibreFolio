// Shared types of the Snapshot Data renderer and the counters of what it formats.

export type JsonRecord = Record<string, unknown>;

export interface SnapshotDataTextBlock {
    readonly id: string;
    readonly content: string;
}

export interface RenderedSnapshotDataText {
    readonly content: string;
    readonly blocks: readonly SnapshotDataTextBlock[];
    readonly wrapper: string;
    readonly formatPreamble: string;
    readonly entityDirectory: string;
    readonly signalMetrics: readonly SnapshotSignalMetric[];
    readonly formatDiagnostics: SnapshotFormatDiagnostics;
}

export interface SnapshotFormatDiagnostics {
    readonly numeric_values_compacted: number;
    readonly floating_point_noise_normalized: number;
    readonly bounded_values_snapped: number;
    readonly event_differences_zeroed: number;
    readonly monetary_residuals_zeroed: number;
    readonly normalized_ratio_percent_values: number;
    readonly already_scaled_percent_values: number;
    readonly empty_columns_removed: number;
    readonly empty_parent_columns_removed: number;
    readonly null_columns_declared: number;
    readonly semantic_duplicate_columns_detected: number;
    readonly empty_temporal_rows_detected: number;
    readonly empty_temporal_rows_omitted: number;
    readonly temporal_rows_rendered: number;
    readonly indicator_history_rows_sampled_out: number;
}

export interface SnapshotSignalMetric {
    readonly component_id: string;
    readonly kind: 'indicator' | 'event';
    readonly signal_code: string;
    readonly instance_count: number;
    readonly history_row_count: number;
    readonly source_history_row_count: number;
    readonly sampled_history_row_count: number;
    readonly history_chars: number;
    readonly event_count: number;
    readonly event_chars: number;
    readonly definition_chars: number;
    readonly summary_chars: number;
}

export interface MutableSnapshotFormatDiagnostics {
    numeric_values_compacted: number;
    floating_point_noise_normalized: number;
    bounded_values_snapped: number;
    event_differences_zeroed: number;
    monetary_residuals_zeroed: number;
    normalized_ratio_percent_values: number;
    already_scaled_percent_values: number;
    empty_columns_removed: number;
    empty_parent_columns_removed: number;
    null_columns_declared: number;
    semantic_duplicate_columns_detected: number;
    empty_temporal_rows_detected: number;
    empty_temporal_rows_omitted: number;
    temporal_rows_rendered: number;
    indicator_history_rows_sampled_out: number;
}

export interface PromptNumberSemantics {
    readonly minimum?: number;
    readonly maximum?: number;
    readonly zeroEpsilon?: number;
    readonly monetaryResidualCurrency?: string;
}

export function createFormatDiagnostics(): MutableSnapshotFormatDiagnostics {
    return {
        numeric_values_compacted: 0,
        floating_point_noise_normalized: 0,
        bounded_values_snapped: 0,
        event_differences_zeroed: 0,
        monetary_residuals_zeroed: 0,
        normalized_ratio_percent_values: 0,
        already_scaled_percent_values: 0,
        empty_columns_removed: 0,
        empty_parent_columns_removed: 0,
        null_columns_declared: 0,
        semantic_duplicate_columns_detected: 0,
        empty_temporal_rows_detected: 0,
        empty_temporal_rows_omitted: 0,
        temporal_rows_rendered: 0,
        indicator_history_rows_sampled_out: 0,
    };
}

export function isRecord(value: unknown): value is JsonRecord {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
}

export function records(value: unknown): JsonRecord[] | undefined {
    return Array.isArray(value) && value.every(isRecord) ? value : undefined;
}
