# 💾 Backup and space {: #backup-and-space }

All four are read from the environment only.

## `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` {: #librefolio-backup-max-upload-mb }

Leave it unset. The largest size, in megabytes, of an archive an administrator may upload to check it for a restore; `0` means no limit. See [The Upload Limit of a Restore](../backup_restore/restore_limits.md#restore-upload-limit).

**Default**: _not set_: no limit.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** with a value that is not a whole number: the server does not stop; the uploads answer `503` and the log has an error, from startup already ([Startup Checks](../configuration_security/startup_checks.md#startup-checks)) and then each time the limit is read.

## `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` {: #librefolio-backup-max-restore-mb }

Leave it unset. The largest size, in megabytes, an archive may unpack to while it is checked for a restore, from the sizes its manifest declares; `0` means no limit.

**Default**: _not set_: no limit.

A value you set always wins, `0` included; `backup restore` on the command line follows it too. An archive over the limit is refused before anything is unpacked (`unpacked_too_large`).

**A value that is not a whole number** does not stop the server:

- the checks of a restore answer `503` (`backup_restore_unavailable`);
- the log has an error from startup already ([Startup Checks](../configuration_security/startup_checks.md#startup-checks)), then at each check;
- the **Security** tab of Settings › Administration reports it (`backup.restore_limit`).

## `LIBREFOLIO_BACKUP_RECIPIENTS` {: #librefolio-backup-recipients }

One or two age public keys (`age1…`), comma-separated: `backup create --sealed` then makes a [sealed](../backup_sealed.md#sealed) backup. Not a secret.

**Default**: _not set_.

The keys as `backup keygen` or `age-keygen` print them; two only while a key is being changed. The sealed backup is a `.tar` that only the matching private keys open, never the instance key.

A value that cannot be used (a key that is not `age1…`, more than two, the same one twice) does not stop the server: the log has an error and the **Security** tab of Settings › Administration reports it (`backup.recipients`).

## `LIBREFOLIO_STORAGE_LIMIT_MB` {: #librefolio-storage-limit-mb }

Leave it unset on an install of your own: the limit is set in the space bar of the **Files** page. The space the instance may take, in megabytes; `0` means no limit. See [The Space Bar](../backup_restore/space.md#space-used).

**Default**: _not set_.

- **Set**: it wins over the **LibreFolio total space (MB)** setting, whatever value an administrator saved, and locks it: the field in the space bar is disabled (greyed out) and a save is refused.
- **Not set**: the setting decides, `0` until an administrator saves another value.
- **Not a whole number**: ignored, the setting applies.

Past the limit, LibreFolio refuses an uploaded file, a broker report, a backup started by hand and a restore that would take the data beyond it; it deletes nothing. The administrator cannot raise it from here: the message asks whoever hosts the instance to do it.

Below the limit, or with none, the same additions, except a backup, are refused when the disk would keep less than 64 MB free: [The Disk Reserve](../backup_restore/space.md#disk-reserve).
