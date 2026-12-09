import {afterAll, beforeAll, beforeEach, describe, expect, it} from 'vitest';

import {getClientSessionUserId, transitionClientSession} from '$lib/stores/app/clientSession';

import {currentPricesChanged, forgetCurrentPrices} from './currentPriceChange';

/**
 * `POST /api/v1/assets/prices/current` answers every 60 s while the Dashboard is open. The portfolio bus used to take
 * each answer as a write; `currentPricesChanged` makes it count only when a number moved, by comparing the answer with
 * the last quote seen for each asset. The map it keeps is the whole state: these cases drive it through its API only.
 */

type Entry = Record<string, unknown>;

/** A live quote of the answer (`results[]` entry), `provider:*` by default. */
function quote(assetId: number, value: string | number | null, asOf: string | null = '2026-12-04', extra: Entry = {}): Entry {
    return {asset_id: assetId, value, currency: 'USD', as_of_date: asOf, source: 'provider:mockprov', ...extra};
}

/** The whole answer around a list of entries. */
function answer(...results: Entry[]) {
    return {results, success_count: results.length, errors: []};
}

describe('currentPricesChanged: the last quote seen decides', () => {
    beforeEach(() => forgetCurrentPrices());

    it('counts the first quote of an asset as a change (first fetch)', () => {
        expect(currentPricesChanged(answer(quote(6, '101.5')))).toBe(true);
    });

    it('does not count the same value and the same date again', () => {
        currentPricesChanged(answer(quote(6, '101.5', '2026-12-04')));

        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-04')))).toBe(false);
        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-04'))), 'and the repetition does not wear the memory out').toBe(false);
    });

    it('counts another value on the same date as a change, and remembers it', () => {
        currentPricesChanged(answer(quote(6, '101.5', '2026-12-04')));

        expect(currentPricesChanged(answer(quote(6, '102.0', '2026-12-04')))).toBe(true);
        expect(currentPricesChanged(answer(quote(6, '102.0', '2026-12-04'))), 'the new value is the one compared next').toBe(false);
    });

    it('counts a new date with the same value as a change (the weekend case ends on Monday)', () => {
        currentPricesChanged(answer(quote(6, '101.5', '2026-12-04')));

        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-07')))).toBe(true);
        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-07')))).toBe(false);
    });

    it('does not count the weekend: Friday value and Friday date answered again by the provider', () => {
        const FRIDAY = '2026-12-04';
        expect(currentPricesChanged(answer(quote(6, '101.5', FRIDAY, {source: 'provider:yfinance'})))).toBe(true);

        for (let round = 0; round < 3; round += 1) {
            expect(currentPricesChanged(answer(quote(6, '101.5', FRIDAY, {source: 'provider:yfinance'}))), `Saturday-Sunday round ${round + 1}`).toBe(false);
        }
    });

    it('compares numbers, not strings: 142.50 and 142.5 are the same value', () => {
        currentPricesChanged(answer(quote(2, '142.50')));

        expect(currentPricesChanged(answer(quote(2, '142.5')))).toBe(false);
        expect(currentPricesChanged(answer(quote(2, 142.5))), 'a JSON number too').toBe(false);
        expect(currentPricesChanged(answer(quote(2, '142.51')))).toBe(true);
    });

    it('takes a missing as_of_date as null, and a null against a date as a change both ways', () => {
        const {as_of_date: _asOf, ...undated} = quote(3, '10');
        expect(currentPricesChanged(answer(undated))).toBe(true);

        expect(currentPricesChanged(answer(quote(3, '10', null))), 'absent and null are the same thing').toBe(false);
        expect(currentPricesChanged(answer(quote(3, '10', '2026-12-04'))), 'null then a date').toBe(true);
        expect(currentPricesChanged(answer(quote(3, '10', null))), 'a date then null').toBe(true);
    });

    it('takes a source that is null, absent or not db:* as a quotation', () => {
        const noSource = quote(4, '5');
        delete noSource.source;

        expect(currentPricesChanged(answer(noSource))).toBe(true);
        expect(currentPricesChanged(answer(quote(4, '5', '2026-12-04', {source: null}))), 'null source is a quote, same value and date: no change').toBe(false);
        expect(currentPricesChanged(answer(quote(4, '6', '2026-12-04', {source: null}))), 'and a null source can move the number').toBe(true);
        expect(currentPricesChanged(answer(quote(4, '7', '2026-12-04', {source: 'manual'}))), 'any other source too').toBe(true);
    });

    it('counts a value of 0 as a quote (zero is not missing)', () => {
        expect(currentPricesChanged(answer(quote(8, 0)))).toBe(true);
        expect(currentPricesChanged(answer(quote(8, '0')))).toBe(false);
        expect(currentPricesChanged(answer(quote(8, '0.01')))).toBe(true);
    });

    it('keeps each asset apart: the same value on two assets is two memories', () => {
        expect(currentPricesChanged(answer(quote(1, '10')))).toBe(true);
        expect(currentPricesChanged(answer(quote(2, '10'))), 'asset 2 was never seen').toBe(true);
        expect(currentPricesChanged(answer(quote(1, '10'), quote(2, '10')))).toBe(false);
    });
});

describe('currentPricesChanged: an entry that is not a quotation is ignored, and does not touch the memory', () => {
    beforeEach(() => forgetCurrentPrices());

    it('does not count an entry with an error, a null value or a RATE_LIMITED code, not even the first', () => {
        expect(currentPricesChanged(answer({asset_id: 6, value: null, currency: null, as_of_date: null, source: null, error: 'No price data available'}))).toBe(false);
        expect(currentPricesChanged(answer(quote(6, null)))).toBe(false);
        expect(currentPricesChanged(answer({asset_id: 6, value: null, error: 'slow down', error_code: 'RATE_LIMITED'}))).toBe(false);
    });

    it('does not count an entry that carries an error or an error_code even when it also carries a number (rule 2 as stated)', () => {
        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-04', {error: 'partial'}))), 'an entry that carries an error is not a quote even with a value').toBe(false);
        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-04', {error_code: 'RATE_LIMITED'})))).toBe(false);
    });

    it('does not count a value that is not a finite number', () => {
        for (const value of ['abc', 'NaN', 'Infinity', '-Infinity', {}]) {
            expect(currentPricesChanged(answer(quote(7, value as unknown as string))), `value ${JSON.stringify(value)}`).toBe(false);
        }
    });

    it('lets a RATE_LIMITED round in the middle leave the stored quote as it was', () => {
        currentPricesChanged(answer(quote(6, '101.5', '2026-12-04')));

        expect(currentPricesChanged(answer({asset_id: 6, value: null, error: 'slow down', error_code: 'RATE_LIMITED'}))).toBe(false);
        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-04'))), 'the quote before is still the one compared').toBe(false);
        expect(currentPricesChanged(answer(quote(6, '101.6', '2026-12-04')))).toBe(true);
    });

    it('does not count db:last_known after a provider quote, equal or different, and leaves the memory on the provider quote', () => {
        currentPricesChanged(answer(quote(6, '101.5', '2026-12-04')));

        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-04', {source: 'db:last_known'}))), 'equal').toBe(false);
        expect(currentPricesChanged(answer(quote(6, '99', '2026-11-20', {source: 'db:last_known'}))), 'different value and date').toBe(false);
        expect(currentPricesChanged(answer(quote(6, '101.5', '2026-12-04'))), 'the provider quote of before is still the memory').toBe(false);
    });

    it('does not count db:last_known as the first view of an asset, and the first provider quote after it counts', () => {
        expect(currentPricesChanged(answer(quote(9, '55', '2026-12-04', {source: 'db:last_known'})))).toBe(false);
        expect(currentPricesChanged(answer(quote(9, '55', '2026-12-04', {source: 'db:last_known'}))), 'again').toBe(false);

        expect(currentPricesChanged(answer(quote(9, '55', '2026-12-04'))), 'the memory was never written by db:*: this is the first view').toBe(true);
    });

    it('takes every source that starts with db: as a database answer', () => {
        currentPricesChanged(answer(quote(6, '1', '2026-12-04')));

        expect(currentPricesChanged(answer(quote(6, '2', '2026-12-05', {source: 'db:price_history'})))).toBe(false);
        expect(currentPricesChanged(answer(quote(6, '1', '2026-12-04'))), 'the memory is still the provider quote').toBe(false);
    });

    it('leaves the ignored entries of a mixed answer out while the quotations of it count', () => {
        currentPricesChanged(answer(quote(1, '10'), quote(2, '20')));

        const mixed = answer(quote(1, '10'), {asset_id: 2, value: null, error: 'x', error_code: 'RATE_LIMITED'}, quote(3, '30', '2026-12-04', {source: 'db:last_known'}));
        expect(currentPricesChanged(mixed), 'no quotation moved and the others are ignored').toBe(false);
        expect(currentPricesChanged(answer(quote(2, '20'))), 'asset 2 memory untouched by its error entry').toBe(false);
        expect(currentPricesChanged(answer(quote(3, '30'))), 'asset 3 was only seen as db:last_known: first view').toBe(true);
    });
});

describe('currentPricesChanged: a whole answer', () => {
    beforeEach(() => forgetCurrentPrices());

    it('is a change when at least one of two assets changed, and the one that did not stays equal', () => {
        currentPricesChanged(answer(quote(1, '10'), quote(2, '20')));

        expect(currentPricesChanged(answer(quote(1, '10'), quote(2, '21')))).toBe(true);
        expect(currentPricesChanged(answer(quote(1, '10'), quote(2, '21')))).toBe(false);
    });

    it('is a change when the first entry changed and the second did not, and the other way round', () => {
        currentPricesChanged(answer(quote(1, '10'), quote(2, '20')));

        expect(currentPricesChanged(answer(quote(1, '11'), quote(2, '20')))).toBe(true);
        expect(currentPricesChanged(answer(quote(1, '11'), quote(2, '21')))).toBe(true);
        expect(currentPricesChanged(answer(quote(1, '11'), quote(2, '22')))).toBe(true);
    });

    it('records every counted entry, it does not stop at the first change', () => {
        currentPricesChanged(answer(quote(1, '10'), quote(2, '20'), quote(3, '30')));

        expect(currentPricesChanged(answer(quote(1, '11'), quote(2, '21'), quote(3, '31')))).toBe(true);
        expect(currentPricesChanged(answer(quote(1, '11'), quote(2, '21'), quote(3, '31'))), 'all three new values were remembered, not only the first').toBe(false);
    });

    it('records the entries after a change in the same answer even when the first entry is new', () => {
        expect(currentPricesChanged(answer(quote(1, '10'), quote(2, '20')))).toBe(true);

        expect(currentPricesChanged(answer(quote(2, '20'))), 'asset 2 came after a changed entry and was remembered').toBe(false);
    });

    it('takes the last of a repeated asset id as the quote that stays, and counts a change if any of them changed', () => {
        currentPricesChanged(answer(quote(1, '10')));

        expect(currentPricesChanged(answer(quote(1, '10'), quote(1, '11'))), 'the second entry for the same asset moved the number').toBe(true);
        expect(currentPricesChanged(answer(quote(1, '11'))), 'the last one is the memory').toBe(false);
        expect(currentPricesChanged(answer(quote(1, '11'), quote(1, '11')))).toBe(false);
    });

    it('is false for an empty list and for a list of ignored entries only', () => {
        expect(currentPricesChanged(answer())).toBe(false);
        expect(currentPricesChanged({results: [], success_count: 0, errors: []})).toBe(false);
        expect(currentPricesChanged(answer({asset_id: 1, value: null, error: 'x'}, quote(2, '5', '2026-12-04', {source: 'db:last_known'})))).toBe(false);
        expect(currentPricesChanged(answer(quote(1, '5'))), 'and none of them was remembered').toBe(true);
    });
});

describe('currentPricesChanged: an answer it cannot read counts as a write and touches nothing', () => {
    beforeEach(() => forgetCurrentPrices());

    it.each([
        ['undefined', undefined],
        ['null', null],
        ['a string', 'ok'],
        ['a number', 42],
        ['an object without results', {success_count: 1}],
        ['results that is not an array', {results: 'x'}],
        ['results that is null', {results: null}],
        ['results that is an object', {results: {asset_id: 1}}],
        ['an array as the body', [quote(1, '10')]],
    ])('is true for %s', (_name, body) => {
        expect(currentPricesChanged(body)).toBe(true);
        expect(currentPricesChanged(body), 'and it stays true: nothing was remembered from it').toBe(true);
    });

    it('does not touch the map: the quotes seen before are still compared after it', () => {
        currentPricesChanged(answer(quote(1, '10')));

        expect(currentPricesChanged(null)).toBe(true);
        expect(currentPricesChanged({results: 'x'})).toBe(true);
        expect(currentPricesChanged(answer(quote(1, '10'))), 'asset 1 was not forgotten by the unreadable answers').toBe(false);
    });

    it('does not take a bad entry inside a list for an unreadable answer', () => {
        expect(currentPricesChanged({results: [null, 'x', 5, {}]}), 'entries that are not quotes are ignored: the list is readable').toBe(false);
    });
});

describe('forgetCurrentPrices and the session', () => {
    const previousSession = getClientSessionUserId();
    let session = 0;
    const newSession = () => transitionClientSession(`alloc2-current-prices-${(session += 1)}`);

    beforeAll(() => {
        // The first transition of a runtime only sets the identity: the resetters run from the second on.
        newSession();
    });
    afterAll(() => {
        transitionClientSession(previousSession);
    });
    beforeEach(() => forgetCurrentPrices());

    it('forgetCurrentPrices empties the map: the same answer counts again', () => {
        currentPricesChanged(answer(quote(1, '10')));
        expect(currentPricesChanged(answer(quote(1, '10')))).toBe(false);

        forgetCurrentPrices();

        expect(currentPricesChanged(answer(quote(1, '10')))).toBe(true);
    });

    it('forgetCurrentPrices on an empty map does nothing wrong', () => {
        forgetCurrentPrices();
        forgetCurrentPrices();

        expect(currentPricesChanged(answer(quote(1, '10')))).toBe(true);
    });

    it('a change of account empties the map: the answer after counts again, and then stops counting', () => {
        currentPricesChanged(answer(quote(1, '10'), quote(2, '20')));
        expect(currentPricesChanged(answer(quote(1, '10'), quote(2, '20'))), 'precondition: the quotes are remembered').toBe(false);

        expect(newSession(), 'precondition: the account really changed').toBe(true);

        expect(currentPricesChanged(answer(quote(1, '10'), quote(2, '20'))), 'another account must not inherit what the first one saw').toBe(true);
        expect(currentPricesChanged(answer(quote(1, '10'), quote(2, '20')))).toBe(false);
    });

    it('a logout (null user) empties the map too', () => {
        currentPricesChanged(answer(quote(1, '10')));

        transitionClientSession(null);

        expect(currentPricesChanged(answer(quote(1, '10')))).toBe(true);
        newSession();
    });

    it('the same account again is not a change of account: the map stays', () => {
        currentPricesChanged(answer(quote(1, '10')));

        expect(transitionClientSession(getClientSessionUserId()), 'precondition: same account is not a transition').toBe(false);

        expect(currentPricesChanged(answer(quote(1, '10')))).toBe(false);
    });
});
