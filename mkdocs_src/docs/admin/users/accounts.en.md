# 👤 Accounts {: #accounts }

One row per account, oldest first. Click a row to open its actions, again to close them; the badges beside the
username say what state the account is in.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="An account's row open, with its actions"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The avatar is the picture the user chose in their [Profile](../../user/settings/profile/index.md); without one, the first
letter of the username. Your own row has no actions: it links to **Profile**, where you change your details or
[delete your account](../../user/settings/profile/index.md).

---

## 🏷️ The Badges {: #badges }

| Badge | Meaning |
|---|---|
| **You** | Your own account |
| **Admin** | An administrator: it manages the instance, its settings, its users and its invitations |
| **Deactivated** | The account cannot sign in and takes no place |
| **Protected** | The paying owner of a managed instance: nobody can deactivate, demote or delete it, reset its password or sign it out. Shown beside the other badges |
| **Waiting for setup** | The [initial administrator](../configuration_accounts/initial_admin.md#initial-admin), not active yet: nobody has used its setup link, nor set it up another way. In the place of **Deactivated**: see [Waiting for Its Setup Link](waiting.md#pending-setup) |
| **Waiting for verification** | An account that has not yet opened the verification link sent to its address, even after the link has expired. It cannot sign in and takes a place while the link is live. In the place of **Deactivated**: see [Accounts Waiting for Their Email](waiting.md#waiting) |
| **Email change pending** | The account asked for a new address from its [Profile](../../user/settings/profile/email-change.md#email-change-verified) and waits for the link sent to it: the email shown in the row is still the old one. Added beside the other badges, whatever the account's state. Its link is in [Account Links](account_links.md#account-links), where you can revoke it; you cannot confirm in the user's place |
| **No way in** | With a [sign-in provider](../configuration_accounts/sso.md#sso): the account cannot **sign in**: it has neither a password it may use nor a link to the provider. It may still be in, with a session opened before. Create a [link to get back in](reset_links.md#way-back), or use **Sign out everywhere** |

---

## 🚪 How an Account Signs In {: #ways-in }

With a [sign-in provider](../configuration_accounts/sso.md#sso) set up, the open row says how the person comes in: with the password, from the provider, with either, or not at all. **Last SSO sign-in** is the last time from the provider.

To keep someone out, **Deactivate** the account: removing them from the provider alone is not enough ([When a Person Leaves](../configuration_accounts/sso_people.md#person-leaves)).

---

## ⚙️ What Each Action Does {: #actions }

| Action | What it does | Asks to confirm |
|---|---|---|
| **Deactivate** | The account can no longer sign in and is signed out of every device. Brokers and transactions stay; its place is freed. Only for an active account | ✅ |
| **Reactivate** | The account signs in again, with its data; the old sessions do not come back. It takes a place again, so it needs a free one, unless it is [waiting for its email](waiting.md#waiting) with a live link (the place is already counted). For a deactivated account, one waiting for its email included, but not for the initial administrator [waiting for its setup link](waiting.md#pending-setup) | — |
| **Cancel setup link** | The setup link of the initial administrator [waiting for its setup](waiting.md#pending-setup) stops working, the one already handed over included; the account keeps waiting for a new link. Only for that account, in the place of **Reactivate**: see [Cancel Its Setup Link](waiting.md#cancel-setup) | ✅ |
| **Make administrator** | The account manages the instance too: settings, users and invitations | ✅ |
| **Remove administrator** | The account stays, as a regular user, and is signed out of every device | ✅ |
| **Password-reset link** | A link to choose a new password: see [Password-Reset Links](reset_links.md#reset-links) | Its own dialog |
| **Sign out everywhere** | The account is signed out of every device and signs in again on each one. It stays active | ✅ |
| **Restart the guides** | The next time LibreFolio is opened, the [Welcome Setup](../../user/getting-started/welcome.md#welcome-setup) and every guide start again, as for a new account. Data and preferences stay | ✅ |
| **Delete** | Removes the account for good: see [Delete an Account](delete.md#delete) | Its own dialog |

---

## 🔒 When an Action Is Off {: #action-off }

LibreFolio turns off the actions the server would refuse and explains why under the buttons:

| The panel says | Off | What you can do |
|---|---|---|
| *It is the only active administrator: it cannot be deactivated or demoted.* | **Deactivate**, **Remove administrator** | Make another account an administrator first |
| *The instance is full: free a place to reactivate it.* | **Reactivate** | Deactivate or delete another account, or revoke an invitation; the command line's `user activate` goes past the limit |
| *An administrator must be demoted before it can be deleted.* | **Delete** | **Remove administrator** first, then **Delete** |
| *It waits for its setup: it keeps its role until then.* | **Remove administrator**, for the initial administrator [waiting for its setup link](waiting.md#pending-setup) | [Cancel its setup link](waiting.md#cancel-setup), or **Delete** the account, with no **Remove administrator** first |
| *This administrator account activates through its setup link. If the link is lost, run «dev.py user setup-link» on the server, or ask your hosting provider.* | No **Reactivate**: **Cancel setup link** in its place | Have its setup link used, or give a new one: see [Waiting for Its Setup Link](waiting.md#pending-setup) |
| *This account is protected: nobody can deactivate, demote or delete it.* | **Deactivate**, **Cancel setup link**, **Remove administrator**, **Delete**, **Password-reset link**, **Sign out everywhere** | Nothing: the server refuses them for the **Protected** account |

- 👑 The instance always keeps an active administrator. Your own row has no actions: to step down, make another account an administrator, then ask them to remove your rights.

---

## 🔤 Usernames with an @ {: #usernames-with-at }

A new username cannot contain `@`: at sign-in, LibreFolio reads anything with an `@` as an email address. Registration, a change of username in the Profile and `user create` on the [command line](command_line/index.md) refuse it; a `LIBREFOLIO_ADMIN_USERNAME` with an `@` stops the server at startup ([The Initial Administrator](../configuration_accounts/initial_admin.md#initial-admin)).

Spaces, accented letters and signs such as `.`, `_`, `-` or `+` are fine.

??? info "Data from an earlier version"

    An account created by an earlier version may have an `@` in its username, for example `anna@example.com`:

    - 🏷️ the username stays as it is: nothing renames it. The user can change it in their own [Profile](../../user/settings/profile/index.md), to a name without `@`;
    - 🔑 the account signs in with its own email address. The username works at sign-in only while no account has it as its email address: a typed address names the account that owns it;
    - 📧 no other account can take that username as its email address, in any capitals: registration, the Profile, `user create` and `user set-email` refuse it with *Email already registered*. The account itself can take it as its own address.
