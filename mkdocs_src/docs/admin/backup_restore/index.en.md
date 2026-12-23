# 💾 Backup, Restore and Moving Your Instance

A backup is one archive with your whole LibreFolio in it: the database and the files of every user. You make it and restore it from the app, in a few clicks; the command line covers what the app does not, such as backups on a schedule.

!!! tip "🗓️ Make one before every update"

    LibreFolio never takes a database back to an older version. A backup made before an update is your way back to the version you had: see [Updating LibreFolio](../../user/installation.md#updating).

---

## 🖱️ Quick Start: Back Up from the App {: #quick-start }

Backup is an **administrator's** tool: it holds the data of every user, so only administrators see the **Backup** tab.

1. Open **Settings**, and in the **Administration** group of the tab bar choose **Backup**.
2. In **Back up the instance** choose **Clear** (a plain `.zip`) or **Secure** (an `.lfbk` closed with a password of your choice, typed twice), then click **Create backup**.
3. At **Backup ready**, click **Download**: the file goes to your computer. LibreFolio also keeps a copy on the server, in **Backups on this server**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Settings, Administration, Backup tab: the Back up the instance card with the Clear and Secure kinds and the Create backup button" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

What to remember now:

- 💽 a copy that stays on the server's disk is not a real backup: download it and keep it elsewhere ([Copies off the Server](off_server.md#keep-copies));
- 🔑 the password of a secure backup cannot be recovered: keep it apart from the file;
- 🗓️ make one before every update.

---

## ⬇️ 1. Make a Backup {: #create }

Two ways give the same archive. LibreFolio keeps working during the backup; one backup runs at a time, whoever started it.

| Where | What you get | Page |
| --- | --- | --- |
| **Settings › Administration › Backup**, in the app (administrators) | The archive downloaded to your computer, and a copy kept on the server | [Backup from the App](create_app.md#settings-backup) |
| **Terminal on the server**: `backup create` | The archive on the server, or where you say with `--output` | [Backup from the Command Line](create_cli.md#command-line) |

- 🔐 From both, a backup can be [secure](secure.md#secure): the same zip, encrypted with a password you choose.
- 🔏 Only from the command line can it be [sealed](../backup_sealed.md#sealed): only a private key of yours opens it, for backups made without anyone at the keyboard.

---

## 🔎 2. Check a Backup {: #check-step }

Two commands check an archive and change nothing: `backup inspect` says whether it is whole, `backup restore --dry-run` whether this installation can restore it. Check the copies you keep now and then, and an archive before a move: [Check a Backup](check.md#check).

---

## ♻️ 3. Restore on This Installation {: #restore }

A restore replaces the data of the installation with the archive's: database and files, for every user. Both ways check the archive on a copy first and change nothing until you confirm; the next start of LibreFolio applies the restore.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-card" alt="The Restore an archive card of Settings › Administration › Backup, before an archive is chosen"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Where | Who | After confirming | Page |
| --- | --- | --- | --- |
| **Settings › Administration › Backup**, in the app | Administrators | LibreFolio restarts at once, and that start applies it | [Restore from the App](restore_app.md#restore-settings) |
| **Terminal on the server**: `backup restore` | Whoever has access to the server | You restart it when it suits you | [Restore from the Command Line](restore_cli.md#restore-command) |

On an instance someone hosts for you, the command line is on their server: use Settings › Administration › Backup, or ask them.

- 📏 Archives larger than the installation accepts: [Restore Size Limits](restore_limits.md#restore-upload-limit).
- 🔄 What the start after the confirmation does, and who starts LibreFolio again: [The Start After a Restore](next_start.md#next-start).
- 🩺 The database of this installation is damaged: [A Damaged Database](damaged_database.md#damaged-database).
- 🏠 Moving to another installation, and what each refusal means: [Moving and Troubleshooting](../backup_moving.md).

---

## 🗃️ Keep Backups {: #keep }

The backups made from the app or the command line stay on the server, listed in **Files › Backups**, until you delete them or the clean-up removes them.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Files, Backups tab: the backups kept on the server with their date, origin, type and size, and the Download and Delete buttons" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🗃️ The copies the server keeps, and the clean-up that removes the old ones: [Backups on the Server](kept.md#kept-backups).
- 📊 How much room they take, and the limit you can set: [Space Used](space.md#space-used).
- 🗄️ Copies on another disk, a NAS or off-site, also with restic: [Copies off the Server](off_server.md#keep-copies).

---

## 📦 What a Backup Holds {: #contents }

The archive is a zip with the layout of the [data directory](../filesystem.md): unpacked into an empty data directory, it is your instance again.

A [secure backup](secure.md#secure) is the same zip, encrypted with a password, in an `.lfbk` file. A [sealed backup](../backup_sealed.md#sealed) is a secure backup whose password opens only with a private key of yours, in a `.tar`.

| In the archive | What it is |
| --- | --- |
| `sqlite/app.db` | The database: users, brokers, transactions, assets, prices, exchange rates and settings. A consistent copy, taken while LibreFolio keeps running |
| `custom-uploads/` | The files uploaded in the app |
| `broker_reports/` | The broker reports |
| `scenario_catalog/` | Your stress scenarios, if you added any |
| `secrets/instance.key` | Only in a [secure backup](secure.md#secure), and only if LibreFolio generated the instance key ([The Instance Key](instance_key.md#instance-key)) |
| `manifest.json` | The description of the archive: LibreFolio version and creation date, migration revision of the database, rows per table, control totals of the ledger (the cash of every broker per currency and the quantity of every position), size and SHA-256 of every file, and whether the archive carries the instance key |

Never in the archive:

- 🔑 `secrets/`, apart from the generated key of a secure backup: never a key you set yourself with `LIBREFOLIO_INSTANCE_KEY` or `LIBREFOLIO_INSTANCE_KEY_FILE`;
- 📝 `logs/` and `scheduler_state.json` (the last run of the scheduled syncs);
- 💾 `backups/`, where LibreFolio [keeps the backups it makes](kept.md#kept-backups), `.restore/`, which keeps the state of a restore, and `.sqlite-tmp/`, SQLite's temporary files;
- ⚙️ the configuration: `.env` and the environment variables, the [email](../email/index.md) settings included.

### 🧭 What Follows {: #what-follows }

- 🔒 **Keep it private.** A clear archive holds every user's data, not encrypted: keep it, with every copy, as private as the server. A [secure](secure.md#secure) one opens only with its password: keep the password apart from the archive.
- ⚙️ **Bring your configuration with you.** Keep a copy of your `.env` with the archives: on another installation, set again the options you need, the email ones included ([Where the Configuration Lives](../email/index.md#where-it-lives)).
- 🏠 **Any installation can take it**, from Settings or from the command line, if it runs the same version of LibreFolio or a newer one, whoever made the archive.
- 🗝️ **Saved secrets need the instance key.** The API keys of the data providers saved in the app open only with the key that encrypted them: [The Instance Key](instance_key.md#instance-key).

---

## 🔗 Related

- 🛠️ **[CLI Admin Tools: Backups](../cli_backup/index.md)** — every option and message of `backup create`, `inspect`, `restore`, `decrypt` and `pending`
- 📂 **[Filesystem Structure](../filesystem.md)** — The data directory, `secrets/` and a copy made by hand
- 🐳 **[Installation with Docker](../../user/installation.md)** — Installing LibreFolio and updating it
- 📝 **[Environment Variables](../configuration/index.md)** — «The Instance Key» and every option of `.env`
- 🧑‍💻 For developers: **[Restoring a Backup](../../developer/architecture/security/backup-restore.md#backup-restore)** — The safety backup, the journal, the rollback and the restart
- 🧑‍💻 For developers: **[Secure Backups (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups)** — The envelope, the password and the instance key a secure backup carries
- 🧑‍💻 For developers: **[Sealed Backups (`.tar`)](../../developer/architecture/security/sealed-backups.md#sealed-backups)** — The three members, age through `pyrage` and the strict reader
