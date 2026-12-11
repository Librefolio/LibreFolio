# ✉️ Invitations {: #invitations }

An invitation is a link that lets one person create their own account, with the username, email and password they
choose. You create it, and you hand it over.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="An invitation link, just created"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Invite Someone {: #invite-someone }

**Where:** **Users**, **Invite** button. On the server: `pipenv run ./dev.py user invite` ([command line](command_line/index.md)).

1. Click **Invite**.

2. Optional: write their address in **E-mail (optional)**.

    It is only a note of whom the invitation is for: the link works for whoever opens it. The list of invitations shows it, and the registration form starts from it, editable.

3. Tick **Administrator** if the new account should manage the instance.

4. Click **Create the link**.

    *Share this link: it works once, for 7 days.* Check the [server address](share_link.md#server-address), click **Copy** and send the link yourself (message or email), or let LibreFolio send it: [Send by Email](share_link.md#send-by-email).

5. Click **Done**.

    The invitation appears in [Account links](account_links.md#account-links). The person opens the link and creates the account with the username, email and password they choose: [Getting Started](../../user/getting-started/index.md) shows what they see.

---

## 📌 Good to Know {: #invitation-rules }

- 🔗 The link is shown only once, when you create it. If it gets lost, revoke the invitation and create a new one.
- 📏 An invitation takes a place from when you create it until it is used, revoked or expires; the account it creates then takes that place.
- 🔤 An email address belongs to one account only, whatever its capitals (`Anna@example.com` is `anna@example.com`), but only the letters A to Z are compared this way: `Émile@example.com` and `émile@example.com` are two different addresses.
