// @vitest-environment jsdom
/**
 * The Files page — an upload that fails halfway, in both tabs.
 *
 * Static files are sent one at a time: what arrived leaves the uploader and shows in the list, what did not stays, and
 * «Upload» sends only that. Broker reports are sent the same way from the assignment dialog: a report sent leaves it,
 * the others keep their broker, and the retry belongs to the same report set (`batch_id`).
 *
 * The page is mounted whole, with a fake server behind the API client. It answers the lists and the uploads; `refused`
 * names the file it turns down, `gate` holds its answers back.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {AxiosError, type AxiosAdapter, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {axiosInstance} from '$lib/api';
import {notify} from '$lib/stores/app/notify.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {resetBrokerStore} from '$lib/stores/reference/brokerStore';
import en from '$lib/i18n/en.json';
import FilesPage from '../../../routes/(app)/files/+page.svelte';

// Node's own `localStorage` global shadows jsdom's and answers undefined.
vi.hoisted(() => {
    for (const name of ['localStorage', 'sessionStorage']) {
        const values = new Map<string, string>();
        Object.defineProperty(globalThis, name, {
            configurable: true,
            writable: true,
            value: {
                getItem: (key: string) => values.get(key) ?? null,
                setItem: (key: string, value: string) => void values.set(key, String(value)),
                removeItem: (key: string) => void values.delete(key),
                clear: () => values.clear(),
                key: (index: number) => [...values.keys()][index] ?? null,
                get length() {
                    return values.size;
                },
            },
        });
    }
});

vi.mock('$app/environment', () => ({browser: true, dev: false, building: false, version: 'test'}));
vi.mock('$app/stores', () => {
    const value = () => ({url: new URL('http://localhost/files'), params: {}, route: {id: '/(app)/files'}, status: 200, error: null, data: {}, form: null, state: {}});
    const page = {
        subscribe(run: (v: unknown) => void) {
            run(value());
            return () => undefined;
        },
    };
    return {page, navigating: page, updated: {subscribe: page.subscribe, check: async () => false}};
});
vi.mock('$app/navigation', () => ({
    goto: vi.fn(async () => undefined),
    replaceState: vi.fn(),
    afterNavigate: () => undefined,
    beforeNavigate: () => undefined,
    onNavigate: () => undefined,
    invalidate: async () => undefined,
    invalidateAll: async () => undefined,
}));
vi.mock('$lib/stores/app/notify.svelte', async (importOriginal) => ({...(await importOriginal<object>()), notify: vi.fn()}));

const ALPHA = 61;
const BETA = 62;

function broker(id: number) {
    return {id, name: `Broker ${id}`, allow_cash_overdraft: false, allow_asset_shorting: false, is_active: true, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', user_role: 'OWNER', user_share_percentage: '1'};
}

interface Sent {
    name: string;
    broker?: string;
    batch?: string;
}

const server = {
    refused: null as string | null,
    gate: null as Promise<void> | null,
    /** Holds back the list of reports only: the read that follows an upload. */
    listGate: null as Promise<void> | null,
    files: [] as Sent[],
    reports: [] as Sent[],
    lists: {files: 0, reports: 0},
};

function answer(config: InternalAxiosRequestConfig, status: number, data: unknown): AxiosResponse {
    return {status, statusText: String(status), headers: {'content-type': 'application/json'}, config, request: {}, data};
}

const fakeServer: AxiosAdapter = async (config) => {
    const method = (config.method ?? 'get').toLowerCase();
    const url = config.url ?? '';
    const refuse = (status: number) => new AxiosError(`fake server ${status}`, AxiosError.ERR_BAD_RESPONSE, config, {}, answer(config, status, {detail: 'fake server'}));
    if (method === 'post' && (url === '/api/v1/uploads' || url === '/api/v1/brokers/import/upload')) {
        const form = config.data as FormData;
        const name = (form.get('file') as File).name;
        const report = url !== '/api/v1/uploads';
        if (report) server.reports.push({name, broker: String(form.get('broker_id')), batch: String(form.get('batch_id'))});
        else server.files.push({name});
        if (server.gate) await server.gate;
        if (name === server.refused) throw refuse(500);
        return answer(config, 200, {file: {id: name, url: `/files/${name}`}});
    }
    if (method === 'get' && url === '/api/v1/uploads') {
        server.lists.files += 1;
        return answer(config, 200, {items: []});
    }
    if (method === 'get' && url === '/api/v1/brokers/import/files') {
        server.lists.reports += 1;
        if (server.listGate) await server.listGate;
        return answer(config, 200, []);
    }
    if (method === 'get' && url === '/api/v1/brokers') return answer(config, 200, {items: [broker(ALPHA), broker(BETA)], inaccessible: []});
    // Plugin icons, settings: a failure there is their own affair.
    throw refuse(404);
};

const events = () => vi.mocked(notify).mock.calls.map(([event]) => ({name: event.name, detail: event.detail}));
const eventNames = () => events().map((event) => event.name);

const realAdapter = axiosInstance.defaults.adapter;
let nextUser = 6300;

beforeAll(async () => {
    await setupI18n();
});

afterAll(() => {
    axiosInstance.defaults.adapter = realAdapter;
});

beforeEach(() => {
    transitionClientSession(++nextUser);
    resetBrokerStore();
    localStorage.clear();
    Object.assign(server, {refused: null, gate: null, listGate: null, files: [], reports: [], lists: {files: 0, reports: 0}});
    axiosInstance.defaults.adapter = fakeServer;
    vi.mocked(notify).mockClear();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

async function openPage(tab: 'static' | 'brim') {
    render(FilesPage);
    const page = screen.getByTestId('files-page');
    await waitFor(() => expect(page).toHaveAttribute('data-busy', 'false'), {timeout: 3_000});
    if (tab === 'brim') await showTab('brim');
}

async function showTab(tab: 'static' | 'brim') {
    await fireEvent.click(screen.getByTestId(`files-tab-${tab}`));
    await waitFor(() => expect(screen.getByTestId('files-page')).toHaveAttribute('data-busy', 'false'));
}

/** Opens the upload area and picks files of these names. */
async function pick(names: string[]) {
    await fireEvent.click(screen.getByTestId('upload-button'));
    const files = names.map((name) => new File([name], name, {type: 'text/csv'}));
    await fireEvent.change(screen.getByTestId('file-input'), {target: {files}});
}

/** Which of these names the uploader lists, and no other file beside them. */
function expectListed(present: string[], absent: string[]) {
    const uploader = within(screen.getByTestId('file-uploader'));
    for (const name of present) expect(uploader.getByText(name), name).toBeInTheDocument();
    for (const name of absent) expect(uploader.queryByText(name), name).toBeNull();
    expect(uploader.queryAllByTestId('file-remove-btn')).toHaveLength(present.length);
}

function gate() {
    let release!: () => void;
    server.gate = new Promise<void>((resolve) => (release = resolve));
    return () => {
        server.gate = null;
        release();
    };
}

function listGate() {
    let release!: () => void;
    server.listGate = new Promise<void>((resolve) => (release = resolve));
    return () => {
        server.listGate = null;
        release();
    };
}

describe('static files', () => {
    const send = () => fireEvent.click(screen.getByTestId('file-upload-submit'));

    it('all sent: the area closes and the list is read again', async () => {
        await openPage('static');
        await pick(['a.csv', 'b.csv']);

        await send();

        await waitFor(() => expect(events()).toEqual([{name: 'file.uploaded', detail: {count: 2}}]));
        expect(screen.queryByTestId('file-uploader')).toBeNull();
        expect(server.lists.files).toBe(2);
    });

    it('one refused: the ones sent leave, the others stay, and the list is read again', async () => {
        await openPage('static');
        await pick(['a.csv', 'b.csv', 'c.csv']);
        server.refused = 'b.csv';

        await send();

        await waitFor(() => expect(eventNames()).toEqual(['file.upload.failed']));
        expect(server.files.map((file) => file.name)).toEqual(['a.csv', 'b.csv']);
        expectListed(['b.csv', 'c.csv'], ['a.csv']);
        expect(server.lists.files).toBe(2);

        // Closing asks about the files still there, no more.
        await fireEvent.click(screen.getByTestId('upload-button'));
        // The dialog publishes its handle on its header; the count is in the body below.
        expect(screen.getByTestId('files-close-uploader-confirm').parentElement).toHaveTextContent(`2 ${en.uploads.files}`);
    });

    it('«Upload» again sends only what is left', async () => {
        await openPage('static');
        await pick(['a.csv', 'b.csv', 'c.csv']);
        server.refused = 'b.csv';
        await send();
        await waitFor(() => expect(eventNames()).toEqual(['file.upload.failed']));
        server.refused = null;

        await send();

        await waitFor(() => expect(eventNames()).toContain('file.uploaded'));
        expect(server.files.map((file) => file.name)).toEqual(['a.csv', 'b.csv', 'b.csv', 'c.csv']);
        expect(events().at(-1)).toEqual({name: 'file.uploaded', detail: {count: 2}});
        expect(screen.queryByTestId('file-uploader')).toBeNull();
    });

    it('while they are being sent the area is out of reach, and a second «Upload» sends nothing twice', async () => {
        await openPage('static');
        await pick(['a.csv', 'b.csv']);
        const release = gate();

        await send();
        await waitFor(() => expect(server.files).toHaveLength(1));
        expect(screen.getByTestId('file-uploader').closest('[hidden]')).not.toBeNull();
        expect(screen.getByText(en.common.uploading)).toBeInTheDocument();
        expect(screen.getByTestId('upload-button')).toBeDisabled();
        await send();
        release();

        await waitFor(() => expect(eventNames()).toContain('file.uploaded'));
        expect(server.files.map((file) => file.name)).toEqual(['a.csv', 'b.csv']);
        expect(screen.getByTestId('upload-button')).toBeEnabled();
    });

    it('another tab and back: the area is empty, and closing it asks nothing', async () => {
        await openPage('static');
        await pick(['a.csv']);

        await showTab('brim');
        await showTab('static');
        expectListed([], ['a.csv']);
        await fireEvent.click(screen.getByTestId('upload-button'));

        expect(screen.queryByTestId('files-close-uploader-confirm')).toBeNull();
        expect(screen.queryByTestId('file-uploader')).toBeNull();
    });
});

describe('broker reports', () => {
    const dialog = () => screen.getByTestId('brim-assign-modal');
    const confirm = () => fireEvent.click(within(dialog()).getByTestId('brim-upload-confirm'));
    /** Which of the two reports the dialog lists (each row titles its name). */
    const rows = () => ['one.csv', 'two.csv'].filter((name) => within(dialog()).queryByTitle(name) !== null);

    /** Picks two reports and gives the first to one broker, the second to the other. */
    async function pickTwo() {
        await pick(['one.csv', 'two.csv']);
        await screen.findByTestId('brim-assign-modal');
        // The first select is «Assign all»; then one per report, in the order picked.
        for (const [select, id] of [
            [1, ALPHA],
            [2, BETA],
        ]) {
            await fireEvent.click(within(dialog()).getAllByRole('combobox')[select]);
            await fireEvent.click(await screen.findByTestId(`search-select-option-${id}`));
        }
        await waitFor(() => expect(within(dialog()).getByTestId('brim-upload-confirm')).toBeEnabled());
    }

    it('the second refused: the first leaves the dialog, the list is read again, and the retry is the same set', async () => {
        await openPage('brim');
        await pickTwo();
        server.refused = 'two.csv';
        const readBefore = server.lists.reports;

        await confirm();

        await waitFor(() => expect(rows()).toEqual(['two.csv']));
        expect(server.lists.reports).toBe(readBefore + 1);
        server.refused = null;
        await confirm();

        await waitFor(() => expect(screen.queryByTestId('brim-assign-modal')).toBeNull());
        const batch = server.reports[0].batch;
        expect(server.reports).toEqual([
            {name: 'one.csv', broker: String(ALPHA), batch},
            {name: 'two.csv', broker: String(BETA), batch},
            {name: 'two.csv', broker: String(BETA), batch},
        ]);
    });

    it('a new selection is a new set', async () => {
        await openPage('brim');
        await pickTwo();
        await confirm();
        await waitFor(() => expect(screen.queryByTestId('brim-assign-modal')).toBeNull());

        await pickTwo();
        await confirm();

        await waitFor(() => expect(server.reports).toHaveLength(4));
        expect(server.reports[2].batch).not.toBe(server.reports[0].batch);
        expect(server.reports[3].batch).toBe(server.reports[2].batch);
    });

    it('a second «Upload» while they are being sent sends nothing twice', async () => {
        await openPage('brim');
        await pickTwo();
        const release = gate();

        await confirm();
        await waitFor(() => expect(server.reports).toHaveLength(1));
        await confirm();
        release();

        await waitFor(() => expect(screen.queryByTestId('brim-assign-modal')).toBeNull());
        expect(server.reports.map((report) => report.name)).toEqual(['one.csv', 'two.csv']);
    });

    /** Whatever in the dialog can change the selection or close it: ✕, assign all, each row's select and «Rename», «Cancel». */
    function controls(): HTMLElement[] {
        const inside = within(dialog());
        return [inside.getByRole('button', {name: en.common.close}), ...inside.getAllByRole('combobox'), ...inside.getAllByRole('button', {name: en.uploads.rename}), inside.getByRole('button', {name: en.common.cancel})];
    }

    const upload = () => within(dialog()).getByTestId('brim-upload-confirm');
    const escape = () => fireEvent.keyDown(dialog(), {key: 'Escape'});

    /** The dialog is closed to the user: «Upload» is busy, nothing else answers, Escape asks nothing. */
    async function expectLocked() {
        expect(upload()).toHaveAttribute('aria-busy', 'true');
        for (const control of controls()) expect(control, control.outerHTML.slice(0, 120)).toBeDisabled();
        // The page's own «Close», behind the dialog, is still in the keyboard's reach.
        expect(screen.getByTestId('upload-button')).toBeDisabled();
        await escape();
        expect(screen.queryByTestId('files-close-uploader-confirm')).toBeNull();
    }

    it('while the reports are sent, and while the list is read again, the dialog is locked', async () => {
        await openPage('brim');
        await pickTwo();
        for (const control of controls()) expect(control).toBeEnabled();
        server.refused = 'two.csv';
        const releaseUpload = gate();
        const releaseList = listGate();
        const readBefore = server.lists.reports;

        await confirm();
        await waitFor(() => expect(server.reports).toHaveLength(1));
        await expectLocked();

        releaseUpload();
        await waitFor(() => expect(server.lists.reports).toBe(readBefore + 1));
        await expectLocked();

        releaseList();
        await waitFor(() => expect(upload()).not.toHaveAttribute('aria-busy'));
        expect(screen.getByTestId('upload-button')).toBeEnabled();
        for (const control of controls()) expect(control).toBeEnabled();
        await escape();
        expect(screen.getByTestId('files-close-uploader-confirm')).toBeInTheDocument();
    });

    it('a failure that is not the space limit is said in the dialog, not behind it, until the next try', async () => {
        await openPage('brim');
        await pickTwo();
        server.refused = 'two.csv';

        await confirm();

        const said = await within(dialog()).findByText('fake server 500');
        expect(screen.getAllByText('fake server 500')).toEqual([said]);

        server.refused = null;
        const release = gate();
        await confirm();
        expect(screen.queryByText('fake server 500')).toBeNull();
        release();
        await waitFor(() => expect(screen.queryByTestId('brim-assign-modal')).toBeNull());
    });

    it('closing the dialog forgets the failure: the next selection opens clean', async () => {
        await openPage('brim');
        await pickTwo();
        server.refused = 'two.csv';
        await confirm();
        await within(dialog()).findByText('fake server 500');

        await fireEvent.click(within(dialog()).getByRole('button', {name: en.common.cancel}));
        await waitFor(() => expect(screen.queryByTestId('brim-assign-modal')).toBeNull());
        await pickTwo();

        expect(screen.queryByText('fake server 500')).toBeNull();
    });
});
