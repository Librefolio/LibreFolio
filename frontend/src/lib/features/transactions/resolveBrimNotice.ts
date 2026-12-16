/**
 * Localisation of BRIM parser notices.
 *
 * A BRIM plugin runs backend-side and has no access to the user's locale, so
 * `BRIMNotice.message` is always a raw string in the plugin author's language.
 * Every notice however carries a stable `code` plus a `context` dict, which is
 * enough to look up a translated wording — exactly the same trick already used
 * for validation issues (`resolveIssueMessage`).
 *
 * Contract:
 *   - key    `importWizard.brimNotice.<code>`
 *   - values `notice.context` (so `{n}`, `{row_count}`, … interpolate), its figures written by
 *     `brimNoticeValues` (money, prices and quantities, below)
 *   - miss   → fall back to the plugin's own `message`, never to the raw code.
 *   - the comment under an evidence table follows the same contract with
 *     `importWizard.brimEvidence.<code>` (`resolveBrimEvidenceComment`); under a field todo's tables the
 *     code is its reason code (`resolveBrimTodoEvidence`).
 *   - the split suggestions of a todo are worded by `importWizard.brimSuggestion.<code>`
 *     (`resolveBrimSplitSuggestions`).
 *
 * Only notices worth polishing need a key; everything else keeps working.
 */
import type {BrimEvidence, BrimNotice} from '$lib/types';
import {formatMessageFigures, formatMoneyFigureAnyCurrency, type MessageFigures} from '$lib/utils/currency/messageFigures';
import {translateOr} from '$lib/utils/core/translateOr';

type TranslateFn = (key: string, opts?: {values?: Record<string, any>}) => string;

/**
 * The figures of a notice, by the NAME of their param (66 IMP-AMT): a plugin sends them as plain decimals
 * (`"5.000000"`), and the wording used to show them so. Written by the shared `formatMessageFigures`
 * (`utils/currency/messageFigures`), never read from a value's look:
 *   - an amount in the context's `currency` (`amount`, `cash`, `charges`, `nominale`, `delta`, `delta_abs`): money, `personal`;
 *   - a unit price in `currency` (`price`): `public`;
 *   - units of an asset (`quantity`, `added_quantity`): the locale number, never masked (the transactions are
 *     visible under privacy).
 * A plugin that wants a figure formatted names it with one of these params and sends `currency`; its wording names the
 * currency once, through the amount.
 */
const BRIM_FIGURES: MessageFigures = {
    amount: {kind: 'money', currency: 'currency'},
    cash: {kind: 'money', currency: 'currency'},
    charges: {kind: 'money', currency: 'currency'},
    nominale: {kind: 'money', currency: 'currency'},
    delta: {kind: 'money', currency: 'currency'},
    delta_abs: {kind: 'money', currency: 'currency'},
    price: {kind: 'price', currency: 'currency'},
    quantity: {kind: 'quantity'},
    added_quantity: {kind: 'quantity'},
};

/**
 * A money figure of a todo, shown on its own: every digit, with its currency (a crypto ticker too, DF-8h-5b); a code of
 * another shape after the number; masked under privacy; null without a plain decimal or a currency.
 */
export function formatBrimMoney(value: unknown, currency: unknown): string | null {
    return formatMoneyFigureAnyCurrency(value, currency);
}

/**
 * The values a notice's wording is translated with: its `context`, the figures written as above. A new object. The
 * context is read as `unknown`: the generated client types it with an impossible array branch.
 */
export function brimNoticeValues(context: unknown): Record<string, unknown> {
    return formatMessageFigures(context, BRIM_FIGURES);
}

/**
 * `translateOr` for a wording with `{values}`. When a value the wording names is missing from the context (a note stored
 * before the plugin sent it), svelte-i18n does not throw: it hands back the raw template, `{name}` braces included. A
 * text that still holds a `{token}` is not a sentence for the user: the plugin's own text is shown instead.
 */
function translateWithValues(t: TranslateFn, key: string, values: Record<string, unknown>, fallback: string): string {
    const shown = translateOr((k) => t(k, {values}), key, fallback);
    return shown !== fallback && /\{[^{}]*\}/.test(shown) ? fallback : shown;
}

export function resolveBrimNoticeMessage(notice: BrimNotice, t: TranslateFn): string {
    const code = notice.code;
    if (!code) return notice.message;

    const values: Record<string, any> = brimNoticeValues(notice.context);
    // `n` is the conventional count placeholder across the i18n catalogue.
    if (values.n === undefined && typeof values.row_count === 'number') values.n = values.row_count;

    return translateWithValues(t, `importWizard.brimNotice.${code}`, values, notice.message);
}

/**
 * Localisation of the comment under a notice's evidence table, on the notices' contract: the key
 * `importWizard.brimEvidence.<code>` (with `notice.context` as values) replaces the plugin's own
 * comment when it exists. Without a key, or without a comment, the plugin's text is kept as written.
 * Generic over the comment's type: the generated client types an optional string with an impossible
 * array branch, so anything but a non-empty string is handed back untouched.
 */
export function resolveBrimEvidenceComment<C>(notice: BrimNotice, comment: C, t: TranslateFn, commentCode?: string | null): C | string {
    if (typeof comment !== 'string' || !comment) return comment;
    // A table's own `comment_code` (several tables on one note, or variants of one comment) picks the key instead of the note's code;
    // with no key for it the plugin's comment stays, never the note's own wording.
    const code = commentCode || notice.code;
    if (!code) return comment;
    return translateWithValues(t, `importWizard.brimEvidence.${code}`, brimNoticeValues(notice.context), comment);
}

/**
 * The title of an evidence table. A title the plugin built carries a stable `title_code` (IP-10): the key
 * `importWizard.evidenceTitles.<title_code>` words it when it exists, the plugin's own text otherwise. A table with no code
 * keeps its title as written. The generated client may not type the code yet, so it is read beside the typed fields.
 */
export function resolveBrimEvidenceTitle(evidence: {title?: string | null}, t: TranslateFn): string {
    const title = evidence.title ?? '';
    const code = (evidence as {title_code?: unknown}).title_code;
    if (typeof code !== 'string' || !code) return title;
    return translateOr((key) => t(key), `importWizard.evidenceTitles.${code}`, title);
}

/**
 * The columns of an evidence table. The columns of the user's file are never translated: they are the names in his own
 * export. A column the plugin built has a code in `header_codes` (the list is empty, or as long as `headers` with `""` for a
 * column of the file): `importWizard.evidenceColumns.<code>` words it when it exists, its text otherwise. A list of another
 * length is not trusted: every column stays as written.
 */
export function resolveBrimEvidenceHeaders(evidence: {headers?: string[] | null}, t: TranslateFn): string[] {
    const headers = evidence.headers ?? [];
    const codes = (evidence as {header_codes?: unknown}).header_codes;
    if (!Array.isArray(codes) || codes.length !== headers.length) return [...headers];
    return headers.map((header, index) => {
        const code = codes[index];
        return typeof code === 'string' && code ? translateOr((key) => t(key), `importWizard.evidenceColumns.${code}`, header) : header;
    });
}

/** What the wording of a BRIM field todo depends on: `ImportTodo` fits, and so does the raw schema once mapped. */
export interface BrimTodoText {
    reasonCode: string;
    message: string;
    context?: Record<string, unknown> | null;
}

/**
 * Localisation of BRIM field todos, on the notices' contract: a todo carries a stable
 * `reason_code`, so `importWizard.brimNotice.<reasonCode>` (with `context` as values)
 * replaces the plugin's wording in the UI language when that key exists. Without a key
 * the plugin's own message is shown as written — the language of the parsed file —
 * never the raw code. Every surface that lists todos goes through here.
 */
export function resolveBrimTodoMessage(todo: BrimTodoText, t: TranslateFn): string {
    if (!todo.reasonCode) return todo.message;
    return translateWithValues(t, `importWizard.brimNotice.${todo.reasonCode}`, brimNoticeValues(todo.context), todo.message);
}

/**
 * The evidence tables of a field todo, each comment worded by the todo's reason code: the key
 * `importWizard.brimEvidence.<reasonCode>` (with `context` as values) replaces the plugin's comment when it exists; a table with its own `comment_code` takes that code instead.
 * Without a key, without a reason code, or for a table without a comment, the table is handed back as written. Nothing
 * else in a table changes and the input is never written to.
 */
export function resolveBrimTodoEvidence(todo: {reasonCode: string; context?: unknown; evidence?: BrimEvidence[] | null}, t: TranslateFn): BrimEvidence[] {
    const tables = todo.evidence ?? [];
    if (!todo.reasonCode) return [...tables];
    const values = brimNoticeValues(todo.context);
    return tables.map((table) => {
        const comment: unknown = table.comment;
        if (typeof comment !== 'string' || !comment) return table;
        const own = (table as {comment_code?: unknown}).comment_code;
        const key = `importWizard.brimEvidence.${typeof own === 'string' && own ? own : todo.reasonCode}`;
        return {...table, comment: translateWithValues(t, key, values, comment)};
    });
}

/**
 * The split suggestions of a todo (`context.split_suggestions`, sentences), each worded by the code at the same index of
 * `context.split_suggestion_codes`: `importWizard.brimSuggestion.<code>` when the code and the key exist, else the
 * plugin's sentence. Codes of another length than the sentences, or none, leave every sentence as written. Non-string
 * and empty sentences are dropped, the pairing being by the original index.
 */
export function resolveBrimSplitSuggestions(context: unknown, t: TranslateFn): string[] {
    const ctx = typeof context === 'object' && context !== null ? (context as Record<string, unknown>) : {};
    const sentences = ctx.split_suggestions;
    if (!Array.isArray(sentences)) return [];
    const codes = Array.isArray(ctx.split_suggestion_codes) && ctx.split_suggestion_codes.length === sentences.length ? ctx.split_suggestion_codes : null;
    const shown: string[] = [];
    sentences.forEach((sentence, index) => {
        if (typeof sentence !== 'string' || sentence === '') return;
        const code = codes?.[index];
        shown.push(typeof code === 'string' && code ? translateOr(t, `importWizard.brimSuggestion.${code}`, sentence) : sentence);
    });
    return shown;
}
