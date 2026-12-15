/**
 * The comment of an evidence table picked by its own code (IP-10, L10c).
 *
 * A comment is worded by the code of the note or the todo that owns it: `importWizard.brimEvidence.<code>`. That is not
 * enough when one note has several tables with different comments, or one comment has variants (the bundled-amount todo of
 * Crédit Agricole: a sale, a purchase with a difference, a purchase at par, and the coupon). Such a table carries a
 * `comment_code`, which then picks the key: `importWizard.brimEvidence.<comment_code>`, with the context of the note.
 *
 * Contract pinned here (the fake `$t` interpolates `{token}`s, an unknown key echoes itself, so no wording is read):
 *   - a table with a `comment_code` and a key for it: that key's text, with the owner's context as values;
 *   - a table with a `comment_code` and no key for it: the plugin's comment as written, never the key of the owner's code;
 *   - a table with no `comment_code`: the key of the owner's code, as before.
 * The generated client may not type `comment_code` yet, so the tests write it beside the typed fields.
 */
import {describe, expect, it} from 'vitest';
import type {BrimNotice} from '$lib/types';
import {resolveBrimEvidenceComment, resolveBrimTodoEvidence, resolveBrimTodoMessage} from './resolveBrimNotice';

const KEYS: Record<string, string> = {
    'importWizard.brimNotice.owner_code': 'notice {isin}',
    'importWizard.brimEvidence.owner_code': 'owner {isin}',
    'importWizard.brimEvidence.variant_a': 'variant A {isin}',
};

function t(key: string, opts?: {values?: Record<string, unknown>}): string {
    const template = KEYS[key];
    if (template === undefined) return key;
    return template.replace(/\{(\w+)\}/g, (_m, name) => String(opts?.values?.[name] ?? `{${name}}`));
}

const notice = {severity: 'warning', code: 'owner_code', message: 'plugin text', evidence: [], context: {isin: 'IT0000000000'}} as unknown as BrimNotice;

describe('resolveBrimEvidenceComment — the table’s own comment code', () => {
    it('a comment_code with a key: that key, worded with the notice’s context', () => {
        expect(resolveBrimEvidenceComment(notice, 'raw', t, 'variant_a')).toBe('variant A IT0000000000');
    });

    it('a comment_code with no key: the plugin’s comment as written, not the owner’s key', () => {
        expect(resolveBrimEvidenceComment(notice, 'raw', t, 'no_such_variant')).toBe('raw');
    });

    it('no comment_code: the key of the notice’s own code, as before', () => {
        expect(resolveBrimEvidenceComment(notice, 'raw', t)).toBe('owner IT0000000000');
        expect(resolveBrimEvidenceComment(notice, 'raw', t, null)).toBe('owner IT0000000000');
    });
});

describe('resolveBrimTodoEvidence — one comment per table', () => {
    const todo = {
        reasonCode: 'owner_code',
        context: {isin: 'IT0000000000'},
        evidence: [
            {title: 'a', headers: [], rows: [], comment: 'raw A', comment_code: 'variant_a'},
            {title: 'b', headers: [], rows: [], comment: 'raw B'},
            {title: 'c', headers: [], rows: [], comment: 'raw C', comment_code: 'no_such_variant'},
        ],
    } as unknown as Parameters<typeof resolveBrimTodoEvidence>[0];

    it('each table takes its own code: its variant, the owner’s key, or its raw text', () => {
        expect(resolveBrimTodoEvidence(todo, t).map((table) => table.comment)).toEqual(['variant A IT0000000000', 'owner IT0000000000', 'raw C']);
    });
});

describe('a value the wording names is missing from the context (a note stored before the plugin sent it)', () => {
    const old = {severity: 'warning', code: 'owner_code', message: 'plugin text', evidence: [], context: {}} as unknown as BrimNotice;

    it('the evidence comment falls back to the plugin’s text, not the raw template', () => {
        expect(resolveBrimEvidenceComment(old, 'raw', t, 'variant_a')).toBe('raw');
    });

    it('a todo message and its tables do the same', () => {
        expect(resolveBrimTodoMessage({reasonCode: 'owner_code', context: {}, message: 'plugin text'}, t)).toBe('plugin text');
        const todo = {reasonCode: 'owner_code', context: {}, evidence: [{title: 'a', headers: [], rows: [], comment: 'raw A'}]} as unknown as Parameters<typeof resolveBrimTodoEvidence>[0];
        expect(resolveBrimTodoEvidence(todo, t)[0].comment).toBe('raw A');
    });
});
