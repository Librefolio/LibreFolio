# 🩺 A Damaged Database {: #damaged-database }

A failing disk can spoil part of the database file. LibreFolio never repairs it: a repair would drop what it cannot read, and your accounts would be wrong without a word. The way out is your latest sound backup. It is a rare case: this page is here for the day you need it.

---

## 🔎 How It Shows {: #damaged-signs }

- ⛔ A backup fails with *The backup failed: the database is damaged*, `(backup_database_damaged)` on the command line: the database cannot even be copied.
- 💾 A backup ends with *The database failed its integrity check*.
- 📝 The log of a start says `Post-migration fixes skipped`, or LibreFolio does not start and the log says `Failed to apply database migrations` (an update can cause this one too).

To be sure, **in the server's terminal**: `./dev.py db check --integrity` reads the whole file, changes nothing and ends with exit code `1` if it finds damage ([Apply Migrations](../cli_tools/database.md#apply-migrations)).

---

## 🛟 Before You Touch Anything {: #damaged-before }

1. **Copy your latest sound backup to another disk**: the one it is on may be the one that is failing. LibreFolio does not keep a backup of a damaged database, and its clean-up never deletes the latest sound one ([Backups on the Server](kept.md#backup-cleanup)).
2. **Download a backup of today too**, if one can still be made: it may hold what you entered after the sound one.
3. **Check the disk**: on a disk that fails, the damage comes back.

---

## ♻️ 1. Restore the Sound Backup {: #damaged-restore }

Restore it as any other, [from the app](restore_app.md#restore-settings) or [from the command line](restore_cli.md#restore-command). A lighter damage does not stop a restore: the safety backup is made all the same.

If the restore is rolled back with `(swap_failed)`, or LibreFolio does not start, the database cannot even be copied: go on with step 2.

---

## 🧰 2. Set the Damaged Database Aside {: #damaged-aside }

LibreFolio starts on an empty database, then restores the backup over it. The files, the backups on the server and `secrets/` stay where they are.

!!! warning "Keep LibreFolio off the internet until the restore"

    On an empty database, whoever registers first is the administrator, and can download the backups on the server.

**On the host, folder of `docker-compose.yml`** (the name of the archive is an example: list yours with `ls LibreFolio-data/backups/`):

```bash
# 1. Stop LibreFolio
docker compose stop librefolio

# 2. Move the database out of the data folder, with the files next to it
mkdir damaged-database
mv LibreFolio-data/sqlite/app.db* damaged-database/

# 3. Start on an empty database, then restore the backup: LibreFolio restarts to apply it
docker compose start librefolio
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🖥️ Host installation: the same steps in the [data directory](../filesystem.md), with `pipenv run ./dev.py backup restore <archive>`.
- 🔐 If `mv` answers *Permission denied*, the files belong to the container's user: put `sudo` in front.
- 📁 Move the files **out** of `sqlite/`: the restore replaces that folder, and stops if it finds files there that are not LibreFolio's.
- 🗃️ Keep `damaged-database/` until you have checked what is missing.

---

## 🏠 Or a New Installation {: #damaged-new }

If the disk is the problem, install LibreFolio on another one and restore the backup there: [Bring Your LibreFolio Home](../backup_moving.md#bring-home). Bring `secrets/` too, unless the backup is a secure one: it holds the key of the saved secrets ([The Instance Key](instance_key.md#instance-key)).

---

## 🧾 What Is Missing {: #damaged-missing }

What was entered after the backup is not in it: enter it again, or import the reports of your brokers from the date of the backup.

!!! example "A backup of Sunday"

    The damage shows on Wednesday, and the latest sound backup is of Sunday. After the restore, the transactions of Monday and Tuesday are missing: you import them again from your broker's report.
