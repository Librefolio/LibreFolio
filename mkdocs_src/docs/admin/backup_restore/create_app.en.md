# 🖱️ Make a Backup from Settings › Administration › Backup {: #settings-backup }

The **Back up the instance** card makes the archive on the server and hands it to your browser. Only administrators have the **Backup** tab.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Settings, Administration, Backup tab: the Back up the instance card with the Clear and Secure kinds and the Create backup button" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⬇️ Make It {: #make-it }

1. Open **Settings › Administration › Backup**, section **Back up the instance**.
2. Choose the kind: **Clear** (default), a plain `.zip` that anyone holding the file can read; or **Secure**, an `.lfbk` that only your password opens and that also carries the keys of the data providers ([Secure Backups](secure.md#secure)).
3. For a secure backup, type the password in **Password of the backup** and again in **The same password again**. The meter under the first field lists the rules of an account password as you type; **Create backup** stays disabled while the two fields differ.
4. Click **Create backup**. The password fields empty at once, and the card follows the backup phase by phase.
5. At **Backup ready**, click **Download**.

The browser saves `librefolio-backup-20261015-121500.zip` (date and time of start, in UTC), or `.lfbk` for a secure backup.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="The Backup tab at Backup ready: the archive name, size and date, with the Download and Delete from the server buttons" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔑 **Keep the password of a secure backup** in a password manager, apart from the archive: LibreFolio keeps no copy of it, and without it nobody opens the archive, you included.
- 💾 A copy stays on the server, in [Backups on the Server](kept.md#kept-backups), until you delete it or the [automatic clean-up](kept.md#backup-cleanup) removes it: download it from there later, too. **Delete from the server** removes it at once; **Create a new backup** starts another one.
- 💽 A copy on the same disk as the data is not a real backup: keep it elsewhere ([Copies off the Server](off_server.md#keep-copies)).

---

## ⚠️ Warnings and a Backup Already Running {: #warnings }

- ⚠️ **The backup is complete, with warnings**: the database has broken references and was archived as it is; or some files were left out; or, for a secure backup, the instance key could not be used ([Making a Secure Backup](../backup_moving.md#secure-problems)). The archive is written all the same: read the warnings before you rely on it.
- 🩺 **The database failed its integrity check**, three copies out of three: something in the database is damaged. This backup is not kept on the server, so it never takes the place of a sound one. Download it within an hour, before LibreFolio restarts: it may hold your latest data. What to do then: [A Damaged Database](damaged_database.md#damaged-database).
- 🚦 **Another backup is running**, from the app or the command line: the card says so; try again when it ends.

??? info "🔄 What the card does with a backup already in progress"

    | Backup in progress | The card |
    | --- | --- |
    | Clear, started from this or another tab of the app, whose answer never arrived (connection dropped at the start) | Not lost: the next **Create backup** finds it, follows it and offers its download |
    | Secure, not started from this tab | Never followed: only its password opens the archive. The card says that another backup is running |
    | Any, while the card already offers an archive | It keeps offering its own and only says that another backup is running |
    | Started from the command line | Not followed: its archive goes elsewhere |

    The card never says which backup is running: the browser's console does (id and origin).

---

<nav class="lf-step-nav" markdown>
[← Overview](index.md){ .lf-step-nav__prev }
[2. Check a Backup →](check.md){ .lf-step-nav__next }
</nav>
