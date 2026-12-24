<!--
  The kept backups a restore may delete to make room for its safety backup, and the yes of the administrator (lot L10).
  Drawn in the confirmation (`RestoreReportModal`) only when the check's report names some, and in the card of a restore
  that waits for room (`RestoreCard`), to ask the yes or, once given (`asks` false), to show what for.

  `allowed` is what the confirmation or the restart sends: `null` while there is no yes, else the ids of the rows on screen. The list is
  read once, when the box appears, so the yes is given to what the administrator read; the server refuses it when one of
  them went meanwhile (`backups_not_removable`). A backup named that is no longer kept is left out, and with none
  left there is nothing to ask.
-->
<script lang="ts">
    import {onMount} from 'svelte';
    import {Download, LoaderCircle, RefreshCw, TriangleAlert} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {formatDateTime} from '$lib/utils/core/formatDateTime';
    import {formatBytes} from '$lib/utils/files/upload';
    import {listInstanceBackups, type InstanceBackupEntry} from './backupApi';
    import {backupKindText, downloadKeptBackup} from './keptBackup';

    interface Props {
        /** The backups the server names (`backups_to_allow`, `space.backup_ids`), the newest first. */
        ids: string[];
        /** What the list is for. */
        notice?: string;
        /** The yes is asked: a box to tick. */
        asks?: boolean;
        /** The confirmation is out: the yes cannot change. */
        busy?: boolean;
        /** The room only may lack: the restore can be confirmed without the yes, and the box says so. */
        optional?: boolean;
        allowed?: string[] | null;
        /** The space around the box. */
        class?: string;
    }

    let {ids, notice = $_('backup.restore.confirm.allow.notice'), asks = true, busy = false, optional = false, allowed = $bindable(null), class: className = 'pb-2'}: Props = $props();

    let rows = $state<InstanceBackupEntry[] | null>(null);
    let failed = $state(false);
    let checked = $state(false);
    let gone = false;

    const total = $derived((rows ?? []).reduce((sum, row) => sum + (row.file_size ?? 0), 0));
    const listState = $derived(failed ? 'error' : rows === null ? 'loading' : 'ready');

    async function read() {
        failed = false;
        try {
            const kept = new Map((await listInstanceBackups()).map((entry) => [entry.job_id, entry]));
            if (gone) return;
            rows = ids.flatMap((id) => kept.get(id) ?? []);
            answer();
        } catch {
            if (!gone) failed = true;
        }
    }

    /** The yes, as it stands: with nothing listed there is nothing to allow, and nothing to wait for. */
    function answer() {
        if (rows === null || !asks) return;
        allowed = rows.length === 0 || checked ? rows.map((row) => row.job_id) : null;
    }

    onMount(() => {
        if (asks) allowed = null; // a new list, a new yes
        void read();
        return () => {
            gone = true;
        };
    });
</script>

{#if rows === null || rows.length > 0}
    <div class={className}>
        <div class="space-y-3 rounded-lg border border-lf-warning-line bg-lf-warning-soft p-3 text-sm text-lf-warning-on-soft" data-testid="restore-allow" data-state={listState}>
            <p class="flex items-start gap-2 font-medium">
                <TriangleAlert class="mt-0.5 shrink-0" size={16} aria-hidden="true" />
                <span data-testid="restore-allow-notice">{notice}</span>
            </p>
            {#if failed}
                <div class="flex flex-wrap items-center gap-2" role="alert" data-testid="restore-allow-error">
                    <span class="min-w-0 flex-1">{$_('backup.list.errors.load')}</span>
                    <Button label={$_('common.tryAgain')} icon={RefreshCw} compact onclick={() => void read()} data-testid="restore-allow-retry" />
                </div>
            {:else if rows === null}
                <p class="flex items-center gap-2" data-testid="restore-allow-loading">
                    <LoaderCircle class="animate-spin" size={16} aria-hidden="true" />
                    {$_('common.loading')}
                </p>
            {:else}
                <p class="text-xs" data-testid="restore-allow-total" data-count={rows.length} data-bytes={total}>
                    {$_('backup.restore.confirm.allow.total', {values: {count: rows.length, size: formatBytes(total, $_)}})}
                </p>
                <!-- It scrolls: the keyboard reaches it too. -->
                <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                <ul class="max-h-60 divide-y divide-lf-subtle overflow-y-auto rounded-lg border border-lf-warning-line bg-lf-card text-lf-primary" tabindex="0" data-testid="restore-allow-list">
                    {#each rows as row (row.job_id)}
                        <li class="flex items-center gap-3 px-3 py-2" data-testid="restore-allow-row" data-job-id={row.job_id}>
                            <span class="min-w-0 flex-1">
                                <span class="block">{formatDateTime(row.created_at)}</span>
                                <span class="block text-xs text-lf-secondary">{$_(`backup.list.origin.${row.origin}`)} · {backupKindText(row, $_)} · {formatBytes(row.file_size ?? 0, $_)}</span>
                            </span>
                            <Button label={$_('backup.list.actions.download')} icon={Download} display="auto" hideWordBelow="sm" compact onclick={() => downloadKeptBackup(row)} data-testid="restore-allow-download" />
                        </li>
                    {/each}
                </ul>
                {#if asks}
                    <label class="flex items-start gap-3">
                        <input type="checkbox" class="mt-0.5 h-4 w-4 shrink-0 rounded border border-lf-input" bind:checked onchange={answer} disabled={busy} data-testid="restore-allow-check" />
                        <span class="font-medium">{$_('backup.restore.confirm.allow.check')}</span>
                    </label>
                {/if}
            {/if}
            {#if optional}
                <p class="text-xs" data-testid="restore-allow-optional">{$_('backup.restore.confirm.allow.optional')}</p>
            {/if}
        </div>
    </div>
{/if}
