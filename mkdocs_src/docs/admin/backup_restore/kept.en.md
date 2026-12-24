# 🗃️ Backups on the Server {: #kept-backups }

A backup made from the app or the command line stays on the server until you delete it, or until the [automatic clean-up](#backup-cleanup) removes it. Administrators see the list in **Settings › Administration › Backup**, under *Backups on this server*, and the same list in **Files › Backups**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Files, Backups tab: the backups kept on the server with their date, origin, type and size, and the Download and Delete buttons" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "💽 Download it and keep it elsewhere"

    A backup that stays on the same disk as your data is not a real backup: when the disk is lost, the data and its backups go together. Download the archive and keep it on another disk, a NAS or off-site ([Copies off the Server](off_server.md#keep-copies)).

---

## 📋 Read the List {: #list }

Each row is one backup, with **Download** and **Delete**; **Delete** removes it from the server at once. What needs a word:

- 🧭 **Made from**: **App**, **Command line**, or **Before a restore**: the safety backup the start of a restore makes of the data it replaces, deleted once the restore is settled ([The Start After a Restore](next_start.md#what-changes)). For **Hosting panel**, see «Data from an earlier version» in [On the Disk](#on-disk).
- 🩺 A backup whose database failed its integrity check is not added to the list, unless it is the safety backup of a restore: it can only be [downloaded for an hour](create_app.md#warnings).
- 🔐 The type: plain, with password ([secure](secure.md#secure)) or [sealed](../backup_sealed.md#sealed).
- 📏 Click the SHA-256 to copy the whole checksum, and compare it with the one of the downloaded file.
- 📦 **Once restored**: the space the contents take unpacked, which is what a restore will need; point at it for the database, the uploaded files, the broker reports and the other files. A backup without this figure shows «—».
- 🔄 **Refresh**, at the top of the list, reads it again: a backup made from the command line appears only then.

---

## 📁 On the Disk {: #on-disk }

Each backup has a folder of its own in `backups/` of the data directory: the moment of creation (UTC), the origin (`ui` app, `cli` command line, `pre-restore` before a restore) and a short code that tells two backups of the same second apart. The archive inside keeps its usual name, `.zip`, `.lfbk` or `.tar`:

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` holds the state of a backup in progress, of one that failed (removed after an hour), and of a backup the hosting panel asked for; their files are in the [work folder](../filesystem.md#work-folder). The panel downloads its backup and deletes it; one it did not delete is removed about an hour after it ended, and its archive sooner if LibreFolio starts again.

A hosting panel's backup never shows in this list, and the automatic clean-up never counts it. The backups of the command line stay in the same place: [Where the Backups Stay](../cli_backup/create.md#backup-kept).

??? info "Data from an earlier version"

    On an instance run by a hosting provider, a hosting panel backup kept by an earlier version shows **Hosting panel** in **Made from**, and its folder has the origin `panel`.

    A backup of a damaged database kept by an earlier version is in the list like any other. The clean-up never counts it as the sound one.

    Loose `librefolio-backup-*.zip` files in `backups/`, left by an earlier version, are not in the list and LibreFolio never removes them: delete them yourself when you no longer need them.

---

## 🧹 Automatic Clean-up {: #backup-cleanup }

**In the closed Automatic clean-up panel**, in the **Backups on this server** section, you set two limits, both optional:

| Limit | What it does | Off |
| --- | --- | --- |
| **Total size limit (MB)** | When the kept backups weigh more, the oldest are deleted until the rest fits | `0` |
| **Keep backups for (days)** | An older backup is deleted | `0` |

- 🛡️ **The clean-up always keeps the latest backup**, whatever the limits say. It also keeps the latest one with a sound database, when the latest is damaged or was made before a restore, and the safety backup of a restore not settled yet.
- 📥 On a disk almost full, a new backup may find no room. LibreFolio then deletes first what the limits would delete anyway, if that is enough; if it is not, nothing is deleted and the backup fails ([The Space a Backup Needs](space.md#backup-space)).
- ⏰ The clean-up runs after each backup and when LibreFolio starts, at most once an hour: a saved change applies within an hour.
- 🏠 **Self-hosted:** both limits are off until you set them.
- 🔍 Only the backups of the list are cleaned: never the loose archives in `backups/`, a backup in progress, a failed one or a hosting panel's backup, which goes by itself about an hour after it ended. The backups of the command line follow the same limits.
- ♻️ A restore short of room may delete kept backups too, the latest included, but only with your permission: [When the Safety Backup Has No Room](next_start.md#safety-room).

!!! example "A limit of 7 days"

    You make a backup every night and set **Keep backups for (days)** to *7*. After the next backup, the ones older than seven days are deleted; if the backups stop for a month, the last one stays.
