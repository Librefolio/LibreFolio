# 📏 Places and Sign-ups {: #places }

At the top of the **Users** tab, a counter says how many places are taken, and a selector says who can sign up.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="The Users tab: places, accounts and account links"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 The Places Taken {: #places-count }

The header counts the places: **3 / 10 accounts** with a user limit, **3 accounts** without.

| Takes a place | |
|---|---|
| Active account | ✅ |
| Open invitation | ✅ |
| Account [waiting for its email](waiting.md#waiting) | ✅ while its link is live |
| Initial administrator [waiting for its setup link](waiting.md#pending-setup) | ✅ |
| Deactivated account | ❌ |

**Where the limit is set:** in LibreFolio's `.env`, with `LIBREFOLIO_MAX_USERS`: [When the Instance Is Full](../configuration_accounts/user_limit.md#user-limit).

---

## 🚫 When Invite Is Off {: #invite-off }

| Why | What the tab says | What you can do |
|---|---|---|
| 🚫 The instance is full | A banner: *The instance is full: no new invitation until you deactivate or delete an account, or revoke an invitation.* Not even a deactivated account can be reactivated, unless it is [waiting for its email](waiting.md#waiting) with a live link | Deactivate or delete an account, or revoke an invitation |
| 🔒 The **Registration** global setting is **Closed** | It tells you to change it in [Global Settings](../settings/index.md), «Who Can Sign Up» | Change it there, or in [Who Can Sign Up](#registration) below |
| 🔒 The server closes registration with `LIBREFOLIO_REGISTRATION` | It names the variable | Only the server's configuration can open it again |

---

## 🚪 Who Can Sign Up {: #registration }

**Where:** the **Who can sign up** selector, next to **Invite**. It is the **Registration** global setting, the same as in [Global Settings](../settings/index.md) («Who Can Sign Up»).

1. Choose **Open**, **By invitation** or **Closed**.

    The choice is saved at once, with no **Save** button, and the tab reads the setting again.

- ⚠️ Only **Open** asks you to confirm first: it lets in anyone who reaches the login page. If you cancel, the mode stays as it was.
- 🔒 If the server sets the mode with `LIBREFOLIO_REGISTRATION`, the selector is off and the tab names the variable.
