/**
 * The two legs of a Crédit Agricole row made without its account export (IP-4, L10d).
 *
 * A securities row booked on its own is paired with a neutral cash leg (a DEPOSIT behind a BUY, a WITHDRAWAL behind a
 * SELL or a maturity). The parse says which: `neutral_leg_of`, the index of the leg in the file's transactions → the index
 * of its row. The keys of that map are strings in JSON. The indexes are per file, never the merged ones.
 *
 * Contract:
 *   - `neutralLegPartners` maps each row of a pair to the other, both ways, through the rows' `sourceIndex` (the index
 *     in their own file); a leg or a row with no `sourceIndex`, an index no row has, a leg that is its own row, and a
 *     response with no map or with a bad one make no pair; the same index in two files never crosses;
 *   - `selectWithNeutralLegs` gives `selected` to the row and its partner and to nothing else; a row with no partner
 *     changes alone; the input is never written to;
 *   - `alignNeutralLegs` leaves a pair selected only when both rows are (the other rows and the input untouched);
 *   - `completeNeutralLegs` keeps a row only when its partner is kept too: a pair goes whole or not at all.
 */
import {describe, expect, it} from 'vitest';
import type {TransactionCreateItem} from '$lib/types';
import type {MergedTx} from './importTypes';
import {alignNeutralLegs, completeNeutralLegs, neutralLegPartners, selectWithNeutralLegs} from './importNeutralLegs';

const row = (index: number, sourceFileId: string, sourceIndex: number | undefined, selected = true): MergedTx => ({
    index,
    sourceFileId,
    sourceIndex,
    tx: {type: 'BUY', date: '2026-01-02', quantity: '1'} as unknown as TransactionCreateItem,
    selected,
    duplicateStatus: 'unique',
    dupMatches: [],
    todos: [],
});

const source = (fileId: string, neutral_leg_of: unknown) => ({fileId, brokerId: 1, response: {neutral_leg_of}});

describe('neutralLegPartners', () => {
    it('maps the row and its leg to each other, reading the string keys of the JSON', () => {
        const rows = [row(10, 'f1', 0), row(11, 'f1', 1), row(12, 'f1', 2)];
        const partners = neutralLegPartners(rows, [source('f1', {'1': 0})]);
        expect(partners.get(10)).toBe(11);
        expect(partners.get(11)).toBe(10);
        expect(partners.has(12)).toBe(false);
    });

    it('reads the indexes per file: the same index in two files never crosses', () => {
        const rows = [row(0, 'f1', 0), row(1, 'f1', 1), row(2, 'f2', 0), row(3, 'f2', 1)];
        const partners = neutralLegPartners(rows, [source('f1', {'1': 0}), source('f2', {})]);
        expect(partners.get(0)).toBe(1);
        expect(partners.has(2)).toBe(false);
        expect(partners.has(3)).toBe(false);
    });

    it.each([
        ['an index no row has', {'5': 0}],
        ['a leg that is its own row', {'0': 0}],
        ['a key that is not a number', {leg: 0}],
        ['a value that is not a number', {'1': 'zero'}],
        ['no map at all', undefined],
        ['an array', [0, 1]],
        ['null', null],
    ])('makes no pair for %s', (_label, map) => {
        const rows = [row(0, 'f1', 0), row(1, 'f1', 1)];
        expect(neutralLegPartners(rows, [source('f1', map)]).size).toBe(0);
    });

    it('skips a row with no sourceIndex (a row made before the parse carried it)', () => {
        const rows = [row(0, 'f1', undefined), row(1, 'f1', 1)];
        expect(neutralLegPartners(rows, [source('f1', {'1': 0})]).size).toBe(0);
    });

    it('is empty for a file with no response, or an unknown file', () => {
        const rows = [row(0, 'f1', 0), row(1, 'f1', 1)];
        expect(neutralLegPartners(rows, [{fileId: 'f1', brokerId: 1, response: null}]).size).toBe(0);
        expect(neutralLegPartners(rows, []).size).toBe(0);
    });
});

describe('selectWithNeutralLegs', () => {
    const rows = [row(10, 'f1', 0, true), row(11, 'f1', 1, true), row(12, 'f1', 2, true)];
    const partners = neutralLegPartners(rows, [source('f1', {'1': 0})]);

    it('takes the row out together with its leg, and puts them back together', () => {
        const off = selectWithNeutralLegs(rows, 10, false, partners);
        expect(off.map((r) => r.selected)).toEqual([false, false, true]);
        expect(selectWithNeutralLegs(off, 11, true, partners).map((r) => r.selected)).toEqual([true, true, true]);
    });

    it('does the same from the leg’s side', () => {
        expect(selectWithNeutralLegs(rows, 11, false, partners).map((r) => r.selected)).toEqual([false, false, true]);
    });

    it('changes a row with no partner alone, and never writes to the input', () => {
        const off = selectWithNeutralLegs(rows, 12, false, partners);
        expect(off.map((r) => r.selected)).toEqual([true, true, false]);
        expect(rows.map((r) => r.selected)).toEqual([true, true, true]);
    });
});

describe('completeNeutralLegs', () => {
    const rows = [row(10, 'f1', 0), row(11, 'f1', 1), row(12, 'f1', 2)];
    const partners = neutralLegPartners(rows, [source('f1', {'1': 0})]);

    it('drops a row whose partner is not kept, the leg as well as the row, and keeps the order', () => {
        expect(completeNeutralLegs([rows[0], rows[2]], partners).map((r) => r.index)).toEqual([12]);
        expect(completeNeutralLegs([rows[1], rows[2]], partners).map((r) => r.index)).toEqual([12]);
        expect(completeNeutralLegs(rows, partners).map((r) => r.index)).toEqual([10, 11, 12]);
    });
});

describe('alignNeutralLegs', () => {
    const partners = neutralLegPartners([row(0, 'f1', 0), row(1, 'f1', 1), row(2, 'f1', 2)], [source('f1', {'1': 0})]);

    it('takes the row out when its leg is out, and the leg when its row is out', () => {
        expect(alignNeutralLegs([row(0, 'f1', 0, true), row(1, 'f1', 1, false), row(2, 'f1', 2, true)], partners).map((r) => r.selected)).toEqual([false, false, true]);
        expect(alignNeutralLegs([row(0, 'f1', 0, false), row(1, 'f1', 1, true), row(2, 'f1', 2, true)], partners).map((r) => r.selected)).toEqual([false, false, true]);
    });

    it('leaves a pair selected on both sides, or out on both sides, and never writes to the input', () => {
        const rows = [row(0, 'f1', 0, true), row(1, 'f1', 1, true), row(2, 'f1', 2, false)];
        expect(alignNeutralLegs(rows, partners).map((r) => r.selected)).toEqual([true, true, false]);
        const mixed = [row(0, 'f1', 0, true), row(1, 'f1', 1, false), row(2, 'f1', 2, true)];
        alignNeutralLegs(mixed, partners);
        expect(mixed.map((r) => r.selected)).toEqual([true, false, true]);
    });
});
