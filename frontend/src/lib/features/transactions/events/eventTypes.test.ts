import {beforeAll, describe, it, expect, vi} from 'vitest';
import {SERVER_TYPES_ANSWER} from '$test/serverEventTypes';

const mocks = vi.hoisted(() => ({typesCall: vi.fn()}));
vi.mock('$lib/api', () => ({zodiosApi: {get_transaction_types_api_v1_transactions_types_get: mocks.typesCall}}));

import {ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';
import {getEventTypeOptions, EVENT_TYPES_ALL, eventTypesForTx, defaultEventTypeForTx} from './eventTypes';

/**
 * `getEventTypeEmoji` reads a module cache that is empty in a unit run, so it
 * returns the '📌' fallback for every type. We assert on structure, not on the
 * specific glyph — the emoji source is a store, tested elsewhere.
 */
describe('getEventTypeOptions', () => {
    it('builds one option per type for all five when no filter is given', () => {
        const t = (key: string) => key; // key echo → non-empty labels/tooltips
        const opts = getEventTypeOptions(t);
        expect(opts.map((o) => o.value)).toEqual([...EVENT_TYPES_ALL]);
        // Every option is fully populated with a docs path from the internal map.
        for (const o of opts) {
            expect(o.docsPath).toMatch(/asset-events\//);
            expect(o.emoji.length).toBeGreaterThan(0);
        }
    });

    it('honours an explicit filter', () => {
        const t = (key: string) => key;
        const opts = getEventTypeOptions(t, ['DIVIDEND', 'INTEREST']);
        expect(opts.map((o) => o.value)).toEqual(['DIVIDEND', 'INTEREST']);
    });

    it('uses the i18n label and tooltip when translation returns a non-empty string', () => {
        const t = (key: string) => (key.includes('eventTypeTooltip') ? 'A tooltip' : 'A label');
        const [opt] = getEventTypeOptions(t, ['DIVIDEND']);
        expect(opt.label).toBe('A label');
        expect(opt.tooltip).toBe('A tooltip');
    });

    it('falls back to a de-underscored type name when the label translation is empty', () => {
        const t = () => ''; // empty → both `|| type.replace` and `|| undefined` branches
        const [opt] = getEventTypeOptions(t, ['PRICE_ADJUSTMENT']);
        expect(opt.label).toBe('PRICE ADJUSTMENT');
        expect(opt.tooltip).toBeUndefined();
    });

    it('leaves docsPath undefined for a type absent from the docs map', () => {
        const t = (key: string) => key;
        const [opt] = getEventTypeOptions(t, ['NOT_A_REAL_TYPE']);
        expect(opt.docsPath).toBeUndefined();
        expect(opt.value).toBe('NOT_A_REAL_TYPE');
    });
});

/**
 * Which event types a transaction type can link is the server's table (`EventTypeMetadata.compatible_tx_types`, from
 * `GET /transactions/types`), read the other way: no copy of it lives here. Before the table is loaded nothing is offered.
 */
describe('the event types a transaction type can link', () => {
    it('offers nothing, and starts on a dividend, before the table is loaded', () => {
        expect([...eventTypesForTx('ADJUSTMENT')]).toEqual([]);
        expect(defaultEventTypeForTx('ADJUSTMENT')).toBe('DIVIDEND');
    });

    describe('with the server table loaded', () => {
        beforeAll(async () => {
            mocks.typesCall.mockResolvedValue(structuredClone(SERVER_TYPES_ANSWER));
            await ensureTypesLoaded();
        });

        it.each([
            ['DIVIDEND', ['DIVIDEND']],
            ['INTEREST', ['INTEREST', 'MATURITY_SETTLEMENT']],
            ['ADJUSTMENT', ['SPLIT', 'PRICE_ADJUSTMENT']],
        ])('%s offers %j, in the server order', (txType, expected) => {
            expect([...eventTypesForTx(txType)]).toEqual(expected);
        });

        it.each(['BUY', 'SELL', 'DEPOSIT', 'TRANSFER', ''])('%j offers no event', (txType) => {
            expect([...eventTypesForTx(txType)]).toEqual([]);
        });

        it.each([
            ['ADJUSTMENT', 'SPLIT'],
            ['INTEREST', 'INTEREST'],
            ['DIVIDEND', 'DIVIDEND'],
            ['BUY', 'DIVIDEND'],
            ['', 'DIVIDEND'],
        ])('%j starts on %s', (txType, expected) => {
            expect(defaultEventTypeForTx(txType)).toBe(expected);
        });

        it('the default is always one of the types on offer for that row', () => {
            for (const txType of ['ADJUSTMENT', 'INTEREST', 'DIVIDEND']) {
                expect(eventTypesForTx(txType)).toContain(defaultEventTypeForTx(txType));
            }
        });
    });
});
