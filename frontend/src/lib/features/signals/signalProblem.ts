import type {SignalInputField} from './ChartSignal';
import type {FxIssueLike} from './fxIssue';
import type {BackendSignalResult} from './backendTypes';
import type {SignalInstanceResult, SignalInstanceStatus} from './resultMapper';
import {finiteNumber} from '$lib/utils/core/finiteNumber';

const INPUT_FIELDS: SignalInputField[] = ['open', 'high', 'low', 'close', 'volume'];

export type SignalProblemCode =
    | 'incompatible_domain'
    | 'missing_input_fields'
    | 'missing_event_types'
    | 'insufficient_input_coverage'
    | 'insufficient_event_coverage'
    | 'insufficient_history'
    | 'fx_conversion_unavailable'
    | 'undefined_metric'
    | 'partial_undefined_metric'
    | 'incomplete_warmup'
    | 'partial_input_coverage'
    | 'partial_event_coverage'
    | 'data_gap'
    | 'partial'
    | 'unavailable'
    | 'calculation_failed'
    | 'result_missing';

export interface SignalProblem {
    code: SignalProblemCode;
    status: Extract<SignalInstanceStatus, 'partial' | 'unavailable' | 'failed' | 'missing'>;
    missingPriceFields: SignalInputField[];
    missingEventTypes: string[];
    fieldCoverage: Partial<Record<SignalInputField, number>>;
    availablePoints: number | null;
    requestedPoints: number | null;
    minimumPoints: number | null;
    warmupUsedPoints: number | null;
    warmupRequiredPoints: number | null;
    missingPoints: number | null;
    maxConsecutiveMissingPoints: number | null;
    coverageRatio: number | null;
    coveragePercent: number | null;
    selectedStartDate: string | null;
    selectedEndDate: string | null;
    excludedPoints: number | null;
    /** The undefined points of a calendar return and where they are (Z5-F1): their count, their first and last day, and the period whose prices to sync again. */
    unavailablePoints: number | null;
    unavailableStart: string | null;
    unavailableEnd: string | null;
    resyncStart: string | null;
    resyncEnd: string | null;
    message: string | null;
    /** For `fx_conversion_unavailable`: the missing rate, as the endpoint says it (`fx_issues`); the sentence is worded where it is shown. */
    fxIssue?: FxIssueLike | null;
}

export type SignalProblemSeverity = 'notice' | 'warning' | 'error';

export function getSignalProblemSeverity(problem: SignalProblem): SignalProblemSeverity {
    if (problem.status === 'failed' || problem.status === 'unavailable' || problem.status === 'missing') return 'error';

    if (problem.code === 'incomplete_warmup') {
        if (problem.requestedPoints === null || problem.requestedPoints <= 0 || problem.warmupUsedPoints === null || problem.warmupRequiredPoints === null) return 'warning';
        const shortfall = Math.max(0, problem.warmupRequiredPoints - problem.warmupUsedPoints);
        return shortfall / problem.requestedPoints >= 0.05 ? 'warning' : 'notice';
    }

    const isCoverageNotice = problem.code === 'partial_input_coverage' || problem.code === 'data_gap';
    if (!isCoverageNotice || problem.coverageRatio === null) return 'warning';
    const maximumMissingRun = problem.maxConsecutiveMissingPoints ?? (problem.missingPoints !== null && problem.missingPoints <= 7 ? problem.missingPoints : null);
    if (maximumMissingRun === null) return 'warning';
    return problem.coverageRatio <= 0.95 || maximumMissingRun > 7 ? 'warning' : 'notice';
}

function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function firstRecord(value: unknown): Record<string, unknown> | null {
    if (isRecord(value)) return value;
    if (!Array.isArray(value)) return null;
    return value.find(isRecord) ?? null;
}

function recordList(value: unknown): Record<string, unknown>[] {
    if (isRecord(value)) return [value];
    return Array.isArray(value) ? value.filter(isRecord) : [];
}

function firstString(value: unknown): string | null {
    if (typeof value === 'string') return value;
    if (!Array.isArray(value)) return null;
    return value.find((item): item is string => typeof item === 'string') ?? null;
}

const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;

function isoDay(value: unknown): string | null {
    return typeof value === 'string' && ISO_DAY.test(value) ? value : null;
}

const NO_UNDEFINED_WINDOW = {unavailablePoints: null, unavailableStart: null, unavailableEnd: null, resyncStart: null, resyncEnd: null} as const;

/** What the `undefined_metric_window` warning says of the undefined points (Z5-F1): all null when it has no such details. */
function undefinedWindowOf(warnings: Record<string, unknown>[]): Pick<SignalProblem, 'unavailablePoints' | 'unavailableStart' | 'unavailableEnd' | 'resyncStart' | 'resyncEnd'> {
    const details = firstRecord(warnings.find((warning) => firstString(warning.code) === 'undefined_metric_window')?.details);
    if (!details) return {...NO_UNDEFINED_WINDOW};
    return {
        unavailablePoints: finiteNumber(details.unavailable_points),
        unavailableStart: isoDay(details.unavailable_start),
        unavailableEnd: isoDay(details.unavailable_end),
        resyncStart: isoDay(details.resync_start),
        resyncEnd: isoDay(details.resync_end),
    };
}

function stringList(value: unknown): string[] {
    return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];
}

function inputFieldList(value: unknown): SignalInputField[] {
    const values = new Set(stringList(value));
    return INPUT_FIELDS.filter((field) => values.has(field));
}

function fieldCoverage(value: unknown): Partial<Record<SignalInputField, number>> {
    if (!isRecord(value)) return {};
    return Object.fromEntries(
        INPUT_FIELDS.flatMap((field) => {
            const coverage = finiteNumber(value[field]);
            return coverage === null ? [] : [[field, coverage]];
        }),
    );
}

function recognizedProblemCode(value: unknown): SignalProblemCode | null {
    const code = firstString(value);
    switch (code) {
        case 'incompatible_domain':
        case 'missing_input_fields':
        case 'missing_event_types':
        case 'insufficient_input_coverage':
        case 'insufficient_event_coverage':
        case 'insufficient_history':
        case 'fx_conversion_unavailable':
        case 'undefined_metric':
        case 'partial_undefined_metric':
        case 'incomplete_warmup':
        case 'partial_input_coverage':
        case 'partial_event_coverage':
        case 'data_gap':
            return code;
        default:
            return null;
    }
}

type SignalProblemInput = Pick<SignalInstanceResult, 'status' | 'result' | 'error'> & {
    source?: SignalInstanceResult['source'];
};

function resolveSignalProblem(item: SignalProblemInput | undefined): SignalProblem | null {
    if (!item || item.status === 'local' || item.status === 'ok') return null;

    if (item.status === 'missing' || !item.result) {
        return {
            code: 'result_missing',
            status: 'missing',
            missingPriceFields: [],
            missingEventTypes: [],
            fieldCoverage: {},
            availablePoints: null,
            requestedPoints: null,
            minimumPoints: null,
            warmupUsedPoints: null,
            warmupRequiredPoints: null,
            missingPoints: null,
            maxConsecutiveMissingPoints: null,
            coverageRatio: null,
            coveragePercent: null,
            selectedStartDate: null,
            selectedEndDate: null,
            excludedPoints: null,
            ...NO_UNDEFINED_WINDOW,
            message: item.error,
        };
    }

    const availability = firstRecord(item.result.availability);
    const coverage = firstRecord(availability?.input_coverage);
    const warmup = firstRecord(item.result.warmup);
    const requirement = firstRecord(warmup?.requirement);
    const warnings = recordList(item.result.warnings);
    const warning = warnings[0] ?? null;
    const coverageWarning =
        warnings.find((item) => {
            const code = firstString(item.code);
            return code === 'partial_input_coverage' || code === 'data_gap';
        }) ?? null;
    const nonCoverageWarning =
        warnings.find((item) => {
            const code = firstString(item.code);
            return code !== 'partial_input_coverage' && code !== 'data_gap';
        }) ?? null;
    const coverageWarningDetails = firstRecord(coverageWarning?.details);
    const missingPointCount = finiteNumber(coverage?.missing_points);
    const rawMaximumMissingRun = finiteNumber(coverage?.max_consecutive_missing_points) ?? finiteNumber(coverageWarningDetails?.max_consecutive_missing_points);
    const maximumMissingRun = rawMaximumMissingRun === 0 && (missingPointCount ?? 0) > 0 ? null : rawMaximumMissingRun;

    if (item.status === 'failed') {
        return {
            code: 'calculation_failed',
            status: 'failed',
            missingPriceFields: [],
            missingEventTypes: [],
            fieldCoverage: {},
            availablePoints: finiteNumber(coverage?.available_points),
            requestedPoints: finiteNumber(coverage?.requested_points),
            minimumPoints: finiteNumber(requirement?.minimum_points),
            warmupUsedPoints: finiteNumber(warmup?.used_points),
            warmupRequiredPoints: finiteNumber(requirement?.total_points),
            missingPoints: missingPointCount,
            maxConsecutiveMissingPoints: maximumMissingRun,
            coverageRatio: finiteNumber(coverage?.coverage_ratio),
            coveragePercent: null,
            selectedStartDate: null,
            selectedEndDate: null,
            excludedPoints: null,
            ...NO_UNDEFINED_WINDOW,
            message: item.error,
        };
    }

    const coverageRatio = finiteNumber(coverage?.coverage_ratio);
    const fallback = item.status === 'partial' ? 'partial' : 'unavailable';
    const nonCoverageWarningCode = recognizedProblemCode(nonCoverageWarning?.code);
    const warningCode = recognizedProblemCode(warning?.code);
    const availabilityCode = recognizedProblemCode(availability?.reason_code);
    const problemCode = item.status === 'unavailable' ? (availabilityCode ?? nonCoverageWarningCode ?? warningCode ?? fallback) : (nonCoverageWarningCode ?? availabilityCode ?? warningCode ?? fallback);

    return {
        code: problemCode,
        status: item.status,
        missingPriceFields: inputFieldList(availability?.missing_price_fields),
        missingEventTypes: stringList(availability?.missing_event_types),
        fieldCoverage: fieldCoverage(coverage?.field_coverage),
        availablePoints: finiteNumber(coverage?.available_points),
        requestedPoints: finiteNumber(coverage?.requested_points),
        minimumPoints: finiteNumber(requirement?.minimum_points) ?? finiteNumber(availability?.required_points),
        warmupUsedPoints: finiteNumber(warmup?.used_points),
        warmupRequiredPoints: finiteNumber(requirement?.total_points) ?? finiteNumber(availability?.required_points),
        missingPoints: missingPointCount,
        maxConsecutiveMissingPoints: maximumMissingRun,
        coverageRatio,
        coveragePercent: coverageRatio === null ? null : Math.floor(coverageRatio * 1000) / 10,
        selectedStartDate: firstString(coverageWarningDetails?.selected_start_date),
        selectedEndDate: firstString(coverageWarningDetails?.selected_end_date),
        excludedPoints: finiteNumber(coverageWarningDetails?.excluded_points),
        ...undefinedWindowOf(warnings),
        message: firstString(nonCoverageWarning?.message) ?? firstString(coverageWarning?.message) ?? firstString(warning?.message) ?? item.error,
    };
}

export function getSignalProblem(item: SignalInstanceResult | undefined): SignalProblem | null {
    return resolveSignalProblem(item);
}

/**
 * The first day the backend found input data for a signal (`availability.input_coverage.first_available_date`; the
 * latest one when the signal reads several inputs), or null when it does not say. A drawn series that starts after the
 * range's first day is a real gap only when this day starts after it too: a range opened on a Saturday has no
 * observed price before Monday, and an indicator draws from the first observed day.
 */
export function getSignalInputFirstDate(item: SignalInstanceResult | undefined): string | null {
    const availability = firstRecord(item?.result?.availability);
    const raw = firstRecord(availability?.input_coverage)?.first_available_date;
    const dates = (Array.isArray(raw) ? raw : [raw]).filter((date): date is string => typeof date === 'string' && date !== '');
    return dates.length > 0 ? dates.sort()[dates.length - 1] : null;
}

export function getBackendSignalProblem(result: BackendSignalResult): SignalProblem | null {
    const resultError = Array.isArray(result.error) ? result.error.find((error) => error !== null)?.message : result.error?.message;
    return resolveSignalProblem({
        source: 'backend',
        status: result.status,
        result,
        error: resultError ?? null,
    });
}
