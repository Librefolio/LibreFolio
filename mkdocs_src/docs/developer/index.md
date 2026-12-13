# 👨‍💻 Developer Manual

The technical documentation of LibreFolio: how the code is organised, how its parts work together, and how to develop,
test and ship it. Start from **Getting Started**, then open the area you work on.

---

## 🚀 Getting Started

Set up the environment, then learn the daily commands:

- 📦 **[Host Installation](../admin/host_installation.md)**: Python, Node.js and Pipenv on your machine
- 🔄 **[Developer Workflow](dev_workflow.md)**: the Vite dev server and every `dev.py` command
- 🚦 **[Lint Gates & Code Policy](lint_gates.md)**: the ruff gates, the frontend source gates, justified `noqa`

!!! tip "Quick start"

    In a host terminal, from the repository root:

    ```bash
    ./dev.py install         # Install all dependencies
    ./dev.py db create-clean # Create a fresh database
    ./dev.py server          # Start the backend server
    ./dev.py front dev       # Start the frontend dev server (separate terminal)
    ```

---

## 🏗️ Architecture & Technologies

- 🗺️ **[System Overview](architecture/overview/index.md)**: system diagrams, tech stack, server startup, the Docker image
- 🧩 **Technologies & Patterns**:
    - ⚡ [Async Architecture](architecture/patterns/async.md): async/await, aiosqlite, non-blocking I/O
    - 🔌 [Registry & Plugin System](architecture/patterns/registry_pattern.md): the auto-discovered provider plugins
      (BRIM, Assets, FX)
    - 🧰 [Tool Plugins](architecture/patterns/tool_plugins/index.md): atomic, typed calculations behind a versioned catalogue,
      each computed in a spawned process the executor owns (the PAC allocator and the Portfolio rebalancer, on one
      planner engine)
    - 🗄️ [Database Migrations](architecture/patterns/alembic.md): Alembic workflow, one migration per release, SQLite
      batch mode
    - ⚙️ [Configuration](architecture/settings/index.md): `.env` loading, Pydantic `BaseSettings`, global settings (the admin
      options: [Configuration](../admin/configuration/index.md))
- 🔐 **Core Systems**:
    - 🛡️ [Security & Authentication](architecture/security/index.md): JWT session cookie, endpoint protection, security
      headers
    - 👤 [Users & Roles](architecture/users_and_brokers.md): sign-in flow, session, user roles
    - 🔑 [Access Control (RBAC)](architecture/access_control/index.md): broker sharing permissions, the initial
      administrator, the user limit
    - ⚙️ [Settings System](architecture/settings/index.md): `SETTINGS_REGISTRY`, user vs global storage, base-currency
      resolution
    - 🧹 [Cache Registry & Admin](architecture/settings_cache.md): the named theine caches and the `/settings/cache/*`
      admin routes
- 🗃️ **Database Schema**:
    - 📊 [Overview](architecture/database/index.md): ER diagram, design choices
    - 👤 [Users & Access](architecture/database/users_access.md) · 🏦 [Brokers & Transactions](architecture/database/brokers_transactions.md) · 📈 [Assets & Pricing](architecture/database/assets_pricing.md) · 💱 [FX Rates & Routes](architecture/database/fx_rates.md)

---

## ⚙️ Backend

- 📥 **[BRIM (Broker Report Import Manager)](backend/brim/architecture/index.md)**: the CSV/Excel import pipeline and its
  plugins
- 📈 **[Asset Pricing & Metadata](backend/assets/architecture/index.md)**: how asset prices and metadata are fetched and kept
- 🧮 **[Financial Math Layer](backend/financial_math/index.md)**: the one home of financial calculations, its package map,
  layer rules and guards
- 📏 **[Price Resolver](backend/transactions/price_resolver.md)**: the single daily valuation-mark source behind
  NAV, MWRR, TWRR and ROI
- 💱 **[Foreign Exchange (FX)](backend/fx/architecture/index.md)**: multi-provider currency conversion
    - 🔀 [FX Configuration & Routing](backend/fx/configuration/index.md): the chain routing algorithm
    - 🔌 [FX Providers](backend/fx/providers/index.md): one page per central-bank provider (ECB, FED, BOE, SNB and
      more)
- 📉 **[Risk Engine](backend/risk/architecture/index.md)**: the bulk risk analytics behind `/api/v1/risk`: plugin catalogue,
  eligibility verdicts, simulation and optimization in spawned worker pools
- 📧 **[Email Service (SMTP)](backend/email/index.md)**: optional transactional email: configuration from the environment
  only, SMTP transport, hourly budget, messages in four languages, configuration checks
- 🗃️ **[Database Schema](architecture/database/index.md)**: the SQLite schema, split by subsystem (Users, Brokers,
  Assets, FX)

---

## 🎨 Frontend

- 🖥️ **[Frontend Development](frontend/index.md)**: SvelteKit architecture, Svelte 5 runes, directory structure
    - 🧱 [Components](frontend/components/index.md): the reusable UI components
    - 📄 [Pages](frontend/pages/index.md): the application pages and routing
    - 📦 [State Management](frontend/state/index.md): stores and reactive state
    - 🎨 [Styling](frontend/styling.md): Tailwind CSS 4, colour roles and themes
- 🌍 **[Internationalization (i18n)](frontend/i18n/index.md)**: four languages, the catalogue sources, the audit CLI
- 🔗 **[FX Chain Algorithm](frontend/fx-chain-algorithm.md)**: DFS over a graphology graph for multi-step FX routes
- 🧭 **[Onboarding Guides](frontend/onboarding/index.md)**: welcome setup, intro tour and contextual guides, with versioned
  per-user progress kept by the backend

---

## 🌐 API

- 📋 **[API Overview](api/overview.md)**: the OpenAPI client pipeline, the contract rules, notable endpoints
- 📖 **[API Reference](api/index.md)**: the routers, the interactive pages, the instance-wide guards

---

## 🧪 Testing

- 🔍 **[Test Walkthrough](test-walkthrough/index.md)**: the test runner and its 16 categories
    - 🔧 **Backend**: External, Database, Services, Utils, Schemas, API, E2E
    - 🎭 **[Frontend (Playwright and Vitest)](test-walkthrough/front-overview.md)**: Front-Utility, Front-Broker,
      Front-User, Front-FX, Front-Asset, Front-Transaction, Front-Portfolio, Front-AI-Export, Front-Designer-Lab
