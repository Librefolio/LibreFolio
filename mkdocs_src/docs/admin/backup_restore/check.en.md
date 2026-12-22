# 🔎 Check a Backup {: #check }

Two commands check an archive without changing anything: `backup inspect` says whether the archive is whole, `backup restore --dry-run` whether this installation can restore it. Run `inspect` now and then on the copies you keep, and `--dry-run` before a move, on the installation that will receive the archive.

---

## ⌨️ Run the Checks {: #run }

**In the server's terminal**, inside the container with Docker: an archive in `LibreFolio-data/backups/` is there in `/app/backend/data/prod-docker/backups/`, and a [kept](kept.md#kept-backups) backup is in its own folder.

```bash
# Is the archive whole, and what does it hold?
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Can this installation restore it? A restore tried on a copy
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run
```

Host installation: `pipenv run ./dev.py backup …` with the path of the archive on the host.

!!! tip "🖱️ The same check from the app"

    **Restore an archive**, in Settings › Administration › Backup, runs the same check as `--dry-run` on an archive from your computer: read the report, then **Drop this archive**, and nothing changes ([Restore from the App](restore_app.md#restore-settings)).

---

## 📋 What Each Check Tells {: #compare }

| | `backup inspect` | `backup restore --dry-run` |
| --- | --- | --- |
| It answers | Whether the archive is whole: size and SHA-256 of every entry, compared with the manifest | Whether this installation can restore it: archive unpacked into a copy, brought up to date and checked |
| It shows | Who made the archive and when, revision of the database, rows and tables, files, whether the instance key is included | The same, plus: the migrations a restore would apply, the ledger totals of the copy compared with those of the archive, the provider keys re-encrypted with this installation's key or to enter again, the administrators you would sign in with |
| It needs | Any LibreFolio, server running or stopped; no data directory, except for a secure backup, which it decrypts in its [work folder](../filesystem.md#work-folder) | The installation that would receive the archive (the server may keep running) and free space in its [work folder](../filesystem.md#work-folder): archive unpacked + twice its database + 64 MB |
| It ends with | `✅ Every entry matches the manifest` | `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.` |

- 🗝️ `--dry-run` says what becomes of the saved keys of the data providers: `Saved provider keys: 2 re-encrypted with this instance's key` when the backup carries the key that encrypted them, `⚠️ 1 saved provider key cannot be read with this instance's key: enter it again after the restore` for those it cannot read ([The Instance Key](instance_key.md#instance-key)).
- ❌ A refusal ends with a code in parentheses: [When Something Goes Wrong](../backup_moving.md#troubleshooting). Full lists in «Check an Archive» and [Try a Restore on a Copy](../cli_backup/dry_run.md#backup-restore-dry-run), in CLI Admin Tools: Backups.

---

## 🔐 A Secure Backup {: #check-secure }

Both commands ask the password of an `.lfbk` first, at the terminal or with `--password-file FILE` / `--password-stdin`, as `backup create`; a `.zip` ignores the two options.

```bash
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk
```

- 📂 They decrypt it into a private folder of the [work folder](../filesystem.md#work-folder), outside the data directory, which only the server's user can open, and remove the decrypted archive at the end: room is needed there too, about the size of the `.lfbk`.
- ✅ The report adds `Secure backup: decrypted with its password`. Wrong password: `❌ The password does not open this backup (wrong_password)`.

??? info "⚡ After an abrupt interruption"

    After a power cut or a `kill -9`, the next start of LibreFolio removes what was left in clear: the archive of `--dry-run` at once, the folder of `inspect` after an hour, which the next `inspect` also removes.

---

<nav class="lf-step-nav" markdown>
[← 1. Make a Backup](create_app.md){ .lf-step-nav__prev }
[3. Restore →](restore_app.md){ .lf-step-nav__next }
</nav>
