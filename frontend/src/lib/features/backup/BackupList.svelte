<!--
  The backups the instance keeps (lot FB-24): a table of the finished backups on the server, with their origin, type,
  size and SHA-256, and a download and a delete for each.

  Self-contained: it reads the list when it mounts and again whenever the backup card says a backup ended or was
  deleted (`backupListSignal`), so the Backup tab of Settings and the Files page can show it as it is.

  «Restore» on a row opens `RestoreKeptModal`, here (A10).

  Published state: `data-state` (`loading` until the first list comes, `ready`, `error` after a read that failed),
  `data-busy` while a read is out. Events: `backup.list.sha.copied`, `backup.download.started`, `backup.deleted`,
  `backup.delete.failed`.
-->
<script lang="ts">
    import {onMount, untrack} from 'svelte';
    import {ArchiveRestore, Download, RefreshCw, Trash2, TriangleAlert} from 'lucide-svelte';
    import {DataTable, type ColumnDef, type RowAction} from '$lib/components/table';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {writeTextToClipboard} from '$lib/utils/clipboard';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {formatBytes} from '$lib/utils/files/upload';
    import {backupFailureCode, backupKind, deleteInstanceBackupJob, instanceBackupFileUrl, listInstanceBackups, type InstanceBackupEntry} from './backupApi';
    import {backupListSignal, shortHash} from './backupList.svelte';
    import RestoreKeptModal from './RestoreKeptModal.svelte';

    interface Props {
        /**
         * «Restore» on a row (default: yes). The block page of a hosting provider turns it off: the instance is blocked, so
         * the restore is refused there, and the page offers to download and delete the kept backups only.
         */
        allowRestore?: boolean;
    }

    let {allowRestore = true}: Props = $props();

    let entries = $state<InstanceBackupEntry[] | null>(null);
    let failed = $state(false);
    let errorCode = $state('');
    let reading = $state(0);
    // Only the answer of the latest read counts: an older one that lands late must not undo a newer list.
    let latestRead = 0;

    const listState = $derived(failed ? 'error' : entries === null ? 'loading' : 'ready');
    const rows = $derived([...(entries ?? [])].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)));

    async function load() {
        const read = ++latestRead;
        reading += 1;
        try {
            const list = await listInstanceBackups();
            if (read !== latestRead) return;
            entries = list;
            failed = false;
            errorCode = '';
        } catch (error) {
            if (read !== latestRead) return;
            failed = true;
            errorCode = backupFailureCode(error);
        } finally {
            reading -= 1;
        }
    }

    // The first read, and one more at every change of the signal.
    $effect(() => {
        void backupListSignal.version;
        untrack(() => void load());
    });

    function copyHash(entry: InstanceBackupEntry) {
        void writeTextToClipboard(entry.file_sha256 ?? '').then(
            () => notify({name: 'backup.list.sha.copied', detail: {job_id: entry.job_id}, toast: {variant: 'success', message: $_('backup.list.sha.copied')}}),
            () => undefined,
        );
    }

    function download(entry: InstanceBackupEntry) {
        // A link followed by the browser: the archive streams to disk, never through the page's memory.
        const link = document.createElement('a');
        link.href = instanceBackupFileUrl(entry.job_id);
        link.download = entry.file_name ?? '';
        document.body.appendChild(link);
        link.click();
        link.remove();
        notify({name: 'backup.download.started', detail: {job_id: entry.job_id}});
    }

    // A10 (T-15): restore a kept backup without downloading it, in a modal of its own, here (C9-9 sent it to the card).
    let restoring = $state<InstanceBackupEntry | null>(null);

    function restore(entry: InstanceBackupEntry) {
        restoring = entry;
    }

    /** The «once restored» cell: the size and its parts, or «—» with why. */
    function restoredCell(row: InstanceBackupEntry) {
        const total = row.content_bytes;
        if (total === null || total === undefined) {
            return {type: 'html' as const, html: '<span data-restored="unknown">—</span>', tooltip: {text: $_('backup.list.restored.unknown')}};
        }
        const parts = row.content_parts;
        const lines = parts
            ? [
                  ['database', parts.database_bytes],
                  ['uploads', parts.uploads_bytes],
                  ['brokerReports', parts.broker_reports_bytes],
                  ['dataOther', parts.other_bytes],
              ]
                  .filter(([, bytes]) => Number(bytes) > 0)
                  .map(([id, bytes]) => `${escapeHtml($_(`storage.parts.${id}`))}: ${escapeHtml(formatBytes(Number(bytes), $_))}`)
            : [];
        return {
            type: 'html' as const,
            html: `<span data-restored="known" data-bytes="${total}">${escapeHtml(formatBytes(total, $_))}</span>`,
            tooltip: lines.length > 0 ? {html: lines.join('<br>')} : undefined,
        };
    }

    async function remove(entry: InstanceBackupEntry) {
        try {
            await deleteInstanceBackupJob(entry.job_id);
        } catch (error) {
            const code = backupFailureCode(error);
            notify({name: 'backup.delete.failed', detail: {code, what: 'remove', job_id: entry.job_id}, toast: {variant: 'error', message: $_(`backup.download.errors.${code}`)}});
            return;
        }
        notify({name: 'backup.deleted', detail: {job_id: entry.job_id}});
        await load();
    }

    /** The kind's label; a sealed backup also says how many people's keys open it (CF-7b, `sealed_recipients`). */
    function kindText(row: InstanceBackupEntry): string {
        const kind = backupKind(row);
        const recipients = row.sealed_recipients?.length ?? 0;
        return kind === 'sealed' && recipients > 0 ? $_('backup.list.kind.sealedFor', {values: {count: recipients}}) : $_(`backup.list.kind.${kind}`);
    }

    const columns: ColumnDef<InstanceBackupEntry>[] = [
        {
            id: 'date',
            header: () => $_('backup.list.columns.date'),
            cell: (row) => ({type: 'date', value: row.created_at, format: 'datetime'}),
            type: 'date',
            width: 170,
            getValue: (row) => row.created_at,
        },
        {
            id: 'origin',
            header: () => $_('backup.list.columns.origin'),
            cell: (row) => ({type: 'badge', text: $_(`backup.list.origin.${row.origin}`), variant: 'default'}),
            type: 'enum',
            enumOptions: (['ui', 'cli', 'panel', 'pre-restore'] as const).map((origin) => ({value: origin, label: $_(`backup.list.origin.${origin}`)})),
            width: 150,
            getValue: (row) => row.origin,
        },
        {
            id: 'kind',
            header: () => $_('backup.list.columns.kind'),
            cell: (row) => ({type: 'badge', text: kindText(row), variant: backupKind(row) === 'clear' ? 'warning' : 'info'}),
            type: 'enum',
            enumOptions: (['clear', 'password', 'sealed'] as const).map((kind) => ({value: kind, label: $_(`backup.list.kind.${kind}`)})),
            width: 150,
            getValue: (row) => backupKind(row),
        },
        {
            id: 'size',
            header: () => $_('backup.list.columns.size'),
            cell: (row) => ({type: 'size', bytes: row.file_size ?? 0}),
            type: 'size',
            width: 110,
            getValue: (row) => row.file_size ?? 0,
        },
        {
            // A10 (T-10): the space the backup's contents take once restored, not compressed, to know what a restore will
            // take; its parts in the tooltip. A backup made before the size was recorded says it is not known.
            id: 'restored',
            header: () => $_('backup.list.columns.restored'),
            headerTooltip: () => $_('backup.list.restored.header'),
            cell: (row) => restoredCell(row),
            type: 'size',
            // Sorted with the unknown ones last; not filtered: a backup made before has no size to filter on.
            filterable: false,
            width: 130,
            getValue: (row) => row.content_bytes ?? -1,
        },
        {
            id: 'sha256',
            header: () => $_('backup.list.columns.sha256'),
            cell: (row) => ({
                type: 'html',
                html: `<code>${escapeHtml(shortHash(row.file_sha256 ?? ''))}</code>`,
                tooltip: {text: row.file_sha256 ?? ''},
                onClick: () => copyHash(row),
                testId: `backup-sha-copy-${row.job_id}`,
            }),
            type: 'text',
            filterable: false,
            sortable: false,
            width: 150,
            getValue: (row) => row.file_sha256 ?? '',
        },
    ];

    const rowActions: RowAction<InstanceBackupEntry>[] = [
        {id: 'download', icon: Download, label: () => $_('backup.list.actions.download'), onClick: download},
        // C9-9: a sealed backup opens only with its recipients' private key: it is not restored here.
        // A10: no «are you sure?» here: the modal says what a restore does, and its report asks for a typed word.
        {id: 'restore', icon: ArchiveRestore, label: () => $_('backup.list.actions.restore'), onClick: restore, visible: (row) => allowRestore && !row.sealed},
        {id: 'delete', icon: Trash2, label: () => $_('common.delete'), onClick: remove, requireConfirm: true, confirmMessage: () => $_('backup.list.deleteConfirm')},
    ];

    onMount(() => {
        latestRead = Math.max(latestRead, 0);
    });
</script>

<div data-testid="backup-list" data-state={listState} data-busy={reading > 0 ? 'true' : 'false'} aria-busy={reading > 0} class="space-y-3 text-lf-primary">
    {#if listState === 'error'}
        <div class="flex flex-wrap items-center gap-3 rounded-lg border border-lf-danger-line bg-lf-danger-soft p-3 text-sm text-lf-danger-on-soft" role="alert" data-testid="backup-list-error" data-error-code={errorCode}>
            <TriangleAlert class="shrink-0" size={16} aria-hidden="true" />
            <span class="min-w-0 flex-1">{$_('backup.list.errors.load')}</span>
            <Button label={$_('common.tryAgain')} icon={RefreshCw} variant="chip" tone="danger" compact onclick={() => void load()} data-testid="backup-list-retry" />
        </div>
    {:else}
        <div class="backup-table min-w-0">
            <DataTable
                {columns}
                data={rows}
                emptyMessage={$_('backup.list.empty')}
                enableColumnVisibility={false}
                enablePagination={rows.length > 10}
                actionsLabel={$_('backup.list.columns.actions')}
                enableSelection={false}
                getRowDisplayName={(row) => row.file_name ?? row.job_id}
                getRowId={(row) => row.job_id}
                isLoading={listState === 'loading'}
                {rowActions}
                storageKey="backupList"
                tableLayout="auto"
            />
        </div>
    {/if}
</div>

{#if allowRestore && restoring}
    <RestoreKeptModal jobId={restoring.job_id} createdAt={restoring.created_at} onClose={() => (restoring = null)} />
{/if}

<style>
    /* A `DataTable` cell counts nothing towards its column's width (`max-width: 0`), so this table, whose columns follow
       their content, squeezed them to their headers: here every cell shows its whole date and badge, and on a narrow
       screen the table scrolls inside its card. */
    .backup-table :global(td[data-column-id]) {
        max-width: none;
    }
</style>
