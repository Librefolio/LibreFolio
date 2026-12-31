# 🖱️ Restore from Settings › Administration › Backup {: #restore-settings }

The **Restore an archive** card, under **Back up the instance**, puts a backup back in place of the data of every user. The server checks the archive on a copy first, shows you a report, and changes nothing until you confirm: if you may want today's data back, [make a backup first](create_app.md#settings-backup).

---

## ♻️ Restore an Archive {: #restore-steps }

1. **Choose the archive.** Click **Choose an archive…** and pick a `.zip` or a secure `.lfbk` made by LibreFolio, here or elsewhere. The **Restore an archive** window opens, and the next steps go on in it. A `.zip` goes to the server at once, with a progress bar: **Stop sending** stops it, nothing is kept.
2. **Type the password**, for a secure backup: the window asks for it before sending anything. Fill in **Password of the backup** and click **Check the backup**. A wrong password answers *Wrong password, or the file was changed: type the password again.*; the archive stays on the server, and the next try does not send it again. **Cancel** forgets the file.
3. **Let it be checked.** The server checks the archive on a copy, as `backup restore --dry-run` does ([Check a Backup](check.md#check)), phase by phase. **Stop the check** drops it; a check still running is dropped as soon as it ends.
4. **Read the report**, in the **What this restore would do** window ([below](#what-the-report-says)). Closing the window, during the check or after it, keeps the check for later.
5. **Type the word.** The window shows a real word, picked at random, of 6 to 10 letters in the language of the interface: type it by hand, since the field refuses pasted and dropped text. Above it, when there is data to protect, the window gives the most room the safety backup of the start takes. For an archive that cannot be restored, neither the word nor **Restore and restart** appears: only the button that drops it. If the window lists backups to delete, [tick the box](#allow-removing) too.
6. **Restore and restart.** On a managed instance a window first asks [who the owner is](#restore-owner). LibreFolio restarts at once, for everyone, and a window covers the page: **LibreFolio is restarting**. That start makes the safety backup, then applies the restore ([The Start After a Restore](next_start.md#next-start)).

!!! tip "🗃️ Restore a backup the server keeps"

    **Restore**, on a row of [Backups on the Server](kept.md#kept-backups) (here or in **Files › Backups**), opens the **Restore a backup** window: the server takes that backup as the archive, with no download or upload, and the steps go on from the password. A sealed backup of a hosting panel opens only with the private key of its recipients: it is not restored here.

!!! info "🔤 Why a word to type"

    The word guards against a hasty click, not against an administrator: the API and the command line do without it.

---

## 📋 What the Report Says

The check runs on a copy and changes nothing: the window shows what the restore would do, part by part.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-report" alt="The What this restore would do window: the archive, the database, the ledger totals, the administrators of the backup and the word to type"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🏷️ **The archive**: who made it, with which version of LibreFolio and when.
- 🗄️ **The database**: at the version of this LibreFolio, or brought to it on the copy, with the migrations listed and the fixes applied to the copy.
- 📦 **The size**: the files and their size, the size of the database, the tables whose rows the update changed, and a bar of what the backup holds.
- 🗝️ **The keys**: whether the backup carries the instance key of where it comes from (either way, this LibreFolio keeps its own), and how many saved keys of the data providers are re-encrypted or must be entered again ([The Instance Key](instance_key.md#instance-key)).
- 🧮 **The ledger totals**: the same as when the backup was made, different on the lines listed ([how to read them](../backup_moving.md#check-refused)), not recorded, recorded by another version of the method or unreadable.
- 👑 **The administrators of the backup**: after the restore you sign in with one of them, with the password of then; every session open now ends, and invitations and links sent before expire.
    - 🗝️ On a managed instance the owner is the exception: you [choose them when you confirm](#restore-owner).
- 🔑 **Check a password before you restore**: pick an administrator in **Administrator of the backup**, type **Their password** and click **Verify**. The password is compared with the backup only: never stored, written to the log or sent back. On a managed instance the report has no such box: who becomes the owner, and with which password, is settled [when you confirm](#restore-owner).
    - 🪪 An administrator who signs in only through the [provider](../configuration_accounts/sso.md#sso) has no password to try. After the restore they sign in the same way, if this LibreFolio uses the same provider: otherwise [create a link on the server](../users/command_line/reset_link.md#reset-link).
- 🚫 **Warnings and blockers**: warnings let the restore go on; a backup without an active administrator, or a restore that would pass the [space limit](space.md#past-the-limit), forbids it. Such a check gives its space back at once, and the report stays on screen until you close it.
- ⏰ **Until when** the uploaded archive is kept: 24 hours after the check.

Under the report: **Drop this archive** drops the check and its copy, nothing is restored. **I'll decide later** closes the window and keeps the check: the card shows *A restore waits for your decision until …*, with **Resume**, which opens the same report again, and **Discard**, from any tab or device of an administrator.

### 🗝️ The Owner of a Managed Instance {: #restore-owner }

On a managed instance, **Restore and restart** opens the window **Who is the owner of this instance?**. Choose the account of the backup that becomes the owner's, then click **Confirm and restore**. The account takes the owner's email address; one that already has it is the only choice.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-owner" alt="The Who is the owner of this instance? window: three administrators of the backup with their email addresses, the first one chosen, the field for its password, the I do not have this password link and the note on what the restore will do"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| In the window | After the restore |
| --- | --- |
| Type its password, the one it had in the backup | The owner signs in with it. An email to the owner's address says that a backup was restored |
| Click **I do not have this password** | The password of then stops working: the owner chooses a new one from the link sent to their address |

- 👤 **Only the current owner can type the password.** For any other administrator, and for an account that signs in only through the [provider](../configuration_accounts/sso.md#sso), the link is the only way.
- ❌ **A wrong password confirms nothing**: type it again, or use the link. After ten wrong ones in fifteen minutes the window makes you wait.
- 🪪 **The account's links to the provider are removed**, either way.
- ✉️ **If the link did not arrive**, whoever hosts the instance [sends a new one](../users/command_line/owner_link.md#owner-link).

### 🧹 When Backups May Be Deleted {: #allow-removing }

If the server may lack room for the safety backup, a yellow box above the word lists the backups kept on the server that the restore may delete.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-allow" alt="The end of the restore window: a yellow box with two backups that may be deleted, each with its size and a Download button, the box to tick, and the word to type"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. **Download** the ones you need, from their row.
2. Tick **I understand: the backups listed may be deleted**. **Restore and restart** needs both the tick and the word.

When the window says that there is probably enough room, the tick is optional. Without it no backup is deleted, and the restore waits if the room is not enough.

The restore deletes only as many as it needs, those with a damaged database first, then the oldest ([When the Safety Backup Has No Room](next_start.md#safety-room)).

---

## 🏁 How It Went

When LibreFolio answers again, the page shows the outcome.

<div class="lf-screenshot-carousel" data-carousel="restore-outcome" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="restore-rolled-back" data-title="The restore did not go through" alt="The window that covers the page after a restore that was rolled back, with the reason and the Back to Backup button">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="restore-last-result" data-title="The last result on the restore card" alt="The Restore an archive card with the last result: the data is as it was before, with when and why">
</div>

| Outcome | What you see | What to do |
| --- | --- | --- |
| ✅ **It worked** | The sign-in page, with no message: every session has ended | Sign in with an administrator of the backup, with the password it had when the backup was made. The owner of a managed instance: [as chosen](#restore-owner) |
| ↩️ **It did not go through** | **The restore did not go through**, with the reason. *The data is as it was before: …* means rolled back, *… put back from the safety backup made before the restore* when the data came back from it | **Back to Backup**, then [What Settings › Administration › Backup Says](../backup_moving.md#restore-settings-problems) |
| ⏳ **It still waits** | **The restore is still waiting**, with *LibreFolio restarted, but the restore was not applied.* and the reason: that start left it waiting | **Back to Backup**: the card says what it needs ([A Restore Waiting](#a-restore-waiting)) |
| ⏳ **It takes long** | After a minute: *LibreFolio has not come back yet …* or, if it never stopped, *LibreFolio has not stopped …*, with **Back to Backup** | Start or restart LibreFolio yourself: the restore is applied at that start ([What Settings › Administration › Backup Says](../backup_moving.md#restore-settings-problems)) |

??? info "🎟️ How the page knows the outcome"

    The page reads the outcome with a one-time ticket received from the restart request, valid one hour and kept only in the memory of the tab: no session is needed.

    Without the ticket (page reloaded, more than an hour of waiting, restart from the command line) the page goes by its session. Without `JWT_SECRET`, which signs everyone out at every start ([Keep Users Signed In After a Restart](../index.md#session-persistence)), it goes to the sign-in page whatever the outcome; once you are in, **Settings › Administration › Backup** says whether the restore went through.

    **Back to Backup** passes through the sign-in page if the restart ended your session, or through the block page on an instance blocked meanwhile.

---

## ⏳ A Restore Waiting {: #a-restore-waiting }

A restore confirmed and not applied yet takes the place of **Choose an archive…**: one confirmed from the command line, or here when LibreFolio did not stop or a start left it waiting. The card says **A restore waits for the next start of LibreFolio**, with the backup, who confirmed it (`cli` from the command line), when, and the reason if a start left it waiting.

It waits at most 24 hours from its confirmation, and only in the same container: after that, or in a container recreated meanwhile, no start applies it and the data stays as it is ([The Start After a Restore](next_start.md#next-start)).

| Button | What it does |
| --- | --- |
| **Restart now and restore** | Restarts LibreFolio, as **Restore and restart** does; the page waits for it the same way |
| **Cancel the restore** | Drops it with its checked copy, as `backup pending --cancel` does: the data stays as it is |

While a start applies the restore, the card says *A start of LibreFolio is applying the restore.*

### 🧹 When There Was No Room {: #restore-waiting-room }

A start with no room for the [safety backup](next_start.md#safety-room) leaves the restore waiting. The card then says what it needs now:

| The card | What to do |
| --- | --- |
| Lists the kept backups that would have to go, with a box to tick | Download those you need, tick the box, then **Restart now and restore**: it stays off until you do. Or free the room it names some other way |
| Lists the same backups, already allowed | **Restart now and restore** |
| Names the room to free | Free it on the disk of the data, then restart |
| Says there is room now | **Restart now and restore** |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-waiting" alt="The Restore an archive card with a restore that waits for room: a yellow box with two backups that would have to be deleted, each with its size and a Download button, the box to tick, and the restart button still off"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💡 Good to Know {: #restore-app-notes }

- 👑 **One check at a time**, wherever it started: here, in another tab or on the command line (*Another archive is being checked: try again when it ends.*).
- 🔄 **A reload keeps following** the check and the report, and any other tab or device of an administrator picks it up from the Backup tab. After 24 hours the confirmation answers *The check is too old: check the archive again.*
- ⏻ **A restart of LibreFolio drops a check not confirmed yet**, with its copy: check the archive again. A confirmed restore keeps its copy until its start.
- 📏 **Size limits.** If the installation limits the size of the archives, the card says so (*Archives up to 500 MB.*) and refuses a larger file before sending anything: [Restore Size Limits](restore_limits.md#restore-upload-limit).
- 💽 **Room on the disk** of the [work folder](../filesystem.md#work-folder) for the archive, its copy during the check and, for a secure backup, the decrypted archive: how much, in [Check a Backup](check.md#compare). A check that stops for want of room says how much to free there. The check also blocks a restore whose start would not find room for its safety backup ([The Start After a Restore](next_start.md#what-changes)).
- 🔑 **The password** of a secure backup goes to the server only with the request that starts the check, which tries it at once: never stored, written to the log or sent back. The field empties as soon as you send it.
- ❌ **A refusal** of the upload, the check or the confirmation, or a server that does not answer, shows on the card with the reason. **Try again** reads the state of the restore again; to send an archive again, **Choose an archive…** ([The Check Refuses the Archive](../backup_moving.md#check-refused)).
- 🖥️ **A server started with uvicorn directly** only stops: [start the server](../cli_tools/server.md#start-the-server) yourself once it has stopped; the page waits for it ([Who Starts LibreFolio Again](next_start.md#supervisors)).

---

<nav class="lf-step-nav" markdown>
[← 2. Check a Backup](check.md){ .lf-step-nav__prev }
[What Follows →](index.md#what-follows){ .lf-step-nav__next }
</nav>
