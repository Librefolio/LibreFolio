// @vitest-environment node
/**
 * importWizard.brimNotice / brimEvidence / brimSuggestion — the keys of the report-set plugins' notices, todo evidence
 * and split suggestions (Vitest, node).
 *
 * Why. A BRIM plugin writes in the language of the bank's files; the frontend words a notice, an evidence comment or a
 * suggestion by its code, and a missing key silently falls back to the plugin's text. The catalogue build fills a missing
 * it, fr or es entry from English, so a forgotten key would never show. This file reads the SOURCES,
 * `lib/features/transactions/import/i18n/<lang>.json`, never the generated catalogue.
 *
 * Contract (structure and behaviour, never the words).
 *   - every key exists and is not empty, in the four sources;
 *   - its ICU placeholders are only names of the context listed for it (`balance_chain_broken` and the suggestions: none);
 *   - formatted with that context, written as the resolvers write it (`brimNoticeValues`), it is one string with no
 *     brace left. A list value (`proofs`) used as a placeholder formats to an array, not a string.
 *
 * Control. The reader is proven on a key that exists today, an invented key is reported missing, and the placeholder
 * reader walks plural and select bodies.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, in the Vitest list of `front_utility_unit` (action `core-unit`).
 */
import {readFileSync} from 'node:fs';
import {getMessageFormatter} from 'svelte-i18n';
import {describe, expect, it} from 'vitest';
import {brimNoticeValues} from '$lib/features/transactions/resolveBrimNotice';

const LANGUAGES = ['en', 'it', 'fr', 'es'] as const;
type Lang = (typeof LANGUAGES)[number];
type Namespace = 'brimNotice' | 'brimEvidence' | 'brimSuggestion' | 'reportSet.reason' | 'reportSet.warning';

/** A code and the contexts its plugin may send: the placeholder names allowed are the keys of those contexts. */
interface Wording {
    namespace: Namespace;
    code: string;
    contexts: ReadonlyArray<Record<string, unknown>>;
}

const EXCLUDED = ['no_counterpart', 'ambiguous', 'not_yet_settled', 'outside_cash_coverage', 'superseded', 'status', 'unknown_type', 'invalid'] as const;

const counted = (extra: Record<string, unknown> = {}) => [
    {count: 1, ...extra},
    {count: 5, ...extra},
];
const excluded = (namespace: Namespace): Wording[] => EXCLUDED.map((reason) => ({namespace, code: `excluded_${reason}`, contexts: counted({reason})}));
/** The codes a notice and its evidence comment share. */
const shared = (namespace: Namespace): Wording[] => [
    ...excluded(namespace),
    ...['deferred_rows', 'name_mismatch', 'deposit_assumed'].map((code) => ({namespace, code, contexts: counted()})),
    {namespace, code: 'proof_discarded', contexts: counted({proofs: ['E1', 'E2']})},
    ...['demerger', 'demerger_old_leg'].map((code) => ({namespace, code, contexts: [{row: 12, name: 'Probe Holding'}]})),
];

const WORDINGS: readonly Wording[] = [
    ...shared('brimNotice'),
    // The list of days is not for the wording: no placeholder at all.
    {namespace: 'brimNotice', code: 'balance_chain_broken', contexts: [{}]},
    // The notes K3c gave a code (L10b). Money rides as `amount` + `currency`, so the wizard masks it under privacy; Intesa's are the
    // ones written in free text before; Investimental's name an order; the Crédit Agricole notes count rows or take no value.
    // `crypto_fee_as_adjustment` names its fee as `{amount}` (DF-8h-5b): every digit, in its crypto ticker.
    {namespace: 'brimNotice', code: 'crypto_fee_as_adjustment', contexts: [{row: 3, amount: '0.0001', currency: 'BTC'}]},
    {namespace: 'brimNotice', code: 'dividend_without_ticker_as_interest', contexts: [{row: 4, name: 'Probe Corp'}]},
    {namespace: 'brimNotice', code: 'reward_without_units', contexts: [{row: 5, name: 'Probe reward', date: '2026-01-02', amount: '1.50', currency: 'EUR'}]},
    ...['investimental_cash_estimated', 'investimental_fill_mismatch', 'investimental_fee_unreadable'].map((code) => ({namespace: 'brimNotice' as const, code, contexts: [{order: 'A1'}]})),
    {namespace: 'brimNotice', code: 'investimental_several_days', contexts: [{order: 'A1', days: '2026-01-02, 2026-01-03', date: '2026-01-03'}]},
    ...['intesa_no_securities_movements', 'intesa_snapshot_no_date', 'intesa_snapshot_no_cash', 'intesa_snapshot_empty'].map((code) => ({namespace: 'brimNotice' as const, code, contexts: [{}]})),
    {namespace: 'brimNotice', code: 'intesa_snapshot_no_cost', contexts: [{name: 'Probe Fund'}]},
    {namespace: 'brimNotice', code: 'ca_no_account_neutral', contexts: counted()},
    {namespace: 'brimEvidence', code: 'ca_no_account_neutral', contexts: counted()},
    {namespace: 'brimNotice', code: 'ca_no_account_export', contexts: [{}]},
    {namespace: 'brimEvidence', code: 'ca_no_account_export', contexts: [{}]},
    {namespace: 'brimNotice', code: 'fee_refunds_as_interest', contexts: counted()},
    // L10c: the Crédit Agricole notices and todos that had no wording. A todo is worded by its reason code in the same two spaces.
    // `ca_account_trade_bundled_amount` has a wording but no comment of its own code: its two tables carry a `comment_code` each (IP-10, rows below).
    {namespace: 'brimNotice', code: 'ca_securities_empty', contexts: [{}]},
    ...['ca_securities_unknown_causale', 'ca_account_invalid_amount'].flatMap((code) => (['brimNotice', 'brimEvidence'] as const).map((namespace) => ({namespace, code, contexts: [{causale: 'PROBE', row: 3, report_issue: true}]}))),
    ...(['brimNotice', 'brimEvidence'] as const).map((namespace) => ({namespace, code: 'ca_account_maturity_unlinked', contexts: [{causale: 'PROBE', row: 3, name: 'Probe Bond'}]})),
    {
        namespace: 'brimNotice',
        code: 'ca_unknown_causale',
        contexts: [
            {causali: ['A'], row_count: 1, report_issue: true},
            {causali: ['A', 'B'], row_count: 5, report_issue: true},
        ],
    },
    ...(['brimNotice', 'brimEvidence'] as const).map((namespace) => ({
        namespace,
        code: 'opening_balance_computed',
        contexts: [
            {date: '2026-01-02', amount: '1234.56', currency: 'EUR', statement_date: '2026-01-03', uncovered_from: '', uncovered_to: '', uncovered_days: 0},
            {date: '2026-01-02', amount: '1234.56', currency: 'EUR', statement_date: '2026-01-09', uncovered_from: '2026-01-05', uncovered_to: '2026-01-06', uncovered_days: 2},
        ],
    })),
    ...(['brimNotice', 'brimEvidence'] as const).map((namespace) => ({namespace, code: 'ca_account_charge_unallocated', contexts: [{causale: 'PROBE', row: 3}]})),
    ...(['brimNotice', 'brimEvidence'] as const).map((namespace) => ({namespace, code: 'ca_account_trade_sell_quantity_presumed', contexts: [{causale: 'PROBE', row: 3, name: 'Probe Bond', isin: 'IT0000000000', nominale: '1000'}]})),
    {namespace: 'brimNotice', code: 'ca_account_trade_bundled_amount', contexts: [{causale: 'PROBE', row: 3, name: 'Probe Bond', isin: 'IT0000000000', cash: '100.00', nominale: '100.00', delta: '0', currency: 'EUR'}]},
    ...(['brimNotice', 'brimEvidence'] as const).map((namespace) => ({
        namespace,
        code: 'ca_account_trade_unresolved',
        contexts: ['sign_mismatch', 'ambiguous_name', 'ambiguous_nominal', 'no_quantity', 'fund_redemption', 'no_keyword'].map((reason) => ({causale: 'PROBE', row: 3, reason, name: 'Probe Bond', candidates: 'Probe Bond A, Probe Bond B', cash: '100.00', currency: 'EUR'})),
    })),
    {namespace: 'brimNotice', code: 'derived_quantity', contexts: [{causale: 'PROBE', name: 'Probe Bond', ctv: '1000.00', price: '100'}]},
    // IP-10: the four comments of `ca_account_trade_bundled_amount`, one per table and variant, picked by the table's `comment_code`.
    ...['bundled_sell_net', 'bundled_buy_difference', 'bundled_buy_par', 'bundled_coupon'].map((code) => ({
        namespace: 'brimEvidence' as const,
        code,
        contexts: [{causale: 'PROBE', row: 3, name: 'Probe Bond', isin: 'IT0000000000', cash: '100.00', nominale: '100.00', delta: '-1.50', delta_abs: '1.50', currency: 'EUR', nominale_row: 7}],
    })),
    {namespace: 'brimEvidence', code: 'fee_refunds_as_interest', contexts: counted()},
    // Why a Crédit Agricole securities row is standalone (a label in the parse detail, no values).
    ...['no_account', 'in_gap'].map((code) => ({namespace: 'reportSet.reason' as const, code, contexts: [{}]})),
    // IP-4: the preview warning when rows imported without an account export fall inside the period of an account file.
    {namespace: 'reportSet.warning', code: 'covers_no_account_rows', contexts: [{count: 3, start: '2026-01-02', end: '2026-01-30'}]},
    // The warnings the plugins wrap with `io.coded` (K3 L8, L10, L11): the file holds no valid transaction, a cash-only row's quantity dropped.
    {namespace: 'brimNotice', code: 'no_valid_transactions', contexts: [{}]},
    {namespace: 'brimNotice', code: 'row_discarded_quantity', contexts: [{row: 7, type: 'DIVIDEND'}]},
    // A fee or a tax the amount holds and the file does not let the importer read (release 1.5).
    {namespace: 'brimNotice', code: 'charge_unreadable', contexts: [{row: 7}]},
    // The core's rounding to 15 significant digits: a count in the notice (plural), a fixed text under the table.
    {namespace: 'brimNotice', code: 'values_rounded', contexts: counted()},
    {namespace: 'brimEvidence', code: 'values_rounded', contexts: [{}]},
    ...shared('brimEvidence'),
    {
        namespace: 'brimEvidence',
        code: 'danske_trade_charges_included',
        contexts: [
            {row: 12, name: 'Probe Holding', type: 'BUY'},
            {row: 12, name: 'Probe Holding', type: 'SELL'},
        ],
    },
    ...['price_currency_unknown', 'trade_confirmation'].map((code) => ({namespace: 'brimSuggestion' as const, code, contexts: [{}]})),
];

/** `lib/features/transactions/import/i18n/<lang>.json`, read from disk. */
function sourceText(lang: Lang, namespace: Namespace | string, code: string): string | undefined {
    let current: unknown = JSON.parse(readFileSync(new URL(`../features/transactions/import/i18n/${lang}.json`, import.meta.url), 'utf8'));
    for (const step of ['importWizard', ...namespace.split('.'), code]) {
        if (typeof current !== 'object' || current === null || !Object.hasOwn(current, step)) return undefined;
        current = (current as Record<string, unknown>)[step];
    }
    return typeof current === 'string' ? current : undefined;
}

/** The nodes of the runtime formatter's ICU AST that name a value: argument 1, number 2, date 3, time 4, select 5, plural 6. */
type IcuNode = {type: number; value?: unknown; options?: Record<string, {value: IcuNode[]}>; children?: IcuNode[]};

function placeholdersOf(message: string, lang: Lang): string[] {
    const names = new Set<string>();
    const walk = (nodes: IcuNode[]) => {
        for (const node of nodes) {
            if (node.type >= 1 && node.type <= 6) names.add(String(node.value));
            for (const option of Object.values(node.options ?? {})) walk(option.value);
            walk(node.children ?? []);
        }
    };
    walk(getMessageFormatter(message, lang).getAst() as unknown as IcuNode[]);
    return [...names].sort();
}

describe('importWizard — notices, evidence comments and suggestions of the report sets, in the four languages', () => {
    it('Control: the reader finds an existing key, reports an invented one, and reads the placeholders inside plural and select', () => {
        for (const lang of LANGUAGES) expect(sourceText(lang, 'brimNotice', 'corporate_action')?.trim().length ?? 0, `corporate_action in ${lang}.json`).toBeGreaterThan(0);
        expect(sourceText('en', 'brimNotice', 'noSuchKey')).toBeUndefined();
        expect(placeholdersOf('{count, plural, one {# of {name}} other {{type, select, BUY {a {row}} other {b}}}}', 'en')).toEqual(['count', 'name', 'row', 'type']);
        expect(placeholdersOf('No value at all', 'en')).toEqual([]);
    });

    for (const lang of LANGUAGES) {
        describe(lang, () => {
            it.each(WORDINGS)('$namespace / $code exists, names only its context, and formats to plain text', ({namespace, code, contexts}) => {
                const key = `importWizard.${namespace}.${code}`;
                const message = sourceText(lang, namespace, code);
                expect(message?.trim().length ?? 0, `${key} in ${lang}.json`).toBeGreaterThan(0);

                const allowed = Object.keys(contexts[0]);
                const unknown = placeholdersOf(message!, lang).filter((name) => !allowed.includes(name));
                expect(unknown, `${key} (${lang}) names values its context does not carry`).toEqual([]);

                for (const context of contexts) {
                    const shown: unknown = getMessageFormatter(message!, lang).format(brimNoticeValues(context) as Record<string, string | number>);
                    expect(typeof shown, `${key} (${lang}) formats to one string (a list value cannot be a placeholder as it is)`).toBe('string');
                    expect(shown, `${key} (${lang}) leaves a brace`).not.toMatch(/[{}]/);
                }
            });
        });
    }
});

// IP: a count in a sentence has a singular. The text for one differs from the text for two beyond the number itself (the verb
// and the noun change), in every language; the digits are blanked before comparing, so no wording is read.
describe.each([
    {label: 'reportSet.warning.covers_no_account_rows', namespace: 'reportSet.warning', code: 'covers_no_account_rows', extra: {start: '2026-01-02', end: '2026-01-30'}},
    {label: 'reportSet.alreadyRepresentedNoAccount', namespace: 'reportSet', code: 'alreadyRepresentedNoAccount', extra: {}},
])('$label: the singular', ({namespace, code, extra}) => {
    it.each(LANGUAGES)('%s: the sentence for one differs from the one for two beyond the number', (lang) => {
        const message = sourceText(lang, namespace, code);
        expect(message?.trim().length ?? 0).toBeGreaterThan(0);
        const shown = (count: number) => String(getMessageFormatter(message!, lang).format(brimNoticeValues({count, ...extra}) as Record<string, string | number>)).replace(/\d+/g, '#');
        expect(shown(1), `${lang}: one`).not.toBe(shown(2));
        expect(shown(2), `${lang}: two and five read alike`).toBe(shown(5));
    });
});
