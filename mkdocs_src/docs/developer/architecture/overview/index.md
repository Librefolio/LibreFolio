# 🏗️ System Architecture Overview

LibreFolio is a web application with a clear split: a FastAPI backend that owns the data and every calculation, and a
SvelteKit frontend that presents them in the browser.

| Page | What it covers |
|---|---|
| 🚀 [Server Startup and Shutdown](startup.md) | How `main.py` builds the app, the ordered startup and shutdown steps, the middleware stack |
| 🌐 [Static Site and Browser Caching](static_site.md) | How the backend serves the web app and the documentation, which paths it refuses, the `Cache-Control` of each file |
| 🐳 [Docker Image](docker.md) | The runtime-only production image: build stages, contents, entrypoint |

---

## 🗺️ High-Level Diagram

```mermaid
graph TD
    subgraph User's Browser
        Frontend[SvelteKit Frontend]
    end

    subgraph Server
        Backend[FastAPI Backend]
        Database[(SQLite Database)]
    end

    subgraph External Services
        direction TB
        BrokerAPIs[Broker APIs / CSVs]
        PricingAPIs[Pricing APIs]
        FXAPIs[FX Rate APIs]
        WebSearch[Web Search Engine<br/>ddgs metasearch]
    end

    subgraph Plugins
        direction TB
        B_Plugins[BRIM Plugins]
        A_Plugins[Asset Plugins]
        F_Plugins[FX Plugins]
        R_Plugins[Risk Analytics]
        T_Plugins[Tool Plugins]
    end

    Frontend -- HTTP API Calls --> Backend
    Backend -- SQLAlchemy ORM --> Database

    Backend -- Uses --> Plugins

    B_Plugins -- Parses --> BrokerAPIs
    A_Plugins -- Fetches --> PricingAPIs
    F_Plugins -- Fetches --> FXAPIs

    A_Plugins -. Last-resort URL resolve .-> WebSearch
```

### 🧱 Components

1. 🖥️ **Frontend (SvelteKit)**: a single-page application (SPA) in the user's browser. It reads and writes data
   through the backend's REST API.
2. ⚙️ **Backend (FastAPI)**: the Python API server that holds all business logic:
    - 🔐 user authentication and authorization;
    - 🗃️ database operations (CRUD);
    - 📥 data import from brokers (BRIM);
    - 📈 asset prices and FX rates from external sources.
3. 🗄️ **Database (SQLite)**: one file with all user data: transactions, assets, user settings and cached data.
4. 🔌 **Provider Plugins**: pluggable modules behind each external data source. A new broker, pricing API or FX
   provider is a new plugin, with no change to the core. The same registry also discovers plugins that call no
   external service: the [risk analytics](../../backend/risk/architecture/index.md) and the [Tools](../patterns/tool_plugins/index.md).

---

## 🔑 Key Subsystems

- 🗃️ **[Database Schema](../database/index.md)**: data models and relationships.
- 👤 **[Users & Brokers](../users_and_brokers.md)**: authentication and multi-user access.
- 🔐 **[Access Control (RBAC)](../access_control/index.md)**: role-based broker access (Owner/Editor/Viewer).
- ⚙️ **[Settings System](../settings/index.md)**: user preferences and global settings.
- 📥 **[BRIM Architecture](../../backend/brim/architecture/index.md)**: Broker Report Import Manager.
- 📈 **[Asset Pricing](../../backend/assets/architecture/index.md)**: asset data fetching and metadata.
    - 🔎 **[Asset Search & Link-Finder](../../backend/assets/search_link_finder.md)**: the three-layer interactive
      search (on-site → `ddgs` web link-finder → `resolve_url`). Best-effort, last resort, and **never** used on
      automated price fetches.
- 💱 **[FX Architecture](../../backend/fx/architecture/index.md)**: the foreign exchange system.
    - 🔀 **[FX Configuration & Routing](../../backend/fx/configuration/index.md)**: the multi-provider setup.
- 🧮 **[Financial Math Layer](../../backend/financial_math/index.md)**: `backend/app/services/financial_math/`, the one home
  of financial calculations — package map, layer rules, guards.
- 📉 **[Risk Engine](../../backend/risk/architecture/index.md)**: bulk risk analytics over a portfolio, a broker, an asset or
  a selection of assets — plugin catalogue, eligibility verdicts, simulation and optimization in spawned worker pools.
- 🧰 **[Tool Plugins](../patterns/tool_plugins/index.md)**: atomic, typed calculations behind a versioned catalogue, each
  computed in a spawned process the executor owns. Two Tools share one [planner engine](../../backend/pac_allocator/index.md):
  the PAC allocator and the Portfolio rebalancer.
- 🧭 **[Onboarding Guides](../../frontend/onboarding/index.md)**: welcome setup, intro tour and contextual guides, with
  versioned per-user progress kept by the backend.
- 📁 **File uploads**: custom uploads are stored with a JSON metadata sidecar; the default avatars are seeded at
  startup (`backend/app/services/files/static_uploads.py`). Broker report files belong to
  [BRIM](../../backend/brim/architecture/index.md). Where all these files live:
  [Data Directory on Disk](../database/data_directory.md#data-directory).
- 🖼️ **Image previews** go through an in-memory cache (`PreviewCache` in `backend/app/api/v1/uploads.py`): 50 MB by
  default (`PREVIEW_CACHE_MAX_MB`), entries expire after 1 hour.

---

## 🔄 Request Flow: Displaying the Portfolio

1. The user signs in and opens the dashboard.
2. The **frontend** calls `GET /api/v1/portfolio`.
3. The **backend** authenticates the user and reads the user's transactions from the **database**.
4. For each asset it may need the latest price: it calls the right **asset provider plugin** (e.g. Yahoo Finance).
5. When a conversion is needed, it asks the **FX provider plugin** for the rate.
6. It computes the portfolio figures and returns JSON.
7. The **frontend** renders the dashboard.

```mermaid
sequenceDiagram
    participant F as Frontend
    participant B as Backend
    participant D as Database
    participant P as Asset / FX plugins
    F->>B: GET /api/v1/portfolio
    B->>D: transactions of the user
    B->>P: latest prices and rates
    B-->>F: JSON with the figures
```

---

## 🧰 Tech Stack

### ⚙️ Backend

- 🚀 **[FastAPI](https://fastapi.tiangolo.com/)**: the web framework, on Python 3.13, built on type hints. It
  generates the OpenAPI schema; LibreFolio serves Swagger UI and ReDoc on debug and test instances only
  ([API Reference](../../api/index.md)).
- 🗃️ **[SQLAlchemy](https://www.sqlalchemy.org/)**: the SQL toolkit and ORM for every database access, with its
  **asyncio support** for non-blocking queries.
- 📋 **[Pydantic](https://docs.pydantic.dev/)**: data schemas, API request validation and application settings.
- 🔄 **[Alembic](https://alembic.sqlalchemy.org/)**: database migrations. See
  [Database Migrations](../patterns/alembic.md).
- 🗄️ **[SQLite](https://www.sqlite.org/)**: the database engine, serverless, in WAL (Write-Ahead Logging) mode for
  better concurrency.

### 🎨 Frontend

- 🖥️ **[SvelteKit](https://kit.svelte.dev/)**: the application framework (routing, build).
- 📝 **[TypeScript](https://www.typescriptlang.org/)**: type safety for the frontend code.
- 🎨 **[TailwindCSS](https://tailwindcss.com/)**: utility-first CSS.
- ⚡ **[Vite](https://vitejs.dev/)**: the build tool and development server, with Hot Module Replacement (HMR).

### 🧪 Testing

- 🐍 **[Pytest](https://docs.pytest.org/)**: backend tests.
- 🎭 **[Playwright](https://playwright.dev/)**: end-to-end tests of the web application.
- 📊 **[Coverage.py](https://coverage.readthedocs.io/)**: coverage of the Python code.
