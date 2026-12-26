# 📧 Changing Your Email {: #email-change }

Your email is how your account can be recovered, so a new address asks for your current password. When your instance
can send emails with links, it also waits until you confirm it from the new address.

??? info "You sign in only from a provider"

    Without a LibreFolio password, your email comes from the provider: you change it there ([SSO Account](sso.md#email-and-password)).

---

## 🔑 Type the New Address and Your Password {: #type-password }

1. Unlock the [Profile](index.md) tab and type the new address in **Email**.
2. A **Current Password** field appears under it: *To change your email, enter your current password. Your other
   devices will be signed out.* Type your password; until then the email's save button and **save all** stay
   disabled.
3. Save.

| The tab says | What to do |
|---|---|
| *Current password is incorrect* | Your new email stays in its field and the password is emptied: type it again, then save |
| *Too many wrong passwords: wait a few minutes and try again.* | Wrong passwords here and failed sign-ins with your username from the same address count together: after 10 in 15 minutes, both are refused for up to 15 minutes. Both fields keep what you typed: save again once the wait is over |
| Another reason, such as an address another account already uses (as its email or its username, in any capitals) | Your current email comes back |

??? info "Only the capitals changed"

    `Anna@example.com` for `anna@example.com` is still your address: no password, the change is saved at once, no
    device is signed out and the address stays verified. Only the letters A to Z match this way: `Émile@example.com`
    and `émile@example.com` are two different addresses.

---

## ✅ Confirming the New Address {: #email-change-verified }

When your instance can send emails with links, a new address is **not used until you confirm it**: it must be
reachable, and you must be the one who opens it.

1. Save the new address with your current password. Your account keeps its current email, and you stay signed in
   everywhere. A blue box under **Email** shows the address waiting, **written in full** so a typo shows, when its
   link expires, **Send again** and **Cancel the request**.
2. LibreFolio emails a link, valid **24 hours**, to the **new** address. The address you have now gets a notice that
   a change was requested, with nothing of the new address, and the advice to change your password if it was not you.
3. Open the link and press **Confirm the new address**. LibreFolio opens your Profile with the new address, already
   verified. You stay signed in on that browser; every other device is signed out.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile-email-pending"
         alt="The Profile tab with a change of address waiting: under Email, the current address, and a blue box Waiting for confirmation with the new address in full, the time its link expires, and the Send again and Cancel the request buttons">
</div>

### 🔗 What the Link Page Shows {: #link-page }

The link confirms only from inside your account. As soon as it opens, before any click, the page checks the link
without using it:

| In that browser | The page shows |
|---|---|
| The account that asked for the change is signed in | **Confirm the new address**: one click is enough |
| Nobody is signed in (a private window, another browser) | A button to sign in with that account; you come back to the page, where one click confirms |
| Another account is signed in | That the link belongs to another account, never which one. Its button signs that account out and opens the sign-in |
| The link no longer works: cancelled, replaced, used, expired or incomplete | That it does not work, with the way back to the sign-in. Nothing changed: ask again from your Profile |

So someone who gets the link by mistake can do nothing with it, and the link stays valid for you. A mail program that
opens links by itself confirms nothing either: only the click on **Confirm the new address** does.

### ⏳ While the Address Waits {: #while-waiting }

- **Send again**: a new link, with a new expiry; the earlier one stops working once the new email has gone. At least
  60 seconds apart, at most 5 confirmation emails an hour.
- **Cancel the request**: the link stops working and your address stays.
- The request is also cancelled when you change or reset your password, deactivate the account or ask for another
  address, and when an administrator revokes the link from the Users tab.
- **If the email does not go**: the tab says why (*The email could not be sent*, email is unavailable now, too many
  were asked). Your address is unchanged and nothing waits: LibreFolio never changes it without the confirmation.
- **If the address is taken meanwhile**: *This link no longer works* shows when you press **Confirm the new address**.

---

## 📬 Once the Address Has Changed {: #changed }

Without email links, the address changes as soon as you save; with them, when you confirm. Then:

- you stay signed in on the device where you did it; every other device is signed out;
- any password-reset link sent before the change stops working, even one still waiting in your old mailbox;
- when your instance can send emails, the old address gets a notice of the change, with nothing of the new one, and
  what to do if it was not you; the new address gets a confirmation that it is now your account's, with nothing of the old one. If one
  does not arrive, check the spam folder too.

!!! info "Why your password"

    A password-reset link sent to your address lets whoever reads it choose a new password. Without this check,
    someone with a moment inside your open session (a computer left unlocked, a stolen session cookie) could put their
    own address on your account and keep it for good.

---

## 🔗 Related

- 🔑 **[Change Password](password.md)** — The same limit on wrong passwords
- 📬 **[If LibreFolio Asks You to Confirm Your Email](../../getting-started/register.md#verify-email)** — Confirming an address at sign-up
