# ⏳ Waiting Accounts

Two kinds of account wait before they can sign in: a new account waiting for its email verification, and the
initial administrator waiting for its setup link. Both show a badge instead of **Deactivated**, and both already
hold their place.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-waiting" alt="The Users tab with an account waiting for its email and the initial administrator waiting for its setup link, each with its badge"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⏳ Accounts Waiting for Their Email {: #waiting }

With **Require Email Verification** on ([Global Settings](../settings/index.md)), a new account waits until its owner confirms the address with the link LibreFolio emails them. Until then:

- 🏷️ the row shows **Waiting for verification** instead of **Deactivated**, even after the link has expired. Point at or click the information icon next to the badge for the hint: *Its owner has not opened the verification link yet: signing in offers to send a new one. Reactivate lets the account in at once, without the email.*;
- 📏 it takes a place while its link is live: 24 hours after the last link was sent;
- ✅ **Reactivate** lets it in at once: it can sign in, and the links already sent stop working.

  With the link still live, no free place is needed (its own is already counted): it works even on a full instance, as `user activate` on the [command line](command_line/index.md) does, without a limit warning. With the link expired, a free place is needed, as for any deactivated account;
- 🗑️ **Delete** removes it, as any account;
- ⛔ the tab offers no **Deactivate** for an account that is not active. On the server, `user deactivate` keeps it but ends the wait: its links stop working, its place is free, the row shows **Deactivated** again, and it can sign in only once reactivated.

How the verification works, and its limits: [Email Verification](../email_flows/verification.md#verification).

---

## 👑 Waiting for Its Setup Link {: #pending-setup }

When LibreFolio creates the administrator of `LIBREFOLIO_ADMIN_EMAIL` at the first start, the account waits, not active, until someone opens its setup link and chooses the password, or sets it up another way (below): [The Initial Administrator](../configuration_accounts/initial_admin.md#initial-admin). Until then:

- 🏷️ the row shows **Waiting for setup** instead of **Deactivated**, even after the link has expired or been [cancelled](#cancel-setup);
- 📏 it takes a place, as an active account does;
- ⛔ the panel has no **Reactivate**: nobody knows its password, and activating it would also stop the setup link from working. In its place there is **Cancel setup link** ([below](#cancel-setup)), with its reason, as in [When an Action Is Off](accounts.md#action-off);
- 🔒 **Remove administrator** is off, with its reason ([When an Action Is Off](accounts.md#action-off)). To stop the link already handed over, cancel it; to stop the account altogether, delete it;
- 🗑️ **Delete** needs no **Remove administrator** first, unlike every other administrator;
- the other actions are those of any deactivated account.

The server refuses to activate it or to demote it. If such a change reaches the server anyway, for example from a list loaded before, the tab says *This administrator waits for its setup: it can be neither reactivated nor demoted here.* and nothing changes ([Administrator API](../../developer/architecture/access_control/admin_api.md#admin-user-api), for developers).

The ways out of the wait:

```mermaid
flowchart LR
    W["⏳ Waiting for setup<br>holds a place"] -- "setup link used,<br>or user activate" --> A["✅ Active"]
    W -- "user reset,<br>or a reset link used" --> D["Deactivated<br>no place held"]
    D -- "Reactivate<br>needs a free place" --> A
    W -- "Cancel setup link:<br>still waiting" --> W
    W -- Delete --> X["🗑️ Deleted"]
```

Only the setup link lets the administrator straight in. `user activate` makes the account active, but with a password
nobody knows until `user reset` or a reset link gives it one. A password set any other way leaves a deactivated
account, which needs a free place to come back.

### 🔁 A New Setup Link {: #new-setup-link }

The tab has no button to create one. **Where:** on the server, in LibreFolio's folder:

```bash
pipenv run ./dev.py user setup-link
```

The command prints the link: [A New Setup Link for the Initial Administrator](command_line/setup_link.md#setup-link). Once used, the account is active like any other.

### 🛠️ Set Up Another Way {: #setup-another-way }

The account stops waiting without its link, too:

| Where | How | Result |
|---|---|---|
| On the server | `user activate` | The command line does not refuse it, unlike the tab, and prints no limit warning: the account already holds its place. Its password stays the one nobody knows, until `user reset` or a reset link gives it one |
| On the server | `user reset` | A password is assigned. The account stays inactive until it is activated |
| In its panel, or on the server | A [password-reset link](reset_links.md#reset-links) used: from **Password-reset link**, or printed by `user reset-link` | As above: inactive until it is activated |

From then on every setup link stops working: the setup page says *This link has been withdrawn.*, and `user setup-link` finds no administrator waiting.

The tab shows it as any other account: **Deactivated** until it is active, with **Reactivate**. It takes no place any more, so **Reactivate** needs a free one. A reset link nobody uses leaves it waiting, as [cancelling its setup link](#cancel-setup) does.

---

## 🚫 Cancel Its Setup Link {: #cancel-setup }

When the link went to the wrong person, or someone else may have seen it (a forwarded email, the server's log).

**Where:** the row of the account **Waiting for setup**, **Cancel setup link** button. On the server, `user deactivate` on this account cancels the link the same way.

1. Open the row and click **Cancel setup link**.

    The dialog asks *Cancel the setup link of {username}?* and explains: *The link already handed over stops working. The account keeps waiting for its setup: a new link comes from «dev.py user setup-link» on the server, or from your hosting provider.*

2. Click **Cancel the link**.

    A message confirms: *The setup link of {username} no longer works.*

What happens:

- 🔗 every setup link of the account stops working, the one handed over included: whoever opens it reads *This link has been withdrawn.* and cannot set the account up;
- ⏳ the account keeps waiting: the row still shows **Waiting for setup**, it keeps its place, and it cannot be reactivated here;
- 🔁 to let the administrator in, give a new link with `user setup-link` on the server (above). Restarting the server with the same `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` gives no new link: the instance has already seen that token.

  Each start logs a warning that the setup link was withdrawn, and asks to run `dev.py user setup-link` or to set a new token.

??? info "Special cases"

    | Case | What happens |
    |---|---|
    | The administrator completed the setup after your list was loaded | Nothing to cancel: LibreFolio changes nothing and says *This administrator completed its setup in the meantime: nothing was changed.* The tab reloads: the row shows an active administrator, with **Deactivate** in the place of **Cancel setup link**; its owner has signed in |
    | You want to remove the account | **Delete** ([Delete an Account](delete.md#delete)), with no **Remove administrator** first. The account is deleted with its setup links, the place is freed and nobody waits for a setup any more: `user setup-link` finds nobody, and the `LIBREFOLIO_ADMIN_*` variables create nothing at the next starts, since the instance has accounts |
    | You want to remove it, but the setup was completed in the meantime | Nothing is deleted: the dialog says *An administrator must be demoted before it can be deleted.*, since it is now an active administrator |
