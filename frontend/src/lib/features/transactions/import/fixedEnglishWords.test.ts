// @vitest-environment jsdom
/**
 * The import wizard's words that used to be fixed English (lot L9): three table headers and three failure sentences.
 *
 * Every word the user reads goes through the translator the module was given. The headers `Broker`, `Plugin`, `Status` and
 * `Size` of the step 1, 2 and 3 tables, and the sentences `Upload failed` (step 1, and a file added to a report set) and
 * `Preview failed`, were literals: an Italian, French or Spanish user read English. Each test hands the module a translator
 * that wraps its key, `«key»`, and asserts the wrapped key: no translated text is asserted, so the test holds in every
 * language. Keys already in the catalogue are reused (`common.status`, `common.broker`, `uploads.fileSize`,
 * `uploads.uploadFailed`, `importWizard.pluginLabel`); the preview's sentence is new (`importWizard.previewFailedFallback`).
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {setupI18n} from '$test/component';
import {t as realT} from '$lib/i18n';
import {buildAnalyzeColumns} from './analyzeColumns';
import {buildBrokerFileColumns} from './brokerFileColumns';
import {buildPendingFileColumns} from './uploadColumns';
import {createFilePreview} from '$lib/features/files/filePreview.svelte';
import {createReportSetFlow} from './reportSetFlow.svelte';
import {createUploadFlow} from './uploadFlow.svelte';

const post = vi.hoisted(() => vi.fn());
const notified = vi.hoisted(() => vi.fn());
const fetchPreview = vi.hoisted(() => vi.fn());
vi.mock('$lib/api', () => ({axiosInstance: {post}, zodiosApi: {}}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: notified}));
vi.mock('$lib/utils/files/filePreview', () => ({fetchFilePreview: fetchPreview}));

const wrap = (key: string) => `«${key}»`;

/** The header of the column `id`, as the table asks for it. */
function headerOf(columns: {id: string; header?: unknown}[], id: string): string {
    const column = columns.find((c) => c.id === id);
    if (!column) throw new Error(`no column ${id}`);
    return typeof column.header === 'function' ? (column.header as () => string)() : String(column.header);
}

beforeEach(async () => {
    await setupI18n();
    post.mockReset();
    notified.mockReset();
    fetchPreview.mockReset();
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

describe('the headers of the wizard tables go through the translator', () => {
    it('step 1 (files waiting): size and status', () => {
        const columns = buildPendingFileColumns({t: wrap, brokers: () => [], canCreateBroker: () => true, renamePendingFile: () => {}, onFileBrokerChange: () => {}, requestCreateBroker: () => {}});

        expect(headerOf(columns, 'size')).toBe(wrap('uploads.fileSize'));
        expect(headerOf(columns, 'status')).toBe(wrap('common.status'));
    });

    it('step 2 (the reports a broker holds): status and size', () => {
        const columns = buildBrokerFileColumns({t: wrap, selectedFiles: () => [], updateFilePlugin: () => {}, getFileStatus: () => ''});

        expect(headerOf(columns, 'status')).toBe(wrap('common.status'));
        expect(headerOf(columns, 'size')).toBe(wrap('uploads.fileSize'));
    });

    it('step 3 (analysis): broker, plugin and status', () => {
        const columns = buildAnalyzeColumns({t: wrap, heldImportPlugins: () => []});

        expect(headerOf(columns, 'brokerName')).toBe(wrap('common.broker'));
        expect(headerOf(columns, 'pluginName')).toBe(wrap('importWizard.pluginLabel'));
        expect(headerOf(columns, 'status')).toBe(wrap('common.status'));
    });

    it('the catalogue holds every key those headers read, and the preview sentence, in the four languages’ shared source', () => {
        const translate = get(realT);
        for (const key of ['uploads.fileSize', 'common.status', 'common.broker', 'importWizard.pluginLabel', 'uploads.uploadFailed', 'importWizard.previewFailedFallback']) {
            expect(translate(key), `control: the catalogue has ${key}`).not.toBe(key);
        }
    });
});

describe('the failure sentences go through the translator', () => {
    it('step 1: a file that fails with no message of its own says «upload failed» in the interface language', async () => {
        post.mockRejectedValue(new Error(''));
        const upload = createUploadFlow({t: wrap, brokers: () => [], open: () => true, ensureImportPlugins: async () => []});
        upload.onGlobalBrokerChange(1);
        upload.handleFilesChanged({files: [new File(['date;amount'], 'refused.csv')]});

        await upload.uploadAllPendingFiles();

        const failed = upload.pendingFiles.find((f) => f.status === 'error');
        expect(failed?.errorMessage).toContain(wrap('uploads.uploadFailed'));
    });

    it('a file added to a report set that fails with no message of its own says it in the interface language', async () => {
        post.mockRejectedValue(new Error(''));
        const flow = createReportSetFlow({t: wrap, brokers: () => [], pendingFiles: () => []});
        const set = {key: 'probe-set', brokerId: 1, batchId: 'b1', pluginCode: 'probe', uploadedAt: '', files: []} as never;

        await flow.uploadMissingIntoSet(set, 'role', new File(['x'], 'missing.csv'));

        const toast = notified.mock.calls.map(([event]) => event?.toast?.message).find((message) => typeof message === 'string');
        expect(toast).toContain(wrap('uploads.uploadFailed'));
    });

    it('the preview of a file that fails with no message of its own says «preview failed» in the interface language', async () => {
        fetchPreview.mockRejectedValue(new Error(''));
        const preview = createFilePreview({zIndex: () => 70, t: wrap});

        await preview.openPreview('file-1');

        expect(preview.error).toBe(wrap('importWizard.previewFailedFallback'));
    });
});
