# 🛡️ Broker Roles and Rules

A user shares a broker with other users (a family member, an accountant) through a role on that broker. The table
`BrokerUserAccess` links a `User` to a `Broker` with a `UserRole` and an ownership share.

```mermaid
erDiagram
    USER ||--o{ BROKER_USER_ACCESS : "has access"
    BROKER ||--o{ BROKER_USER_ACCESS : "granted to"

    BROKER_USER_ACCESS {
        int user_id FK
        int broker_id FK
        enum role "OWNER, EDITOR, VIEWER"
        decimal share_percentage "0..1, OWNER-only, scales aggregation"
    }
```

---

## 🎭 Roles and Permissions

| Feature                              | VIEWER | EDITOR | OWNER |
|:-------------------------------------|:------:|:------:|:-----:|
| **View Broker Details**              |   ✅    |   ✅    |   ✅   |
| **View Transactions**                |   ✅    |   ✅    |   ✅   |
| **View Reports/Charts**              |   ✅    |   ✅    |   ✅   |
| **View Report Files (BRIM)**         |   ✅    |   ✅    |   ✅   |
| **Add/Edit Transactions**            |   ❌    |   ✅    |   ✅   |
| **Upload/Parse/Delete Files (BRIM)** |   ❌    |   ✅    |   ✅   |
| **Edit Broker Settings**             |   ❌    |   ✅    |   ✅   |
| **Manage Access (Add/Remove Users)** |   ❌    |   ❌    |   ✅   |
| **Delete Broker**                    |   ❌    |   ❌    |   ✅   |

1. 👁️ **VIEWER**: read-only. Shares the portfolio's figures with no risk of a change.
2. ✏️ **EDITOR**: day-to-day work (transactions, imports) and the broker's settings (name, icon). Cannot delete the
   broker or change who has access.
3. 👑 **OWNER**: full control over the broker.

BRIM report files have their own rules: the administrator (`is_superuser`) needs no role, a file with no broker
belongs to its uploader and the administrator only, and a parse needs EDITOR or OWNER on the broker it imports into.
See [Who reaches a report file](../../backend/brim/architecture/files.md#file-access).

---

## 📊 Ownership Share (`share_percentage`)

Each access row carries a `share_percentage` from 0.000000 to 1.000000. It is used **only for portfolio
aggregation**, never for permissions.

- **OWNER**: the broker's creator gets 1.00. Through `PUT /api/v1/brokers/{broker_id}/access`, every OWNER gets the
  share its item carries, 0 when the item has none, even for an OWNER already on the broker.
- **EDITOR** and **VIEWER** always carry 0.00 (a delegated operator, a read-only accountant).
- The shares of one broker add up to **at most 1.00**, checked on every update. They can add up to less: a co-owner
  may not be in the system.
- **0 % is a valid share**: a 0 % OWNER keeps full rights but adds nothing to its aggregated figures.

The aggregation scales by share **only for OWNERs**. EDITOR and VIEWER rows carry 0 by schema rule yet see the full
data, so the engine uses 1 for them: `effective_share()` in `backend/app/services/financial_math/native_cash.py`,
through `broker_shares()`, called by `financial_math/portfolio/engine.py` and, in the portfolio services
(`backend/app/services/portfolio/`), by `history.py` and `lots_analysis_service.py`.

- A role or share edit changes every scaled figure but not the data, so the role and share of each broker are part of
  the engine's cache key (`access_fingerprint` in `engine.py`).
- `apply_ownership_share=False`, used by the report and the positions series of the broker page, skips the scaling:
  every broker counts whole, as an EDITOR sees it ([the whole broker](../../backend/financial_math/portfolio_engine.md#whole-broker)).

!!! example "Two co-owners"

    Anna and Marco co-own a joint account holding 10,000.00 EUR, with shares 0.60 and 0.40. Anna's dashboard counts
    6,000.00 EUR from it, Marco's 4,000.00 EUR. Their accountant, a VIEWER, sees 10,000.00 EUR.

---

## 🔒 The Last-Owner Rule

> **A broker always keeps at least one OWNER.** Nobody can remove or demote the last OWNER, that OWNER included. The
> last OWNER can leave, and leaving deletes the broker.

When a broker has a single `OWNER`:

- ❌ Nobody, administrator included, can remove them or make them `EDITOR` or `VIEWER` without another `OWNER`.
  `bulk_update_access()` refuses any configuration without an `OWNER`: 400, *At least one OWNER is required*.
- ❌ They cannot demote themselves with `PATCH …/access/me`: 400, *The last OWNER cannot demote themselves — promote
  another user first*.
- ⚠️ They **can** leave with `DELETE …/access/me`, and leaving **deletes the broker** with its transactions
  ([Self-Management](#self-management)).
- ✅ To leave without deleting the broker, they first make another user `OWNER` with the `PUT`, then leave, or drop
  their own row in that same `PUT`.

---

## 🔧 Self-Management {: #self-management }

- 🚪 **Leaving** (`leave_broker()`): any user can remove their own access at any time. EDITOR and VIEWER always
  succeed. An OWNER leaves when another OWNER remains; the **last OWNER leaving deletes the broker**.
- 🗑️ **What a deleted broker takes**: its transactions go through `TransactionService.delete_by_broker()`, not a
  database cascade; the API layer removes its BRIM report files. The other half of a pair held on another broker
  stays, as a standalone row: see [Broker Deletion](../../backend/transactions/service/broker_deletion.md#broker-deletion).
- ⬇️ **Self-demotion** (`update_own_role()`): EDITOR → VIEWER always; OWNER → EDITOR or VIEWER only when another OWNER
  remains. Demoting from OWNER **zeroes the share**. Promotions go through the `PUT`, OWNER or administrator only.
- 👤 **Deleting an account** applies `leave_broker()` to every broker of the account, in one commit: see
  [Deleting an Account](account_deletion.md#deletion-rule).

---

## ⚙️ Implementation

The logic is in `backend/app/services/brokers/access.py` (`BrokerAccessMixin`, part of `BrokerService`):

- 🔍 **`broker_role(session, broker_id, user_id, min_role)`**: the core permission check, the caller's role or None;
  `role_reaches()` compares two roles. `_check_user_access()` and the transactions' `_check_broker_access()` call it.
- 📋 **`list_accesses()`**: the users with access to a broker, with role and share.
- 🔄 **`bulk_update_access()`**: replaces a broker's whole access configuration in one step (OWNER or administrator):
  adds, role changes and removals, at least one OWNER, shares up to 100 %.
- 🚪 **`leave_broker()`** / **`update_own_role()`**: the self-service paths above.

### 🌐 API Endpoints

The routes are in `backend/app/api/v1/brokers/access.py`, under `/api/v1/brokers/{broker_id}/access`:

| Route | Does | Answers |
|-------|------|---------|
| `GET …/access` | `list_accesses()`: users, roles and shares, email addresses included | Any signed-in user, for any existing broker; `404` only when the broker does not exist |
| `PUT …/access` | `bulk_update_access()`, in one transaction | `403` unless `OWNER` or administrator; `400` for a broken rule; `422` for a schema refusal |
| `PATCH …/access/me` | `update_own_role()`, body `{role}`, self-demotion only | `400` for any other change and for the last `OWNER`; `403` without access |
| `DELETE …/access/me` | `leave_broker()` | `broker_deleted` true when the last `OWNER` left; `403` without access |

- **The `PUT` body** is the **complete** desired list of `{user_id, role, share_percentage}`. Users missing from it
  lose their access, new ones are added, roles and shares are updated. Granting, changing and revoking access all go
  through it.
- **`PUT` refusals**: `400` for no `OWNER`, shares above 1.0, a duplicate or unknown user; `422` for an empty list or
  a share the schema refuses (outside 0–1, or above 0 for an `EDITOR` or `VIEWER`).
- **Why the list is readable by everyone**: see [Discovery](../users_and_brokers.md#discovery).
