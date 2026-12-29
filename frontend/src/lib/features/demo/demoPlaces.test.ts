/**
 * The controls one press away (`e2e/fixtures/demoPlaces.ts`): which ones the recording presses, and which ones the visit of
 * the site leaves and why.
 */
import {readdirSync} from 'node:fs';
import path from 'node:path';
import {describe, expect, it} from 'vitest';
import {addressOf, familyOf, NOT_PRESSED, notPressed, placeName, PLACES, toldAfter, VISITED_APART} from '../../../../e2e/fixtures/demoPlaces';
import {CATEGORIES, NOT_IN_THE_DEMO} from '../../../../scripts/demo/parts.mjs';

const ALL = Object.values(PLACES).flat();
const named = (route: string, tab?: string) => ALL.find((place) => place.route === route && place.tab === tab)!;

describe('the places', () => {
    it('are every page of the app, or it is said why not', () => {
        const pages = readdirSync(path.join(process.cwd(), 'src/routes/(app)'), {recursive: true, encoding: 'utf8'})
            .filter((file) => path.basename(file) === '+page.svelte')
            .map((file) => `/${path.dirname(file)}`);
        expect([...new Set([...ALL.map(({route}) => route), ...Object.keys(VISITED_APART), ...Object.keys(NOT_IN_THE_DEMO)])].sort()).toEqual(pages.sort());
    });

    it('that ask with a press have a part that records it', () => {
        const asking = Object.keys(PLACES).filter((category) => PLACES[category].some(({asks}) => asks));
        expect(asking.sort()).toEqual(
            Object.keys(CATEGORIES)
                .filter((category) => 'one-press' in CATEGORIES[category as keyof typeof CATEGORIES])
                .sort(),
        );
    });

    it('have an address and a name each', () => {
        expect(new Set(ALL.map(placeName)).size).toBe(ALL.length);
        expect(addressOf(named('/brokers/[id]', 'broker-tab-info'), 3)).toBe('/brokers/3');
        expect(addressOf(ALL.find(({search}) => search === 'profile')!)).toBe('/settings/profile');
        expect(addressOf(ALL.find(({search}) => search?.startsWith('?'))!)).toBe('/assets?tab=correlation');
    });
});

describe('a control', () => {
    it('is pressed once for the rows it is on, and each choice of a list of choices is', () => {
        expect(familyOf('risk-remove-asset-12')).toBe(familyOf('risk-remove-asset-3'));
        expect(familyOf('dashboard-allocation-tab-results-matrix-cell-ETF-Other')).toBe(familyOf('dashboard-allocation-tab-results-matrix-cell-STOCK-Energy'));
        expect(familyOf('fx-card-EUR-USD')).toBe(familyOf('fx-card-EUR-GBP'));
        expect(familyOf('search-select-option-3', 'currency')).toBe(familyOf('search-select-option-USD', 'currency'));
        expect(familyOf('search-select-option-3', 'currency')).not.toBe(familyOf('search-select-option-3', 'index'));
        for (const [one, other] of [
            ['risk-l3-window-3m', 'risk-l3-window-6m'],
            ['risk-level-3-toggle', 'risk-level-4-toggle'],
            ['dashboard-allocation-tab-filters-class-ETF-switch', 'dashboard-allocation-tab-filters-class-STOCK-switch'],
        ])
            expect(familyOf(one)).not.toBe(familyOf(other));
    });

    it('is told of by the bar only where the demo answers by choice in another way', () => {
        expect(toldAfter('dashboard-allocation-tab-results-matrix-col-Unknown')).toBe('filter');
        expect(toldAfter('dashboard-allocation-tab-results-matrix-col-Other')).toBe('normal');
        expect(toldAfter('toast-dismiss', 'personal-data-export-button')).toBe('download');
        expect(toldAfter('toast-dismiss')).toBe('normal');
        expect(toldAfter('written-tomorrow', 'dashboard-allocation-tab')).toBe('normal');
    });

    it('is left only for a reason, and one nobody named is pressed', () => {
        const place = named('/dashboard', 'dashboard-tab-risk');
        expect(notPressed('dashboard-tab-posizioni', place)).toBe('it is a tab, which has a visit');
        expect(Object.keys(NOT_PRESSED)).toContain(notPressed('risk-l3-ulcer-docs', place));
        for (const name of ['written-tomorrow', 'broker-tab-info', '~risk-level-3-metadata<summary>', 'risk-sync-button']) expect(notPressed(name, place), name).toBeNull();
    });
});
