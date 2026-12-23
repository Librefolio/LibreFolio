// @vitest-environment jsdom
/**
 * txStore — who reads it through `$derived` or `$effect` is told when its rows change, and only then.
 *
 * The store keeps a plain `Map` in `$state`, which does not see inside it: adding to the map tells nobody unless the map
 * is reassigned.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {txStoreAddExtras, txStoreGetAll, txStoreInvalidate, txStoreSetAll} from './txStore.svelte';
import type {TXReadItem} from './types';

const row = (id: number): TXReadItem => ({id, broker_id: 77, type: 'DEPOSIT', date: '2026-09-13', quantity: '0', tags: []}) as unknown as TXReadItem;

/** The ids an effect has seen, one entry per run. `txStoreGetAll` answers a new array each time, so no run is hidden. */
const seen: number[][] = [];
let stop: () => void;

beforeEach(() => {
    txStoreSetAll([row(94_001)], []);
    seen.length = 0;
    stop = $effect.root(() => {
        const ids = $derived(txStoreGetAll().map((r) => r.id));
        $effect(() => {
            seen.push(ids);
        });
    });
    flushSync();
});

afterEach(() => {
    stop();
    txStoreInvalidate();
});

describe('txStore tells its readers', () => {
    it('runs a reader again when rows are added', () => {
        txStoreAddExtras([row(94_002)]);
        flushSync();

        expect(seen).toEqual([[94_001], [94_001, 94_002]]);
    });

    it('leaves a reader alone when nothing is added: a row already there, or none given', () => {
        txStoreAddExtras([row(94_001)]);
        txStoreAddExtras([]);
        flushSync();

        expect(seen).toEqual([[94_001]]);
    });

    it('runs a reader again when the rows are replaced, and when they are cleared', () => {
        txStoreSetAll([row(94_003)], [row(94_004)]);
        flushSync();
        txStoreInvalidate();
        flushSync();

        expect(seen).toEqual([[94_001], [94_003, 94_004], []]);
    });
});
