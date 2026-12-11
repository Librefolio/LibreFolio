# 🚦 Limits on Activation and Password-Reset Emails {: #activation-limits }

The emails that activate an account and the ones that reset a password are held back by **two counters**, the same for every way to ask for them.
Each counts over the last 60 minutes, in the memory of each server process.

| Counter | Variable | Default | What it counts |
| --- | --- | --- | --- |
| **Per address** | `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | 20 an hour | The emails that leave for one client address (an IPv6 address by its /64), in one count: the registrations, every **Send the link again** with the right password and every **Forgot Password?** for an account that exists. Tries are not counted (diagram below). |
| **Per instance** | `LIBREFOLIO_SMTP_MAX_PER_HOUR` | 50 an hour | Every email the instance sends: activations, resets, invitations, notices. |

**The per-address counter counts the emails that leave, not the tries:**

```mermaid
flowchart TD
    REQ["Registration, Send the link again,<br>Forgot Password?"] --> FULL{"Per-address<br>counter full?"}
    FULL -->|"yes, registration"| HELD["Account created,<br>email held"]
    FULL -->|"yes, the other two"| REJ["Refused at once,<br>before the password"]
    FULL -->|"no"| NEXT["The other checks<br>(diagram below)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REJ no
```

**When the counter is not full**, the place is spent only if the other checks pass:

```mermaid
flowchart TD
    OTHER{"The other checks: password,<br>existing name, account, mailbox, instance"} -->|"refused"| FREE["No place spent"]
    OTHER -->|"passes"| SEND["Spends a place, now"]
    SEND --> SMTP{"Does the SMTP server<br>accept it?"}
    SMTP -->|"no"| CNT["Stays counted:<br>it was tried"]
    SMTP -->|"yes"| OK["Sent"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class OK ok
```

These cost it nothing:

- a wrong password: it has its own limit;
- a request for a name no account has (for **Forgot Password?**, the answer is the same whether an account matches or not);
- a request refused by another limit, such as a **Send the link again** refused by the limit per account or per mailbox.

Three more limits stay as they are. They are not counters of activation emails, and they rarely matter for an account whose email was held: nothing has reached its mailbox yet.

| Limit | Applies to |
| --- | --- |
| The sign-in's limit on **wrong passwords** ([Failed Sign-ins](../configuration_accounts/login_limit.md#login-limit)) | **Send the link again**, which shares it with the login page. |
| **3 emails an hour to the same mailbox** | LibreFolio cannot be used to flood someone else's address. |
| **1 email every 5 minutes, and 3 an hour, for the same account** | **Send the link again**. |

**How long to wait.** The answer says how many seconds to wait, and that time is exact: the **longest** of the waits of the counters that held the request back.
The same request made at that moment goes through, unless others from the same network used the place meanwhile: the answer then says the new time.

**An example.** An office with one internet address and a limit of 20.

| Time | What happens |
| --- | --- |
| 9:00 – 9:40 | Twenty colleagues register: their twenty emails leave. |
| 9:45 | The twenty-first, Mario, registers. His account is created, but his email is held: the page tells him to try again in about 15 minutes, the time until the 9:00 email leaves the count at 10:00. |
| 9:46 | Mario signs in and asks for the link again: the same counter refuses him, for 14 minutes. |
| 10:00 | He asks again with username and password: the link leaves. |

The per-address counter is shared on purpose, with a consequence to know: when a network has used up its count with registrations, **Forgot Password?** from that network waits too, until a place frees.

For a network where many people sign up together, such as a school or an office, raise `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` **in the `.env` file**.
Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
