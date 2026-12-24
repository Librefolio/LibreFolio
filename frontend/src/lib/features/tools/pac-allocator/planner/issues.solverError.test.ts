/**
 * Lot SE of project 67: `allocation.solver_numerical_error`, the warning a result carries when SCIP failed inside a stage
 * after a plan was held. The plan is shown, not proven, and the stop reads «time limit»; this note names the real cause.
 * The result's notes already list every warning through `presentIssue`; what the code needs is its message, in each of the
 * four languages. Nothing reads the translated text: the message must resolve (not fall back to its key) and differ from
 * the English one outside English.
 *
 * And the slow upload (PN-LIMITI of release 1.5): a scenario that does not reach the server in time is a client error of its
 * own, `upload_timeout`. The error panel and the preview's line say one sentence, the platform's, and the panel offers Retry.
 */
import {get} from 'svelte/store';
import {locale, t, waitLocale} from 'svelte-i18n';
import {beforeAll, describe, expect, it} from 'vitest';

import {setupI18n} from '$test/component';
import {ToolClientError} from '../../contracts';
import {toolErrorMessage} from '../../presentation';
import {clientErrorRetryable, issueMessageKey, previewReasonKey} from './issues';

const CODE = 'allocation.solver_numerical_error';
const SLOW_UPLOAD_KEY = 'tools.errors.slowUpload';

beforeAll(async () => {
    await setupI18n('en');
});

async function messageIn(language: string, key: string): Promise<string> {
    locale.set(language);
    await waitLocale(language);
    return get(t)(key);
}

async function expectItsMessageInFourLanguages(key: string): Promise<void> {
    const english = await messageIn('en', key);
    expect(english).not.toBe(key);
    for (const language of ['it', 'fr', 'es']) {
        const message = await messageIn(language, key);
        expect(message, language).not.toBe(key);
        expect(message, language).not.toBe(english);
    }
}

describe('the solver numerical error note', () => {
    it('has its message in the four languages', async () => {
        await expectItsMessageInFourLanguages(issueMessageKey(CODE));
    });
});

describe('the slow upload', () => {
    const slowUpload = new ToolClientError('timeout', 'upload_timeout', {httpStatus: 503});

    it('has its message in the four languages', async () => {
        await expectItsMessageInFourLanguages(SLOW_UPLOAD_KEY);
    });

    it('is said by the error panel with its own sentence, not with that of every timeout', () => {
        expect(toolErrorMessage(slowUpload).key).toBe(SLOW_UPLOAD_KEY);
        expect(toolErrorMessage(new ToolClientError('timeout', 'transport_timeout')).key, 'the other timeout keeps its own').toBe('tools.errors.timeout');
    });

    it('is said by the preview with the same sentence', () => {
        expect(previewReasonKey('upload_timeout')).toBe(SLOW_UPLOAD_KEY);
    });

    it('may be tried again, unlike a refusal', () => {
        expect(clientErrorRetryable(slowUpload)).toBe(true);
        expect(clientErrorRetryable(new ToolClientError('http', 'request_rejected', {httpStatus: 503}))).toBe(false);
    });
});
