/**
 * eventValue.ts — the value proposed for the event «Crea evento» makes from an income (PF-E1, PF-D49, PF-D50).
 *
 * The value of an asset event is **per unit, on the price axis**: a dividend of 0.25 per share, a coupon of 0.625 per 100 of
 * nominal. A transaction holds the whole income instead. So the value to propose is the income spread over what was held,
 * put back on the price axis:
 *
 *     value = income ÷ held quantity × quote base
 *
 * Example (invented): 2 000 of nominal, quote for 100, coupon cashed 12.50 → 12.50 ÷ 2 000 × 100 = 0.625. A share: 5.00 on
 * 20 shares, base 1 → 0.25. It is the inverse of the lots' «yours = per 100 × nominal ÷ 100» (PF-C1).
 *
 * The backend sends the two numbers (`POST /transactions/event-value-basis`, and the rows of the event reconciliation): the
 * quantity held at the broker at the START of the day (PF-D50) and the asset's quote base. The division is done here so
 * that the field fills at once, as the window opens: the one interactive exception of the transaction events, declared and
 * approved by the developer on 15/12/2026. Exact, on the decimal text; never a `number`; rounded half-even once, at six
 * decimals, the ones a per-unit value is proposed with.
 *
 * Only for a dividend or an interest, an income in the asset's own currency, a quantity held above zero: otherwise the
 * proposal is empty (a field the user fills in) and never a guess. A proposal, not a value: the user sees it and corrects it.
 *
 * @financial-math-exception PF-E1 (decision of the developer, 15/12/2026), the «Crea evento» window of the transaction form and of the event reconciliation: the value proposed for a new dividend or interest event, income ÷ held quantity × quote base on the decimal text, so that the field fills as the window opens
 */
import {decimalDigitCounts, divideHalfEven, plainDecimal} from '$lib/utils/core/parseDecimalInput';

/** The decimals a proposed per-unit value keeps (PF-D49). */
export const PROPOSED_VALUE_DECIMALS = 6;

/** The transaction types whose income becomes a per-unit event value: a dividend and an interest (PF-D49). */
const INCOME_TYPES: readonly string[] = ['DIVIDEND', 'INTEREST'];

export interface EventValueInput {
    /** The transaction's type: only `DIVIDEND` and `INTEREST` propose anything. */
    type: string | null | undefined;
    /** The income, as the transaction holds it (a sign is ignored), and its currency. */
    income: string | null | undefined;
    incomeCurrency: string | null | undefined;
    /** The asset's currency: the income must be in it. */
    assetCurrency: string | null | undefined;
    /** The quantity held at the broker at the start of the day, and the asset's quote base: from the backend. */
    heldQuantity: string | null | undefined;
    quoteBaseQuantity: number | null | undefined;
}

/** A positive canonical decimal text as `coefficient × 10^-scale`, or null (blank, zero, negative, not a decimal). */
function positive(text: string | null | undefined): {coefficient: bigint; scale: number} | null {
    if (typeof text !== 'string') return null;
    const counts = decimalDigitCounts(text.trim());
    if (counts === null || counts.stripped === '0' || counts.stripped.startsWith('-')) return null;
    const [integer, fraction = ''] = counts.stripped.split('.');
    return {coefficient: BigInt(`${integer}${fraction}`), scale: fraction.length};
}

/** The income without its sign (an income is received, a cash delta that may carry a plus or a minus), as text. */
function magnitude(text: string | null | undefined): string | null {
    if (typeof text !== 'string') return null;
    const trimmed = text.trim();
    return trimmed.startsWith('-') || trimmed.startsWith('+') ? trimmed.slice(1) : trimmed;
}

/**
 * The value to propose for the event made from an income, as plain decimal text (`0.625`), or `''` when there is nothing to
 * propose: another type, no income, an income in another currency than the asset's, a quantity missing, zero or negative, a
 * base missing, or a value that rounds to zero at six decimals.
 */
export function proposedEventValue(input: EventValueInput): string {
    if (!input.type || !INCOME_TYPES.includes(input.type)) return '';
    if (!input.incomeCurrency || !input.assetCurrency || input.incomeCurrency !== input.assetCurrency) return '';
    const income = positive(magnitude(input.income));
    const held = positive(input.heldQuantity);
    const base = input.quoteBaseQuantity;
    if (income === null || held === null || typeof base !== 'number' || !Number.isInteger(base) || base < 1) return '';
    // income / held × base, at six decimals: (income.c × 10^held.s × base × 10^6) / (held.c × 10^income.s), rounded once.
    const numerator = income.coefficient * 10n ** BigInt(held.scale) * BigInt(base) * 10n ** BigInt(PROPOSED_VALUE_DECIMALS);
    const denominator = held.coefficient * 10n ** BigInt(income.scale);
    const rounded = divideHalfEven(numerator, denominator);
    return rounded === 0n ? '' : plainDecimal(rounded, PROPOSED_VALUE_DECIMALS);
}

/** What the Bulk holds in draft: `creates` and `updates` are payloads (an update is a diff), `deletes` are ids of saved rows. */
export interface BulkContext {
    creates: ReadonlyArray<Record<string, unknown>>;
    updates: ReadonlyArray<Record<string, unknown>>;
    deletes: ReadonlyArray<number>;
}

/** A saved row as the transactions store holds it: enough to place it. */
export interface SavedPosition {
    broker_id?: number | null;
    asset_id?: number | null;
    quantity?: string | number | null;
}

/** Whether a value is a quantity other than zero (a blank, zero or missing one is not). */
function hasQuantity(value: unknown): boolean {
    if (value === null || value === undefined || value === '') return false;
    const counts = decimalDigitCounts(String(value).trim());
    return counts === null ? true : counts.stripped !== '0';
}

/**
 * Whether a draft of the Bulk — a new row, a changed one or one to delete — may change the quantity held at the broker in
 * the asset (PF-E1, «il modulo dentro la Bulk»). The backend's quantity knows only the saved rows: with one such draft the
 * quantity the proposal divides by would be wrong, so the proposal stays empty. A check, not a calculation. A row that cannot
 * be placed (a saved row the store no longer has) counts as touching: an empty field is never wrong.
 */
export function bulkTouchesPosition(context: BulkContext | null | undefined, brokerId: number, assetId: number, saved: (id: number) => SavedPosition | undefined): boolean {
    if (!context) return false;
    const samePlace = (broker: unknown, asset: unknown) => broker === brokerId && asset === assetId;
    if (context.creates.some((row) => samePlace(row.broker_id, row.asset_id) && hasQuantity(row.quantity))) return true;
    const movesQuantity = (diff: Record<string, unknown>) => ['quantity', 'broker_id', 'asset_id', 'date', 'type'].some((key) => key in diff);
    for (const diff of context.updates) {
        const before = typeof diff.id === 'number' ? saved(diff.id) : undefined;
        if (before === undefined) return true;
        const placedBefore = samePlace(before.broker_id, before.asset_id);
        const placedAfter = samePlace(diff.broker_id ?? before.broker_id, diff.asset_id ?? before.asset_id);
        if ((placedBefore || placedAfter) && movesQuantity(diff) && (hasQuantity(before.quantity) || hasQuantity(diff.quantity))) return true;
    }
    for (const id of context.deletes) {
        const before = saved(id);
        if (before === undefined || (samePlace(before.broker_id, before.asset_id) && hasQuantity(before.quantity))) return true;
    }
    return false;
}
