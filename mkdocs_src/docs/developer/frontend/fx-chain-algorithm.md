# 🔗 FX Conversion Chain — Pathfinding Algorithm

## 📖 Overview

LibreFolio converts between any two currencies, even when no single provider covers the pair directly. The frontend
builds a **currency graph** and runs a **DFS (Depth-First Search) with backtracking** to find the conversion routes,
direct (1 step) and chained (several steps).

| Module | Purpose |
|:-------|:--------|
| `src/lib/utils/currency/currencyGraph.ts` | Graph construction, DFS pathfinding, the depth rule |
| `src/lib/stores/currencyGraphStore.ts` | Session-level caching + public API |
| `src/lib/workers/currencyRoutes.worker.ts` | The search, off the main thread |

## 🌐 The Currency Graph

The graph is a **MultiDirectedGraph** (from the [graphology](https://graphology.github.io/) library):

- **Nodes** = all ISO 4217 currency codes (~180), from `GET /utilities/currencies`
- **Edges** = provider capabilities, from `GET /fx/providers`

### 🔗 Edge Construction

For each provider `P` (excluding `MANUAL`), each base `B` in `P.base_currencies` and each target `T` in
`P.target_currencies` (with `B != T`), `buildCurrencyGraph()` adds **one directed edge** `B ➔ T` with payload
`{provider: P.code}`.

1. **Single directed edges** — one edge $B \to T$ per (provider, base, target). No reverse edge $T \to B$ is added.
2. **Bidirectionality via DFS** — the DFS explores both outbound edges ($B \to T$) and **inbound** edges ($T \leftarrow B$) at each node, effectively traversing in reverse.
3. **Multi-graph** — if two providers both cover 🇪🇺 EUR→🇺🇸 USD, there are two parallel edges with different `provider` attributes (graphology's default `Graph` would refuse the second one).

### ❓ Why Single-Direction Edges?

| Approach | Edges | Pros | Cons |
|:---------|:------|:-----|:-----|
| Bidirectional (2 edges per pair) | `2 * E` | Simple DFS (outbound only) | Doubled memory, unclear semantics |
| **Single + DFS inbound** ✅ | `E` | Clear semantics, compact | DFS must explore 2 directions |

The single-direction approach encodes the real relationship: *"Provider P publishes rates from B to T"*. The backend's `compute_chain_rate()` uses alphabetical normalization to decide whether to use the rate directly or invert it ($1/\text{rate}$).

## 📐 Simplified Example Graph

Consider 4 providers and 5 currencies:

```mermaid
graph TD
    subgraph Providers
        ECB["🇪🇺 ECB (EUR)"]
        FED["🇺🇸 FED (USD)"]
        BOE["🇬🇧 BOE (GBP)"]
        SNB["🇨🇭 SNB (CHF)"]
        
        ECB ~~~ BOE
        FED ~~~ SNB
    end

    subgraph Currencies
        EUR["🇪🇺 EUR"]
        USD["🇺🇸 USD"]
        GBP["🇬🇧 GBP"]
        CHF["🇨🇭 CHF"]
        RON["🇷🇴 RON"]
    end

    Providers ~~~ Currencies

    EUR -->|ECB| USD
    EUR -->|ECB| GBP
    EUR -->|ECB| CHF
    EUR -->|ECB| RON
    USD -->|FED| EUR
    USD -->|FED| GBP
    USD -->|FED| CHF
    GBP -->|BOE| USD
    GBP -->|BOE| EUR
    CHF -->|SNB| EUR
```

Each arrow is a directed edge with the provider label. The DFS can traverse any edge in reverse (e.g., go from 🇺🇸 USD to 🇪🇺 EUR via the ECB edge 🇪🇺 EUR→🇺🇸 USD).

### 📋 Example: All Routes from 🇷🇴 RON to 🇺🇸 USD {: #example-routes }

🇷🇴 RON's only edge is ECB's, so every route starts `🇷🇴 RON →[ECB]→ 🇪🇺 EUR`. The DFS finds eight:

| # | Path after 🇷🇴 RON →[ECB]→ 🇪🇺 EUR | Steps | Providers |
|:--|:-----|:------|:----------|
| 1 | `→[ECB]→ 🇺🇸 USD` | 2 | ECB × 2 |
| 2 | `→[FED]→ 🇺🇸 USD` | 2 | ECB + FED |
| 3 | `→[ECB]→ 🇬🇧 GBP →[BOE]→ 🇺🇸 USD` | 3 | ECB × 2 + BOE |
| 4 | `→[ECB]→ 🇬🇧 GBP →[FED]→ 🇺🇸 USD` | 3 | ECB × 2 + FED |
| 5 | `→[ECB]→ 🇨🇭 CHF →[FED]→ 🇺🇸 USD` | 3 | ECB × 2 + FED |
| 6 | `→[BOE]→ 🇬🇧 GBP →[BOE]→ 🇺🇸 USD` | 3 | ECB + BOE × 2 |
| 7 | `→[BOE]→ 🇬🇧 GBP →[FED]→ 🇺🇸 USD` | 3 | ECB + BOE + FED |
| 8 | `→[SNB]→ 🇨🇭 CHF →[FED]→ 🇺🇸 USD` | 3 | ECB + SNB + FED |

No 4-step route exists here: a longer walk revisits a currency or uses ECB a third time.

!!! warning "Chain Failure Risk"

    If **any single step** in a chain fails (provider down, API error), the **entire chain** fails. Shorter chains are more reliable.

## 🔍 DFS Algorithm

### 📝 Pseudocode

`findAllPaths(graph, source, target, maxDepth = 4)`:

```
function findAllPaths(graph, source, target, maxDepth=4):
    validPaths = []
    stepsToTarget = distancesTo(graph, target, maxDepth)   ← BFS from the target, both directions

    function dfs(currentNode, pathEdges, visitedNodes, providerUseCount):
        if currentNode == target:
            validPaths.append(copy(pathEdges))
            return

        if len(pathEdges) >= maxDepth:
            return

        // moves(currentNode): outbound edges (currentNode → T) first, then inbound (S → currentNode),
        // only neighbours present in stepsToTarget; built once per node per call
        for each (neighbor, provider) in moves(currentNode):
            if neighbor ∈ visitedNodes:                                       ← Constraint 1
                continue
            if len(pathEdges) + 1 + stepsToTarget[neighbor] > maxDepth:       ← Pruning
                continue
            if providerUseCount[provider] >= 2:                               ← Constraint 2
                continue

            // ADVANCE
            pathEdges.push({from: currentNode, to: neighbor, provider})
            visitedNodes.add(neighbor)
            providerUseCount[provider] += 1

            dfs(neighbor, pathEdges, visitedNodes, providerUseCount)

            // BACKTRACK
            pathEdges.pop()
            visitedNodes.remove(neighbor)
            providerUseCount[provider] -= 1

    dfs(source, [], {source}, {})
    return sort(validPaths, by=length)
```

Backtracking keeps one path on the stack at a time; a path is copied to `validPaths` only when it reaches the target.

### 📏 Constraints

#### 🔄 Constraint 1 — Simple Paths (No Repeated Nodes)

$$
\text{neighbor} \notin \text{visitedNodes}
$$

Each currency appears **at most once** in a path: no cycle (A → B → A) and no pointless round-trip such as
`🇪🇺 EUR→🇺🇸 USD→🇬🇧 GBP→🇪🇺 EUR→🇷🇴 RON`, whose detour only adds failure risk.

The source is in `visitedNodes` from the start; the target is **not**, since reaching it is the exit condition.

#### 2️⃣ Constraint 2 — Max 2 Uses per Provider

$$
\text{providerUseCount}[\text{provider}] < 2
$$

A provider such as ECB has **one base** (🇪🇺 EUR) and **many targets**. Bridging through 🇪🇺 EUR with ECB takes
**two edges**, one to reach it and one to leave it (`🇷🇴 RON →[ECB]→ 🇪🇺 EUR →[ECB]→ 🇺🇸 USD`); a third ECB edge
would be redundant, since the path has already left the ECB hub.

#### ✂️ Pruning

`distancesTo` is a BFS from the target that ignores direction, simple paths and provider uses: a lower bound, so
cutting a branch that cannot reach the target in the steps left never drops a path.
`currency/currencyGraph.scale.test.ts` checks the pruned search against an unpruned copy (`findAllPathsUnpruned`):
same chains, same order.

### ↔️ Bidirectional Traversal

At each node `moves()` lists the outbound edges (`graph.forEachOutboundEdge`: the native direction, rate used as-is)
and then the inbound ones (`graph.forEachInboundEdge`: the reverse direction, rate inverted by the backend). The
`ChainStep` always records the **logical** direction, `{ from: currentNode, to: neighbor }`; the backend decides
whether to invert the rate via alphabetical normalization in `compute_chain_rate()`.

### 🌳 Visualization: DFS Tree for 🇷🇴 RON → 🇺🇸 USD

```mermaid
graph TD
    START["🇷🇴 RON (start)"] --> E1["🇪🇺 EUR via ECB"]

    E1 --> U1["✅ 🇺🇸 USD via ECB"]
    E1 --> U2["✅ 🇺🇸 USD via FED"]
    E1 --> G1["🇬🇧 GBP via ECB"]
    E1 --> G2["🇬🇧 GBP via BOE"]
    E1 --> C1["🇨🇭 CHF via ECB"]
    E1 --> C2["🇨🇭 CHF via SNB"]
    E1 --> X["❌ RON via ECB<br/>(visited)"]

    G1 --> U3["✅ USD via BOE"]
    G1 --> U4["✅ USD via FED"]
    G2 --> U5["✅ USD via BOE"]
    G2 --> U6["✅ USD via FED"]
    C1 --> U7["✅ USD via FED"]
    C2 --> U8["✅ USD via FED"]

    style START fill:#22c55e,color:#ffffff
    style X fill:#ef4444,color:#ffffff
```

A branch is cut before recursing: a visited neighbour (❌), a provider used twice (🇬🇧 GBP reached via ECB cannot
leave via ECB), a neighbour too far from the target.

## ⏱️ Complexity

With $N$ = number of currencies, $E$ = number of edges, $D$ = `maxDepth`:

| Metric | Value | Notes |
|:-------|:------|:------|
| Time (worst case) | $O(E^D)$ | Exponential in depth, but $D \le 4$ |
| Time (practical) | **a few ms** with the depth rule | On the synthetic catalogue with every central bank (`wave2Providers`, ~180 currencies, ~990 edges): 0.2–2 ms for most pairs, ~30 ms at worst (a pair with one level only, whose level detection searches up to 4) |
| Space | $O(D)$ | Path stack depth (recursive DFS) |
| Output | Sorted by length | Shortest paths first |

The number of chains still grows with the catalogue: there, a pair of majors has about 200 000 chains at depth 4
(EUR→USD: 201 625, 140–175 ms to build), almost all of 4 steps. Hence the depth rule and the worker below. The test
prints these figures, never asserts them.

## 🎚️ How Deep the Route Picker Searches {: #route-depth }

The route picker does not search at a fixed depth. `findRoutePaths()` (`currency/currencyGraph.ts`) finds the **first level**
(chain length) that holds a chain, then searches **up to the next level with chains**:

| Shortest chain | The picker offers |
|:---------------|:------------------|
| Direct (1 step) | 1 and 2 steps |
| 2 steps | 2 and 3 steps |
| 3 steps | 3 and 4 steps |
| Direct, none at 2 (a gap) | 1 step and the first level after the gap (3, else 4) |
| One level only | The search goes up to the cap, 4 |

- **The cap is 4** (`ROUTE_DEPTH_CAP`).
- **Levels without building chains:** `hasChainOfLength()` answers whether a level holds a chain and stops at the first
  one, so detecting the levels never costs the chains of a level. It uses the same constraints as `findAllPaths()`
  (simple paths, a provider at most twice): the BFS distance alone ignores the provider limit.
- **Levels on the configured providers:** `routeSearchDepth()` reads the levels on the graph of the configured
  providers (`configured !== false`), so a pair whose only short chains need a provider still to configure (a missing
  API key) keeps its longer usable chains. With no configured chain at all, the levels come from the full graph.
- The routes offered come from the full graph up to that depth, so the routes to configure still show (dimmed).
- **Why:** every extra step is one more conversion, with its rounding, and one more source that must publish on the
  same day. With the central banks in the catalogue (BDI and BCB among them) almost every pair has a route of 1–2
  steps, while 4-step chains are about 97% of all chains.

!!! example "EUR→USD on the full synthetic catalogue"

    Shortest level 1, next level 2: the picker offers 329 chains (4 direct, 325 of 2 steps) instead of the 201 625 of a
    depth-4 search (`currencyGraph.scale.test.ts`, block «depth rule»).

## 🧵 The Search Runs in a Web Worker

`findConversionPaths()` (`currencyGraphStore.ts`) sends the providers (code, currencies, `configured`) and the currency
codes to the worker through one `WorkerPool` (`lib/workers/currencyRoutesPool.ts`, size 1, created at the first
search).

- The worker builds both graphs for every request (about 1 ms) and answers `findRoutePaths()`: the page never waits,
  and a provider configured meanwhile counts at the next search. It imports only `currencyGraph.ts`: the store and
  `$lib/api` pull SvelteKit modules a worker bundle cannot load.
- Where no `Worker` exists (SSR, the node test environment) the same function runs in the current thread.
- `FxProviderSelect` draws only its latest request's answer, never the routes of a pair changed meanwhile.

## 💾 Session-Level Caching

The graph is built **once** per browser session and cached in `currencyGraphStore.ts` (simplified):

```typescript
// Module-level state
let cachedGraph: CurrencyGraph | null = null;
let buildPromise: Promise<CurrencyGraph> | null = null;  // shared by concurrent callers

export async function getCurrencyGraph(): Promise<CurrencyGraph> {
    if (cachedGraph) return cachedGraph;
    if (buildPromise) return buildPromise;
    buildPromise = (async () => {
        try {
            // Providers (fxProviderCatalogue) and currencies (any language: only codes are used), in parallel
            const [providersResponse] = await Promise.all([providerListForGraph(), currenciesReady]);
            const graph = buildCurrencyGraph(providers, allCurrencyCodes);
            // Kept only when every provider came with its currencies
            if (!providers.some((p) => p.currencies_unavailable)) cachedGraph = graph;
            return graph;
        } finally {
            buildPromise = null;
        }
    })();
    return buildPromise;
}
```

- **Why caching works**: the currency list (`GET /utilities/currencies`, from `pycountry`) and the providers' base
  currencies do not change while the server runs; the user's routes and rates are not graph inputs.
- **The backend's lists**: each provider's `target_currencies` in `GET /fx/providers` come from a 24 h backend cache
  (`backend/app/services/fx/catalog.py`). When a fetch fails or takes longer than 5 s, the backend answers with the
  last list that provider returned in this process and retries after 5 minutes.
- **Right after a restart** there is no last list: the provider's own `fallback_currencies` answers instead (ECB has
  a built-in list; empty for a provider without one), and the retry comes after 30 seconds.
- **An incomplete graph**: a provider with no list at all is flagged `currencies_unavailable`; the store returns that
  graph without caching it, and the next build refreshes `fxProviderCatalogue` (`providerListForGraph()`).
- **No invalidation API**: the graph stays in module state until a full reload, which fetches both endpoints again;
  a failed request is not kept. Until then the graph keeps its lists, a provisional built-in one included.
- **Readiness without a rebuild**: after a save of the plugin settings, `refreshFxProviderReadiness()` updates the
  cached providers' `configured` and moves `fxProvidersVersion`, so the pickers redraw.

## 🧭 Route Sorting in the UI

When multiple paths are found, `FxProviderSelect.svelte` sorts them:

1. **Direct routes** (1-step) appear first in their own section
2. **Chain routes** are grouped by step count (2-step, 3-step, 4-step)
3. Within each group, chains are sorted by:
    1. **Configured legs** (descending) — chains whose steps reuse already-registered pairs appear first
    2. **Unique provider count** (ascending) — fewer providers = simpler
    3. **Key** (alphabetical tiebreaker)

- The picker opens from **Add conversion route**. Under **Not usable** it lists every provider other than `MANUAL` that
  appears in no path for the pair, leaving out a provider whose list is `currencies_unavailable`.
- With no direct route, the first chain group opens by itself.
- An open group draws at most `CHAIN_PAGE` (200) chains in this order; **Show more** (`fx-route-chain-more-<steps>`,
  `data-hidden` = the chains not drawn) draws 200 more per click, and a new search starts again from 200. Drawn whole,
  a 4-step group of tens of thousands of chains (NOK→USD: ~36 000) crashes the browser tab.
- The search splits the query on spaces and keeps a route only when every token matches its search text: provider
  codes and names, plus the code, name, flag and country names of each currency on the path. It always filters every
  chain, drawn or not; each route's search text is built at the first search.
- A provider's `warning_i18n` shows on a route as ⚠️, or as ℹ️ when its `warning_level` is `info`; a route with both
  kinds of note shows ⚠️ (`data-warning-level` publishes the level).

## 📤 Output Format

Each path is a `ChainStep[]` array, directly usable as `chain_steps` in `POST /fx/providers/routes`:

```typescript
interface ChainStep {
    from: string;    // Source currency (logical direction)
    to: string;      // Target currency (logical direction)
    provider: string; // Provider code (e.g., "ECB")
}

// Direct route
[{ from: "EUR", to: "USD", provider: "ECB" }]

// 2-step chain
[
    { from: "RON", to: "EUR", provider: "ECB" },
    { from: "EUR", to: "USD", provider: "ECB" }
]
```

No transformation is needed between the DFS output and the API request body.

### 💾 How the Modal Saves the Routes

`FxPairAddModal.svelte` builds the `POST /fx/providers/routes` body from the selection:

- The selected routes sit in an `OrderableList` (drag and drop); they are posted in list order with
  `priority` 1…n, so the first one is the primary route.
- With no route selected, the pair gets one `MANUAL` step
  (`{from: base, to: quote, provider: "MANUAL"}`) at `priority` 999, the backend's
  `MANUAL_PRIORITY` (`backend/app/services/fx_providers/manual/plugin.py`).
- **Also create intermediate pairs** (shown when a chain is selected) adds, for every chain step
  whose pair is neither configured yet nor the main pair, a 1-step route at `priority` 1,
  deduplicated across chains.
- A pair that is already configured cannot be created again: the save button is disabled, and before posting the
  modal checks the configured pairs it holds and drops the save if the pair is among them.
- That check does not reload the pairs: `ensureFxRoutesLoaded()` (`fxRoutesStore.ts`) answers from the store until
  `invalidateFxRoutes()` empties it (after a save of this tab), so a pair another tab configured since the last load
  is not seen.
- A creation posts the pair and its intermediate pairs in one plain request.

**Edit mode** (**Providers** on the pair page):

- The modal posts the pair's new list in one request with `?replace=true`: the backend keeps exactly those routes for
  the pair, in one transaction, so a save that fails or never arrives leaves the pair as it was. With an empty list it
  posts the `MANUAL` item, and the pair becomes manual.
- It never deletes the pair's routes first: a failed post would leave the pair with no route, and a whole-pair delete
  never reinstates the `MANUAL` sentinel.
- The intermediate pairs go first, in a plain request, then the pair alone with `?replace=true`: `replace` applies to
  every pair a request names, so a leg another tab configured meanwhile would lose its other routes. The plain request
  keeps them, though it still rewrites the leg's `priority` 1, as a creation does.
- Legs refused: nothing is written. Legs written and the pair refused: the pair is as it was, and the legs stay
  configured.
