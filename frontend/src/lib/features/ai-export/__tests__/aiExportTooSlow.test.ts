/**
 * @vitest-environment node
 *
 * EX-P5 (release 1.5) — how long the page waits for an export, and what it says when that was not enough.
 *
 * The server builds one export at a time, so a request may wait for the others: this call alone waits
 * `AI_EXPORT_TIMEOUT_MS`, not the common 30 s. When it ends without an answer (the page's own limit, the server's 504, a
 * proxy that cuts sooner) the text says that it took too long, not that the server cannot be reached.
 */
import type {AxiosAdapter, InternalAxiosRequestConfig} from 'axios';
import {AxiosError} from 'axios';
import {afterEach, describe, expect, it, vi} from 'vitest';

import {axiosInstance} from '$lib/api';
import {SUPPORTED_LOCALES, type SupportedLocale} from '$lib/i18n';
import en from '$lib/i18n/en.json';
import es from '$lib/i18n/es.json';
import fr from '$lib/i18n/fr.json';
import itCatalogue from '$lib/i18n/it.json';
import {prepareAiExport} from '../aiExportClipboard';
import {AI_EXPORT_TIMEOUT_MS, AiExportNetworkError, AiExportUnknownError, normalizeAiExportClientError} from '../aiExportClient';
import {AI_EXPORT_DEFAULT_PERIOD} from '../aiExportOptions';
import {getAiExportErrorMessage, type AiExportTranslate} from '../ui';
import {compatibilityFixture, selectionFixture, snapshotFixture} from './runtimeFixtures';

const t: AiExportTranslate = (key) => key;
const commonAdapter = axiosInstance.defaults.adapter;

afterEach(() => {
    axiosInstance.defaults.adapter = commonAdapter;
    vi.restoreAllMocks();
});

/** A failed request, as axios raises it: `status` when somebody answered. */
function failure(code: string, status?: number, data: unknown = '<html>'): AxiosError {
    const config = {headers: {}} as InternalAxiosRequestConfig;
    return new AxiosError('failed', code, config, undefined, status === undefined ? undefined : {status, statusText: '', data, headers: {}, config});
}

describe('the wait of the page', () => {
    it('is the export’s own, and the caller can give it up', async () => {
        const seen: InternalAxiosRequestConfig[] = [];
        const selection = selectionFixture('dataset', 'portfolio.overview_and_history');
        const adapter: AxiosAdapter = async (config) => {
            seen.push(config);
            const request = JSON.parse(String(config.data));
            return {status: 200, statusText: 'OK', headers: {}, config, data: snapshotFixture(selection, request.detail_level, request.period)};
        };
        axiosInstance.defaults.adapter = adapter;
        const compatibility = compatibilityFixture();
        const controller = new AbortController();
        await prepareAiExport(
            {context: {domain: 'portfolio', snapshotAsOf: '2026-03-31', targetCurrency: 'EUR'}, options: {selectionKind: 'dataset', selectionId: 'portfolio.overview_and_history', detailLevel: 'standard', period: {...AI_EXPORT_DEFAULT_PERIOD}, responseLanguage: 'English'}, compatibility},
            {signal: controller.signal},
        );
        expect(seen).toHaveLength(1);
        expect(seen[0].timeout).toBe(AI_EXPORT_TIMEOUT_MS);
        expect(AI_EXPORT_TIMEOUT_MS).toBe(90_000);
        expect(seen[0].signal).toBe(controller.signal);
        expect(axiosInstance.defaults.timeout, 'the other calls keep their own').toBe(30_000);
    });
});

describe('getAiExportErrorMessage — an export that took too long', () => {
    it.each([
        ['the page stopped waiting', failure(AxiosError.ECONNABORTED)],
        ['the system’s own timeout', failure(AxiosError.ETIMEDOUT)],
        ['the server’s limit', failure(AxiosError.ERR_BAD_RESPONSE, 504, {detail: 'The AI Export did not end in time.', request_id: 'a1b2c3', error_type: 'ExportTimedOutError'})],
        ['a proxy that cut the answer', failure(AxiosError.ERR_BAD_RESPONSE, 504)],
        ['Cloudflare’s own', failure(AxiosError.ERR_BAD_RESPONSE, 524)],
    ])('%s', (_label, error) => {
        expect(getAiExportErrorMessage(t, normalizeAiExportClientError(error))).toBe('aiExport.tooSlow');
    });

    // GUARD: no answer at all, and any other failure, keep their own text.
    it('keeps «cannot reach the server» for a failed connection and the generic text for the rest', () => {
        const network = normalizeAiExportClientError(failure(AxiosError.ERR_NETWORK));
        expect(network).toBeInstanceOf(AiExportNetworkError);
        expect(getAiExportErrorMessage(t, network)).toBe('aiExport.networkFailed');
        const broken = normalizeAiExportClientError(failure(AxiosError.ERR_BAD_RESPONSE, 500));
        expect(broken).toBeInstanceOf(AiExportUnknownError);
        expect(getAiExportErrorMessage(t, broken)).toBe('aiExport.genericFailed');
    });

    it('has a sentence of its own in the four catalogues', () => {
        const catalogues: Record<SupportedLocale, {aiExport: Record<string, unknown>}> = {en, es, fr, it: itCatalogue};
        for (const locale of SUPPORTED_LOCALES) {
            const texts = catalogues[locale].aiExport;
            for (const key of ['tooSlow', 'slow']) {
                expect(texts[key], `${locale} ${key}`).toBeTypeOf('string');
                expect([texts.networkFailed, texts.genericFailed], `${locale} ${key}`).not.toContain(texts[key]);
            }
            expect(texts.tooSlow).not.toBe(texts.slow);
        }
    });
});
