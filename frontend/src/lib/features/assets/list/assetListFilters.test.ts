import {describe, expect, it} from 'vitest';
import {readAssetListFilters, withAssetListFilters, type AssetListFilters} from './assetListFilters';

const BASE = 'http://app.test/assets?tab=assets&start=2026-01-01&end=2026-03-01';
const PLAIN: AssetListFilters = {search: '', types: [], currencies: [], showActive: true, showInactive: false};
const read = (url: URL | string) => readAssetListFilters(new URL(url).searchParams);

describe('assetListFilters', () => {
    it('writes nothing for the default filters and keeps the other parameters', () => {
        expect(withAssetListFilters(BASE, PLAIN).toString()).toBe(BASE);
    });

    it('reads the default filters from an address without any', () => {
        expect(read(BASE)).toEqual(PLAIN);
    });

    it('brings every filter back from the address it wrote', () => {
        const filters: AssetListFilters = {search: 'aurora & co', types: ['ETF', 'STOCK'], currencies: ['EUR', 'USD'], showActive: false, showInactive: true};
        expect(read(withAssetListFilters(BASE, filters))).toEqual(filters);
    });

    it.each([
        [true, true],
        [false, true],
        [false, false],
    ])('keeps the two toggles as they were set (active %s, inactive %s)', (showActive, showInactive) => {
        expect(read(withAssetListFilters(BASE, {...PLAIN, showActive, showInactive}))).toEqual({...PLAIN, showActive, showInactive});
    });

    it('drops the parameters of filters that were cleared', () => {
        const written = withAssetListFilters(BASE, {...PLAIN, search: 'x', types: ['ETF']});
        expect(withAssetListFilters(written.toString(), PLAIN).toString()).toBe(BASE);
    });

    it('ignores an unknown status word', () => {
        expect(read(`${BASE}&status=nonsense`)).toEqual(PLAIN);
    });
});
