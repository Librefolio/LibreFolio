import {serializeYaml} from '../serialization';
import {renderBreadth} from './snapshot/breadth';
import {isCompactVersion} from './snapshot/componentVersions';
import {renderContinuousSeries} from './snapshot/continuousSeries';
import {isUniverseCoverage, universeCoverageForPrompt} from './snapshot/coverage';
import {type EntityDirectory, collectDirectories} from './snapshot/entityDirectory';
import {renderEvents} from './snapshot/events';
import {renderGenericPayload} from './snapshot/genericPayload';
import {isMarketContext, marketContextForPrompt} from './snapshot/marketContext';
import {METHOD_PAIRS_FORMAT_LINE, declaresMatchingMethods} from './snapshot/methodPairs';
import {type IndicatorSampling, indicatorHistoryLimit, isIndicatorHistoryDetail, renderIndicators} from './snapshot/indicators';
import {OMITTED_NULL_COLUMNS_KEY, scalar} from './snapshot/tables';
import {type JsonRecord, type MutableSnapshotFormatDiagnostics, type RenderedSnapshotDataText, type SnapshotSignalMetric, createFormatDiagnostics, isRecord, records} from './snapshot/types';

export type {RenderedSnapshotDataText, SnapshotDataTextBlock, SnapshotFormatDiagnostics, SnapshotSignalMetric, PromptNumberSemantics} from './snapshot/types';
export {formatPromptNumber} from './snapshot/numbers';
export {NULL_MEANS_NONE_COLUMNS, type NullMeansNoneColumn} from './snapshot/tables';
export {dateOrdinal} from './snapshot/cells';
export {PRICE_SERIES_GAP_MEANINGS, SERIES_GAP_MEANINGS} from './snapshot/continuousSeries';

const COMPONENT_SEPARATOR = '\n\n';

const BASE_FORMAT_PREAMBLE_LINES = [
    'SNAPSHOT DATA FORMAT',
    'technical_components=compact_pipe_tables_v2',
    'other_components=generic_pipe_tables_v2',
    'unknown_versions=yaml_fallback_v1',
    'entity_refs=resolve through ENTITY DIRECTORY',
    'user_facing_rule=never use refs or numeric IDs as names; use display names or clear shortened names',
    'numeric_display=remove trailing zeros, round fractional precision to 4 significant digits after leading zeros, and suppress only semantically identified floating-point noise; backend calculations remain full precision',
    'normalized_weights=shown directly as percentages; no user or model conversion required',
    'null=explicitly unavailable',
    `${OMITTED_NULL_COLUMNS_KEY}=a column null in every row is left out of its table and named on the ${OMITTED_NULL_COLUMNS_KEY} line right after that table`,
    'dated_scalar=value@date',
    'range=f:first;l:last;n:min;x:max;c:observation_count',
    'history_date_refs=s:row start;e:row end;+N:N calendar days after row start',
    'table delimiters use | and embedded delimiters are escaped',
] as const;
const MISSING_PRICE_POLICY = 'missing_price_policy=When a price is needed for a date without an observation, use the latest available observation on or before that date. Never use a future price.';

function formatPreamble(sections: readonly JsonRecord[]): string {
    const appliesMissingPricePolicy = sections.some((section) => {
        const componentId = String(section.component_id ?? '');
        return ['price', 'position', 'performance', 'ohlc', 'rate', 'valuation', 'fifo'].some((token) => componentId.includes(token));
    });
    // EX-B1: the lot tables give FIFO and LIFO side by side; their `=` is explained once.
    const hasMethodPairs = sections.some(declaresMatchingMethods);
    return [...BASE_FORMAT_PREAMBLE_LINES, ...(hasMethodPairs ? [METHOD_PAIRS_FORMAT_LINE] : []), ...(appliesMissingPricePolicy ? [MISSING_PRICE_POLICY] : []), ''].join('\n');
}

function componentHeader(section: JsonRecord): string {
    return `COMPONENT ${scalar(section.component_id)}`;
}

function technicalPayload(
    componentId: string,
    payload: JsonRecord,
    target: unknown,
    directory: EntityDirectory,
    samplingByInstance: ReadonlyMap<string, IndicatorSampling>,
    historyLimit: number | undefined,
    signalMetrics: SnapshotSignalMetric[],
    diagnostics: MutableSnapshotFormatDiagnostics,
): {readonly format: string; readonly content: string} | undefined {
    if (componentId.includes('technical_coverage')) {
        const publicPayload = Object.fromEntries(Object.entries(payload).filter(([, value]) => value !== null));
        // EX-S1 S3: a portfolio or broker coverage, one row per asset.
        const printed = isUniverseCoverage(componentId) ? universeCoverageForPrompt(publicPayload) : publicPayload;
        return {format: 'technical_coverage_tables_v1', content: renderGenericPayload(printed, directory, diagnostics, componentId)};
    }
    if (componentId.endsWith('.indicators') || componentId.includes('technical_indicators')) {
        const content = renderIndicators(componentId, payload, target, directory, samplingByInstance, historyLimit, signalMetrics, diagnostics);
        return content ? {format: 'signal_tables_v1', content} : undefined;
    }
    if (componentId.includes('technical_events') || componentId.endsWith('.states_events')) {
        const content = renderEvents(componentId, payload, directory, signalMetrics, diagnostics);
        return content ? {format: 'signal_event_tables_v1', content} : undefined;
    }
    if (componentId.includes('technical_breadth')) {
        const content = renderBreadth(payload, diagnostics);
        return content ? {format: 'breadth_tables_v1', content} : undefined;
    }
    if (componentId.includes('technical_prices') || componentId.endsWith('.ohlc_returns') || componentId.endsWith('.rate_ohlc') || componentId.endsWith('.returns_volatility')) {
        const content = renderContinuousSeries(payload, directory, diagnostics);
        return content ? {format: 'time_series_tables_v1', content} : undefined;
    }
    return undefined;
}

function renderComponent(section: JsonRecord, target: unknown, directory: EntityDirectory, samplingByInstance: ReadonlyMap<string, IndicatorSampling>, historyLimit: number | undefined, signalMetrics: SnapshotSignalMetric[], diagnostics: MutableSnapshotFormatDiagnostics): string {
    const componentId = scalar(section.component_id);
    const payload = isRecord(section.payload) ? section.payload : undefined;
    const compactVersion = isCompactVersion(componentId, section);
    const technical = compactVersion && payload ? technicalPayload(componentId, payload, target, directory, samplingByInstance, historyLimit, signalMetrics, diagnostics) : undefined;
    if (technical) return `${componentHeader(section)}\n${technical.content}`;
    // EX-S1 S4: the overview's event descriptions once, in a legend.
    if (compactVersion && payload) return `${componentHeader(section)}\n${renderGenericPayload(isMarketContext(componentId) ? marketContextForPrompt(payload) : payload, directory, diagnostics, componentId)}`;
    return `${componentHeader(section)}\nPAYLOAD YAML FALLBACK\n${serializeYaml({payload: section.payload})}`;
}

export function renderSnapshotDataText(sectionsValue: unknown, target: unknown, entityDirectory?: unknown, technicalSampling?: unknown): RenderedSnapshotDataText {
    const sections = records(sectionsValue);
    if (!sections) throw new TypeError('AI Export snapshot sections must be an array of objects');
    const directory = collectDirectories(sections, target, entityDirectory);
    const signalMetrics: SnapshotSignalMetric[] = [];
    const formatDiagnostics = createFormatDiagnostics();
    const samplingByInstance = new Map<string, IndicatorSampling>();
    if (isRecord(technicalSampling) && technicalSampling.detail_level !== undefined && !isIndicatorHistoryDetail(technicalSampling.detail_level)) {
        throw new TypeError('AI Export technical sampling detail level is invalid');
    }
    const historyLimit = indicatorHistoryLimit(technicalSampling);
    if (isRecord(technicalSampling)) {
        for (const policy of records(technicalSampling.indicator_policies) ?? []) {
            samplingByInstance.set(scalar(policy.signal_instance_id), {
                temporalClass: policy.temporal_class,
                bucketCount: policy.bucket_count,
            });
        }
    }
    const preamble = formatPreamble(sections);
    const wrapper = `${preamble}${directory.content}`;
    const blocks = sections.map((section, index) => ({
        id: scalar(section.component_id),
        content: `${renderComponent(section, target, directory, samplingByInstance, historyLimit, signalMetrics, formatDiagnostics)}${index < sections.length - 1 ? COMPONENT_SEPARATOR : ''}`,
    }));
    return {
        content: `${wrapper}${blocks.map((block) => block.content).join('')}`,
        blocks,
        wrapper,
        formatPreamble: preamble,
        entityDirectory: directory.content,
        signalMetrics,
        formatDiagnostics,
    };
}
