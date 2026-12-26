// @vitest-environment jsdom
/**
 * AllocationMatrix — Class × dimension of the whole portfolio (Vitest + jsdom): the grid the backend gave, the cells the filters keep
 * framed, a click that keeps one class, a column that is a bucket to take out, and the percentages that stay under privacy.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {tick} from 'svelte';

/**
 * The harness's `ResizeObserver` never calls back. This one calls back only when a test says an element changed size. It is in
 * place before any import: Svelte keeps the first observer it builds for the whole file.
 */
const resizes = vi.hoisted(() => {
    const observers: {targets: Set<Element>; notify: (target: Element) => void}[] = [];
    vi.stubGlobal(
        'ResizeObserver',
        class {
            private targets = new Set<Element>();
            constructor(callback: ResizeObserverCallback) {
                observers.push({targets: this.targets, notify: (target) => callback([{target} as ResizeObserverEntry], this as unknown as ResizeObserver)});
            }
            observe(target: Element) {
                this.targets.add(target);
            }
            unobserve(target: Element) {
                this.targets.delete(target);
            }
            disconnect() {
                this.targets.clear();
            }
        },
    );
    return {changed: (target: Element) => observers.filter((observer) => observer.targets.has(target)).forEach((observer) => observer.notify(target))};
});

vi.mock('$lib/stores/reference/countryStore', () => ({
    ensureCountriesLoaded: async () => {},
    getCountryInfo: (iso3: string) => ({iso3, iso2: '', name: `Country ${iso3}`, flag_emoji: '🏳'}),
}));
vi.mock('$lib/stores/reference/sectorStore', () => ({
    ensureSectorsLoaded: async () => {},
    getSectorEmoji: () => '🏭',
    sectorEmojiVersion: () => 0,
}));

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import AllocationMatrix from './AllocationMatrix.svelte';
import {emptyFilters, type AllocationFilters} from './allocationFilters';
import {makeView} from './allocation.fixture';
import type {AllocationResponse} from './allocationQuery';

beforeAll(async () => {
    await setupI18n();
});
afterAll(() => vi.unstubAllGlobals());
beforeEach(() => setPrivacyEnabled(false));
afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const matrix = {
    rows: ['STOCK', 'BOND'],
    columns: ['USA', 'ITA', 'Unknown'],
    cells: [
        {asset_class: 'STOCK', key: 'USA', amount: '23600.00', share_of_portfolio: '29.50'},
        {asset_class: 'STOCK', key: 'ITA', amount: '3000.00', share_of_portfolio: '3.75'},
        {asset_class: 'BOND', key: 'ITA', amount: '10000.00', share_of_portfolio: '12.50'},
    ],
    unattributed: [{reason: 'no_country' as const, amount: '880.00'}],
    shorts: '0',
};

function mount(overrides: Partial<AllocationResponse> = {}, filters: AllocationFilters = emptyFilters()) {
    const onchange = vi.fn();
    render(AllocationMatrix, {view: makeView({dimension: 'geography', applicable_buckets: ['Unknown'], matrix, ...overrides}), filters, onchange, testId: 'm'});
    return onchange;
}

const cell = (assetClass: string, key: string) => screen.getByTestId(`m-cell-${assetClass}-${key}`);

describe('drawing', () => {
    it('is nothing in the asset dimension, where the answer has no matrix', () => {
        mount({dimension: 'asset', matrix: null});
        expect(screen.queryByTestId('m')).toBeNull();
    });

    it('is a cell per class and bucket, with the backend’s share, and a dot where there is nothing', () => {
        mount();
        expect(cell('STOCK', 'USA').textContent).toContain('29');
        expect(cell('STOCK', 'USA')).toHaveAttribute('data-share', '29.50');
        expect(cell('BOND', 'USA').textContent).toBe('·');
        expect(cell('BOND', 'Unknown').textContent).toBe('·');
        expect(screen.getByTestId('m')).toHaveAttribute('data-dimension', 'geography');
    });

    it('lists under the table what has no column, with its reason', () => {
        mount();
        expect(screen.getByTestId('m-unattributed').textContent).toContain('880');
        cleanup();
        mount({matrix: {...matrix, unattributed: [{reason: 'in_transit', amount: '0.00'}]}});
        expect(screen.queryByTestId('m-unattributed'), 'a zero row is not listed').toBeNull();
    });

    it('DF-8h-5: the paragraph is a detail — every digit of an amount, never 0.00 for one under a cent', () => {
        mount({matrix: {...matrix, unattributed: [{reason: 'no_country', amount: '0.0034567'}]}});
        expect(screen.getByTestId('m-unattributed').textContent).toContain('0.0034567');
    });
});

describe('the selection', () => {
    it('frames every cell at the first opening (every class is in), but not a column taken out', () => {
        mount({}, {classes: null, types: [], excludeBuckets: ['Unknown'], excludeAssetIds: []});
        expect(cell('STOCK', 'USA')).toHaveAttribute('data-selected', 'true');
        expect(cell('BOND', 'ITA')).toHaveAttribute('data-selected', 'true');
        expect(cell('STOCK', 'Unknown')).toHaveAttribute('data-selected', 'false');
    });

    it('frames only the row of the class kept', () => {
        mount({}, {classes: ['STOCK'], types: [], excludeBuckets: [], excludeAssetIds: []});
        expect(cell('STOCK', 'ITA')).toHaveAttribute('data-selected', 'true');
        expect(cell('BOND', 'ITA')).toHaveAttribute('data-selected', 'false');
    });
});

describe('clicking', () => {
    it('a cell, or the name of its class, keeps only that class; again on it, every class', async () => {
        const onchange = mount();
        await fireEvent.click(cell('BOND', 'ITA'));
        expect(onchange).toHaveBeenLastCalledWith({classes: ['BOND'], types: [], excludeBuckets: [], excludeAssetIds: []});
        await fireEvent.click(screen.getByTestId('m-class-STOCK'));
        expect(onchange).toHaveBeenLastCalledWith({classes: ['STOCK'], types: [], excludeBuckets: [], excludeAssetIds: []});
        cleanup();

        const again = mount({}, {classes: ['STOCK'], types: [], excludeBuckets: [], excludeAssetIds: []});
        await fireEvent.click(cell('STOCK', 'USA'));
        expect(again).toHaveBeenLastCalledWith({classes: null, types: [], excludeBuckets: [], excludeAssetIds: []});
    });

    it('a column that is a bucket the dimension lets the user take out toggles that exclusion; a country is no button', async () => {
        const onchange = mount();
        expect(screen.getByTestId('m-col-USA').tagName).toBe('SPAN');
        await fireEvent.click(screen.getByTestId('m-col-Unknown'));
        expect(onchange).toHaveBeenLastCalledWith({classes: null, types: [], excludeBuckets: ['Unknown'], excludeAssetIds: []});
        cleanup();

        const back = mount({}, {classes: null, types: [], excludeBuckets: ['Unknown'], excludeAssetIds: []});
        expect(screen.getByTestId('m-col-Unknown')).toHaveAttribute('data-excluded', 'true');
        await fireEvent.click(screen.getByTestId('m-col-Unknown'));
        expect(back).toHaveBeenLastCalledWith({classes: null, types: [], excludeBuckets: [], excludeAssetIds: []});
    });
});

/** jsdom has no layout: the position is written by hand on the wrapper, and the event a browser would send is fired. */
async function scrollSideways(element: HTMLElement, left: number) {
    element.scrollLeft = left;
    expect(element.scrollLeft, 'precondition: the position is kept').toBe(left);
    await fireEvent.scroll(element);
}

describe('scrolled sideways', () => {
    it('the wrapper says whether the table is scrolled away from its start', async () => {
        mount();
        const scroller = screen.getByTestId('m-scroller');
        expect(scroller, 'at rest').toHaveAttribute('data-scrolled', 'false');
        await scrollSideways(scroller, 40);
        expect(scroller, 'scrolled away').toHaveAttribute('data-scrolled', 'true');
        await scrollSideways(scroller, 0);
        expect(scroller, 'back at the start').toHaveAttribute('data-scrolled', 'false');
    });

    it('starts at rest again when the matrix goes away and comes back, even if it was left scrolled', async () => {
        const props = {view: makeView({dimension: 'geography', applicable_buckets: ['Unknown'], matrix}), filters: emptyFilters(), onchange: vi.fn(), testId: 'm'};
        const {rerender} = render(AllocationMatrix, props);
        const first = screen.getByTestId('m-scroller');
        await scrollSideways(first, 40);
        expect(first, 'precondition: left scrolled').toHaveAttribute('data-scrolled', 'true');

        await rerender({...props, view: makeView({dimension: 'asset', matrix: null})});
        expect(screen.queryByTestId('m-scroller'), 'precondition: no matrix, no wrapper').toBeNull();

        await rerender(props);
        const second = screen.getByTestId('m-scroller');
        expect(second, 'precondition: a new element').not.toBe(first);
        await waitFor(() => expect(second).toHaveAttribute('data-scrolled', 'false'));
    });
});

/** The class column's header: the head cell that holds no bucket. */
const isClassHeader = (element: Element) => element.matches('thead th') && element.querySelector('[data-testid^="m-col-"]') === null;

describe('a cell reached with the keyboard', () => {
    it('is not left under the class column: the scroller’s scroll padding is that column’s width, and follows it', async () => {
        // jsdom has no layout: every element's width is made up here, the class header's apart from the others.
        const original = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'offsetWidth');
        let classWidth = 96;
        Object.defineProperty(HTMLElement.prototype, 'offsetWidth', {
            configurable: true,
            get(this: HTMLElement) {
                return isClassHeader(this) ? classWidth : 40;
            },
        });
        try {
            mount();
            const scroller = screen.getByTestId('m-scroller');
            const padding = () => scroller.style.getPropertyValue('scroll-padding-left');
            await waitFor(() => expect(padding()).toBe('96px'));

            const headers = Array.from(scroller.querySelectorAll('thead th')).filter(isClassHeader);
            expect(headers, 'precondition: one class header').toHaveLength(1);
            classWidth = 132;
            resizes.changed(headers[0]);
            await waitFor(() => expect(padding()).toBe('132px'));
        } finally {
            cleanup();
            if (original) Object.defineProperty(HTMLElement.prototype, 'offsetWidth', original);
            else Reflect.deleteProperty(HTMLElement.prototype, 'offsetWidth');
        }
    });
});

/** An element's description (the `help` of `use:pressable`): the text of what its `aria-describedby` names. */
const description = (element: HTMLElement) =>
    (element.getAttribute('aria-describedby') ?? '')
        .split(/\s+/)
        .filter(Boolean)
        .map((id) => document.getElementById(id)?.textContent ?? '')
        .join(' ');

describe('privacy', () => {
    it('keeps the percentages in the cells, masks the amounts (the tooltip and the line under the table), and shows them again', async () => {
        mount();
        // The one element throughout: the amount is masked and comes back in place, nothing is remounted.
        const usa = cell('STOCK', 'USA');
        /** The cell's amount (23600.00), whatever the grouping separator of the locale. */
        const AMOUNT = /23\D?600/;
        const shown = description(usa);
        expect(shown, 'precondition: the amount is in the description').toMatch(AMOUNT);
        expect(shown).not.toContain(PRIVACY_PLACEHOLDER);
        setPrivacyEnabled(true);
        await Promise.resolve();
        await vi.waitFor(() => expect(description(usa)).toContain(PRIVACY_PLACEHOLDER));
        expect(description(usa), 'no figure beside the placeholder').not.toMatch(AMOUNT);
        expect(cell('STOCK', 'USA'), 'the same element').toBe(usa);
        expect(usa.textContent, 'the percentage stays').toContain('29');
        expect(screen.getByTestId('m-unattributed').textContent).toContain(PRIVACY_PLACEHOLDER);
        setPrivacyEnabled(false);
        await Promise.resolve();
        await vi.waitFor(() => expect(description(usa)).toBe(shown));
        expect(cell('STOCK', 'USA'), 'the same element').toBe(usa);
    });
});

const LATER_MATRIX = {...matrix, cells: matrix.cells.map((cell) => (cell.key === 'USA' ? {...cell, amount: '30000.00', share_of_portfolio: '35.25'} : cell.asset_class === 'BOND' ? {...cell, share_of_portfolio: '15.75'} : cell))};

/**
 * 86 ANIM step 2 (the developer's decision of 01/12/2026): after a new answer the figures of the table move from the value
 * on screen to the new one instead of jumping. Right after the change no animation frame has run: a figure that already
 * reads its new value jumped. The new values are read from a fresh mount of the new answer, so the test assumes no format.
 * jsdom has no `matchMedia`: motion is on.
 */
describe('AllocationMatrix — after a new answer the shares move (86 ANIM step 2)', () => {
    it('every figure moves to its new value, none jumps', async () => {
        const read = (cells: string[]) => Object.fromEntries(cells.map((id) => [id, (screen.getByTestId(id).textContent ?? '').trim()]));
        const IDS = ['m-cell-STOCK-USA', 'm-cell-BOND-ITA'];
        render(AllocationMatrix, {view: makeView({dimension: 'geography', applicable_buckets: ['Unknown'], matrix: LATER_MATRIX}), filters: emptyFilters(), onchange: vi.fn(), testId: 'm'});
        const after = read(IDS);
        cleanup();

        const {rerender} = render(AllocationMatrix, {view: makeView({dimension: 'geography', applicable_buckets: ['Unknown'], matrix}), filters: emptyFilters(), onchange: vi.fn(), testId: 'm'});
        const before = read(IDS);
        for (const id of IDS) expect(before[id], `control: ${id} differs between the two answers`).not.toBe(after[id]);

        await rerender({view: makeView({dimension: 'geography', applicable_buckets: ['Unknown'], matrix: LATER_MATRIX}), filters: emptyFilters(), onchange: vi.fn(), testId: 'm'});
        await tick();
        const moving = read(IDS);
        for (const id of IDS) expect(moving[id], `${id} jumped to its new value`).not.toBe(after[id]);
        await waitFor(() => expect(read(IDS)).toEqual(after), {timeout: 3000});
    });
});
