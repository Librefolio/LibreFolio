# 📋 Account Links {: #account-links }

Every single-use link of the instance, and where it stands: invitations, password-reset links, email verifications, the setup link of the first administrator, the email change of a managed instance's owner, and the changes of address that users asked for from their Profile. The link itself never shows here: it shows only once, when it is created.

**Where:** **Users**, the **Account links** section, under the accounts.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="The Account links section, under the accounts"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📖 Read the Table {: #read-account-links }

| Column | What it shows |
|---|---|
| **Type** | *Invitation*, *Password reset*, *Email verification*, *Administrator setup* or *Email change* |
| **For** | The account the link acts on; for an invitation, the address written in it, or *Anyone with the link*; an **Admin** badge when the invitation creates an administrator |
| **Created by** | The administrator who created it; *—* when LibreFolio or the person asked for it (a verification, a reset from the login page) |
| **Created**, **Expires** | Date and time |
| **State** | *Open*; *Used*, with when and by whom; *Expired*; *Revoked*, with when |

The open links are in the first table. The closed ones — used, expired or revoked — are in **Closed links**, folded:
click it to open it. Each table sorts, filters, hides columns and pages through long lists, as every table of the app.

---

## 🚫 Revoke a Link {: #revoke-link }

1. Open the menu (⋮) of an open link and choose **Revoke**.
2. Confirm.

The link stops working at once, and an invitation frees its place.

- ✅ Revocable here: invitations, password-reset links, email verifications and the changes of address a user asked
  for from their Profile. Revoking the last one of a change of address cancels the request: the account keeps its
  address.
- 👑 The setup link of the waiting administrator is cancelled from its account:
  [Cancel Its Setup Link](waiting.md#cancel-setup).
- 🗝️ The email change of a managed instance's owner follows the address the host set: it is not revoked here.
