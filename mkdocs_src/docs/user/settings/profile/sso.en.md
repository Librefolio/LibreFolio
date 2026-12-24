# 🪪 SSO Account {: #sso-account }

If your administrator connected LibreFolio to a sign-in provider, you can use the account you have there instead of
typing a password. Its button on the login page, **Sign in with …**, carries the provider's name.

The **SSO account** row is in the **Security** block of your [Profile](index.md). No row? This LibreFolio has no provider.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile-sso"
         alt="The Security block of the Profile tab: Change Password, the SSO account row, linked to Family ID, with its Unlink button, Download my data and Delete Account"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Link Your Account {: #link }

For an account you already have, opened with a password:

1. Click **Link SSO account**.
2. Type your LibreFolio password: it checks that it is you.
3. Sign in at the provider. You come back to your Profile, with your account linked.

From then on you sign in with either. When LibreFolio can send emails, it tells you that a link was made.

!!! warning "It was not you who made the link"

    1. Tell your administrator at once.
    2. Click [**Unlink**](#unlink): until you do, whoever made the link can still sign in.
    3. [Change your password](password.md): it also closes the other sessions.

An account created **from** the provider is linked from the start.

!!! warning "A yellow notice in this row: act before you leave"

    Your administrator may let only the provider in, or your account may have no way in left. You are still inside, but
    when this session ends you stay out. Link your account now or, if the notice says so, ask an administrator for a link
    to get back in.

---

## ✂️ Unlink It {: #unlink }

Click **Unlink**: from then on only your password signs you in. You can link it again whenever you like. The button is off
when the provider is your only way in; the row says why.

Unlinking signs no device out. To close the other sessions at once, [change your password](password.md) too.

---

## ⏳ How Long You Stay In {: #session }

After signing in from the provider you stay in for 24 hours at most; then the login page asks you to press its button
again. If you are still signed in at the provider, that is one click.

---

## 📧 Your Email and Your Password {: #email-and-password }

If you have no password, and only sign in from the provider:

- **Email**: you change it at the provider, not here. It arrives at your next sign-in; **Synchronise** fetches it at
  once, and signs your other devices out. The provider must have verified the new address.
- **Password**: you have none, and need none. If you want one, and passwords are allowed to you, ask an administrator for
  a [link to get back in](../../getting-started/sign-in.md#password-reset-link): you choose it from there.

---

## 🔗 Related

- 🔐 **[Log In](../../getting-started/sign-in.md)** — The login page, and what to do when you cannot sign in
- 🔑 **[Change Password](password.md)** — For an account that has one
