# 💾 CLI Admin Tools: Backups

`dev.py backup` makes, checks and restores the archives of the instance from a terminal: one page per command below. The rest of the command guide starts on [Command-Line Tools](../cli_tools/index.md).

!!! tip "🖱️ Prefer buttons to commands?"

    A backup, and its restore, can be made from the app: **Settings › Administration › Backup**. See the [quick start](../backup_restore/index.md#quick-start). The command line is for what the app does not do, such as backups that run on a schedule.

---

## 💾 Back Up the Instance {: #backup }

`backup create` puts the whole instance in one zip, with the server running: database, uploaded files, broker reports, stress scenarios. To copy the data directory by hand, see [Backup](../filesystem.md#backup).

| Task | Command | Page |
| --- | --- | --- |
| Create an archive | `backup create` | [Create an Archive](create.md#create-an-archive) |
| Encrypt it with a password, or turn it back into its zip | `backup create --encrypt`, `backup decrypt` | [A Secure Archive](secure.md#backup-secure) |
| Seal it for a key of yours, for backups that run on their own | `backup keygen`, `backup create --sealed` | [A Sealed Archive](sealed.md#backup-sealed) |
| Check an archive and see what it holds | `backup inspect` | [Check an Archive](inspect.md#check-an-archive) |
| Try a restore on a copy, instance untouched | `backup restore --dry-run` | [Try a Restore on a Copy](dry_run.md#backup-restore-dry-run) |
| Restore: LibreFolio restarts to apply it | `backup restore` | [Restore an Archive](restore.md#backup-restore) |
| Restore with the instance key of another installation | `backup restore --instance-key-file` | [Another Installation's Key](instance_key.md#backup-restore-instance-key) |
| Follow or cancel a restore | `backup pending` | [Follow or Cancel a Restore](pending.md#backup-pending) |
| Read the state of a restore from a script | `backup pending --json`, `--recover` | [Restore State for Scripts](pending_scripts.md#backup-pending-json) |
| Start another installation by hand on an archive | — | [Use an Archive Elsewhere](other_installation.md#use-an-archive-on-another-installation) |

---

## 📍 Where the Commands Run {: #where }

| Installation | Where | Command |
| --- | --- | --- |
| Host | Terminal of the server, LibreFolio folder | `pipenv run ./dev.py backup …` |
| Docker | Terminal of the server, folder of `docker-compose.yml`: the command runs inside the container | `docker compose exec librefolio python dev.py backup …`, with the container's paths: [Back Up with Docker](docker.md#backup-docker) |
| A computer of yours | `backup keygen`, and opening a sealed archive where the private key is | [A Sealed Archive](sealed.md#backup-sealed) |

- 📁 A relative path (`-o`, archives, password files) starts at the project root, wherever you run the command from: prefer absolute paths.
- 🧪 `backup --test-db create` backs up the test data directory: a development option.

---

## 🔗 Related

- 📄 **[Command-Line Tools](../cli_tools/index.md)** — Start the Server, Manage Users, Maintain the Database, …
- 💾 **[Backup, Restore and Moving Your Instance](../backup_restore/index.md)** — The same backups from the app, and what to do with them
