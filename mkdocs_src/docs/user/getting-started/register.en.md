# 📝 1. Register Your Account

Your account is your username, your email and your password: you choose them on the registration form.

<div class="lf-screenshot-carousel" data-carousel="register-form" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="auth" data-name="02-register-empty" data-title="Empty form"
         alt="The registration form, empty: Email, Username, Password and Confirm Password, the Register button and the Sign in link">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="auth" data-name="03-register-filled" data-title="Password strength"
         alt="The registration form filled in, with the strength bar on Very Strong and the password requirements all ticked">
</div>

1. Open your LibreFolio address (for example `http://localhost:6040`): the login page appears.
2. Click **Register here**.
3. Fill in your details, then click **Register**.

| Field | Rule |
|---|---|
| 👤 **Username** | Unique, 3 to 50 characters, without `@`: you sign in with it. Spaces, accented letters and signs such as `.`, `_`, `-` or `+` are fine |
| 📧 **Email** | A valid address; it works for signing in too |
| 🔑 **Password** and **Confirm Password** | Every requirement of the list under the field; the strength bar says when it is strong enough |

A username with an `@` is refused: when you sign in, LibreFolio reads anything with an `@` as an email address. The
form says *The username cannot contain @: to sign in, you can always use your email address.*

!!! info "First User = Admin"

    The very first account to register becomes the **administrator**: it manages the instance-wide
    **[Global Settings](../../admin/settings/index.md)** and every admin feature.

??? note "No **Register here** on the login page"

    Your administrator lets people in only with an invitation link, or has closed sign-ups: ask them for an
    invitation, or for an account. With an invitation, see [below](#invitation-link).

---

## ✉️ If You Received an Invitation Link {: #invitation-link }

An administrator can invite you with a link of your own, by message or by email (*You are invited to LibreFolio*,
with a **Create your account** button).

1. Open the link. The registration form shows a note that you have been invited, and a second one when the
   invitation makes you an administrator.
2. Your email address is already filled in if the administrator wrote it on the invitation: you can change it.
3. Choose your username and password, then click **Register**.
4. Back on the login page, with a confirmation: sign in with your new account.

- ⏱️ An invitation link works once, for 7 days. If the page says it has expired, has been used or withdrawn, or is
  not valid, ask your administrator for a new one.
- 🔒 As soon as the page opens, the address bar loses the secret part of the link. Keep the message: if the page says
  the link is incomplete, open it again from there.
- 🚪 If the page says that registration is disabled, the administrator has closed sign-ups for now: ask them.
- 🪪 If the page has a button with the name of a sign-in provider, press it to use the account you have there: you choose no
  password, and your email address is the one of the provider.
- 📬 If the instance asks you to confirm your email, do it before you sign in ([below](#verify-email)).

---

## 📬 If LibreFolio Asks You to Confirm Your Email {: #verify-email }

Some instances ask every new account to confirm its email before the first sign-in. Then, after **Register**:

1. The login page says that your account is created and that an email with a link is on its way, valid 24 hours.
   You cannot sign in yet.
2. Open the email *Confirm your email address* and click **Confirm my email address**. If the button does not work,
   copy into your browser the address written under it.
3. The LibreFolio page that opens asks you to confirm: click **Confirm my email address** there too. You are back on
   the login page, with a confirmation: sign in.

The second click is there because some email services open the links of a message by themselves, to check them: it
makes sure that you are the one who confirms. If you did not sign up on this instance, close the page: nothing
happens.

### 📭 No Email, or a Link That Does Not Work {: #no-email }

Look in the spam folder first. Then sign in with your username and password: LibreFolio says that your address is not
verified yet, and offers **Send the link again**.

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="login-verify-email"
         alt="The login page after a sign-in with an address not verified yet: a blue notice to open the link of the activation email or ask for a new one, with the Send the link again button, above the username and password fields">
</div>

| The page says | What to do |
|---|---|
| The activation email could not leave now (too many sign-ups from your network in the hour, or too many emails from the instance) | Your account exists, but no email is on its way. Wait the minutes the page names, then sign in: you are offered **Send the link again** |
| The link has expired | Sign in the same way: you are offered a new link. If the instance has no free place left meanwhile, ask your administrator |
| The link has already been used | Your account is probably active already: sign in |
| You asked too often, or after too many wrong passwords | It says in how many minutes you can ask again |

The link works once; a new one replaces the older ones. As with an invitation, the address bar loses the secret part
of the link as soon as the page opens: keep the email until your account is active.

---

## 🔗 Related

- ✉️ **[Invitations](../../admin/users/invitations.md)** — How an administrator invites you

<nav class="lf-step-nav" markdown>
[← Getting Started](index.md){ .lf-step-nav__prev }
[2. Log In →](sign-in.md){ .lf-step-nav__next }
</nav>
