// @vitest-environment jsdom
/**
 * BrokerImportFilesModal — bulk delete of a broker's BRIM report files (backlog W-B37, decision 36).
 *
 * The contract under test. `GET /brokers/import/files` lists the broker's reports, and each item (`BRIMFileListItem`)
 * says whether the user may delete it: `can_delete`. A bulk delete — rows ticked, the bar's «Delete», the destructive
 * confirmation — sends a DELETE only for the selected files whose `can_delete` is not false, as the Files page does.
 *
 * Since 77 SEL-D the table draws its own selection panel (the rule of Q-SEL-1 and Q-SEL-9): «Delete» counts only the
 * selected files the user may delete and acts on those only, so the number says it before the click; with none of
 * them deletable «Delete» is not offered. The modal's own guard (`handleDeleteMultiple` leaves out a file it may not
 * delete, with the notice `file.delete.skipped`) stays as the safety net, but no click reaches it any more: no notice
 * follows a delete from the bar. The success toast counts the deleted files.
 *
 * Today (`588ee99c7`) `handleDeleteMultiple` sends a DELETE for every selected id and reports the 403s in the error
 * banner: the first two tests are red on their first assertion, the DELETEs sent. The third is the green guard of a
 * selection the user may wholly delete; the last is a control of the harness.
 *
 * The harness. The component runs as in the app — the modal, FilesTable, DataTable and its panel, ConfirmModal and the
 * generated client (Zodios on axios, `validate: 'response'`) — and only the transport is faked:
 * `axiosInstance.defaults.adapter` answers as a server holding the broker's files would. A DELETE of a file whose
 * `can_delete` is false is refused with a 403, as the backend refuses it; an accepted one removes the file, so the list
 * asked again afterwards holds what is left. The real client is the point: the list answer is parsed by
 * `BRIMFileListItem`, and Zod drops every key a schema does not declare, so `can_delete` reaching the modal is part of
 * what is proved here — and every fixture must carry every required field of that schema, `can_delete` included (the
 * control shows the refusal of one that does not).
 *
 * What is read, and how:
 *   - the DELETEs, as the transport received them;
 *   - `notify`, spied with its real body kept, so the notice's toast still reaches the real toast store;
 *   - the toasts, from that store, by variant;
 *   - the counts, as numbers: `$_` (and `$t`, the same store) is wrapped to record each key with its values and the
 *     text it returned, so a toast is tied to the call that worded it by the identity of that text, never by reading it;
 *   - which confirmation opened (this ConfirmModal carries no testId): by the values its message was formatted with.
 *
 * The end of the operation: `confirmBulkDelete` clears the table's selection only once `handleDeleteMultiple` has
 * returned, and the bar's «Delete» goes with it. The modal publishes no busy state for a delete, so that is the
 * barrier every test waits on before reading anything. Each test keeps a file listed after the operation, so the table
 * — and the selection the barrier reads — stays mounted throughout.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import {AxiosError, type AxiosAdapter, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {axiosInstance, zodiosApi} from '$lib/api';
import {notify, type NotifyOptions} from '$lib/stores/app/notify.svelte';
import {toasts, type ToastVariant} from '$lib/stores/app/toastStore.svelte';
import BrokerImportFilesModal from './BrokerImportFilesModal.svelte';

/** Every message formatted through `$_` or `$t`: its key, its values, and the text the catalogue returned. */
const formatted = vi.hoisted(() => [] as Array<{key: string; values: Record<string, unknown> | undefined; text: string}>);

// The real formatter, recorded: the catalogue still words every label, the test reads the arguments. `_` and `t` are
// one store in svelte-i18n, and the Files page words the same notice with `$t`: both are recorded, whichever the
// modal uses.
vi.mock('$lib/i18n', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/i18n')>();
    const {derived} = await import('svelte/store');
    const recording = derived(actual._, (format) => {
        const record: typeof format = (id, options) => {
            const text = format(id, options);
            formatted.push(typeof id === 'string' ? {key: id, values: options?.values, text} : {key: id.id, values: id.values, text});
            return text;
        };
        return record;
    });
    return {...actual, _: recording, t: recording};
});

// Spied, not replaced: the notice's toast must still reach the toast store.
vi.mock('$lib/stores/app/notify.svelte', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/stores/app/notify.svelte')>();
    return {...actual, notify: vi.fn(actual.notify)};
});

// The preview's transport: what it was asked is all that is read (H2-5).
const fetchPreview = vi.hoisted(() => vi.fn());
vi.mock('$lib/utils/files/filePreview', async (importOriginal) => ({...(await importOriginal<object>()), fetchFilePreview: fetchPreview}));

/** A broker report as `GET /brokers/import/files` answers it, typed by the generated client. */
type ListedFile = Awaited<ReturnType<typeof zodiosApi.list_files_api_v1_brokers_import_files_get>>[number];

const BROKER_ID = 37;
const LIST_URL = '/api/v1/brokers/import/files';
const PLUGINS_URL = '/api/v1/brokers/import/plugins';
const FILE_URL = /^\/api\/v1\/brokers\/import\/files\/([^/]+)$/;

const DELETABLE_1 = 'w-b37-deletable-1';
const DELETABLE_2 = 'w-b37-deletable-2';
const DELETABLE_3 = 'w-b37-deletable-3';
const LOCKED_1 = 'w-b37-locked-1';
const LOCKED_2 = 'w-b37-locked-2';

/** A report of the broker with every required field of `BRIMFileListItem`, `can_delete` included. */
function listed(fileId: string, canDelete: boolean, brokerId: number = BROKER_ID): ListedFile {
    return {
        file_id: fileId,
        filename: `${fileId}.csv`,
        size_bytes: 2048,
        status: 'uploaded',
        uploaded_at: '2026-10-15T08:00:00Z',
        uploaded_by_user_id: canDelete ? 11 : 12,
        target_broker_id: brokerId,
        can_delete: canDelete,
    };
}

/** What the fake server holds, and what it was asked. */
const server = {
    /** The broker's files, as the list answers them; the control leaves a field out to watch the client refuse it. */
    files: [] as Array<Partial<ListedFile>>,
    /** The file id of every DELETE received, refused ones included, in arrival order. */
    deletes: [] as string[],
    /** Requests this server does not know: each one is a red of its own, read after every test. */
    unexpected: [] as string[],
    /** 66 TL-13b: the `broker_ids` of every list request, in arrival order. */
    listQueries: [] as unknown[],
    /** 66 TL-13b: the `broker_id` field of every upload received, in arrival order. */
    uploads: [] as string[],
};

const UPLOAD_URL = '/api/v1/brokers/import/upload';

/** A JSON answer: without that content type Zodios would skip the response schema, and the harness would prove less. */
function answer(config: InternalAxiosRequestConfig, status: number, data: unknown): AxiosResponse {
    return {status, statusText: String(status), headers: {'content-type': 'application/json'}, config, request: {}, data};
}

/** What axios rejects with when the server answers a status outside 2xx (axios/lib/core/settle.js). */
function refusal(config: InternalAxiosRequestConfig, status: number, detail: string): AxiosError {
    return new AxiosError(`Request failed with status code ${status}`, AxiosError.ERR_BAD_REQUEST, config, {}, answer(config, status, {detail}));
}

const fakeServer: AxiosAdapter = async (config) => {
    const method = (config.method ?? 'get').toLowerCase();
    const url = config.url ?? '';
    if (method === 'get' && url === LIST_URL) {
        // 66 TL-13b: the list answers the brokers it is asked for, as the backend filters by `broker_ids`.
        const asked = (config.params as {broker_ids?: unknown} | undefined)?.broker_ids;
        server.listQueries.push(asked);
        const ids = Array.isArray(asked) ? asked.map(Number) : null;
        // A copy per answer: what the modal receives never aliases what the server holds.
        const files = server.files.filter((file) => ids === null || ids.includes(Number(file.target_broker_id))).map((file) => ({...file}));
        return answer(config, 200, files);
    }
    if (method === 'post' && url === UPLOAD_URL) {
        const form = config.data as FormData;
        server.uploads.push(String(form?.get?.('broker_id')));
        return answer(config, 200, {});
    }
    // FilesTable asks once (it caches the answer) for the plugin catalogue behind its report-set badges: none here.
    if (method === 'get' && url === PLUGINS_URL) return answer(config, 200, []);
    const target = method === 'delete' ? FILE_URL.exec(url)?.[1] : undefined;
    if (target !== undefined) {
        server.deletes.push(target);
        const file = server.files.find((candidate) => candidate.file_id === target);
        if (!file) throw refusal(config, 404, 'w-b37 fake server: no such file');
        // The backend refuses whoever is neither EDITOR nor OWNER of the file's broker (decision 36).
        if (file.can_delete === false) throw refusal(config, 403, 'w-b37 fake server: not allowed to delete this file');
        server.files = server.files.filter((candidate) => candidate !== file);
        return answer(config, 200, {});
    }
    server.unexpected.push(`${method} ${url}`);
    throw refusal(config, 404, 'w-b37 fake server: unknown request');
};

const notified = vi.mocked(notify);

/** The `file.delete.skipped` notices raised during the test. */
function skippedNotices(): NotifyOptions[] {
    return notified.mock.calls.map(([options]) => options).filter((options) => options.name === 'file.delete.skipped');
}

/** What the formatter was asked for `key`, call by call. */
function formattedFor(key: string) {
    return formatted.filter((call) => call.key === key);
}

/** The messages of the toasts of one variant, as the toast store holds them. */
function toastMessages(variant: ToastVariant): string[] {
    return toasts.items.filter((toast) => toast.variant === variant).map((toast) => toast.message);
}

const ROW_CHECKBOX = 'dt-row-checkbox-';

/** The ids of the files the table lists, read from their selection checkboxes, sorted. */
function listedIds(modal: HTMLElement): string[] {
    return [...modal.querySelectorAll<HTMLElement>(`[data-testid^="${ROW_CHECKBOX}"]`)].map((checkbox) => (checkbox.dataset.testid ?? '').slice(ROW_CHECKBOX.length)).sort();
}

function renderModal(): HTMLElement {
    render(BrokerImportFilesModal, {open: true, brokerId: BROKER_ID, brokerName: 'W-B37 broker', onClose: vi.fn()});
    return screen.getByTestId('import-files-modal');
}

/** Open the modal on `files` and wait until the table lists every one of them, none ticked. */
async function openModal(files: ListedFile[]): Promise<HTMLElement> {
    server.files = files.map((file) => ({...file}));
    const modal = renderModal();
    await waitFor(
        () => {
            // A refused list answer shows the load error instead of a table: say so, rather than time out on a row.
            expect(within(modal).queryByTestId('info-banner-error'), 'the list answer was refused: every fixture must satisfy BRIMFileListItem').toBeNull();
            expect(listedIds(modal)).toEqual(files.map((file) => file.file_id).sort());
        },
        {timeout: 3_000},
    );
    for (const file of files) expect(within(modal).getByTestId(`${ROW_CHECKBOX}${file.file_id}`)).toHaveAttribute('data-state', 'unchecked');
    return modal;
}

/** Tick each file's row, as a user does. */
async function selectRows(modal: HTMLElement, ids: string[]): Promise<void> {
    for (const id of ids) await fireEvent.click(within(modal).getByTestId(`${ROW_CHECKBOX}${id}`));
    for (const id of ids) expect(within(modal).getByTestId(`${ROW_CHECKBOX}${id}`)).toHaveAttribute('data-state', 'checked');
}

/** The bar's «Delete», then the destructive confirmation; returns once the operation is over. `deletable`: the files it takes. */
async function bulkDelete(modal: HTMLElement, deletable: number): Promise<void> {
    expect(screen.queryByTestId('confirm-modal-confirm'), 'no confirmation is open before the bulk action').toBeNull();
    expect(within(modal).getByTestId('toolbar-action-delete-count').textContent?.trim(), '«Delete» counts the files it takes').toBe(String(deletable));
    await fireEvent.click(within(modal).getByTestId('toolbar-action-delete'));
    const confirm = await screen.findByTestId('confirm-modal-confirm');
    // This ConfirmModal has no testId: the bulk confirmation is the one whose message counts the selection.
    expect(
        formattedFor('uploads.confirmBulkDelete.message').map((call) => call.values),
        'the bulk confirmation, for the selected files',
    ).toContainEqual({n: deletable});
    await fireEvent.click(confirm);
    // confirmBulkDelete clears the selection only after handleDeleteMultiple has returned: the end of the operation.
    await waitFor(() => expect(within(modal).queryByTestId('toolbar-action-delete')).toBeNull(), {timeout: 3_000});
}

let realAdapter: typeof axiosInstance.defaults.adapter;

beforeAll(async () => {
    await setupI18n();
    realAdapter = axiosInstance.defaults.adapter;
    axiosInstance.defaults.adapter = fakeServer;
});

afterAll(() => {
    axiosInstance.defaults.adapter = realAdapter;
});

beforeEach(() => {
    server.files = [];
    server.deletes.length = 0;
    server.unexpected.length = 0;
    server.listQueries.length = 0;
    server.uploads.length = 0;
    formatted.length = 0;
    notified.mockClear();
    toasts.clear();
    // ModalBase gives the page its scroll back when it closes; jsdom implements no scrolling.
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    toasts.clear();
    expect(server.unexpected, 'requests the fake server does not answer').toEqual([]);
});

describe('BrokerImportFilesModal bulk delete — the files the user may not delete are left out (W-B37)', () => {
    it('a mixed selection: «Delete» counts the deletable files and deletes those only, with a success toast counting them', async () => {
        const modal = await openModal([listed(DELETABLE_1, true), listed(LOCKED_1, false), listed(DELETABLE_2, true)]);
        await selectRows(modal, [DELETABLE_1, LOCKED_1, DELETABLE_2]);
        await bulkDelete(modal, 2);

        expect([...server.deletes].sort(), 'a DELETE for each selected file the user may delete, none for the other').toEqual([DELETABLE_1, DELETABLE_2].sort());
        expect(skippedNotices(), 'the number said it before the click: no notice after').toEqual([]);
        expect(toastMessages('warning')).toEqual([]);
        const counted = formattedFor('uploads.deleteBatchSucceeded');
        expect(
            counted.map((call) => call.values),
            'the success toast counts the two deleted files, not the three selected',
        ).toEqual([{n: 2}]);
        expect(toastMessages('success'), 'one success toast, worded by that call').toEqual([counted[0].text]);
        expect(within(modal).queryByTestId('info-banner-error'), 'no refusal to report').toBeNull();
        expect(listedIds(modal), 'the list asked again holds the file left in place').toEqual([LOCKED_1]);
    });

    it('a selection the user may not delete at all: «Delete» is not offered, «Download» is, and nothing is sent', async () => {
        const modal = await openModal([listed(LOCKED_1, false), listed(DELETABLE_1, true), listed(LOCKED_2, false)]);
        await selectRows(modal, [LOCKED_1, LOCKED_2]);
        const bar = within(modal).getByTestId('selection-toolbar');
        expect(bar).toHaveAttribute('data-selected-count', '2');
        expect(within(modal).queryByTestId('toolbar-action-delete'), 'no selected file may be deleted').toBeNull();
        expect(within(modal).getByTestId('toolbar-action-download-count').textContent?.trim(), '«Download» takes both (77 SEL-D, designer 2a)').toBe('2');

        expect(server.deletes, 'nothing selected may be deleted: no DELETE at all').toEqual([]);
        expect(skippedNotices()).toEqual([]);
        expect(within(modal).queryByTestId('info-banner-error'), 'no error: nothing was refused').toBeNull();
        expect(toastMessages('success'), 'no success toast: nothing was deleted').toEqual([]);
        expect(formattedFor('uploads.deleteBatchSucceeded')).toEqual([]);
        // The table is still there with every file, the unselected deletable one included: the absences above stand
        // beside what is present, and the filter worked on the selection, not on the list.
        expect(listedIds(modal)).toEqual([DELETABLE_1, LOCKED_1, LOCKED_2].sort());
    });

    // The guard of the path that must not change.
    it('deletes a selection the user may wholly delete file by file, without a skipped notice', async () => {
        const modal = await openModal([listed(DELETABLE_1, true), listed(DELETABLE_2, true), listed(DELETABLE_3, true)]);
        await selectRows(modal, [DELETABLE_1, DELETABLE_3]);
        await bulkDelete(modal, 2);

        expect([...server.deletes].sort(), 'a DELETE for each selected file').toEqual([DELETABLE_1, DELETABLE_3].sort());
        expect(skippedNotices(), 'nothing left out: no notice').toEqual([]);
        expect(toastMessages('warning')).toEqual([]);
        const counted = formattedFor('uploads.deleteBatchSucceeded');
        expect(
            counted.map((call) => call.values),
            'the success toast counts the two deleted files',
        ).toEqual([{n: 2}]);
        expect(toastMessages('success'), 'one success toast, worded by that call').toEqual([counted[0].text]);
        expect(within(modal).queryByTestId('info-banner-error')).toBeNull();
        expect(listedIds(modal), 'the list asked again holds the unselected file').toEqual([DELETABLE_2]);
    });

    // Green today, and after the cure: proves the list answer goes through the generated schema in this harness.
    // It reads no console line: until H-60 it read the refusal's issues off the error the modal printed,
    // `console.error('Failed to load files:', e)`, a line H-60 took out (an API error holds the request, a
    // ZodiosError's message the whole refused answer). The client's own sanitised `[API]` line is for the human who
    // investigates, never a signal a test reads (.claude/rules/frontend.md, «API errors in the console»). The refusal
    // is proved where the client decides it: the list the harness served fails the response schema the generated
    // client applies to the modal's operation, at the missing flag, and the same item with its flag passes it.
    it('control: a listed file without can_delete is refused by the generated client, and nothing is listed', async () => {
        // Only to keep the output quiet: the client writes its `[API] schema …` line for the refused answer.
        // Never read; restored by vi.restoreAllMocks() in afterEach, like every spy of this file.
        vi.spyOn(console, 'error').mockImplementation(() => {});
        const incomplete: Partial<ListedFile> = listed(DELETABLE_1, true);
        delete incomplete.can_delete;
        server.files = [incomplete];
        const modal = renderModal();

        await waitFor(() => expect(within(modal).getByTestId('info-banner-error')).toBeInTheDocument(), {timeout: 3_000});
        expect(within(modal).queryByTestId('files-table-brim'), 'nothing listed').toBeNull();

        // The schema the client validated that answer with: the response of the operation the modal calls, in the
        // client's own API definition, on the route the harness answered (the validation finds it by method and path).
        const route = zodiosApi.api.find((endpoint) => endpoint.alias === 'list_files_api_v1_brokers_import_files_get');
        expect([route?.method, route?.path], 'the operation the modal calls, on the list route the harness answers').toEqual(['get', LIST_URL]);
        // The barrier: the same item with its flag passes that schema, so the refusal below is the flag's alone.
        expect(route?.response.safeParse([{...incomplete, can_delete: true}]).success, 'the same item with can_delete passes the generated schema').toBe(true);
        const served = route?.response.safeParse(server.files);
        expect(served?.success, 'the list the harness served is refused by the generated schema').toBe(false);
        expect(
            served?.error?.issues.map((issue) => issue.path),
            'refused by BRIMFileListItem, for the missing flag',
        ).toContainEqual([0, 'can_delete']);
    });
});

// ---------------------------------------------------------------------------
// 66 TL-13b: «Uploaded reports» from the Dashboard — one section per broker of the filter
// ---------------------------------------------------------------------------

/**
 * The Dashboard opens the same window for every editable broker of its filter: `brokers: {id, name}[]`. With two or more,
 * one section per broker (`import-files-section-<id>`), in the given order, each asking the list for its own broker
 * alone (`queries.broker_ids: [id]`) and listing those files, each with its own upload toggle
 * (`import-files-upload-toggle-<id>`) whose upload posts that broker. The root stays `import-files-modal`. Closing with
 * files picked and not uploaded in ANY section asks first (the pending-uploads confirmation); without, it closes.
 *
 * With `brokerId`/`brokerName`, or a single-element `brokers`, the window is today's: the tests above, unchanged, plus the
 * single-element case below (no section, the unsuffixed toggle).
 *
 * What is read: test ids, the list requests' `broker_ids` and the uploads' `broker_id` as the fake server received them,
 * the `onClose` spy. Never a translated word.
 */
describe('BrokerImportFilesModal — 66 TL-13b: several brokers', () => {
    const A = {id: 41, name: 'TL13b broker A'};
    const B = {id: 42, name: 'TL13b broker B'};
    const A_1 = 'tl13b-a-1';
    const A_2 = 'tl13b-a-2';
    const B_1 = 'tl13b-b-1';
    const SECTION = 'import-files-section-';

    /** The ids of the sections, in document order. */
    function sectionIds(modal: HTMLElement): string[] {
        return [...modal.querySelectorAll<HTMLElement>(`[data-testid^="${SECTION}"]`)].map((section) => (section.dataset.testid ?? '').slice(SECTION.length));
    }

    /** Open the window on `brokers` and wait until every section lists its files. */
    async function openSections(brokers: Array<{id: number; name: string}>, files: ListedFile[], onClose = vi.fn()): Promise<{modal: HTMLElement; onClose: ReturnType<typeof vi.fn>}> {
        server.files = files.map((file) => ({...file}));
        render(BrokerImportFilesModal, {open: true, brokers, onClose} as never);
        const modal = screen.getByTestId('import-files-modal');
        await waitFor(
            () => {
                expect(within(modal).queryAllByTestId('info-banner-error'), 'no list answer was refused').toEqual([]);
                for (const broker of brokers) {
                    const own = files
                        .filter((file) => file.target_broker_id === broker.id)
                        .map((file) => file.file_id)
                        .sort();
                    const section = within(modal).getByTestId(`${SECTION}${broker.id}`);
                    expect(listedIds(section), `the section of broker ${broker.id} lists its own files`).toEqual(own);
                }
            },
            {timeout: 3_000},
        );
        return {modal, onClose};
    }

    /** Pick one report in the uploader of `brokerId`'s section, as a user does; returns the section. */
    async function pickReport(modal: HTMLElement, brokerId: number, name: string): Promise<HTMLElement> {
        const section = within(modal).getByTestId(`${SECTION}${brokerId}`);
        await fireEvent.click(within(section).getByTestId(`import-files-upload-toggle-${brokerId}`));
        const input = await within(section).findByTestId('file-input');
        await fireEvent.change(input, {target: {files: [new File(['date,amount\n'], name, {type: 'text/csv'})]}});
        await within(section).findByTestId('file-upload-submit');
        return section;
    }

    it('two brokers: one section each, in the given order, each listing its own files from a list asked for its broker alone', async () => {
        const {modal} = await openSections([A, B], [listed(A_1, true, A.id), listed(B_1, true, B.id), listed(A_2, false, A.id)]);

        expect(sectionIds(modal)).toEqual([String(A.id), String(B.id)]);
        expect(within(within(modal).getByTestId(`${SECTION}${A.id}`)).queryByTestId(`${ROW_CHECKBOX}${B_1}`), "broker B's file is not in A's section").toBeNull();
        const asked = server.listQueries.map((ids) => JSON.stringify(ids));
        expect(asked, 'a list asked for A alone').toContain(JSON.stringify([A.id]));
        expect(asked, 'a list asked for B alone').toContain(JSON.stringify([B.id]));
        expect(asked, 'never one list for both').not.toContain(JSON.stringify([A.id, B.id]));
        for (const broker of [A, B]) {
            expect(within(within(modal).getByTestId(`${SECTION}${broker.id}`)).getByTestId(`import-files-upload-toggle-${broker.id}`)).toBeInTheDocument();
        }
    });

    it('a section’s «Refresh» reads that broker’s list alone', async () => {
        const {modal} = await openSections([A, B], [listed(A_1, true, A.id), listed(B_1, true, B.id)]);
        const section = within(modal).getByTestId(`${SECTION}${A.id}`);
        await within(section).findByTestId(`${ROW_CHECKBOX}${A_1}`);
        server.files = [...server.files, listed(A_2, true, A.id)];
        server.listQueries.length = 0;

        await fireEvent.click(within(section).getByRole('button', {name: get(_)('common.refresh')}));

        await within(section).findByTestId(`${ROW_CHECKBOX}${A_2}`);
        expect(server.listQueries.map((ids) => JSON.stringify(ids))).toEqual([JSON.stringify([A.id])]);
    });

    it('each section publishes its load: data-busy="false" once its list is in', async () => {
        const {modal} = await openSections([A, B], [listed(A_1, true, A.id), listed(B_1, true, B.id)]);
        for (const broker of [A, B]) {
            await waitFor(() => expect(within(modal).getByTestId(`${SECTION}${broker.id}`)).toHaveAttribute('data-busy', 'false'), {timeout: 3_000});
        }
    });

    it('the sections follow the order of `brokers`, not their ids', async () => {
        const {modal} = await openSections([B, A], [listed(A_1, true, A.id), listed(B_1, true, B.id)]);
        expect(sectionIds(modal)).toEqual([String(B.id), String(A.id)]);
    });

    it("a section's upload posts that section's broker", async () => {
        const {modal} = await openSections([A, B], [listed(A_1, true, A.id), listed(B_1, true, B.id)]);
        const section = await pickReport(modal, B.id, 'tl13b-upload-b.csv');

        await fireEvent.click(within(section).getByTestId('file-upload-submit'));

        await waitFor(() => expect(server.uploads).toEqual([String(B.id)]), {timeout: 3_000});
    });

    it('closing with a report picked and not uploaded in one section asks first; confirming closes', async () => {
        const {modal, onClose} = await openSections([A, B], [listed(A_1, true, A.id), listed(B_1, true, B.id)]);
        await pickReport(modal, B.id, 'tl13b-pending-b.csv');
        expect(screen.queryByTestId('confirm-modal-confirm'), 'no confirmation before the close request').toBeNull();

        await fireEvent.keyDown(modal, {key: 'Escape'});

        const confirm = await screen.findByTestId('confirm-modal-confirm');
        expect(onClose, 'the window stays open while the confirmation asks').not.toHaveBeenCalled();
        expect(server.uploads, 'nothing was uploaded').toEqual([]);

        await fireEvent.click(confirm);
        await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1));
    });

    it('closing with nothing pending in any section closes at once, without a confirmation', async () => {
        const {modal, onClose} = await openSections([A, B], [listed(A_1, true, A.id), listed(B_1, true, B.id)]);

        await fireEvent.keyDown(modal, {key: 'Escape'});

        await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1));
        expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull();
    });

    it("a single-element `brokers` is today's window: that broker's files, the unsuffixed toggle, no section", async () => {
        server.files = [listed(A_1, true, A.id), listed(B_1, true, B.id)];
        render(BrokerImportFilesModal, {open: true, brokers: [A], onClose: vi.fn()} as never);
        const modal = screen.getByTestId('import-files-modal');

        await waitFor(() => expect(listedIds(modal)).toEqual([A_1]), {timeout: 3_000});
        expect(server.listQueries.map((ids) => JSON.stringify(ids))).toContain(JSON.stringify([A.id]));
        expect(within(modal).getByTestId('import-files-upload-toggle')).toBeInTheDocument();
        expect(sectionIds(modal)).toEqual([]);
    });

    it('brokerId/brokerName: no section, the unsuffixed toggle (the broker page: unchanged)', async () => {
        const modal = await openModal([listed(DELETABLE_1, true)]);
        expect(within(modal).getByTestId('import-files-upload-toggle')).toBeInTheDocument();
        expect(sectionIds(modal)).toEqual([]);
        expect(server.listQueries.map((ids) => JSON.stringify(ids))).toEqual([JSON.stringify([BROKER_ID])]);
    });
});

describe('BrokerImportFilesModal — the columns of the one section', () => {
    it('a column hidden from the window’s header leaves the table', async () => {
        const modal = await openModal([listed(DELETABLE_1, true)]);
        expect(within(modal).getByTestId('dt-header-size')).toBeInTheDocument();

        await fireEvent.click(within(modal).getByTestId('column-visibility-toggle'));
        await fireEvent.click(await screen.findByTestId('column-visibility-item-size'));

        await waitFor(() => expect(within(modal).queryByTestId('dt-header-size')).toBeNull());

        await fireEvent.click(screen.getByTestId('column-visibility-item-size'));
        await waitFor(() => expect(within(modal).getByTestId('dt-header-size')).toBeInTheDocument());
    });
});

describe('BrokerImportFilesModal — «Refresh»', () => {
    it('the one window’s footer reads the list again', async () => {
        const modal = await openModal([listed(DELETABLE_1, true)]);
        // A report that arrived meanwhile, from another tab or person.
        server.files = [...server.files, listed('arrived-later', true)];

        await fireEvent.click(within(modal).getByRole('button', {name: get(_)('common.refresh')}));

        await waitFor(() => expect(listedIds(modal)).toEqual(['arrived-later', DELETABLE_1].sort()), {timeout: 3_000});
    });
});

describe('BrokerImportFilesModal preview (H2-5)', () => {
    it('a double click on a report asks for that report and opens its preview', async () => {
        fetchPreview.mockReset();
        fetchPreview.mockRejectedValue(new Error(''));
        const modal = await openModal([listed(DELETABLE_1, true)]);

        const row = within(modal).getByTestId(`${ROW_CHECKBOX}${DELETABLE_1}`).closest('tr') as HTMLElement;
        await fireEvent.dblClick(row);

        await waitFor(() => expect(fetchPreview).toHaveBeenCalledWith({source: 'brim', fileId: DELETABLE_1}, undefined));
        await waitFor(() => expect(formattedFor('importWizard.previewFailedFallback'), 'the failure is said in the interface language').not.toHaveLength(0));
    });
});
