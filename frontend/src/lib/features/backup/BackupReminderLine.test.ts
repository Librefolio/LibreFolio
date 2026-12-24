// @vitest-environment jsdom
/**
 * BackupReminderLine — the line of Settings › Administration › Backup that says how old the last backup is (L7).
 *
 * The server decides everything: the date, the days and whether it is overdue (`backup_reminder` of the list of kept
 * backups). Pinned here: which messages each answer gives, the state it publishes (`data-overdue`, `data-days`), no line
 * while there is nothing to say, and one more read when the list changes. Then the plural of the age in the four
 * catalogues, without reading their wording.
 *
 * The seams: `$lib/i18n` echoes the key and its values, `./backupApi` answers the read, the interface language is fixed.
 */
import '@testing-library/jest-dom/vitest';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '@testing-library/svelte';
import {tick} from 'svelte';
import {IntlMessageFormat} from 'intl-messageformat';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';
import BackupReminderLine from './BackupReminderLine.svelte';
import {notifyBackupListChanged} from './backupList.svelte';
import type {BackupReminder} from './backupApi';

const read = vi.hoisted(() => vi.fn());

vi.mock('./backupApi', () => ({getBackupReminder: read}));
// The date's own format is formatAxisDate's: here the interface language only, so no locale store is loaded.
vi.mock('$lib/stores/app/uiLocale', () => ({uiLocale: () => 'en'}));
vi.mock('$lib/i18n', async () => {
    const {readable} = await import('svelte/store');
    return {_: readable((key: string, options?: {values?: Record<string, unknown>}) => (options?.values ? `${key}(${Object.keys(options.values).join(',')}:${options.values.days})` : key))};
});

const AT = '2026-11-10T12:00:00+00:00';
const fresh: BackupReminder = {last_backup_at: AT, days_ago: 3, overdue: false};
const late: BackupReminder = {last_backup_at: AT, days_ago: 43, overdue: true};
const none: BackupReminder = {last_backup_at: null, days_ago: null, overdue: false};
const noneLate: BackupReminder = {...none, overdue: true};
// L10: a restore removed the kept backups to make room for its safety backup, however recent the last one was
const removedAll: BackupReminder = {...fresh, overdue: true, removed_by_restore: 'all'};
const removedSound: BackupReminder = {...removedAll, removed_by_restore: 'unsound_left'};

beforeEach(() => {
    read.mockReset(); // braces: a function returned by beforeEach would run as its teardown
});
afterEach(cleanup);

describe('BackupReminderLine', () => {
    it.each([
        ['a recent backup', fresh, 'backup.reminder.last(days,date:3)', 'false', '3'],
        ['an overdue one', late, 'backup.reminder.last(days,date:43) backup.reminder.makeNew', 'true', '43'],
        ['no backup yet', none, 'backup.reminder.never', 'false', 'never'],
        ['no backup yet, overdue', noneLate, 'backup.reminder.never backup.reminder.make', 'true', 'never'],
        ['every backup removed by a restore', removedAll, 'backup.reminder.removedAll', 'true', '3'],
        ['only an unsound one left by a restore', removedSound, 'backup.reminder.removedSound', 'true', '3'],
    ])('%s: its messages and its state', async (_name, answer, messages, overdue, days) => {
        read.mockResolvedValue(answer);
        render(BackupReminderLine);

        const line = await screen.findByTestId('backup-reminder');

        expect(line.textContent?.trim()).toBe(messages);
        expect(line).toHaveAttribute('data-overdue', overdue);
        expect(line).toHaveAttribute('data-days', days);
    });

    it.each([
        ['the server cannot read the date', () => Promise.resolve(null)],
        ['the read fails', () => Promise.reject(new Error('offline'))],
    ])('no line when %s', async (_name, answer) => {
        read.mockImplementation(answer);
        render(BackupReminderLine);
        await waitFor(() => expect(read).toHaveBeenCalledTimes(1));
        await tick();

        expect(screen.queryByTestId('backup-reminder')).toBeNull();
    });

    it('a backup that ends is announced: the line reads again', async () => {
        read.mockResolvedValue(noneLate);
        render(BackupReminderLine);
        await screen.findByTestId('backup-reminder');
        read.mockResolvedValue({...fresh, days_ago: 0});

        notifyBackupListChanged();

        await waitFor(() => expect(screen.getByTestId('backup-reminder')).toHaveAttribute('data-days', '0'));
        expect(screen.getByTestId('backup-reminder')).toHaveAttribute('data-overdue', 'false');
        expect(read).toHaveBeenCalledTimes(2);
    });
});

describe('BackupReminderLine — the age in the four catalogues', () => {
    it.each(Object.entries({en, it: itCatalogue, fr, es}))('%s: less than a day, one day and more are three sentences', (code, catalogue) => {
        const message = new IntlMessageFormat(catalogue.backup.reminder.last, code);
        const [today, one, many] = [0, 1, 43].map((days) => String(message.format({days, date: 'DATE'})));

        expect(new Set([today, one, many]).size).toBe(3);
        expect(today).not.toMatch(/\d/);
        expect(one).toMatch(/\b1\b/);
        expect(many).toMatch(/\b43\b/);
        for (const sentence of [today, one, many]) expect(sentence).toContain('DATE');
    });
});
