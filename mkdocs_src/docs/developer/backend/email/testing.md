# 🧪 Testing Email {: #testing }

The email service has its own backend suites, Vitest files beside the frontend modules, and four Playwright specs. No
test touches a real network or waits for a real hour. This page lists the suites, then the rules every email test
follows.

---

## 🐍 Backend Suites

The files are under `backend/test_scripts/`.

| Selector | File (IDs) | What it pins |
|----------|------------|--------------|
| `./dev.py test services email-config` | `test_services/test_email_config.py` (EMC-001…021) | The accessors: blank as unset, the three modes and their ports, the port and the hourly limit in ASCII digits, one mailbox for From and Reply-To (no CR or LF, no second address), the password exactly as `env_secret()` gives it, `EmailConfigError` naming the variable and never the password, nothing cached |
| `./dev.py test services email-messages` | `test_services/test_email_messages.py` (EMM-001…056) | Languages and kinds, keyword-only builders, `http(s)` links only, escaping, no user value in a subject, Babel durations, the catalogue guard, the headers and parts of `compose_message()`, exactly one recipient; every shown value on one line; the kinds a stranger can address taking no `username` nor any part of the other address, while the trusted kinds greet by name |
| `./dev.py test services email-delivery` | `test_services/test_email_delivery.py` (EMD-001…051) | The fake server and `closed_port()`; `deliver()` and its error codes (TLS never falls back to plain text, a bad `QUIT` is a success, the certificate verified, `SMTPUTF8`); `email_config_state()` and its one-time log; the budget; `send_email()` off the event loop; a blocked instance refused first; no secret and no full recipient address in the logs; `mailbox_budget_key()` (EMD-050, EMD-051) |
| `./dev.py test services email-checks` | `test_services/test_email_checks.py` (EMK-001…017) | The three checks in every state, no password in any field and no host, user or sender in a `detail`; the checks closing `CONFIG_CHECKS` and `run_config_checks()`; the import orders, each in a fresh interpreter; the startup audit's lines, nothing when email is off |
| `./dev.py test utils rate-window` | `test_utilities/test_rate_window.py` (RWL-001…032) | The window edge, `peek` never counting, refused hits not recorded, `retry_after`, the per-call limit, `len`, the eviction of the lightest key (RWL-014…016, RWL-018…028: never the new key, a locked identifier kept through 1,000 fresh ones, expired hits protecting nothing, the heap bound), exactly N allowed under concurrent threads, the wall clock and a date set back |
| `./dev.py test services attempt-store` | `test_services/test_attempt_store.py` (ATS-001…022) | The time asleep or off counts, a restart keeps a wait, a date set back waits one window at most, one count over spawned processes, one decision with no room inside, an unusable or damaged file, nothing readable in the file, the eviction, the same answers as the limiter in memory, the limits of the app stored |
| `./dev.py test services email-links` | `test_services/test_email_links.py` (EML-001…012) | `links_state()` (ready, missing, every invalid case; an IPv6 literal and a capitalised scheme ready), `require_links()`, `email_link()`, `LinksState.instance`, `email_instance_config()` in every combination, a blocked instance included |
| `./dev.py test services email-flows` | `test_services/test_email_flows.py` (EMF-001…067) | `account_language()`; `send_test_email()`; `send_link_email()` and the order of its refusals; «forgot password»: the admission, the background work and its limits, the link created only when the email can go and revoked when it does not, the email to the address of that moment (EMF-067); the shared per-address counter (EMF-063…066); `client_rate_key()` the one home of the per-client key (EMF-036); `email_changed_work()`; the aliases of one mailbox sharing a budget (EMF-060…062) |
| `./dev.py test api email` | `test_api/test_email_api.py` (EMA-001…053) | Admin only; the status in its three states, never the SMTP configuration or a `summary`, no connection or name lookup; every answer of `/test`, `/links` and `/password-reset`; every link equal to the `LIBREFOLIO_PUBLIC_URL` one whatever the request forges, an unparsable one never a 500; `GET /system/instance`'s `email` exactly `{available, links}`; both routes reading the configuration off the event loop; behind an untrusted local proxy, no per-address count |
| `./dev.py test services email-verification` | `test_services/test_email_verification.py` (EMV-001…050) | The option and `links_can_go()`; `hold_for_verification()`; `awaiting_verification()`; the registration email; a failed email after the commit, six ways, leaving a hold; the timeout after `DATA`; `confirm_email()`; resend and its limits; the mailbox limit across accounts and aliases (EMV-049, EMV-050); no token, address or identifier in a log |
| `./dev.py test api email-verification` | `test_api/test_email_verification_api.py` (EVA-001…020) | Both routes without a session; every status and body; the 401 coded `INVALID_CREDENTIALS`, one answer for an unknown account and a wrong password; the 409s and the 502 without `problem` or `smtp_code`; `Retry-After`; neither route in `ALLOWED_WHEN_BLOCKED` (EVA-017), the module mounting the routers without the block, so its blocked cases read the routes' own answers; behind an untrusted local proxy, no per-address count |
| `./dev.py test services email-verification-hooks` | `test_services/test_email_verification_hooks.py` (EVK-001…018) | The hooks in the accounts services: `user_usage()`, `register_user()`, `update_user_status()`, `set_user_active()`; `registration_email_verdict()` and `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` read at every call; `holds_place()` and `place_holders()`; `_refuse_what_cannot_turn_on()` |
| `./dev.py test api email-verification-hooks` | `test_api/test_email_verification_hooks_api.py` (EVH-001…024) | In process, on the real auth, users, settings and email routers, with the option on: registration, login, resend, confirmation; the first and the invited accounts; the place a waiting account holds; `verification_email` asserted as a pair with `verification_required` in every register case; «sending» is queued, not delivered (EVH-017); the held message of an administrator (EVH-018); the settings switch |
| `./dev.py test api email-change-notice` | `test_api/test_email_change_notice_api.py` (ECN-001…009) | The hook in `PUT /api/v1/auth/profile` (immediate mode): the work queued only after a change of address, its emails without the username or the other address, nothing for a username-only change or the same address in other capitals A–Z, `é` in another case a change; past the account's limit the change still answers 200 |

The change asked from Profile has its own suites: `./dev.py test services email-change` and the API tests of the
profile and owner changes ([Changing the Email](../../architecture/security/sessions.md#email-change)).

All thirteen entries above are `pure` in the runner catalogue: no lane database, no server.

- The database tests build a private SQLite file under `tmp_path`.
- `api email` mounts the real auth and email routers under the API prefix in an app of its own: its accounts sign in
  through `POST /auth/login`, over `httpx.ASGITransport`. `api email-verification-hooks` does the same with the auth,
  users, settings and email routers.

---

## 🧭 Frontend Suites

| Selector | Files (IDs) | What it pins |
|----------|-------------|--------------|
| `./dev.py test front-utility core-unit` | `features/email/emailText.test.ts` (ETX-01…14), `emailApi.test.ts` (EAP-01…11), `emailLinks.test.ts` (ELK-01…09), `verificationApi.test.ts` (VFA-01…26), `sendLinkApi.test.ts` (SLA-01…16), `forgotPasswordApi.test.ts` (FPA-01…10) | The code-to-key maps and the role classes (no palette class, no hex, no `dark:`); `fetchEmailStatus()` narrowing the answer; `readTestFailure()` with the real client and a fake transport; `probeEmailLinks()` through the real `checkAddress()`, never a rejection; the verification page keys and `resendFailureMessage()`; every seam and its failure reader (`readLinkRefusal()`, `readResendFailure()`, `readLinkSendFailure()`, `readForgotFailure()`) |
| `./dev.py test front-utility component-unit` | `features/email/EmailSettingsTab.test.ts` (ETB-01…10), `VerifyEmailCard.test.ts` (VEC-01…12), `VerificationNotice.test.ts` (VNT-01…08), `routes/verify-email/page.test.ts` (VEP-01…15), `SendLinkByEmail.test.ts` (SLE-01…17), `ForgotPasswordEmailForm.test.ts` (FPF-01…11) | The tab in jsdom (each state, one email per click, every outcome, the links' check once per base); the card in its nine states; the notice on a blocked instance; the page: nothing asked until the click (VEP-01), one request per click (VEP-13), `hashchange` (VEP-08, VEP-14, VEP-15), a late answer dropped (VEP-09, VEP-10); «Send by email» and the form |
| `./dev.py test front-utility core-unit` | `stores/app/auth.verification.test.ts` (AVR-01…05), `features/auth/registrationErrors.verification.test.ts` (RVR-01…03) | 403 `EMAIL_NOT_VERIFIED` read as `email.verification.loginRequired`, `ACCOUNT_DISABLED` still `auth.accountDisabled`, any other 403 `auth.loginFailed`; 409 `EMAIL_VERIFICATION_UNAVAILABLE` read as `email.verification.signUpUnavailable` |
| `./dev.py test front-utility component-unit` | `features/auth/LoginCard.verification.test.ts` (LVR-01…04), `RegisterCard.verification.test.ts` (RCV-01…05), `features/settings/tabs/GlobalSettingsTab.verification.test.ts` (GVR-01…05), `features/settings/users/UserRow.verification.test.ts` (UVR-01…11) | The hooks in the accounts components: the notice instead of the error box; the registration's messages, `held` (RCV-04) and an answer without the field read as «sending» (RCV-05); the settings switch and its hint; **Reactivate** and `holds_place`; the waiting badge (UVR-04…11) |
| `./dev.py test front-utility component-unit` | `features/email/linkShareRegistration.test.ts` (LSR-01…03), `features/auth/ForgotPasswordCard.email.test.ts` (FCE-01…06) | `LINK_SHARE_ACTIONS` holds `send-by-email`, visible only while `email.links` is true; the **Forgot Password?** card with and without `email.links` |
| `./dev.py test front-utility email-send-link` | `frontend/e2e/settings/email-send-link.spec.ts` (ESL-E-01…05) | «Send by email» in both dialogs, `POST /email/links` simulated; no `language` by default, `it` chosen (ESL-E-05); absent without `email.links` |
| `./dev.py test front-utility forgot-password-email` | `frontend/e2e/auth-forgot-password-email.spec.ts` (FPE-E-01…03) | Signed out: the **Forgot Password?** card with and without `email.links`, against a simulated `POST /email/password-reset` |
| `./dev.py test front-utility email-tab` | `frontend/e2e/settings/email-tab.spec.ts` | An administrator's tab on the real backend in the `off` state, hidden from a member; the test email against a simulated API (200, 502, 429) |
| `./dev.py test front-utility email-verification` | `frontend/e2e/auth-email-verification.spec.ts` (EVE-E-01…05) | Signed out on simulated answers: a sign-up that waits, `EMAIL_VERIFICATION_UNAVAILABLE`, the verification notice and «send the link again»; as an administrator, the Global Settings switch with and without `email.links` |

jsdom pages are `http:`: the https case of the links' check is pinned in `emailLinks.test.ts`. The folder also holds
`forgotCooldown.test.ts` and `publicUrlExample.test.ts`. The Vitest paths are under `frontend/src/lib/` unless they
start with `routes/`.

- **The Settings tab registry's own test** (`settingsTabs.test.ts`) pins the Email tab: administrators only, no
  props, in the «Administration» group after Backup.
- **The gallery** has a `settings/email` shot, with the state answered `ready` by the test.

---

## 📏 The Rules of an Email Test

- **No inherited configuration.** Every module, the rate window's included, starts with an autouse fixture that removes
  every `LIBREFOLIO_SMTP_*` variable; each test then sets only what it needs with `monkeypatch`, and password files
  live in `tmp_path`.
- **A lane runs without email**: `configure_test_runtime()` (`scripts/cli_base.py`) removes every variable
  `.env.example` documents and every `LIBREFOLIO_*` name. The fixture keeps a run outside a lane honest too: a new
  email test never reads the lane's environment.
- **Never a real network.** `FakeSmtpServer` (`backend/test_scripts/fixtures/email/fake_smtp.py`) is written with the
  standard library and listens on 127.0.0.1, on a port the OS picks.
- **What it speaks**: `EHLO` with `AUTH PLAIN LOGIN`, then `8BITMIME` and `SMTPUTF8` unless `smtputf8=False`,
  `STARTTLS` only when given a `tls_context`, `MAIL`, `RCPT`, `DATA`, `QUIT`.
- **What it can refuse**: `credentials`, `refuse_sender`, `refuse_recipients`, `refuse_data`, `quit_code`,
  `greet=False`. A refused recipient is named in the `550` reply, as Postfix does, so the masking of the log meets a
  real server's habit.
- **What it records**: `messages`, `auth_attempts` and `connections`; each message keeps its `mail_options`, the
  parameters after `MAIL FROM:<…>`.
- **Addresses outside ASCII**: `SMTPUTF8` lets them through, as real servers do; without it `smtplib` refuses them on
  the client side, `SEND_FAILED` (EMD-047). Read such an address from `rcpt_tos` or `data`, never from the parsed
  `message`, whose parser turns those bytes into escapes.
- **Clean sockets**: as a context manager the fake server closes every socket, joins every thread and fails the test on
  a defect of its own. `closed_port()`, also a context manager, yields a port of 127.0.0.1 that refuses connections and
  holds it for the whole block, so no listener started meanwhile can take it.
- **No name lookup**: in `api email`, `socket.getaddrinfo` resolves the loopback only and records any other name, which
  proves that the status never looks up the configured host.
- **No waiting.** The delivery, flows and API tests replace `delivery.INSTANCE_BUDGET` with a limiter on a fake clock,
  clear the cache of `_report_invalid()` around each test, and lower `smtp.SMTP_TIMEOUT_SECONDS` to 5 s as a bound for
  a hang.
- **`INSTANCE_BUDGET` and `SMTP_TIMEOUT_SECONDS` are module attributes**, read at call time for that purpose. The only real wait is the timeout test, 0.2 s.
- **«Forgot password» as the modules run it**: `test_email_flows.py` and `test_email_api.py` run the admission, the
  route and the work without a fixture to lift anything, and check that nothing holds the feature (EMF-053, EMA-049).
- **TLS tests.** EMD-017 (STARTTLS against a certificate the client trusts) and EMD-018 (an untrusted certificate
  refused: the verification is real) build their certificates with `cryptography`, a dependency of the `Pipfile`;
  `pytest.importorskip` skips them in an environment without it.
