# 👤 Profile

The **Profile** tab manages your **identity** in LibreFolio: who you are and how you sign in.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile"
         alt="The Profile tab, locked: the pencil and book icons at the top right, the avatar, the Username and Email fields, the Account Created date, and the Security block with the Change Password and Delete Account buttons">
</div>

Display choices (language, currency, theme) live in **[Preferences](../preferences.md)**; instance-wide options
in **[Settings › Administration › Global Settings](../../../admin/settings/index.md)**.

---

## 🔒 Edit Lock

The tab opens **locked**, so nothing changes by accident.

1. Click the ✏️ **pencil button** in the header: the fields become editable.
2. Change a field: it shows its own **save** and **undo** buttons. The header offers **save all** and **undo all**.

If you lock the tab again while changes are unsaved, a dialog asks whether to discard them.

---

## 🖼️ Avatar

1. Unlock the tab, hover your avatar and click the 📷 camera overlay.
2. Choose an image from the [Files library](../../files/index.md), a shared one or one of your own, or upload a new
   one. An upload passes through the **[Image Crop tool](../../misc/image-crop.md)**, square, with a round preview.

The avatar is saved at once and shows wherever your identity does: the sidebar, broker sharing, the collaborator
lists. Administrators also see it in **[Settings › Administration › Users](../../../admin/users/accounts.md#accounts)**.

Because other users see it, the picture is **shared**: an upload is stored shared, and a personal image you pick
becomes shared, with a notice ([Shared or personal](../../files/index.md#visibility)).

!!! note "Also from the Welcome page"

    A new account can pick the same picture once, in the
    **[first-login Welcome setup](../../getting-started/welcome.md#welcome-setup)**, with the same picker. Skipping that
    step leaves your initials as the avatar.

---

## ✏️ Username, Email, Account Created

- **Username** and **Email** change once the tab is unlocked. A new username applies to your sign-in at once.
- A new **Email** asks for your current password and, when your instance can send emails, waits for your
  confirmation from the new address: see [Changing Your Email](email-change.md).
- **Account Created** shows your registration date, read-only.

Changing only your username asks for no password and signs no device out. The new username cannot contain `@`:
LibreFolio reads anything with an `@` as an email address when you sign in. The tab then says *The username cannot
contain @: to sign in, you can always use your email address.*, and your current username comes back.

Spaces, accented letters and signs such as `.`, `_`, `-` or `+` are fine.

---

## 🔐 Security

- **[📧 Changing Your Email](email-change.md){: #email-change }** — the password it asks for, and
  [✅ Confirming the New Address](email-change.md#email-change-verified){: #email-change-verified } from the link
  LibreFolio emails
- **[🔑 Change Password](password.md){: #change-password }** — always available, no unlock needed
- **[🗑️ Delete Account](delete-account.md){: #delete-account }** — what goes with your account, and what stays

---

## 🔗 Related

- 🎛️ **[User Preferences](../preferences.md)** — Language, base currency, and theme
- ⚙️ **[Settings Overview](../index.md)** — General settings summary
- ℹ️ **[About](../about/index.md)** — Version info, plugins, and changelog
- 🛡️ **[Global Settings](../../../admin/settings/index.md)** — Instance-wide options (admin)
