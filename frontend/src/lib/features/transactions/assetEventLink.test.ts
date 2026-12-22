/**
 * assetEventLink — a linked event belongs to an asset. The one rule for every draft whose asset is written.
 */
import {describe, expect, it} from 'vitest';
import {eventAfterAssetChange} from './assetEventLink';

const EVENT = 40;

describe('eventAfterAssetChange', () => {
    it.each([
        ['another asset', 5, 9],
        ['the asset taken away', 5, null],
        ['the asset left undefined', 5, undefined],
    ])('%s: the link is dropped', (_name, from, to) => {
        expect(eventAfterAssetChange(EVENT, from, to)).toBeNull();
    });

    it.each([
        ['the same asset', 5, 5],
        ['a first asset', null, 9],
        ['a first asset over an undefined one', undefined, 9],
        ['still no asset', null, null],
    ])('%s: the link stays', (_name, from, to) => {
        expect(eventAfterAssetChange(EVENT, from, to)).toBe(EVENT);
    });

    it('hands back what it was given when nothing is left, an empty link included', () => {
        expect(eventAfterAssetChange(null, 5, 5)).toBeNull();
        expect(eventAfterAssetChange(undefined, null, 9)).toBeUndefined();
    });
});
