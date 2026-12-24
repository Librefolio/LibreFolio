# 👥 SSO: Who Comes In from the Provider {: #sso-people }

The provider says **who** a person is. LibreFolio decides whether they have an account, and what they may do with it: the
provider never makes anybody an administrator, and never deactivates an account.

---

## 🆕 The First Sign-in of a Person {: #first-sign-in }

Whoever has no linked account yet gets a new one under the same rule as every
[registration](../settings/registration.md#registration):

| Registration | A person from the provider without an account |
| --- | --- |
| **Open** | Gets one at the first sign-in |
| **By invitation** (default) | Gets one only through an invitation link, with the provider's button on its page |
| **Closed** | Does not come in |

!!! warning "Open registration lets in everyone the provider knows"

    With **Open** and no [`LIBREFOLIO_OIDC_ALLOWED_GROUP`](sso.md#librefolio-oidc-allowed-group), anyone with an account
    at the provider gets one here. With a public provider, where anybody can sign up, that means **anyone at all**. Keep
    **By invitation**, or name a group. The start log warns about it.

- The username is the one of the provider, with a number added when it is already taken here.
- The account has no password. Its [user limit](user_limit.md#user-limit) is the one of every other.

**Somebody who already has an account here** is not recognised by their email address: *An account with your email address
already exists, but it is not linked*. They link it themselves, once, from their
[Profile](../../user/settings/profile/sso.md#link). If they cannot sign in, you give them a
[link to get back in](../users/reset_links.md#way-back).

??? info "Why LibreFolio does not match the email address"

    Whoever controls an address at the provider would take over the account that has it here. With the password asked
    once, only its owner can link it.

---

## 📧 The Email Address {: #sso-email }

An account without a password follows the provider: an address changed there arrives here at the next sign-in, and the
old address gets a notice when LibreFolio can send emails. An account with a password changes its own, from the Profile.

This holds only for an address the provider says it has **verified**. For one it has not:

- with [Require Email Verification](../settings/what_each_setting.md#setting-require-email-verification) on, a new account
  waits for the link that LibreFolio sends;
- a changed address stays out, and the account keeps the one it has.

---

## 🚪 When a Person Leaves {: #person-leaves }

!!! warning "Removing someone from the provider is not enough"

    The provider does not tell LibreFolio. Who has a password here still signs in with it, and who is already in stays
    in. **Deactivate the account in the [Users](../users/accounts.md#actions) tab**: it is signed out at once, and its data
    stays.

If you only remove the person from the provider, or from the group:

| How they were in | When they are out |
| --- | --- |
| From the provider | At most 24 hours after their last sign-in |
| With the password | Never, while the password works; the session lasts as long as [Session Duration](../settings/what_each_setting.md#setting-session-duration) says, up to a year |

**Somebody deleted and created again** at the provider is a new person for LibreFolio, even with the same name and
address. Give them a [link to get back in](../users/reset_links.md#way-back): their data is still here.

---

## 🔁 Changing or Removing the Provider {: #change-provider }

The links belong to one provider, the one of `LIBREFOLIO_OIDC_ISSUER`. With another address, or none, they open nothing.

!!! warning "Whoever has no password stays out"

    After the change, an account without a password has no way in: yours too. A new address of the same provider counts as
    another provider.

1. **Open the password to everyone first**: set
   [**Password Sign-in**](password_login.md#password-login) to **Everyone**. If `.env` fixes the choice, the setting is
   locked: write `LIBREFOLIO_PASSWORD_LOGIN=on` there instead.
2. In the **Users** tab, open the row of each account: it says
   [how the person signs in](../users/accounts.md#ways-in). Make sure that at least one administrator, you first of all,
   has a password.
3. Change or remove the variables in `.env`, then restart LibreFolio.
4. In the **Users** tab, the accounts left out have the badge **No way in**. Create a
   [link to get back in](../users/reset_links.md#way-back) for each one: with it they link the new provider, or choose a
   password.
5. Once everybody has linked the new provider, put **Password Sign-in**, or `LIBREFOLIO_PASSWORD_LOGIN`, back to what it
   was: step 1 left the password open to everyone. With no provider any more, there is nothing to put back.

!!! warning "Step 1 matters even if you have a password"

    With **Nobody** still in force and a new address, no link counts and no password works: nobody comes in, you
    included. If you remove the provider while `.env` still says `admins` or `off`, the server does not start.

If you are the one left out, get the link on the server:
[`user reset-link`](../users/command_line/reset_link.md#reset-link).

??? info "Going back to the earlier provider"

    The old links are kept, so with the earlier address the accounts come in as before. An account that used a link to get
    back in, or pressed **Unlink**, has lost its old one.

---

## 🚧 On a Blocked or Full Instance {: #closed }

The provider may be somebody's only door, so the button keeps working while the instance is blocked by its host, or
[over its user limit](user_limit.md#user-limit-over):

- **who already has a linked account** comes in, and sees the page of the block or, as an administrator, the choice of
  who keeps the access;
- **nobody else does**: no account is created, no link is made, no address changes. The attempt does not use up an
  invitation.
