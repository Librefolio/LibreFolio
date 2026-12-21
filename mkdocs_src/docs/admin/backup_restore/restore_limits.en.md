# 📤 Restore Size Limits {: #restore-upload-limit }

An administrator uploads the archive from [Settings › Administration › Backup](restore_app.md#restore-settings), through `PUT /api/v1/backup/restore/upload`, and the instance checks it on a copy, as `backup restore --dry-run` does on the [command line](../cli_backup/dry_run.md#backup-restore-dry-run). Two variables limit how large an archive can be; both are off by default.

| Variable | What it limits | Off |
| --- | --- | --- |
| `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` | The archive as it is sent, compressed | Not set, empty or `0` |
| `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` | The archive once unpacked, from the sizes its manifest declares | Not set, empty or `0` |

A whole number, such as `2048`, is that many megabytes, of 1024 × 1024 bytes each.

---

## 📤 Limit the Upload {: #upload-limit }

1. **In `.env`**, or in the container's environment:

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
3. **In the configuration of the proxy** in front of LibreFolio, let at least as much through: Nginx with `client_max_body_size`, default only 1 MB (`client_max_body_size 2048m;` matches the example), and your CDN, if it limits the size of a request.

Settings › Administration › Backup shows the limit on the restore card (*Archives up to 500 MB.*) and refuses a larger file before sending it. The API reads it in `upload_limit_mb` of `GET /api/v1/backup/restore/status`: `0` no limit, `null` unreadable value.

??? info "📡 What the upload answers"

    | The upload answers | Code | When |
    | --- | --- | --- |
    | `413` | `backup_too_large`, with the limit in `limit_mb` | Archive over the limit: before writing anything if the request announces its size, otherwise as soon as the upload goes past the limit. Nothing is kept |
    | `413` without `backup_too_large` | — | It comes from the proxy, not from LibreFolio |
    | `503` | `backup_upload_unavailable` | Value that is not a whole number (`500MB`, `-1`): the server does not stop, but the start log already has `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` is `backup.upload_limit`), and every upload logs `The upload limit of a restore cannot be read` |
    | `507` | `backup_no_space` | The disk of the [work folder](../filesystem.md#work-folder) has no room for the archive, or, during the check, the disk of the data directory for its unpacked copy (how much: [Check a Backup](check.md#compare)); also when the disk reports itself full only at the end of the file, as a network file system or a quota may. The check has a code of its own, `no_space`: `507` if it cannot even start, refusal of the archive once it runs |
    | `500` | `backup_upload_failed` | The upload cannot be written for another reason; the log has the cause |

---

## 📦 Limit the Unpacked Size {: #restore-size-limit }

A zip can unpack to far more than its size, on the disk of the data directory. `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` sets the most it may unpack to, checked from the sizes the manifest declares before anything is unpacked:

```bash
LIBREFOLIO_BACKUP_MAX_RESTORE_MB=16384
```

- 🚫 An archive over the limit is refused before anything is unpacked: the check fails with the code `unpacked_too_large`, and nothing of the copy is left. A secure archive is decrypted first (about its size), then measured the same way.
- ⌨️ `backup restore` on the command line follows the same limit. A value you set always wins, `0` included: whoever runs the server lifts the limit for one command with `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` in front of it ([Try a Restore on a Copy](../cli_backup/dry_run.md#backup-restore-dry-run)).

??? info "⚠️ A value that is not a whole number"

    It does not stop the server: the start log already has `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` is `backup.restore_limit`). Then every check, `POST /api/v1/backup/restore/stage`, answers `503` with the code `backup_restore_unavailable`; the archive is kept, and the log has an error.

---

<nav class="lf-step-nav" markdown>
[← 2. Check a Backup](check.md){ .lf-step-nav__prev }
[What Follows →](index.md#what-follows){ .lf-step-nav__next }
</nav>
