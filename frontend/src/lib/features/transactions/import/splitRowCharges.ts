/**
 * splitRowCharges.ts — carve one imported row's amount into a trade plus its charges.
 *
 * A bank statement often gives a single amount for something that happened in several
 * pieces: a bond bought on the secondary market pays price, accrued interest and
 * commissions in one debit, and the file never separates them. The importer refuses to
 * invent the breakdown, but the user has it on their contract note — so they list the
 * charges they can name and the trade leg is whatever is left.
 *
 * That is the whole point of computing the trade leg instead of asking for it: the legs
 * add back up to the row by construction, so a split can never drift away from the
 * statement it came from. The user can only ever move money *between* legs, never in or
 * out of the import.
 *
 * @financial-math-exception The import wizard, «split the charges»: the charges summed and the trade leg left over,
 * computed at once while the user types, with no backend field to wait for (developer decision DEC-4: a calculation
 * that follows the typing stays in the frontend). It works on the exact digits of the texts, in whole numbers of their
 * scale (no float, no rounding), so a leg reaches the server as the exact text.
 *
 * @module features/transactions/import/splitRowCharges
 */

import {expandScientificNotation, normalizeDecimalInput} from '$lib/utils/core/parseDecimalInput';

/** Which way the money moved on the statement row. */
export type RowDirection = 'out' | 'in';

/** The natures a charge can have. Mapped to transaction types by the caller. */
export type ChargeKind = 'fee' | 'tax' | 'accrued';

export interface ChargeDraft {
    kind: ChargeKind;
    /** Raw user input, in any accepted decimal notation. */
    amount: string;
}

export interface ChargeLeg {
    kind: ChargeKind;
    /** Normalised magnitude, always > 0. */
    amount: string;
}

export interface RowSplit {
    /** Magnitude of the row's own amount, at its own scale. */
    total: string;
    /** The charges that parsed to a usable number. */
    charges: ChargeLeg[];
    /** Their sum, as a magnitude. */
    chargesTotal: string;
    /**
     * Magnitude of the remaining trade leg. On a purchase the charges come *out* of the
     * total (you paid less for the security than the account shows); on a sale they were
     * already withheld, so the gross proceeds are *larger* than what was credited.
     */
    main: string;
    /** At least one charge has been typed — errors stay hidden until then. */
    touched: boolean;
    valid: boolean;
    /** Why it is not valid, once touched. */
    error: null | 'nonpositive' | 'exceeds';
}

/** An exact decimal: its digits as a whole number, and how many of them lie after the point. */
interface ExactDecimal {
    units: bigint;
    scale: number;
}

const PLAIN_DECIMAL = /^([+-]?)(\d*)(?:\.(\d*))?$/;

/**
 * The exact value of a plain decimal text, or null when the text is not one. A text wholly in scientific notation is read
 * through `expandScientificNotation`. Never through a float: a double keeps 15 to 17 significant digits, so a text with
 * more, or an amount near 2^53 units, would change.
 */
function exactDecimal(text: string): ExactDecimal | null {
    const plain = expandScientificNotation(text) ?? text;
    const match = PLAIN_DECIMAL.exec(plain);
    if (!match) return null;
    const [, sign, whole = '', fraction = ''] = match;
    if (whole === '' && fraction === '') return null;
    const units = BigInt(`${whole}${fraction}` || '0');
    return {units: sign === '-' ? -units : units, scale: fraction.length};
}

function unitsAt(value: ExactDecimal, scale: number): bigint {
    return value.units * 10n ** BigInt(scale - value.scale);
}

function show(units: bigint, scale: number): string {
    const negative = units < 0n;
    const digits = (negative ? -units : units).toString().padStart(scale + 1, '0');
    const text = scale === 0 ? digits : `${digits.slice(0, -scale)}.${digits.slice(-scale)}`;
    return negative ? `-${text}` : text;
}

/**
 * Arithmetic carried out on the scale of its operands, in whole numbers of that scale, rather than in binary floating
 * point, where `50683.13 - 50018.11` yields `665.0199999999968`. Legs that do not add back up to the statement are exactly
 * what this module exists to prevent; and a leg is written to the server as the exact text, whatever its digits.
 */
function fixed(values: string[], combine: (units: bigint[]) => bigint): {value: string; scale: number} {
    const exact = values.map((v) => exactDecimal(v)!);
    const scale = Math.max(2, ...exact.map((e) => e.scale));
    return {value: show(combine(exact.map((e) => unitsAt(e, scale))), scale), scale};
}

/**
 * @param rowAmount signed amount of the source row
 * @param direction which way that amount moved — decides on which side the charges land
 * @param drafts    what the user has typed so far, one entry per charge line
 */
export function splitRowCharges(rowAmount: string | number, direction: RowDirection, drafts: ChargeDraft[]): RowSplit | null {
    const raw = String(rowAmount ?? '').trim();
    const amount = exactDecimal(raw);
    // An empty text is no amount, and a row of zero is none either.
    if (raw === '' || amount === null || amount.units === 0n) return null;

    const totalScale = Math.max(amount.scale, 2);
    const total = show(unitsAt({units: amount.units < 0n ? -amount.units : amount.units, scale: amount.scale}, totalScale), totalScale);
    const touched = drafts.some((d) => d.amount.trim() !== '');

    const charges: ChargeLeg[] = [];
    let anyBad = false;
    for (const draft of drafts) {
        if (draft.amount.trim() === '') continue;
        const normalised = normalizeDecimalInput(draft.amount);
        const value = exactDecimal(normalised);
        // A leg of zero is not a charge, and a negative one would be money the bank
        // never moved: both mean the line is not answerable yet, not that it is empty.
        if (value === null || value.units <= 0n) {
            anyBad = true;
            continue;
        }
        charges.push({kind: draft.kind, amount: normalised});
    }

    const chargesTotal = fixed(charges.map((c) => c.amount).concat(total), (units) => units.slice(0, -1).reduce((sum, u) => sum + u, 0n)).value;
    const main = fixed([total, chargesTotal], ([t, c]) => (direction === 'out' ? t - c : t + c)).value;

    // Charges bigger than a purchase would leave nothing bought — or worse, a negative
    // price. On a sale there is no such ceiling: the gross simply exceeds the net.
    const exceeds = direction === 'out' && exactDecimal(main)!.units <= 0n;
    const error = !touched ? null : anyBad ? 'nonpositive' : exceeds ? 'exceeds' : null;

    return {total, charges, chargesTotal, main, touched, valid: touched && charges.length > 0 && error === null, error};
}
