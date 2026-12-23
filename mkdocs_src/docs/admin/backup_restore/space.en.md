# 📊 The Space Bar {: #space-used }

**In Files**, above the tabs, administrators see the **Space used** bar: how much room your instance takes, part by part. It updates with **Refresh** and whenever the list of kept backups changes. Usually it is the backups that grow: watch them here.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="storage-bar" alt="Files page: the Space used bar split into database, uploaded files, broker reports and backups, with its legend" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧩 What Each Part Counts {: #parts }

| Part | What it counts |
| --- | --- |
| **Database** | The database and the files it keeps beside it |
| **Uploaded files** | The files uploaded in the app, such as those of the **Files** page |
| **Broker reports** | The statements uploaded to import transactions |
| **Backups** | Everything in `backups/`: the [backups kept on the server](kept.md#kept-backups) and the state of the latest backups |
| **Restore under way** | A [restore](index.md#restore) not finished or dropped yet: the report of its check, and while the start applies it, a folder copied from another disk |
| **Other LibreFolio files** | The rest of the data directory: logs, state and the like |

A backup being built, a hosting panel's backup, an archive uploaded for a restore and its unpacked copy are in the [work folder](../filesystem.md#work-folder), outside the data directory: the bar does not count them. The safety backup a restore makes at its start is in **Backups** until the restore is settled.

What the bar is drawn against:

| Situation | The bar | The line under it |
| --- | --- | --- |
| 💽 **No limit** (self-hosted default) | The whole disk of the data: LibreFolio's parts coloured, **Other on the disk** grey, **Free** empty | How much LibreFolio uses of the disk |
| 📏 **With a limit** | The limit, filled as far as the data goes | *used of limit* |
| 📁 **No limit and the disk unknown** (LibreFolio cannot ask it) | LibreFolio's folder alone, split into its parts, with no free space | — |

---

## 📏 Set a Limit {: #storage-limit }

1. In **Files**, open **Advanced**, the closed panel under the bar.
2. Type **LibreFolio total space (MB)**: a whole number of megabytes, `0` for no limit.
3. Click **Save**; a green notice confirms.

It is the most space LibreFolio may take in all. The same field is in **Settings › Administration › [Global Settings](../settings/index.md)**, category **Memory**: either place changes it.

!!! info "🔒 A limit set in the server's configuration"

    With `LIBREFOLIO_STORAGE_LIMIT_MB` in the environment, its value is the limit: the field is read-only, here and in Global Settings, and a note says it is set by whoever hosts the instance ([Environment Variables](../configuration/index.md)). A value that is not a whole number is ignored, and the field works as above.

---

## 🚧 Past the Limit {: #past-the-limit }

LibreFolio refuses what would add data: an uploaded file, a broker report, a backup started by hand (after trying the [automatic clean-up](kept.md#backup-cleanup)) and a [restore](index.md#restore) whose result would pass the limit. The limit deletes nothing by itself.

- ✅ **Never stopped**: transactions, prices and the database, the backups of the command line (the clean-up follows them) and of a hosting panel, and a restore already confirmed.
- 💬 **The refusal is told where you are**: in the upload or import window, or on the backup card. It says what to raise the total space to and, if the disk lacks room, how much more it needs free.
- ⚙️ An administrator finds **Open the settings**, which opens **Global Settings** with the **LibreFolio total space (MB)** row in view and highlighted: unlock the tab to change it. A user reads how much space to free, or to ask an administrator; with a limit set by whoever hosts the instance, the message says to ask them.
- ⚠️ The bar warns that the limit is exceeded and becomes your data, so that no part is left out: a *Limit 20 MB* tick shows where the limit falls, the red lines after it by how much you pass it.
- 🧹 **Start with the backups.** Every backup deleted in **Settings › Administration › Backup** or in **Files › Backups** shortens **Backups** in the bar; the [automatic clean-up](kept.md#backup-cleanup) keeps them in check from then on.

## 💽 The Disk Reserve {: #disk-reserve }

LibreFolio always keeps 64 MB free on the disk of its data, with a limit or without one. It refuses the same additions as above, except a backup, when they would leave less, even below the limit. A backup is judged on its real size, once built: [The Space a Backup Needs](#backup-space).

- 💬 The message says how much to free on the disk. It has no **Open the settings**: a higher limit would not help.
- 🧹 Free room by deleting backups or files in LibreFolio, or other files on the same disk.
- ✅ What is never stopped by the limit is never stopped by the reserve either.

!!! example "A disk almost full"

    The disk has 100 MB free and you upload a 50 MB file. After it, 50 MB would be left, under the 64 MB reserve: the upload is refused, and the message asks you to free at least 14 MB.

---

## 🛠️ The Space a Backup Needs {: #backup-space }

A backup is built in the [work folder](../filesystem.md#work-folder), outside the data directory. Only a backup kept on the server then takes room on the disk of your data.

1. **On the disk of the work folder**: a copy of the database, then the zip beside it; the copy goes once it is in the zip. The backup starts when the copy fits with 64 MB to spare, and stops if less than 64 MB is left while it writes the zip. A secure backup needs the zip's size again for its `.lfbk`; a sealed one, the `.lfbk`'s size again for its `.tar`.
2. **On the disk of the data**, for a kept backup on another disk: the archive's size, and the 64 MB reserve still free after it. If it does not fit, LibreFolio looks at the [automatic clean-up](kept.md#backup-cleanup): when deleting what its limits would delete anyway makes enough room, it does so and keeps the new backup.

Otherwise the backup fails with *not enough free space*, and step 2 deletes nothing.

With a [limit](#past-the-limit) on the total space, a backup started from the app must also stay within it: that is checked before it starts, on the size of your data as it is, not compressed.

A backup that is not kept, such as `backup create -o` or a hosting panel's, takes no room on the disk of the data; only an `-o` that cannot receive the archive leaves it in `backups/` ([Create an Archive](../cli_backup/create.md#create-output)).

!!! example "A database of 300 MB"

    With 300 MB of database and 100 MB of files, the backup starts with 364 MB free in the work folder: 300 + 64. It goes on while 64 MB stay free. The finished zip, say 250 MB, then moves to `backups/`: the disk of the data needs 314 MB free, the zip plus the reserve.

    With 200 MB free on the disk of the data, the limit **Keep backups for (days)** would delete two old backups of 80 MB each. With them gone 360 MB are free: they are deleted and the new one is kept.

When the work folder is on the same disk as the data, the archive is moved without a copy: step 2 needs no extra room and deletes nothing. If step 1 finds no room there, delete a backup yourself.
