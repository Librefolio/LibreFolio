/**
 * An empty translation reads like a missing one (FE-B7): every label that keeps a fallback for a key the catalogue
 * lacks keeps it for a key that maps to `""` too. Each case asks twice, once with a translator that echoes the key, as
 * svelte-i18n does on a miss, and once with one that answers `""`.
 */
import {describe, expect, it} from 'vitest';
import {ctaLabel} from '$lib/components/ui/feedback/dataQualityCta';
import {probeRateLimitMessage, resolveProviderError} from '$lib/features/assets/resolveProviderError';
import {localizeName} from '$lib/features/dashboard/allocationHistoryOption';
import {translateErrorCode} from '$lib/features/risk/levels/levelHelpers';
import {toolName} from '$lib/features/tools/presentation';
import {resolveParseRefusalMessage} from '$lib/features/transactions/import/defaultPluginCheck';
import {resolveGapFixFailureMessage, resolveParseFailureMessage} from '$lib/features/transactions/import/parseFailure';
import {resolveIssueMessage, translateFieldName} from '$lib/features/transactions/resolveValidationMessage';

type Translator = (key: string, options?: unknown) => string;

const missing: Translator = (key) => key;
const empty: Translator = () => '';
const detail = (body: unknown, status = 422) => ({response: {status, data: {detail: body}, headers: {}}});

const CASES: ReadonlyArray<[string, (t: Translator) => string | null, string]> = [
    ['a data-quality action', (t) => ctaLabel(t, 'add_fx_pair'), 'add fx pair'],
    ['a sector of the allocation history', (t) => localizeName({dimension: 'sector', t: t as never, _: t as never}, 'Industrials'), 'Industrials'],
    ['a type of the allocation history', (t) => localizeName({dimension: 'type', t: t as never, _: t as never}, 'ETF'), 'ETF'],
    ['a risk error code', (t) => translateErrorCode('unheard_of', (key) => (key === 'risk.fallback' ? 'Something failed' : t(key)), 'risk.fallback'), 'Something failed'],
    ['a tool name', (t) => toolName({name: 'Planner', name_i18n_key: 'tools.planner.name'} as never, t as never), 'Planner'],
    ['a field name', (t) => translateFieldName('cash.amount', t), 'Cash amount'],
    ['a validation issue', (t) => resolveIssueMessage({code: 'unheard_of', error: 'raw text'}, t), 'raw text'],
    ['a provider error code', (t) => resolveProviderError({error_code: 'unheard_of', error: 'raw text'}, t as never), 'raw text'],
    ['a paused provider', (t) => resolveProviderError({error_code: 'RATE_LIMITED', error: 'raw text', error_details: {retry_after_seconds: 60}}, t as never), 'raw text'],
    ['a stale fund value', (t) => resolveProviderError({error_code: 'NO_DATA', error: 'raw text', error_details: {nav_date: '2026-01-02'}}, t as never), 'raw text'],
    ['a probe refused by the rate limit', (t) => probeRateLimitMessage(detail({error_code: 'PROBE_RATE_LIMITED', retry_after: 30, message: 'Too many checks'}, 429), t as never), 'Too many checks'],
    ['a refused parse', (t) => resolveParseRefusalMessage({code: 'unheard_of', message: 'bad file', context: {}}, t), 'Bad file.'],
    ['a refused preview', (t) => resolveParseFailureMessage(detail({code: 'preview_unreadable', message: 'no preview'}), t), 'no preview'],
    ['a refused gap fix', (t) => resolveGapFixFailureMessage(detail({code: 'ledger_unreadable', reason: 'unheard_of', message: 'ledger unreadable'}), t), 'ledger unreadable'],
];

describe('an empty translation', () => {
    it.each(CASES)('%s: keeps the fallback of a missing key', (_name, label, fallback) => {
        expect(label(missing)).toBe(fallback);
        expect(label(empty)).toBe(fallback);
    });
});
