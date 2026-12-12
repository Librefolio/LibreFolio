# ✅ Email Verification {: #verification }

With **Require Email Verification** on, a new account cannot sign in until its owner confirms the address with a link that LibreFolio emails to the account.

**Where:** the switch is in **Settings › Administration › Global Settings**, **Security** category ([Global Settings](../settings/index.md)). It is off by default.

**The registration:**

```mermaid
flowchart TD
    REG["Registration,<br>with an invitation too"] --> SW{"Require Email<br>Verification on?"}
    SW -->|"no"| ACTIVE["Active account"]
    SW -->|"yes"| CAN{"Can an email with<br>a link go out?"}
    CAN -->|"no"| NOREG["No account created:<br>Sign-up is not possible right now…"]
    CAN -->|"yes"| CREATE["Account created,<br>waiting"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NOREG no
    class ACTIVE ok
```

**Then the verification email:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CREATE["Account created, waiting"] --> LIM{"Per-address counter or<br>hourly limit of the instance full?"}
    LIM -->|"yes"| HELD["Page: Try again in<br>about N minutes"]
    LIM -->|"no"| TEXT["Page: Account created.<br>We are sending you…"]
    TEXT --> BOX{"After the answer:<br>mailbox 3 an hour, SMTP error,<br>email broken?"}
    BOX -->|"held"| LOG["Only in the log:<br>not sent"]
    BOX -->|"restart"| NOLINE["No email,<br>no line"]
    BOX -->|"leaves"| MAIL["Email with the link:<br>24 hours, once"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class MAIL ok
```

**Finally the click on the link:**

```mermaid
flowchart TD
    MAIL["Link in the email"] --> OPEN["Page with the button<br>Confirm my email address"]
    OPEN -->|"only opened, no click"| NOTHING["Nothing:<br>the link stays valid"]
    OPEN -->|"click"| DONE["Active account: login<br>page, with a confirmation"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class DONE ok
```

**Who waits:** every account created from the registration page while the switch is on, the ones opened with an invitation included.

They never wait:

- the first account of a new instance, its administrator;
- the administrator LibreFolio creates from `LIBREFOLIO_ADMIN_EMAIL`, activated by its setup link;
- the accounts created with `user create` on the [command line](../cli_tools/index.md);
- the accounts that already exist.

**The texts of the login page** right after the registration:

| Case | Text |
| --- | --- |
| The email can leave | *Account created. We are sending you an email with a link to activate it: open it within 24 hours, then sign in. No email after a few minutes? Check the spam folder, then sign in with your username and password: you will be offered a new link.* |
| The client address already had the emails of `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` registrations (20 by default) in the last hour, or the hourly limit of the instance is spent | *Account created. Activation email blocked after too many attempts: try again in about N minutes by entering your username and password on the sign-in page to get a new one.* |

- N is exact: the time until both counters admit a new email ([Limits on Activation and Password-Reset Emails](activation_limits.md#activation-limits)).
- Behind a reverse proxy LibreFolio does not trust, on a local address (the usual Docker setup), nothing is counted per address, so the second text never shows ([Forgotten Passwords](forgot_password.md#forgot-password)).
- *We are sending you an email* means that the email is queued, not that it was delivered: it leaves after the answer, and it can still not go ([Limits of the Verification Emails](verification_limits.md#verification-limits)).

**The email**, *Confirm your email address*, is in the instance's **Default Language**: a new account has no language of its own yet.
Its link starts with `LIBREFOLIO_PUBLIC_URL` ([Emails with a Link](public_url.md#public-url)).

!!! info "🔍 Why a click is needed"

    The mail filters that scan links, such as Microsoft Defender Safe Links, open the links of a message in a
    browser that runs scripts: if opening were enough, the filter would activate the account in place of its owner.

    Such an opening spends nothing; the link stays valid for its owner.
    Someone who opens a link without having signed up has only to close the page.

**Until the address is confirmed**, the account cannot sign in, but it can ask for a new link:

```mermaid
flowchart TD
    LOGIN["Sign-in with username<br>and password"] --> PW{"Password?"}
    PW -->|"wrong"| REF["The usual sign-in refusal:<br>nobody learns more"]
    PW -->|"right"| MSG["Address not verified yet:<br>Send the link again offered"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REF no
```

**Send the link again**, the first checks:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RS["Send the link again:<br>username and password"] --> L1{"Per-address<br>counter full?"}
    L1 -->|"yes"| W["Refused: the page says<br>in how many minutes to retry"]
    L1 -->|"no"| L2{"Wrong-password<br>limit reached?"}
    L2 -->|"yes"| W
    L2 -->|"no"| PW2{"Right password?"}
    PW2 -->|"no"| REF["The usual<br>sign-in refusal"]
    PW2 -->|"yes"| GO["Checks on the account<br>(diagram below)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class W,REF no
```

**With the right password**, the checks on the account:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    GO["Right password"] --> L3{"Per account: 1 every 5 minutes<br>and 3 an hour past?"}
    L3 -->|"no"| L4{"Mailbox: 3 an hour<br>past?"}
    L4 -->|"no"| L5{"Hourly limit of<br>the instance spent?"}
    L3 -->|"yes"| W["Refused: the page says<br>in how many minutes to retry"]
    L4 -->|"yes"| W
    L5 -->|"yes"| W
    L5 -->|"no"| L6{"Link expired and<br>no free place?"}
    L6 -->|"yes"| ASK["The owner is told<br>to ask you"]
    L6 -->|"no"| NEW["New link: the earlier ones<br>stop working"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class W,ASK no
    class NEW ok
```

What the person sees, step by step: *If LibreFolio Asks You to Confirm Your Email* in [Getting Started](../../user/getting-started/index.md).

---

## 🔀 Turning It On and Off {: #verification-switch }

```mermaid
---
config:
  layout: elk
---
flowchart TD
    OFF["Off"] -->|"turn on: only if an email<br>with a link can go out"| ON["On"]
    ON -->|"turn off: always works"| OFF
    ON -->|"email stops working"| BROKEN["On, no email leaves:<br>nobody can sign up"]
    BROKEN -->|"fix email"| ON
    BROKEN -->|"turn off"| OFF
```

«An email with a link can go out» = email **Ready** ([Settings › Administration › Email](../email/email_tab.md#email-tab)) and a usable `LIBREFOLIO_PUBLIC_URL` ([Emails with a Link](public_url.md#public-url)).

| Step | What LibreFolio says |
| --- | --- |
| Turn on, but no email with a link can go out | The switch is greyed out, with the hint: *Needs an email with a link to go out: set up SMTP and LIBREFOLIO_PUBLIC_URL first (Settings › Administration › Email).* |
| That changes between opening the tab and saving | The save is refused and nothing of it is stored: *Email verification needs an email with a link to go out, and none can go now: check Settings › Administration › Email.* |
| On: saving the other settings | Always works, even when email has stopped working since. |
| Turn off | The accounts already waiting keep waiting: their links still work, and so does **Send the link again**. To let one in at once, activate it ([Waiting Accounts](verification_waiting.md#verification-waiting)). |
| Email stops working while it is on (the server or a variable breaks) | Nobody can sign up, not even with an invitation, which stays valid; no account is created. More below the table. |

When email stops working while the switch is on:

- the registration page says: *Sign-up is not possible right now: this instance cannot send the verification email.
  Try again later, or ask its administrator.* Only the first account of a new instance is let through;
- **Send the link again** fails the same way;
- fix email ([When It Does Not Work](../email_troubleshooting/index.md#troubleshooting)) or turn the switch off.
