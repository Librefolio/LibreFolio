// @vitest-environment jsdom
/**
 * BackupTab — opening Settings › Administration › Backup turns its notice off (CF-7e).
 *
 * The tab's three cards and its reminder line are stubbed (each has its own test and its own requests): what is pinned
 * is that the line is there, and when the tab tells the store it was opened. The store is a reactive fake; its counting and its sending are `securityChecks.test.ts`'s.
 */
import '@testing-library/jest-dom/vitest';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '@testing-library/svelte';
import {tick} from 'svelte';
import BackupTab from './BackupTab.svelte';

const attention = await vi.hoisted(async () => {
    const {reactiveBox} = await import('$test/runes.svelte');
    const state = reactiveBox<{count: number}>({count: 0});
    const see = vi.fn(async (_tab: string) => undefined);
    return {state, see, store: {noticeCount: (tab?: string): number => (tab === 'backup' ? state.count : 0), see}};
});
vi.mock('$lib/features/settings/security/securityChecks.svelte', () => ({securityChecks: attention.store}));
// An identity translator: the tab's one sentence renders as its key.
vi.mock('$lib/i18n', async () => {
    const {readable} = await import('svelte/store');
    return {_: readable((key: string) => key)};
});
const reminderLine = vi.hoisted(() => vi.fn());
vi.mock('./BackupReminderLine.svelte', () => ({default: reminderLine}));
vi.mock('./BackupDownloadCard.svelte', () => ({default: () => undefined}));
vi.mock('./BackupsSection.svelte', () => ({default: () => undefined}));
vi.mock('./RestoreCard.svelte', () => ({default: () => undefined}));

beforeEach(() => {
    attention.state.count = 0;
    attention.see.mockClear();
});
afterEach(cleanup);

describe('BackupTab — the reminder (L7)', () => {
    it('says how old the last backup is', () => {
        render(BackupTab);

        expect(reminderLine).toHaveBeenCalled();
    });
});

describe('BackupTab — opening it is seeing its notice (CF-7e)', () => {
    it('a notice on when the tab opens', async () => {
        attention.state.count = 1;

        render(BackupTab);

        await waitFor(() => expect(attention.see).toHaveBeenCalledWith('backup'));
        expect(attention.see).toHaveBeenCalledTimes(1);
    });

    it('a notice that arrives after the tab opened, as on a direct address', async () => {
        render(BackupTab);
        await tick();
        expect(attention.see).not.toHaveBeenCalled();

        attention.state.count = 1;

        await waitFor(() => expect(attention.see).toHaveBeenCalledWith('backup'));
    });

    it('nothing to look at: nothing said', async () => {
        render(BackupTab);
        await tick();

        expect(screen.getByTestId('backup-tab')).toBeInTheDocument();
        expect(attention.see).not.toHaveBeenCalled();
    });
});
