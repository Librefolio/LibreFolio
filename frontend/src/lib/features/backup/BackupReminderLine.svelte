<!--
  How old the last backup of the instance is (L7), on Settings › Administration › Backup, above the card that makes one.

  The server decides: the date, the days and whether it is overdue (`backup_reminder` of the list of kept backups). The
  line reads it when it mounts and again whenever a backup ends or one is deleted (`backupListSignal`, «Refresh»
  included). Overdue, it takes the warning colour and says what to do; when a restore
  deleted the backups to make room for its safety backup, it says so instead of the age. No line while the server has nothing to say.

  A component of its own, not a part of the list below: the list folds, this stays.

  Published state: `data-overdue` (`true|false`), `data-days` (a number, or `never` without a backup).
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {History, TriangleAlert} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import {formatAxisDate} from '$lib/utils/core/formatAxisDate';
    import {getBackupReminder, type BackupReminder} from './backupApi';
    import {backupListSignal} from './backupList.svelte';

    let reminder = $state<BackupReminder | null>(null);
    // Only the answer of the latest read counts.
    let latestRead = 0;

    async function load() {
        const read = ++latestRead;
        try {
            const answer = await getBackupReminder();
            if (read === latestRead) reminder = answer;
        } catch {
            // The list below says what cannot be read; the line keeps what it last said.
        }
    }

    $effect(() => {
        void backupListSignal.version;
        untrack(() => void load());
    });
</script>

{#if reminder}
    <p class="flex items-start gap-2 text-sm {reminder.overdue ? 'text-lf-warning' : 'text-lf-secondary'}" data-testid="backup-reminder" data-overdue={reminder.overdue} data-days={reminder.days_ago ?? 'never'}>
        {#if reminder.overdue}
            <TriangleAlert class="mt-0.5 shrink-0" size={16} aria-hidden="true" />
        {:else}
            <History class="mt-0.5 shrink-0" size={16} aria-hidden="true" />
        {/if}
        <span>
            {#if reminder.removed_by_restore}
                {$_(reminder.removed_by_restore === 'all' ? 'backup.reminder.removedAll' : 'backup.reminder.removedSound')}
            {:else if reminder.last_backup_at}
                {$_('backup.reminder.last', {values: {days: reminder.days_ago ?? 0, date: formatAxisDate(undefined, reminder.last_backup_at, true)}})}
                {#if reminder.overdue}{$_('backup.reminder.makeNew')}{/if}
            {:else}
                {$_('backup.reminder.never')}
                {#if reminder.overdue}{$_('backup.reminder.make')}{/if}
            {/if}
        </span>
    </p>
{/if}
