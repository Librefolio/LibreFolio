# 👤 Profile

The **Profile** tab manages your **identity** in LibreFolio: who you are and how you sign in.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile"
         alt="The Profile tab, locked: the pencil and book icons at the top right, the avatar, the Username and Email fields, the Account Created date, and the Security block with the Change Password, Download my data and Delete Account buttons">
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
- **[🔑 Change Password](password.md){: #change-password }** — no unlock needed
- **[🪪 SSO Account](sso.md){: #sso-account }** — signing in from your administrator's provider, where there is one
- **[🗑️ Delete Account](delete-account.md){: #delete-account }** — what goes with your account, and what stays

---

## 📦 Your Data {: #your-data }

**Download my data** saves a ZIP with what is yours in this instance. No unlock is needed.

1. Click **Download my data**: the browser starts saving the file at once.
2. Open the ZIP and read its `README.md`, written in your language: it says how to import each file back.

| In the ZIP | What it holds |
|---|---|
| `brokers/` | The transactions of every broker you can see, and the original reports of the brokers you own |
| `assets/`, `fx/` | The prices and events of the assets in your transactions, and the exchange rates of your currencies |
| `files/` | The files you uploaded |
| `account/` | Your profile, settings and plugin settings, to read only. A plugin key is never there: only whether it is set |

Each file goes back in on its own, here or on another instance. Transactions use the
[Generic CSV](../../transactions/import/generic-csv.md) import; prices, events and rates use **Import CSV** in their
[data editor](../../assets/detail/data-editor.md).

You can start one download at a time, and another one five minutes after the last. With years of data and many reports
it can take a few minutes.

??? info "Transfers between two brokers"

    Each broker has its own file, so a transfer comes back as two separate rows. Import both brokers, then link the two
    rows with the suggestions of the [bulk workspace](../../transactions/bulk-workspace.md).

---

## 🔗 Related

- 🎛️ **[User Preferences](../preferences.md)** — Language, base currency, and theme
- ⚙️ **[Settings Overview](../index.md)** — General settings summary
- ℹ️ **[About](../about/index.md)** — Version info, plugins, and changelog
- 🛡️ **[Global Settings](../../../admin/settings/index.md)** — Instance-wide options (admin)
