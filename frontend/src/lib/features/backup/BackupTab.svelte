<!--
  Settings › Administration › Backup (administrators only): the body of the tab.

  How old the last backup is (L7), the backup card, the backups the instance keeps (lot FB-24), then the restore card
  (lot B5b).

  Opening the tab is seeing its notice (lot CF-7e): the dots that led here go off; the restore card keeps saying what
  happened.
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {_} from '$lib/i18n';
    import {securityChecks} from '$lib/features/settings/security/securityChecks.svelte';
    import BackupDownloadCard from './BackupDownloadCard.svelte';
    import BackupReminderLine from './BackupReminderLine.svelte';
    import BackupsSection from './BackupsSection.svelte';
    import RestoreCard from './RestoreCard.svelte';

    // On opening, and when the notice arrives after it (a direct address: the read is still under way).
    $effect(() => {
        if (securityChecks.noticeCount('backup') > 0) untrack(() => void securityChecks.see('backup'));
    });
</script>

<div class="space-y-6 text-lf-primary" data-testid="backup-tab">
    <p class="text-sm text-lf-secondary">{$_('backup.intro')}</p>
    <BackupReminderLine />
    <BackupDownloadCard />
    <BackupsSection />
    <RestoreCard />
</div>
