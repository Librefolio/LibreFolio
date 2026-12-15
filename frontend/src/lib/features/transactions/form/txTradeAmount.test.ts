/**
 * txTradeAmount — the logic of «Total amount / Unit price» in the transaction form (#47), no DOM, no network.
 *
 *   - `driverAfterEdit(current, edit)`: the driver is the value written LAST. Typing an amount gives it to `amount`, typing in
 *     the unit-price field gives it to `unit_price`; a new quantity or asset is not a write of either, so it keeps
 *     whoever drives and the other value is recalculated from it.
 *   - `amountFromUnitPrice` / `unitPriceFromAmount`: exact decimal arithmetic on BigInt, `amount = quantity /
 *     quote_base_quantity × price`, exact when the result has at most 15 significant digits, else rounded half-even at
 *     its 15th significant digit.
 *   - `calculateTradeValue(input)`: which of the two to calculate, or `null` for every state with nothing to calculate:
 *     asset not known, a quantity or a driving value that is blank, zero, negative, not a number, or past the 15
 *     significant digits the backend keeps.
 *
 * DF-8 (developer decision of 15/12/2026, «decimals to the maximum»). A stored value no longer has a decimal-places cap
 * per column (amount 6, unit price 12, quantity 10 were the old ones): only its 15 significant digits count. So an input
 * with any number of decimal places is accepted, refused only past 15 significant digits, and a result is rounded at its
 * 15th significant digit instead of a fixed decimal: `2 × 0.0000001` is `0.0000002` (it was `0`), `1 / 3` is
 * `0.333333333333333`, `1 / 8192` keeps its 13 decimal places `0.0001220703125` (10 significant digits). The ties this file pins sit at the 16th
 * significant digit, no longer at the 7th or 13th decimal.
 *
 * Parity corpus. The same calculation lives in the backend, `financial_math/trade_amount.py` (`amount_from_unit_price`,
 * `unit_price_from_amount`): Python `Decimal` at precision 80, then `db/precision.round_to_significant` (ROUND_HALF_EVEN
 * at the 15th significant digit, a value of 15 digits or fewer unchanged). The two tables `AMOUNT_PARITY` and
 * `PRICE_PARITY` hold the answers that code gives (generated once by a throwaway script, cross-checked against exact
 * fractions, and pasted here as data: the test never calculates its own expectation), so the browser is proved to
 * change no digit. The tables cover both bases (1, 100, and a few more), ties at the 16th significant digit in both
 * directions (down to an even digit, up to an even digit), one digit past a tie, a carry that ends on a round value,
 * values the old fixed scales cut (a 7th decimal of an amount, a 13th of a price), and products a float already gets
 * wrong.
 *
 * The inputs arrive canonical (dot decimal, the comma already normalised by the field).
 */
import {describe, expect, it} from 'vitest';
import {amountFromUnitPrice, calculateTradeValue, driverAfterEdit, perUnitFromTotal, rowUnitPrice, totalFromPerUnit, tradeTotalWithCharges, unitPriceFromAmount, type CashLine, type TradeAmountDriver, type TradeAmountEdit, type TradeAmountInput} from './txTradeAmount';

const DRIVERS: TradeAmountDriver[] = ['amount', 'unit_price'];

// [base, quantity, unit price, amount] — generated once by a throwaway script (backend `amount_from_unit_price`, DF-8), pasted as data.
const AMOUNT_PARITY: Array<[number, string, string, string]> = [
    [1, '3', '0.1', '0.3'],
    [1, '12', '83.4', '1000.8'],
    [1, '0.1', '0.2', '0.02'],
    [1, '1', '0.0000005', '0.0000005'],
    [1, '1', '0.0000015', '0.0000015'],
    [1, '1', '0.0000025', '0.0000025'],
    [1, '1', '0.0000035', '0.0000035'],
    [1, '1', '0.0000045', '0.0000045'],
    [1, '1', '0.0000055', '0.0000055'],
    [1, '2', '0.0000025', '0.000005'],
    [1, '0.5', '0.000001', '0.0000005'],
    [1, '0.5', '0.000003', '0.0000015'],
    [1, '999999999999999', '1', '999999999999999'],
    [1, '0.000000001', '1', '0.000000001'],
    [1, '123456789.123456', '0.123456789', '15241578.765432'],
    [1, '1000', '0.001', '1'],
    [1, '7', '1.1', '7.7'],
    [1, '1234567.891', '0.0001', '123.4567891'],
    [1, '0.0000000001', '1000000', '0.0001'],
    [1, '333.333333', '3', '999.999999'],
    [100, '1000', '98.5', '985'],
    [100, '10', '101.25', '10.125'],
    [100, '1', '0.00005', '0.0000005'],
    [100, '1', '0.00015', '0.0000015'],
    [100, '1', '0.00025', '0.0000025'],
    [100, '3', '0.0005', '0.000015'],
    [100, '7', '13.3', '0.931'],
    [100, '12345', '99.999999', '12344.99987655'],
    [100, '0.5', '100', '0.5'],
    [100, '1', '0.00035', '0.0000035'],
    [1000, '1', '0.5', '0.0005'],
    [1000, '1', '0.0005', '0.0000005'],
    [1000, '1', '0.0015', '0.0000015'],
    [1000, '1', '0.0025', '0.0000025'],
    [7, '1', '0.0000105', '0.0000015'],
    [7, '100', '3.3333', '47.6185714285714'],
    [1, '684', '826.811967', '565539.385428'],
    [1, '976', '742.908884', '725079.070784'],
    [1000, '23687.164402', '914.870753', '21670.6939328925'],
    [1000, '194045.1676', '838.898229', '162784.147445648'],
    [1, '16', '155.496081', '2487.937296'],
    [1, '62116.8960', '556.1288', '34544994.8322048'],
    [1, '93.28', '102.376629', '9549.69195312'],
    [1000, '68', '689.646994', '46.895995592'],
    [100, '39737', '594.345056', '236174.89490272'],
    [10, '71', '464.909269', '3300.8558099'],
    [100, '670901797.6', '268.82847', '1803575037.69058'],
    [1, '221421', '516.513011', '114366827.408631'],
    // ties at the 16th significant digit, both directions, and a 27-digit product
    [1, '5', '0.200000000000001', '1'],
    [1, '5', '0.200000000000003', '1.00000000000002'],
    [1, '5', '0.200000000000005', '1.00000000000002'],
    [1, '5', '0.200000000000007', '1.00000000000004'],
    [1, '3', '33.3333333333335', '100'],
    [1, '0.5', '2.00000000000001', '1'],
    [1, '0.5', '2.00000000000003', '1.00000000000002'],
    [100, '5', '20.0000000000001', '1'],
    [100, '5', '20.0000000000003', '1.00000000000002'],
    [1000, '5', '200.000000000001', '1'],
    [8, '1', '8.00000000000004', '1'],
    [8, '1', '8.00000000000012', '1.00000000000002'],
    [16, '1', '16.0000000000004', '1.00000000000002'],
    [1, '2.5', '0.400000000000001', '1'],
    [1, '2.5', '0.400000000000003', '1.00000000000001'],
    [1, '2.5', '0.400000000000005', '1.00000000000001'],
    [1, '1.5', '0.666666666666667', '1'],
    [1, '11', '0.909090909090909', '10'],
    [1, '13', '0.769230769230769', '10'],
    [1, '7', '0.142857142857143', '1'],
    [1, '999999999999999', '999999999999', '999999999998999000000000000'],
    [1, '2', '0.0000001', '0.0000002'],
];
// [base, quantity, amount, unit price] — same generator (backend `unit_price_from_amount`).
const PRICE_PARITY: Array<[number, string, string, string]> = [
    [1, '12', '1000.8', '83.4'],
    [1, '12', '1000.9', '83.4083333333333'],
    [1, '3', '1', '0.333333333333333'],
    [1, '7', '1', '0.142857142857143'],
    [1, '1', '1', '1'],
    [1, '8192', '1', '0.0001220703125'],
    [1, '8192', '3', '0.0003662109375'],
    [1, '8192', '5', '0.0006103515625'],
    [1, '8192', '7', '0.0008544921875'],
    [1, '16384', '1', '0.00006103515625'],
    [1, '16384', '3', '0.00018310546875'],
    [1, '0.5', '1000.8', '2001.6'],
    [1, '0.0000000001', '1', '10000000000'],
    [1, '999999999999999', '1', '0.000000000000001'],
    [1, '1', '999999999.999999', '999999999.999999'],
    [1, '123456.789', '98765.4321', '0.80000000729'],
    [1, '333.333333', '1000', '3.000000003'],
    [1, '1', '0.000001', '0.000001'],
    [100, '1000', '985', '98.5'],
    [100, '10', '1012.5', '10125'],
    [100, '8192', '1', '0.01220703125'],
    [100, '8192', '3', '0.03662109375'],
    [100, '3', '7', '233.333333333333'],
    [100, '7', '1', '14.2857142857143'],
    [100, '12345', '1234500', '10000'],
    [100, '1', '0.000001', '0.0001'],
    [100, '99999', '1', '0.0010000100001'],
    [1000, '8192', '1', '0.1220703125'],
    [1000, '8192', '3', '0.3662109375'],
    [7, '9', '1', '0.777777777777778'],
    [7, '13', '5', '2.69230769230769'],
    [1, '42179', '7943.639997', '0.188331634154437'],
    [100, '5', '8432.580964', '168651.61928'],
    [1000, '803', '96132.304587', '119716.444068493'],
    [10, '3572', '69378.178873', '194.227824392497'],
    [1, '88', '87504.258182', '994.36657025'],
    [10, '3762', '81164.965757', '215.749510252525'],
    [1, '56631', '11471.926038', '0.202573255602055'],
    [10, '61250', '89710.302216', '14.6465799536327'],
    [1, '99743', '12212.47088', '0.122439378001464'],
    [10, '2323', '28995.875947', '124.820817679724'],
    [1, '766', '54539.380413', '71.2002355261097'],
    [1000, '323', '7907.924034', '24482.7369473684'],
    // ties at the 16th significant digit (3, 5, 7, 9 over 2^21), one digit past them (over 2^23), and the base
    [1, '2097152', '3', '0.00000143051147460938'],
    [1, '2097152', '5', '0.00000238418579101562'],
    [1, '2097152', '7', '0.00000333786010742188'],
    [1, '2097152', '9', '0.00000429153442382812'],
    [1, '8388608', '1', '0.000000119209289550781'],
    [1, '8388608', '3', '0.000000357627868652344'],
    [100, '2097152', '3', '0.000143051147460938'],
    [100, '2097152', '5', '0.000238418579101562'],
    [1000, '2097152', '3', '0.00143051147460938'],
    [1000, '2097152', '5', '0.00238418579101562'],
    [1, '2', '2.00000000000001', '1'],
    [1, '2', '2.00000000000003', '1.00000000000002'],
    [7, '7', '1', '1'],
];

describe('driverAfterEdit — the driver is the value written last', () => {
    // Every current × edit combination, written out: the table is the contract.
    const TABLE: Array<[TradeAmountDriver, TradeAmountEdit, TradeAmountDriver]> = [
        ['amount', 'amount', 'amount'],
        ['amount', 'unit_price', 'unit_price'],
        ['amount', 'quantity', 'amount'],
        ['amount', 'asset', 'amount'],
        ['unit_price', 'amount', 'amount'],
        ['unit_price', 'unit_price', 'unit_price'],
        ['unit_price', 'quantity', 'unit_price'],
        ['unit_price', 'asset', 'unit_price'],
    ];

    it.each(TABLE)('current %s, the user edits the %s → the driver is %s', (current, edit, expected) => {
        expect(driverAfterEdit(current, edit)).toBe(expected);
    });

    it('the table above covers every combination of the two drivers and the four edits', () => {
        const edits: TradeAmountEdit[] = ['amount', 'unit_price', 'quantity', 'asset'];
        const covered = new Set(TABLE.map(([current, edit]) => `${current}/${edit}`));
        for (const current of DRIVERS) for (const edit of edits) expect(covered, `${current}/${edit} is in the table`).toContain(`${current}/${edit}`);
        expect(covered.size).toBe(DRIVERS.length * edits.length);
    });

    it('typing an amount always hands the driver to amount; typing a unit price always hands it to unit_price', () => {
        for (const current of DRIVERS) {
            expect(driverAfterEdit(current, 'amount'), `from ${current}`).toBe('amount');
            expect(driverAfterEdit(current, 'unit_price'), `from ${current}`).toBe('unit_price');
        }
    });

    it('a quantity or asset edit never changes the driver', () => {
        for (const current of DRIVERS) {
            expect(driverAfterEdit(current, 'quantity'), `quantity from ${current}`).toBe(current);
            expect(driverAfterEdit(current, 'asset'), `asset from ${current}`).toBe(current);
        }
    });
});

// ---------------------------------------------------------------------------------------------------------------------
// The arithmetic
// ---------------------------------------------------------------------------------------------------------------------

describe('amountFromUnitPrice — amount = quantity / base × price, exact or half-even at the 15th significant digit', () => {
    // base, quantity, unit price, amount. Written by hand: each row is a sum a person can do on paper.
    const TABLE: Array<[number, string, string, string]> = [
        [1, '12', '83.4', '1000.8'], // the float says 1000.8000000000001
        [1, '3', '0.1', '0.3'], // the float says 0.30000000000000004
        [1, '0.1', '0.2', '0.02'],
        [1, '7', '1.1', '7.7'], // the float says 7.700000000000001
        [100, '1000', '98.5', '985'], // a bond quoted per 100 nominal
        [100, '10', '101.25', '10.125'],
        [100, '7', '13.3', '0.931'],
        [1000, '1', '0.5', '0.0005'],
        [1, '10', '5', '50'], // an integer has no point
        [1, '0.5', '2', '1'],
        [1, '2', '0.0000001', '0.0000002'], // a 7th decimal is kept: no decimal places cap (DF-8)
        [1, '3', '0.333333333333', '0.999999999999'], // exact, 12 significant digits: no longer rounded to 1
        [1, '999999999999999', '999999999999', '999999999998999000000000000'], // 27 digits, half-even at the 15th: no exponent, ever
    ];

    it.each(TABLE)('base %s, quantity %s × price %s → %s', (base, quantity, price, expected) => {
        expect(amountFromUnitPrice(quantity, price, base)).toBe(expected);
    });

    it('a leading or trailing point is read as the decimal it is', () => {
        expect(amountFromUnitPrice('.5', '4', 1)).toBe('2');
        expect(amountFromUnitPrice('5.', '4', 1)).toBe('20');
        expect(amountFromUnitPrice('007', '2', 1)).toBe('14');
    });

    it('the result is plain text: no exponent, no trailing zero in the fraction, no point on an integer', () => {
        for (const [base, quantity, price] of AMOUNT_PARITY.map(([b, q, p]) => [b, q, p] as const)) {
            const amount = amountFromUnitPrice(quantity, price, base);
            expect(amount, `${quantity} × ${price} / ${base}`).toMatch(/^(0|[1-9]\d*)(\.\d*[1-9])?$/);
        }
    });

    describe('half-even at the 16th significant digit', () => {
        // quantity 5, base 1: 5 × 0.2000000000000XY = 1 + 5 × XY × 10^-15, for an odd XY 16 significant digits ending on a 5: true ties.
        it.each([
            ['0.200000000000001', '1'], // 1.00000000000000|5, 0 is even → down
            ['0.200000000000003', '1.00000000000002'], // …01|5, 1 is odd → up
            ['0.200000000000005', '1.00000000000002'], // …02|5, 2 is even → down
            ['0.200000000000007', '1.00000000000004'], // …03|5, 3 is odd → up
            ['0.200000000000009', '1.00000000000004'],
            ['0.200000000000011', '1.00000000000006'],
            ['0.200000000000013', '1.00000000000006'],
            ['0.200000000000015', '1.00000000000008'],
            ['0.200000000000017', '1.00000000000008'],
            ['0.200000000000019', '1.0000000000001'], // …09|5, 9 is odd → up, and the carry drops the trailing zero
        ])('quantity 5 × price %s → %s', (price, expected) => {
            expect(amountFromUnitPrice('5', price, 1)).toBe(expected);
        });

        it('one digit past a tie is no tie: above rounds up, below rounds down, whatever the parity', () => {
            // quantity 2.5: 17 significant digits, the 16th and 17th decide.
            expect(amountFromUnitPrice('2.5', '0.400000000000003', 1)).toBe('1.00000000000001'); // 1.00000000000000|75, 0 even, above → up
            expect(amountFromUnitPrice('2.5', '0.400000000000001', 1)).toBe('1'); // 1.00000000000000|25 → down
            expect(amountFromUnitPrice('2.5', '0.400000000000005', 1)).toBe('1.00000000000001'); // 1.00000000000001|25, 1 odd, below → down
            expect(amountFromUnitPrice('2.5', '0.400000000000007', 1)).toBe('1.00000000000002'); // 1.00000000000001|75 → up
        });

        it('a carry that reaches a new digit ends on a round value', () => {
            expect(amountFromUnitPrice('11', '0.909090909090909', 1)).toBe('10'); // 9.999999999999999 → 10
            expect(amountFromUnitPrice('13', '0.769230769230769', 1)).toBe('10'); // 9.999999999999997 → 10
        });

        it('a tie made by the quantity and by the base, not by the price alone', () => {
            expect(amountFromUnitPrice('0.5', '2.00000000000003', 1)).toBe('1.00000000000002'); // 1.000000000000015 → up to even 2
            expect(amountFromUnitPrice('0.5', '2.00000000000001', 1)).toBe('1'); // 1.000000000000005 → down to even 0
            expect(amountFromUnitPrice('5', '20.0000000000001', 100)).toBe('1'); // 1.000000000000005
            expect(amountFromUnitPrice('5', '20.0000000000003', 100)).toBe('1.00000000000002'); // 1.000000000000015
            expect(amountFromUnitPrice('5', '20.0000000000005', 100)).toBe('1.00000000000002'); // 1.000000000000025
            expect(amountFromUnitPrice('5', '20.0000000000007', 100)).toBe('1.00000000000004'); // 1.000000000000035
            expect(amountFromUnitPrice('1', '8.00000000000004', 8)).toBe('1'); // 1.000000000000005, the base alone
        });
    });
});

describe('unitPriceFromAmount — price = amount × base / quantity, exact or half-even at the 15th significant digit', () => {
    const TABLE: Array<[number, string, string, string]> = [
        [1, '12', '1000.8', '83.4'],
        [1, '12', '1000.9', '83.4083333333333'], // 15 significant digits, the rest is rounded
        [1, '3', '1', '0.333333333333333'],
        [1, '2', '1', '0.5'],
        [1, '0.5', '1000.8', '2001.6'],
        [1, '1', '1', '1'], // an integer has no point
        [1, '4', '2', '0.5'],
        [100, '1000', '985', '98.5'],
        [100, '10', '1012.5', '10125'],
        [100, '3', '7', '233.333333333333'],
        [1000, '8192', '1', '0.1220703125'],
        [1, '0.0000000001', '1', '10000000000'],
        [1, '999999999999999', '1', '0.000000000000001'], // a tiny price keeps its digits: no decimal places cap (DF-8)
    ];

    it.each(TABLE)('base %s, quantity %s, amount %s → %s', (base, quantity, amount, expected) => {
        expect(unitPriceFromAmount(quantity, amount, base)).toBe(expected);
    });

    it('a leading or trailing point is read as the decimal it is', () => {
        expect(unitPriceFromAmount('.5', '1', 1)).toBe('2');
        expect(unitPriceFromAmount('2.', '5.', 1)).toBe('2.5');
    });

    it('the result is plain text: no exponent, no trailing zero in the fraction, no point on an integer', () => {
        for (const [base, quantity, amount] of PRICE_PARITY.map(([b, q, a]) => [b, q, a] as const)) {
            const price = unitPriceFromAmount(quantity, amount, base);
            expect(price, `${amount} × ${base} / ${quantity}`).toMatch(/^(0|[1-9]\d*)(\.\d*[1-9])?$/);
        }
    });

    it('an exact quotient is kept whole, however many decimal places it has (DF-8)', () => {
        expect(unitPriceFromAmount('8192', '1', 1)).toBe('0.0001220703125'); // 13 decimal places, 10 significant digits
        expect(unitPriceFromAmount('8192', '3', 1)).toBe('0.0003662109375');
        expect(unitPriceFromAmount('16384', '1', 1)).toBe('0.00006103515625');
        expect(unitPriceFromAmount('2097152', '1', 1)).toBe('0.000000476837158203125'); // 1/2^21: exactly 15
    });

    describe('half-even at the 16th significant digit', () => {
        // n/2^21 = n × 5^21 × 10^-21 and 5^21 = 476837158203125: for n = 3, 5, 7, 9 the digits are 16, the last a 5: true ties.
        it.each([
            ['3', '0.00000143051147460938'], // …937|5, 7 is odd → up
            ['5', '0.00000238418579101562'], // …562|5, 2 is even → down
            ['7', '0.00000333786010742188'], // …187|5, 7 is odd → up
            ['9', '0.00000429153442382812'], // …812|5, 2 is even → down
        ])('amount %s over quantity 2097152 → %s', (amount, expected) => {
            expect(unitPriceFromAmount('2097152', amount, 1)).toBe(expected);
        });

        it('a base shifts the point, not the rounding rule', () => {
            expect(unitPriceFromAmount('2097152', '3', 100)).toBe('0.000143051147460938');
            expect(unitPriceFromAmount('2097152', '5', 100)).toBe('0.000238418579101562');
        });

        it('one digit past a tie is no tie: 1/2^23 ends …781|25 (down), 3/2^23 ends …343|75 (up)', () => {
            expect(unitPriceFromAmount('8388608', '1', 1)).toBe('0.000000119209289550781');
            expect(unitPriceFromAmount('8388608', '3', 1)).toBe('0.000000357627868652344');
        });
    });
});

describe('the round trip', () => {
    it('unit price → amount → unit price is the identity when the amount is exact', () => {
        const EXACT: Array<[number, string, string]> = [
            [1, '12', '83.4'],
            [1, '3', '0.1'],
            [100, '1000', '98.5'],
            [100, '10', '101.25'],
            [100, '7', '13.3'],
            [1000, '1', '0.5'],
            [1, '0.5', '2001.6'],
        ];
        for (const [base, quantity, price] of EXACT) {
            const amount = amountFromUnitPrice(quantity, price, base);
            expect(unitPriceFromAmount(quantity, amount, base), `${quantity} × ${price} / ${base} = ${amount}`).toBe(price);
        }
    });

    it('amount → unit price → amount: the amount comes back when the price is exact; a rounded price can move its 15th digit', () => {
        // [base, quantity, amount, unit price, amount back] — same generator as the parity tables, pasted as data. Both
        // values keep 15 significant digits, so the price is no longer finer than the amount (DF-8): its rounding error,
        // times quantity / base, can reach the amount's own 15th digit.
        const ROUND_TRIP: Array<[number, string, string, string, string]> = [
            [1, '12', '1000.8', '83.4', '1000.8'], // exact price
            [1, '8192', '3', '0.0003662109375', '3'], // exact price, 13 decimal places
            [100, '5', '8432.580964', '168651.61928', '8432.580964'], // exact price
            [1, '12', '1000.9', '83.4083333333333', '1000.9'], // rounded price, the error stays under half a step of the amount
            [1, '7', '1', '0.142857142857143', '1'], // 1.000000000000001 → 1
            [7, '13', '5', '2.69230769230769', '5'],
            [1, '3', '1', '0.333333333333333', '0.999999999999999'], // the price is short of a third by 3.3e-16, the amount back short of 1 by 1e-15: below 1 the 15th digit is finer
            [100, '3', '7', '233.333333333333', '6.99999999999999'],
            [1000, '803', '96132.304587', '119716.444068493', '96132.3045869999'], // amount's leading 9 against the price's 1
        ];
        for (const [base, quantity, amount, price, back] of ROUND_TRIP) {
            expect(unitPriceFromAmount(quantity, amount, base), `${amount} over ${quantity} on base ${base}`).toBe(price);
            expect(amountFromUnitPrice(quantity, price, base), `${quantity} × ${price} / ${base}`).toBe(back);
        }
    });
});

describe('parity with the backend (financial_math/trade_amount.py, Python Decimal, ROUND_HALF_EVEN at 15 significant digits)', () => {
    // [base, quantity, unit price, amount]: amount_from_unit_price, precision 80, then round_to_significant. Generated once, pasted as data.
    it.each(AMOUNT_PARITY)('base %s, quantity %s × price %s → %s', (base, quantity, price, expected) => {
        expect(amountFromUnitPrice(quantity, price, base)).toBe(expected);
    });
});

describe('parity with the backend: the unit price', () => {
    // [base, quantity, amount, unit price]: unit_price_from_amount, precision 80, then round_to_significant. Generated once, pasted as data.
    it.each(PRICE_PARITY)('base %s, quantity %s, amount %s → %s', (base, quantity, amount, expected) => {
        expect(unitPriceFromAmount(quantity, amount, base)).toBe(expected);
    });
});

// ---------------------------------------------------------------------------------------------------------------------
// What to calculate, and when not to
// ---------------------------------------------------------------------------------------------------------------------

describe('calculateTradeValue', () => {
    /** A state with both values filled, so a test names only what it changes. */
    function input(overrides: Partial<TradeAmountInput> = {}): TradeAmountInput {
        return {driver: 'amount', quoteBaseQuantity: 1, quantity: '12', amount: '1000.8', unitPrice: '83.4', ...overrides};
    }

    describe('what is calculated', () => {
        it('driver amount → the unit price: mode amount_to_price', () => {
            expect(calculateTradeValue(input({driver: 'amount'}))).toEqual({mode: 'amount_to_price', result: '83.4'});
        });

        it('driver unit_price → the amount: mode price_to_amount', () => {
            expect(calculateTradeValue(input({driver: 'unit_price'}))).toEqual({mode: 'price_to_amount', result: '1000.8'});
        });

        it('base 100 (a bond): the price is per 100 units, the amount is the quantity over the base times the price', () => {
            expect(calculateTradeValue(input({driver: 'unit_price', quoteBaseQuantity: 100, quantity: '1000', unitPrice: '98.5'}))).toEqual({mode: 'price_to_amount', result: '985'});
            expect(calculateTradeValue(input({driver: 'amount', quoteBaseQuantity: 100, quantity: '1000', amount: '985'}))).toEqual({mode: 'amount_to_price', result: '98.5'});
        });

        it('the value that does not drive is never looked at, even when it is no number', () => {
            expect(calculateTradeValue(input({driver: 'amount', unitPrice: 'abc'}))?.result).toBe('83.4');
            expect(calculateTradeValue(input({driver: 'unit_price', amount: ''}))?.result).toBe('1000.8');
        });

        it('a tiny result is kept whole, never cut to `0`: no decimal places cap (DF-8)', () => {
            expect(calculateTradeValue(input({driver: 'unit_price', quantity: '1', unitPrice: '0.0000001'}))).toEqual({mode: 'price_to_amount', result: '0.0000001'});
            expect(calculateTradeValue(input({driver: 'amount', quantity: '999999999999999', amount: '1'}))).toEqual({mode: 'amount_to_price', result: '0.000000000000001'});
        });

        it('every parity row that is inside the limits gives the corpus answer through the full entry point', () => {
            let calculated = 0;
            for (const [base, quantity, price, amount] of AMOUNT_PARITY) {
                const value = calculateTradeValue(input({driver: 'unit_price', quoteBaseQuantity: base, quantity, unitPrice: price}));
                if (value === null) continue; // past a limit the form refuses (e.g. 16 significant digits)
                calculated++;
                expect(value, `${quantity} × ${price} / ${base}`).toEqual({mode: 'price_to_amount', result: amount});
            }
            for (const [base, quantity, amount, price] of PRICE_PARITY) {
                const value = calculateTradeValue(input({driver: 'amount', quoteBaseQuantity: base, quantity, amount}));
                if (value === null) continue;
                calculated++;
                expect(value, `${amount} over ${quantity} on base ${base}`).toEqual({mode: 'amount_to_price', result: price});
            }
            expect(calculated, 'most of the corpus is inside the limits').toBeGreaterThan((AMOUNT_PARITY.length + PRICE_PARITY.length) * 0.8);
        });
    });

    describe('the quote base', () => {
        it('an asset that is not known (null or undefined) calculates nothing, for either driver', () => {
            for (const driver of DRIVERS) {
                expect(calculateTradeValue(input({driver, quoteBaseQuantity: null})), `null, ${driver}`).toBeNull();
                expect(calculateTradeValue(input({driver, quoteBaseQuantity: undefined})), `undefined, ${driver}`).toBeNull();
            }
        });

        it.each([0, -1, -100, 2.5, Number.NaN, Number.POSITIVE_INFINITY])('a base of %s counts as 1, the way the backend reads it', (base) => {
            const withOne = calculateTradeValue(input({driver: 'unit_price', quoteBaseQuantity: 1}));
            expect(withOne?.result).toBe('1000.8');
            expect(calculateTradeValue(input({driver: 'unit_price', quoteBaseQuantity: base})), `unit price, base ${base}`).toEqual(withOne);
            expect(calculateTradeValue(input({driver: 'amount', quoteBaseQuantity: base})), `amount, base ${base}`).toEqual(calculateTradeValue(input({driver: 'amount', quoteBaseQuantity: 1})));
        });

        it('the base changes the answer: same quantity and price, base 1 against base 100', () => {
            const one = calculateTradeValue(input({driver: 'unit_price', quoteBaseQuantity: 1}));
            const hundred = calculateTradeValue(input({driver: 'unit_price', quoteBaseQuantity: 100}));
            expect(one?.result).toBe('1000.8');
            expect(hundred?.result).toBe('10.008');
        });
    });

    describe('nothing to calculate → null', () => {
        const NOT_A_POSITIVE_DECIMAL = ['', ' ', '0', '0.0', '0.000000', '-0', '-1', '-0.5', 'abc', '1e3', '1,5', '.', '-', '+5', '1.2.3', '١٢'];

        it.each(NOT_A_POSITIVE_DECIMAL)('quantity %j → null for either driver', (quantity) => {
            for (const driver of DRIVERS) expect(calculateTradeValue(input({driver, quantity})), driver).toBeNull();
        });

        it.each(NOT_A_POSITIVE_DECIMAL)('driving amount %j → null', (amount) => {
            expect(calculateTradeValue(input({driver: 'amount', amount}))).toBeNull();
        });

        it.each(NOT_A_POSITIVE_DECIMAL)('driving unit price %j → null', (unitPrice) => {
            expect(calculateTradeValue(input({driver: 'unit_price', unitPrice}))).toBeNull();
        });
    });

    describe('past the limits the backend keeps → null; at the limit → calculated', () => {
        it('quantity: any number of decimal places passes (DF-8), 16 significant digits do not', () => {
            for (const driver of DRIVERS) {
                expect(calculateTradeValue(input({driver, quantity: '0.00000000001'})), `11 decimals, ${driver}`).not.toBeNull();
                expect(calculateTradeValue(input({driver, quantity: '0.000000000000000000001'})), `21 decimals, 1 digit, ${driver}`).not.toBeNull();
                expect(calculateTradeValue(input({driver, quantity: '0.1234567891234567'})), `16 significant digits, ${driver}`).toBeNull();
            }
        });

        it('amount: 7 decimals pass, 16 significant digits do not (trailing zeros are no digits)', () => {
            expect(calculateTradeValue(input({driver: 'amount', amount: '1000.123456'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'amount', amount: '1000.1234567'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'amount', amount: '1000.12345678901'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'amount', amount: '1000.123456789012'}))).toBeNull();
            expect(calculateTradeValue(input({driver: 'amount', amount: '1000.123456789010'}))).not.toBeNull();
        });

        it('unit price: 13 decimals pass, 16 significant digits do not', () => {
            expect(calculateTradeValue(input({driver: 'unit_price', unitPrice: '0.123456789012'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'unit_price', unitPrice: '0.1234567890123'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'unit_price', unitPrice: '0.1234567890123456'}))).toBeNull();
        });

        it('15 significant digits pass, 16 do not — for the quantity, the amount and the price', () => {
            expect(calculateTradeValue(input({driver: 'amount', quantity: '123456789012345'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'amount', quantity: '1234567890123456'}))).toBeNull();
            expect(calculateTradeValue(input({driver: 'amount', amount: '123456789.123456'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'amount', amount: '1234567890.123456'}))).toBeNull();
            expect(calculateTradeValue(input({driver: 'unit_price', unitPrice: '123456789012345'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'unit_price', unitPrice: '1234567890123456'}))).toBeNull();
        });

        it('the limit is on the value that drives: a long unit price is ignored while the amount drives', () => {
            expect(calculateTradeValue(input({driver: 'amount', unitPrice: '0.1234567890123456789'}))).not.toBeNull();
            expect(calculateTradeValue(input({driver: 'unit_price', amount: '1000.123456789012'}))).not.toBeNull();
        });
    });
});

/**
 * rowUnitPrice (W2-6) — the unit price a transactions row shows in its read-only «unit price» column, no form involved.
 *
 * The row stores a signed quantity and a signed cash amount (a BUY has a positive quantity and a negative cash, a SELL
 * the opposite): the price is the same positive number either way, so the function works on the ABSOLUTE values. It is
 * not a second formula: it answers what `calculateTradeValue({driver: 'amount', ...})` answers, so the column and the
 * form can never show two different prices for one trade. `null` is «nothing to show»: a blank, zero or non-number
 * quantity or amount, an asset whose quote base is not known, or a value past the limits the form refuses.
 */
describe('rowUnitPrice — the price a row shows, from its own quantity and cash', () => {
    const row = (quantity: string | null | undefined, amount: string | null | undefined, quoteBaseQuantity = 1) => rowUnitPrice({quantity, amount, quoteBaseQuantity});

    describe('what is shown', () => {
        it('a BUY: positive quantity, negative cash → a positive price', () => {
            expect(row('10', '-1000')).toBe('100');
        });

        it('a SELL: negative quantity, positive cash → the same kind of positive price', () => {
            expect(row('-3', '450.3')).toBe('150.1');
        });

        it('a bond quoted on base 100: price per 100 nominal', () => {
            expect(row('5000', '4950', 100)).toBe('99');
            expect(row('-5000', '4950', 100)).toBe('99');
        });

        it('the sign of either side is irrelevant: all four combinations give one answer', () => {
            const answers = [row('10', '1000'), row('-10', '1000'), row('10', '-1000'), row('-10', '-1000')];
            expect(answers).toEqual(['100', '100', '100', '100']);
        });

        it('rounds half-even at the 15th significant digit: a third, two thirds', () => {
            expect(row('3', '1')).toBe('0.333333333333333');
            expect(row('3', '2')).toBe('0.666666666666667');
            expect(row('-3', '-2')).toBe('0.666666666666667');
        });

        it('rounds a tie half-even: down to an even digit, up to an even digit', () => {
            // 5/2^21 = 0.000002384185791015625 → ...562 (the 15th digit, 2, is even); 3/2^21 = 0.000001430511474609375 → ...938 (7 is odd, goes up).
            expect(row('2097152', '5')).toBe('0.00000238418579101562');
            expect(row('2097152', '3')).toBe('0.00000143051147460938');
            expect(row('-2097152', '3')).toBe('0.00000143051147460938');
        });

        it('an exact price is kept whole: 1/8192 has 13 decimal places, 10 significant digits (DF-8)', () => {
            expect(row('8192', '1')).toBe('0.0001220703125');
            expect(row('-8192', '3')).toBe('0.0003662109375');
        });

        it('plain decimal text: no exponent, no trailing zeros in the fraction', () => {
            expect(row('0.0000000001', '1')).toBe('10000000000');
            expect(row('4', '10')).toBe('2.5');
            expect(row('1', '0.000001')).toBe('0.000001');
        });
    });

    describe('nothing to show → null', () => {
        it('a blank, null or undefined quantity or amount', () => {
            expect(row('', '100')).toBeNull();
            expect(row('10', '')).toBeNull();
            expect(row(null, '100')).toBeNull();
            expect(row('10', null)).toBeNull();
            expect(row(undefined, '100')).toBeNull();
            expect(row('10', undefined)).toBeNull();
        });

        it('a zero quantity or amount, however it is written', () => {
            for (const zero of ['0', '0.00', '-0', '0.000000']) {
                expect(row(zero, '100'), `quantity ${zero}`).toBeNull();
                expect(row('10', zero), `amount ${zero}`).toBeNull();
            }
        });

        it('a text that is not a number', () => {
            for (const junk of ['abc', '1e3', '--5', '1,5', '5 0', '.', '-']) {
                expect(row(junk, '100'), `quantity ${junk}`).toBeNull();
                expect(row('10', junk), `amount ${junk}`).toBeNull();
            }
        });

        it('an asset whose quote base is not known', () => {
            expect(rowUnitPrice({quantity: '10', amount: '1000', quoteBaseQuantity: null})).toBeNull();
            expect(rowUnitPrice({quantity: '10', amount: '1000', quoteBaseQuantity: undefined})).toBeNull();
            expect(rowUnitPrice({quantity: '10', amount: '1000', quoteBaseQuantity: 1}), 'control: the same row with a known base').toBe('100');
        });
    });

    describe('past the limits the form refuses → null; at the limit → a price', () => {
        it('quantity: 11 decimals pass (DF-8), 16 significant digits do not', () => {
            expect(row('0.1234567891', '100')).not.toBeNull();
            expect(row('0.12345678911', '100')).not.toBeNull();
            expect(row('-0.12345678911', '100')).not.toBeNull();
            expect(row('0.1234567891123456', '100')).toBeNull();
            expect(row('-0.1234567891123456', '100')).toBeNull();
        });

        it('amount: 7 decimals pass (DF-8), 16 significant digits do not', () => {
            expect(row('10', '1000.123456')).not.toBeNull();
            expect(row('10', '1000.1234567')).not.toBeNull();
            expect(row('10', '-1000.1234567')).not.toBeNull();
            expect(row('10', '1000.123456789012')).toBeNull();
            expect(row('10', '-1000.123456789012')).toBeNull();
        });

        it('15 significant digits pass, 16 do not — for the quantity and the amount', () => {
            expect(row('123456789012345', '100')).not.toBeNull();
            expect(row('1234567890123456', '100')).toBeNull();
            expect(row('10', '123456789.123456')).not.toBeNull();
            expect(row('10', '1234567890.123456')).toBeNull();
            expect(row('-1234567890123456', '100')).toBeNull();
        });
    });

    describe('one formula: it agrees with the form', () => {
        const FORM_CASES: Array<[number, string, string]> = [
            [1, '10', '1000'],
            [1, '3', '1'],
            [100, '5000', '4950'],
            [7, '13', '5'],
            [1000, '323', '7907.924034'],
            [1, '0.5', '1000.8'],
        ];

        it.each(FORM_CASES)('base %s, quantity %s, amount %s → the amount-driven price of the form', (base, quantity, amount) => {
            const form = calculateTradeValue({driver: 'amount', quoteBaseQuantity: base, quantity, amount, unitPrice: ''});
            expect(form?.mode).toBe('amount_to_price');
            expect(row(quantity, amount, base)).toBe(form?.result);
            expect(row(`-${quantity}`, amount, base), 'a SELL').toBe(form?.result);
            expect(row(quantity, `-${amount}`, base), 'a BUY').toBe(form?.result);
        });

        it("the whole parity corpus: the form's answer where it has one, null where it refuses", () => {
            let calculated = 0;
            for (const [base, quantity, amount, price] of PRICE_PARITY) {
                const form = calculateTradeValue({driver: 'amount', quoteBaseQuantity: base, quantity, amount, unitPrice: ''});
                const shown = row(quantity, `-${amount}`, base);
                if (form === null) {
                    expect(shown, `${amount} × ${base} / ${quantity} is past the limits`).toBeNull();
                } else {
                    calculated++;
                    expect(shown, `${amount} × ${base} / ${quantity}`).toBe(price);
                }
            }
            expect(calculated, 'most of the corpus is inside the limits').toBeGreaterThan(PRICE_PARITY.length * 0.8);
        });
    });
});

// ── Linked charges (66 F1): «Addebito totale» / «Netto incassato», a read-only result line ──────────────────────────────────

describe('tradeTotalWithCharges: the total of a parent and its linked charges, per currency', () => {
    const eur = (amount: string): CashLine => ({amount, currency: 'EUR'});
    const usd = (amount: string): CashLine => ({amount, currency: 'USD'});

    describe('cash going out (BUY, WITHDRAWAL): the trade plus the charges', () => {
        it('a BUY of 100 EUR with a FEE of 5 and a TAX of 2 charges 107', () => {
            expect(tradeTotalWithCharges('out', eur('100'), [eur('5'), eur('2')])).toEqual([{currency: 'EUR', amount: '107'}]);
        });

        it('another fee of 1.50 gives 108.5, with no trailing zero', () => {
            expect(tradeTotalWithCharges('out', eur('100'), [eur('5'), eur('2'), eur('1.50')])).toEqual([{currency: 'EUR', amount: '108.5'}]);
        });

        it('a charge in another currency stays apart: BUY 100 USD + FEE 5 EUR', () => {
            expect(tradeTotalWithCharges('out', usd('100'), [eur('5')])).toEqual([
                {currency: 'USD', amount: '100'},
                {currency: 'EUR', amount: '5'},
            ]);
        });
    });

    describe('cash coming in (SELL, DIVIDEND, INTEREST, DEPOSIT): the trade minus the charges', () => {
        it('a SELL of 100 EUR with a FEE of 5 nets 95', () => {
            expect(tradeTotalWithCharges('in', eur('100'), [eur('5')])).toEqual([{currency: 'EUR', amount: '95'}]);
        });

        it('charges larger than the trade give a negative net as plain text: SELL 3 with FEE 5 is -2', () => {
            expect(tradeTotalWithCharges('in', eur('3'), [eur('5')])).toEqual([{currency: 'EUR', amount: '-2'}]);
        });

        it('a currency only the charges use is subtracted: SELL 100 USD + FEE 5 EUR + TAX 1 USD', () => {
            expect(tradeTotalWithCharges('in', usd('100'), [eur('5'), usd('1')])).toEqual([
                {currency: 'USD', amount: '99'},
                {currency: 'EUR', amount: '-5'},
            ]);
        });

        it('a zero trade is fine: only the charges remain', () => {
            expect(tradeTotalWithCharges('in', eur('0'), [eur('5')])).toEqual([{currency: 'EUR', amount: '-5'}]);
            expect(tradeTotalWithCharges('out', eur('0'), [eur('5')])).toEqual([{currency: 'EUR', amount: '5'}]);
        });
    });

    describe('what the result looks like', () => {
        it('with no charges it is the trade amount itself, in both directions', () => {
            expect(tradeTotalWithCharges('out', eur('100'), [])).toEqual([{currency: 'EUR', amount: '100'}]);
            expect(tradeTotalWithCharges('in', eur('100.50'), [])).toEqual([{currency: 'EUR', amount: '100.5'}]);
        });

        it('the trade currency comes first, then the others in order of first appearance among the charges', () => {
            const out = tradeTotalWithCharges('out', {amount: '10', currency: 'CHF'}, [usd('1'), eur('2'), usd('3'), {amount: '4', currency: 'GBP'}]);
            expect(out).toEqual([
                {currency: 'CHF', amount: '10'},
                {currency: 'USD', amount: '4'},
                {currency: 'EUR', amount: '2'},
                {currency: 'GBP', amount: '4'},
            ]);
        });

        it('one entry per currency, never a sum across currencies', () => {
            const out = tradeTotalWithCharges('out', eur('100'), [usd('5'), eur('1'), usd('2')]);
            expect(out?.map((l) => l.currency)).toEqual(['EUR', 'USD']);
            expect(out?.map((l) => l.amount)).toEqual(['101', '7']);
        });

        it('a zero result is "0", not "0.00" or "-0"', () => {
            expect(tradeTotalWithCharges('in', eur('5'), [eur('5')])).toEqual([{currency: 'EUR', amount: '0'}]);
        });
    });

    describe('exact decimal arithmetic', () => {
        it('0.1 + 0.2 is exactly 0.3', () => {
            expect(tradeTotalWithCharges('out', eur('0.1'), [eur('0.2')])).toEqual([{currency: 'EUR', amount: '0.3'}]);
        });

        it('6-decimal values are exact: 0.000001 + 0.000002 = 0.000003, with no exponent', () => {
            expect(tradeTotalWithCharges('out', eur('0.000001'), [eur('0.000002')])).toEqual([{currency: 'EUR', amount: '0.000003'}]);
            expect(tradeTotalWithCharges('in', eur('0.000003'), [eur('0.000002')])).toEqual([{currency: 'EUR', amount: '0.000001'}]);
        });

        it('more than 6 decimals are summed exactly: no decimal places cap (DF-8)', () => {
            expect(tradeTotalWithCharges('out', eur('0.0000001'), [])).toEqual([{currency: 'EUR', amount: '0.0000001'}]);
            expect(tradeTotalWithCharges('out', eur('100'), [eur('0.0000001')])).toEqual([{currency: 'EUR', amount: '100.0000001'}]);
            expect(tradeTotalWithCharges('in', eur('100'), [eur('0.0000001')])).toEqual([{currency: 'EUR', amount: '99.9999999'}]);
        });

        it('15 significant digits are exact', () => {
            expect(tradeTotalWithCharges('out', eur('123456789.123456'), [eur('0.000001')])).toEqual([{currency: 'EUR', amount: '123456789.123457'}]);
            expect(tradeTotalWithCharges('in', eur('999999999999999'), [eur('1')])).toEqual([{currency: 'EUR', amount: '999999999999998'}]);
        });
    });

    describe('signs and blanks', () => {
        it('a leading "-" or "+" is ignored: the sign stored is the type\'s, not the user\'s', () => {
            expect(tradeTotalWithCharges('out', eur('-100'), [eur('-5'), eur('+2')])).toEqual([{currency: 'EUR', amount: '107'}]);
            expect(tradeTotalWithCharges('in', eur('+100'), [eur('-5')])).toEqual([{currency: 'EUR', amount: '95'}]);
        });

        it('a blank charge (a row just added, not typed yet) is skipped, even without a currency', () => {
            expect(tradeTotalWithCharges('out', eur('100'), [eur(''), eur('   '), {amount: '', currency: null}, eur('5')])).toEqual([{currency: 'EUR', amount: '105'}]);
        });

        it('a blank charge in a new currency does not add an entry', () => {
            expect(tradeTotalWithCharges('out', eur('100'), [usd('')])).toEqual([{currency: 'EUR', amount: '100'}]);
        });
    });

    describe('nothing to show: null', () => {
        it('the trade amount is blank', () => {
            expect(tradeTotalWithCharges('out', eur(''), [eur('5')])).toBeNull();
            expect(tradeTotalWithCharges('in', eur('  '), [])).toBeNull();
        });

        it('a locale text is not canonical: a decimal comma or a thousands space → null, never a throw', () => {
            expect(tradeTotalWithCharges('out', eur('5,5'), [])).toBeNull();
            expect(tradeTotalWithCharges('out', eur('1 000'), [])).toBeNull();
            expect(tradeTotalWithCharges('in', eur('100'), [eur('5,5')])).toBeNull();
            expect(tradeTotalWithCharges('in', eur('100'), [eur('1 000')])).toBeNull();
        });

        it('the trade amount is not a decimal', () => {
            expect(tradeTotalWithCharges('out', eur('abc'), [])).toBeNull();
            expect(tradeTotalWithCharges('out', eur('1e3'), [])).toBeNull();
        });

        it('a charge amount is not a decimal', () => {
            expect(tradeTotalWithCharges('out', eur('100'), [eur('abc')])).toBeNull();
            expect(tradeTotalWithCharges('in', eur('100'), [eur('5'), eur('1.2.3')])).toBeNull();
        });

        it('an amount has more than 15 significant digits', () => {
            expect(tradeTotalWithCharges('out', eur('1234567890123456'), [])).toBeNull();
            expect(tradeTotalWithCharges('out', eur('100'), [eur('1234567890.123456')])).toBeNull();
        });

        it('the trade has no currency', () => {
            expect(tradeTotalWithCharges('out', {amount: '100', currency: null}, [eur('5')])).toBeNull();
            expect(tradeTotalWithCharges('out', {amount: '100', currency: undefined}, [])).toBeNull();
            expect(tradeTotalWithCharges('in', {amount: '100', currency: ''}, [])).toBeNull();
        });

        it('a charge that counts has no currency', () => {
            expect(tradeTotalWithCharges('out', eur('100'), [{amount: '5', currency: null}])).toBeNull();
            expect(tradeTotalWithCharges('in', eur('100'), [eur('5'), {amount: '2', currency: undefined}])).toBeNull();
        });
    });
});

describe('cost basis typed as a total (perUnitFromTotal / totalFromPerUnit)', () => {
    it.each([
        ['3', '100', '33.3333333333333'],
        ['3', '10000', '3333.33333333333'],
        ['7', '123456789.123456', '17636684.1604937'],
        ['8', '0.000001', '0.000000125'],
        ['3', '0', '0'],
        ['-4', '-100', '-25'],
        ['3', '2999999999999999', '1000000000000000'],
    ])('%s units for %s: %s per unit, at 15 significant digits', (quantity, total, expected) => {
        expect(perUnitFromTotal(quantity, total)).toBe(expected);
    });

    it.each([
        ['3', '3333.33333333333', '9999.99999999999'],
        ['7', '17636684.1604937', '123456789.123456'],
        ['3', '33.3333333333333', '99.9999999999999'],
        ['-3', '-2.5', '-7.5'],
    ])('%s units at %s each: a total of %s, at 15 significant digits', (quantity, perUnit, expected) => {
        expect(totalFromPerUnit(quantity, perUnit)).toBe(expected);
    });

    it.each(['', '0', '0.000', 'abc', '1e3'])('nothing to calculate with the quantity «%s»', (quantity) => {
        expect(perUnitFromTotal(quantity, '100')).toBeNull();
        expect(totalFromPerUnit(quantity, '100')).toBeNull();
    });

    it.each(['', '-', 'abc', '1e3'])('nothing to calculate with the amount «%s»', (amount) => {
        expect(perUnitFromTotal('3', amount)).toBeNull();
        expect(totalFromPerUnit('3', amount)).toBeNull();
    });
});
