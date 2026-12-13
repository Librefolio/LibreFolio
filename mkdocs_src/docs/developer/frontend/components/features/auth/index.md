# 🔐 Authentication Components

The UI of signing in and of the account links: login, registration and the forgot-password card, the pages that open
an invitation, a password reset or the initial administrator's setup link, the password fields, the hand-over to
onboarding after a login, and the open-registration warning. The code lives in `lib/features/auth/`; the pages are in
`routes/`, outside the `(app)` group.

!!! note "Card components, not modals"

    The `*Card` components are card-style forms drawn inline on their page, not modal overlays: they do **not** extend
    `ModalBase`. A few keep a `*-modal` test id (`login-modal`, `forgot-modal`, `reset-password-modal`).

<div class="screenshot-container" style="margin: 1rem 0 2rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 600px;">
    <img class="gallery-img" data-category="auth" data-name="01-login" alt="Login Page" style="width: 100%; display: block;">
</div>

```mermaid
flowchart LR
    Login["Login page /"] --> Cards["LoginCard · RegisterCard<br>ForgotPasswordCard"]
    Links["/invite · /reset-password · /setup"] --> Forms["RegisterCard · ResetPasswordCard<br>SetupCard"]
    Cards -->|"signed in"| Gate["Onboarding gate"]
    Forms -->|"/setup signs in"| Gate
    Forms -->|"flash message"| Login
```

---

## 📚 Pages

- 🔑 **[Sign-in cards](sign-in-cards.md)** — `LoginCard`, `RegisterCard` and its registration errors, `ForgotPasswordCard`
- 🔗 **[Account link pages](link-pages.md)** — `/invite`, `/reset-password`, `/setup`, the email link pages, a `401` there
- 🧱 **[Link page cards](link-cards.md)** — `AuthPageFrame`, `AuthCard`, `LinkStatusCard`, `ResetPasswordCard`, `SetupCard`
- 🧩 **[Helper modules](modules.md)** — the `.ts` modules of `lib/features/auth/`
- 🔒 **[Password fields](passwords.md)** — the password-manager contract, `PasswordStrength`, `PasswordInput`
- 🚪 **[After the login](after-login.md)** — the onboarding gate, the open-registration warning

---

## 🧪 Tests

- `./dev.py test front-utility core-unit`: `authFlash.test.ts`, `linkToken.test.ts`, `registrationErrors.test.ts`
  (with the blocked instance), `passwordRules.test.ts`, `localHost.test.ts` and `openRegistrationNotice.test.ts`, and,
  in `lib/api/zodios-client.test.ts`, the describe of the [401 on a link page](link-pages.md#link-page-401).
- `./dev.py test front-utility component-unit`: `AuthCard.test.ts`, `AuthPageFrame.test.ts`,
  `AuthPageFrame.managed.test.ts` (APM-01…05: the coffee link only once the answer says `selfhosted`),
  `AuthPageFrame.legal.test.ts` (APL: the legal line on every frame, its links, colour roles only),
  `ForgotPasswordCard.managed.test.ts`, `LinkStatusCard.test.ts` (with `hintKey`), `ResetPasswordCard.test.ts`,
  `SetupCard.test.ts`, `LoginCard.test.ts`, `RegisterCard.test.ts`.
- The pages, in the same group: `routes/page.authFlash.test.ts`, `routes/invite/page.test.ts`,
  `routes/reset-password/page.test.ts`, `routes/setup/page.test.ts`.
- `./dev.py test front-utility auth-links` (`frontend/e2e/auth-links.spec.ts`): the invitation and reset pages in a
  browser, on links an administrator issues over the API — the token leaving the address bar, an invitation used then
  read again as consumed, a reset after which only the new password signs in.
