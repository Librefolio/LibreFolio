// @vitest-environment jsdom
/**
 * The upload flow of the import wizard's step 1: what a closed wizard forgets.
 *
 * The wizard stays mounted while it is closed, so whatever `reset` leaves behind is on screen when it opens again.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {setupI18n} from '$test/component';
import {createUploadFlow} from './uploadFlow.svelte';

const post = vi.hoisted(() => vi.fn());
vi.mock('$lib/api', () => ({axiosInstance: {post}, zodiosApi: {}}));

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
