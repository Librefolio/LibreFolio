# ⏳ Waiting Accounts {: #verification-waiting }

An account created from the registration page while **Require Email Verification** is on waits until its owner opens the link sent to them: until then it cannot sign in ([who waits](verification.md#verification)). How it becomes active, or how you turn it away:

**Towards Active:**

```mermaid
flowchart TD
    W["Waiting, link valid<br>(place taken)"] -->|"click on Confirm"| A["Active"]
    W -->|"Reactivate, or user activate"| A
    W -->|"24 hours: the link expires"| E["Waiting, link expired<br>(place free)"]
    E -->|"Send the link again"| W
    E -->|"Reactivate, or user activate"| A
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

**To turn it away:**

```mermaid
flowchart TD
    W["Waiting, link valid<br>(place taken)"] -->|"Delete"| D["Deleted"]
    E["Waiting, link expired<br>(place free)"] -->|"Delete"| D
    W -->|"user deactivate, or<br>PATCH is_active false"| X["Deactivated:<br>links off, place free"]
    E -->|"user deactivate, or<br>PATCH is_active false"| X
```

**Where:** in **Settings › Administration › Users**, a waiting account shows the badge **Waiting for verification**, not **Deactivated**, even once its link has expired.
Hover over the badge, or open the row, for the hint: the owner has not opened the link yet, signing in offers a new one, and **Reactivate** lets the account in at once.

| Step | Facts the diagram does not say |
| --- | --- |
| The place of the user limit (`LIBREFOLIO_MAX_USERS`) | Taken as by an open invitation. The place is free again when the last link sent expires, 24 hours later; on a full instance, **Send the link again** tells the owner to ask you. |
| **Reactivate** ([Accounts Waiting for Their Email](../users/waiting.md#waiting)), or `user activate` on the [command line](../cli_tools/index.md) | Lets the account in without the email: it can sign in at once, and the links already sent stop working. While the link is valid the place is already counted, so **Reactivate** works even on a full instance and `user activate` prints no limit warning. Once the link has expired, a free place is needed, as for any deactivated account. |
| **Delete** ([Delete an Account](../users/delete.md#delete)) | To turn it away. The Users tab itself offers no **Deactivate** for an account that is not active: there, **Delete** is the way. |
| `user deactivate` on the command line, or the administrator API with `is_active: false` | To turn it away. Deactivated, it stops waiting: its links stop working, its place is free, its row reads **Deactivated** from then on, and signing in tells the owner that the account is disabled. |

The administrator API endpoint:

```text
PATCH /api/v1/users/{id}
```
