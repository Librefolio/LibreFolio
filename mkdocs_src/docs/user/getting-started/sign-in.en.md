# 🔐 2. Log In

After registering, you are back on the login page.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="01-login"
         alt="The sign-in card: the Username or Email field, the Password field, Forgot Password?, the Login button and the Register here link">
</div>

1. Type your username exactly as you chose it, capitals included, or your email address.
2. Type your password and click **Login**.

If LibreFolio asked you to confirm your email address, open the link it emailed you first:
see [If LibreFolio Asks You to Confirm Your Email](register.md#verify-email). Under the card, as on every sign-in
page, one line holds the [legal notice](../settings/about/index.md#legal-notice) of your instance.

!!! note "Too many login attempts"

    After 10 wrong passwords in 15 minutes for the same username or email from one IP address, or 50 from that IP
    address, the page says *Too many login attempts: wait a few minutes and try again.* Even the right password is
    then refused for up to 15 minutes.

    Your administrator can also let you in at once, by restarting LibreFolio.

??? info "Data from an earlier version"

    An account may have a username with an `@`, such as `anna@example.com`. Sign in with your email address instead.

---

## 🪪 If There Is a "Sign in with …" Button {: #provider }

Your administrator connected LibreFolio to a sign-in provider: with that button you come in with the account you have there, without a LibreFolio password. If it is the only thing on the page, it is the only way in.

- ⏳ You stay in for 24 hours at most, then press the button again.
- 🔗 **You already have an account here?** Sign in with your password once, then link it from your Profile: [SSO Account](../settings/profile/sso.md#link).
- 🆘 **It does not let you in?** The page says why and whom to ask. If you have no user there any more, or have a new one, an administrator of LibreFolio gives you a [link to get back in](#password-reset-link): your data is still here.

---

## 📧 If You Forgot Your Password {: #forgot-password }

On the login page, click **Forgot Password?**. When your instance can send emails, the page starts with a form:

1. Type your username or your email address, then click **Email me a reset link**.
2. The page answers *Email sent: check your spam folder too.*, the same whether an account matches
   or not: look in your inbox, and in the spam folder.
3. Open the email *Reset your LibreFolio password* and click **Choose a new password**. The page
   that opens is the one of a link sent by an administrator: follow
   [If an Administrator Sent You a Password-Reset Link](#password-reset-link) from step 2.

- ⏱️ The link works once, for 30 minutes.
- 📭 No email after a few minutes? The account may be deactivated or registered with another
  address, or the requests came too close together: try again later, or ask your administrator.
- ⏳ After a request, the button counts down 5 minutes before you can ask again: the server sends at
  most one email every 5 minutes for the same account. Reloading the page keeps the countdown.
- 💻 When your instance cannot send emails, the page shows instead the command your administrator runs on the server
  to reset a password: ask them.

---

## 🔑 If an Administrator Sent You a Password-Reset Link {: #password-reset-link }

Your administrator can also send you a link to choose a new password yourself, by message or by
email.

1. Open the link: the page shows the account it belongs to.
2. Type the new password twice: it must meet the rules shown under the field.
3. Click **Set the new password**. You are back on the login page, with a confirmation: log in with
   the new password.

- ⏱️ The link works once, for 30 minutes. If the page says it has expired, has already been used or
  has been withdrawn, ask for a new one: each new link withdraws the ones sent before it.
- 🚪 Setting the new password signs your account out on every device: log in again with the new
  password on each of them.
- 🪪 If the page is called **Get back into LibreFolio**, you can also link your user of the provider with its button,
  or only that: no password is needed then.

---

## 🔗 Related

- 🔑 **[Change Password](../settings/profile/password.md)** — Change it from your Profile once signed in

<nav class="lf-step-nav" markdown>
[← 1. Register Your Account](register.md){ .lf-step-nav__prev }
[3. Welcome Setup & Quick Tour →](welcome.md){ .lf-step-nav__next }
</nav>
