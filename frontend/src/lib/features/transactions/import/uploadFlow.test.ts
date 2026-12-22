// @vitest-environment jsdom
/**
 * The uploads of the import wizard's step 1.
 *
 * What a closed wizard forgets: the wizard stays mounted while it is closed, so whatever `reset` leaves behind is on
 * screen when it opens again. And what a failed upload leaves in the console: never the user's file.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {setupI18n} from '$test/component';
import {createUploadFlow} from './uploadFlow.svelte';
import {createReportSetFlow} from './reportSetFlow.svelte';
import type {ReportSetGroup} from './importReportSets';
import {axiosFailure, watchConsole} from '$test/consoleSecrets';

const post = vi.hoisted(() => vi.fn());
vi.mock('$lib/api', () => ({axiosInstance: {post}, zodiosApi: {}}));
// `debug` is compiled out of a production build, and so is silenced here: in a debug build the toast store mirrors every
// toast through it, and a refused upload's toast names the file.
vi.mock('$lib/debug', () => ({debug: {log: vi.fn(), warn: vi.fn(), error: vi.fn(), info: vi.fn(), group: vi.fn(), groupEnd: vi.fn(), time: vi.fn(), timeEnd: vi.fn()}, isDebugEnabled: () => false}));

const SPACE_REFUSAL = {response: {status: 507, data: {detail: {code: 'storage_limit_exceeded', required_mb: 20}}}};

describe('createUploadFlow — reset', () => {
    beforeEach(async () => {
        await setupI18n();
        post.mockReset();
        vi.spyOn(console, 'error').mockImplementation(() => {});
    });

    it('forgets the refusal of the space limit', async () => {
        post.mockRejectedValue(SPACE_REFUSAL);
        const upload = createUploadFlow({t: (key) => key, brokers: () => [], open: () => true, ensureImportPlugins: async () => []});
        upload.onGlobalBrokerChange(1);
        upload.handleFilesChanged({files: [new File(['date;amount'], 'refused.csv')]});
        await upload.uploadAllPendingFiles();
        expect(upload.uploadRefusal, 'precondition: the refusal is said on step 1').toMatchObject({requiredMb: 20});

        upload.reset();

        expect(upload.uploadRefusal).toBeNull();
    });
});

// FM-13a. An upload's request body is the user's file, and an Axios error holds the request's body. Each path hands the
// call to `trySave`, which is what writes, or does not write, to the console.
describe('a failed upload of the import — the console never gets the file', () => {
    const NAME = 'private-export-7Q.csv';
    const refuse = async (_url: string, form: FormData) => {
        throw axiosFailure(400, {detail: 'synthetic'}, form);
    };
    const flow = () => createUploadFlow({t: (key) => key, brokers: () => [], open: () => true, ensureImportPlugins: async () => []});

    beforeEach(async () => {
        await setupI18n();
        post.mockReset();
    });

    /** Step 1 with the one file picked, for broker 1. */
    function picked() {
        const upload = flow();
        upload.onGlobalBrokerChange(1);
        upload.handleFilesChanged({files: [new File(['date;amount'], NAME)]});
        return upload;
    }

    /** The console holds nothing of the file, and the form that carried it was really sent. */
    function expectFileKeptOut(console_: ReturnType<typeof watchConsole>): void {
        const form = post.mock.calls.at(-1)![1] as FormData;
        expect((form.get('file') as File).name, 'premise: the request body is the file').toBe(NAME);
        expect(console_.leaked([NAME])).toEqual([]);
    }

    it('step 1: the upload of a picked file', async () => {
        const console_ = watchConsole();
        post.mockImplementation(refuse);

        await picked().uploadAllPendingFiles();

        expectFileKeptOut(console_);
    });

    it('a missing file added to a report set', async () => {
        const console_ = watchConsole();
        post.mockImplementation(refuse);
        const sets = createReportSetFlow({t: (key) => key, brokers: () => [], pendingFiles: () => []});
        const set = {key: 'synthetic-set', brokerId: 1, batchId: 'synthetic-batch', pluginCode: 'synthetic', files: []} as unknown as ReportSetGroup;

        await sets.uploadMissingIntoSet(set, 'synthetic-role', new File(['date;amount'], NAME));

        expectFileKeptOut(console_);
    });
});
