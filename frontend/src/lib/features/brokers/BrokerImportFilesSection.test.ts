// @vitest-environment jsdom
/**
 * BrokerImportFilesSection — what the section says when the server refuses, and what an upload sends (end-of-1.5
 * coverage, the broker page's branches).
 *
 * The section is mounted through `BrokerImportFilesModal`, as in the app: with one broker the modal's head and footer
 * drive it, with two each section draws its own head. Only the transport is faked
 * (`axiosInstance.defaults.adapter`), so the generated client, FilesTable, the uploader, the rename dialog and the
 * confirmations are the real ones. The bulk delete's `can_delete` filter has its own file
 * (`BrokerImportFilesModal.test.ts`).
 *
 * What is read: test ids, what the fake server received, the toasts by variant and the values their messages were
 * formatted with. Never a translated word.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {AxiosError, type AxiosAdapter, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {axiosInstance, zodiosApi} from '$lib/api';
import {toasts, type ToastVariant} from '$lib/stores/app/toastStore.svelte';
import en from '$lib/i18n/en.json';
import BrokerImportFilesModal from './BrokerImportFilesModal.svelte';

/** Every message formatted through `$_` or `$t`: its key, its values, and the text the catalogue returned. */
const formatted = vi.hoisted(() => [] as Array<{key: string; values: Record<string, unknown> | undefined; text: string}>);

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

// The preview's transport: what it was asked is all that is read.
const fetchPreview = vi.hoisted(() => vi.fn(() => new Promise(() => {})));
vi.mock('$lib/utils/files/filePreview', async (importOriginal) => ({...(await importOriginal<object>()), fetchFilePreview: fetchPreview}));

type ListedFile = Awaited<ReturnType<typeof zodiosApi.list_files_api_v1_brokers_import_files_get>>[number];

const BROKER_ID = 37;
const LIST_URL = '/api/v1/brokers/import/files';
const UPLOAD_URL = '/api/v1/brokers/import/upload';
const PLUGINS_URL = '/api/v1/brokers/import/plugins';
const FILE_URL = /^\/api\/v1\/brokers\/import\/files\/([^/]+)$/;

function listed(fileId: string, brokerId: number = BROKER_ID): ListedFile {
    return {file_id: fileId, filename: `${fileId}.csv`, size_bytes: 2048, status: 'uploaded', uploaded_at: '2026-10-15T08:00:00Z', uploaded_by_user_id: 11, target_broker_id: brokerId, can_delete: true};
}

interface Upload {
    broker: string;
    batch: string;
    name: string;
}

/** What the fake server holds, how it is told to fail, and what it was asked. */
const server = {
    files: [] as ListedFile[],
    listFails: false,
    /** The file ids whose DELETE answers 500. */
    refusedDeletes: new Set<string>(),
    /** What the next upload answers instead of accepting. */
    uploadFailure: null as null | {status: number; detail: unknown},
    /** The one file that failure is for; `null` = every file. */
    failingFile: null as null | string,
    uploads: [] as Upload[],
    /** Holds an upload back until released, so that a test can act while it is on its way. */
    uploadGate: null as null | Promise<void>,
    deletes: [] as string[],
    listQueries: 0,
    unexpected: [] as string[],
};

function answer(config: InternalAxiosRequestConfig, status: number, data: unknown): AxiosResponse {
    return {status, statusText: String(status), headers: {'content-type': 'application/json'}, config, request: {}, data};
}

function refusal(config: InternalAxiosRequestConfig, status: number, detail: unknown): AxiosError {
    return new AxiosError(`Request failed with status code ${status}`, AxiosError.ERR_BAD_RESPONSE, config, {}, answer(config, status, {detail}));
}

const fakeServer: AxiosAdapter = async (config) => {
    const method = (config.method ?? 'get').toLowerCase();
    const url = config.url ?? '';
    if (method === 'get' && url === LIST_URL) {
        server.listQueries++;
        if (server.listFails) throw refusal(config, 500, 'fake server: no list');
        const asked = (config.params as {broker_ids?: unknown} | undefined)?.broker_ids;
        const ids = Array.isArray(asked) ? asked.map(Number) : [];
        return answer(
            config,
            200,
            server.files.filter((file) => ids.includes(Number(file.target_broker_id))).map((file) => ({...file})),
        );
    }
    if (method === 'post' && url === UPLOAD_URL) {
        const form = config.data as FormData;
        const name = (form.get('file') as File).name;
        server.uploads.push({broker: String(form.get('broker_id')), batch: String(form.get('batch_id')), name});
        if (server.uploadGate) await server.uploadGate;
        if (server.uploadFailure && (server.failingFile ?? name) === name) throw refusal(config, server.uploadFailure.status, server.uploadFailure.detail);
        server.files = [...server.files, listed(name.replace(/\.csv$/, ''), Number(form.get('broker_id')))];
        return answer(config, 200, {});
    }
    if (method === 'get' && url === PLUGINS_URL) return answer(config, 200, []);
    const target = method === 'delete' ? FILE_URL.exec(url)?.[1] : undefined;
    if (target !== undefined) {
        server.deletes.push(target);
        if (server.refusedDeletes.has(target)) throw refusal(config, 500, `fake server: ${target} stays`);
        server.files = server.files.filter((file) => file.file_id !== target);
        return answer(config, 200, {success: true, message: 'deleted'});
    }
    server.unexpected.push(`${method} ${url}`);
    throw refusal(config, 404, 'fake server: unknown request');
};

function toastMessages(variant: ToastVariant): string[] {
    return toasts.items.filter((toast) => toast.variant === variant).map((toast) => toast.message);
}

/** The values each message of `key` was formatted with. */
const valuesOf = (key: string) => formatted.filter((call) => call.key === key).map((call) => call.values);

const rowIds = (root: HTMLElement) => [...root.querySelectorAll<HTMLElement>('[data-testid^="dt-row-checkbox-"]')].map((box) => (box.dataset.testid ?? '').replace('dt-row-checkbox-', '')).sort();

/** Opens the window on one broker and waits for its list. */
async function openWindow(files: ListedFile[] = []) {
    server.files = files;
    const onClose = vi.fn();
    const view = render(BrokerImportFilesModal, {open: true, brokerId: BROKER_ID, brokerName: 'Coverage broker', onClose});
    const modal = screen.getByTestId('import-files-modal');
    await waitFor(() => expect(rowIds(modal)).toEqual(files.map((file) => file.file_id).sort()), {timeout: 3_000});
    return {modal, onClose, view};
}

const csv = (name: string) => new File(['date,amount\n'], name, {type: 'text/csv'});

/** Opens the uploader of `root` and picks `names`, as a user does. */
async function pick(root: HTMLElement, names: string[], toggle = 'import-files-upload-toggle'): Promise<void> {
    await fireEvent.click(within(root).getByTestId(toggle));
    const input = await within(root).findByTestId('file-input');
    await fireEvent.change(input, {target: {files: names.map(csv)}});
    await within(root).findByTestId('file-upload-submit');
}

/** jsdom has no layout: the kebab gets a rect inside the viewport, or its menu closes as soon as it opens. */
async function rowAction(modal: HTMLElement, fileId: string, action: string): Promise<void> {
    const kebab = within(modal).getByTestId(`row-actions-${fileId}`);
    vi.spyOn(kebab, 'getBoundingClientRect').mockReturnValue({x: 100, y: 100, top: 100, left: 100, right: 124, bottom: 124, width: 24, height: 24, toJSON: () => ({})} as DOMRect);
    await fireEvent.click(kebab);
    const menu = await screen.findByTestId('context-menu');
    await fireEvent.click(within(menu).getByTestId(`context-menu-action-${action}`));
}

async function bulkDelete(modal: HTMLElement, ...fileIds: string[]): Promise<void> {
    for (const id of fileIds) await fireEvent.click(within(modal).getByTestId(`dt-row-checkbox-${id}`));
    await fireEvent.click(within(modal).getByTestId('toolbar-action-delete'));
    await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
    // The selection is cleared only once every DELETE and the reload are done.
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
    server.listFails = false;
    server.refusedDeletes.clear();
    server.uploadFailure = null;
    server.failingFile = null;
    server.uploads.length = 0;
    server.uploadGate = null;
    server.deletes.length = 0;
    server.listQueries = 0;
    formatted.length = 0;
    fetchPreview.mockClear();
    toasts.clear();
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    // The API client writes its sanitised line for every refused answer: the refusals here are the subject.
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    toasts.clear();
    expect(server.unexpected, 'requests the fake server does not answer').toEqual([]);
});

describe('the list cannot be read', () => {
    it('says so in a banner the user can dismiss', async () => {
        server.listFails = true;
        render(BrokerImportFilesModal, {open: true, brokerId: BROKER_ID, brokerName: 'Coverage broker', onClose: vi.fn()});
        const modal = screen.getByTestId('import-files-modal');

        const banner = await within(modal).findByTestId('info-banner-error');
        expect(valuesOf('brokers.loadFailed').length, 'worded by the load failure').toBeGreaterThan(0);
        await fireEvent.click(within(banner).getByTestId('info-banner-dismiss'));
        await waitFor(() => expect(within(modal).queryByTestId('info-banner-error')).toBeNull());
    });
});

describe('deleting one file', () => {
    it('deletes it, reads the list again and says it was done', async () => {
        const {modal} = await openWindow([listed('keep'), listed('gone')]);

        await rowAction(modal, 'gone', 'delete');
        const confirm = screen.queryByTestId('confirm-modal-confirm');
        if (confirm) await fireEvent.click(confirm);

        await waitFor(() => expect(rowIds(modal)).toEqual(['keep']));
        expect(server.deletes).toEqual(['gone']);
        expect(toastMessages('success')).toHaveLength(1);
    });

    it('a refused delete keeps the file and says why, with no success toast', async () => {
        const {modal} = await openWindow([listed('stays')]);
        server.refusedDeletes.add('stays');

        await rowAction(modal, 'stays', 'delete');
        const confirm = screen.queryByTestId('confirm-modal-confirm');
        if (confirm) await fireEvent.click(confirm);

        const banner = await within(modal).findByTestId('info-banner-error');
        expect(banner).toHaveTextContent('fake server: stays stays');
        expect(rowIds(modal)).toEqual(['stays']);
        expect(toastMessages('success')).toEqual([]);
    });
});

describe('deleting several files, some refused', () => {
    it('one refusal among two shows that file’s own reason', async () => {
        const {modal} = await openWindow([listed('ok'), listed('no')]);
        server.refusedDeletes.add('no');

        await bulkDelete(modal, 'ok', 'no');

        expect(within(modal).getByTestId('info-banner-error')).toHaveTextContent('fake server: no stays');
        expect(valuesOf('uploads.deleteFailedSome'), 'no summary for a single failure').toEqual([]);
        expect(rowIds(modal)).toEqual(['no']);
        expect(toastMessages('success'), 'a partial delete is not a success').toEqual([]);
    });

    it('two refusals are counted in one sentence', async () => {
        const {modal} = await openWindow([listed('first'), listed('second')]);
        server.refusedDeletes.add('first').add('second');

        await bulkDelete(modal, 'first', 'second');

        expect(valuesOf('uploads.deleteFailedSome')).toContainEqual({n: 2});
        expect(within(modal).getByTestId('info-banner-error')).not.toHaveTextContent('fake server');
        expect(rowIds(modal)).toEqual(['first', 'second']);
    });
});

describe('deleting several files, then thinking again', () => {
    it('«Cancel» sends nothing and keeps the files and the selection', async () => {
        const {modal} = await openWindow([listed('one'), listed('two')]);
        for (const id of ['one', 'two']) await fireEvent.click(within(modal).getByTestId(`dt-row-checkbox-${id}`));
        await fireEvent.click(within(modal).getByTestId('toolbar-action-delete'));

        await fireEvent.click(await screen.findByTestId('confirm-modal-cancel'));

        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull());
        expect(server.deletes).toEqual([]);
        expect(rowIds(modal)).toEqual(['one', 'two']);
        expect(within(modal).getByTestId('toolbar-action-delete')).toBeInTheDocument();
    });
});

describe('uploading', () => {
    it('sends every file for this broker in one batch, closes the uploader and counts them', async () => {
        const {modal} = await openWindow();
        await pick(modal, ['one.csv', 'two.csv']);

        await fireEvent.click(within(modal).getByTestId('file-upload-submit'));

        await waitFor(() => expect(rowIds(modal)).toEqual(['one', 'two']), {timeout: 3_000});
        expect(server.uploads.map((upload) => [upload.broker, upload.name])).toEqual([
            [String(BROKER_ID), 'one.csv'],
            [String(BROKER_ID), 'two.csv'],
        ]);
        expect(new Set(server.uploads.map((upload) => upload.batch)).size, 'one report set').toBe(1);
        expect(within(modal).queryByTestId('file-uploader')).toBeNull();
        expect(valuesOf('uploads.uploadBatchSucceeded')).toContainEqual({n: 2});
        expect(toastMessages('success')).toHaveLength(1);
    });

    it('a refused file stops the batch and names itself in the error', async () => {
        const {modal} = await openWindow();
        server.uploadFailure = {status: 500, detail: 'fake server: broken report'};
        await pick(modal, ['first.csv', 'second.csv']);

        await fireEvent.click(within(modal).getByTestId('file-upload-submit'));

        const banner = await within(modal).findByTestId('info-banner-error');
        expect(banner).toHaveTextContent('first.csv');
        expect(banner).toHaveTextContent('fake server: broken report');
        expect(server.uploads.map((upload) => upload.name)).toEqual(['first.csv']);
        expect(toastMessages('success')).toEqual([]);
    });

    it('a refusal by the space limit is explained on its own, not as an error line', async () => {
        const {modal} = await openWindow();
        server.uploadFailure = {status: 413, detail: {code: 'storage_limit_exceeded', reason: 'limit', required_mb: 12}};
        await pick(modal, ['large.csv']);

        await fireEvent.click(within(modal).getByTestId('file-upload-submit'));

        expect(await within(modal).findByTestId('storage-limit-refusal')).toHaveAttribute('data-reason', 'limit');
        expect(within(modal).queryByTestId('info-banner-error')).toBeNull();
        expect(toastMessages('success')).toEqual([]);
    });

    async function renameLast(root: HTMLElement, to: string): Promise<void> {
        await fireEvent.click(within(root).getAllByTestId('file-edit-btn').at(-1)!);
        const dialog = await screen.findByTestId('file-edit-modal');
        const name = document.getElementById('file-edit-name') as HTMLInputElement;
        await fireEvent.input(name, {target: {value: to}});
        await fireEvent.click(screen.getByTestId('file-edit-confirm'));
        await waitFor(() => expect(dialog).not.toBeInTheDocument());
    }

    it.each<[string, Record<string, unknown>, number, string]>([
        ['the broker page’s window, one broker', {brokerId: BROKER_ID, brokerName: 'Coverage broker'}, BROKER_ID, 'import-files-upload-toggle'],
        [
            'the Dashboard’s window, several brokers',
            {
                brokers: [
                    {id: 41, name: 'Coverage A'},
                    {id: 42, name: 'Coverage B'},
                ],
            },
            42,
            'import-files-upload-toggle-42',
        ],
    ])('a file renamed before the upload reaches the server under its new name: %s', async (_window, props, brokerId, toggle) => {
        render(BrokerImportFilesModal, {open: true, onClose: vi.fn(), ...props} as never);
        const modal = screen.getByTestId('import-files-modal');
        const several = 'brokers' in props;
        const root = several ? within(modal).getByTestId(`import-files-section-${brokerId}`) : modal;
        await pick(root, ['kept.csv', 'draft.csv'], toggle);

        await renameLast(root, 'final');
        await fireEvent.click(within(root).getByTestId('file-upload-submit'));

        // The toast comes after the last file.
        await waitFor(() => expect(toastMessages('success')).toHaveLength(1), {timeout: 3_000});
        expect(server.uploads.map((upload) => [upload.broker, upload.name])).toEqual([
            [String(brokerId), 'kept.csv'],
            [String(brokerId), 'final.csv'],
        ]);
    });

    it.each<[string, Record<string, unknown>, number, string]>([
        ['the broker page’s window, one broker', {brokerId: BROKER_ID, brokerName: 'Coverage broker'}, BROKER_ID, 'import-files-upload-toggle'],
        [
            'the Dashboard’s window, several brokers',
            {
                brokers: [
                    {id: 41, name: 'Coverage A'},
                    {id: 42, name: 'Coverage B'},
                ],
            },
            42,
            'import-files-upload-toggle-42',
        ],
    ])('closing the upload area drops what was picked, so the window has nothing to ask about: %s', async (_window, props, brokerId, toggle) => {
        const onClose = vi.fn();
        render(BrokerImportFilesModal, {open: true, onClose, ...props} as never);
        const modal = screen.getByTestId('import-files-modal');
        const root = 'brokers' in props ? within(modal).getByTestId(`import-files-section-${brokerId}`) : modal;
        await pick(root, ['draft.csv'], toggle);

        await fireEvent.click(within(root).getByTestId(toggle));
        await waitFor(() => expect(within(root).queryByTestId('file-uploader')).toBeNull(), {timeout: 3_000});
        await fireEvent.keyDown(modal, {key: 'Escape'});

        expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull();
        expect(onClose).toHaveBeenCalledTimes(1);
    });

    it('closing the window while a file is on its way still asks', async () => {
        let release!: () => void;
        server.uploadGate = new Promise<void>((resolve) => (release = resolve));
        const {modal, onClose} = await openWindow();
        await pick(modal, ['draft.csv']);
        await fireEvent.click(within(modal).getByTestId('file-upload-submit'));
        await waitFor(() => expect(server.uploads).toHaveLength(1), {timeout: 3_000});
        // Kept for the files that may fail, out of sight so that «Upload» cannot be pressed twice.
        expect(within(modal).getByTestId('file-uploader')).not.toBeVisible();
        // The waiting line is the message as it is, its dots included, with none added.
        expect(within(modal).getByText(en.common.uploading)).toBeInTheDocument();

        await fireEvent.keyDown(modal, {key: 'Escape'});

        expect(await screen.findByTestId('confirm-modal-confirm')).toBeInTheDocument();
        expect(onClose).not.toHaveBeenCalled();
        release();
        await waitFor(() => expect(toastMessages('success')).toHaveLength(1), {timeout: 3_000});
    });

    it('a renamed file is also the one the window says it would discard', async () => {
        const {modal} = await openWindow();
        await pick(modal, ['draft.csv']);

        await renameLast(modal, 'final');

        await fireEvent.keyDown(modal, {key: 'Escape'});
        const confirm = await screen.findByTestId('confirm-modal-confirm');
        // The file name is the test's own data, not a translated word.
        const asked = confirm.closest<HTMLElement>('[role="dialog"]')!;
        expect(within(asked).getByText('final.csv')).toBeInTheDocument();
        await fireEvent.click(confirm);
    });
});

describe('an upload that fails half way', () => {
    const PICKED = ['one.csv', 'bad.csv', 'three.csv'];
    const WINDOWS: [string, Record<string, unknown>, number, string][] = [
        ['the broker page’s window, one broker', {brokerId: BROKER_ID, brokerName: 'Coverage broker'}, BROKER_ID, 'import-files-upload-toggle'],
        [
            'the Dashboard’s window, several brokers',
            {
                brokers: [
                    {id: 41, name: 'Coverage A'},
                    {id: 42, name: 'Coverage B'},
                ],
            },
            42,
            'import-files-upload-toggle-42',
        ],
    ];

    /** The picked files still in the uploader of `root`, in the order they were picked. The names are the test's own data. */
    const stillPicked = (root: HTMLElement) => PICKED.filter((name) => within(within(root).getByTestId('file-uploader')).queryByText(name) !== null);
    const sent = () => server.uploads.map((upload) => upload.name);
    const batches = () => new Set(server.uploads.map((upload) => upload.batch)).size;

    /** Picks three files and sends them; the server refuses the second. */
    async function failOnSecond(props: Record<string, unknown>, brokerId: number, toggle: string, failure: {status: number; detail: unknown} = {status: 500, detail: 'fake server: broken report'}) {
        const onClose = vi.fn();
        render(BrokerImportFilesModal, {open: true, onClose, ...props} as never);
        const modal = screen.getByTestId('import-files-modal');
        const root = 'brokers' in props ? within(modal).getByTestId(`import-files-section-${brokerId}`) : modal;
        server.uploadFailure = failure;
        server.failingFile = 'bad.csv';
        await pick(root, PICKED, toggle);
        await fireEvent.click(within(root).getByTestId('file-upload-submit'));
        await waitFor(() => expect(within(root).queryByTestId('info-banner-error') ?? within(root).queryByTestId('storage-limit-refusal')).not.toBeNull(), {timeout: 3_000});
        return {modal, root, onClose};
    }

    it.each(WINDOWS)('keeps the files not sent and lists the one already accepted: %s', async (_window, props, brokerId, toggle) => {
        const {root} = await failOnSecond(props, brokerId, toggle);

        expect(within(root).getByTestId('file-uploader')).toBeVisible();
        expect(stillPicked(root)).toEqual(['bad.csv', 'three.csv']);
        await waitFor(() => expect(rowIds(root)).toEqual(['one']), {timeout: 3_000});
        expect(within(root).getByTestId('info-banner-error')).toHaveTextContent('fake server: broken report');
        expect(toastMessages('success')).toEqual([]);
    });

    it.each(WINDOWS)('the offending file removed, a retry sends only the rest, in the same report set: %s', async (_window, props, brokerId, toggle) => {
        const {root} = await failOnSecond(props, brokerId, toggle);

        // `bad.csv` is the first left.
        await fireEvent.click(within(root).getAllByTestId('file-remove-btn')[0]);
        await fireEvent.click(within(root).getByTestId('file-upload-submit'));

        await waitFor(() => expect(toastMessages('success')).toHaveLength(1), {timeout: 3_000});
        expect(sent()).toEqual(['one.csv', 'bad.csv', 'three.csv']);
        expect(batches(), 'one report set').toBe(1);
        expect(valuesOf('uploads.uploadBatchSucceeded')).toContainEqual({n: 1});
        await waitFor(() => expect(within(root).queryByTestId('file-uploader')).toBeNull(), {timeout: 3_000});
        expect(rowIds(root)).toEqual(['one', 'three']);
    });

    it.each(WINDOWS)('closing the window asks about the files still shown, and no other: %s', async (_window, props, brokerId, toggle) => {
        const {modal} = await failOnSecond(props, brokerId, toggle);

        await fireEvent.keyDown(modal, {key: 'Escape'});

        const confirm = await screen.findByTestId('confirm-modal-confirm');
        const asked = confirm.closest<HTMLElement>('[role="dialog"]')!;
        // With more than one file the names are folded away.
        await fireEvent.click(within(asked).getByRole('button', {expanded: false}));
        expect(PICKED.filter((name) => within(asked).queryByText(name) !== null)).toEqual(['bad.csv', 'three.csv']);
        await fireEvent.click(confirm);
    });

    it.each(WINDOWS)('closing the area drops them without a question, and what is picked next is a new set: %s', async (_window, props, brokerId, toggle) => {
        const {modal, root, onClose} = await failOnSecond(props, brokerId, toggle);

        await fireEvent.click(within(root).getByTestId(toggle));
        await waitFor(() => expect(within(root).queryByTestId('file-uploader')).toBeNull(), {timeout: 3_000});
        server.uploadFailure = null;
        await pick(root, ['later.csv'], toggle);
        await fireEvent.click(within(root).getByTestId('file-upload-submit'));
        await waitFor(() => expect(toastMessages('success')).toHaveLength(1), {timeout: 3_000});
        await fireEvent.keyDown(modal, {key: 'Escape'});

        expect(sent()).toEqual(['one.csv', 'bad.csv', 'later.csv']);
        expect(batches(), 'the files of the closed area and the later one are two sets').toBe(2);
        expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull();
        expect(onClose).toHaveBeenCalledTimes(1);
    });

    it.each(WINDOWS)('after a refusal by the space limit the files stay just the same: %s', async (_window, props, brokerId, toggle) => {
        const {root} = await failOnSecond(props, brokerId, toggle, {status: 413, detail: {code: 'storage_limit_exceeded', reason: 'limit', required_mb: 12}});

        expect(within(root).getByTestId('storage-limit-refusal')).toHaveAttribute('data-reason', 'limit');
        expect(within(root).queryByTestId('info-banner-error')).toBeNull();
        expect(stillPicked(root)).toEqual(['bad.csv', 'three.csv']);
        await waitFor(() => expect(rowIds(root)).toEqual(['one']), {timeout: 3_000});
    });

    it('a renamed file keeps its «Restore» when the files before it leave the list', async () => {
        const {modal} = await openWindow();
        server.uploadFailure = {status: 500, detail: 'fake server: broken report'};
        server.failingFile = 'final.csv';
        await pick(modal, ['one.csv', 'draft.csv']);
        await fireEvent.click(within(modal).getAllByTestId('file-edit-btn').at(-1)!);
        const dialog = await screen.findByTestId('file-edit-modal');
        await fireEvent.input(document.getElementById('file-edit-name') as HTMLInputElement, {target: {value: 'final'}});
        await fireEvent.click(screen.getByTestId('file-edit-confirm'));
        await waitFor(() => expect(dialog).not.toBeInTheDocument());

        await fireEvent.click(within(modal).getByTestId('file-upload-submit'));
        await within(modal).findByTestId('info-banner-error');
        await fireEvent.click(within(modal).getByTestId('file-restore-btn'));

        const uploader = within(within(modal).getByTestId('file-uploader'));
        expect(uploader.getByText('draft.csv')).toBeInTheDocument();
        expect(uploader.queryByText('final.csv')).toBeNull();
        expect(uploader.queryByText('one.csv')).toBeNull();
    });
});

describe('several brokers: each section has its own head', () => {
    const A = {id: 41, name: 'Coverage A'};
    const B = {id: 42, name: 'Coverage B'};

    async function openSections() {
        server.files = [listed('a-1', A.id), listed('b-1', B.id)];
        render(BrokerImportFilesModal, {open: true, brokers: [A, B], onClose: vi.fn()} as never);
        const modal = screen.getByTestId('import-files-modal');
        const sectionA = within(modal).getByTestId(`import-files-section-${A.id}`);
        await waitFor(() => expect(rowIds(sectionA)).toEqual(['a-1']), {timeout: 3_000});
        return {modal, sectionA};
    }

    it('links to its own broker’s files', async () => {
        const {sectionA} = await openSections();
        const links = [...sectionA.querySelectorAll('a')].map((link) => link.getAttribute('href'));
        expect(links).toContain(`/files?tab=brim&broker=${A.id}`);
    });

    it('its upload button opens the uploader and closes it again', async () => {
        const {sectionA} = await openSections();
        const toggle = within(sectionA).getByTestId(`import-files-upload-toggle-${A.id}`);

        await fireEvent.click(toggle);
        expect(await within(sectionA).findByTestId('file-uploader')).toBeInTheDocument();
        await fireEvent.click(toggle);
        await waitFor(() => expect(within(sectionA).queryByTestId('file-uploader')).toBeNull());
    });
});
