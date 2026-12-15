import {describe, it, expect} from 'vitest';
import type {BrimEvidence, BrimNotice} from '$lib/types';
import * as resolveBrimNotice from './resolveBrimNotice';
import {resolveBrimEvidenceComment, resolveBrimNoticeMessage} from './resolveBrimNotice';

/** Fake `$t`: known keys interpolate {tokens} from values; unknown keys echo the key. */
function makeT(known: Record<string, string> = {}) {
    return (key: string, opts?: {values?: Record<string, any>}): string => {
        const tpl = known[key];
        if (tpl === undefined) return key;
        const values = opts?.values ?? {};
        return tpl.replace(/\{(\w+)\}/g, (_m, k) => (values[k] !== undefined ? String(values[k]) : `{${k}}`));
    };
}

const notice = (partial: Partial<BrimNotice>): BrimNotice => ({code: null, message: '', context: null, ...partial}) as unknown as BrimNotice;

describe('resolveBrimNoticeMessage', () => {
    it('returns the plugin message verbatim when the notice has no code', () => {
        const t = makeT({'importWizard.brimNotice.X': 'never used'});
        expect(resolveBrimNoticeMessage(notice({message: 'raw plugin text'}), t)).toBe('raw plugin text');
    });

    it('translates a known code and interpolates its context', () => {
        const t = makeT({'importWizard.brimNotice.SKIPPED': 'Skipped {n} rows'});
        const msg = resolveBrimNoticeMessage(notice({code: 'SKIPPED', message: 'fallback', context: {n: 3}}), t);
        expect(msg).toBe('Skipped 3 rows');
    });

    it('aliases row_count into the conventional {n} placeholder', () => {
        const t = makeT({'importWizard.brimNotice.SKIPPED': 'Skipped {n} rows'});
        const msg = resolveBrimNoticeMessage(notice({code: 'SKIPPED', message: 'fallback', context: {row_count: 7}}), t);
        expect(msg).toBe('Skipped 7 rows');
    });

    it('does not override an explicit {n} with row_count', () => {
        const t = makeT({'importWizard.brimNotice.SKIPPED': '{n}'});
        const msg = resolveBrimNoticeMessage(notice({code: 'SKIPPED', message: 'fallback', context: {n: 1, row_count: 99}}), t);
        expect(msg).toBe('1');
    });

    it('does not show a template with an unresolved value: a non-numeric row_count falls back to the plugin message', () => {
        const t = makeT({'importWizard.brimNotice.SKIPPED': 'n={n}'});
        const msg = resolveBrimNoticeMessage(notice({code: 'SKIPPED', message: 'fallback', context: {row_count: 'many'}}), t);
        // row_count is not a number → {n} stays unresolved: never shown as a raw template, the plugin's own sentence is (IP-10, L10c)
        expect(msg).toBe('fallback');
    });

    it('falls back to the plugin message when the code has no translation key', () => {
        const t = makeT();
        expect(resolveBrimNoticeMessage(notice({code: 'UNKNOWN_CODE', message: 'plugin default'}), t)).toBe('plugin default');
    });

    it('tolerates a null context bag', () => {
        const t = makeT({'importWizard.brimNotice.OK': 'all good'});
        expect(resolveBrimNoticeMessage(notice({code: 'OK', message: 'fallback', context: null}), t)).toBe('all good');
    });
});

/**
 * ─── resolveBrimTodoMessage: the wording of a BRIM field todo ───────────────────────────────────
 *
 * A field todo (`BRIMFieldTodo`, an `ImportTodo` once in the editor) carries the same pair as a
 * notice: a stable `reason_code` and the plugin's own `message`, written in the language of the
 * parsed file, plus a `context` of i18n params. Decision A of the i18n audit (S18-S19, 08/10/2026):
 * one rule for the todos, with the notices' contract —
 *   - key    `importWizard.brimNotice.<reasonCode>`
 *   - values `todo.context`
 *   - miss, or an empty code → the plugin's own `message`, never the raw key.
 * The bulk editor's three surfaces and ParseDetailModal read it. Written red first, against a module
 * that does not export it yet.
 */

/** The todo fields the rule reads, as decision A names them: declared here, so the cases compile before the export exists. */
type BrimTodoLike = {reasonCode: string; message: string; context?: Record<string, unknown> | null};
type TranslateFn = ReturnType<typeof makeT>;

/**
 * `resolveBrimTodoMessage`, called through the module. Until the export exists every case below fails
 * here, on the assertion that names what is missing, rather than on a `TypeError` thrown before any
 * assertion ran — and the notice cases above keep running.
 */
function resolveBrimTodoMessage(todo: BrimTodoLike, t: TranslateFn): string {
    const rule = (resolveBrimNotice as unknown as Record<string, unknown>).resolveBrimTodoMessage;
    expect(typeof rule, 'resolveBrimNotice exports no resolveBrimTodoMessage(): a field todo has no rule from its reason code to a wording').toBe('function');
    return (rule as (todo: BrimTodoLike, t: TranslateFn) => string)(todo, t);
}

/** `makeT`, also recording every lookup: the key, and the values it came with. */
function recordingT(known: Record<string, string> = {}) {
    const asked: Array<{key: string; values?: Record<string, any>}> = [];
    const translate = makeT(known);
    const t: TranslateFn = (key, opts) => {
        asked.push({key, values: opts?.values});
        return translate(key, opts);
    };
    return {t, asked};
}

describe('resolveBrimTodoMessage — the wording of a BRIM field todo', () => {
    it('translates a reason code that has a key, interpolating its context', () => {
        const t = makeT({'importWizard.brimNotice.probe_worded': 'Enter the cost of {ticker} on row {row}'});
        const todo = {reasonCode: 'probe_worded', message: 'Messaggio del plugin, nella lingua del file', context: {ticker: 'ACME', row: 7}};
        expect(resolveBrimTodoMessage(todo, t)).toBe('Enter the cost of ACME on row 7');
    });

    it('translates a key without placeholders for a todo with no context, absent or null — corporate_action as the generic CSV emits it', () => {
        const t = makeT({'importWizard.brimNotice.corporate_action': 'Catalogue wording, in the UI language'});
        const plugin = 'Missing inherited per-unit cost basis (WAC). Enter the cost per single unit (not the total) to import.';
        expect(resolveBrimTodoMessage({reasonCode: 'corporate_action', message: plugin}, t)).toBe('Catalogue wording, in the UI language');
        expect(resolveBrimTodoMessage({reasonCode: 'corporate_action', message: plugin, context: null}, t)).toBe('Catalogue wording, in the UI language');
    });

    it("keeps the plugin's message, in the language of the file, when the code has no key — never the raw key", () => {
        const t = makeT({'importWizard.brimNotice.another_code': 'never used'});
        const todo = {reasonCode: 'degiro_probe_unworded', message: 'Bericht van de plugin, in de taal van het bestand', context: {n: 2}};
        expect(resolveBrimTodoMessage(todo, t), "the plugin's message, never importWizard.brimNotice.degiro_probe_unworded").toBe('Bericht van de plugin, in de taal van het bestand');
    });

    it("keeps the plugin's message for an empty reason code, never the entry of the bare namespace", () => {
        const t = makeT({'importWizard.brimNotice.': 'never used'});
        expect(resolveBrimTodoMessage({reasonCode: '', message: 'raw plugin text'}, t)).toBe('raw plugin text');
    });

    it('looks the code up at importWizard.brimNotice.<reasonCode>, with the context as its values', () => {
        const context = {old_ticker: 'CCIV', new_ticker: 'LCID'};
        // The gap-fix todos are worded at another key (importWizard.reportSet.gapFix.todo.<code>) before they reach the editor.
        const {t, asked} = recordingT({'importWizard.reportSet.gapFix.todo.probe_namespace': 'the gap-fix namespace', 'importWizard.brimNotice.probe_namespace': 'the notices namespace'});
        expect(resolveBrimTodoMessage({reasonCode: 'probe_namespace', message: 'plugin wording', context}, t)).toBe('the notices namespace');
        const lookup = asked.find((call) => call.key === 'importWizard.brimNotice.probe_namespace');
        expect(lookup, `the keys looked up: ${JSON.stringify(asked.map((call) => call.key))}`).toBeDefined();
        expect(lookup?.values, 'the context reaches the lookup as its values').toEqual(expect.objectContaining(context));
    });
});

/**
 * ─── resolveBrimEvidenceComment: the comment under a notice's evidence table ────────────────────
 *
 * The plugin writes the comment under its evidence table in English, like the notice's message.
 * The notices' contract, for the comment:
 *   - key    `importWizard.brimEvidence.<notice.code>` — the notice's own key is the message's, not the comment's
 *   - values `notice.context`
 *   - miss, no code, or no comment to replace → the plugin's comment exactly as given: never the raw
 *     key, and never a comment the plugin did not write.
 * Generic over the comment's type (the generated client types it with an impossible array branch):
 * anything but a non-empty string comes back as the very same value. BrimNoticeList hands the result
 * to BrimEvidenceTable; the twelve `scalable_*` keys are checked in all four catalogues by
 * test_brim_scalable.py.
 */
describe('resolveBrimEvidenceComment — the comment under a notice’s evidence table', () => {
    const PLUGIN_COMMENT = 'lf_is_cancellation is true on these rows.';
    const KEY = 'importWizard.brimEvidence.scalable_reversal';

    it('is the catalogue comment at importWizard.brimEvidence.<code>, the notice’s context as its values', () => {
        const {t, asked} = recordingT({[KEY]: '{count} rows reverse a booked transaction.'});
        const reversal = notice({code: 'scalable_reversal', message: 'plugin message', context: {count: 2}});
        expect(resolveBrimEvidenceComment(reversal, PLUGIN_COMMENT, t)).toBe('2 rows reverse a booked transaction.');
        expect(asked, 'one lookup, at the evidence key of the notice’s code, with its context').toEqual([{key: KEY, values: {count: 2}}]);
    });

    it('is the catalogue comment for a notice without a context, looked up with no values', () => {
        const {t, asked} = recordingT({[KEY]: 'These rows are reversals.'});
        expect(resolveBrimEvidenceComment(notice({code: 'scalable_reversal', context: null}), PLUGIN_COMMENT, t)).toBe('These rows are reversals.');
        expect(asked).toEqual([{key: KEY, values: {}}]);
    });

    it('leaves the notice’s context as the plugin wrote it', () => {
        const context = Object.freeze({count: 3});
        const reversal = notice({code: 'scalable_reversal', context});
        expect(resolveBrimEvidenceComment(reversal, PLUGIN_COMMENT, makeT({[KEY]: '{count} reversals'}))).toBe('3 reversals');
        expect(reversal.context).toEqual({count: 3});
    });

    it('keeps the plugin’s comment when the code has no evidence key — never the raw key', () => {
        const reversal = notice({code: 'scalable_reversal', message: 'plugin message', context: {count: 2}});
        expect(resolveBrimEvidenceComment(reversal, PLUGIN_COMMENT, makeT())).toBe(PLUGIN_COMMENT);
    });

    it('keeps the plugin’s comment when only the notice’s own key exists: that one words the message', () => {
        const reversal = notice({code: 'scalable_reversal', context: {count: 2}});
        expect(resolveBrimEvidenceComment(reversal, PLUGIN_COMMENT, makeT({'importWizard.brimNotice.scalable_reversal': 'the message, not the comment'}))).toBe(PLUGIN_COMMENT);
    });

    it.each([
        ['null', null],
        ['empty', ''],
        ['left out', undefined],
    ])('keeps the plugin’s comment, looking nothing up, when the notice’s code is %s', (_label, code) => {
        const {t, asked} = recordingT({'importWizard.brimEvidence.': 'never shown', 'importWizard.brimEvidence.null': 'never shown', 'importWizard.brimEvidence.undefined': 'never shown'});
        // The schema defaults the code to 'generic': a null or missing one reaches the UI only past it, hence the cast.
        expect(resolveBrimEvidenceComment(notice({code: code as unknown as string}), PLUGIN_COMMENT, t)).toBe(PLUGIN_COMMENT);
        expect(asked).toEqual([]);
    });

    it.each([
        ['null', null],
        ['empty', ''],
        ['left out', undefined],
    ])('hands a %s comment back as it is, looking nothing up — the key never invents a comment', (_label, comment) => {
        const {t, asked} = recordingT({[KEY]: 'never shown'});
        expect(resolveBrimEvidenceComment(notice({code: 'scalable_reversal', context: {count: 2}}), comment, t)).toBe(comment);
        expect(asked).toEqual([]);
    });

    it('hands a comment that is not a string back untouched — the very same value — looking nothing up', () => {
        const {t, asked} = recordingT({[KEY]: 'never shown'});
        const lines = ['first line', 'second line'];
        expect(resolveBrimEvidenceComment(notice({code: 'scalable_reversal', context: {count: 2}}), lines, t)).toBe(lines);
        expect(lines, 'and unchanged').toEqual(['first line', 'second line']);
        expect(asked).toEqual([]);
    });
});

/**
 * ─── resolveBrimTodoEvidence: the comments under a field todo's evidence tables ──────────────────
 *
 * A todo's evidence follows the notices' evidence contract, keyed by its reason code:
 *   - key    `importWizard.brimEvidence.<reasonCode>`, values `todo.context`
 *   - miss, empty code → the plugin's comment; a table without a comment stays without
 *   - nothing else in a table changes, and the input is never written to
 *   - no evidence → `[]`.
 */
type TodoEvidenceLike = {reasonCode: string; context?: unknown; evidence?: BrimEvidence[] | null};

function resolveBrimTodoEvidence(todo: TodoEvidenceLike, t: TranslateFn): BrimEvidence[] {
    const rule = (resolveBrimNotice as unknown as Record<string, unknown>).resolveBrimTodoEvidence;
    expect(typeof rule, 'resolveBrimNotice exports no resolveBrimTodoEvidence(): a todo’s evidence comments have no rule').toBe('function');
    return (rule as (todo: TodoEvidenceLike, t: TranslateFn) => BrimEvidence[])(todo, t);
}

function deepFreeze<T>(value: T): T {
    if (value !== null && typeof value === 'object') {
        for (const child of Object.values(value)) deepFreeze(child);
        Object.freeze(value);
    }
    return value;
}

const evidenceTable = (comment?: unknown, title = 'Probe table'): BrimEvidence => ({title, headers: ['A', 'B'], rows: [['a1', 'b1']], row_numbers: [4], ...(comment === undefined ? {} : {comment})}) as unknown as BrimEvidence;

describe('resolveBrimTodoEvidence — the comments of a field todo’s evidence', () => {
    const KEY = 'importWizard.brimEvidence.probe_reason';

    it.each([
        ['left out', undefined],
        ['null', null],
        ['empty', [] as BrimEvidence[]],
    ])('is [] when the evidence is %s', (_label, evidence) => {
        expect(resolveBrimTodoEvidence({reasonCode: 'probe_reason', evidence}, makeT({[KEY]: 'never shown'}))).toEqual([]);
    });

    it('replaces each comment with importWizard.brimEvidence.<reasonCode>, the context as its values', () => {
        const {t, asked} = recordingT({[KEY]: 'Catalogue comment for row {row}', 'importWizard.brimNotice.probe_reason': 'the message, not the comment'});
        const result = resolveBrimTodoEvidence({reasonCode: 'probe_reason', context: {row: 4}, evidence: [evidenceTable('plugin one', 'T1'), evidenceTable('plugin two', 'T2')]}, t);

        expect(result.map((table) => table.comment)).toEqual(['Catalogue comment for row 4', 'Catalogue comment for row 4']);
        const lookups = asked.filter((call) => call.key === KEY);
        expect(lookups.length, `the keys looked up: ${JSON.stringify(asked.map((call) => call.key))}`).toBeGreaterThan(0);
        for (const lookup of lookups) expect(lookup.values).toEqual(expect.objectContaining({row: 4}));
    });

    it('changes nothing else in a table, keeps their order, and leaves the input as it was', () => {
        const todo = deepFreeze({reasonCode: 'probe_reason', context: {row: 4}, evidence: [evidenceTable('plugin one', 'T1'), evidenceTable('plugin two', 'T2')]});
        const before = structuredClone(todo);

        const result = resolveBrimTodoEvidence(todo, makeT({[KEY]: 'Catalogue comment'}));

        expect(result).toEqual([
            {...before.evidence[0], comment: 'Catalogue comment'},
            {...before.evidence[1], comment: 'Catalogue comment'},
        ]);
        expect(todo, 'the input is not mutated').toEqual(before);
    });

    it('keeps the plugin’s comment when the reason code has no evidence key — never the raw key', () => {
        const todo = {reasonCode: 'probe_reason', context: {row: 4}, evidence: [evidenceTable('plugin comment')]};
        expect(resolveBrimTodoEvidence(todo, makeT({'importWizard.brimNotice.probe_reason': 'the message, not the comment'}))).toEqual([evidenceTable('plugin comment')]);
    });

    it('keeps the plugin’s comment for an empty reason code, never the entry of the bare namespace', () => {
        const todo = {reasonCode: '', evidence: [evidenceTable('plugin comment')]};
        expect(resolveBrimTodoEvidence(todo, makeT({'importWizard.brimEvidence.': 'never shown'}))).toEqual([evidenceTable('plugin comment')]);
    });

    it.each([
        ['left out', undefined],
        ['null', null],
        ['empty', ''],
    ])('a table whose comment is %s stays without one: the key never invents a comment', (_label, comment) => {
        const table = evidenceTable(comment);
        const result = resolveBrimTodoEvidence({reasonCode: 'probe_reason', evidence: [table]}, makeT({[KEY]: 'never shown'}));

        expect(result).toEqual([table]);
        expect(result[0].comment || undefined).toBeUndefined();
    });
});

/**
 * ─── resolveBrimSplitSuggestions: the sentences under a todo, worded by code ─────────────────────
 *
 * `context.split_suggestions` (sentences) and `context.split_suggestion_codes` (codes, same order):
 *   - a sentence gives way to `importWizard.brimSuggestion.<code>` when the code and the key exist
 *   - different lengths, or no codes → the sentences as they are
 *   - non-strings and empty sentences are dropped, the pairing being by the ORIGINAL index
 *   - no `split_suggestions` array → [].
 */
function resolveBrimSplitSuggestions(context: unknown, t: TranslateFn): string[] {
    const rule = (resolveBrimNotice as unknown as Record<string, unknown>).resolveBrimSplitSuggestions;
    expect(typeof rule, 'resolveBrimNotice exports no resolveBrimSplitSuggestions(): a suggestion has no rule from its code to a wording').toBe('function');
    return (rule as (context: unknown, t: TranslateFn) => string[])(context, t);
}

describe('resolveBrimSplitSuggestions — the sentences under a todo', () => {
    const WORDED = {
        'importWizard.brimSuggestion.probe_a': 'Catalogue A',
        'importWizard.brimSuggestion.probe_b': 'Catalogue B',
        'importWizard.brimSuggestion.': 'never shown',
    };

    it.each([
        ['a null context', null],
        ['no context', undefined],
        ['a string context', 'probe'],
        ['an empty context', {}],
        ['split_suggestions that is not an array', {split_suggestions: 'One sentence.', split_suggestion_codes: ['probe_a']}],
    ])('is [] for %s', (_label, context) => {
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual([]);
    });

    it('words each sentence by the code at the same index', () => {
        const context = {split_suggestions: ['Plugin one.', 'Plugin two.'], split_suggestion_codes: ['probe_b', 'probe_a']};
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual(['Catalogue B', 'Catalogue A']);
    });

    it('keeps the sentence whose code has no key — never the raw key', () => {
        const context = {split_suggestions: ['Plugin one.', 'Plugin two.'], split_suggestion_codes: ['probe_unworded', 'probe_a']};
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual(['Plugin one.', 'Catalogue A']);
    });

    it.each([
        ['null', null],
        ['empty', ''],
        ['a number', 7],
    ])('keeps the sentence whose code is %s', (_label, code) => {
        const context = {split_suggestions: ['Plugin one.', 'Plugin two.'], split_suggestion_codes: [code, 'probe_a']};
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual(['Plugin one.', 'Catalogue A']);
    });

    it.each([
        ['left out', undefined],
        ['null', null],
        ['not an array', 'probe_a'],
        ['empty', []],
        ['shorter than the sentences', ['probe_a']],
        ['longer than the sentences', ['probe_a', 'probe_b', 'probe_a']],
    ])('shows the sentences as they are when the codes are %s', (_label, codes) => {
        const context = {split_suggestions: ['Plugin one.', 'Plugin two.'], split_suggestion_codes: codes};
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual(['Plugin one.', 'Plugin two.']);
    });

    it('drops non-strings and empty sentences, each kept sentence still paired with the code of its original index', () => {
        const context = {split_suggestions: ['', 'Plugin one.', 5, null, 'Plugin two.'], split_suggestion_codes: ['probe_unworded', 'probe_a', 'probe_unworded', 'probe_unworded', 'probe_b']};
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual(['Catalogue A', 'Catalogue B']);
    });

    it('compares the lengths of the arrays as received, not after dropping', () => {
        const context = {split_suggestions: ['', 'Plugin one.'], split_suggestion_codes: ['probe_a']};
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual(['Plugin one.']);
    });

    it('leaves the context as the plugin wrote it', () => {
        const context = deepFreeze({split_suggestions: ['', 'Plugin one.'], split_suggestion_codes: ['probe_b', 'probe_a']});
        expect(resolveBrimSplitSuggestions(context, makeT(WORDED))).toEqual(['Catalogue A']);
        expect(context).toEqual({split_suggestions: ['', 'Plugin one.'], split_suggestion_codes: ['probe_b', 'probe_a']});
    });
});
