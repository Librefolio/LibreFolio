# 🗄️ Database Schema

The LibreFolio database is built with SQLAlchemy and SQLModel (`backend/app/db/models/`, one module per domain). The schema lives in a single
SQLite file, `app.db`.

!!! tip "Explore the live schema"

    A tool such as **DBeaver** or **DB Browser for SQLite** shows every constraint and index. Open
    `backend/data/prod/sqlite/app.db` (`backend/data/test/sqlite/app.db` in test mode; `LIBREFOLIO_DATA_DIR` moves the
    production data directory).

## 🔄 Logical Data Flow

How data flows from the user down to the financial records:

```mermaid
graph TD
    User[User] -->|Owns| Broker[Broker Account]
    User -->|Has| Settings[User Settings]
    User -->|Tracks| Onboarding[Onboarding Progress]

    Broker -->|Contains| Tx[Transactions]

    Tx -->|References| Asset[Global Asset]
    Asset -->|Has| Prices[Price History]

    subgraph "Global Data"
        Asset
        Prices
        FX[FX Rates]
    end

    subgraph "User Data"
        User
        Settings
        Onboarding
        Broker
        Tx
    end
```

## 📂 Subsystems

The tables fall into four subsystems, each with its own page:

- 👤 **[Users & Access](users_access.md)** — accounts, user and global settings, broker sharing (RBAC)
    - 🎟️ **[Account Tokens](account_tokens.md)** — single-use links: invitations, password resets, setup links
    - 🧩 **[Plugin Tables](plugin_tables.md)** — stored plugin settings and the plugins' call counters
    - 🧭 **[Onboarding Progress](onboarding_tables.md)** — which guided flows and steps each user went through
- 🏦 **[Brokers & Transactions](brokers_transactions.md)** — the core financial data
- 📊 **[Assets & Pricing](assets_pricing.md)** — global instruments, prices, events, provider assignments, profile
- 💱 **[FX Rates & Routes](fx_rates.md)** — exchange rates and their routing

## 🧱 Across the Schema

- 🔢 **[Column Types](column_types.md)** — exact decimals, UTC timestamps, enum columns
- 🧬 **[Migrations](migrations.md)** — the Alembic chain and what each release's migration does
- 🩹 **[Post-migration Fixes](post_migration.md)** — repairs that cannot be revisions, run at startup
- 📂 **[Data Directory](data_directory.md)** — every file LibreFolio writes on disk

## 🏛️ Design Philosophy

1. 📐 **Normalization.** Assets are global; transactions belong to a broker.
2. ✅ **Strict constraints.**
    - `CHECK` constraints keep each row consistent.
    - Foreign keys are enforced (`PRAGMA foreign_keys=ON`).
    - The schema's own SQL (a `CHECK`, a `DEFAULT`, an index's expression) may call only the functions SQLite marks
      innocuous ([`trusted_schema` Off in the Server's Engines](../security/restore-check.md#trusted-schema-server)).
3. 📦 **JSON for flexibility.** `provider_params` and the asset profile's values (`asset_profile_updates.value`) are
   JSON text, so they extend without a schema change.

### 🔒 `trusted_schema` on every connection

Every SQLAlchemy connection runs `PRAGMA trusted_schema=OFF` first and `PRAGMA writable_schema=RESET` last
(`backend/app/db/session.py`). The reset makes SQLite read the schema again once SQLAlchemy has registered its
functions. So a restored archive's schema cannot run the Python functions SQLAlchemy registers on each connection.
