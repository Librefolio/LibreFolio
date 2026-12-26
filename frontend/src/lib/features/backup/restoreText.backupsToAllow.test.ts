/**
 * restoreText — the texts of the kept backups a restore may delete (lot L10).
 *
 *   - `backups_not_removable`, the refusal of a confirmation, has its own message in the four catalogues, not the fallback;
 *   - `restoreReasonKey('allowed_backups_not_enough', bytes)` is the sentence with the missing amount, the only one naming
 *     `{missing}`; with a number of backups removed, the one that says how many; without either, the sentence without; no
 *     number changes another reason;
 *     When some could not be deleted, the one that says how many of those;
 *   - `restoreSpaceKey`: what a restore that waits for room needs, on its card and after a restart, where no list is shown;
 *     only the sentences that ask for room name `{missing}`;
 *   - the texts of the confirmation's box are in the four catalogues, `total` with `{count}` and `{size}`.
 *
 * Never a wording. Node environment: nothing renders.
 */
import {describe, expect, it} from 'vitest';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';
import {REASON_KEYS, restoreErrorKey, restoreFailureKey, restoreReasonKey, restoreSpaceKey} from './restoreText';

const CATALOGUES: [string, unknown][] = [
    ['en', en],
    ['it', itCatalogue],
    ['fr', fr],
    ['es', es],
];
const REASON = 'allowed_backups_not_enough';
const WITH_AMOUNT = 'backup.restore.reason.allowed_backups_not_enough_missing';
const WITH_REMOVED = 'backup.restore.reason.allowed_backups_not_enough_removed';
const WITH_STUCK = 'backup.restore.reason.allowed_backups_not_enough_stuck';

function message(catalogue: unknown, key: string): string {
    const found = key.split('.').reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], catalogue);
    return typeof found === 'string' ? found : '';
}

describe('L10 — the keys', () => {
    it('the refusal of a yes has its own message', () => {
        expect(restoreErrorKey('backups_not_removable')).toBe('backup.restore.errors.backups_not_removable');
    });

    it('the same refusal at a restart says LibreFolio did not restart, never that nothing was confirmed', () => {
        expect(restoreFailureKey('backups_not_removable', null, 'restart')).toBe('backup.restore.errors.backups_not_removable_restart');
        expect(restoreFailureKey('backups_not_removable', null, 'confirm')).toBe('backup.restore.errors.backups_not_removable');
        expect(restoreFailureKey('restore_restart_failed', null, 'restart')).toBe(restoreErrorKey('restore_restart_failed'));
    });

    it.each([
        [null, 'waiting.no_space', 'waiting.no_space'],
        [{remedy: 'allow_removing_backups', allowed: false, backup_ids: ['a']}, 'space.askYes', 'space.goBack'],
        [{remedy: 'free_space', allowed: false, backup_ids: []}, 'space.free', 'space.free'],
        [{remedy: 'free_space', allowed: true, backup_ids: ['a']}, 'space.allowedShort', 'space.allowedShort'],
        [{remedy: 'restart', allowed: false, backup_ids: []}, 'space.now', 'space.now'],
        [{remedy: 'restart', allowed: true, backup_ids: ['a']}, 'space.allowed', 'space.now'],
        [{remedy: 'restart', allowed: true, backup_ids: []}, 'space.now', 'space.now'],
    ] as const)('what a waiting restore needs, %j', (space, onTheCard, afterARestart) => {
        const given = space === null ? null : {missing_bytes: 5, ...space, backup_ids: [...space.backup_ids]};
        expect(restoreSpaceKey(given, 'card')).toBe(`backup.restore.${onTheCard}`);
        expect(restoreSpaceKey(given, 'overlay')).toBe(`backup.restore.${afterARestart}`);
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

    it('some could not be deleted: the sentence that says so, whatever else is known', () => {
        expect(restoreReasonKey(REASON, 5, undefined, 1)).toBe(WITH_STUCK);
        expect(restoreReasonKey(REASON, undefined, 2, 1)).toBe(WITH_STUCK);
        expect(restoreReasonKey(REASON, 5, undefined, 0)).toBe(WITH_AMOUNT);
        expect(restoreReasonKey('swap_failed', 5, 2, 1)).toBe(REASON_KEYS.swap_failed);
    });
});

describe.each(CATALOGUES)('L10 — the messages, %s', (_language, catalogue) => {
    it('the amount is named by its sentence only', () => {
        expect(message(catalogue, WITH_AMOUNT)).toContain('{missing}');
        expect(message(catalogue, WITH_REMOVED)).toMatch(/\{removed, plural, /);
        expect(message(catalogue, WITH_STUCK)).toMatch(/\{stuck, plural, /);
        expect(message(catalogue, REASON_KEYS[REASON])).not.toMatch(/\{|^$/);
    });

    it('the sentences of a restore that waits for room', () => {
        for (const key of ['askYes', 'free', 'allowedShort']) expect(message(catalogue, `backup.restore.space.${key}`), key).toContain('{missing}');
        for (const key of ['space.now', 'space.allowed', 'space.goBack', 'restart.stillWaitingTitle', 'errors.backups_not_removable_restart']) expect(message(catalogue, `backup.restore.${key}`), key).toMatch(/^[^{}]+$/);
    });

    it("the box's texts and the refusal", () => {
        for (const key of ['confirm.allow.notice', 'confirm.allow.check', 'confirm.allow.optional', 'errors.backups_not_removable']) expect(message(catalogue, `backup.restore.${key}`), key).toMatch(/^[^{}]+$/);
        expect(message(catalogue, 'backup.restore.confirm.allow.total')).toMatch(/\{count, plural, .*\{size\}/);
    });
});
