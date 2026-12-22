# 🎨 Frontend Contract {: #frontend }

Panels change; the plumbing below them, under `frontend/src/lib/features/risk/`, is the stable
part. The panels are in [Risk UI](../../../frontend/components/features/risk-lab/index.md).

## 🧾 Requests and the Session Cache {: #risk-store }

- `riskRequest.ts` builds every request with `buildRiskQueryRequest()` and
  `buildRiskAnalyticRequest()`, canonicalized — sorted scope ids, upper-case currency, sorted
  replay proxies and exclusions — and parsed with the generated Zod schema, so equivalent
  questions serialize identically.
- `riskStore.svelte.ts` caches the two catalogues, the query answers
  and the eligibility verdicts for the session. A query key is the user id plus the canonical
  request, with one flight per key shared by every caller.
- `queryRisk()` answers in three ways: a response; a rejection, remembered only while there is no
  answer to fall back on; or `null`, a **discard**, when the session or the cache generation moved
  while the request was in flight.
- `markRiskStale()`, registered as a portfolio-mutation listener, marks query and eligibility
  answers stale and **keeps** them, so a panel shows them while it asks again; the catalogues are
  left alone.
- `invalidateRisk()`, registered as a client-session reset, forgets everything and discards every
  answer in flight.
- `queryEligibility()` splits the ids into batches of 500, merges the verdicts and caches them per
  user, period, currency and id set.

### The Memory of the Tracks {: #trajectory-store }

The four trajectory layers have a memory of their own, `trajectoryStore.svelte.ts`, because a page asks them again one by
one. What a layer reads, and how the layers are joined, is in `trajectoryLayers.ts`, pure functions.

| What happens | What is asked |
|:-------------|:--------------|
| The time bar moves, or a window already seen comes back | nothing |
| Another risk-free rate | the ratios, and the portfolio's own layer |
| Another window, benchmark, period or currency | every layer |
| A write on prices or exchange rates, a refresh | every layer |
| A transaction | the portfolio's own layer, and the others when its assets changed; nothing on a set of assets |

- **One request** goes out for a question: `queryTrajectory()` puts every layer it lacks in it, and waits for the ones
  already on their way. A second one follows only when the answer shows other days or other assets.
- **Layers are joined by subject and instant** only when their heads are equal (`window_days`, `step_weeks`, `calendar_id`,
  `instants`). When a new layer has another head, it is not kept and every layer is asked again, together.
- **A write marks layers old and keeps them** (`markTrajectoryStale()`); a session change forgets them. A mark asks nothing
  and redraws nothing: live prices mark every minute, so the page asks when it reloads.
- **A refused layer is an answer**: it is remembered, and is not asked again until a write.
- **A layer the catalog does not publish** is never asked (`trajectoryLayersFor()`).

How these stores sit among the other caches is described in
[Domain State](../../../frontend/state/domain-state.md).

## 🕹️ The Panel Controller {: #panel-controller }

`createRiskPanelController(inputs, options)`
(`frontend/src/lib/features/risk/riskPanelController.svelte.ts`) is the plumbing behind every risk
panel; it has no markup.

- **Base waves.** It loads the analytics catalogue, then sends up to two requests, a `historical`
  wave and a `current_composition` wave, whose analytics come from `buildBaseAnalytics()`. Every
  code is gated on the capabilities the catalogue advertises for the scope and mode, so an
  analytic the scope does not support is simply not asked.
- **Options** opt a surface into more codes: `includeDrawdownSummary`, `includeMonthlyVar`,
  `includeCurrentCompositionRiskReturn`, `includeRateShock`, `includeAssetSetLevels`,
  `includeAssetSetLossLevels`, `includeAssetSetPaidLevels`.
- **On-demand runs.** `comparison`, `stress`, `replay` and `simulation` run through
  `runGuarded()`, each under its own generation counter, so a stale answer can never overwrite a
  fresh one.
- **Signature.** `baseSignature()` — canonical scope, dates, currency, risk-free rate and the lab's
  benchmark — decides when answers stop being valid. When it moves, the controller discards them,
  reloads the base waves and relaunches the on-demand runs in flight, through the hosts' launchers.
- **Discards.** A discarded answer is asked again, up to `RISK_DISCARD_ATTEMPTS` (3) attempts in
  all, as for the catalogue fetches. After the last one the controller reports it —
  `loadDiscarded` for the base waves, `discarded[analysis]` for an on-demand run — and the levels
  word it as `risk.errors.answer_discarded`: distinct from a failure and from an empty result.
- **Data quality.** `mergeQualityIssues()` merges the results' banner issues on
  `code + group_key`, so several controllers — the lab runs several — can feed one banner.

### 💶 The Risk-Free Rate Alone

When only the rate moved (`rateFreeSignature()` unchanged), every on-demand answer stays on screen.
The shock, the replay and the simulation do not read the rate, and nor do the comparison's beta
and correlation.

The comparison also carries the benchmark's Sharpe, so it is kept as `comparisonStale` and its
in-flight answer (asked at the old rate) is dropped; `L3Benchmark` asks it again on the new
`baseEpoch`. The new answer replaces it; a failure or a discard drops it as for any other
question, so a figure of the old rate never passes for the new one.

### 🗄️ Page Cache and Price Catch-Up

- **Page cache.** When the store still holds every base wave the panel needs, fresh or stale, the
  answers go on screen at once (`hydratedFromCache` on a first load) while the refresh runs.
  `handleSynced()` marks answers stale instead of forgetting them.
- **A failed refresh** of the question on screen keeps the figures and runs `onrefreshfailed`,
  when the host passed it; otherwise `loadError` is set and rendered in place of the levels.
- **After a price catch-up.** The controller listens to the portfolio bus through
  `onPricesCaughtUp()`. When a base wave is on screen it calls `loadBase(false, true)`, the
  `silent` reload: the stale mark of `markRiskStale()` makes the store ask, `refreshing` stays
  false, and the figures stay until the new ones land, outside `pageBusy`.
- With nothing on screen it does nothing, and the on-demand runs are not relaunched. Never
  `refreshVersion`: that is the user's Refresh.

## 🎯 Benchmark and Eligibility {: #benchmark }

- `riskBenchmarkStore.svelte.ts` holds **one** benchmark for every surface, persisted in
  `localStorage` under a user-scoped key (`lf_<userId>_risk_benchmark_asset`) and reset on a
  session change.
- `BenchmarkSelect.svelte` is the one benchmark picker (Dashboard and
  Broker L3 through `levels/L3Benchmark.svelte`, and the lab). It writes the shared store, and it
  lists apart, with the engine's reasons, the assets that cannot be measured over the page's
  period, asking `queryEligibility()` itself when it is given a period.
- It publishes a stored choice that cannot be measured as `blocked`, so no page asks a comparison
  it would then have to drop.
- `frontend/src/lib/features/risk/eligibility.ts` only reads and words the engine's verdicts. An
  asset with no verdict — not asked yet, or the request failed — stays selectable.

## 🧱 Component Families {: #components }

All under `frontend/src/lib/features/risk/`:

| Family | Entry | Mounted by |
|---|---|---|
| Four levels | `levels/RiskLevelsPanel.svelte`, with the L1–L4 components and the L4 steps in `levels/l4/`; pure helpers sit next to them | Dashboard and Broker Detail, **Risk** tab; on one asset through `AssetRiskTab.svelte`, which reads the position's value (`assetRiskTabRules.ts`) and says when prices come from a plan |
| *Asset Global* lab | `AssetSetRiskPanel.svelte`, with `AssetSetCorrelationSection`, `AssetSetComparisonLevels` (the L1° and L3° levels), `AssetSetReplaySection` and `LabAssetPicker` | Assets page, **Correlation** tab |

Each lab section owns its controller; because requests are canonical, identical questions share
one flight in the store. The lab never shows an amount of money: an asset set has no weights.
