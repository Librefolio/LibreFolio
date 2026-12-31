# 🧪 Try a Restore on a Copy {: #backup-restore-dry-run }

**Where: terminal of the server, LibreFolio folder** (Docker: [inside the container](docker.md#backup-docker)). It works on any installation with a data directory, a new one included: it never uses the instance's database, and the server can keep running.

```bash
# Check an archive for a restore, on a copy: the instance stays as it is
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --dry-run
```

Result: the archive is unpacked into a copy, `jobs/stage-<id>/` in the [work folder](../filesystem.md#work-folder), brought up to date and checked. Then the report says what a restore would do, and the copy is removed.

```mermaid
flowchart LR
    A["Archive"] --> D{"Secure?"}
    D -- yes --> P["Decrypt<br/>with the password"]
    D -- no --> C
    P --> C["Check entries<br/>and space"]
    C --> U["Unpack<br/>into the copy"]
    U --> R{"Revision"}
    R -- same --> V
    R -- older --> M["Upgrade<br/>the copy"]
    M --> V["Verify database,<br/>administrators,<br/>secrets, space"]
    V --> O["Report"]
    O --> X["Copy removed"]
    R -- unknown --> F["Refused<br/>with a code"]
    C -. refused .-> F
    U -. refused .-> F
    V -. blocked .-> F
```

The diagram's dotted arrows are the reason a dry run is safe: whatever stops the check, it stops on the copy, and the instance is never touched.

- ✅ It ends with `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.`, exit code `0`.
- ❌ Exit code `1` when the archive is refused or the restore blocked: one line with a code in parentheses, such as `❌ The file is not a LibreFolio backup (not_a_backup)`. Nothing of the copy is left ([the codes](#dry-run-refusals)).
- ♻️ Without `--dry-run`, the same check is the first half of a restore: [Restore an Archive](restore.md#backup-restore).
- 🔐 A [secure archive](secure.md#backup-secure) asks the password first, as `inspect` does, and is decrypted into the work folder as `jobs/check-<id>/archive.zip`, removed once unpacked.
- 🧹 A check interrupted abruptly leaves that archive, or its part `archive.zip.part`: the next start of LibreFolio removes it.

---

## 🔎 What It Checks {: #dry-run-checks }

Seven steps, stopping at the first one that refuses the archive. The terminal shows the phase: `… decrypting` for a secure archive, `… checking`, `… unpacking`, `… upgrading`, `… verifying`.

1. **A LibreFolio archive**, with its `manifest.json`: a data directory zipped by hand is not one. Before a byte is written, every entry is listed by the manifest (or announced, for the instance key) and has the manifest's size.
    - Each entry is a plain file: not a folder, a link or an encrypted entry.
    - Each name is unique, even ignoring upper and lower case.
    - The whole fits in the free space.
2. **Unpacked**: every entry goes into a new file of the copy, never through a link nor over another file, and its SHA-256 is compared with the manifest. The schema of the database is read without running any of it: a trigger, a view or a virtual table, which LibreFolio never creates, refuses the archive (`database_foreign_objects`).
3. **The revision decides**: the migration (Alembic) revision, from the manifest and confirmed by the database.
    - the same as this LibreFolio's: restored as it is;
    - older: the copy is upgraded to this LibreFolio's revision, in a separate process, stopped after an hour;
    - unknown, most likely newer: `revision_unknown`. Update LibreFolio first: a database is never downgraded.

    Then the [post-migration fixes](../cli_tools/post_migration_fixes.md#post-migration-fixes) run on the copy, as at every start.

4. **Checked before and after**: before the upgrade, the copy passes SQLite's integrity check, holds exactly the rows the manifest counted, and no text that is not UTF-8 (LibreFolio writes none, and the server could not read it). After the upgrade, it passes the integrity check again.
    - Rows changed by a migration and broken references (foreign keys), kept as they are, are warnings, not refusals.
5. **Administrators**: without an active administrator in the backup, the restore is blocked: nobody could manage the instance afterwards.
6. **Saved secrets**: the instance keeps its own [instance key](../configuration_secrets/instance_key.md#instance-key). The saved plugin secrets, such as the API key of a data source, are re-encrypted on the copy with it when their key is known:
    - the archive holds the key that encrypted them, or
    - you give it with `--instance-key-file` ([The Instance Key of Another Installation](instance_key.md#backup-restore-instance-key)).

    The others are counted, to enter again after the restore. A copy without secrets does not even read this instance's key.

7. **Space limit**: when the instance has a space limit and the data after the restore (the copy's database and files, plus what stays) would pass it, the restore is blocked. Raise the limit for the command with `LIBREFOLIO_STORAGE_LIMIT_MB` (`0` for no limit), or in **Files › Advanced**. With a limit or without one, the restore is also blocked when its start would leave less than 64 MB free on the disk of the data: that start writes the safety backup of the data of now and, with the work folder on another disk, the restored data copied in ([The Disk Reserve](../backup_restore/space.md#disk-reserve)).

---

## 📋 The Report: What Each Line Means {: #dry-run-report }

- 📦 Who made the archive and when (`Made by LibreFolio <version> (<how>) on <date> UTC`), and what a restore does with the database: `this LibreFolio's own: restored as it is`, or `upgraded on the copy to <revision> (<n> migrations)`, then each migration with the first line of its description.
- 🩹 The post-migration fixes that changed something on the copy, if any.
- 🔢 Rows, tables and size of the database, then the tables whose rows changed with the upgrade, as `<table> (<before> → <after>)`, with `—` for a table that did not exist.
- 📁 Number and size of the files, and `Secure backup: decrypted with its password` for a secure archive.
- 🗝️ The instance key: `Instance key: included` or `Instance key: not included`, or `Instance key: not included; given with --instance-key-file` with that option.
- 🔑 The saved keys of the data providers: `Saved provider keys: <n> re-encrypted with this instance's key`. Those the archive's key, or the key given, did not read, or all of them when there is no key: `⚠️ <n> saved provider keys cannot be read with this instance's key: enter them again after the restore`.
- 👑 The administrators, and what a restore will mean for everyone: `After a restore you sign in with one of them, with the password of then; every session open now ends.` and `Invitations and links sent before the restore will have expired: send them again if needed.`

### ⚖️ The Ledger's Control Totals {: #dry-run-ledger }

The cash of every broker in each currency and the quantity of every position, from the transactions alone, with no price, exchange rate, cost or date. They are recorded in the manifest at creation, and read again on the copy once it is up to date. A difference is a warning, never a refusal: a migration may correct data.

| Line | Meaning |
| --- | --- |
| `Ledger totals: the same as when the backup was made` | Nothing changed |
| `⚠️ Ledger totals differ from the backup's (<n> lines):` | The lines that differ follow, cash first, at most 20; `… and <n> more` counts those left out |
| `Ledger totals: not recorded in this archive` | An archive made without them, or whose totals could not be read at creation |
| `Ledger totals: recorded by another version of the method, not compared` | The two methods cannot be compared |
| `⚠️ Ledger totals: could not be read on the copy` | The copy's totals could not be computed |

Each line that differs reads `broker <id>, <currency> cash: <before> → <after>` or `broker <id>, asset <id> quantity: <before> → <after>`: the backup's amount before the arrow, the copy's after it, `—` for zero. The numbers are those of the addresses `/brokers/<id>` and `/assets/<id>` in the app: compare the lines with the instance the backup comes from.

!!! example "A line that differs"

    `broker 3, EUR cash: 1000.00 → 950.00`: on the backup, broker 3 held 1,000.00 EUR of cash; on the up-to-date copy it holds 950.00 EUR. A transaction of 50.00 EUR is missing or was changed between the two.

### ⚠️ Warnings and Blockers {: #dry-run-warnings }

The warnings let the restore go on:

- `The upgrade changed the rows of some tables (listed above)`
- `The backup's database has broken references: they are kept as they are`
- `The upgrade added broken references to the copy`
- `The ledger's totals differ from those the backup recorded (listed above)`
- `The ledger's totals could not be read on the copy`
- `Some currency codes in the backup are not ISO 4217 codes, names or numbers an earlier version saved: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them after the restore)`, as [Currency Codes That Are Not ISO Codes](../cli_tools/currency_codes.md#currency-codes) explains.

👥 A backup with more active accounts than `LIBREFOLIO_MAX_USERS` allows adds one line, once, with no names nor addresses: `⚠️ The backup holds <n> active accounts; this instance accepts <m> (LIBREFOLIO_MAX_USERS): at the first sign-in the administrator chooses who keeps access, the others are deactivated (not deleted)`.

This line only informs: `backup restore --yes` confirms and `--dry-run` exits with `0`, as for any backup.

The blockers stop the restore:

- `❌ The backup has no active administrator: after a restore nobody could manage the instance`;
- `❌ The data after the restore would take <size>, past the space limit of <n> MB: set LIBREFOLIO_STORAGE_LIMIT_MB to at least <m> for this command (0 for no limit), or raise the limit in Files › Advanced, and check again`, with `; the disk also needs at least <size> more free` when the disk is short too;
- `❌ The restore would leave the disk with less free than the 64.0 MB LibreFolio always keeps: free at least <size> on it, and check again`, when only the disk is short.

---

## 💡 Good to Know {: #dry-run-good-to-know }

- 💽 The copy needs free space on the disk of the work folder: the unpacked content of the archive, plus twice its database for the upgrade, plus 64 MB (`backup inspect` shows those sizes). The archive is read where it is, never copied.
- 🔐 A secure archive also needs room for the decrypted archive, about its own size, in the same work folder, until it is unpacked.
- ⛔ Not enough space → the check stops before unpacking, with the bytes needed (`no_space`); a disk that fills up during the check stops it too.
- 📦 An archive that unpacks past `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` is refused with `unpacked_too_large`, before anything is unpacked: [Limit the Unpacked Size](../backup_restore/restore_limits.md#restore-size-limit). To lift the limit for one command, put `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` in front of it:

    ```bash
    # Host
    LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 pipenv run ./dev.py backup restore <archive>

    # Docker
    docker compose exec -e LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 librefolio python dev.py backup restore <archive>
    ```

    An unreadable limit stops the command before `🔎 Checking … on a copy`, exit code `1`: `❌ LIBREFOLIO_BACKUP_MAX_RESTORE_MB: expected a whole number of megabytes, 0 for no limit (backup_restore_unavailable)`.

- 🚦 One archive at a time: with another check running, `❌ Another archive is being checked (from the web interface or another command): try again when it ends`.
- 🆕 Only the data directory is needed, otherwise `❌ No data directory at <path>`. As with `-o`, a relative path starts at the project root.
- 🔗 Keep `.restore/` and `.restore/stage/` in the data directory, and `jobs/` in the [work folder](../filesystem.md#work-folder), real folders: a link, or a file, in their place → `❌ <path> is not a plain folder (a link, or a file): the check needs plain folders in the data and work folders`.

---

## ❌ Refusals: What the Codes Mean {: #dry-run-refusals }

| Code | Why the archive is refused |
| --- | --- |
| `not_a_backup` | Not a zip, or a zip without the manifest LibreFolio writes, such as a data directory zipped by hand |
| `password_required` | A secure archive, and no password: no terminal to ask on, and neither `--password-file` nor `--password-stdin` |
| `wrong_password` | The password does not open the secure archive: not the one it was made with, or the start of the file was changed |
| `envelope_damaged` | The secure archive is damaged, cut short, or was changed after it was made |
| `envelope_unsupported` | The secure archive comes from a newer LibreFolio, or asks for settings this one does not accept: update LibreFolio first |
| `instance_key_unreadable`, `instance_key_invalid` | The file given with `--instance-key-file` cannot give the key, or the key is shorter than 32 characters: [The Instance Key of Another Installation](instance_key.md#backup-restore-instance-key) |
| `archive_unreadable`, `archive_damaged` | The file cannot be read, or the zip is damaged |
| `manifest_newer_format` | The archive format is newer than this LibreFolio reads: update LibreFolio first |
| `manifest_invalid`, `manifest_unreadable`, `manifest_too_large` | The manifest is damaged or not valid |
| `unexpected_entry`, `missing_entry` | The archive holds an entry the manifest does not list, or lacks entries it lists; for the instance key, an entry the manifest does not announce, or one it announces and the archive lacks |
| `duplicate_entry` | An entry appears twice, even when only the case of its name changes, or stands where the folder of another entry must be |
| `not_a_file`, `encrypted_entry`, `unsupported_entry` | An entry is a folder or a link, is encrypted, or uses a compression LibreFolio does not write |
| `too_many_entries` | The archive holds more than 500,000 entries |
| `checksum_mismatch` | An entry's size or SHA-256 differs from the manifest: the archive is damaged or was changed |
| `unpacked_too_large` | Unpacked, the archive would exceed what this installation accepts for a restore, from the manifest's sizes: `LIBREFOLIO_BACKUP_MAX_RESTORE_MB`. Nothing is unpacked |
| `no_space` | Not enough free space for the copy |
| `stage_failed` | The copy could not be written: the error printed just above gives the cause |
| `database_damaged` | The backup's database fails SQLite's integrity check, before or after the upgrade, SQLite cannot read its schema, or it holds text that is not UTF-8 (another program wrote to it, or it was changed) |
| `database_foreign_objects` | The backup's database holds a trigger, a view or a virtual table, which LibreFolio never creates: it was not made by LibreFolio, or was changed. Use another backup |
| `manifest_mismatch` | The backup's database is not the one its manifest describes |
| `revision_missing` | The backup's database records no migration revision |
| `revision_unknown` | The backup comes from a newer LibreFolio, or not from this one: update LibreFolio, then check it again |
| `upgrade_failed` | The upgrade of the copy failed or lasted more than an hour (the error printed just above gives the cause), or did not reach this LibreFolio's revision |
| `post_migration_failed` | A post-migration fix failed on the copy: the error printed just above gives the cause |
| `head_unknown` | This LibreFolio cannot read its own migration scripts |
