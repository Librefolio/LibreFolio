# 🔑 Password-Reset Links {: #reset-links }

When someone has forgotten their password, send them a link to choose a new one by themselves. With email, they can also ask for one from the login page: [Forgotten Passwords](../email_flows/forgot_password.md#forgot-password).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-reset-link" alt="The password-reset link dialog, with the link ready to copy"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Create a Reset Link {: #create-reset-link }

**Where:** the account's row, **Password-reset link** button. On the server: `pipenv run ./dev.py user reset-link <username>` ([command line](command_line/index.md)).

1. Open the row and click **Password-reset link**.

    The dialog explains: *A single-use link to set a new password, valid 30 minutes. The links created before for this account stop working.*

2. Click **Create the link**.

3. Check the [server address](share_link.md#server-address), click **Copy** and send the link, or click **Send by email** ([Send by Email](share_link.md#send-by-email)). Then **Done**.

    The person opens the link and chooses the password: [Getting Started](../../user/getting-started/index.md).

---

## 📌 Good to Know {: #reset-link-rules }

- ⏱️ The link works once, for 30 minutes; only the newest link of an account is valid.
- 🔒 It also stops working as soon as the person changes their password or email address, or when you run `user reset` or `user set-email` on the [command line](command_line/index.md).
- 🚪 Creating the link signs nobody out. When the person sets the new password, the account is signed out of every device.
- 🔗 The link is shown only once: if it gets lost, create a new one.
