/**
 * What the screens that list the kept backups share: the table (`BackupList`) and the box of the backups a restore may
 * delete (`BackupsToRemoveBox`).
 */
import {notify} from '$lib/stores/app/notify.svelte';
import {backupKind, instanceBackupFileUrl, type InstanceBackupEntry} from './backupApi';

/** Hand a kept backup to the browser through a link: the archive streams to disk, never through the page's memory. */
export function downloadKeptBackup(entry: InstanceBackupEntry): void {
    const link = document.createElement('a');
    link.href = instanceBackupFileUrl(entry.job_id);
    link.download = entry.file_name ?? '';
    document.body.appendChild(link);
    link.click();
    link.remove();
    notify({name: 'backup.download.started', detail: {job_id: entry.job_id}});
}

/** The kind's label; a sealed backup also says how many people's keys open it (CF-7b, `sealed_recipients`). */
export function backupKindText(entry: InstanceBackupEntry, translate: (key: string, options?: {values: Record<string, number>}) => string): string {
    const kind = backupKind(entry);
    const recipients = entry.sealed_recipients?.length ?? 0;
    return kind === 'sealed' && recipients > 0 ? translate('backup.list.kind.sealedFor', {values: {count: recipients}}) : translate(`backup.list.kind.${kind}`);
}
