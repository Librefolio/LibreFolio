/**
 * The two legs of a row made without its account export (IP-4, Crédit Agricole).
 *
 * A securities row booked on its own comes with a neutral cash leg: a DEPOSIT behind a BUY, a WITHDRAWAL behind a SELL or
 * a maturity. The parse says which leg belongs to which row: `neutral_leg_of`, the index of the leg in the file's
 * transactions → the index of its row (the keys are strings in JSON; the indexes are per file, `MergedTx.sourceIndex`).
 *
 * The review shows both as rows of their own and selects them together: a leg without its row, or a row without its leg,
 * would leave the account or the position wrong. This is not the `link_uuid` pair of `importPairs.ts` (one row with From
 * and To lines): nothing here hides or merges a row, it only keeps their selection one.
 */
import type {MergedTx} from './importTypes';

/** What a parse result must expose to find its neutral legs. */
export interface NeutralLegSource {
    fileId: string;
    response?: {neutral_leg_of?: unknown} | null;
}

/** Row index → its partner's index, both ways, for every row paired by `neutral_leg_of`. */
export function neutralLegPartners(rows: readonly MergedTx[], parseResults: readonly NeutralLegSource[]): Map<number, number> {
    const partners = new Map<number, number>();
    for (const result of parseResults) {
        const map = result.response?.neutral_leg_of;
        if (map === null || typeof map !== 'object' || Array.isArray(map)) continue;
        const byFileIndex = new Map<number, number>();
        for (const row of rows) {
            if (row.sourceFileId === result.fileId && typeof row.sourceIndex === 'number') byFileIndex.set(row.sourceIndex, row.index);
        }
        for (const [legKey, rowValue] of Object.entries(map as Record<string, unknown>)) {
            const leg = Number(legKey);
            if (legKey === '' || !Number.isInteger(leg) || typeof rowValue !== 'number' || leg === rowValue) continue;
            const legIndex = byFileIndex.get(leg);
            const rowIndex = byFileIndex.get(rowValue);
            if (legIndex === undefined || rowIndex === undefined) continue;
            partners.set(legIndex, rowIndex);
            partners.set(rowIndex, legIndex);
        }
    }
    return partners;
}

/** Select or deselect a row together with its neutral leg (or a leg with its row), in a new array. */
export function selectWithNeutralLegs(rows: readonly MergedTx[], index: number, selected: boolean, partners: ReadonlyMap<number, number>): MergedTx[] {
    const partner = partners.get(index);
    return rows.map((row) => (row.index === index || row.index === partner ? {...row, selected} : row));
}

/**
 * A pair is selected only when both of its rows are: a row the duplicate check or a gate leaves out takes its leg with it
 * (and the other way round), so the review never shows a ticked row the hand-over would silently drop. A new array.
 */
export function alignNeutralLegs(rows: readonly MergedTx[], partners: ReadonlyMap<number, number>): MergedTx[] {
    const byIndex = new Map(rows.map((row) => [row.index, row]));
    return rows.map((row) => {
        const partner = partners.get(row.index);
        const other = partner === undefined ? undefined : byIndex.get(partner);
        return other !== undefined && row.selected && !other.selected ? {...row, selected: false} : row;
    });
}

/** The kept rows without one whose partner is not kept: a row and its leg go whole or not at all. */
export function completeNeutralLegs<T extends {index: number}>(kept: readonly T[], partners: ReadonlyMap<number, number>): T[] {
    const chosen = new Set(kept.map((row) => row.index));
    return kept.filter((row) => {
        const partner = partners.get(row.index);
        return partner === undefined || chosen.has(partner);
    });
}
