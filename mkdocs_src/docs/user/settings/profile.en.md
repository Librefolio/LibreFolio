# 👤 Profile

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile" alt="Profile">
</div>

The **Profile** tab manages your **identity** in LibreFolio — who you are and how you log in. Display choices (language, currency, theme) live in **[Preferences](preferences.md)** instead; instance-wide options live in **[Settings › Administration › Global Settings](../../admin/settings/index.md)**.

## 🔒 Edit Lock

The tab opens **locked**: fields are read-only until you click the ✏️ **pencil button** in the header. This prevents accidental edits. If you lock the tab again while changes are unsaved, a confirmation dialog asks whether to discard them.

While unlocked, every modified field shows its own **save** / **undo** buttons, and the header offers **save all** and **undo all** for bulk actions.

## 🖼️ Avatar

Hover your avatar (while unlocked) and click the 📷 camera overlay to open the image picker: choose an existing image from the [Files library](../files/index.md), a shared one or one of your own, or upload a new one. Uploads pass through the **[Image Crop tool](../misc/image-crop.md)** with the *avatar* preset (square crop, circular preview).

The avatar is saved immediately and is used across the app wherever your identity is shown — sidebar, broker sharing, and collaborator lists. Administrators also see it in **[Settings › Administration › Users](../../admin/users/accounts.md#accounts)**, next to your username.

Since the other users see your avatar, its picture is **shared**: an image you upload here is stored shared, and one of your personal images becomes shared when you pick it, with a notice (see [Shared or personal](../files/index.md#visibility)).

!!! note "Also settable from the Welcome page"

    Brand-new accounts can pick the same picture once, during the **[first-login Welcome
    setup](../getting-started.md#welcome-setup)** — it's the
    same picker, just reached from a different screen. Skipping that step leaves your initials
    as the avatar; you can always add or change a picture later from here.

## ✏️ Username, Email, Account Created

- **Username** and **Email** are editable (unlocked tab required). A new username applies to your login credentials straight away. A new email also asks for your current password and, when your instance can send emails, waits until you confirm it from the new address: see [Changing Your Email](#email-change) below.
- **Account Created** is a read-only field showing your registration date.

### 📧 Changing Your Email {: #email-change }

As soon as the email in the field is another address than your current one, a **Current Password** field appears right under the email field, with a reminder: *To change your email, enter your current password. Your other devices will be signed out.* The email's save button, and **save all**, stay disabled until you type it.

- **Wrong password**: the tab says *Current password is incorrect*. Your new email stays in its field and only the password is emptied: type it again, then save.
- **Wrong password, again and again**: wrong passwords here and failed sign-ins with your username from the same address count together. After 10 in 15 minutes, the change is refused even with the right password, and so is signing in with your username from that address, for up to 15 minutes. The tab then says *Too many wrong passwords: wait a few minutes and try again.*, and keeps both your new email and the password you typed: save again once the wait is over.
- **Email refused for another reason**, for example because another account already uses it, as its email or as its username, even with other capitals: the tab shows the reason, and your current email comes back.
- **Email saved** (on an instance that cannot send emails with links: when it can, see [Confirming the New Address](#email-change-verified) below, where the address waits for your confirmation): you stay signed in on this device. Every other device signed in to your account is signed out, and needs to sign in again. Any password-reset link sent to you before the change stops working, even one still waiting in your old mailbox.
- **An email to each address**: when your instance can send emails, LibreFolio writes to the address you had before, to tell you of the change, and to your new address, to confirm that it is now your account's. The first shows nothing of the new address and says what to do if you did not make the change; the second shows nothing of the old one. If one does not arrive, check the spam folder too.
- **Only the capitals changed**, such as `Anna@example.com` for `anna@example.com`: it is still your address, so the tab asks for no password, you save it straight away, no device is signed out and it stays verified. Only the letters A to Z are matched this way, accented letters are not: `Émile@example.com` and `émile@example.com` are two different addresses.

#### ✅ Confirming the New Address {: #email-change-verified }

When your instance can send emails with links, a new address is **not used until you confirm it**: whoever types an address, it must be reachable, and you must be the one who opens it. (Without email set up, the address changes at once, as described above.)

1. Save the new address with your current password, as above. Your account keeps its current email, and you stay signed in on every device. A blue box appears under the **Email** row with the address waiting, **written in full** (so a typo shows), when its link expires, and two buttons: **Send again** and **Cancel the request**. A toast says where the link went.
2. LibreFolio emails a link, valid **24 hours**, to the **new** address, and a notice that a change was requested to the address you have now. The notice says nothing of the new address, and says to change your password if it was not you.
3. Open the link and press **Confirm the new address**. The address becomes the one the link went to, already verified. **You stay signed in on the browser where you confirmed**: LibreFolio opens your Profile, with a message that the address changed. Every other device signed in to your account is signed out, and signs in again with the new address.

**The link confirms only from inside your account.** As soon as it opens, before any click, the page checks the link without using it and shows what that browser can do with it:

- **Signed in with the account that asked for the change**: the **Confirm the new address** button, and one click is enough.
- **Not signed in** (a private window, another browser): the page asks you to sign in with the account that asked for the change, and its button opens the sign-in. Once signed in you come back to the page, where one click confirms.
- **Another account signed in in that browser**: the page says the link belongs to another account, never which one, and that nothing has changed. Its button signs that account out and opens the sign-in, so the right account can sign in and come back.
- **A link that no longer works** (the request was cancelled or replaced, the link was already used or has expired, or it is incomplete): the page says so at once, with no **Confirm the new address** button and the way back to the sign-in. Nothing has changed: ask for the change again from your Profile.

Someone who gets the link by mistake cannot do anything with it: without your account it confirms nothing, and the link stays valid for you. A mail program that opens the links of a message by itself confirms nothing either: only the click on **Confirm the new address** does.

- **Send again**: a new link to the same address, with a new expiry; the earlier link stops working once the new email has gone. At least 60 seconds apart, and 5 confirmation emails an hour at most.
- **Cancel the request**: the link stops working and your address stays as it is. The request is also cancelled by changing or resetting your password, by deactivating the account, by asking for another address, and when an administrator revokes the link from the Users tab.
- **If it does not go**: the tab says so (*The email could not be sent*, or that the instance cannot send emails now, or that too many were asked) and your address is unchanged, with nothing waiting. LibreFolio never falls back to changing the address without the confirmation.
- **If the address was taken meanwhile**: the link stops working, and *This link no longer works* shows when you press **Confirm the new address**.

Changing only your username asks for no password and signs no device out. The new username cannot contain `@`, because when you log in, LibreFolio reads anything with an `@` as an email address: the tab says *The username cannot contain @: to sign in, you can always use your email address.*, and your current username comes back. Spaces, accented letters and signs such as `.`, `_`, `-` or `+` are fine.

!!! info "Why your password"

    Your email address is how your account can be recovered: a password-reset link sent there lets whoever reads it choose a new password. Without this check, someone with a moment inside your open session (a computer left unlocked, a stolen session cookie) could put their own address on your account, and keep the account for good. Without your password, they cannot change the address.

## 🔐 Security

### 🔑 Change Password

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal" alt="Change Password">
</div>

The **Change Password** button (always available, no unlock needed) opens a modal requiring:

1. Your **current password** (for verification)
2. A **new password** that meets every rule of the checklist under the field: at least 8 characters, an uppercase letter, a lowercase letter, a number and a special character — and it must differ from the current one
3. **Confirmation** of the new password

The checklist follows what you type, and the server applies exactly the same rules. Letters and digits of any alphabet count: `É` is an uppercase letter, `é` a lowercase one. A special character is anything that is neither a letter, a number nor a space, such as `!`, `_` or `€`. If the server still refuses the new password, the modal says *Password does not meet security requirements*, and the checklist shows which rules are missing.

Wrong current passwords and failed sign-ins with your username from the same address count together, as for [the email](#email-change): after 10 in 15 minutes, the change is refused even with the right current password, and so is signing in with your username from that address, for up to 15 minutes. The modal then says *Too many wrong passwords: wait a few minutes and try again.*, and keeps what you typed in its three fields: try again once the wait is over.

After confirmation, your session remains active — you do not need to log in again. Every other device signed in to your account is signed out. Any password-reset link sent to you before the change stops working.

### 🗑️ Delete Account

The **Delete Account** button permanently removes your account and its settings. Its dialog first shows what your deletion would take with it, then asks you to type your **username**. **Delete Permanently** acts at once: you are logged out and returned to the login page.

Your brokers follow the same rule as [leaving a shared broker](../brokers/sharing.md), and the dialog lists them before you confirm:

- **Deleted, with all their transactions and files**: the brokers you are the **only Owner** of, each with its number of transactions. Their imported report files go too, and they disappear also for the users you shared them with. Without any, the dialog says *No broker is deleted.*;
- **Shared brokers that stay (only the access goes)**: every other broker you can open, with your role on it. It stays for its other users: only your access is removed;
- a warning when transactions on other brokers are halves of transfers with the brokers that go: they stay, without their other half. A received transfer becomes an adjustment at its cost, and a transfer sent to one of those brokers an adjustment that takes the assets out of the broker that sent them, without a value: their cost counts as a realized loss there (see [Edit or delete a broker](../brokers/index.md)).

If the dialog cannot load that list, it does not let you delete: close it and try again. If the deletion fails for a technical reason, nothing is deleted.

!!! warning "Irreversible"

    Deleting your account cannot be undone. If you are the **only active administrator** of the instance, the deletion is refused: first make another account an administrator, from the [Users](../../admin/users/index.md) tab.

---

## 🔗 Related

- 🎛️ **[User Preferences](preferences.md)** — Language, base currency, and theme
- ⚙️ **[Settings Overview](index.md)** — General settings summary
- ℹ️ **[About](about.md)** — Version info, plugins, and changelog
- 🛡️ **[Global Settings](../../admin/settings/index.md)** — Instance-wide options (admin)
