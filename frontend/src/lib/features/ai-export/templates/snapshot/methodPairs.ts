// FIFO and LIFO side by side in the lot tables (EX-B1, release 1.5).
//
// The lot components (`*.fifo_summary`, `*.fifo_lots`, `asset.lot_detail`) give each lot in the two matching methods:
// a field a method can change is a pair `{fifo, lifo}`, an amount `{code, fifo, lifo}` with its currency once. A pair
// prints as adjacent columns, `<field>.code` (an amount only), `<field>.fifo`, `<field>.lifo`, and each side prints as
// the field itself would: its public name, its refs (`broker_ids` → `broker_refs`), its numbers. A lifo cell that
// prints the same value as the fifo cell of its row prints `=`: the comparison is on the values as the prompt shows
// them (`10.000000` equals `10`, and two sums that differ only past the printed digits, rounding noise of the order
// of their additions, are equal too), never on the asset or its type. Only a known value gives `=`: a null stays null,
// the backend's «unavailable». The payload keeps both values; `=` is presentation only.
import {type JsonRecord, isRecord} from './types';

/** What a lifo cell prints when its value equals the fifo cell of its row. */
export const METHOD_PAIR_EQUAL = '=';

/** The line of SNAPSHOT DATA FORMAT that explains the pairs, once, when a lot component is in the snapshot. */
export const METHOD_PAIRS_FORMAT_LINE = 'method_pairs=fifo and lifo columns give the same lot in the two matching methods; = in a lifo column: the same value as its fifo column';

const PAIR_KEYS = new Set(['code', 'fifo', 'lifo']);

/** A FIFO/LIFO pair: both sides, and at most a currency code beside them. */
export function isMethodPair(value: unknown): value is JsonRecord {
    if (!isRecord(value)) return false;
    const keys = Object.keys(value);
    return Object.hasOwn(value, 'fifo') && Object.hasOwn(value, 'lifo') && keys.every((key) => PAIR_KEYS.has(key)) && (!Object.hasOwn(value, 'code') || typeof value.code === 'string');
}

/** Whether a snapshot section carries lot pairs: its payload names the matching methods it gives. */
export function declaresMatchingMethods(section: JsonRecord): boolean {
    return isRecord(section.payload) && Array.isArray(section.payload.matching_methods);
}

function isKnown(value: unknown): boolean {
    return value !== null && value !== undefined;
}

/**
 * The cells of one pair at `path`, as `[column, cell]`: the code (an amount whose sides are not both unknown), then
 * fifo, then lifo, `=` when both sides are known and print the same. `renderSide` prints one side as the field at
 * `path` would print; `fieldName` gives the field's public name.
 */
export function methodPairCells(path: string, pair: JsonRecord, renderSide: (path: string, value: unknown) => string, fieldName: (path: string) => string): Array<[string, string]> {
    const name = fieldName(path);
    const cells: Array<[string, string]> = [];
    if (typeof pair.code === 'string') cells.push([`${name}.code`, isKnown(pair.fifo) || isKnown(pair.lifo) ? pair.code : '']);
    const fifo = renderSide(path, pair.fifo);
    const lifo = renderSide(path, pair.lifo);
    cells.push([`${name}.fifo`, fifo]);
    cells.push([`${name}.lifo`, isKnown(pair.fifo) && isKnown(pair.lifo) && lifo === fifo ? METHOD_PAIR_EQUAL : lifo]);
    return cells;
}
