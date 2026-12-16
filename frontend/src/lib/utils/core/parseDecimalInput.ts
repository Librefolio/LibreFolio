/**
 * Locale-safe decimal input normalization for text inputs.
 *
 * Canonical app/backend decimal format uses "." as the decimal separator.
 * Browsers can reinterpret <input type="number"> values by locale, so decimal
 * entry fields use type="text" and normalize here instead.
 *
 * Two separators can appear in one string and they do not mean the same thing:
 * in "1.234,56" the dot groups thousands, in "1,234.56" the comma does. Guessing
 * wrong turns a thousand into a unit, so the rule is deliberately narrow — a
 * separator counts as a thousands mark ONLY when the whole string is grouped the
 * way a formatter would group it (three digits per group). Anything else, such
 * as "1.4,1", is a typo: the FIRST separator is the decimal point and the extra
 * ones are dropped while their digits stay, so "1.4,1" reads as 1.41 — the user
 * hit the key twice, they did not mean to throw a digit away.
 */

import {ArrowHold} from './arrowHold';

/** Canonical form: optional sign, digits, at most one dot. Linear: the digits after the dot are reachable only
 *  through it (W-B66: `\d+\.?\d*` backtracked quadratically on a long text that does not match, at every keystroke). */
const CANONICAL = /^-?(?:\d+(?:\.\d*)?|\.\d+)$/;

/** The widest exponent a number pasted in scientific notation may carry: the backend's bound on a decimal (R13-SEC7-3). */
export const MAX_DECIMAL_EXPONENT = 100;

/** A text wholly in scientific notation, its decimal mark a dot or a comma: sign, integer digits, fraction digits,
 *  exponent sign, exponent digits. Linear: each digit run is closed by a literal. */
const SCIENTIFIC = /^(-?)(\d*)(?:[.,](\d*))?[eE]([+-]?)(\d+)$/;

interface ScientificParts {
    negative: boolean;
    digits: string;
    point: number;
    exponent: number;
}

function scientificParts(value: string): ScientificParts | null {
    const match = SCIENTIFIC.exec(value.trim());
    if (!match) return null;
    const [, sign, integer, fraction = '', exponentSign, exponentDigits] = match;
    if (integer === '' && fraction === '') return null;
    // A long run of exponent digits reads Infinity: out of range, never expanded.
    const magnitude = Number(exponentDigits);
    return {negative: sign === '-', digits: `${integer}${fraction}`, point: integer.length, exponent: exponentSign === '-' ? -magnitude : magnitude};
}

/**
 * The exact plain decimal of a text pasted wholly in scientific notation (W-B66): `1e-8` → `0.00000001`, `1,5E+3` →
 * `1500`, `1.00E-08` → `0.00000001`. Null when the text is not one, or when its exponent is past ±MAX_DECIMAL_EXPONENT:
 * the expansion would be as long as the exponent (`exponentNotReadable` then keeps the text).
 */
export function expandScientificNotation(value: string): string | null {
    const parts = scientificParts(value);
    if (!parts || !(Math.abs(parts.exponent) <= MAX_DECIMAL_EXPONENT)) return null;
    return writtenWhole(parts);
}

/** The text of a number in exponential notation, written whole; no limit on the exponent. */
function writtenWhole(parts: ScientificParts): string {
    const point = parts.point + parts.exponent;
    let integer: string;
    let fraction: string;
    if (point <= 0) {
        integer = '';
        fraction = `${'0'.repeat(-point)}${parts.digits}`;
    } else if (point >= parts.digits.length) {
        integer = `${parts.digits}${'0'.repeat(point - parts.digits.length)}`;
        fraction = '';
    } else {
        integer = parts.digits.slice(0, point);
        fraction = parts.digits.slice(point);
    }
    let start = 0;
    while (start < integer.length && integer[start] === '0') start++;
    let end = fraction.length;
    while (end > 0 && fraction[end - 1] === '0') end--;
    const whole = integer.slice(start) || '0';
    const unsigned = end > 0 ? `${whole}.${fraction.slice(0, end)}` : whole;
    return parts.negative && unsigned !== '0' ? `-${unsigned}` : unsigned;
}

/**
 * A number the app holds, as text out of exponential notation: `1e-7` → `0.0000001`. Unlike a pasted text, its
 * exponent is already bounded by the number type, so none is refused.
 */
export function plainNumberText(value: number): string {
    const raw = String(value);
    const parts = scientificParts(raw);
    return parts ? writtenWhole(parts) : raw;
}

/** An exponent marker: a digit, an optional decimal mark, `e` or `E`, an optional sign, a digit. Unanchored and linear. */
const EXPONENT_MARKER = /\d[.,]?[eE][+-]?\d/;

/**
 * Whether a text holds an exponent the field cannot read exactly: past ±MAX_DECIMAL_EXPONENT (`3E+150`), or not wholly a
 * number (`1e5x`, `1e-200x`, `1.234,5e2`). Such a text is kept as typed and refused with its message, never stripped of
 * its `e` into another number (W-B66). A text without a marker — a typed lone `e`, `EUR 12,34` — filters as before.
 */
export function exponentNotReadable(value: string): boolean {
    return EXPONENT_MARKER.test(value) && expandScientificNotation(value) === null;
}

/**
 * Removes characters that can never belong to a decimal draft.
 *
 * This is intentionally weaker than normalization: grouping separators and
 * half-typed values remain visible while letters and misplaced signs never
 * enter the edit buffer.
 *
 * A text wholly in scientific notation — only a paste brings one: a typed `e` never enters — is read exactly
 * (`expandScientificNotation`) instead of losing its `e`, which turned `1e-8` into `18` (W-B66). A text with an exponent
 * it cannot read (`exponentNotReadable`) stays as typed, for the field to refuse it with its message.
 */
export function filterDecimalInput(value: string, allowNegative = false): string {
    const expanded = expandScientificNotation(value);
    if (expanded !== null) return allowNegative || !expanded.startsWith('-') ? expanded : expanded.slice(1);
    if (exponentNotReadable(value)) return value.trim();
    const hasLeadingMinus = allowNegative && value.trimStart().startsWith('-');
    const body = value.replace(/[^\d.,-]/g, '').replace(/-/g, '');
    return `${hasLeadingMinus ? '-' : ''}${body}`;
}

/** e.g. `1.234.567,89` — `group` marks thousands, `decimal` marks the fraction. */
function groupedPattern(group: '.' | ',', decimal: '.' | ','): RegExp {
    return new RegExp(`^-?\\d{1,3}(?:\\${group}\\d{3})+(?:\\${decimal}\\d+)?$`);
}

/**
 * Promotes the first separator to the decimal point and deletes the others,
 * keeping every digit: "1.4,1" is 1.41, not 1.4. A stray separator is a slip of
 * the finger, and dropping the digits behind it would silently change the number.
 */
function firstSeparatorWins(body: string): string {
    const first = body.search(/[.,]/);
    if (first < 0) return body;
    const head = body.slice(0, first);
    const tail = body.slice(first + 1).replace(/[.,]/g, '');
    return `${head}.${tail}`;
}

/**
 * Normalizes a partially- or fully-typed number into the canonical form.
 *
 * Returns the input untouched when it cannot be read as a number at all, so a
 * value still being typed is never destroyed by the field it is typed into.
 *
 * A text wholly in scientific notation is read exactly (`expandScientificNotation`); one with an exponent it cannot read
 * (`exponentNotReadable`) is returned untouched: stripping its `e` turned `1e-8` into `18` in every field that reads
 * through here (W-B66).
 */
export function normalizeDecimalInput(value: string): string {
    const trimmed = value.trim();
    if (trimmed === '') return '';
    const expanded = expandScientificNotation(trimmed);
    if (expanded !== null) return expanded;
    if (exponentNotReadable(trimmed)) return trimmed;

    const sign = trimmed.startsWith('-') ? '-' : '';
    const body = trimmed.slice(sign.length).replace(/[^\d.,]/g, '');
    if (body === '') return trimmed;

    const dots = (body.match(/\./g) ?? []).length;
    const commas = (body.match(/,/g) ?? []).length;

    let candidate: string;
    if (dots > 0 && commas > 0) {
        if (groupedPattern('.', ',').test(sign + body)) candidate = sign + body.replace(/\./g, '').replace(',', '.');
        else if (groupedPattern(',', '.').test(sign + body)) candidate = sign + body.replace(/,/g, '');
        else candidate = sign + firstSeparatorWins(body);
    } else if (dots > 1 || commas > 1) {
        const group = dots > 1 ? '.' : ',';
        const decimal = group === '.' ? ',' : '.';
        if (groupedPattern(group, decimal).test(sign + body)) candidate = sign + body.split(group).join('');
        else candidate = sign + firstSeparatorWins(body);
    } else {
        candidate = sign + body.replace(',', '.');
    }

    return CANONICAL.test(candidate) ? candidate : trimmed;
}

/** The digits of a decimal as the backend counts them (W-B64). */
export interface DecimalDigitCounts {
    /** Digits before the point, leading zeros not counted: `0.5` → 0, `007` → 1, `1000` → 4. */
    integerDigits: number;
    /** Digits after the point, trailing zeros not counted: `0.10000000000` → 1, `5.0` → 0. */
    fractionDigits: number;
    /** The same number without those zeros, its sign kept unless it is zero: `-0012.5000` → `-12.5`, `-0.0` → `0`. */
    stripped: string;
    /** From the first non-zero digit to the last, as a REAL keeps them (B-48): `999999999999999.5` → 16, `0.00123` → 3,
     *  `1000` → 1, `100.001` → 6; a zero has 1, as in the backend. */
    significantDigits: number;
}

/** The significant digits a transaction quantity or amount keeps: the backend's `REAL_SIGNIFICANT_DIGITS`
 *  (`backend/app/db/real_decimal.py`), past which it refuses the value with `significantDigitsExceeded` (B-48). */
export const REAL_SIGNIFICANT_DIGITS = 15;

/** «No cap on the decimal places» for a field's `maxFractionDigits` (DF-8, 15/12/2026): a quantity, an amount, a price
 *  or an event value keeps every decimal place within its 15 significant digits, so only those are limited. */
export const NO_DECIMAL_CAP = Number.POSITIVE_INFINITY;

/**
 * The digits of a canonical decimal (the form `normalizeDecimalInput` returns) as the backend counts them
 * (`backend/app/db/precision.py`, `_digit_counts`): leading integer zeros and trailing fraction zeros are no digits of the
 * value, so `0.10000000000` keeps one decimal and `5.0` none (W-B64). Null for any other text. Linear: two loops, never
 * `/0+$/`, which is quadratic on a long run of zeros that does not end the text (W-B66).
 */
export function decimalDigitCounts(value: string): DecimalDigitCounts | null {
    if (!CANONICAL.test(value)) return null;
    const negative = value.startsWith('-');
    const unsigned = negative ? value.slice(1) : value;
    const dot = unsigned.indexOf('.');
    const integer = dot < 0 ? unsigned : unsigned.slice(0, dot);
    const fraction = dot < 0 ? '' : unsigned.slice(dot + 1);
    let start = 0;
    while (start < integer.length && integer[start] === '0') start++;
    let end = fraction.length;
    while (end > 0 && fraction[end - 1] === '0') end--;
    const integerDigits = integer.length - start;
    const magnitude = `${integerDigits > 0 ? integer.slice(start) : '0'}${end > 0 ? `.${fraction.slice(0, end)}` : ''}`;
    const zero = integerDigits === 0 && end === 0;
    // B-48: the integer's own trailing zeros count only before kept decimals, a fraction's leading zeros only after an
    // integer digit. Two more linear loops (W-B66).
    let significantDigits = 1;
    if (!zero && integerDigits > 0) {
        let integerEnd = integer.length;
        if (end === 0) while (integerEnd > start && integer[integerEnd - 1] === '0') integerEnd--;
        significantDigits = integerEnd - start + end;
    } else if (!zero) {
        let fractionStart = 0;
        while (fractionStart < end && fraction[fractionStart] === '0') fractionStart++;
        significantDigits = end - fractionStart;
    }
    return {integerDigits, fractionDigits: end, stripped: negative && !zero ? `-${magnitude}` : magnitude, significantDigits};
}

// ─── 15 significant digits, half-even (DF-8) ─────────────────────────────────────────────────────────────────────────

/** `numerator / denominator` rounded half-even to an integer; both positive. */
function divideHalfEven(numerator: bigint, denominator: bigint): bigint {
    const quotient = numerator / denominator;
    const twiceRemainder = (numerator % denominator) * 2n;
    if (twiceRemainder > denominator || (twiceRemainder === denominator && quotient % 2n === 1n)) return quotient + 1n;
    return quotient;
}

/** An integer `coefficient × 10^-scale` as plain text: no exponent, no trailing zeros in the fraction, `0` for zero. */
function plainDecimal(coefficient: bigint, scale: number): string {
    if (coefficient === 0n) return '0';
    const digits = coefficient.toString().padStart(scale + 1, '0');
    const integer = digits.slice(0, digits.length - scale);
    const fraction = digits.slice(digits.length - scale).replace(/0+$/, '');
    return fraction === '' ? integer : `${integer}.${fraction}`;
}

/**
 * `numerator / denominator` (both positive) as plain decimal text: exact when it has at most 15 significant digits, else
 * rounded half-even at its 15th (DF-8, the developer's decision of 15/12/2026; the backend's `round_to_significant`).
 * `1 / 3` is `0.333333333333333`, `1 / 8` stays `0.125`, and a carry ends on a round value (`9.9999999999999999` → `10`).
 * The one home of that rounding in the frontend: a computed value (the form's amount from a unit price), an inverted
 * rate and a pasted value past 15 digits all go through it.
 */
export function ratioToSignificantDigits(numerator: bigint, denominator: bigint): string {
    if (numerator === 0n) return '0';
    // The quotient lies in [10^(power-1), 10^(power+1)) for the difference of the digit counts: one comparison picks it.
    let power = numerator.toString().length - denominator.toString().length;
    const atLeast = power >= 0 ? numerator >= denominator * 10n ** BigInt(power) : numerator * 10n ** BigInt(-power) >= denominator;
    if (!atLeast) power -= 1;
    const scale = REAL_SIGNIFICANT_DIGITS - 1 - power;
    if (scale >= 0) return plainDecimal(divideHalfEven(numerator * 10n ** BigInt(scale), denominator), scale);
    return plainDecimal(divideHalfEven(numerator, denominator * 10n ** BigInt(-scale)) * 10n ** BigInt(-scale), 0);
}

/** A canonical decimal (`decimalDigitCounts` reads it) as a sign and `coefficient × 10^-scale`, or null. */
function scaledDecimal(value: string): {negative: boolean; coefficient: bigint; scale: number} | null {
    const counts = decimalDigitCounts(value);
    if (counts === null) return null;
    const negative = counts.stripped.startsWith('-');
    const [integer, fraction = ''] = (negative ? counts.stripped.slice(1) : counts.stripped).split('.');
    return {negative, coefficient: BigInt(`${integer}${fraction}`), scale: fraction.length};
}

/**
 * A canonical decimal rounded half-even at its 15th significant digit (DF-8, the backend's `round_to_significant`):
 * `{value, rounded}`. A value of 15 significant digits or fewer comes back as it is, `rounded` false
 * (`0.02600996`); one of more is rounded (`1.000000000000000001` → `1`, `rounded` true). Null for any other text. For
 * a value read from a file, never for one the user types (D2: that one is refused, not rounded).
 */
export function roundToSignificantDigits(value: string): {value: string; rounded: boolean} | null {
    const counts = decimalDigitCounts(value);
    if (counts === null) return null;
    if (counts.significantDigits <= REAL_SIGNIFICANT_DIGITS) return {value, rounded: false};
    const scaled = scaledDecimal(value)!;
    const magnitude = ratioToSignificantDigits(scaled.coefficient, 10n ** BigInt(scaled.scale));
    return {value: scaled.negative ? `-${magnitude}` : magnitude, rounded: true};
}

/** How a cut value rounds a tie, by Intl's names: `halfEven` (to the even digit, the backend's rounding of a stored value)
 *  or `halfExpand` (away from zero, what `toLocaleString` and every amount the app shows do). */
export type DecimalRounding = 'halfEven' | 'halfExpand';

/**
 * A canonical decimal rounded to `places` decimals, on its text, padded to exactly `places`, never through a float. A tie
 * goes as `rounding` says: `12.345`, 2 → `12.34` half-even, `12.35` half-expand; `0.995`, 2 → `1.00` either way. Null for
 * any other text or a bad count of places.
 */
export function roundToDecimalPlaces(value: string, places: number, rounding: DecimalRounding): string | null {
    const scaled = scaledDecimal(value);
    if (scaled === null || !Number.isInteger(places) || places < 0) return null;
    let coefficient = scaled.coefficient;
    if (scaled.scale <= places) {
        coefficient *= 10n ** BigInt(places - scaled.scale);
    } else {
        const divisor = 10n ** BigInt(scaled.scale - places);
        coefficient = rounding === 'halfEven' ? divideHalfEven(coefficient, divisor) : (coefficient * 2n + divisor) / (divisor * 2n);
    }
    const digits = coefficient.toString().padStart(places + 1, '0');
    const text = places === 0 ? digits : `${digits.slice(0, digits.length - places)}.${digits.slice(digits.length - places)}`;
    return scaled.negative && coefficient !== 0n ? `-${text}` : text;
}

/** `1 / value` of a canonical decimal above 0, at 15 significant digits half-even (an FX rate read the other way round),
 *  or null for zero, a negative value or any other text. */
export function inverseToSignificantDigits(value: string): string | null {
    const scaled = scaledDecimal(value);
    if (scaled === null || scaled.negative || scaled.coefficient === 0n) return null;
    return ratioToSignificantDigits(10n ** BigInt(scaled.scale), scaled.coefficient);
}

/** Whether `value`, as typed (locale separators accepted), has more than `max` significant digits; false for a blank or
 *  a text that is no decimal: other checks own those (B-48). */
export function exceedsSignificantDigits(value: string | null | undefined, max: number): boolean {
    const counts = decimalDigitCounts(normalizeDecimalInput(value ?? ''));
    return counts !== null && counts.significantDigits > max;
}

/** Number of digits after the decimal point in a canonical string. */
function decimalPlaces(value: string): number {
    const dot = value.indexOf('.');
    return dot < 0 ? 0 : value.length - dot - 1;
}

/**
 * Adds `delta * step` to a typed decimal, in integer arithmetic.
 *
 * Text inputs lost the arrow keys that `<input type="number">` gave for free, and
 * float addition would hand back 5.800000000000001 for 5.9 - 0.1, so the value is
 * scaled to an integer, stepped, and scaled back at the precision the user is
 * already working at.
 */
export function stepDecimalValue(value: string, delta: number, step = 1): string {
    const normalized = normalizeDecimalInput(value);
    const base = Number.isFinite(Number(normalized)) ? normalized : '0';
    // DF-8: the value is read on its text, never through a float — `0.0000000001234567` stepped by 1 keeps its 16
    // decimals, which `Math.round(Number(base) * 10^16)` (past 2^53) did not. The step is a float the caller gives
    // (±1 × 10^k, or 0.5): its shortest text is the step itself.
    const moveText = String(Math.abs(delta * step));
    const move = /[eE]/.test(moveText) ? (expandScientificNotation(moveText) ?? '0') : moveText;
    const places = Math.max(decimalPlaces(base), decimalPlaces(move));
    const current = exactScaledInteger(base, places) ?? 0n;
    const magnitude = exactScaledInteger(move, places) ?? 0n;
    return formatScaledInteger(delta * step < 0 ? current - magnitude : current + magnitude, places);
}

function exactScaledInteger(value: string, places: number): bigint | null {
    const normalized = normalizeDecimalInput(value);
    if (!/^-?(?:\d+(?:\.\d*)?|\.\d+)$/.test(normalized)) return null;
    const negative = normalized.startsWith('-');
    const unsigned = negative ? normalized.slice(1) : normalized;
    const [integerRaw = '', fraction = ''] = unsigned.split('.');
    const digits = `${integerRaw || '0'}${fraction.padEnd(places, '0')}`.replace(/^0+(?=\d)/, '');
    const scaled = BigInt(digits || '0');
    return negative ? -scaled : scaled;
}

function formatScaledInteger(value: bigint, places: number): string {
    const negative = value < 0n;
    const digits = (negative ? -value : value).toString().padStart(places + 1, '0');
    const integer = places === 0 ? digits : digits.slice(0, -places);
    const fraction = places === 0 ? '' : digits.slice(-places);
    const rendered = places === 0 ? integer : `${integer}.${fraction}`;
    return negative && value !== 0n ? `-${rendered}` : rendered;
}

/** Exact fixed-step arithmetic for high-precision decimal text fields. */
export function stepExactDecimalValue(value: string, delta: -1 | 1, step = '1'): string {
    const normalizedValue = normalizeDecimalInput(value);
    const normalizedStep = normalizeDecimalInput(step);
    const places = Math.max(decimalPlaces(normalizedValue), decimalPlaces(normalizedStep));
    const current = exactScaledInteger(normalizedValue, places) ?? 0n;
    const magnitude = exactScaledInteger(normalizedStep, places);
    if (magnitude === null || magnitude <= 0n) return value;
    return formatScaledInteger(current + BigInt(delta) * magnitude, places);
}

export function exactDecimalArrowStep(event: KeyboardEvent, value: string, step = '1'): string | null {
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return null;
    if (event.ctrlKey || event.metaKey || event.altKey) return null;
    event.preventDefault();
    return stepExactDecimalValue(value, event.key === 'ArrowUp' ? 1 : -1, step);
}

/**
 * Hold-to-accelerate state. Only one input can hold a key at a time, so a single
 * module-level tracker is enough and every call site keeps its plain signature.
 */
const hold = new ArrowHold();

/** Forgets the current hold, so the next press starts again at the base step. */
export function resetDecimalArrowHold(): void {
    hold.reset();
}

/**
 * Step to apply for this repeat of a held arrow key.
 *
 * The step grows — but only once it can do so without skipping past what the user was
 * aiming at. After a fixed number of repeats the step waits for
 * the value to reach the next round multiple of ten times itself, and escalates
 * exactly there: 1 → 10 at a ten, 10 → 100 at a hundred, and so on in both
 * directions. A value that would jump over the boundary lands on it instead
 * (`snapTo`), so the run stays on a round grid all the way up.
 */
function heldStep(event: KeyboardEvent, current: number, direction: number, step: number): {magnitude: number; snapTo: number | null} {
    if (hold.begin(event, direction)) {
        hold.level = step;
        return {magnitude: step, snapTo: null};
    }
    // The caller's own step is the floor: a field that moves by 0.5 must never be
    // dragged down to a magnitude left over from a field that moved by 1.
    if (hold.level < step) hold.level = step;
    if (!hold.ready) return {magnitude: hold.level, snapTo: null};

    const decade = hold.level * 10;
    const ratio = current / decade;
    if (Math.abs(ratio - Math.round(ratio)) < 1e-9) {
        hold.escalated();
        hold.level = decade;
        return {magnitude: decade, snapTo: null};
    }

    const next = current + direction * hold.level;
    if (Math.floor(next / decade) !== Math.floor(ratio)) {
        hold.escalated();
        hold.level = decade;
        return {magnitude: decade, snapTo: (direction > 0 ? Math.ceil(ratio) : Math.floor(ratio)) * decade};
    }
    return {magnitude: hold.level, snapTo: null};
}

/**
 * Arrow-key stepping for a decimal text input. Returns the new value, or `null`
 * when the key is not an arrow and the event should be left alone.
 *
 * Held down, the step accelerates — see {@link heldStep}. Decimals are
 * left to the keyboard: the acceleration only ever grows the step, never shrinks
 * it below the caller's own.
 */
export function decimalArrowStep(event: KeyboardEvent, value: string, step = 1): string | null {
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return null;
    if (event.ctrlKey || event.metaKey || event.altKey) return null;
    event.preventDefault();
    const direction = event.key === 'ArrowUp' ? 1 : -1;
    const parsed = Number(normalizeDecimalInput(value));
    const {magnitude, snapTo} = heldStep(event, Number.isFinite(parsed) ? parsed : 0, direction, step);
    return snapTo === null ? stepDecimalValue(value, direction, magnitude) : String(snapTo);
}
