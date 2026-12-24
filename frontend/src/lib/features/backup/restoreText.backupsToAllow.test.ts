/**
 * restoreText — the texts of the kept backups a restore may delete (lot L10).
 *
 *   - `backups_not_removable`, the refusal of a confirmation, has its own message in the four catalogues, not the fallback;
 *   - `restoreReasonKey('allowed_backups_not_enough', bytes)` is the sentence with the missing amount, the only one naming
 *     `{missing}`; with a number of backups removed, the one that says how many; without either, the sentence without; no
 *     number changes another reason;
 *   - the four texts of the confirmation's box are in the four catalogues, `total` with `{count}` and `{size}`.
 *
 * Never a wording. Node environment: nothing renders.
 */
import {describe, expect, it} from 'vitest';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';
import {REASON_KEYS, restoreErrorKey, restoreReasonKey} from './restoreText';

const CATALOGUES: [string, unknown][] = [
    ['en', en],
    ['it', itCatalogue],
    ['fr', fr],
    ['es', es],
];
const REASON = 'allowed_backups_not_enough';
const WITH_AMOUNT = 'backup.restore.reason.allowed_backups_not_enough_missing';
const WITH_REMOVED = 'backup.restore.reason.allowed_backups_not_enough_removed';

function message(catalogue: unknown, key: string): string {
    const found = key.split('.').reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], catalogue);
    return typeof found === 'string' ? found : '';
}

describe('L10 — the keys', () => {
    it('the refusal of a yes has its own message', () => {
        expect(restoreErrorKey('backups_not_removable')).toBe('backup.restore.errors.backups_not_removable');
    });

    it.each([undefined, null])('without an amount (%s): the sentence without', (amount) => {
        expect(restoreReasonKey(REASON, amount)).toBe(REASON_KEYS[REASON]);
    });

    it('with an amount: the sentence with it, for this reason only', () => {
        expect(restoreReasonKey(REASON, 5)).toBe(WITH_AMOUNT);
        expect(restoreReasonKey('swap_failed', 5)).toBe(REASON_KEYS.swap_failed);
    });

    it('some backups went: the sentence that says how many, never the one that says none did', () => {
        expect(restoreReasonKey(REASON, undefined, 2)).toBe(WITH_REMOVED);
        expect(restoreReasonKey(REASON, 5, 2)).toBe(WITH_REMOVED);
        expect(restoreReasonKey(REASON, 5, 0)).toBe(WITH_AMOUNT);
        expect(restoreReasonKey('swap_failed', undefined, 2)).toBe(REASON_KEYS.swap_failed);
    });
});

describe.each(CATALOGUES)('L10 — the messages, %s', (_language, catalogue) => {
    it('the amount is named by its sentence only', () => {
        expect(message(catalogue, WITH_AMOUNT)).toContain('{missing}');
        expect(message(catalogue, WITH_REMOVED)).toMatch(/\{removed, plural, /);
        expect(message(catalogue, REASON_KEYS[REASON])).not.toMatch(/\{|^$/);
    });

    it("the box's texts and the refusal", () => {
        for (const key of ['confirm.allow.notice', 'confirm.allow.check', 'errors.backups_not_removable']) expect(message(catalogue, `backup.restore.${key}`), key).toMatch(/^[^{}]+$/);
        expect(message(catalogue, 'backup.restore.confirm.allow.total')).toMatch(/\{count, plural, .*\{size\}/);
    });
});
