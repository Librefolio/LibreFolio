<!--
  The backups the instance keeps (lot FB-24): the table of the backups on the server, the automatic clean-up that
  bounds them, and the reminder (an info notice, not a warning) that a copy on the same disk as the data is not a real backup.

  Shown under the backup card of Settings › Administration › Backup (foldable, remembered) and in the Files page's
  Backup tab (always open). Administrators only: both places already are.

  Published state: `data-open` (`true|false`); the toggle `backups-section-toggle` carries `aria-expanded`. While open,
  `backups-section-refresh` reads the list again (a backup made from the command line is announced nowhere else).
-->
<script lang="ts">
    import {HardDrive, Info, RefreshCw} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {getUserStorage, setUserStorage} from '$lib/utils/storage';
    import BackupCleanupPanel from './BackupCleanupPanel.svelte';
    import BackupList from './BackupList.svelte';
    import {notifyBackupListChanged} from './backupList.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';

    interface Props {
        /** The body folds (default), or it is always open. */
        collapsible?: boolean;
        /** Open when nobody chose yet (default: open). */
        defaultOpen?: boolean;
    }

    const STORAGE_KEY = 'backupsSection_open';

    let {collapsible = true, defaultOpen = true}: Props = $props();

    // The user's last choice is read before the first paint: a section left closed never mounts its list.
    function initialOpen(): boolean {
        if (!collapsible) return true;
        const remembered = getUserStorage(STORAGE_KEY, String(defaultOpen));
        return remembered === 'true';
    }

    let open = $state(initialOpen());

    function toggle() {
        open = !open;
        setUserStorage(STORAGE_KEY, String(open));
    }
</script>

<section class="space-y-4 rounded-xl border border-lf-subtle bg-lf-panel p-4 text-lf-primary sm:p-5" data-testid="backups-section" data-open={open ? 'true' : 'false'}>
    <!-- On a narrow card the buttons go under the title, which keeps a readable width (basis-56); the toggle and the
         guide's icon stay together. -->
    <header class="flex flex-wrap items-start gap-3" data-testid="backups-section-header">
        <div class="flex min-w-0 flex-1 basis-56 items-start gap-3">
            <HardDrive class="mt-0.5 shrink-0 text-lf-secondary" size={22} aria-hidden="true" />
            <div class="min-w-0 flex-1 space-y-1">
                <h3 class="text-base font-semibold text-lf-primary" data-testid="backups-section-title">{$_('backup.list.title')}</h3>
                <p class="text-sm text-lf-secondary">{$_('backup.list.description')}</p>
            </div>
        </div>
        <div class="flex flex-wrap items-start gap-3">
            {#if open}
                <!-- C9-3: a backup made from the command line is not announced to this page: «Refresh» reads the list again. -->
                <Button label={$_('backup.list.refresh')} icon={RefreshCw} compact onclick={notifyBackupListChanged} data-testid="backups-section-refresh" />
            {/if}
            <div class="flex items-start gap-3">
                {#if collapsible}
                    <Button label={open ? $_('backup.list.hide') : $_('backup.list.show')} compact expanded={open} onclick={toggle} data-testid="backups-section-toggle" />
                {/if}
                <DocsLink path="admin/backup_restore/" label={$_('backup.docsHelp')} icon="book" size={16} testId="backups-docs" />
            </div>
        </div>
    </header>

    {#if open}
        <p class="flex items-start gap-2 rounded-lg border border-lf-info-line bg-lf-info-soft p-3 text-sm text-lf-info-on-soft" data-testid="backup-same-disk-notice" data-variant="info">
            <Info class="mt-0.5 shrink-0" size={16} aria-hidden="true" />
            <span>{$_('backup.list.sameDisk')}</span>
        </p>
        <BackupList />
        <BackupCleanupPanel />
    {/if}
</section>
