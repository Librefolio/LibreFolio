// How a number is written in the prompt: compacting, noise snapping and percentages.
import {type MutableSnapshotFormatDiagnostics, type PromptNumberSemantics, isRecord} from './types';

export const BOUNDED_DISPLAY_EPSILON = 1e-10;
export const EVENT_DIFFERENCE_EPSILON = 1e-10;

export function plainDecimal(value: number): string {
    const raw = String(value);
    if (!/[eE]/.test(raw)) return raw;
    const [coefficient, exponentText] = raw.toLowerCase().split('e');
    const exponent = Number(exponentText);
    const negative = coefficient.startsWith('-');
    const unsigned = negative ? coefficient.slice(1) : coefficient;
    const [integer, fraction = ''] = unsigned.split('.');
    const digits = `${integer}${fraction}`;
    const decimalIndex = integer.length + exponent;
    const expanded = decimalIndex <= 0 ? `0.${'0'.repeat(-decimalIndex)}${digits}` : decimalIndex >= digits.length ? `${digits}${'0'.repeat(decimalIndex - digits.length)}` : `${digits.slice(0, decimalIndex)}.${digits.slice(decimalIndex)}`;
    return negative ? `-${expanded}` : expanded;
}

export function roundedFraction(integer: string, fraction: string, significantDigits: number): {readonly integer: string; readonly fraction: string} {
    const firstNonZero = fraction.search(/[1-9]/);
    if (firstNonZero < 0) return {integer, fraction: ''};
    const keepLength = firstNonZero + significantDigits;
    if (fraction.length <= keepLength) return {integer, fraction: fraction.replace(/0+$/, '')};
    const kept = fraction.slice(0, keepLength);
    const shouldRound = Number(fraction[keepLength]) >= 5;
    if (!shouldRound) return {integer, fraction: kept.replace(/0+$/, '')};
    const combined = BigInt(`${integer}${kept}` || '0') + 1n;
    const padded = combined.toString().padStart(integer.length + keepLength, '0');
    const integerLength = padded.length - keepLength;
    return {
        integer: padded.slice(0, integerLength) || '0',
        fraction: padded.slice(integerLength).replace(/0+$/, ''),
    };
}

export function currencyMinorUnit(currencyCode: string): number {
    try {
        return 10 ** -(new Intl.NumberFormat('en', {style: 'currency', currency: currencyCode}).resolvedOptions().maximumFractionDigits ?? 2);
    } catch {
        return 0.01;
    }
}

export function formatPromptNumberWithDiagnostics(value: number | string, semantics: PromptNumberSemantics = {}, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    const raw = typeof value === 'number' ? plainDecimal(value) : value;
    if (!/^-?\d+(?:\.\d+)?$/.test(raw)) return raw;
    const parsed = Number(raw);
    let normalizedRaw = raw;
    let noiseKind: 'bounded' | 'difference' | 'monetary' | undefined;
    if (Number.isFinite(parsed)) {
        const bounds = [
            ['minimum', semantics.minimum],
            ['maximum', semantics.maximum],
        ] as const;
        for (const [, bound] of bounds) {
            if (bound === undefined) continue;
            const epsilon = BOUNDED_DISPLAY_EPSILON * Math.max(1, Math.abs(bound));
            if (parsed !== bound && Math.abs(parsed - bound) <= epsilon) {
                normalizedRaw = plainDecimal(bound);
                noiseKind = 'bounded';
                break;
            }
        }
        if (!noiseKind && parsed !== 0 && semantics.zeroEpsilon !== undefined && Math.abs(parsed) <= semantics.zeroEpsilon) {
            normalizedRaw = '0';
            noiseKind = 'difference';
        }
        if (!noiseKind && parsed !== 0 && semantics.monetaryResidualCurrency && Math.abs(parsed) < currencyMinorUnit(semantics.monetaryResidualCurrency)) {
            normalizedRaw = '0';
            noiseKind = 'monetary';
        }
    }
    const negative = normalizedRaw.startsWith('-');
    const unsigned = negative ? normalizedRaw.slice(1) : normalizedRaw;
    const [integerRaw, fraction = ''] = unsigned.split('.');
    const integer = integerRaw.replace(/^0+(?=\d)/, '') || '0';
    const rounded = roundedFraction(integer, fraction, 4);
    const sign = negative && (rounded.integer !== '0' || rounded.fraction !== '') ? '-' : '';
    const formatted = `${sign}${rounded.integer}${rounded.fraction ? `.${rounded.fraction}` : ''}`;
    if (diagnostics && formatted !== raw) diagnostics.numeric_values_compacted += 1;
    if (diagnostics && noiseKind) {
        diagnostics.floating_point_noise_normalized += 1;
        if (noiseKind === 'bounded') diagnostics.bounded_values_snapped += 1;
        if (noiseKind === 'difference') diagnostics.event_differences_zeroed += 1;
        if (noiseKind === 'monetary') diagnostics.monetary_residuals_zeroed += 1;
    }
    return formatted;
}

export function formatPromptNumber(value: number | string, semantics: PromptNumberSemantics = {}): string {
    return formatPromptNumberWithDiagnostics(value, semantics);
}

export function formattedStructuredValue(value: unknown): unknown {
    if (typeof value === 'number' && Number.isFinite(value)) return formatPromptNumber(value);
    if (Array.isArray(value)) return value.map(formattedStructuredValue);
    if (isRecord(value)) return Object.fromEntries(Object.entries(value).map(([key, nested]) => [key, formattedStructuredValue(nested)]));
    return value;
}

export function decimalTimesOneHundred(value: number | string): string {
    const raw = typeof value === 'number' ? plainDecimal(value) : value;
    if (!/^-?\d+(?:\.\d+)?$/.test(raw)) return raw;
    const negative = raw.startsWith('-');
    const unsigned = negative ? raw.slice(1) : raw;
    const [integer, fraction = ''] = unsigned.split('.');
    const digits = `${integer}${fraction}`;
    const decimalIndex = integer.length + 2;
    const expanded = decimalIndex >= digits.length ? `${digits}${'0'.repeat(decimalIndex - digits.length)}` : decimalIndex <= 0 ? `0.${'0'.repeat(-decimalIndex)}${digits}` : `${digits.slice(0, decimalIndex)}.${digits.slice(decimalIndex)}`;
    return `${negative ? '-' : ''}${expanded}`;
}
