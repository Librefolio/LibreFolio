// @vitest-environment jsdom
/**
 * Uploader column contract: real FilesTable, DataTable and enum popover.
 * Only transport, notification delivery and preference persistence are boundaries.
 * Synthetic text files deliberately have no preview images: the uploader image
 * can be addressed through its identified row/column without a made-up cell hook.
 * Parent URL serialization and list/grid composition belong to a page-level E2E.
 *
 * Scope contract (decision 36, last block): a static file is common or personal.
 * The static table shows it in the `scope` column as a badge — read through the
 * variant the DataTable publishes (`data-badge-variant`: info for common, default
 * for personal), never its words — filterable by scope. A row offers the opposite
 * scope to whoever may manage the file (`can_delete !== false`): `share` on a
 * personal file, `makePersonal` on a common one, each handing the file and the
 * scope it asks for to `onScopeChange`; asking for a confirmation is the page's
 * job, not the table's. `delete` follows the same gate, static and BRIM alike; a
 * row without `can_delete` keeps both, as rows did before the field. Row actions
 * are reached as a user reaches them: the row's kebab (`row-actions-<id>`) opens
 * the menu, whose entries are `context-menu-action-<action id>`.
 *
 * The uploader directory lasts the session (PERF-1): a table mounted again (the
 * Files tabs) shares it, a lookup still out included; an uploader the directory
 * does not hold is worth one more read, never another; a failed lookup,
 * «Aggiorna» and a deleted account ask again. The BRIM table's import-plugin
 * list is the session's too, and a plugin settings write reads it again. The
 * cases that count requests answer with `DIRECTORY`, which holds every uploader
 * of the fixtures; each case still runs on an account entered afresh.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import type {BrimFile, FileData, UploadedFile} from '$lib/types';
import type {FilterValue} from '$lib/components/table/types';
import {clientSessionUserId, getClientSessionUserId, transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {loadUserDirectory} from '$lib/stores/reference/userDirectory';
import {savePluginSettings} from '$lib/features/plugin-settings/pluginSettingsApi';
import FilesTable from './FilesTable.svelte';
import {initialAvatarDataUrl, SYSTEM_AVATAR_SEED} from '$lib/utils/files/initialAvatar';
import en from '$lib/i18n/en.json';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';

const boundary = vi.hoisted(() => ({
    searchUsers: vi.fn(),
    listPlugins: vi.fn(),
    saveSettings: vi.fn(),
    notify: vi.fn(),
}));

vi.mock('$lib/api', () => ({
    zodiosApi: {
        search_users_endpoint_api_v1_users_search_get: boundary.searchUsers,
        list_plugins_api_v1_brokers_import_plugins_get: boundary.listPlugins,
        update_plugin_settings_api_v1_settings_plugins_bulk_patch: boundary.saveSettings,
    },
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: boundary.notify}));
vi.mock('$lib/utils/storage', () => ({getUserStorageKey: (key: string) => `review-uploader-${key}`}));

type TableType = 'static' | 'brim';
const UPLOADED_AT = '2024-03-15T12:00:00Z';
const USER_IDS = {zephyr: 7, atlas10: 41, atlas2: 91, unknown: 8080};
const USERS = [
    {id: USER_IDS.zephyr, username: 'Review Zephyr', avatar_url: '/review/zephyr.svg'},
    // The generated client permits array-valued nullable fields.
    {id: USER_IDS.atlas10, username: 'Review Atlas 10', avatar_url: ['/review/atlas.svg?owned=yes']},
    {id: USER_IDS.atlas2, username: 'Review Atlas 2', avatar_url: null},
    {id: 9999, username: 'Review No Files', avatar_url: null},
];
/** `USERS` plus the one `filesFor` leaves unknown: a directory that holds every uploader of the fixtures. */
const DIRECTORY = {items: [...USERS, {id: USER_IDS.unknown, username: 'Review Late', avatar_url: null}]};
/** The directory a replacement account gets: every uploader of the fixtures, `atlas2` renamed. */
const REPLACEMENT = {items: DIRECTORY.items.map((user) => (user.id === USER_IDS.atlas2 ? {id: user.id, username: 'Review Replacement', avatar_url: null} : user))};

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((yes, no) => {
        resolve = yes;
        reject = no;
    });
    return {promise, resolve, reject};
}

function filesFor(type: TableType): FileData[] {
    const owners: Array<{id: string; uploader: number | null}> = [
        {id: 'zephyr', uploader: USER_IDS.zephyr},
        {id: 'atlas10', uploader: USER_IDS.atlas10},
        {id: 'atlas2', uploader: USER_IDS.atlas2},
        {id: 'unknown', uploader: USER_IDS.unknown},
    ];
    // Null is a valid BRIM wire value. UploadFileInfo requires a numeric owner;
    // do not fabricate a schema-valid static response by casting null to number.
    if (type === 'brim') owners.push({id: 'none', uploader: null});
    return owners.map(({id, uploader}) => {
        const common = {size_bytes: 128, uploaded_at: UPLOADED_AT};
        if (type === 'brim') {
            return {
                ...common,
                file_id: id,
                filename: `review-${id}.txt`,
                status: 'uploaded',
                uploaded_by_user_id: uploader,
                target_broker_id: null,
            } satisfies BrimFile;
        }
        if (uploader === null) throw new Error('Static fixture requires an uploader');
        return {
            ...common,
            id,
            original_name: `review-${id}.txt`,
            mime_type: 'text/plain',
            uploaded_by_user_id: uploader,
            scope: 'common',
            url: `/review/files/${id}`,
        } satisfies UploadedFile;
    });
}

function root(type: TableType): HTMLElement {
    return screen.getByTestId(`files-table-${type}`);
}

function ids(table: HTMLElement): string[] {
    return [...table.querySelectorAll('tbody tr[data-row-id]')].map((row) => row.getAttribute('data-row-id')!);
}

function uploaderCell(table: HTMLElement, id: string): HTMLTableCellElement {
    const header = within(table).getByTestId('dt-header-uploader') as HTMLTableCellElement;
    const row = table.querySelector<HTMLTableRowElement>(`tbody tr[data-row-id="${id}"]`);
    if (!row) throw new Error(`Owned row ${id} not on the single fixture page: ${ids(table).join(', ')}`);
    // This is not a positional data lookup: the column comes from its identity,
    // including any selection/broker columns the real table inserts.
    const cell = row.cells.item(header.cellIndex);
    if (!cell) throw new Error(`Uploader cell absent for owned row ${id}`);
    return cell;
}

function imageIn(element: HTMLElement): HTMLImageElement {
    const images = element.querySelectorAll('img');
    expect(images).toHaveLength(1);
    const image = element.querySelector('img');
    if (!image) throw new Error('Expected the identified uploader image');
    return image;
}

async function openUploaderFilter(table: HTMLElement): Promise<HTMLElement> {
    await fireEvent.click(within(table).getByTestId('col-filter-trigger-uploader'));
    const popover = await within(table).findByTestId('column-filter');
    expect(popover).toHaveAttribute('data-filter-type', 'enum');
    return popover;
}

async function settled(type: TableType) {
    await waitFor(() => expect(root(type)).toHaveAttribute('data-users-state', 'ready'));
    expect(root(type)).toHaveAttribute('data-busy', 'false');
    return root(type);
}

function mount(type: TableType, initialFilters?: Record<string, FilterValue>) {
    const onFiltersChange = vi.fn();
    const result = render(FilesTable, {type, files: filesFor(type), onDelete: vi.fn(), initialFilters, onFiltersChange});
    return {...result, onFiltersChange};
}

let previousUser: string | null;
beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => {
    boundary.searchUsers.mockReset().mockResolvedValue({items: USERS});
    boundary.listPlugins.mockReset().mockResolvedValue([]);
    boundary.saveSettings.mockReset().mockResolvedValue({});
    boundary.notify.mockReset();
    // Isolate the real table's hard-coded storageKey without clearing anyone
    // else's storage or importing the authentication/network tree.
    vi.stubGlobal('localStorage', {getItem: () => null, setItem: vi.fn(), removeItem: vi.fn()});
    previousUser = getClientSessionUserId();
    transitionClientSession('review-uploader-session');
});
afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    transitionClientSession(previousUser);
    vi.unstubAllGlobals();
});

describe.each(['static', 'brim'] as const)('FilesTable %s uploaders', (type) => {
    it('loads all active users once, retaining rows while the lookup is pending', async () => {
        const request = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(request.promise);
        mount(type);
        const table = root(type);
        expect(table).toHaveAttribute('data-users-state', 'loading');
        expect(table).toHaveAttribute('data-busy', 'true');
        expect(table).toHaveAttribute('aria-busy', 'true');
        const before = ids(table);
        expect(before).toContain('atlas2');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('#91');
        expect(boundary.searchUsers).toHaveBeenCalledExactlyOnceWith({queries: {q: ''}});

        request.resolve({items: USERS});
        await settled(type);
        expect(ids(table)).toEqual(before);
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
        expect(table).toHaveAttribute('aria-busy', 'false');
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it('renders normalized avatar URLs and hides a failed native image without losing the username', async () => {
        mount(type);
        const table = await settled(type);
        const cell = uploaderCell(table, 'atlas10');
        const image = imageIn(cell);
        expect(image).toHaveAttribute('src', '/review/atlas.svg?owned=yes&img_preview=32x32');
        expect(image).toHaveAttribute('alt', '');
        expect(image).toHaveAttribute('width', '20');
        expect(image).toHaveAttribute('height', '20');
        const plain = imageIn(uploaderCell(table, 'zephyr'));
        expect(plain).toHaveAttribute('src', '/review/zephyr.svg?img_preview=32x32');
        expect(imageIn(uploaderCell(table, 'atlas2')).getAttribute('src')).toMatch(/^data:image\/svg\+xml,/);
        const fallbackIcon = image.nextElementSibling?.querySelector('svg');
        expect(fallbackIcon).toBeInTheDocument();
        expect(image).toBeVisible();

        await fireEvent.error(image);
        expect(image).not.toBeVisible();
        // Assert retained fallback markup, not a pretend Tailwind visibility
        // transition in jsdom. Circular clipping / CSS reveal need a browser.
        expect(fallbackIcon).toBeInTheDocument();
        expect(cell).toHaveTextContent('Review Atlas 10');
        expect(plain).toBeVisible();
    });

    it('searches by username and numeric ID, retaining multi-selection and unused options', async () => {
        const {onFiltersChange} = mount(type);
        const table = await settled(type);
        const unfilteredIds = ids(table);
        const popover = await openUploaderFilter(table);
        const controls = within(popover);
        expect(controls.queryByTestId('filter-enum-option-9999')).toBeNull();
        expect(controls.getByTestId('filter-enum-option-8080')).toBeInTheDocument();
        const knownOptionIds = new Set(['filter-enum-option-7', 'filter-enum-option-41', 'filter-enum-option-91']);
        const knownOptionOrder = [...popover.querySelectorAll('[data-testid^="filter-enum-option-"]')].map((option) => option.getAttribute('data-testid')).filter((id): id is string => id !== null && knownOptionIds.has(id));
        expect(knownOptionOrder).toEqual(['filter-enum-option-91', 'filter-enum-option-41', 'filter-enum-option-7']);

        await fireEvent.input(controls.getByTestId('filter-enum-search'), {target: {value: '  aTLAs 2  '}});
        expect(controls.getByTestId('filter-enum-option-91')).toHaveTextContent('Review Atlas 2');
        expect(controls.queryByTestId('filter-enum-option-41')).toBeNull();
        await fireEvent.click(controls.getByTestId('filter-enum-option-91'));
        await waitFor(() => expect(ids(table)).toEqual(['atlas2']));
        expect(controls.getByTestId('filter-enum-option-91')).toHaveAttribute('data-checked', 'true');

        await fireEvent.input(controls.getByTestId('filter-enum-search'), {target: {value: '8080'}});
        await fireEvent.click(controls.getByTestId('filter-enum-option-8080'));
        await waitFor(() => expect(new Set(ids(table))).toEqual(new Set(['atlas2', 'unknown'])));
        expect(onFiltersChange).toHaveBeenLastCalledWith({uploader: {type: 'enum', selected: ['91', '8080']}});

        await fireEvent.click(controls.getByTestId('filter-enum-search-clear'));
        expect(controls.getByTestId('filter-enum-option-91')).toHaveAttribute('data-checked', 'true');
        expect(controls.getByTestId('filter-enum-option-8080')).toHaveAttribute('data-checked', 'true');
        expect(controls.getByTestId('filter-enum-option-41')).toHaveAttribute('data-checked', 'false');
        // Filtering rows never removes an option whose rows are now off-screen.
        expect(controls.getByTestId('filter-enum-option-7')).toBeInTheDocument();
        await fireEvent.click(controls.getByTestId('column-filter-reset'));
        await waitFor(() => expect(ids(table)).toEqual(unfilteredIds));
        expect(onFiltersChange).toHaveBeenLastCalledWith({});
    });

    it('deduplicates uploader options without collapsing files belonging to the same uploader', async () => {
        const files = filesFor(type);
        const original = files.find((file) => file.uploaded_by_user_id === USER_IDS.atlas2);
        if (!original) throw new Error('Owned Atlas fixture is missing');
        const duplicate: FileData = type === 'static' ? {...(original as UploadedFile), id: 'atlas2-copy', original_name: 'review-atlas2-copy.txt'} : {...(original as BrimFile), file_id: 'atlas2-copy', filename: 'review-atlas2-copy.txt'};
        render(FilesTable, {type, files: [...files, duplicate], onDelete: vi.fn()});
        const table = await settled(type);
        expect(ids(table)).toEqual(expect.arrayContaining(['atlas2', 'atlas2-copy']));
        const popover = await openUploaderFilter(table);
        const controls = within(popover);
        expect(controls.getAllByTestId('filter-enum-option-91')).toHaveLength(1);
        await fireEvent.click(controls.getByTestId('filter-enum-option-91'));
        expect(ids(table)).toEqual(['atlas2', 'atlas2-copy']);
    });

    it('uses the enum icon candidate chain when an avatar fails', async () => {
        mount(type);
        const popover = await openUploaderFilter(await settled(type));
        const option = within(popover).getByTestId('filter-enum-option-41');
        const image = imageIn(option);
        expect(image).toHaveAttribute('src', '/review/atlas.svg?owned=yes&img_preview=32x32');
        expect(image).toHaveAttribute('referrerpolicy', 'no-referrer');
        await fireEvent.error(image);
        expect(image.getAttribute('src')).toMatch(/^data:image\/svg\+xml,/);
        expect(option).toHaveTextContent('Review Atlas 10');
        expect(option).toHaveAttribute('data-checked', 'false');
    });

    it('sorts known uploaders by natural username order, not their IDs or filenames', async () => {
        mount(type);
        const table = await settled(type);
        const sort = within(table).getByTestId('dt-sort-uploader');
        const knownIds = new Set(['zephyr', 'atlas10', 'atlas2']);
        const knownOrder = () => ids(table).filter((id) => knownIds.has(id));
        await fireEvent.click(sort);
        expect(knownOrder()).toEqual(['atlas2', 'atlas10', 'zephyr']);
        await fireEvent.click(sort);
        expect(knownOrder()).toEqual(['zephyr', 'atlas10', 'atlas2']);
        await fireEvent.click(sort);
        expect(knownOrder()).toEqual(['zephyr', 'atlas10', 'atlas2']);
    });

    it('accepts the uploader URL-key contract before and after lookup completion', async () => {
        const request = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(request.promise);
        const {onFiltersChange} = mount(type, {uploader: {type: 'enum', selected: ['41', '8080']}});
        const table = root(type);
        await waitFor(() => expect(ids(table)).toEqual(['atlas10', 'unknown']));
        request.resolve({items: USERS});
        await settled(type);
        expect(ids(table)).toEqual(['atlas10', 'unknown']);
        expect(onFiltersChange).toHaveBeenLastCalledWith({uploader: {type: 'enum', selected: ['41', '8080']}});
        const popover = await openUploaderFilter(table);
        expect(within(popover).getByTestId('filter-enum-option-41')).toHaveAttribute('data-checked', 'true');
        expect(within(popover).getByTestId('filter-enum-option-8080')).toHaveAttribute('data-checked', 'true');
    });

    it('publishes a warning on lookup failure and preserves every owned file', async () => {
        const request = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(request.promise);
        mount(type);
        const table = root(type);
        const before = ids(table);
        expect(before).toContain('zephyr');
        request.reject(new Error('review-lookup-failed'));
        await waitFor(() => expect(table).toHaveAttribute('data-users-state', 'error'));
        expect(table).toHaveAttribute('data-busy', 'false');
        expect(ids(table)).toEqual(before);
        expect(boundary.notify).toHaveBeenCalledExactlyOnceWith(
            expect.objectContaining({
                name: 'files.uploaders.failed',
                detail: {reason: 'review-lookup-failed'},
                toast: expect.objectContaining({variant: 'warning'}),
            }),
        );
        const popover = await openUploaderFilter(table);
        await fireEvent.click(within(popover).getByTestId('filter-enum-option-8080'));
        expect(ids(table)).toEqual(['unknown']);
    });
});

describe('FilesTable absent and stale uploader identities', () => {
    it('keeps null BRIM owners distinct from unknown numeric IDs and known accounts', async () => {
        mount('brim');
        const table = await settled('brim');
        const popover = await openUploaderFilter(table);
        const controls = within(popover);
        expect(controls.getByTestId('filter-enum-option-__none__')).toBeInTheDocument();
        expect(controls.getByTestId('filter-enum-option-8080')).toBeInTheDocument();
        await fireEvent.click(controls.getByTestId('filter-enum-option-__none__'));
        expect(ids(table)).toEqual(['none']);
        await fireEvent.click(controls.getByTestId('filter-enum-option-8080'));
        expect(new Set(ids(table))).toEqual(new Set(['none', 'unknown']));
        expect(controls.getByTestId('filter-enum-option-91')).toHaveAttribute('data-checked', 'false');
    });

    it('treats an empty successful lookup as ready, with numeric fallback identities still usable', async () => {
        boundary.searchUsers.mockResolvedValue({items: []});
        mount('static');
        const table = await settled('static');
        expect(uploaderCell(table, 'zephyr')).toHaveTextContent('#7');
        const popover = await openUploaderFilter(table);
        await fireEvent.click(within(popover).getByTestId('filter-enum-option-7'));
        expect(ids(table)).toEqual(['zephyr']);
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it('stays idle without an identity, then loads names when an account arrives', async () => {
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        transitionClientSession(null);
        mount('static');
        const table = root('static');
        await tick();
        expect(table).toHaveAttribute('data-users-state', 'idle');
        expect(table).toHaveAttribute('data-busy', 'false');
        expect(table).toHaveAttribute('aria-busy', 'false');
        expect(boundary.searchUsers).not.toHaveBeenCalled();
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('#91');

        transitionClientSession('review-new-login');
        await settled('static');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
        expect(boundary.searchUsers).toHaveBeenCalledExactlyOnceWith({queries: {q: ''}});
    });

    it('clears resolved names on account replacement and refetches for that identity only once', async () => {
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        mount('static');
        const table = await settled('static');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
        const replacement = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(replacement.promise);

        transitionClientSession('review-replacement');
        await tick();
        expect(table).toHaveAttribute('data-users-state', 'loading');
        expect(table).toHaveAttribute('data-busy', 'true');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('#91');
        expect(uploaderCell(table, 'atlas2')).not.toHaveTextContent('Review Atlas 2');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
        expect(boundary.searchUsers).toHaveBeenLastCalledWith({queries: {q: ''}});
        transitionClientSession('review-replacement');
        await tick();
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);

        replacement.resolve(REPLACEMENT);
        await settled('static');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Replacement');
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it.each(['resolve', 'reject'] as const)('keeps replacement names ready when the previous account lookup later %ss', async (outcome) => {
        const oldRequest = deferred<{items: typeof USERS}>();
        const replacement = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(oldRequest.promise).mockReturnValueOnce(replacement.promise);
        mount('static');
        const table = root('static');
        expect(table).toHaveAttribute('data-users-state', 'loading');
        transitionClientSession('review-replacement');
        await tick();
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
        replacement.resolve(REPLACEMENT);
        await settled('static');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Replacement');

        if (outcome === 'resolve') oldRequest.resolve({items: USERS});
        else oldRequest.reject(new Error('obsolete-account-request'));
        // Consume the precise response before asserting its lack of side effects.
        await oldRequest.promise.catch(() => undefined);
        await tick();
        expect(table).toHaveAttribute('data-users-state', 'ready');
        expect(table).toHaveAttribute('data-busy', 'false');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Replacement');
        expect(uploaderCell(table, 'atlas2')).not.toHaveTextContent('Review Atlas 2');
        expect(boundary.notify).not.toHaveBeenCalled();
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
    });

    it('clears resolved names on logout and settles idle without fetching', async () => {
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        mount('static');
        const table = await settled('static');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
        transitionClientSession(null);
        await tick();
        expect(table).toHaveAttribute('data-users-state', 'idle');
        expect(table).toHaveAttribute('data-busy', 'false');
        expect(table).toHaveAttribute('aria-busy', 'false');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('#91');
        expect(uploaderCell(table, 'atlas2')).not.toHaveTextContent('Review Atlas 2');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it.each(['resolve', 'reject'] as const)('stays idle after logout when an outstanding lookup later %ss', async (outcome) => {
        const request = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(request.promise);
        mount('static');
        const table = root('static');
        expect(table).toHaveAttribute('data-users-state', 'loading');
        transitionClientSession(null);
        await tick();
        expect(table).toHaveAttribute('data-users-state', 'idle');
        expect(table).toHaveAttribute('data-busy', 'false');
        expect(table).toHaveAttribute('aria-busy', 'false');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);

        if (outcome === 'resolve') request.resolve({items: USERS});
        else request.reject(new Error('obsolete-request'));
        await request.promise.catch(() => undefined);
        await tick();
        expect(table).toHaveAttribute('data-users-state', 'idle');
        expect(table).toHaveAttribute('data-busy', 'false');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('#91');
        expect(uploaderCell(table, 'atlas2')).not.toHaveTextContent('Review Atlas 2');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it('unsubscribes on unmount so later identities cannot start a lookup', async () => {
        const subscribe = clientSessionUserId.subscribe;
        const unsubscribe = vi.fn();
        vi.spyOn(clientSessionUserId, 'subscribe').mockImplementation((run, invalidate) => {
            const stop = subscribe(run, invalidate);
            return () => {
                unsubscribe();
                stop();
            };
        });
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        const mounted = mount('static');
        await settled('static');
        expect(unsubscribe).not.toHaveBeenCalled();
        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);

        mounted.unmount();
        expect(screen.queryByTestId('files-table-static')).toBeNull();
        expect(unsubscribe).toHaveBeenCalledTimes(1);
        transitionClientSession('review-after-unmount');
        await tick();
        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it.each(['resolve', 'reject'] as const)('a table mounted while an unmounted one’s lookup is out shares it, and alone answers for it when it %ss', async (outcome) => {
        const request = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(request.promise);
        const old = mount('static');
        expect(root('static')).toHaveAttribute('data-users-state', 'loading');
        old.unmount();
        mount('static');
        const table = root('static');
        await tick();
        expect(table).toHaveAttribute('data-users-state', 'loading');
        expect(boundary.searchUsers, 'one lookup for the account, whoever mounted first').toHaveBeenCalledTimes(1);

        if (outcome === 'resolve') {
            request.resolve(DIRECTORY);
            await settled('static');
            expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
            expect(boundary.notify).not.toHaveBeenCalled();
        } else {
            request.reject(new Error('shared-lookup-failed'));
            await waitFor(() => expect(table).toHaveAttribute('data-users-state', 'error'));
            expect(boundary.notify, 'the table on screen warns once; the one gone says nothing').toHaveBeenCalledExactlyOnceWith(expect.objectContaining({name: 'files.uploaders.failed', detail: {reason: 'shared-lookup-failed'}}));
        }
        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);
    });
});

describe('FilesTable — the uploader directory lasts the session (PERF-1)', () => {
    /** Mount the table, wait for it to settle, and take it down again: one visit of a Files tab. */
    async function visit(type: TableType, files: FileData[] = filesFor(type)) {
        render(FilesTable, {type, files, onDelete: vi.fn()});
        await settled(type);
        cleanup();
    }

    it('switching between the Files tabs asks nothing more, and the names are there', async () => {
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        await visit('static');

        mount('brim');
        const table = await settled('brim');

        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
        await visit('static');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it('an uploader nobody knows is worth exactly one more read, never another', async () => {
        // `USERS` holds no 8080, and the server keeps answering so.
        mount('static');
        const table = await settled('static');
        expect(uploaderCell(table, 'unknown')).toHaveTextContent('#8080');
        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
        expect(boundary.searchUsers, 'the read, and one more for the unknown uploader').toHaveBeenCalledTimes(2);
        cleanup();

        await visit('brim');
        await visit('static');

        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it('a file of someone the held directory does not know reads it once more, and names them from then on', async () => {
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        await visit('static');
        boundary.searchUsers.mockResolvedValue({items: [...DIRECTORY.items, {id: 5150, username: 'Review Newcomer', avatar_url: null}]});
        const files: FileData[] = [...filesFor('static'), scopedFile('newcomer', 'common', true, 5150)];

        render(FilesTable, {type: 'static', files, onDelete: vi.fn()});
        const table = await settled('static');

        expect(uploaderCell(table, 'newcomer')).toHaveTextContent('Review Newcomer');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
        cleanup();
        await visit('static', files);
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
    });

    it.each(['fails', 'succeeds'] as const)('a table taken down with its lookup out, nobody else waiting: when it %s late, it says and asks nothing', async (end) => {
        const request = deferred<{items: typeof USERS}>();
        boundary.searchUsers.mockReturnValueOnce(request.promise);
        const mounted = mount('static');
        expect(root('static')).toHaveAttribute('data-users-state', 'loading');
        // The session's own lookup, waited on after the table's wait: what it settles with, the table has met first.
        const shared = loadUserDirectory();
        mounted.unmount();

        // `USERS` holds no 8080: a table still listening would ask once more for that uploader.
        if (end === 'fails') request.reject(new Error('review-late-failure'));
        else request.resolve({items: USERS});
        await shared.then(
            () => undefined,
            () => undefined,
        );
        // A macrotask boundary: whatever the table had still to do on that answer has run.
        await new Promise((resolve) => setTimeout(resolve, 0));

        expect(boundary.searchUsers).toHaveBeenCalledTimes(1);
        expect(boundary.notify).not.toHaveBeenCalled();
    });

    it('a failed lookup warns, keeps nothing, and the next table asks again', async () => {
        boundary.searchUsers.mockRejectedValueOnce(new Error('review-lookup-failed')).mockResolvedValue(DIRECTORY);
        mount('static');
        await waitFor(() => expect(root('static')).toHaveAttribute('data-users-state', 'error'));
        expect(boundary.notify).toHaveBeenCalledTimes(1);
        cleanup();

        mount('static');
        const table = await settled('static');

        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Atlas 2');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
        expect(boundary.notify).toHaveBeenCalledTimes(1);
    });

    it.each<[string, () => void]>([
        ['«Aggiorna»', () => requestPortfolioRefresh()],
        ['deleting an account', () => notifyPortfolioMutation('DELETE', '/api/v1/users/41')],
    ])('after %s the next table reads the directory again and shows the new names', async (_label, signal) => {
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        await visit('static');
        boundary.searchUsers.mockResolvedValue(REPLACEMENT);

        signal();
        mount('static');
        const table = await settled('static');

        expect(uploaderCell(table, 'atlas2')).toHaveTextContent('Review Replacement');
        expect(boundary.searchUsers).toHaveBeenCalledTimes(2);
    });

    it('the BRIM table reads the import plugins again after a plugin settings write, and not before', async () => {
        boundary.searchUsers.mockResolvedValue(DIRECTORY);
        await visit('brim');
        const held = boundary.listPlugins.mock.calls.length;

        await savePluginSettings([{family: 'brim', plugin_code: 'review_plugin', field_key: 'api_key', scope: 'system', secret_value: 'test-value'}]);
        mount('brim');
        await settled('brim');

        await waitFor(() => expect(boundary.listPlugins).toHaveBeenCalledTimes(held + 1));
        cleanup();
        await visit('brim');
        expect(boundary.listPlugins).toHaveBeenCalledTimes(held + 1);
    });
});

// ---------------------------------------------------------------------------
// Scope (decision 36): the scope column, the share / makePersonal actions, and
// delete behind the same can_delete gate.
// ---------------------------------------------------------------------------

type Scope = UploadedFile['scope'];

/** A static text file of the scope tests; `canDelete` undefined leaves the field out, as on a row that predates it. */
function scopedFile(id: string, scope: Scope, canDelete: boolean | undefined, uploader: number = USER_IDS.zephyr): UploadedFile {
    const file: UploadedFile = {
        id,
        original_name: `scope-${id}.txt`,
        mime_type: 'text/plain',
        size_bytes: 128,
        uploaded_at: UPLOADED_AT,
        uploaded_by_user_id: uploader,
        scope,
        url: `/review/files/${id}`,
    };
    return canDelete === undefined ? file : {...file, can_delete: canDelete};
}

/** Every static case of the block, all on the table's single page. */
function scopedFiles(): UploadedFile[] {
    return [scopedFile('own-personal', 'personal', true), scopedFile('own-common', 'common', true), scopedFile('foreign-common', 'common', false, USER_IDS.atlas10), scopedFile('legacy-common', 'common', undefined, USER_IDS.atlas10), scopedFile('legacy-personal', 'personal', undefined)];
}

function brimFile(id: string): BrimFile {
    return {file_id: id, filename: `scope-${id}.csv`, size_bytes: 128, uploaded_at: UPLOADED_AT, status: 'uploaded', uploaded_by_user_id: USER_IDS.zephyr, target_broker_id: null};
}

function mountScoped(type: TableType, files: FileData[]) {
    const onScopeChange = vi.fn();
    const onDelete = vi.fn();
    const onFiltersChange = vi.fn();
    render(FilesTable, {type, files, onDelete, onScopeChange, onFiltersChange});
    return {onScopeChange, onDelete, onFiltersChange};
}

function rowOf(table: HTMLElement, id: string): HTMLTableRowElement {
    const row = table.querySelector<HTMLTableRowElement>(`tbody tr[data-row-id="${id}"]`);
    if (!row) throw new Error(`Owned row ${id} not on the single fixture page: ${ids(table).join(', ')}`);
    return row;
}

/** The badge of a row's scope cell: the cell by its column id, the badge by the variant the DataTable publishes on it. */
function scopeBadge(table: HTMLElement, id: string): HTMLElement {
    const cell = rowOf(table, id).querySelector<HTMLElement>('td[data-column-id="scope"]');
    if (!cell) throw new Error(`Row ${id} has no scope cell`);
    const badge = cell.querySelector<HTMLElement>('[data-badge-variant]');
    if (!badge) throw new Error(`The scope cell of ${id} is not a badge`);
    return badge;
}

/** jsdom has no layout: the kebab gets a rect inside the viewport, or its menu closes as soon as it opens. */
function withLayout(element: HTMLElement): HTMLElement {
    vi.spyOn(element, 'getBoundingClientRect').mockReturnValue({x: 100, y: 100, top: 100, left: 100, right: 124, bottom: 124, width: 24, height: 24, toJSON: () => ({})} as DOMRect);
    return element;
}

/** Open a row's action menu from its kebab, as a user does. */
async function openRowMenu(table: HTMLElement, id: string): Promise<HTMLElement> {
    await fireEvent.click(withLayout(within(rowOf(table, id)).getByTestId(`row-actions-${id}`)));
    return screen.findByTestId('context-menu');
}

async function closeRowMenu(): Promise<void> {
    await fireEvent.keyDown(window, {key: 'Escape'});
    await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());
}

/**
 * The actions an open row menu offers, by the id in their testid, sorted. The whole set, so an absence always stands
 * beside what the same menu does offer — `download` is on every row.
 */
function menuActions(menu: HTMLElement): string[] {
    return [...menu.querySelectorAll<HTMLElement>('[data-testid^="context-menu-action-"]')].map((item) => (item.dataset.testid ?? '').replace(/^context-menu-action-/, '')).sort();
}

describe('FilesTable static scope (decision 36)', () => {
    it('shows each file’s scope as a badge: info for common, default for personal', async () => {
        mountScoped('static', scopedFiles());
        const table = await settled('static');
        expect(within(table).getByTestId('dt-header-scope')).toBeInTheDocument();
        expect(scopeBadge(table, 'own-common')).toHaveAttribute('data-badge-variant', 'info');
        expect(scopeBadge(table, 'foreign-common')).toHaveAttribute('data-badge-variant', 'info');
        expect(scopeBadge(table, 'legacy-common')).toHaveAttribute('data-badge-variant', 'info');
        expect(scopeBadge(table, 'own-personal')).toHaveAttribute('data-badge-variant', 'default');
        expect(scopeBadge(table, 'legacy-personal')).toHaveAttribute('data-badge-variant', 'default');
    });

    it('filters the files by scope, and reports the filter under the scope key', async () => {
        const {onFiltersChange} = mountScoped('static', scopedFiles());
        const table = await settled('static');
        const everything = ids(table);
        expect(new Set(everything)).toEqual(new Set(scopedFiles().map((file) => file.id)));

        await fireEvent.click(within(table).getByTestId('col-filter-trigger-scope'));
        const popover = await within(table).findByTestId('column-filter');
        expect(popover).toHaveAttribute('data-filter-type', 'enum');
        const controls = within(popover);
        expect(controls.getByTestId('filter-enum-option-common')).toHaveAttribute('data-checked', 'false');
        await fireEvent.click(controls.getByTestId('filter-enum-option-personal'));
        await waitFor(() => expect(new Set(ids(table))).toEqual(new Set(['own-personal', 'legacy-personal'])));
        expect(controls.getByTestId('filter-enum-option-personal')).toHaveAttribute('data-checked', 'true');
        expect(onFiltersChange).toHaveBeenLastCalledWith({scope: {type: 'enum', selected: ['personal']}});

        await fireEvent.click(controls.getByTestId('column-filter-reset'));
        await waitFor(() => expect(ids(table)).toEqual(everything));
        expect(onFiltersChange).toHaveBeenLastCalledWith({});
    });

    it('share, on a personal file the user may manage, hands the file and common to onScopeChange at once', async () => {
        const {onScopeChange, onDelete} = mountScoped('static', scopedFiles());
        const table = await settled('static');
        const menu = await openRowMenu(table, 'own-personal');
        expect(menuActions(menu)).toEqual(['copyLink', 'delete', 'download', 'share']);

        await fireEvent.click(within(menu).getByTestId('context-menu-action-share'));
        // At once: whether to ask first is the page's decision, not the table's.
        expect(onScopeChange).toHaveBeenCalledTimes(1);
        const [file, scope] = onScopeChange.mock.calls[0];
        expect(file).toMatchObject({id: 'own-personal', scope: 'personal'});
        expect(scope).toBe('common');
        expect(onDelete).not.toHaveBeenCalled();
    });

    it('makePersonal, on a common file the user may manage, hands the file and personal to onScopeChange at once', async () => {
        const {onScopeChange, onDelete} = mountScoped('static', scopedFiles());
        const table = await settled('static');
        const menu = await openRowMenu(table, 'own-common');
        expect(menuActions(menu)).toEqual(['copyLink', 'delete', 'download', 'makePersonal']);

        await fireEvent.click(within(menu).getByTestId('context-menu-action-makePersonal'));
        expect(onScopeChange).toHaveBeenCalledTimes(1);
        const [file, scope] = onScopeChange.mock.calls[0];
        expect(file).toMatchObject({id: 'own-common', scope: 'common'});
        expect(scope).toBe('personal');
        expect(onDelete).not.toHaveBeenCalled();
    });

    it('offers neither delete nor a scope action on a file the user may not manage (can_delete false)', async () => {
        mountScoped('static', scopedFiles());
        const table = await settled('static');
        const menu = await openRowMenu(table, 'foreign-common');
        expect(menuActions(menu)).toEqual(['copyLink', 'download']);
    });

    it('keeps delete and the scope action on rows without can_delete, as before the field', async () => {
        mountScoped('static', scopedFiles());
        const table = await settled('static');
        expect(menuActions(await openRowMenu(table, 'legacy-common'))).toEqual(['copyLink', 'delete', 'download', 'makePersonal']);
        await closeRowMenu();
        expect(menuActions(await openRowMenu(table, 'legacy-personal'))).toEqual(['copyLink', 'delete', 'download', 'share']);
    });
});

describe('FilesTable BRIM: no scope, delete behind the same gate (decision 36)', () => {
    it('has no scope column and no scope action; delete stays on a row without can_delete (control: today’s menu)', async () => {
        mountScoped('brim', [brimFile('brim-plain')]);
        const table = await settled('brim');
        // The BRIM columns are drawn: the absence below is of a column, not of a table.
        expect(within(table).getByTestId('dt-header-status')).toBeInTheDocument();
        expect(within(table).queryByTestId('dt-header-scope')).toBeNull();
        expect(rowOf(table, 'brim-plain').querySelector('td[data-column-id="scope"]')).toBeNull();
        expect(menuActions(await openRowMenu(table, 'brim-plain'))).toEqual(['delete', 'download']);
    });

    it('hides delete on a BRIM row whose can_delete is false, as on a static one', async () => {
        // BRIMFileInfo carries no can_delete today: the gate reads the row whatever the table's type, so a BRIM row that
        // does carry it is honoured.
        const locked: BrimFile = Object.assign(brimFile('brim-locked'), {can_delete: false});
        mountScoped('brim', [brimFile('brim-plain'), locked]);
        const table = await settled('brim');
        expect(menuActions(await openRowMenu(table, 'brim-plain'))).toEqual(['delete', 'download']);
        await closeRowMenu();
        expect(menuActions(await openRowMenu(table, 'brim-locked'))).toEqual(['download']);
    });
});

// K-9 (developer, 05/11): user 0 is no account, it is what the installation uploaded (the icons): «System», not «User #0».
describe.each(['static', 'brim'] as const)('FilesTable %s: the files the installation uploaded (user 0)', (type) => {
    it("names user 0 by the catalogue's «system» wording, never «#0», and keeps naming any other unknown user by number", async () => {
        const files = filesFor(type).map((file) => (('id' in file && file.id === 'zephyr') || ('file_id' in file && file.file_id === 'zephyr') ? {...file, uploaded_by_user_id: 0} : file));
        render(FilesTable, {type, files, onDelete: vi.fn()});
        const table = await settled(type);

        const system = uploaderCell(table, 'zephyr');
        expect(system).toHaveTextContent((en as unknown as {uploads: {systemUploader: string}}).uploads.systemUploader);
        expect(system).not.toHaveTextContent('#0');
        expect(uploaderCell(table, 'unknown'), 'an unknown account keeps its number').toHaveTextContent('#8080');
        // 87 A2: the disc the asset profile draws for the system too
        const label = (en as unknown as {uploads: {systemUploader: string}}).uploads.systemUploader;
        expect(system.querySelector('img')?.getAttribute('src')).toBe(initialAvatarDataUrl(label, SYSTEM_AVATAR_SEED));
    });
});

// 81 U21: a bulk «Download» asks first, on every table that draws the selection panel (the developer lost three images to a
// bulk «Delete» that ran at once, and the download started without a word). The page owns what «Delete» does and asks for
// its confirm through `requireConfirm` (`DataTable` shows the modal); the table owns «Download», so it asks here.
describe.each(['static', 'brim'] as const)('FilesTable %s: the bulk download asks first (81 U21)', (type) => {
    async function tickTwo() {
        const downloads = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
        const selectionActions = [{id: 'delete', icon: () => null, label: () => 'Delete', variant: 'danger' as const, onClick: vi.fn()}];
        render(FilesTable, {type, files: filesFor(type), onDelete: vi.fn(), selectionActions});
        await waitFor(() => expect(root(type)).toHaveAttribute('data-users-state', 'ready'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-zephyr'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-atlas10'));
        return downloads;
    }

    it('opens the confirmation and downloads nothing until the user confirms', async () => {
        const downloads = await tickTwo();
        await fireEvent.click(screen.getByTestId('toolbar-action-download'));
        expect(await screen.findByTestId('confirm-modal-confirm')).toBeInTheDocument();
        await new Promise((resolve) => setTimeout(resolve, 450));
        expect(downloads).not.toHaveBeenCalled();
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(downloads).toHaveBeenCalledTimes(2));
    });

    it('downloads nothing on Cancel and keeps the selection', async () => {
        const downloads = await tickTwo();
        await fireEvent.click(screen.getByTestId('toolbar-action-download'));
        await fireEvent.click(await screen.findByTestId('confirm-modal-cancel'));
        await new Promise((resolve) => setTimeout(resolve, 450));
        expect(downloads).not.toHaveBeenCalled();
        expect(screen.getByTestId('dt-row-checkbox-zephyr')).toHaveAttribute('data-state', 'checked');
    });
});

// CF-1 (developer, 23/12): a failed file says why, in the user's language, from the refusal's code and context the
// server saved; a file that failed before has no code and says the plugin's own sentence, as the import wizard does.
describe('FilesTable BRIM: why a file failed (CF-1)', () => {
    const failed = (id: string, extra: Partial<BrimFile>): BrimFile => ({...brimFile(id), status: 'failed', ...extra});

    /** The status cell of a row, and the bubble its badge opens. */
    function statusCell(table: HTMLElement, id: string): HTMLElement {
        const cell = rowOf(table, id).querySelector<HTMLElement>('td[data-column-id="status"]');
        if (!cell) throw new Error(`Row ${id} has no status cell`);
        return cell;
    }

    async function explanation(table: HTMLElement, id: string): Promise<string> {
        await fireEvent.click(within(statusCell(table, id)).getByTestId('file-status-reason'));
        const bubble = await screen.findByTestId('tooltip-content');
        return bubble.textContent ?? '';
    }

    it('translates the refusal by its code, with its context', async () => {
        mountScoped('brim', [failed('brim-coded', {error_message: "Plugin 'Generic CSV' cannot parse file 'x.csv': required column 'date' not found in the CSV header", error_code: 'missing_columns', error_context: {columns: 'date', count: 1}})]);
        const table = await settled('brim');
        const reason = get(_)('importWizard.parseRefusal.missing_columns', {values: {columns: 'date', count: 1}});
        expect(reason).toContain('date');
        expect(within(statusCell(table, 'brim-coded')).getByTestId('file-status-reason')).toHaveTextContent(get(_)('fileStatus.failed'));
        expect(await explanation(table, 'brim-coded')).toBe(reason);
    });

    it("says the plugin's own sentence for a file that failed without a code", async () => {
        mountScoped('brim', [failed('brim-old', {error_message: 'the header row was not found'})]);
        const table = await settled('brim');
        expect(await explanation(table, 'brim-old')).toBe('The header row was not found.');
    });

    it('keeps a plain badge when there is nothing to say, and on a file that did not fail', async () => {
        mountScoped('brim', [failed('brim-silent', {}), {...brimFile('brim-parsed'), status: 'parsed'}]);
        const table = await settled('brim');
        for (const id of ['brim-silent', 'brim-parsed']) {
            expect(statusCell(table, id).querySelector('[data-badge-variant]')).not.toBeNull();
            expect(within(statusCell(table, id)).queryByTestId('file-status-reason')).toBeNull();
        }
    });
});
