# 🏠 Backups: Moving and Troubleshooting

This page of the backup guide covers **moving** LibreFolio from one installation to another (from a hosting to a server of your own, or the other way round) and what to do **when something goes wrong** with a backup or a restore.

The rest of the guide starts on [Backup, Restore and Moving Your Instance](backup_restore/index.md).

---

## 🏠 Bring Your LibreFolio Home {: #bring-home }

An archive moves your LibreFolio from one installation to another. Two ways:

| Way | When | Where |
| --- | --- | --- |
| <span class="lf-recommended"></span>**Restore** (recommended) | The restore checks the archive on a copy before anything changes; with Docker it takes a secure backup (`.lfbk`) as it is | Settings › Administration › Backup, or `backup restore` ([Restore on This Installation](backup_restore/index.md#restore)) |
| **By hand** | The data folder of the destination is empty, or does not exist yet: unzip the zip there before the first start | Terminal of the destination server, [below](#by-hand) |

In both cases the destination runs the same version of LibreFolio or a newer one ([Never Backwards](#never-backwards)).

### ✋ By Hand: Unzip Before the First Start {: #by-hand }

Know this before you start:

- 🔎 **Nothing checks the archive first.** A damaged archive, or one from a newer LibreFolio, shows when the start fails, and some damage only later, when a page reads the data it touches. A restore checks it on a copy before anything changes.
- 🧪 To check it before you unzip it, use an installation of LibreFolio that **already runs**: [`backup inspect <archive>`](cli_backup/inspect.md#check-an-archive) compares each file with the manifest and, for a zip, writes nothing.
- 🧪 [`backup restore <archive> --dry-run`](cli_backup/dry_run.md#backup-restore-dry-run) makes the whole check of a restore, on a copy, in that installation's data folder: never point it at the empty folder you are about to fill.
- 📖 The steps for any installation, the host one included: [Use an Archive on Another Installation](cli_backup/other_installation.md#use-an-archive-on-another-installation).

The steps, with Docker Compose:

1. **Source server — Settings › Administration › Backup, or terminal.** Make a backup and bring it to the destination server ([Make a Backup](backup_restore/index.md#create)). If it is a clear backup, bring the `secrets/` folder of its data folder too: the archive does not hold it.

    Result: the archive (`.zip` or `.lfbk`) is on the destination server.

2. **Destination server — terminal, folder of `docker-compose.yml`.** The data folder `LibreFolio-data` must be empty, or not exist yet. If LibreFolio has already started on it, stop it (`docker compose down`) and move `LibreFolio-data` aside first.

    Result: no other data mixes with the archive's.

3. **Only for a secure backup (`.lfbk`) — terminal of an installation where LibreFolio's command line is available.** An `.lfbk` is not a zip: turn it into its zip with `backup decrypt`.

    ```bash
    # Host installation
    pipenv run ./dev.py backup decrypt librefolio-backup-20261015-121500.lfbk -o librefolio-backup-20261015-121500.zip

    # Docker, in a running LibreFolio container: the paths inside it, and the zip where the container's user can write
    docker compose exec librefolio python dev.py backup decrypt /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.lfbk -o /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.zip
    ```

    Result: the zip to unzip at step 4. Know this:

    - 🔓 The password is asked at the terminal, or read with `--password-file` or `--password-stdin`.
    - 🚫 An `-o` that already exists is refused, and nothing is written: the command never replaces a file.
    - 🔒 Only the owner reads the zip (`0600`): the user who ran the command, or with Docker the container's user.
    - 🗑️ The zip holds every user's data in clear: delete it once unzipped.
    - 🔑 If the backup holds the instance key, the command adds `🔑 It also holds the instance key: with it, every saved provider key can be read.`: whoever has that zip also reads the saved keys of the data providers.

4. **Destination server — terminal, folder of `docker-compose.yml`.** Unzip the zip into the data folder.

    ```bash
    # In the folder of docker-compose.yml, before the first start
    unzip librefolio-backup-20261015-121500.zip -d LibreFolio-data
    ```

    Result: `LibreFolio-data/` holds the archive's data. The `manifest.json` left there is harmless: you can delete it.

5. **Destination server — folder `LibreFolio-data/secrets/`.** Before the first start:

    - 🗝️ **Clear backup**: put the `secrets/` of the source server back into `LibreFolio-data/`, and the saved secrets stay readable. Without it, LibreFolio creates a new instance key the first time it needs one.
    - 🔐 **Secure backup that carries the key**: the zip already holds `secrets/instance.key`, and the saved keys of the data providers stay readable. Make the folder and the file private, or the start log has a warning («Startup Checks» in [Environment Variables](configuration_security/startup_checks.md#startup-checks)):

    ```bash
    chmod 700 LibreFolio-data/secrets
    chmod 600 LibreFolio-data/secrets/instance.key
    ```

    Result: the instance key is in place, and nothing in the start log is about it.

    !!! warning "⛔ The key of a backup, only on an empty data folder"

        Use the key of a backup only this way: on an empty data folder, on an installation that sets neither `LIBREFOLIO_INSTANCE_KEY` nor `LIBREFOLIO_INSTANCE_KEY_FILE`. A key set there wins over `secrets/instance.key`, and the saved keys of the data providers would stay unreadable.

        Never put it in place of a key already in use: what was saved with that key would become unreadable. To bring a secure backup to an installation that has its own key, restore it: the restore encrypts the saved keys again with that installation's key.

6. **Destination server — terminal, folder of `docker-compose.yml`.** First start, with the same image as the source or a newer one.

    ```bash
    docker compose up -d
    ```

    Result: the start applies the pending migrations by itself.

### ⛔ Never Backwards {: #never-backwards }

LibreFolio never takes a database back to an older version: use the version that made the archive, or a newer one. An older LibreFolio refuses an archive whose database holds a migration it does not know.

- 🏷️ `backup inspect` shows which version made the archive (`Made by LibreFolio <version>`); **Settings › About** shows the version of an instance.
- ❌ `backup restore` refuses such an archive with `revision_unknown`, before anything changes.
- 🛑 By hand, an older LibreFolio does not start on such data: the log has `Failed to apply database migrations`, and Docker keeps restarting the container. Stop it with `docker compose down`.

Update the receiving LibreFolio first ([Updating LibreFolio](../user/installation.md#updating)), then restore. With Docker, the `latest` image is the newest release.

---

## 🧯 When Something Goes Wrong {: #troubleshooting }

### 🔐 Making a Secure Backup {: #secure-problems }

| What you see | Why | What to do |
| --- | --- | --- |
| `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)` | `backup create --encrypt` without a terminal to ask on, such as in cron | Give the password with `--password-file` or `--password-stdin` ([From the Command Line](backup_restore/create_cli.md#command-line)) |
| `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: …)`, or in Settings › Administration › Backup *The password does not meet the rules of a backup's password.* | The rules are listed after `password_too_weak:`. In Settings, **Create backup** stays disabled until every rule is met | Choose a longer password that meets every rule. Nothing was written |
| `❌ The two passwords differ (password_mismatch)` | The second password typed at the terminal is not the first | Run the command again |
| `❌ password file: <path> does not exist (password_unreadable)`, or `cannot be read`, `is empty or blank`, `is not UTF-8 text` | `--password-file` cannot give the password | Fix the file: the password alone, in UTF-8. With Docker, the path inside the container, such as `/run/secrets/backup_password` |
| `⚠️ The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`, or in Settings › Administration › Backup *The instance key cannot be used: the backup was made without it, so the keys of the data providers must be entered again after a restore.* | `secrets/instance.key` is there, but damaged or out of reach. The backup is complete, without the key | Fix the key as the start log says («Startup Checks» in [Environment Variables](configuration_security/startup_checks.md#startup-checks)), then make a new secure backup |
| The same warning, and the start log says nothing about the key | The key is longer than the 4096 bytes a restore can read back (the key LibreFolio generates has 43 characters) | The key is too long to travel: keep a copy of `secrets/` with the backup, as for a clear backup |

If Settings could not read the rules of a backup's password from the server (`GET /api/v1/backup/instance/options`), its meter applies those of an account's password (8 characters); the server still refuses fewer than 12.

### 🧾 The Check Refuses the Archive {: #check-refused }

`backup restore`, with or without `--dry-run`, ends with a refusal and its code in parentheses, without changing anything. Settings › Administration › Backup refuses the same archives and says why on the card, without the code: *The archive is damaged.* for `archive_damaged`, for instance.

| Code | Why | What to do |
| --- | --- | --- |
| `revision_unknown` | The archive comes from a newer LibreFolio | Update this installation ([Never Backwards](#never-backwards)), then run the command again |
| `manifest_newer_format` | The archive format is newer than the one this LibreFolio reads | Update LibreFolio first |
| `checksum_mismatch`, `archive_damaged`, `missing_entry` | The archive is damaged, cut short or changed | `backup inspect` names the entries that differ. Copy the archive again from where you keep it, or use another one |
| `database_damaged` | The database fails SQLite's integrity check, SQLite cannot read its schema, or it holds text that is not UTF-8 | Copy the archive again, or use another one. Text that is not UTF-8 means another program wrote to the database (LibreFolio never does), or the archive was changed |
| `database_foreign_objects` | The database holds a trigger, a view or a virtual table, which LibreFolio never creates | The archive was not made by LibreFolio, or was changed after: use another backup |
| `not_a_backup` | Not an archive LibreFolio wrote, such as a data folder zipped by hand | Put such a copy back [by hand](#by-hand), into an empty data folder |
| `sealed_backup_needs_key` | A sealed nightly backup (`.tar`): its password is inside, encrypted for a key the check does not have | Restore it where its private key is: `backup restore <archive>.tar --identity-file <key file>` ([Sealed Backups](backup_sealed.md#sealed)), or [open it by hand](backup_sealed.md#sealed-by-hand) |
| `sealed_no_identity`, `sealed_identity_invalid`, `sealed_tar_invalid`, `sealed_manifest_invalid`, `sealed_password_invalid` | A [sealed backup](backup_sealed.md#sealed) given with `--identity-file` that does not open | See [Making or Opening a Sealed Backup](#sealed-problems) |
| `no_space` | The copy needs more free space than the disk of the data folder has, or a secure backup more than the disk of the [work folder](filesystem.md#work-folder) has to decrypt it | Free some space: on the disk of the data folder the archive unpacked, plus twice its database, plus 64 MB; for a secure backup, on the disk of the work folder, the size of its `.lfbk` plus 64 MB |
| `archive_unreadable` | The archive cannot be opened, most often because the server's user cannot read it | With Docker and the official image, `sudo chown 1000:1000 <archive>` on the host gives it to that user |
| `restore_already_pending` | Another restore waits for the next start | Restart LibreFolio to apply it, or cancel it with `backup pending --cancel` or **Cancel the restore** in Settings › Administration › Backup |
| `wrong_password` | The password does not open the secure backup: not the one it was made with, or the start of the file was changed. Settings asks for it again ([its row](#restore-settings-problems)) | Type it again as it was chosen, upper and lower case included. If it is right, copy the file again from where you keep it |
| `password_required` | A secure backup, and no password: the command had no terminal to ask on, and neither `--password-file` nor `--password-stdin` | Run the command at a terminal, or give the password with one of the two options |
| `envelope_damaged` | The secure backup is damaged, cut short, or changed after it was made | Copy it again from where you keep it, or use another one: LibreFolio reads no part of a damaged `.lfbk` |
| `envelope_unsupported` | The secure backup comes from a newer LibreFolio, or asks for settings this one does not accept | Update this installation first ([Never Backwards](#never-backwards)), then run the command again |

Three of these codes have their own message on the card of Settings › Administration › Backup:

| Code | The card says |
| --- | --- |
| `database_damaged` | *The backup's database is damaged: it cannot be restored.* |
| `database_foreign_objects` | *The backup's database holds triggers, views or other objects LibreFolio never creates: it was not made by LibreFolio, or it was changed, and it cannot be restored.* |
| `sealed_backup_needs_key` | *This is a sealed backup of a hosting panel: its password is encrypted for the provider's key. Extract backup.lfbk, open password.age with age, then restore backup.lfbk with that password.* |

Two more messages:

- `❌ No file at <path>`: with Docker, give the path inside the container, `/app/backend/data/prod-docker/…`.
- `❌ The backup has no active administrator: after a restore nobody could manage the instance`, or the same in the report of Settings › Administration › Backup, whose confirmation stays disabled: on the installation the backup comes from, make an active account administrator, then make a new backup.

Every code: [Refusals: What the Codes Mean](cli_backup/dry_run.md#dry-run-refusals).

Two notices let the restore go on, but read them before you confirm:

- 🔑 *Your account is not among the administrators of this backup: after the restart you cannot sign in with it.*, in red, only in Settings › Administration › Backup. After the restore you sign in with an administrator of the backup, with the password it had then: make sure you know one, or use another backup.
- ⚖️ `⚠️ Ledger totals differ from the backup's (<n> lines):`, or *Ledger totals differ from the backup's on 2 lines:* in Settings. A broker's cash or a position's quantity on the up-to-date copy is not what the backup recorded: transactions were lost, added or changed in between, by a migration that corrects data for instance.

    The notice never blocks the restore: whether you confirm is up to you. Compare the lines that follow with the instance the backup comes from ([how to read them](cli_backup/dry_run.md#dry-run-ledger)).

### 🔏 Making or Opening a Sealed Backup {: #sealed-problems }

To make one, with `backup create --sealed` or `--recipient`: nothing is written, and the command exits with `1`.

| What you see | Why | What to do |
| --- | --- | --- |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS is not set: give the recipients there, or with --recipient age1…` | `--sealed` did not find the variable: not in `.env`, or the container was not recreated after it was added | Set it ([Seal Every Backup](backup_sealed.md#sealed-recipients)), then `docker compose up -d`, or run the command from the project folder with `pipenv run`, which reads `.env` |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: item 2 is not an age recipient: expected age1… as age-keygen prints it (BACKUP_RECIPIENTS_INVALID)` | The variable holds something other than an `age1…` key: a private key, an SSH key, a comma too many | Write the public keys only, as `keygen` or `age-keygen -y` prints them. The **Security** tab says the same (`backup.recipients`) |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: expected at most 2 recipients, comma-separated (BACKUP_RECIPIENTS_TOO_MANY)` | More than two keys | Keep one or two public keys |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: item 2 repeats an earlier recipient (BACKUP_RECIPIENTS_DUPLICATE)` | The same key twice | Keep each key once |
| `❌ A --recipient is not an age recipient: expected age1…, as keygen or age-keygen prints it`, `❌ The same recipient is given twice`, `❌ At most 2 recipients: --recipient twice, while a key is being changed` | The same rules, for `--recipient` | Give one or two different public keys |
| `❌ A sealed backup draws a password of its own: --sealed and --recipient go without --encrypt, --password-file or --password-stdin` | A sealed backup has no password to give | Drop the password options |
| `❌ --sealed reads the recipients from LIBREFOLIO_BACKUP_RECIPIENTS: give them there or with --recipient, not both` | `--sealed` and `--recipient` together | Keep one of the two |
| `❌ <path> already exists: a key file is never written over` | `backup keygen` never replaces a key: the old one may still open backups | Choose another file name, or move the old file away first if you are sure no backup needs it |

To open one, with `--identity-file`: the command changes nothing and exits with `1`. It reads the key file first, then the `.tar`.

| What you see | Why | What to do |
| --- | --- | --- |
| `(sealed_backup_needs_key)` | A `.tar` given without `--identity-file`, on the command line or in Settings › Administration › Backup | Give the key file, or [open it by hand](backup_sealed.md#sealed-by-hand) and restore `backup.lfbk` with its password |
| `❌ --identity-file opens a sealed backup (.tar) only: <path> is not one` | A `.zip` or an `.lfbk` given with `--identity-file` | Drop `--identity-file`: those archives open as usual |
| `❌ The key file cannot be read (sealed_identity_invalid)`, `Line 3 of the key file is not an age key`, `The key file holds no age key` | Not a private key: the public key alone, a key copied with a missing character, or a file the command cannot read | Give the file `keygen` or `age-keygen` wrote, with its `AGE-SECRET-KEY-1…` line. Comments (`#`) and blank lines may stay |
| `❌ None of the keys given opens the password of this backup (sealed_no_identity)` | The backup was sealed for another key: an older one, before a [change of key](backup_sealed.md#sealed-rotation) | Compare its `recipients` (`tar xOf <archive>.tar manifest.json`) with the `# public key:` line of your key files, and give the matching one |
| `(sealed_tar_invalid)`, such as `The archive is cut short` or `The archive does not hold manifest.json, password.age and backup.lfbk, in this order` | Not the `.tar` LibreFolio wrote: cut short by a copy, rebuilt by hand with `tar cf`, or not a sealed backup | Copy the original again from where you keep it, or use another night's backup |
| `(sealed_manifest_invalid)`, such as `The manifest does not describe backup.lfbk: its size or SHA-256 differs` | `manifest.json` or `backup.lfbk` was changed | The copy is damaged: use another one |
| `(sealed_password_invalid)` | The key opened `password.age`, but what it holds is not a password LibreFolio wrote | Not a LibreFolio backup, or changed: use another copy |
| `❌ The password does not open this backup (wrong_password)` | The key opened the password, but that password does not open `backup.lfbk`: the two files come from different backups, or one was changed | Use another copy, kept whole as LibreFolio wrote it |
| `(envelope_damaged)`, during the check or the restore | A byte of `backup.lfbk` was changed after the backup was made: the password was right | Use another copy: LibreFolio reads no part of a damaged `.lfbk` |

### 🔁 The Restore Does Not Go Through {: #restart-problems }

| What you see | Why | What to do |
| --- | --- | --- |
| `backup pending` says `The state of the restore cannot be read`, `(restore_state_unreadable: io)` | The file system refuses `.restore/restore.json`: permissions | Run the command `backup pending` prints, which gives `.restore/` back to the user that runs LibreFolio, then check again |
| The same, with `not_a_file` or `invalid` | A link or a folder stands where `.restore/restore.json` should be, or it holds content LibreFolio did not write. A restore may have stopped half way | Stop LibreFolio and run `backup pending --recover previous`: it sets the state aside and moves no data. If the restore had begun, the data of before is in the backup **Before a restore** of the list: restore it. Then start LibreFolio ([An Unreadable Restore State](cli_backup/pending.md#backup-pending-unreadable)) |
| LibreFolio does not start after an update, exit status `78` | The update came while a restore was being applied | Start the version you used before, once, then update again ([Exit Status](configuration_security/shutdown.md#exit-78)) |
| `backup pending` ends with `(server_running)` | At the last start, another server process served the data folder: a worker restarted on its own, or a second server | Restart the whole server, never one worker, and run one server per data folder |
| `backup pending` ends with `(other_data_directory)` | The server found its data folder under a path other than the one the restore was confirmed for, such as a copy of the data folder | `backup pending --cancel`, or **Cancel the restore** in Settings › Administration › Backup, then restore the archive again: with `backup restore`, where the server runs |
| `backup pending` ends with `(backup_running)` | A backup was running at the last start | Nothing: the next start applies the restore |
| The restore waits, `"waiting":"no_space"` in `backup pending --json` | The disk of the data had no room for the safety backup at the last start | `backup pending` says how much to free, or which kept backups to allow deleting: [No Room for the Safety Backup](cli_backup/pending.md#pending-no-space). The [restore card](backup_restore/restore_app.md#restore-waiting-room) says it too |
| `backup pending` says the restore was rolled back, `(first_start_failed)` | The first start on the restored data did not complete | The data is as it was. The log of that start has the cause: fix it, then restore the archive again |
| … rolled back, `(swap_interrupted)` | The start that applied the restore was interrupted, and the next one put the data back from the safety backup | Restore the archive again |
| … rolled back, `(swap_failed)` | The safety backup could not be made, or a folder could not be put in place: the log of that start says which | Make `sqlite/`, `custom-uploads/`, `broker_reports/` and `scenario_catalog/` real folders of the data folder, neither links nor separate mounts, holding only LibreFolio's files, then restore the archive again. If the database cannot be copied: [A Damaged Database](backup_restore/damaged_database.md#damaged-aside) |
| … rolled back, `(stage_missing)` | The checked copy was gone or changed: a container recreated, or a reboot that emptied the [work folder](filesystem.md#work-folder) | Restore the archive again, and restart without recreating the container |
| … rolled back, `(stage_expired)` | No start applied it within 24 hours of its confirmation: LibreFolio was not restarted, or each start left it waiting. The data was not touched | Restore the archive again |
| `backup pending` says the restore cancelled itself, `(allowed_backups_not_enough)` | The backups you allowed deleting were not enough for the safety backup, or one could not be deleted. The data was not touched | Delete the backups the command lists, or free the space it names, then restore the archive again ([When the Safety Backup Has No Room](backup_restore/next_start.md#safety-room)) |
| A start stops, and its log says another server applied the restore or serves the data folder | Two LibreFolio servers use the same data folder | Stop the other one, then start LibreFolio again: `backup pending` will tell whether the restore was kept |
| LibreFolio does not start, and its log has `The data could not be put back from the safety backup` | Putting the former data back failed too, on a disk or permission error, or a safety backup changed on disk | Fix the cause the log gives: every start tries again |
| `Failed to apply database migrations` after an unzip by hand | An archive from a newer LibreFolio, or a migration that fails: the log has the error | For a newer archive, `docker compose down`, then use the version that made it or a newer one ([Never Backwards](#never-backwards)) |

On a managed instance, a restore that was rolled back can leave the instance closed, if the owner has no account in the data of now. [`backup pending`](cli_backup/pending.md#backup-pending) says what to do.

While the state of the restore cannot be read, no checked copy is removed.

### 🖱️ What Settings › Administration › Backup Says {: #restore-settings-problems }

The restart window gives in words the reason that `backup pending` gives as a code: the [table of the words](#settings-after-restart) says which one, and the row of that code in [The Restore Does Not Go Through](#restart-problems) says what to do.

On the card, **Try again** reads the state of the restore again; to send an archive again, choose it again. The messages come in three moments: after **Restore and restart**, while [sending an archive](#settings-sending), and while [confirming, cancelling or restarting](#settings-confirm).

Many messages end with *the server's log has the cause*. The log line gives the error and the system's reason, most often the owner or the permissions of `.restore/`, a read-only disk or a disk error: give `.restore/` back to the user that runs LibreFolio, or fix what the line names.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-rolled-back" alt="The window that covers the page after a restore that was rolled back, with the reason and the Back to Backup button"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔄 Settings: After Restore and Restart {: #settings-after-restart }

| What you see | Why | What to do |
| --- | --- | --- |
| The sign-in page, with no message | The restore worked and ended every session (but see the next row) | Sign in with an administrator of the backup, with the password the account had then. If nobody remembers it: [After a Restore](#after-restore) |
| The sign-in page, but once signed in the data is as before | LibreFolio runs without `JWT_SECRET` ([Keep Users Signed In After a Restart](index.md#session-persistence)), so every start signs everyone out, even when the restore did not go through. The page could not read the outcome | The accounts and passwords of before still sign in. Open **Settings › Administration › Backup**: the card gives the reason; see its row below |
| *LibreFolio has not come back yet. If nothing starts it again by itself, start it yourself: the restore is applied at that start.* | No answer for a minute: a server started with uvicorn directly stopped, or the first start failed, and nothing started LibreFolio again ([Who Starts LibreFolio Again](backup_restore/next_start.md#supervisors)); or its start is slow, as for a large safety backup | If it is stopped, start it: `docker compose up -d`, or [start the server](cli_tools/server.md#start-the-server) on a host installation. The page goes on once LibreFolio answers |
| *LibreFolio has not stopped. If it does not restart by itself, restart it yourself: the restore is applied at that start.*, with **Back to Backup** | A minute later, the request has not stopped the server: the restore still waits for the next start, and `backup pending` shows it waiting | Restart LibreFolio: `docker compose restart librefolio`, or stop the whole server and [start it](cli_tools/server.md#start-the-server); the page goes on by itself. Or **Back to Backup**, which shows the restore waiting |
| **The restore did not go through**, with *The data is as it was before: …*, or *… put back from the safety backup made before the restore* | The restore was rolled back: `first_start_failed`, `swap_interrupted`, `swap_failed`, `stage_missing`, `stage_expired` or `allowed_backups_not_enough`, in words | What the row of that code says. **Back to Backup** shows when the last restore was rolled back and why |
| **The restore is still waiting**, with *LibreFolio restarted, but the restore was not applied.* and the reason | A start left the restore waiting: `backup_running`, `other_data_directory`, `server_running` or `no_space`, in words | What the row of that code says. **Back to Backup** shows the restore waiting |

The page could not read the outcome when it was reloaded, after more than an hour of waiting, or when LibreFolio was restarted from the command line rather than from the page. The card then says *The last restore was rolled back on …*, or shows the restore waiting, with the reason.

A restore that waits shows **Restart now and restore** and **Cancel the restore** on the card. The words of each code:

| Code | In the window |
| --- | --- |
| `first_start_failed` | *the first start after it did not complete* |
| `swap_interrupted` | *the start that applied it was interrupted* |
| `swap_failed` | *its safety backup could not be made, or its folders could not be put in place* |
| `stage_missing` | *its checked copy was gone* |
| `stage_expired` | *it expired 24 hours after its confirmation, before any start applied it, and the data was not touched* |
| `allowed_backups_not_enough` | *the backups you allowed were not enough to make room for the safety backup…* |
| `allowed_backups_not_enough`, when a backup could not be deleted | *1 of the backups you allowed could not be deleted, so there was no room for the safety backup…* |
| `backup_running` | *At the last start a backup was running…* |
| `other_data_directory` | *It was confirmed for another data directory…* |
| `server_running` | *At the last start another LibreFolio process was serving the data…* |
| `no_space` | What the restore needs now, as [on the card](backup_restore/restore_app.md#restore-waiting-room): room to free, a restart, or your permission |

### 📤 Settings: Sending an Archive {: #settings-sending }

| What you see | Why | What to do |
| --- | --- | --- |
| *The archive is larger than this LibreFolio accepts (500 MB).* | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` limits the archives uploaded for a restore (`backup_too_large`) | Raise it, or set it to `0`, then restart ([The Upload Limit of a Restore](backup_restore/restore_limits.md#restore-upload-limit)). Or restore from the command line, which has no upload limit |
| *Unpacked, the archive is larger than this LibreFolio accepts for a restore.* | The sizes the manifest declares, added up, exceed `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` (`unpacked_too_large`). Nothing was unpacked | Raise it, set it to `0` or remove it, then restart ([same page](backup_restore/restore_limits.md#restore-upload-limit)). Or restore from the command line with `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` in front of `backup restore` |
| *LibreFolio cannot read its restore limit right now: try again later.* | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` is not a whole number of megabytes (`backup_restore_unavailable`): no check starts, and the archive stays on the server. The log has an error from the start | Write a whole number, `0` for no limit, or remove it, then restart; the **Security** tab of Settings › Administration names it (`backup.restore_limit`). Then choose the archive again |
| *A proxy in front of LibreFolio refused an archive this large: ask whoever runs it to accept larger uploads, or restore from the command line.* | The proxy answered *too large* (HTTP 413). Nginx takes only 1 MB by default | Let the proxy take archives as large as yours, with `client_max_body_size` in Nginx ([The Upload Limit of a Restore](backup_restore/restore_limits.md#restore-upload-limit)), or restore from the command line |
| *The server does not answer: check the connection and try again.* or *The server answered with an error: the server's log has the cause.*, and the log of LibreFolio has nothing about it | A proxy in front of LibreFolio dropped the connection or answered otherwise | As the row above |
| *Not enough free space on the server for this archive.*, while sending | The disk of the [work folder](filesystem.md#work-folder), where the archive is received, or a quota, is full (`backup_no_space`). Nothing of the archive is kept; a network file system or a quota may report it only at the end of the file | Free some space on that disk, or point `LIBREFOLIO_WORK_DIR` to a larger one, then choose the archive again |
| *Not enough free space on the server to check the archive.* | The disk or a quota is full when the check starts (the archive stays on the server), or while the check makes its copy (`no_space`) | Free as much space as the `no_space` row of [The Check Refuses the Archive](#check-refused) says, then choose the archive again |
| *The copy could not be written: the server's log has the cause.* | The check did not start, or did not write its copy, for a reason other than space (`stage_failed`), such as the permissions of a folder of `.restore/`. Log: `A check of a backup archive could not start` | Fix the cause the log gives, then choose the archive again |
| The card refuses the archive, for instance *This file is not a LibreFolio backup.*, *The archive is damaged.* or *The secure backup is damaged or was changed: it cannot be opened.* | The check refused it, as `backup restore` does | See its code in [The Check Refuses the Archive](#check-refused) |
| The card asks for the password of a secure backup again: *Wrong password, or the file was changed: type the password again.* | The password does not open the backup (`wrong_password`) | Type it again: the archive stays on the server and is not sent again. If the password is right, the file was changed: **Cancel**, then choose a good copy with **Choose an archive…** |

There is no upload or unpacked-size limit unless someone set one.

### ✅ Settings: Confirming, Cancelling, Restarting {: #settings-confirm }

| What you see | Why | What to do |
| --- | --- | --- |
| *Not enough free space on the server for this archive.*, after **Restore and restart** | The disk or a quota is full (`backup_no_space`): nothing is confirmed and the checked copy stays. Log: `A restore could not be confirmed: not enough free space` | Free some space, then **Try again**: the report comes back, and **Restore and restart** confirms again |
| *The list of backups changed while you were reading it, so nothing was confirmed.…*, after **Restore and restart** | One of the backups you allowed deleting is gone or can no longer be deleted, or the disk filled up meanwhile and they are no longer enough (`backups_not_removable`) | **Try again**: the report comes back with the list of now |
| *The list of backups changed while you were reading it, so LibreFolio did not restart.…*, after **Restart now and restore** | As above, for a restore that waits (`backups_not_removable`): it still waits | Read the list again, tick the box, then restart |
| *The restore could not be confirmed: the server's log has the cause. Nothing changed.*, after **Restore and restart** | The confirmation was not written, for a reason other than space (`restore_confirm_failed`). Log: `A restore could not be confirmed`. The checked copy stays | Fix the cause, then **Try again** and **Restore and restart** |
| *The restore could not be cancelled: the server's log has the cause. It still waits for the next start.*, after **Cancel the restore** | Its state in `.restore/` could not be locked or removed (`restore_cancel_failed`). Log: `A pending restore could not be cancelled` | Fix the cause, then **Cancel the restore** again, on the same card, which still shows the restore waiting: until then, the next start applies the restore |
| The restore is cancelled, but the log has the warning `The copy of a cancelled restore could not be removed: it goes when its check expires` | The copy could not be removed. This is no failure: the restore is cancelled | Nothing: the first start once its check is 24 hours old removes it |
| *LibreFolio could not be restarted: the server's log has the cause. The restore still waits for the next start.*, after **Restore and restart** or **Restart now and restore** | The ticket with which the page reads the outcome was not written (`restore_restart_failed`): a full disk, or the owner or permissions of `.restore/`. LibreFolio was not stopped. Log: `The ticket of the restore's outcome could not be written: no restart`. The restore is confirmed | Fix the cause, then **Restart now and restore**, or `docker compose restart librefolio`: its start applies the restore |
| *The state of the restore cannot be read: the server's log has the cause. A restore may still wait for the next start.* | The state in `.restore/` cannot be read (`restore_state_unreadable`): owner or permissions, such as files written by `root`, or a disk error | Give `.restore/` and its files back to the user that runs LibreFolio, readable by it, then **Try again** |

??? info "An unreadable restore state"

    Whether a restore waits is not known: confirming another restore is refused, and a start that does not read the state leaves it as it is and applies nothing. `backup pending` says the same, with the system's reason.

    With Docker, each start of the container gives the data folder back to the user that runs LibreFolio before it reads the state, so a waiting restore is applied at that start. Permissions changed with `chmod` stay as they are.

While making a backup, on the card **Back up the instance**:

| What you see | Why | What to do |
| --- | --- | --- |
| *Not enough free space on the server for the backup.*, on the card **Back up the instance** | The disk or a quota is full (`backup_no_space`) as the backup starts or while it runs: it is built in the [work folder](filesystem.md#work-folder), then moved to `backups/` | Free some space on the disk that lacks it, then **Try again**. How much space a backup needs, and where: [The Space a Backup Needs](backup_restore/space.md#backup-space) |
| *The backup failed: the database is damaged…*, on the card **Back up the instance** | Part of the database file cannot be read (`backup_database_damaged`): no copy of it can be made | Follow [A Damaged Database](backup_restore/damaged_database.md#damaged-database) before anything else |

### 🔑 After a Restore {: #after-restore }

| What happens | What to do |
| --- | --- |
| Nobody remembers the password an administrator had in the backup | Whoever runs the server sets a new one with `user reset`, or creates a reset link with `user reset-link` ([Reset a Password or Lock an Account](users/command_line/reset_lock.md#reset-a-password-or-lock-an-account)) |
| The sign-in page answers that an account is disabled: it was waiting for its email verification | An administrator clicks **Reactivate** on its row ([What Each Action Does](users/accounts.md#actions)), or deletes it so that its owner signs up again ([Delete an Account](users/delete.md#delete)) |
| A link sent before the restore no longer works | Send a new invitation or a new password-reset link ([Users & Invitations](users/index.md)) |
| A secret plugin setting is reported as set but unreadable, as the report of the check announced (*… cannot be read with this instance's key: enter them again after the restore.*) | If you still have the old key, put it back in place before anyone enters a secret again. Otherwise each user enters the setting again in **Settings › Plugins** ([What Follows](backup_restore/index.md#what-follows)) |
| After a move, no email is sent | Set the email variables on this installation, then restart ([Email](email/index.md)) |

A secret setting is unreadable when the backup had no key able to read it: a clear backup, or a secure one whose instance had a key set in its environment, or could not use its own.

If the start log says that the key of this installation cannot be used, fix that first («Startup Checks» in [Environment Variables](configuration_security/startup_checks.md#startup-checks)).

---

## 🔗 Related

- 📄 **[Backup, Restore and Moving Your Instance](backup_restore/index.md)** — What a Backup Holds, Make a Backup, Secure Backups, …
- 📄 **[Backups: Sealed Backups](backup_sealed.md)** — Sealed Backups: a Key Instead of a Password
