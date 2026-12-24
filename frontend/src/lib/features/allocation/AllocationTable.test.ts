// @vitest-environment jsdom
/**
 * AllocationTable — the slices as a table (Vitest + jsdom): a click opens a slice in place, what is excluded stays at the bottom
 * struck and with no share, and the amounts follow the privacy toggle in both directions. With the chart above it: `onPoint` says
 * which bucket's row the mouse is on (a finger never hovers), and `reveal(bucket)` opens that row, flashes it (`data-highlighted`,
 * `DataTable`'s) and scrolls to it (`scrollIntoView` is a stand-in: jsdom has no layout).
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {tick} from 'svelte';

vi.mock('$lib/stores/reference/countryStore', () => ({
    ensureCountriesLoaded: async () => {},
    getCountryInfo: (iso3: string) => ({iso3, iso2: '', name: `Country ${iso3}`, flag_emoji: '🏳'}),
}));
const {goto} = vi.hoisted(() => ({goto: vi.fn(async () => undefined)}));
vi.mock('$app/navigation', () => ({goto}));
vi.mock('$lib/stores/reference/sectorStore', () => ({
    ensureSectorsLoaded: async () => {},
    getSectorEmoji: () => '🏭',
    sectorEmojiVersion: () => 0,
}));

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import AllocationTable from './AllocationTable.svelte';
import {COMPACT_MONEY} from './allocationLabels';
import {makeView} from './allocation.fixture';
import type {AllocationResponse} from './allocationQuery';

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => setPrivacyEnabled(false));
afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const view = (overrides: Partial<AllocationResponse> = {}) =>
    makeView({
        dimension: 'geography',
        slices: [
            {
                key: 'USA',
                asset_id: null,
                amount: '23600.00',
                share_of_selection: '64.00',
                share_of_portfolio: '29.50',
                assets: [
                    {asset_id: 1, amount: '19600.00', share_of_slice: '83.05'},
                    {asset_id: 2, amount: '4000.00', share_of_slice: '16.95'},
                ],
            },
            {key: 'ITA', asset_id: null, amount: '3000.00', share_of_selection: '8.10', share_of_portfolio: '3.75', assets: [{asset_id: 3, amount: '3000.00', share_of_slice: '100.00'}]},
        ],
        excluded: {amount: '4120.00', by_bucket: [{key: 'Unknown', amount: '4120.00'}], by_asset: [], unattributable: []},
        ...overrides,
    });

const row = (id: string) => document.querySelector(`tr[data-row-id="${id}"]`) as HTMLElement | null;
const ids = () => [...document.querySelectorAll('tbody tr[data-row-id]')].map((tr) => tr.getAttribute('data-row-id'));

describe('rows', () => {
    it('lists the slices in the backend order, then what is excluded', () => {
        render(AllocationTable, {view: view(), testId: 't'});
        expect(ids()).toEqual(['slice:USA', 'slice:ITA', 'excluded:bucket:Unknown']);
        expect(screen.getByTestId('t')).toHaveAttribute('data-dimension', 'geography');
    });

    it('draws a slice with its two shares and its asset count, and the excluded row with none, struck', () => {
        render(AllocationTable, {view: view(), testId: 't'});
        const usa = row('slice:USA')!;
        expect(usa.textContent).toContain('Country USA');
        expect(usa.textContent).toContain('64');
        expect(usa.textContent).toContain('29');
        expect(usa.querySelector('td[data-column-id="assets"]')!.textContent).toContain('2');

        const excluded = row('excluded:bucket:Unknown')!;
        expect(excluded.querySelector('.line-through'), 'struck').not.toBeNull();
        expect(excluded.textContent).toContain('—');
        expect(excluded.textContent).not.toContain('64');
    });

    it('shows «—» for a share the backend did not send', () => {
        render(AllocationTable, {view: view({slices: [{key: 'USA', asset_id: null, amount: '10.00', share_of_selection: null, share_of_portfolio: null, assets: []}]}), testId: 't'});
        expect(row('slice:USA')!.textContent).toContain('—');
    });
});

describe('opening a slice', () => {
    it('shows the assets that make it up under it, each with its share of the slice, and closes again', async () => {
        render(AllocationTable, {view: view(), testId: 't'});
        await fireEvent.click(row('slice:USA')!);
        expect(ids()).toEqual(['slice:USA', 'detail:USA:1', 'detail:USA:2', 'slice:ITA', 'excluded:bucket:Unknown']);
        expect(row('detail:USA:1')!.textContent).toContain('World ETF');
        expect(row('detail:USA:1')!.textContent).toContain('83');
        await fireEvent.click(row('slice:USA')!);
        expect(ids()).toEqual(['slice:USA', 'slice:ITA', 'excluded:bucket:Unknown']);
    });

    it('opens and closes from the keyboard too: the rows take the focus, Enter does what a click does (ALF-5b)', async () => {
        render(AllocationTable, {view: view(), testId: 't'});
        expect(row('slice:USA')).toHaveAttribute('tabindex', '0');
        await fireEvent.keyDown(row('slice:USA')!, {key: 'Enter'});
        expect(ids()).toEqual(['slice:USA', 'detail:USA:1', 'detail:USA:2', 'slice:ITA', 'excluded:bucket:Unknown']);
        await fireEvent.keyDown(row('slice:USA')!, {key: ' '});
        expect(ids()).toEqual(['slice:USA', 'slice:ITA', 'excluded:bucket:Unknown']);
    });

    it('does nothing on a click on a slice with no assets, an excluded row or a detail row', async () => {
        render(AllocationTable, {view: view({slices: [{key: 'USA', asset_id: null, amount: '10.00', share_of_selection: '100.00', share_of_portfolio: '10.00', assets: []}]}), testId: 't'});
        await fireEvent.click(row('slice:USA')!);
        await fireEvent.click(row('excluded:bucket:Unknown')!);
        expect(ids()).toEqual(['slice:USA', 'excluded:bucket:Unknown']);
    });
});

describe('the amount keeps the markup of an amount (86 ANIM step 2)', () => {
    it('the number in `.currency-amount`, the currency after it, under the rules that hide a repeated flag or code', () => {
        render(AllocationTable, {view: view(), testId: 't'});
        const amount = row('slice:USA')!.querySelector('td[data-column-id="amount"]')!;
        expect(amount.querySelector('.currency-amount'), 'the number').not.toBeNull();
        expect(amount.querySelector('.currency-amount ~ .currency-code'), 'the code follows the number, as COMPACT_MONEY reads it').not.toBeNull();
        expect(amount.querySelector('.currency-amount')!.parentElement!.className).toContain(COMPACT_MONEY);
    });
});

describe('privacy', () => {
    it('masks the amounts, keeps the percentages, and shows the amounts again, in place', async () => {
        render(AllocationTable, {view: view(), testId: 't'});
        expect(row('slice:USA')!.textContent).not.toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(true);
        await Promise.resolve();
        await vi.waitFor(() => expect(row('slice:USA')!.textContent).toContain(PRIVACY_PLACEHOLDER));
        expect(row('slice:USA')!.textContent).not.toContain('23');
        expect(row('slice:USA')!.textContent, 'the percentage stays').toContain('64');
        expect(row('excluded:bucket:Unknown')!.textContent).toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(false);
        await Promise.resolve();
        await vi.waitFor(() => expect(row('slice:USA')!.textContent).not.toContain(PRIVACY_PLACEHOLDER));
        expect(row('slice:USA')!.textContent).toContain('23');
    });
});

describe('the hint', () => {
    it('says what the two % columns add up to, and drops the second when there is no share', () => {
        const {unmount} = render(AllocationTable, {view: view(), testId: 't'});
        expect(screen.getByTestId('t-hint').textContent).toContain('46');
        unmount();
        render(AllocationTable, {view: view({base_share_of_portfolio: null}), testId: 't'});
        expect(screen.getByTestId('t-hint').textContent).not.toContain('46');
    });

    // SH-5: the slices' shares divide by the slices plus what is sold short, so the column alone adds up to more than 100.
    it('counts the short positions in what the columns add up to, when the selection has any', () => {
        const hintOf = (overrides: Partial<AllocationResponse>) => {
            const {unmount} = render(AllocationTable, {view: view(overrides), testId: 't'});
            const sentence = screen.getByTestId('t-hint').textContent ?? '';
            unmount();
            return sentence;
        };
        const shorts = {total: '-500.00', items: [{asset_id: 7, name: 'Short X', value: '-500.00'}]};

        const owned = hintOf({});
        const withShorts = hintOf({shorts});

        expect(withShorts).not.toBe(owned);
        // Still the sentence with the second column's share, not the one without any.
        expect(withShorts).toContain('46');
    });
});

describe('the tools of the table (86, C2–C3)', () => {
    const header = (id: string) => screen.getByTestId(`dt-header-${id}`);

    it('the numbers and their headings line up on the right; the names on the left', () => {
        render(AllocationTable, {view: view(), testId: 't'});
        for (const id of ['amount', 'shareOfSelection', 'shareOfPortfolio', 'assets']) expect(header(id).style.textAlign, id).toBe('right');
        expect(header('label').style.textAlign).not.toBe('right');
    });

    it('the columns can be resized and ordered: the column menu is there, and a resize handle on every heading', () => {
        render(AllocationTable, {view: view(), testId: 't'});
        expect(screen.getByTestId('column-visibility-toggle')).toBeInTheDocument();
        for (const id of ['label', 'amount']) expect(header(id).querySelector('.resize-handle, [data-resize-handle], .col-resize'), id).not.toBeNull();
    });

    it('an asset name scrolls when it does not fit, a slice name too', async () => {
        render(AllocationTable, {view: view(), testId: 't'});
        await fireEvent.click(row('slice:USA')!);
        expect(row('detail:USA:1')!.querySelector('.overflow-scroll-marquee')).not.toBeNull();
        expect(row('slice:USA')!.querySelector('.overflow-scroll-marquee')).not.toBeNull();
    });

    it('a row of an asset offers «View Asset», which opens its page; a slice of a sector offers nothing', async () => {
        render(AllocationTable, {view: view(), testId: 't'});
        await fireEvent.click(row('slice:USA')!);
        expect(screen.queryByTestId('row-actions-slice:USA')).toBeNull();
        expect(screen.getByTestId('row-actions-detail:USA:1')).toBeInTheDocument();
        // The ⋮ and the right-click open the same menu; jsdom drives only the right-click's (no anchor to measure).
        await fireEvent.contextMenu(row('detail:USA:1')!, {clientX: 10, clientY: 10});
        expect(await screen.findByTestId('context-menu-action-view-asset')).toBeInTheDocument();
        expect(screen.queryByTestId('context-menu-action-analyze-lots'), 'no lots panel on this tab').toBeNull();
        await fireEvent.click(await screen.findByTestId('context-menu-action-view-asset'));
        expect(goto).toHaveBeenCalledWith('/assets/1');
    });

    it('in the asset dimension every slice but the cash is an asset', () => {
        render(AllocationTable, {
            view: view({
                dimension: 'asset',
                slices: [
                    {key: '1', asset_id: 1, amount: '100.00', share_of_selection: '90.00', share_of_portfolio: '90.00', assets: []},
                    {key: 'Liquidity', asset_id: null, amount: '10.00', share_of_selection: '10.00', share_of_portfolio: '10.00', assets: []},
                ],
            }),
            testId: 't',
        });
        expect(screen.getByTestId('row-actions-slice:1')).toBeInTheDocument();
        expect(screen.queryByTestId('row-actions-slice:Liquidity')).toBeNull();
    });
});

const LATER = view({slices: view().slices.map((slice, index) => (index === 0 ? {...slice, amount: '30000.00', share_of_selection: '70.00', share_of_portfolio: '35.25'} : slice))});

/**
 * 86 ANIM step 2 (the developer's decision of 01/12/2026): after a new answer the figures of the table move from the value
 * on screen to the new one instead of jumping. Right after the change no animation frame has run: a figure that already
 * reads its new value jumped. The new values are read from a fresh mount of the new answer, so the test assumes no format.
 * jsdom has no `matchMedia`: motion is on.
 */
describe('AllocationTable — after a new answer the figures move (86 ANIM step 2)', () => {
    it('every figure moves to its new value, none jumps', async () => {
        const read = (columns: string[]) => Object.fromEntries(columns.map((column) => [column, (document.querySelector(`tbody tr[data-row-id="slice:USA"] td[data-column-id="${column}"]`)?.textContent ?? '').trim()]));
        const IDS = ['amount', 'shareOfSelection', 'shareOfPortfolio'];
        render(AllocationTable, {view: LATER, testId: 't'});
        const after = read(IDS);
        cleanup();

        const {rerender} = render(AllocationTable, {view: view(), testId: 't'});
        const before = read(IDS);
        for (const id of IDS) expect(before[id], `control: ${id} differs between the two answers`).not.toBe(after[id]);

        await rerender({view: LATER, testId: 't'});
        await tick();
        const moving = read(IDS);
        for (const id of IDS) expect(moving[id], `${id} jumped to its new value`).not.toBe(after[id]);
        await waitFor(() => expect(read(IDS)).toEqual(after), {timeout: 3000});
    });
});

/** A table with every kind of row: two slices, a bucket, an asset and a fixed reason left out. */
const everyKind = () =>
    view({
        excluded: {amount: '4120.00', by_bucket: [{key: 'Unknown', amount: '4000.00'}], by_asset: [{asset_id: 2, amount: '100.00'}], unattributable: [{reason: 'in_transit', amount: '20.00'}]},
    });

describe('the mouse on a row says which bucket it is (onPoint)', () => {
    /** The pointer over what a reader sees of a row: an element inside its name cell. */
    const over = (id: string, pointerType = 'mouse') => fireEvent.pointerOver(row(id)!.querySelector('td[data-column-id="label"] span')!, {pointerType});

    function mountPointed() {
        const onPoint = vi.fn();
        render(AllocationTable, {view: everyKind(), testId: 't', onPoint});
        return onPoint;
    }

    it('a slice, an asset of an open slice (its slice) and a bucket left out', async () => {
        const onPoint = mountPointed();
        await over('slice:ITA');
        expect(onPoint).toHaveBeenLastCalledWith('ITA');
        await fireEvent.click(row('slice:USA')!);
        await over('detail:USA:2');
        expect(onPoint).toHaveBeenLastCalledWith('USA');
        await over('excluded:bucket:Unknown');
        expect(onPoint).toHaveBeenLastCalledWith('Unknown');
    });

    it.each([['excluded:asset:2'], ['excluded:fixed:in_transit']])('no bucket on %s, which is neither', async (id) => {
        const onPoint = mountPointed();
        await over('slice:ITA');
        await over(id);
        expect(onPoint).toHaveBeenLastCalledWith(null);
    });

    it('no bucket outside the rows, nor once the mouse has left the table', async () => {
        const onPoint = mountPointed();
        await over('slice:ITA');
        await fireEvent.pointerOver(screen.getByTestId('t-hint'), {pointerType: 'mouse'});
        expect(onPoint).toHaveBeenLastCalledWith(null);

        await over('slice:USA');
        expect(onPoint).toHaveBeenLastCalledWith('USA');
        await fireEvent.pointerLeave(screen.getByTestId('t'), {pointerType: 'mouse'});
        expect(onPoint).toHaveBeenLastCalledWith(null);
    });

    it('a finger or a pen never hovers: nothing is reported', async () => {
        const onPoint = mountPointed();
        await over('slice:ITA', 'touch');
        await over('slice:USA', 'pen');
        expect(onPoint).not.toHaveBeenCalled();
        // Control: the same row under a mouse is reported, so the silence above is the pointer's kind.
        await over('slice:ITA');
        expect(onPoint.mock.calls).toEqual([['ITA']]);
    });
});

describe('reveal: the chart asks for a bucket’s row', () => {
    let scrolled: Element[] = [];
    beforeEach(() => {
        scrolled = [];
        vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(function (this: Element) {
            scrolled.push(this);
        });
    });
    afterEach(() => vi.restoreAllMocks());

    const flashed = () => [...document.querySelectorAll('tbody tr[data-highlighted="true"]')].map((tr) => tr.getAttribute('data-row-id'));
    const mountRevealing = () => render(AllocationTable, {view: everyKind(), testId: 't'}).component;
    /** The row is flashed, and it is the one scroll asked for. */
    async function expectShown(id: string): Promise<void> {
        await waitFor(() => expect(scrolled).toHaveLength(1));
        expect(scrolled[0], `the scroll went to ${scrolled[0]?.getAttribute('data-row-id')}`).toBe(row(id));
        expect(flashed()).toEqual([id]);
    }

    it('opens a closed slice on its assets, flashes its row and scrolls to it', async () => {
        const table = mountRevealing();
        expect(row('detail:ITA:3')).toBeNull();
        expect(flashed()).toEqual([]);

        await table.reveal('ITA');

        expect(row('detail:ITA:3')).not.toBeNull();
        await expectShown('slice:ITA');
    });

    it('finds the row when another slice above it is open, and leaves that one open', async () => {
        const table = mountRevealing();
        await fireEvent.click(row('slice:USA')!);

        await table.reveal('ITA');

        expect(row('detail:USA:1')).not.toBeNull();
        expect(row('detail:ITA:3')).not.toBeNull();
        await expectShown('slice:ITA');
    });

    it('leaves an open slice open', async () => {
        const table = mountRevealing();
        await fireEvent.click(row('slice:USA')!);

        await table.reveal('USA');

        expect(ids()).toContain('detail:USA:1');
        await expectShown('slice:USA');
    });

    it('a bucket left out of the base has its struck row', async () => {
        const table = mountRevealing();

        await table.reveal('Unknown');

        await expectShown('excluded:bucket:Unknown');
    });

    it('does nothing for a bucket with no row: an unknown one, or the id of an asset left out', async () => {
        const table = mountRevealing();
        const before = ids();

        await table.reveal('FRA');
        await table.reveal('2');
        expect(ids()).toEqual(before);
        expect(flashed()).toEqual([]);

        // Control, and the barrier for «no scroll»: a reveal that has a row scrolls once, and it is the only scroll there was.
        await table.reveal('Unknown');
        await expectShown('excluded:bucket:Unknown');
    });
});

describe('the amount is compact, its whole value to copy (DF-8h-5)', () => {
    it('an amount of 0.0034567 reads its first 2 significant digits; «Copy» takes the whole value', async () => {
        render(AllocationTable, {view: view({slices: [{key: 'USA', asset_id: null, amount: '0.0034567', share_of_selection: '100.00', share_of_portfolio: '10.00', assets: []}]}), testId: 't'});
        const cell = await waitFor(() => {
            const td = row('slice:USA')?.querySelector<HTMLElement>('td[data-column-id="amount"]');
            if (!td) throw new Error('no amount cell');
            return td;
        });
        await waitFor(() => expect(cell.textContent ?? '').toMatch(/^\s*0\.0035\b/));
        expect(cell.querySelector('[data-copy-text]')?.getAttribute('data-copy-text')).toBe('0.0034567');
    });
});
