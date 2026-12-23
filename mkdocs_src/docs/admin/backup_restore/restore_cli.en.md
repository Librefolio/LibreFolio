# ⌨️ Restore from the Command Line {: #restore-command }

`backup restore` runs the same check as the app, shows the same report and asks you to confirm; you choose when to restart. Every option and message: [Restore an Archive](../cli_backup/restore.md#backup-restore) and [Follow or Cancel a Restore](../cli_backup/pending.md#backup-pending) in CLI Admin Tools: Backups.

---

## ♻️ Restore an Archive {: #restore-cli-steps }

**In the server's terminal**, where LibreFolio runs: in the container with Docker.

```bash
# 1. Check the archive on a copy, read the report, then type "restore" to confirm
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# 2. Restart LibreFolio: its next start applies the restore
docker compose restart librefolio

# 3. See how it went
docker compose exec librefolio python dev.py backup pending
```

- 🧪 Step 1 changes nothing yet: LibreFolio keeps running on its data, and the restore waits for the next start ([The Start After a Restore](next_start.md#next-start)).
- 🖥️ Host installation: `pipenv run ./dev.py backup restore <archive>`, then stop the whole server and [start it](../cli_tools/server.md#start-the-server) again: never one worker alone.
- ⚠️ Restart, never recreate the container: the checked copy waits in the [work folder](../filesystem.md#work-folder), inside the container. `docker compose down` or an `up -d` that recreates it loses the copy, and the start then records the restore as rolled back (`stage_missing`).
- ⏰ Restart within 24 hours: a confirmation older than that expires, and the start leaves the data as it is (`stage_expired`).
- ⏳ With LibreFolio up again, `backup pending` says `✅ The last restore was applied on …`. Before the restart, `backup pending --cancel` drops the restore waiting, with its checked copy.

---

## 🤖 In a Script {: #restore-cli-script }

- ✅ `--yes` confirms without asking.
- 🔐 A secure backup (`.lfbk`): `backup restore` asks the password before the check, or reads it with `--password-file` or `--password-stdin`, as `inspect` does ([Check a Backup](check.md#check-secure)). In a script, one of the two together with `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Check a Backup](check.md){ .lf-step-nav__prev }
[What Follows →](index.md#what-follows){ .lf-step-nav__next }
</nav>
