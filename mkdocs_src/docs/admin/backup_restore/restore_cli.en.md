# ⌨️ Restore from the Command Line {: #restore-command }

`backup restore` runs the same check as the app, shows the same report and asks you to confirm. Then LibreFolio restarts to apply the restore, and the command says how it ended. Every option and message: [Restore an Archive](../cli_backup/restore.md#backup-restore) and [Follow or Cancel a Restore](../cli_backup/pending.md#backup-pending) in CLI Admin Tools: Backups.

---

## ♻️ Restore an Archive {: #restore-cli-steps }

**In the server's terminal**, where LibreFolio runs: in the container with Docker.

```bash
# Check the archive on a copy, read the report, then type "restore": LibreFolio restarts and applies it
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🧪 Until you type `restore`, nothing changes: LibreFolio keeps running on its data.
- 🧹 If the safety backup may need the room of backups kept on the server, the command lists them and asks you to type `delete` first ([`--allow-removing-backups`](../cli_backup/restore.md#restore-allow)).
- 🛑 Then everybody is stopped for the time of the restart, and signs in again ([The Start After a Restore](next_start.md#next-start)).
- 🏁 The command waits for the outcome, five minutes at most: `✅ The restore was applied`, or why it was not ([How It Ends](../cli_backup/restore.md#restore-outcomes)). `backup pending` says it again whenever you need it.
- 🖥️ Host installation: `pipenv run ./dev.py backup restore <archive>`.
- ⏹️ With LibreFolio stopped, the restore waits for its next start, 24 hours at most: after that the start leaves the data as it is (`stage_expired`). Meanwhile `backup pending --cancel` drops it.
- ⚠️ Never recreate the container while a restore waits: the checked copy is in the [work folder](../filesystem.md#work-folder), inside it. `docker compose down` or an `up -d` that recreates it loses the copy, and the start records the restore as rolled back (`stage_missing`).

---

## 🤖 In a Script {: #restore-cli-script }

- ✅ `--yes` confirms without asking: LibreFolio restarts at once, for everybody. The [exit code](../cli_backup/restore.md#restore-outcomes) says how it ended.
- 🧹 `--yes` alone never allows deleting backups: when the safety backup surely needs their room, nothing is restored; when it only may, the restore goes on and waits if the room is not enough. Add [`--allow-removing-backups`](../cli_backup/restore.md#restore-allow) to allow it.
- 🔐 A secure backup (`.lfbk`): `backup restore` asks the password before the check, or reads it with `--password-file` or `--password-stdin`, as `inspect` does ([Check a Backup](check.md#check-secure)). In a script, one of the two together with `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Check a Backup](check.md){ .lf-step-nav__prev }
[What Follows →](index.md#what-follows){ .lf-step-nav__next }
</nav>
