// @vitest-environment jsdom
/**
 * ProfileChangesTable — the one table of the changes of the asset profile (plan 68, E6a; round 38: «un componente
 * solo, fatto con DataTable, che riceve righe diverse»), shown by the «Ultime variazioni» panel and by the «Storia del
 * dato» window.
 *
 * Pinned here, on stable handles (`data-kind`, `data-source`, `data-*` of the pager), never on a translated text:
 *   - a row per change, its kind; «Prima» and «Dopo» in two columns (87, A3); the «Dato» column only where the host asks
 *     for it (the panel);
 *   - «Chi»: the author of a value written by hand by username, a source by its icon and name (87, A2);
 *   - «Dimentica» of one row and of the rows chosen asks first, and hands the host the ids only on confirm;
 *   - the pager: the host owns the page (the server pages by twenty), the table asks for the next one.
 *   - 77 SEL-D: the table draws its selection panel — the bar at the top with the hint, «Dimentica» with the number of
 *     rows it takes — and the pager is the table's balloon (`DataTablePagination`, the server's total), the second row
 *     of the dock under the actions when they come down (the designer's (b), 20/11).
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
// The countries' names are not the table's to test: no network for them.
vi.mock('$lib/stores/reference/countryStore', () => ({ensureCountriesLoaded: vi.fn(async () => undefined), getCountryInfo: (iso3: string) => ({name: iso3})}));
vi.mock('$lib/stores/reference/sectorStore', () => ({ensureSectorsLoaded: vi.fn(async () => undefined), getSectorEmoji: () => ''}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import type {ProfileVoice} from './profileStore';
import type {ProfileChange} from './profileChanges';
import {formatProfileValue} from './profileTabState';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {initialAvatarDataUrl} from '$lib/utils/files/initialAvatar';
import ProfileChangesTable from './ProfileChangesTable.svelte';

const TER = {key: 'ter', shape: 'percentage', groups: ['costs'], volatile: false} as unknown as ProfileVoice;
const VOICES: Record<string, ProfileVoice> = {ter: TER};

function change(id: number, fields: Partial<ProfileChange> = {}): ProfileChange {
    return {
        id,
        key: 'ter',
        value: '0.0014',
        previous: '0.0012',
        has_previous: true,
        source: 'justetf',
        user_name: null,
        user_avatar_url: null,
        read_on: '2026-11-08',
        source_date: null,
        previous_source: 'justetf',
        previous_user_name: null,
        previous_read_on: '2026-11-01',
        previous_source_date: null,
        ...fields,
    } as ProfileChange;
}

const ROWS = [change(11, {previous_source: 'user', previous_user_name: 'anna'}), change(10, {source: 'user', user_name: 'anna', value: '0.0012', previous: '0.0014'}), change(9, {has_previous: false, previous: null, previous_source: null})];

function mount(props: Record<string, unknown> = {}) {
    const onforget = vi.fn(async () => undefined);
    const onpage = vi.fn();
    render(ProfileChangesTable, {props: {rows: ROWS, voices: VOICES, total: ROWS.length, page: 0, pageSize: 20, sources: {justetf: {name: 'justETF', icon: '/justetf.png'}, yahoo: {name: 'Yahoo Finance', icon: null}}, showVoice: true, onforget, onpage, storageKey: 'test-profile-changes', ...props}});
    return {onforget, onpage};
}

/** The row's menu, by its right-click: the ⋮ button opens the same menu, positioned by a frame jsdom never draws
 *  (`DataEditor.test.ts` says why). */
async function openRowMenu(rowId: string) {
    const row = screen.getByTestId('profile-changes-table').querySelector<HTMLElement>(`tr[data-row-id="${rowId}"]`);
    if (!row) throw new Error(`no row ${rowId}`);
    await fireEvent.contextMenu(row, {clientX: 10, clientY: 10});
}

beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => {
    cleanup();
});

describe('ProfileChangesTable', () => {
    // 87 B1 (D-17): the «Dato» column, and the phone's second line, name a voice with its icon
    it('names a voice with its icon in the «Dato» column', () => {
        mount();
        const row = screen.getByTestId('profile-changes-table').querySelector('tr[data-row-id="10"]');
        expect(row?.querySelector('td[data-column-id="voice"] [data-voice-icon="ter"]')).not.toBeNull();
    });

    it('draws one row per change with its kind, and the voice column only where the host asks', async () => {
        mount();
        expect(screen.getByTestId('profile-change-what-11')).toHaveAttribute('data-kind', 'backFromHand');
        expect(screen.getByTestId('profile-change-what-10')).toHaveAttribute('data-kind', 'byHand');
        expect(screen.getByTestId('profile-change-what-9')).toHaveAttribute('data-kind', 'first');
        expect(screen.getByTestId('dt-header-voice')).toBeInTheDocument();
        cleanup();
        mount({showVoice: false});
        expect(screen.queryByTestId('dt-header-voice')).toBeNull();
    });

    it('names the author of a value written by hand, and a source by its name', () => {
        mount();
        const byHand = screen.getByTestId('profile-change-who-10');
        expect(byHand).toHaveAttribute('data-source', 'user');
        expect(byHand).toHaveTextContent('anna');
        const bySource = screen.getByTestId('profile-change-who-11');
        expect(bySource).toHaveAttribute('data-source', 'justetf');
        expect(bySource).toHaveTextContent('justETF');
    });

    it('shows the value before and the value after in two columns, a dash where there is none', () => {
        mount();
        expect(screen.getByTestId('dt-header-before')).toBeInTheDocument();
        expect(screen.getByTestId('dt-header-after')).toBeInTheDocument();
        expect(screen.queryByTestId('dt-header-what'), 'no sentence column beside them').toBeNull();
        const locale = uiLocale();
        const shown = (value: string) => formatProfileValue(TER, value, {translate: (key) => key, locale, countryName: (iso3) => iso3});
        expect(screen.getByTestId('profile-change-before-10')).toHaveTextContent(shown('0.0014'));
        expect(screen.getByTestId('profile-change-after-10')).toHaveTextContent(shown('0.0012'));
        // The first value: nothing before it
        expect(screen.getByTestId('profile-change-before-9')).toHaveAttribute('data-empty', 'true');
        // The two values do not say «by hand»: the note does; a plain move has none
        expect(screen.getByTestId('profile-change-note-10')).toBeInTheDocument();
        cleanup();
        mount({rows: [change(12)], total: 1});
        expect(screen.getByTestId('profile-change-what-12')).toHaveAttribute('data-kind', 'up');
        expect(screen.queryByTestId('profile-change-note-12')).toBeNull();
    });

    // 87 A3: a long text in a narrow column reads as a strip; the table takes one column instead (the developer, 25/11).
    it('a distribution lists only the entries that moved, three of them, then how many more (87 B3)', () => {
        const GEOGRAPHY = {key: 'geography', shape: 'map', map_keys: 'country', groups: ['classification'], volatile: false} as unknown as ProfileVoice;
        const before = {CHN: '0.312', IND: '0.244', TWN: '0.236', KOR: '0.141', THA: '0.067'};
        const after = {CHN: '0.304', IND: '0.231', TWN: '0.252', KOR: '0.146', THA: '0.067'};
        mount({rows: [change(20, {key: 'geography', previous: before, value: after})], voices: {...VOICES, geography: GEOGRAPHY}});
        const lines = (testId: string) => (screen.getByTestId(testId).textContent ?? '').split('\n');
        expect(lines('profile-change-before-20')).toHaveLength(4);
        expect(lines('profile-change-after-20')[0]).toMatch(/^TWN 25[.,]2/);
        expect(lines('profile-change-after-20')[3]).toBe(get(_)('assets.profile.changes.moreEntries', {values: {count: 1}}));
    });

    it('takes one column when a long text would be squeezed beside the other columns, and keeps the columns otherwise', async () => {
        const DESCRIPTION = {key: 'description', shape: 'text', groups: ['identity'], volatile: false} as unknown as ProfileVoice;
        const long = 'A fund of the test with a description long enough to wrap many times in a narrow column. '.repeat(3);
        const width = vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(1000);
        try {
            mount({voices: {...VOICES, description: DESCRIPTION}, rows: [change(40), change(41, {key: 'description', value: 'Short.', previous: 'Shorter.'})], total: 2});
            await waitFor(() => expect(screen.getByTestId('profile-changes-table')).toHaveAttribute('data-layout', 'columns'));
            cleanup();
            mount({voices: {...VOICES, description: DESCRIPTION}, rows: [change(40), change(41, {key: 'description', value: long, previous: 'Shorter.'})], total: 2});
            await waitFor(() => expect(screen.getByTestId('profile-changes-table')).toHaveAttribute('data-layout', 'compact'));
        } finally {
            width.mockRestore();
        }
    });

    it('draws a source by its icon, and by its initials when it declares none', () => {
        mount({rows: [change(22, {source: 'justetf'}), change(23, {source: 'yahoo'})], total: 2});
        const icon = within(screen.getByTestId('profile-change-who-22')).getByTestId('enricher-tile-justetf').querySelector('img');
        expect(icon?.getAttribute('src')).toBe('/justetf.png');
        const tile = within(screen.getByTestId('profile-change-who-23')).getByTestId('enricher-tile-yahoo');
        expect(tile.querySelector('img')).toBeNull();
        expect(tile).toHaveTextContent('YF');
    });

    // 81 U26a, 87 A2: a value from before the profile existed is the system's: «System», and the «S» on the coloured disc
    // the Files page gives to what the installation itself uploaded (user 0).
    it('names the value from before the profile «System», with the «S» of the Files page', () => {
        const t = get(_);
        mount({rows: [change(21, {source: 'legacy', previous: null, has_previous: false, previous_source: null}), change(22, {source: 'justetf'})], total: 2});
        const system = screen.getByTestId('profile-change-who-21');
        expect(system).toHaveAttribute('data-source', 'legacy');
        expect(system).toHaveTextContent(t('assets.profile.changes.who.system'));
        expect(system.querySelector('[data-avatar] img.actual-img')?.getAttribute('src')).toBe(initialAvatarDataUrl(t('assets.profile.changes.who.system'), 'uploader:0'));
        expect(screen.getByTestId('profile-change-who-22').querySelector('[data-avatar]'), 'a source drew an avatar').toBeNull();
    });

    it('forgets one row only after the confirmation, and nothing on cancel', async () => {
        const {onforget} = mount();
        await openRowMenu('10');
        await fireEvent.click(await screen.findByTestId('profile-change-forget-10'));
        await screen.findByTestId('profile-changes-confirm');
        expect(onforget).not.toHaveBeenCalled();
        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));
        expect(onforget).not.toHaveBeenCalled();

        await openRowMenu('10');
        await fireEvent.click(await screen.findByTestId('profile-change-forget-10'));
        await screen.findByTestId('profile-changes-confirm');
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(onforget).toHaveBeenCalledWith([10]));
    });

    it('forgets the rows chosen together, after one confirmation', async () => {
        const {onforget} = mount();
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-9'));
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-variant', 'top');
        expect(screen.getByTestId('toolbar-action-forget-count').textContent?.trim(), '«Dimentica» says how many rows it takes').toBe('2');
        await fireEvent.click(await screen.findByTestId('toolbar-action-forget'));
        await screen.findByTestId('profile-changes-confirm');
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(onforget).toHaveBeenCalledTimes(1));
        expect([...(onforget.mock.calls[0] as unknown as [number[]])[0]].sort((a, b) => a - b)).toEqual([9, 11]);
    });

    it('nothing chosen: the bar’s slot at the top of the table is empty', () => {
        mount();
        expect(screen.getByTestId('dt-selection-top').textContent?.trim()).toBe('');
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();
    });

    it('pages by the server, in the table’s balloon: the range, and the next page asked of the host', async () => {
        const {onpage} = mount({total: 45, page: 1});
        const pager = screen.getByTestId('profile-changes-pager');
        expect(pager).toHaveAttribute('data-from', '21');
        expect(pager).toHaveAttribute('data-to', '23');
        expect(pager).toHaveAttribute('data-total', '45');
        const balloon = within(pager).getByTestId('data-table-pagination');
        expect(screen.getByTestId('dt-dock')).toContainElement(balloon);
        expect(within(pager).getByTestId('pagination-prev')).not.toBeDisabled();
        await fireEvent.click(within(pager).getByTestId('pagination-next'));
        expect(onpage).toHaveBeenCalledWith(2);
        await fireEvent.click(within(pager).getByTestId('pagination-prev'));
        expect(onpage).toHaveBeenCalledWith(0);
    });

    it('reads the page size the server answers (CF-2): the range and the last page follow it', () => {
        mount({total: 45, page: 1, pageSize: 10});
        const pager = screen.getByTestId('profile-changes-pager');
        expect(pager).toHaveAttribute('data-from', '11');
        expect(pager).toHaveAttribute('data-to', '13');
    });

    it('drops the selection when another page comes: «Dimentica» never reaches rows no longer shown', async () => {
        const onforget = vi.fn(async () => undefined);
        const props = {rows: ROWS, voices: VOICES, total: 45, page: 0, pageSize: 20, sources: {}, showVoice: true, onforget, onpage: vi.fn(), storageKey: 'test-profile-changes'};
        const {rerender} = render(ProfileChangesTable, {props});
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        expect(await screen.findByTestId('toolbar-action-forget')).toBeInTheDocument();

        await rerender({...props, page: 1, rows: [change(31), change(30)]});

        await waitFor(() => expect(screen.queryByTestId('toolbar-action-forget')).toBeNull());
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-30'));
        await fireEvent.click(await screen.findByTestId('toolbar-action-forget'));
        await screen.findByTestId('profile-changes-confirm');
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(onforget).toHaveBeenCalledWith([30]));
    });

    it('on a phone shows one column: the two values over the day, the voice and who wrote it (shot 14)', async () => {
        const matchMedia = vi.fn((query: string) => ({matches: query.includes('max-width'), media: query, addEventListener: vi.fn(), removeEventListener: vi.fn()}));
        vi.stubGlobal('matchMedia', matchMedia);
        try {
            mount();
            await waitFor(() => expect(screen.queryByTestId('dt-header-when')).toBeNull());
            expect(screen.queryByTestId('dt-header-voice')).toBeNull();
            expect(screen.queryByTestId('dt-header-who')).toBeNull();
            expect(screen.getByTestId('dt-header-what')).toBeInTheDocument();
            const detail = screen.getByTestId('profile-change-detail-10');
            expect(detail).toContainElement(screen.getByTestId('profile-change-who-10'));
            expect(within(screen.getByTestId('profile-change-detail-11')).getByTestId('enricher-tile-justetf'), 'the source’s icon on a phone too').toBeInTheDocument();
            expect(screen.getByTestId('profile-change-before-10')).toBeInTheDocument();
            expect(screen.queryByTestId('profile-change-before-9'), 'no value before the first').toBeNull();
            expect(screen.getByTestId('profile-change-who-10')).toHaveTextContent('anna');
        } finally {
            vi.unstubAllGlobals();
        }
    });

    it('DF-8h-2: a number is compact in the table, its whole value to copy, its decimals lined up with its column', () => {
        const DURATION = {key: 'modified_duration', shape: 'number', unit: 'years', groups: ['bond'], volatile: false} as unknown as ProfileVoice;
        const rows = [change(21, {key: 'modified_duration', value: '1.123456789', previous: '10'}), change(22, {key: 'modified_duration', value: '12.5', previous: '0.5'})];
        mount({rows, voices: {modified_duration: DURATION}, total: rows.length});
        const after = (id: number) => screen.getByTestId(`profile-change-after-${id}`);
        const before = (id: number) => screen.getByTestId(`profile-change-before-${id}`);
        expect(after(21).textContent).toMatch(/^1\.12\b/);
        expect(after(21).getAttribute('data-copy-text')).toMatch(/^1\.123456789\b/);
        expect(after(22).textContent).toMatch(/^12\.50\b/);
        expect(after(22).hasAttribute('data-copy-text')).toBe(false);
        expect(before(21).textContent).toMatch(/^10\b/);
        expect(before(22).textContent).toMatch(/^0\.5\b/);
    });

    it('closes the pager at the ends', async () => {
        const props = {rows: ROWS, voices: VOICES, total: 6, page: 0, pageSize: 3, sources: {}, showVoice: true, onforget: vi.fn(async () => undefined), onpage: vi.fn(), storageKey: 'test-profile-changes'};
        const {rerender} = render(ProfileChangesTable, {props});
        const pager = () => within(screen.getByTestId('profile-changes-pager'));
        expect(pager().getByTestId('pagination-prev')).toBeDisabled();
        expect(pager().getByTestId('pagination-next')).not.toBeDisabled();

        await rerender({...props, page: 1});

        await waitFor(() => expect(pager().getByTestId('pagination-next')).toBeDisabled());
        expect(pager().getByTestId('pagination-prev')).not.toBeDisabled();
    });

    it.each([
        ['fewer changes than a page', 3, 20],
        ['exactly one page of them', 20, 20],
    ])('%s: no page selector, which would only float over the rows', (_case, total, pageSize) => {
        mount({total, pageSize});
        expect(screen.getByTestId('profile-change-what-11'), 'barrier: the table is drawn').toBeInTheDocument();
        expect(screen.queryByTestId('profile-changes-pager')).toBeNull();
    });
});
