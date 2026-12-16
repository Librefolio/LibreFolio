/**
 * Type guards for a value read from outside the type system: an API body, stored JSON, a refusal.
 * A finite number or null is `finiteNumber` (`./finiteNumber`), on the check below.
 */

/** A number that is finite: not `NaN`, not infinite, not a text. */
export function isFiniteNumber(value: unknown): value is number {
    return typeof value === 'number' && Number.isFinite(value);
}

/** A plain object with keys: not null, not an array. */
export function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** The value as a record, or null for anything else. */
export function asRecord(value: unknown): Record<string, unknown> | null {
    return isRecord(value) ? value : null;
}

/** The value as a record, or an empty one for anything else: for a reader that only looks up keys. */
export function recordOrEmpty(value: unknown): Record<string, unknown> {
    return isRecord(value) ? value : {};
}
