<!--
  Over the whole page while the server restarts to apply a restore (lot B5b). Developer decision P8: once the restore is
  kept, no message, and the page goes to the sign-in page (`restoreNavigation`); when it did not go through, or still
  waits, this screen says so, with the reason.
-->
<script lang="ts">
    import {LoaderCircle, TriangleAlert} from 'lucide-svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type {RestoreStatus} from './backupApi';
    import type {RestartOutcome} from './restoreFlow.svelte';
    import {formatBytes} from '$lib/utils/files/upload';
    import {restoreReasonKey, restoreSpaceKey, restoreWaitingKey} from './restoreText';

    interface Props {
        outcome: RestartOutcome;
        /** The server has been away for a while: say how to start it again. */
        slow?: boolean;
        /** The server never stopped, and the restore still waits (B-16): say how to restart it, and offer the way back. */
        notStopping?: boolean;
        /** The status read once the server came back: its `reason` (rolled back) or `waiting` (not applied). */
        status?: RestoreStatus | null;
        /** Why the state of the restore cannot be read (`state_unreadable`, B-33). */
        unreadableReason?: string | null;
        /** Back to the Backup tab, with the status read again. */
        onBack: () => void;
    }

    let {outcome, slow = false, notStopping = false, status = null, unreadableReason = null, onBack}: Props = $props();

    const reason = $derived(outcome === 'state_unreadable' ? unreadableReason : (status?.reason ?? null));
    const waiting = $derived(status?.waiting ?? null);

    const failed = $derived(outcome === 'rolled_back' || outcome === 'still_pending' || outcome === 'state_unreadable');
    /** L10, a restore that waits for room: what it needs. The outcome's own fields, so no backup is named here. */
    const room = $derived(outcome === 'still_pending' && waiting === 'no_space' ? (status?.space ?? null) : null);
    const why = $derived(
        outcome === 'rolled_back'
            ? $_(restoreReasonKey(reason, status?.missing_bytes, status?.removed_backups, status?.stuck_backups), {
                  values: {missing: formatBytes(status?.missing_bytes ?? 0, $_), removed: status?.removed_backups ?? 0, stuck: status?.stuck_backups ?? 0},
              })
            : waiting === 'no_space'
              ? $_(restoreSpaceKey(room, 'overlay'), {values: {missing: formatBytes(room?.missing_bytes ?? 0, $_)}})
              : $_(restoreWaitingKey(waiting)),
    );
    const detail = $derived(
        outcome === 'state_unreadable'
            ? $_('backup.restore.restart.stateUnreadable', {values: {reason: reason ?? '?'}})
            : outcome === 'rolled_back'
              ? $_(status?.safety_backup_restored ? 'backup.restore.restart.rolledBackFromSafety' : 'backup.restore.restart.rolledBack', {values: {reason: why}})
              : $_('backup.restore.restart.stillPending', {values: {waiting: why}}),
    );
</script>

<ModalBase open zIndex={80} maxWidth="md" closeOnBackdropClick={false} closeOnEscape={false} labelledBy="restart-overlay-title" trapFocus>
    <div
        class="space-y-4 p-5 text-lf-primary"
        data-testid="restart-overlay"
        data-outcome={outcome}
        data-slow={slow ? 'true' : 'false'}
        data-not-stopping={notStopping ? 'true' : 'false'}
        data-reason={reason ?? ''}
        data-waiting={waiting ?? ''}
        data-remedy={room?.remedy ?? ''}
        data-safety-backup-restored={status?.safety_backup_restored ? 'true' : 'false'}
    >
        {#if failed}
            <h2 id="restart-overlay-title" class="flex items-center gap-2 text-base font-semibold">
                <TriangleAlert class="shrink-0 text-lf-warning" size={20} aria-hidden="true" />
                {$_(outcome === 'still_pending' ? 'backup.restore.restart.stillWaitingTitle' : 'backup.restore.restart.failedTitle')}
            </h2>
            <p class="text-sm text-lf-secondary" data-testid="restart-detail">
                {detail}
            </p>
            <Button label={$_('backup.restore.restart.back')} onclick={onBack} data-testid="restart-back" />
        {:else}
            <!-- Waiting, or kept: the page is on its way to the sign-in page, with no message of success. -->
            <h2 id="restart-overlay-title" class="flex items-center gap-2 text-base font-semibold">
                <LoaderCircle class="shrink-0 animate-spin text-lf-secondary" size={20} aria-hidden="true" />
                {$_('backup.restore.restart.waitingTitle')}
            </h2>
            <p class="text-sm text-lf-secondary">{$_('backup.restore.restart.waiting')}</p>
            {#if slow}
                <p class="flex items-start gap-2 rounded-lg border border-lf-warning-line bg-lf-warning-soft p-3 text-sm text-lf-warning-on-soft" data-testid="restart-slow">
                    <TriangleAlert class="mt-0.5 shrink-0" size={16} aria-hidden="true" />
                    <span>{$_('backup.restore.restart.slow')}</span>
                </p>
            {/if}
            {#if notStopping}
                <p class="flex items-start gap-2 rounded-lg border border-lf-warning-line bg-lf-warning-soft p-3 text-sm text-lf-warning-on-soft" data-testid="restart-not-stopped">
                    <TriangleAlert class="mt-0.5 shrink-0" size={16} aria-hidden="true" />
                    <span>{$_('backup.restore.restart.notStopped')}</span>
                </p>
                <Button label={$_('backup.restore.restart.back')} onclick={onBack} data-testid="restart-back" />
            {/if}
        {/if}
    </div>
</ModalBase>
