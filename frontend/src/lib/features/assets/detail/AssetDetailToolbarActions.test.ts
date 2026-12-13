// @vitest-environment jsdom
/**
 * AssetDetailToolbarActions — «Riallinea» on the «Profilo» tab (87 B4, D-19, D-20, B-5, B-6): where the other tabs show
 * «Sincronizza» (prices and rates), the Profile tab shows «Riallinea», which reads the asset's enrichers again and
 * saves. Its own icon (`refresh-ccw-dot`), so a phone, which shows icons only, does not take it for «Sincronizza».
 *
 *   - with enrichers: active, the last read in its data and its help; a click asks the page; busy while the page runs it;
 *   - none: off with its reason (`data-disabled-reason="no-enrichers"`), its word crossed out; a click does nothing;
 *   - not known yet: off, without a reason;
 *   - it never inherits the block of «Sincronizza» (a manual-only or archived asset may well have enrichers);
 *   - without `realign` (the other tabs), «Sincronizza» as before.
 *
 * The AI export menu is its own subject: stood in. Read through test ids and data attributes, never translated text.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
vi.mock('$lib/features/ai-export/AiExportMenu.svelte', () => ({default: () => {}}));

import {fireEvent, render, screen, setupI18n} from '$test/component';
import AssetDetailToolbarActions from './AssetDetailToolbarActions.svelte';

type Realign = {enrichers: {count: number; lastRead: string | null} | null; running: boolean; onrun: () => void};

function mount(realign: Realign | null, extra: Record<string, unknown> = {}) {
    const props = {
        showActionLabels: true,
        assetId: 7,
        aiExportCompatibility: {} as never,
        aiExportLabels: {} as never,
        aiExportDisabled: true,
        onaiexportprepare: vi.fn(),
        onaiexportcopied: vi.fn(),
        editDisabled: false,
        onedit: vi.fn(),
        syncBlocked: false,
        syncDisabledReason: '',
        syncing: false,
        isParametric: false,
        providerAssignmentLoaded: true,
        onsync: vi.fn(),
        busy: false,
        onrefresh: vi.fn(),
        realign,
        ...extra,
    };
    render(AssetDetailToolbarActions, {props});
    return props;
}

beforeAll(async () => {
    await setupI18n('en');
});

describe('AssetDetailToolbarActions — «Riallinea» on the Profile tab (87 B4)', () => {
    it('with enrichers: «Riallinea» instead of «Sincronizza», with the last read; a click asks the page', async () => {
        const onrun = vi.fn();
        mount({enrichers: {count: 2, lastRead: '2026-11-08'}, running: false, onrun});
        expect(screen.queryByTestId('asset-detail-sync-btn')).toBeNull();
        const button = screen.getByTestId('asset-detail-realign-btn');
        expect(button).toHaveAttribute('data-state', 'idle');
        expect(button).toHaveAttribute('data-last-read', '2026-11-08');
        expect(button).not.toHaveAttribute('aria-disabled', 'true');
        await fireEvent.click(button);
        expect(onrun).toHaveBeenCalledOnce();
    });

    it('busy while the page runs it: no second click', async () => {
        const onrun = vi.fn();
        mount({enrichers: {count: 1, lastRead: null}, running: true, onrun});
        const button = screen.getByTestId('asset-detail-realign-btn');
        expect(button).toHaveAttribute('data-state', 'running');
        expect(button).toHaveAttribute('aria-busy', 'true');
        expect(button).toHaveAttribute('data-last-read', '');
        await fireEvent.click(button);
        expect(onrun).not.toHaveBeenCalled();
    });

    it('no enrichers: off with its reason, the word crossed out (B-5)', async () => {
        const onrun = vi.fn();
        mount({enrichers: {count: 0, lastRead: null}, running: false, onrun});
        const button = screen.getByTestId('asset-detail-realign-btn');
        expect(button).toHaveAttribute('aria-disabled', 'true');
        expect(button).toHaveAttribute('data-disabled-reason', 'no-enrichers');
        expect(button.querySelector('.line-through'), 'the word crossed out').not.toBeNull();
        await fireEvent.click(button);
        expect(onrun).not.toHaveBeenCalled();
    });

    it('enrichers not known yet: off, without a reason', async () => {
        const onrun = vi.fn();
        mount({enrichers: null, running: false, onrun});
        const button = screen.getByTestId('asset-detail-realign-btn');
        // Off as the standard button is off: native `disabled`, or `aria-disabled` where its icon must stay reachable
        expect(button.hasAttribute('disabled') || button.getAttribute('aria-disabled') === 'true').toBe(true);
        expect(button).not.toHaveAttribute('data-disabled-reason');
        await fireEvent.click(button);
        expect(onrun).not.toHaveBeenCalled();
    });

    it('never inherits the block of «Sincronizza»: a manual-only asset with enrichers can be realigned', async () => {
        const onrun = vi.fn();
        mount({enrichers: {count: 1, lastRead: null}, running: false, onrun}, {syncBlocked: true, syncDisabledReason: 'manual'});
        expect(screen.queryByTestId('asset-detail-sync-btn')).toBeNull();
        await fireEvent.click(screen.getByTestId('asset-detail-realign-btn'));
        expect(onrun).toHaveBeenCalledOnce();
    });

    it('without it (the other tabs): «Sincronizza» as before, no «Riallinea»', () => {
        mount(null);
        expect(screen.getByTestId('asset-detail-sync-btn')).toBeInTheDocument();
        expect(screen.queryByTestId('asset-detail-realign-btn')).toBeNull();
    });
});

describe('AssetDetailToolbarActions — Sync and Refresh as standard buttons (87 BTN-5b)', () => {
    it('Sync blocked (manual only or archived): off with its reason, the word crossed out; a click does nothing', async () => {
        const props = mount(null, {syncBlocked: true, syncDisabledReason: 'manual'});
        const button = screen.getByTestId('asset-detail-sync-btn');
        expect(button).toHaveAttribute('aria-disabled', 'true');
        expect(button).toHaveAttribute('data-disabled-reason', 'sync-blocked');
        expect(button.querySelector('.line-through'), 'the word crossed out').not.toBeNull();
        await fireEvent.click(button);
        expect(props.onsync).not.toHaveBeenCalled();
    });

    it('Refresh while the page is busy: aria-busy, data-busy, and a click does nothing', async () => {
        const props = mount(null, {busy: true});
        const button = screen.getByTestId('asset-detail-refresh-btn');
        expect(button).toHaveAttribute('aria-busy', 'true');
        expect(button).toHaveAttribute('data-busy', 'true');
        await fireEvent.click(button);
        expect(props.onrefresh).not.toHaveBeenCalled();
    });
});
