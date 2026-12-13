/**
 * The table «Maximum acceptable cost» in the page (R1-F (b) of project 67): `acceptableCost.ts`.
 *
 * Ported case by case from the backend's tests it replaces (`test_financial_math/test_acceptable_cost.py` and the table
 * half of `test_pac_planner_preview.py`, B4 tests 3–6, 12 and the consultant's Q1); the rows since TL-9 of project 67:
 *   - the reference is `base unit × 10^x`, the one nearest to 5 % of the total (a tie goes up), from 10 to 10 000 base
 *     units; the base unit is 100 times the currency's smallest unit, never below 1 (EUR 1, JPY 100); the rows are 1/5,
 *     1/2, 1 and 2 times the reference, the third row is the reference (the developer's rule of 24/11/2026);
 *   - a cell is `2·λ·d²/F`;
 *   - «Custom»: `λ = x·F / (2·d_ref²)` with the row's **shown** figure, to six significant digits, and the column and the
 *     euros computed back from that λ.
 * Values are compared exactly, as rationals (cross-multiplied), never through their text.
 */
import {describe, expect, it} from 'vitest';
import {acceptableCostTable, baseUnitForDigits, lambdaFromReferenceAmount, LAMBDA_SIGNIFICANT_DIGITS, referenceAmountFor, referenceMisplaced, type FidelityLevelWeights} from './acceptableCost';
import type {PlannerExactMoney, PlannerExactNumber} from './types';

const decimal = (value: string): PlannerExactNumber => ({kind: 'finite_decimal', value});
const money = (value: string, currency: string): PlannerExactMoney => ({value: decimal(value), currency});
const eur = (value: string): PlannerExactMoney => money(value, 'EUR');
const LEVELS: FidelityLevelWeights = {cost_aware: decimal('0.25'), balanced: decimal('1'), faithful: decimal('4')};

/** An exact number as `[numerator, denominator]`. */
function parts(value: PlannerExactNumber): [bigint, bigint] {
    if (value.kind === 'exact_ratio') return [BigInt(value.numerator), BigInt(value.denominator)];
    const negative = value.value.startsWith('-');
    const [whole, fraction = ''] = value.value.replace('-', '').split('.');
    return [BigInt(whole + fraction) * (negative ? -1n : 1n), 10n ** BigInt(fraction.length)];
}

/** Whether an amount equals `numerator / denominator` exactly. */
function is(amount: PlannerExactMoney | null | undefined, numerator: bigint | number, denominator: bigint | number = 1n): boolean {
    if (!amount) return false;
    const [n, d] = parts(amount.value);
    return n * BigInt(denominator) === BigInt(numerator) * d;
}

function gcd(a: bigint, b: bigint): bigint {
    let [x, y] = [a < 0n ? -a : a, b];
    while (y !== 0n) [x, y] = [y, x % y];
    return x;
}

/** A table's column, each cell as text of its exact value, reduced (`25/4` for a ratio, `12/5` for 2.4). */
function column(rows: ReturnType<typeof acceptableCostTable>, level: 'misplaced' | 'cost_aware' | 'balanced' | 'faithful' | 'custom'): string[] {
    return (rows ?? []).map((row) => {
        const amount = row[level];
        if (!amount) return '—';
        const [n, d] = parts(amount.value);
        const g = gcd(n, d) || 1n;
        return d / g === 1n ? (n / g).toString() : `${n / g}/${d / g}`;
    });
}

describe('the rows: a round reference near 5 % of the total, and 1/5, 1/2, 1 and 2 times it (TL-9)', () => {
    it.each([
        // [total, reference]: the consultant's band edges (REB-scala-riferimento, «Fatto quando»). A tie goes up: 5 % of
        // 1 100 is 55, as far from 10 as from 100.
        ['50', 10],
        ['1099.99', 10],
        ['1100', 100],
        ['10999.99', 100],
        ['11000', 1000],
        ['47094.19', 1000],
        ['109999.99', 1000],
        ['110000', 10000],
        // Nearest by distance, not by ratio: 5 % of 80 000 is 4 000, 3 000 from 1 000 and 6 000 from 10 000.
        ['80000', 1000],
        // Never past 10 000 base units, never below 10: 5 % of 5 000 000 is 250 000; 5 % of 4.56 is 0.228.
        ['5000000', 10000],
        ['4.56', 10],
    ])('in EUR, on %s: the reference is %s', (total, reference) => {
        const table = acceptableCostTable(eur(total), LEVELS, null);
        expect(column(table, 'misplaced')).toEqual([`${reference / 5}`, `${reference / 2}`, `${reference}`, `${reference * 2}`]);
        expect(table?.map((row) => row.reference)).toEqual([false, false, true, false]);
        expect(table?.every((row) => row.misplaced.currency === 'EUR')).toBe(true);
        expect(is(referenceMisplaced(eur(total)), reference)).toBe(true);
    });

    it.each([
        // [currency, total, reference]: the base unit from the currency's digits. USD and INR have 2 (base 1, so 10 000
        // at most: a low figure for the rupee, accepted by the developer); JPY and KRW have none (base 100).
        ['USD', '47094.19', 1000],
        ['INR', '10000000', 10000],
        ['JPY', '5000000', 100000],
        ['JPY', '1000', 1000],
        ['JPY', '1000000000', 1000000],
        ['KRW', '100000000', 1000000],
        ['KRW', '200000', 10000],
    ])('in %s, on %s: the reference is %s', (currency, total, reference) => {
        const table = acceptableCostTable(money(total, currency), LEVELS, null);
        expect(column(table, 'misplaced')).toEqual([`${reference / 5}`, `${reference / 2}`, `${reference}`, `${reference * 2}`]);
        expect(table?.every((row) => row.misplaced.currency === currency)).toBe(true);
    });

    it.each([
        // [digits, base unit]: 100 times the smallest unit, never below 1.
        [0, '100'],
        [1, '10'],
        [2, '1'],
        [3, '1'],
        [4, '1'],
    ])('the base unit of a currency with %s digits is %s', (digits, base) => {
        expect(baseUnitForDigits(digits)).toBe(base);
    });

    it('a currency code the browser does not know reads as two digits: base unit 1, no error', () => {
        expect(column(acceptableCostTable(money('47094.19', 'ZZZ'), LEVELS, null), 'misplaced')).toEqual(['200', '500', '1000', '2000']);
    });

    it('no reference without a positive total', () => {
        expect(referenceMisplaced(eur('0'))).toBeNull();
    });
});

describe('a cell is 2·λ·d²/F', () => {
    it('on 20 000 €: 1 / 4 / 16, 25/4 / 25 / 100, 25 / 100 / 400, 100 / 400 / 1 600 (B4 test 3)', () => {
        const table = acceptableCostTable(eur('20000'), LEVELS, null);
        expect(column(table, 'cost_aware')).toEqual(['1', '25/4', '25', '100']);
        expect(column(table, 'balanced')).toEqual(['4', '25', '100', '400']);
        expect(column(table, 'faithful')).toEqual(['16', '100', '400', '1600']);
        expect(column(table, 'custom')).toEqual(['—', '—', '—', '—']);
    });

    it('on 47 094.19 €, «Balanced»: 1.70, 10.62, 42.47 and 169.87 €, exactly 2·d²/F (TL-9)', () => {
        const table = acceptableCostTable(eur('47094.19'), LEVELS, null);
        expect(column(table, 'balanced')).toEqual(['8000000/4709419', '50000000/4709419', '200000000/4709419', '800000000/4709419']);
    });

    it('reads a level λ given as an exact ratio', () => {
        const levels: FidelityLevelWeights = {...LEVELS, cost_aware: {kind: 'exact_ratio', numerator: '1', denominator: '3', display_decimal: '0.333333', display_scale: 6, display_authority: 'non_authoritative'}};
        expect(column(acceptableCostTable(eur('20000'), levels, null), 'cost_aware')).toEqual(['4/3', '25/3', '100/3', '400/3']);
    });

    it('no table without a positive total or with a level λ that is not positive', () => {
        expect(acceptableCostTable(eur('0'), LEVELS, null)).toBeNull();
        expect(acceptableCostTable(eur('-5'), LEVELS, null)).toBeNull();
        expect(acceptableCostTable(eur('20000'), {...LEVELS, balanced: decimal('0')}, null)).toBeNull();
    });
});

describe('«Custom»', () => {
    it('60 € on the reference row of 20 000 € give λ = 0.6 and the column 2.4 / 15 / 60 / 240 (B4 test 4)', () => {
        const lambda = lambdaFromReferenceAmount(eur('20000'), '60');
        expect(lambda).toBe('0.6');
        expect(column(acceptableCostTable(eur('20000'), LEVELS, lambda), 'custom')).toEqual(['12/5', '15', '60', '240']);
    });

    it('λ = 0.6 gives back 60 € and the same column: the round trip is exact (B4 test 5)', () => {
        expect(is(referenceAmountFor(eur('20000'), '0.6'), 60)).toBe(true);
        expect(column(acceptableCostTable(eur('20000'), LEVELS, '0.6'), 'custom')).toEqual(['12/5', '15', '60', '240']);
    });

    it('λ is computed on the reference as shown, 1 000, never the exact 5 % (672.85), to six significant digits (B4 test 6, Q1)', () => {
        expect(LAMBDA_SIGNIFICANT_DIGITS).toBe(6);
        // 60·13 457/(2·1 000²) = 0.40371.
        expect(lambdaFromReferenceAmount(eur('13457'), '60')).toBe('0.40371');
        // 60·4 709 419/(100·2·1 000²) = 1.4128257, to six significant digits.
        expect(lambdaFromReferenceAmount(eur('47094.19'), '60')).toBe('1.41283');
    });

    it('the round trip is stable: the euros come back as 60.00 € to the cent, and λ sent back gives the same column (Q1)', () => {
        const lambda = lambdaFromReferenceAmount(eur('13457'), '60') as string;
        const amount = referenceAmountFor(eur('13457'), lambda);
        const [n, d] = parts(amount!.value);
        // 2·0.899332·670²/13 457, half up to the cent.
        expect((n * 100n * 2n + d) / (2n * d)).toBe(6000n);
        const again = lambdaFromReferenceAmount(eur('13457'), '60');
        expect(column(acceptableCostTable(eur('13457'), LEVELS, again), 'custom')).toEqual(column(acceptableCostTable(eur('13457'), LEVELS, lambda), 'custom'));
    });

    it.each([
        // λ = x·20 000/(2·1 000²) = x/100, to six significant digits, half up.
        ['12345650', '123457'],
        ['99.99995', '1'],
        // A tiny amount never gives λ = 0: 0.01 € on 200 000 € (row 10 000) is 1e-5 (Q1).
    ])('six significant digits, half up: %s € on 20 000 € give λ %s', (euros, lambda) => {
        expect(lambdaFromReferenceAmount(eur('20000'), euros)).toBe(lambda);
    });

    it('a tiny amount never gives a zero λ: 0.01 € on 200 000 € is 0.00001 (Q1)', () => {
        expect(lambdaFromReferenceAmount(eur('200000'), '0.01')).toBe('0.00001');
    });

    it('reads the euros as typed, grouping and decimal comma tolerated', () => {
        expect(lambdaFromReferenceAmount(eur('20000'), '1.234,5')).toBe(lambdaFromReferenceAmount(eur('20000'), '1234.5'));
    });

    it('no λ for euros that are not a positive figure, without a positive total, or past what the plan accepts', () => {
        for (const euros of ['', '0', '-1', 'abc']) expect(lambdaFromReferenceAmount(eur('20000'), euros)).toBeNull();
        expect(lambdaFromReferenceAmount(eur('0'), '60')).toBeNull();
        // λ = 1e98: 99 digits, beyond the 96 characters of the plan's decimal.
        expect(lambdaFromReferenceAmount(eur('20000'), '1' + '0'.repeat(100))).toBeNull();
        expect(lambdaFromReferenceAmount(eur('20000'), '1' + '0'.repeat(90))).toBe('1' + '0'.repeat(88));
    });

    it('no column and no euros for a λ that is not a positive decimal', () => {
        for (const lambda of [null, '', '0', '-0.5']) {
            expect(column(acceptableCostTable(eur('20000'), LEVELS, lambda), 'custom')).toEqual(['—', '—', '—', '—']);
            expect(referenceAmountFor(eur('20000'), lambda)).toBeNull();
        }
    });
});

describe('a total with no decimal form (an FX rate)', () => {
    // 5 300 + 4 000 000/1 085 = 1 950 100/217: the 7 and the 31 of 1 085 stay in the denominator.
    const total: PlannerExactMoney = {
        value: {kind: 'exact_ratio', numerator: '1950100', denominator: '217', display_decimal: '8986.635944700460829493', display_scale: 18, display_authority: 'non_authoritative'},
        currency: 'EUR',
    };

    it('is read from its numerator and denominator, and its cells are exact ratios', () => {
        const table = acceptableCostTable(total, LEVELS, null);
        // 5 % of 8 986.64 is 449.33: 100 is nearer than 1 000.
        expect(column(table, 'misplaced')).toEqual(['20', '50', '100', '200']);
        expect(column(table, 'balanced')).toEqual(['1736/19501', '10850/19501', '43400/19501', '173600/19501']);
        const cell = table?.[0].balanced.value;
        expect(cell?.kind).toBe('exact_ratio');
        if (cell?.kind === 'exact_ratio') expect([cell.display_decimal, cell.display_authority]).toEqual(['0.089021075842264499', 'non_authoritative']);
    });

    it('«Custom» on it: 60 € give λ = 26.9599, and their euros 58 502 983/975 050', () => {
        const lambda = lambdaFromReferenceAmount(total, '60');
        expect(lambda).toBe('26.9599');
        expect(is(referenceAmountFor(total, lambda), 58502983n, 975050n)).toBe(true);
    });
});
