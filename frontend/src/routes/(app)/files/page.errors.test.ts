// @vitest-environment jsdom
/**
 * What the Files page says when a request of its own fails: the list, a static upload, a deletion of one file and of the
 * selected ones. The bin of a card in the grid asks before it deletes, as the list does. It says the server's words, and without any it says a sentence of the interface's language, never the
 * library's «Request failed…» nor an English sentence of its own. A refusal of the space limit keeps its own notice.
 *
 * How it is tested: the real page. Stand-ins are the API client (every alias answers `undefined` unless a case says
 * otherwise), the files table and the uploader, which only keep the props the page hands them so that a case can call
 * `onDelete`, the selection's action and `onupload`.
 *
 * The language is Italian: in English the two existing sentences read like the text the page used to hard-code.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

type TableProps = {
    type: 'static' | 'brim';
    onDelete: (id: string) => Promise<void>;
    onSelectionChange: (ids: string[]) => void;
    selectionActions: Array<{id: string; onClick: (files: Array<{id: string}>) => unknown}>;
};
type UploaderProps = {onupload?: (detail: {files: File[]}) => Promise<void>};

const boundary = vi.hoisted(() => ({
    api: new Map<string, ReturnType<typeof vi.fn>>(),
    post: vi.fn(),
    table: {props: null as unknown},
    uploader: {props: null as unknown},
}));
vi.mock('$lib/api', () => {
    const zodiosApi = new Proxy(
        {},
        {
            get(_target, alias: string) {
                if (!boundary.api.has(alias))
                    boundary.api.set(
                        alias,
                        vi.fn(async () => undefined),
                    );
                return boundary.api.get(alias);
            },
        },
    );
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {post: boundary.post, get: vi.fn(async () => ({data: {}}))}};
});
vi.mock('$lib/features/files/FilesTable.svelte', () => ({
    default: (_anchor: unknown, props: TableProps) => {
        boundary.table.props = props;
        return {getTableRef: () => undefined};
    },
}));
vi.mock('$lib/components/ui/media/FileUploader.svelte', () => ({
    default: (_anchor: unknown, props: UploaderProps) => {
        boundary.uploader.props = props;
        return {removeSent: () => {}, replaceFile: () => {}};
    },
}));

import {_} from '$lib/i18n';
import FilesPage from './+page.svelte';

const LIST = 'list_files_api_v1_uploads_get';
const DELETE_STATIC = 'delete_file_api_v1_uploads__file_id__delete';
const DELETE_BRIM = 'delete_file_api_v1_brokers_import_files__file_id__delete';

const FILE = {id: 'file-1', original_name: 'synthetic.csv', scope: 'personal', size_bytes: 10, uploaded_at: '2026-01-01T00:00:00Z', mime_type: 'text/csv', url: '/x', can_delete: true};

/** A refusal with the server's words, as axios hands it over. */
const refusal = (detail: unknown, status = 409) => Object.assign(new Error(`Request failed with status code ${status}`), {response: {status, data: {detail}}});
/** A failure that says nothing: what is left is the page's own sentence. */
const silence = () => new Error('');

const api = (alias: string) => {
    if (!boundary.api.has(alias))
        boundary.api.set(
            alias,
            vi.fn(async () => undefined),
        );
    return boundary.api.get(alias)!;
};
const said = () => screen.getByTestId('info-banner-error').textContent?.trim();
const sentence = (key: string) => get(_)(key);
const table = () => boundary.table.props as TableProps;

/** The page on its static tab, with one file listed. */
async function mountWithFile() {
    api(LIST).mockResolvedValue({items: [FILE]});
    render(FilesPage);
    await waitFor(() => expect(boundary.table.props, 'precondition: the list is drawn').not.toBeNull());
}

const DELETIONS = [
    {name: 'one file', alias: DELETE_STATIC, run: () => table().onDelete(FILE.id)},
    {
        name: 'the selected files',
        alias: DELETE_STATIC,
        run: async () => {
            table().onSelectionChange([FILE.id]);
            await table()
                .selectionActions.find((action) => action.id === 'delete')!
                .onClick([FILE]);
        },
    },
    {
        name: 'one broker report',
        alias: DELETE_BRIM,
        run: async () => {
            boundary.table.props = null;
            api('list_files_api_v1_brokers_import_files_get').mockResolvedValue([{file_id: 'report-1', filename: 'synthetic.csv', status: 'uploaded', uploaded_at: '2026-01-01T00:00:00Z', size_bytes: 10, can_delete: true}]);
            await fireEvent.click(screen.getByTestId('files-tab-brim'));
            await waitFor(() => expect(table()?.type, 'precondition: the reports are listed').toBe('brim'));
            await table().onDelete('report-1');
        },
    },
];

async function upload() {
    await fireEvent.click(screen.getByTestId('upload-button'));
    await waitFor(() => expect(boundary.uploader.props, 'precondition: the uploader is open').not.toBeNull());
    await (boundary.uploader.props as UploaderProps).onupload!({files: [new File(['a'], 'synthetic.txt')]});
}

beforeAll(async () => {
    await setupI18n('it');
});

beforeEach(() => {
    boundary.api.clear();
    boundary.post.mockReset();
    boundary.table.props = null;
    boundary.uploader.props = null;
    // A case that opens the reports' tab must not decide the next one's.
    window.localStorage?.clear();
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('Files page — the list that could not be loaded', () => {
    it('says the server’s words', async () => {
        api(LIST).mockRejectedValue(refusal('the-server-says-list', 503));
        render(FilesPage);

        await waitFor(() => expect(said()).toContain('the-server-says-list'));
        expect(said()).not.toContain('Request failed');
    });

    it('without any, says a sentence in the interface’s language', async () => {
        api(LIST).mockRejectedValue(silence());
        render(FilesPage);

        await waitFor(() => expect(said()).toContain(sentence('common.errorOccurred')));
    });
});

describe('Files page — a static upload that failed', () => {
    it('says the server’s words', async () => {
        await mountWithFile();
        boundary.post.mockRejectedValue(refusal('the-server-says-upload', 400));

        await upload();

        await waitFor(() => expect(said()).toContain('the-server-says-upload'));
        expect(said()).not.toContain('Request failed');
    });

    it('without any, says «upload failed» in the interface’s language', async () => {
        await mountWithFile();
        boundary.post.mockRejectedValue(silence());

        await upload();

        await waitFor(() => expect(said()).toContain(sentence('uploads.uploadFailed')));
    });

    it('a refusal of the space limit keeps its own notice, and no error box', async () => {
        await mountWithFile();
        boundary.post.mockRejectedValue(refusal({code: 'storage_limit_exceeded', required_mb: 5}, 413));

        await upload();

        await waitFor(() => expect(screen.getByTestId('storage-limit-refusal')).toBeInTheDocument());
        expect(screen.queryByTestId('info-banner-error')).toBeNull();
    });
});

describe('Files page — the bin of a card, in the grid', () => {
    /** The page on its static tab, as cards, and the window that asks. */
    async function askToDelete() {
        await mountWithFile();
        await fireEvent.click(screen.getByTestId('view-mode-grid'));
        await fireEvent.click(await screen.findByTestId(`file-grid-delete-${FILE.id}`));
        await screen.findByTestId('files-delete-confirm');
    }

    it('asks first, in the words of the list, and names the file', async () => {
        await askToDelete();

        expect(screen.getByTestId('confirm-modal-message')).toHaveTextContent(sentence('uploads.deleteConfirm'));
        expect(within(screen.getByRole('dialog')).getByText(FILE.original_name)).toBeInTheDocument();
        expect(api(DELETE_STATIC), 'nothing is deleted by the first press').not.toHaveBeenCalled();
    });

    it('a «no» deletes nothing', async () => {
        await askToDelete();
        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));

        await waitFor(() => expect(screen.queryByTestId('files-delete-confirm')).toBeNull());
        expect(api(DELETE_STATIC)).not.toHaveBeenCalled();
        expect(screen.getByTestId(`file-grid-delete-${FILE.id}`)).toBeInTheDocument();
    });

    it('a «yes» deletes that file, once', async () => {
        await askToDelete();
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));

        await waitFor(() => expect(api(DELETE_STATIC)).toHaveBeenCalledTimes(1));
        expect(api(DELETE_STATIC)).toHaveBeenCalledWith(undefined, {params: {file_id: FILE.id}});
        await waitFor(() => expect(screen.queryByTestId('files-delete-confirm')).toBeNull());
    });
});

describe.each(DELETIONS)('Files page — the deletion of $name that failed', ({alias, run}) => {
    it('says the server’s words', async () => {
        await mountWithFile();
        api(alias).mockRejectedValue(refusal('the-server-says-delete', 403));

        await run();

        await waitFor(() => expect(said()).toContain('the-server-says-delete'));
        expect(said()).not.toContain('Request failed');
    });

    it('without any, says «delete failed» in the interface’s language', async () => {
        await mountWithFile();
        api(alias).mockRejectedValue(silence());

        await run();

        await waitFor(() => expect(said()).toContain(sentence('uploads.deleteFailed')));
    });
});
