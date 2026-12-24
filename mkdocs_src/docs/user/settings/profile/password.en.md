# 🔑 Change Password

The **Change Password** button of the [Profile](index.md) tab needs no unlock. Do you only sign in from a
provider? Then you may have no password to change: [SSO Account](sso.md#email-and-password).

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal"
         alt="The Change Password dialog over the Profile tab: the Current Password, New Password and Confirm New Password fields, and the Cancel and Save buttons">
</div>

1. Type your **current password**.
2. Type a **new password** that meets every rule of the checklist under the field: at least 8 characters, an
   uppercase letter, a lowercase letter, a number and a special character. It must differ from the current one.
3. Type it again in **Confirm New Password**, and click **Save**.

You stay signed in here. Every other device signed in to your account is signed out, and any password-reset link sent
to you before the change stops working.

---

## ✅ The Checklist {: #checklist }

The checklist follows what you type, and the server applies exactly the same rules.

- Letters of any alphabet count: `É` is an uppercase letter, `é` a lowercase one.
- A special character is anything that is neither a letter, a number nor a space, such as `!`, `_` or `€`.
- If the server still refuses the new password, the dialog says *Password does not meet security requirements*, and
  the checklist shows which rules are missing.

---

## ⏳ Too Many Wrong Passwords {: #too-many }

Wrong current passwords and failed sign-ins with your username from the same address count together, as for
[the email](email-change.md#type-password). After 10 in 15 minutes, both the change and the sign-in with your username
from that address are refused for up to 15 minutes, even with the right password.

The dialog then says *Too many wrong passwords: wait a few minutes and try again.* It keeps what you typed in its
three fields: try again once the wait is over.

---

## 🔗 Related

- 📧 **[Changing Your Email](email-change.md)** — The address a password-reset link goes to
- 📧 **[If You Forgot Your Password](../../getting-started/sign-in.md#forgot-password)** — Reset it from the sign-in page
