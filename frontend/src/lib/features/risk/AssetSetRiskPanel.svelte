<script lang="ts">
    /**
     * AssetSetRiskPanel — the laboratory.
     *
     * This panel used to open on `assets.slice(0, 100)`: a hundred instruments,
     * a ten-thousand-cell matrix with its numbers already suppressed, and no
     * way back except ninety-odd clicks on an X. The system made a bad choice
     * on the user's behalf and then hid the undo.
     *
     * What changed:
     *
     * - the opening set is **remembered**, then **owned**, then **small** — see
     *   `resolveInitialSelectionWithSource`; the hundred survives only as the API's
     *   ceiling;
     * - three quick actions and a holdings command make a large set reachable
     *   *and* escapable, and a "+" — with its own search and type and currency
     *   filters — adds any number of assets in one go;
     * - Risk's eligibility engine decides which selected assets the analysis can
     *   use in the period; the others stay in the selection as greyed chips, with
     *   the engine's reason, and are left out of the requests (`analysedIds`);
     * - the broker control stopped pretending to be a filter. It was never one:
     *   it replaced the selection wholesale. It is now a command beside the quick
     *   actions — "All mine", or one broker — that loads what is held and then
     *   leaves the selection to the user (see `runHoldingsPreset`).
     *
     * **No amount of money appears anywhere on this page.** Not in this panel,
     * not in the levels mounted below it. An asset set has no weights, so any
     * euro figure would be an arithmetic claim about a portfolio the user never
     * described. Percentages and coefficients only.
     *
     * WHY THE LEGACY PANEL IS NO LONGER MOUNTED HERE, and the one thing its
     * removal did take away. `RiskAnalysisPanel` gates each of its eight sections on a
     * capability the backend advertises for the scope (its `supports*`
     * derivations, each a `hasRiskCapability(catalog, code, scope.kind, mode)`), and on
     * `asset_set` the backend advertises **two** analytics: `correlation` and
     * `stress`. So on this page the legacy contributed exactly two analytics, and
     * both were defects:
     *
     *   - a **second** correlation matrix, identical to the one above it, which
     *     put two `risk-correlation-heatmap` nodes in one document and made
     *     every selector inside it ambiguous under Playwright strict mode;
     *   - the **hypothetical shock**, which `03-mappa-livelli-pagine` §3.3
     *     forbids here: without weights it rewrites its own input in a different
     *     shape and calls the result a scenario.
     *
     * Its historical replay — the one rung this page *is* allowed to show — was
     * unreachable from here anyway: the block holding `risk-replay-controls`
     * sits behind `{#if scope.kind === 'asset'}`, inside `{#if supportsStress}`.
     * It is named by the testid it contains, not by its guard, because the same
     * guard text also wraps the stress controls just above it. The page showed
     * the forbidden rung and hid the permitted one, which is what
     * `AssetSetReplaySection` now corrects.
     *
     * 🔴 The component itself is **not** deleted: `AssetRiskScenariosView`
     * still mounts it for Asset Detail, which `03` parks in beta and keeps out
     * of this redesign. What left is one mount, not the code.
     *
     * 🔴 **What the removal did take away (R2-128)**: the legacy also carried this
     * page's only *price and exchange-rate* sync (`risk-sync-button` opening a
     * `PageSyncModal`). The page's own sync refreshes prices only, so for two
     * rounds nothing here could refresh the rates a converted series stands on.
     * It was not a defect, it was a loss — the first reading of this docstring
     * checked whether the removed code left anything *orphaned* and missed that a
     * *capability* had become unreachable. The sync is back, scoped to the
     * selection: after an accepted run every section re-reads its base, and the
     * replay forgets an answer computed on the prices just replaced. Since F-3b its
     * button is the page toolbar's — one sync per page, where the grid tab keeps its
     * own — and it reaches this panel's modal through `openSync`, with `canSync`
     * telling the page when there is nothing to sync.
     */
    import {onDestroy, untrack} from 'svelte';
    import {AlertTriangle, Briefcase, CheckCheck, FlipHorizontal, RefreshCw, Square, Wallet, X} from 'lucide-svelte';

    import {goto} from '$app/navigation';
    import {_ as t} from '$lib/i18n';
    import FxPairAddModal from '$lib/features/fx/FxPairAddModal.svelte';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import {DataQualityBanner} from '$lib/components/ui/feedback';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import SelectPopover from '$lib/components/ui/select/SelectPopover.svelte';
    import PageSyncModal from '$lib/components/ui/modals/PageSyncModal.svelte';
    import {singleValue} from '$lib/features/risk/riskTypes';
    import {fetchReport} from '$lib/stores/portfolio/portfolioStore.svelte';
    import {assetStoreVersion, ensureAssetsLoaded, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {brokerStoreVersion, getAccessibleBrokers} from '$lib/stores/reference/brokerStore';
    import {createBrokerListRead} from '$lib/features/brokers/brokerListRead.svelte';
    import BrokerListNotice from '$lib/features/brokers/BrokerListNotice.svelte';
    import {ensureFxRoutesLoaded, fxRoutesVersion, getConfiguredPairSlugs} from '$lib/stores/reference/fxRoutesStore';
    import {invalidateRisk, queryEligibility, RISK_DISCARD_ATTEMPTS} from '$lib/features/risk/riskStore.svelte';
    import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
    import {mergeQualityIssues} from '$lib/features/risk/riskPanelController.svelte';
    import AssetSetCorrelationSection from './AssetSetCorrelationSection.svelte';
    import AssetSetComparisonLevels from './AssetSetComparisonLevels.svelte';
    import AssetSetReplaySection from './AssetSetReplaySection.svelte';
    import AssetChip from './AssetChip.svelte';
    import BenchmarkSelect from './BenchmarkSelect.svelte';
    import LabAssetPicker from './LabAssetPicker.svelte';
    import {partialNotice} from './levels/partialNotice';
    import RiskPartialNotice from './levels/RiskPartialNotice.svelte';
    import type {RiskBenchmarkState} from '$lib/features/risk/riskBenchmarkStore.svelte';
    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import {applyBulkAction, labBenchmarkId, labL3Waits, MAX_SELECTED_ASSETS, readPersistedSelection, resolveInitialSelectionWithSource, writePersistedSelection, type BulkAction, type SelectionSource} from './assetSetSelection';
    import {dayFormatter, describeEligibility, EMPTY_VERDICTS, fitPeriodOffer, isSelectable, type DayRange, type EligibilityView, type EligibilityVerdicts} from './eligibility';
    import {addPairSides, buildSyncTargets, labQualityAction} from './syncTargets';
    import RiskPeriodLine from './levels/RiskPeriodLine.svelte';
    import RiskFreeRateField from './RiskFreeRateField.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import {logLocalError} from '$lib/api/apiErrorConsole';

    interface AssetOption {
        id: number;
        display_name: string;
        currency: string;
        icon_url?: string | null;
        asset_type?: string | null;
        provider_code?: string | null;
        active?: boolean;
        /** Transactions across every broker the user can see: the fallback's ranking. */
        tx_count?: number;
    }

    interface Props {
        assets: AssetOption[];
        dateStart: string;
        dateEnd: string;
        targetCurrency: string;
        /**
         * Called after an **accepted** sync, so the page can refresh what it holds
         * outside this panel (the grid's price series). An omission is never read as
         * acceptance: a run the user did not start refreshes nothing.
         */
        onsynced?: () => void | Promise<void>;
        /**
         * Whether the selection has anything to sync, mirrored for the page: the sync
         * button lives in the page's toolbar (one sync per page, V1) and must not offer
         * a run over an empty selection.
         */
        canSync?: boolean;
        /**
         * Move the page's period — the toolbar's — to the one the engine suggests for the
         * selection. The period belongs to the page, so the panel can only ask for it.
         */
        onfitperiod?: (range: DayRange) => void;
    }

    let {assets, dateStart, dateEnd, targetCurrency, onsynced, canSync = $bindable(false), onfitperiod}: Props = $props();

    let selectedAssetIds = $state<number[]>([]);
    let brokerAssetsLoading = $state(false);
    let brokerLoadFailed = $state(false);
    /** The last holdings command found nothing held, and left the selection alone. */
    let brokerLoadEmpty = $state(false);
    let presetOpen = $state(false);
    let seedInitialized = false;
    /** The opening selection is waiting for the holdings report (rung 2 of the ladder). */
    let seeding = $state(false);
    /** The user changed the selection by hand: a late opening seed must not overwrite that. */
    let selectionTouched = false;
    let selectionSource = $state<SelectionSource | null>(null);
    let brokerRequestGeneration = 0;

    /**
     * R2-128 — the price and exchange-rate sync, scoped to the selection.
     *
     * The same rule `RiskPanelHeader` and `RiskAnalysisPanel` apply on the single-scope
     * pages, through the shared `buildSyncTargets`: the selection's prices, plus every
     * configured pair that converts one of them into the target currency.
     */
    let syncOpen = $state(false);
    let syncGeneration = $state(0);
    /**
     * RN-03 (F2): the accepted syncs only, apart from `syncGeneration`, which a reload raises too.
     * A sync can bring prices in, and a verdict follows the prices (D378): both eligibility
     * questions below carry this count, so a sync asks the engine again. A reload syncs nothing
     * and changes no verdict; were it to ask again, the verdicts would be unsettled meanwhile, and
     * with a benchmark chosen L3° waits for settled verdicts (`labL3Waits`) by being unmounted.
     */
    let pricesSyncedGeneration = $state(0);
    let syncTargets = $derived.by(() => {
        void $assetStoreVersion;
        void $fxRoutesVersion;
        return buildSyncTargets(selectedAssetIds, targetCurrency, getAssetInfo, getConfiguredPairSlugs());
    });

    /**
     * This page has three controllers, one per section, so there is no single
     * `handleSynced` to call. What they need is the generation, handed to every
     * section as its `refreshVersion`: each re-reads its base, and the replay also
     * forgets its answer (see `AssetSetReplaySection`). No controller listens to
     * the risk cache itself, so dropping the cache alone would leave every section
     * on its pre-sync answer.
     *
     * By the time this runs, a sync that wrote has already marked the risk answers
     * stale: the sync requests are portfolio mutations (`isPortfolioAffectingMutation`)
     * when their answer says they wrote, and `riskStore` registers `markRiskStale` as
     * their listener; one that wrote nothing has marked nothing. The explicit hard reset
     * (`invalidateRisk`) makes every section ask again either way, so this refresh does
     * not depend on how those URLs, or their answers, happen to be classified.
     *
     * 🔴 **The page refreshes first, the sections after.** The page's `onsynced`
     * re-reads its price series, which reassigns its `assets` list several times.
     * Its live-price poll used to re-run on every one of those reassignments — each
     * run a write (`POST /assets/prices/current`) and so a portfolio mutation, which
     * then dropped every risk answer in flight (since the page cache it only marks them
     * stale) — until it was keyed on the set of ids
     * (`liveAssetIdsKey` in `assets/+page.svelte`). The order outlived the reason it
     * was introduced for, and is kept on purpose: it costs nothing, and it keeps the
     * sections clear of whatever that refresh sets off if the poll ever regresses,
     * since `loadBase` re-asks only up to `RISK_DISCARD_ATTEMPTS` in all. `finally`, so a
     * page refresh that fails still leaves the sections re-asked on the new data.
     *
     * A run that was not accepted changed nothing, so it refreshes nothing.
     */
    async function handleSynced(detail: {accepted: boolean}): Promise<void> {
        if (detail?.accepted !== true) return;
        try {
            await onsynced?.();
        } finally {
            invalidateRisk();
            pricesSyncedGeneration += 1;
            syncGeneration += 1;
        }
    }

    $effect(() => {
        canSync = syncTargets.assets.length > 0 || syncTargets.fxPairs.length > 0;
    });

    /** The page toolbar's sync, on this tab: the selection's prices and rates, through this panel's modal. */
    export function openSync(): void {
        if (canSync) syncOpen = true;
    }

    /**
     * The page toolbar's reload, on this tab: every section asks its base again.
     * Nothing was synced, so the page's own series are left alone — this is the
     * refresh half of `handleSynced`, without the sync it follows.
     */
    export function reload(): void {
        invalidateRisk();
        syncGeneration += 1;
    }

    let brokers = $derived.by(() => {
        void $brokerStoreVersion;
        return getAccessibleBrokers();
    });
    let selectedAssets = $derived(selectedAssetIds.map((assetId) => assets.find((asset) => asset.id === assetId)).filter((asset): asset is AssetOption => Boolean(asset)));

    /**
     * Risk's verdict on every asset of the catalogue for the period
     * (`POST /api/v1/risk/eligibility`, see `eligibility.ts`). Asked once for the
     * whole list, again when the list, the period or the currency changes — after a
     * short pause, so a date being typed asks once — and a superseded answer is
     * dropped. A failed call leaves no verdict, and no verdict means selectable:
     * the engine can make the lab stricter, never emptier.
     */
    let verdicts = $state<EligibilityVerdicts>(EMPTY_VERDICTS);
    let eligibilityFailed = $state(false);
    let eligibilityGeneration = 0;
    const ELIGIBILITY_DEBOUNCE_MS = 300;
    let catalogueKey = $derived(
        assets
            .map((asset) => asset.id)
            .sort((left, right) => left - right)
            .join(','),
    );
    /**
     * The eligibility question the page is asking now — list, period, currency, and the accepted
     * syncs so far (`pricesSyncedGeneration`) — or `null`
     * while there is none yet (the page's list still loading, no period). The selection is
     * restored before the list arrives, so "nothing to ask yet" is not an answer: L3° keeps
     * waiting for the list and its verdicts rather than asking with a benchmark that might
     * prove unmeasurable (`labL3Waits`).
     */
    let eligibilityQuestion = $derived(catalogueKey && dateStart ? `${catalogueKey}|${dateStart}|${dateEnd}|${targetCurrency}|${pricesSyncedGeneration}` : null);
    /** The question the last answer — or failure — was for. A failure settles it too: no verdict means selectable. */
    let eligibilityAnsweredFor = $state<string | null>(null);
    let eligibilitySettled = $derived(eligibilityQuestion !== null && eligibilityAnsweredFor === eligibilityQuestion);
    /**
     * RN-09 (C-23): the sections are mounted once a first verdict is in — an answer or a failure —
     * and stay mounted after it. A section's controller asks the moment it exists
     * (`RiskControllerHost`), and the lab leaves out of every request what the engine rules out
     * (`analysedIds`); mounted before the first verdict, each section asked about the whole
     * selection and again about the admitted part: two requests at every opening, the first one
     * drawn for a moment. Later questions (a new period, a sync) keep the sections mounted: L3°
     * waits for them through `labL3Waits` when a benchmark is chosen. A question not asked yet because
     * the page's list is still loading is waited for too: the selection is restored before the list
     * arrives. Only with no period is there no question to wait for.
     */
    let eligibilityKnown = $derived(eligibilityAnsweredFor !== null || !dateStart);

    $effect(() => {
        const ids = catalogueKey ? catalogueKey.split(',').map(Number) : [];
        const period = {start: dateStart, end: dateEnd};
        const currency = targetCurrency;
        const question = eligibilityQuestion;
        const generation = ++eligibilityGeneration;
        if (ids.length === 0 || !period.start || question === null) {
            verdicts = EMPTY_VERDICTS;
            return;
        }
        const timer = setTimeout(() => void loadEligibility(generation, question, ids, period, currency), ELIGIBILITY_DEBOUNCE_MS);
        return () => clearTimeout(timer);
    });

    /**
     * One question to the engine for a set of ids, through the risk store: asked once per session while its answer is
     * fresh (`queryEligibility`). The store answers `null` when `invalidateRisk()` discarded the question under way —
     * «Reload All» on this tab, which changes no question here, so nobody else would ask again: it is asked again, a
     * bounded number of times. `null` after a session change: that answer belongs to nobody on screen.
     */
    async function requestEligibility(ids: number[], period: {start: string; end: string}, currency: string): Promise<EligibilityVerdicts | null> {
        const session = getClientSessionGeneration();
        for (let attempt = 0; attempt < RISK_DISCARD_ATTEMPTS; attempt += 1) {
            const answer = await queryEligibility(ids, period, currency);
            if (!isClientSessionCurrent(session)) return null;
            if (answer) return answer;
        }
        throw new Error('The eligibility answer kept being discarded');
    }

    async function loadEligibility(generation: number, question: string, ids: number[], period: {start: string; end: string}, currency: string): Promise<void> {
        try {
            const next = await requestEligibility(ids, period, currency);
            if (next === null || generation !== eligibilityGeneration) return;
            verdicts = next;
            eligibilityFailed = false;
        } catch (error) {
            if (generation !== eligibilityGeneration) return;
            logLocalError('[Risk] Eligibility engine unavailable:', error);
            verdicts = EMPTY_VERDICTS;
            eligibilityFailed = true;
        }
        eligibilityAnsweredFor = question;
    }

    /** The verdicts in the reader's language, for the "+" and the chips. */
    let eligibilityView = $derived.by(() => {
        const formatDay = dayFormatter(uiLocale());
        const view = new Map<number, EligibilityView>();
        for (const [assetId, item] of verdicts.items) view.set(assetId, describeEligibility(item, verdicts, targetCurrency, $t, formatDay));
        return view;
    });

    /**
     * The same question for the **selection** alone, parked assets included, for the
     * "use the period in which all have prices" offer. The catalogue's answer cannot
     * serve: its common span is the catalogue's, and an unselected asset with a short
     * history would narrow the period offered to everyone (D1, agreed with Risk). The
     * selection holds at most a hundred ids, so this is one request. A failure only
     * withholds the offer; the verdicts on the chips come from the catalogue's answer.
     */
    let selectionVerdicts = $state<EligibilityVerdicts>(EMPTY_VERDICTS);
    let selectionEligibilityGeneration = 0;
    let selectionKey = $derived([...new Set(selectedAssetIds)].sort((left, right) => left - right).join(','));

    $effect(() => {
        const ids = selectionKey ? selectionKey.split(',').map(Number) : [];
        const period = {start: dateStart, end: dateEnd};
        const currency = targetCurrency;
        // Asked again after an accepted sync, like the catalogue's question (RN-03).
        void pricesSyncedGeneration;
        const generation = ++selectionEligibilityGeneration;
        if (ids.length === 0 || !period.start) {
            selectionVerdicts = EMPTY_VERDICTS;
            return;
        }
        const timer = setTimeout(async () => {
            try {
                const next = await requestEligibility(ids, period, currency);
                if (next !== null && generation === selectionEligibilityGeneration) selectionVerdicts = next;
            } catch (error) {
                if (generation !== selectionEligibilityGeneration) return;
                logLocalError('[Risk] Eligibility of the selection unavailable:', error);
                selectionVerdicts = EMPTY_VERDICTS;
            }
        }, ELIGIBILITY_DEBOUNCE_MS);
        return () => clearTimeout(timer);
    });

    let fitOffer = $derived(fitPeriodOffer(selectionVerdicts, selectedAssetIds));
    let fitDay = $derived(dayFormatter(uiLocale()));
    let fitNames = $derived.by(() => (fitOffer ? fitOffer.recoverable.map((assetId) => selectionLabels.get(assetId) ?? `#${assetId}`).join(', ') : ''));

    /** What the quick actions may bring in: the catalogue without what the engine rules out. */
    let candidates = $derived(assets.filter((asset) => isSelectable(verdicts, asset.id)));

    /**
     * What the sections analyse: the selection without the assets ruled out for the
     * period. Those stay **in the selection**, as greyed chips with the reason, and
     * are only left out of the requests: changing the period — by hand, or through
     * Risk's coming "fit to the common period" — brings them back without anyone
     * having to find them again. The sync still covers them, because an asset with no
     * prices is sometimes an asset that was never synced.
     */
    let analysedIds = $derived(selectedAssetIds.filter((assetId) => isSelectable(verdicts, assetId)));
    let parkedCount = $derived(selectedAssetIds.length - analysedIds.length);
    let atCapacity = $derived(selectedAssetIds.length >= MAX_SELECTED_ASSETS);

    /**
     * The "+" lists the page's own list and never the global asset cache. That is
     * what keeps the two in step: the old picker was backed by the cache and had to
     * be restricted by hand, because an asset chosen from the wider cache entered
     * `selectedAssetIds`, reached the API, and then failed to resolve into a chip
     * here — present in the analysis, invisible in the controls.
     */
    let room = $derived(Math.max(0, MAX_SELECTED_ASSETS - selectedAssetIds.length));

    /**
     * Names for the matrix's axes.
     *
     * Built from the page's own list first, because this panel already holds
     * every display name it put in the selection: no store round-trip, no
     * version token, and no `#id` for anything the reader picked themselves.
     * The store is consulted only for the case the comment above describes —
     * an id remembered from a previous visit that is no longer on the page,
     * present in the analysis and invisible in the controls. Dropping that
     * lookup would have been a quiet regression: the legacy resolved those ids
     * through the store, so they show a name today.
     */
    let selectionLabels = $derived.by(() => {
        void $assetStoreVersion;
        const labels = new Map<number, string>();
        for (const asset of selectedAssets) labels.set(asset.id, asset.display_name);
        for (const assetId of selectedAssetIds) {
            if (labels.has(assetId)) continue;
            const name = getAssetInfo(assetId)?.display_name;
            if (name) labels.set(assetId, name);
        }
        return labels;
    });

    /** Same sources, same order of preference as the labels: the matrix's "by type" ordering reads it. */
    let selectionTypes = $derived.by(() => {
        void $assetStoreVersion;
        const types = new Map<number, string | null | undefined>();
        for (const asset of selectedAssets) types.set(asset.id, asset.asset_type);
        for (const assetId of selectedAssetIds) {
            if (!types.has(assetId)) types.set(assetId, getAssetInfo(assetId)?.asset_type);
        }
        return types;
    });

    /**
     * Same sources again, resolved the way the selection's chips resolve an icon
     * (`AssetChip`): the asset's own, else its type's. The loss table's asset cells read
     * it; an id known to neither source gets no icon and shows its name alone.
     */
    let selectionIcons = $derived.by(() => {
        void $assetStoreVersion;
        const icons = new Map<number, string>();
        for (const asset of selectedAssets) icons.set(asset.id, asset.icon_url || getAssetTypeIconUrl(asset.asset_type));
        for (const assetId of selectedAssetIds) {
            if (icons.has(assetId)) continue;
            const info = getAssetInfo(assetId);
            if (info) icons.set(assetId, info.icon_url || getAssetTypeIconUrl(info.asset_type));
        }
        return icons;
    });

    /** BRK-2: whether the Broker list arrived; without it the «by broker» choices are missing. */
    const brokerList = createBrokerListRead();

    $effect(() => {
        untrack(() => void brokerList.read());
    });

    /**
     * The sync reads two caches it must load itself: the asset cache (for the
     * modal's rows) and the configured FX routes (for the pairs). Neither may be
     * borrowed from a neighbour. On `/assets` nothing else loads the routes — the
     * page fetches the same list into a variable of its own — so without this call
     * the pair set stays empty and the sync silently shrinks back to prices only,
     * which is the loss R2-128 recorded. The asset cache used to be warmed by the
     * old add-asset select, and that is exactly the kind of accident this call
     * stops relying on. Both loaders are idempotent; `RiskAnalysisPanel` does the
     * same.
     */
    $effect(() => {
        untrack(() => void Promise.all([ensureAssetsLoaded(), ensureFxRoutesLoaded()]));
    });

    /**
     * The opening selection — the D19 ladder, `resolveInitialSelectionWithSource`.
     *
     * Rung 1, the last selection, is known at once. Rung 2, what is held on the
     * period's last day, is a portfolio report and arrives later: until it does the
     * card says it is loading rather than "no assets". Anything the user does in
     * the meantime wins, and the late seed is dropped.
     */
    $effect(() => {
        if (seedInitialized || assets.length === 0) return;
        seedInitialized = true;
        const first = resolveInitialSelectionWithSource(assets, readPersistedSelection());
        if (first.source === 'persisted') {
            selectedAssetIds = first.ids;
            selectionSource = first.source;
            return;
        }
        untrack(() => void seedFromHoldings());
    });

    async function seedFromHoldings(): Promise<void> {
        seeding = true;
        const generation = ++brokerRequestGeneration;
        try {
            const held = await heldAssetIds(null, generation);
            if (generation !== brokerRequestGeneration || selectionTouched) return;
            const seed = resolveInitialSelectionWithSource(assets, null, held ?? []);
            selectedAssetIds = seed.ids;
            selectionSource = seed.source;
        } finally {
            seeding = false;
        }
    }

    /** Remember the set, so the next visit starts where this one ended. */
    $effect(() => {
        const ids = selectedAssetIds;
        if (!seedInitialized || seeding) return;
        untrack(() => writePersistedSelection(ids));
    });

    /**
     * The ids held on the period's last day — in one broker, or in every broker the
     * user can see when `brokerId` is `null` — restricted to the page's own list.
     * `null` when the report could not be read; `undefined` when a newer request
     * superseded this one.
     *
     * "Held" is what the report's holdings mean: an open position, quantity above
     * the dust threshold, on `dateEnd`. It is **not** the asset list's `held_by_me`,
     * which means "held today": the two agree only when the period ends today, and
     * the labels keep them apart. `fetchReport` is a portfolio route, but only the
     * holdings' `asset_id`s are read from it — no amount, no weight, no valuation
     * crosses into this page.
     */
    async function heldAssetIds(brokerId: number | null, generation: number): Promise<number[] | null | undefined> {
        const brokerIds = brokerId === null ? undefined : [brokerId];
        // `fetchReport` answers with a report or with `null`, and `null` covers two
        // different facts: a *failure* (it turns every error into `null` — nothing is ever
        // thrown at this caller) and a *discard* (a session change, or a hard reset of the
        // report cache, while the request was in flight). A portfolio mutation — on this
        // page the live-price poll, which writes today's prices — only marks the reports
        // stale since the page cache: the answer in flight is still returned. Read as
        // "no holdings", a null used to wipe the selection in silence. It is asked once
        // more — the right answer to a transient failure — and a second null is
        // reported as a failure.
        // Only the holdings are read, so the report is asked without its daily history and
        // allocation history: those two series are what made "All mine" wait, and nothing here
        // reads them. The lighter report is cached under its own key (`|nohist|noalloc`).
        const light = () => fetchReport(brokerIds, dateStart, dateEnd, targetCurrency, false, false, false, false, false);
        let report = await light();
        if (generation !== brokerRequestGeneration) return undefined;
        if (report == null) {
            report = await light();
            if (generation !== brokerRequestGeneration) return undefined;
        }
        if (report == null) return null;
        const onPage = new Set(assets.map((asset) => asset.id));
        const summary = singleValue(report.summary);
        return [...new Set((summary?.holdings ?? []).map((holding) => holding.asset_id))].filter((assetId) => onPage.has(assetId)).sort((left, right) => left - right);
    }

    /**
     * Replace the selection with what is held on the period's last day: in one
     * broker, or — `null` — in every broker the user can see ("All mine").
     *
     * A **command**, like the three quick actions beside it, and no longer a
     * select with a standing value. The select re-applied itself whenever the
     * period or the currency changed, so an asset added by hand after choosing a
     * broker vanished at the next change of dates, with nothing on screen saying
     * why. A command runs once, when it is pressed, and then the selection is
     * the user's again. Nothing held is an answer, not an instruction to empty the
     * table: the command says so and the selection stays as it was.
     *
     * Held assets the engine rules out for the period enter the selection too, as
     * greyed chips (see `analysedIds`): "all mine" means all of them.
     */
    async function runHoldingsPreset(brokerId: number | null): Promise<void> {
        selectionTouched = true;
        const generation = ++brokerRequestGeneration;
        brokerLoadFailed = false;
        brokerLoadEmpty = false;
        brokerAssetsLoading = true;
        try {
            const held = await heldAssetIds(brokerId, generation);
            if (held === undefined) return;
            if (held === null) {
                brokerLoadFailed = true;
                return;
            }
            if (held.length === 0) {
                brokerLoadEmpty = true;
                return;
            }
            selectedAssetIds = held.slice(0, MAX_SELECTED_ASSETS);
        } catch (error) {
            logLocalError('[Risk] Failed to resolve broker asset set:', error);
            if (generation === brokerRequestGeneration) brokerLoadFailed = true;
        } finally {
            if (generation === brokerRequestGeneration) brokerAssetsLoading = false;
        }
    }

    /**
     * The benchmark the comparison levels measure against, when one applies.
     *
     * Chosen in the shared picker (`BenchmarkSelect`), drawn in L3°'s frame above its table,
     * as on the Dashboard (the developer's review, 06/10: «sopra la tabella, esattamente come
     * in dashboard»; until then it was the last row of the selection card): the developer's
     * rule is that wherever a page measures against a benchmark it can be chosen there, and
     * that the picker opens on the current one. The panel owns the choice and hands the levels
     * the picker as a snippet (`benchmarkPicker`). The choice itself still
     * lives in the shared `riskBenchmark` store, so choosing it here chooses it on every risk
     * page — `03-mappa-livelli-pagine` §3.1: two pages comparing against different
     * references stop being comparable.
     *
     * The picker confirms a stored choice against the asset list before it says `set`
     * (`pending` until then), and only a confirmed choice reaches a request
     * (`labBenchmarkId`). A choice that is also one of the selected assets is offered and
     * used like any other (D371): the backend keeps it in the selection, measures it like
     * the others and leaves it out of the comparison's items, and L3° says in its own row
     * why its beta and correlation are blank. So the picker leaves nothing out and shows no
     * ⚠ here.
     *
     * 🔴 **L3° asks only once the picker has stopped saying `pending`.** A controller asks
     * its base wave the moment it exists. Created earlier, every load with a stored
     * benchmark would ask L3° twice — first without the benchmark, over another window,
     * then with it — and it would show figures that are replaced a moment later. Starting
     * at `pending` holds L3°'s controller back (`benchmarkPending`: the levels create it
     * only then); with nothing stored the picker reports `none` while it mounts. L1° does
     * not wait: it never uses the benchmark. The levels are no longer held back as a
     * whole, since the picker is drawn inside them and is what ends the wait.
     *
     * 🔴 **And until the lab's verdicts are in, when a benchmark is set** (D378, the
     * developer's decision of 06/10/2026: a benchmark that cannot be measured over the period
     * is not tried). The picker takes the lab's own verdicts (`eligibilityView`), shows the
     * ruled-out assets read-only, and says `blocked` when the chosen one is ruled out — the
     * choice stays stored, and `labBenchmarkId` keeps it out of L3°'s question. It does not
     * wait for those verdicts, so L3° does (`labL3Waits`): asked before they come, it would
     * try the benchmark and then ask again without it. A new period asks the engine again,
     * and L3° waits again.
     */
    let benchmarkValue = $state<number | null>(null);
    let benchmarkState = $state<RiskBenchmarkState>('pending');
    let benchmarkId = $derived(labBenchmarkId(benchmarkState, benchmarkValue));

    /**
     * One notice above the sections, as on the Dashboard (the developer's decision of 05/10).
     *
     * Every section reads the same selection over the same window, so a stale price or an
     * excluded asset used to be said once under each frame — the same sentence, read as four
     * problems. The frames now keep only what did not come back at all, and this notice says
     * what is partial, and why, once: from the results the correlation and the two levels
     * render, read through `bind:this`. The replay keeps its own, as L4 does on the Dashboard:
     * it answers another question, over a period of its own, so it hands the notice nothing.
     *
     * **And the banner above it** (decision B, 05/10): the data-quality issues of all four
     * controllers — the replay's included, as the Dashboard's banner reads its replay — merged
     * by Risk's one rule, `mergeQualityIssues`, on the key the banner renders them by. Its
     * actions go through `labQualityAction`: a sync opens this panel's own sync (the
     * selection's prices and rates), `add_fx_pair` this panel's «add FX pair» dialog on the
     * pressed pair (TC-23), the rest navigate.
     */
    let correlationSection = $state<ReturnType<typeof AssetSetCorrelationSection>>();
    let levelsSection = $state<ReturnType<typeof AssetSetComparisonLevels>>();
    let replaySection = $state<ReturnType<typeof AssetSetReplaySection>>();
    let qualitySources = $derived([correlationSection?.qualitySource(), levelsSection?.qualitySource(), replaySection?.qualitySource()].filter((source) => source !== undefined));
    let notice = $derived(
        partialNotice(
            qualitySources.flatMap((source) => source.results),
            $t,
            Object.fromEntries(qualitySources.flatMap((source) => Object.entries(source.labels))),
        ),
    );
    let qualityIssues = $derived(mergeQualityIssues(qualitySources.flatMap((source) => source.issues)));

    /** The «add FX pair» dialog an `add_fx_pair` chip opens, and the sides it opens on. */
    let addPairOpen = $state(false);
    let addPairInitial = $state({base: '', quote: ''});
    let alive = true;
    onDestroy(() => (alive = false));

    function handleQualityAction(action: string, target: string | null): void {
        const next = labQualityAction(action, target);
        if (next?.kind === 'sync') openSync();
        else if (next?.kind === 'navigate') void goto(next.href);
        else if (next?.kind === 'add_pair') {
            addPairInitial = addPairSides(next.pair);
            addPairOpen = true;
        }
    }

    /**
     * Once the pair is saved, and again once its rates are synced, every section asks its base
     * again (`reload`). Not once the panel is gone: the dialog's rate sync can outlive it.
     */
    function refreshAfterPair(): void {
        if (alive) reload();
    }

    function runBulkAction(action: BulkAction): void {
        selectionTouched = true;
        selectedAssetIds = applyBulkAction(action, selectedAssetIds, candidates).sort((left, right) => left - right);
    }

    function addAssets(assetIds: readonly number[]): void {
        selectionTouched = true;
        const current = new Set(selectedAssetIds);
        const added = assetIds.filter((id) => !current.has(id)).slice(0, room);
        if (added.length === 0) return;
        selectedAssetIds = [...selectedAssetIds, ...added].sort((left, right) => left - right);
    }

    function removeAsset(assetId: number): void {
        selectionTouched = true;
        selectedAssetIds = selectedAssetIds.filter((id) => id !== assetId);
    }

    function choosePreset(brokerId: number | null): void {
        presetOpen = false;
        void runHoldingsPreset(brokerId);
    }

    /**
     * "My assets" left this row: it read `tx_count_own`, any transaction ever made
     * in the user's brokers, so it also brought back positions sold years ago. Its
     * place is the holdings command beside these three, which reads what is held.
     */
    const BULK_ACTIONS: {action: BulkAction; icon: typeof CheckCheck; key: string}[] = [
        {action: 'all', icon: CheckCheck, key: 'selectAll'},
        {action: 'none', icon: Square, key: 'selectNone'},
        {action: 'invert', icon: FlipHorizontal, key: 'invert'},
    ];
</script>

{#snippet chip(asset: AssetOption, verdict: EligibilityView | undefined)}
    <!-- The shared `AssetChip` (owned here, mounted by the Dashboard's banner too). The help
         cursor goes with the tooltip the caller wraps around a chip that has a verdict. -->
    <AssetChip
        {asset}
        variant={verdict?.level === 'ineligible' ? 'excluded' : verdict?.level === 'warning' ? 'warning' : 'default'}
        help={verdict !== undefined && verdict.level !== 'eligible'}
        testId="risk-selected-asset-{asset.id}"
        data-level={verdict?.level ?? 'unknown'}
        data-reasons={verdict?.codes.join(' ') ?? ''}
    >
        {#snippet trailing()}
            <Button
                label={$t('common.remove')}
                icon={X}
                display="icon"
                variant="ghost"
                tint="current"
                size="xs"
                dense
                pill
                onclick={(event) => {
                    // Removing is not asking why: the click must not also pin the chip's tooltip.
                    event.stopPropagation();
                    removeAsset(asset.id);
                }}
                data-testid="risk-remove-asset-{asset.id}"
            />
        {/snippet}
    </AssetChip>
{/snippet}

<div class="space-y-4 text-lf-primary" data-testid="asset-global-risk-panel">
    {#if brokerList.failed}
        <!-- No figure here depends on the list, only the «by broker» choice: something is missing, nothing is in doubt. -->
        <BrokerListNotice tone="warning" onretry={brokerList.read} />
    {/if}
    <section class="rounded-xl border border-lf-subtle bg-lf-card p-4" data-testid="risk-asset-set-controls" data-selection-source={selectionSource}>
        {#if fitOffer}
            <!-- The developer's choice: a strip at the top of the card that says the chosen period
                 leaves some selected assets without prices, with the button that fixes it. The
                 period itself belongs to the page's toolbar, so the button asks the page. -->
            <div class="mb-3 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg border border-lf-warning-line bg-lf-warning-soft px-3 py-2 text-xs text-lf-warning-on-soft" data-testid="risk-fit-period-banner" data-recoverable={fitOffer.recoverable.length}>
                <AlertTriangle size={14} class="shrink-0" />
                <span class="min-w-0 flex-1">{$t('risk.assetSet.fitPeriod.banner', {values: {count: fitOffer.recoverable.length}})}</span>
                <!-- 85 BTN: the hint is the button's help (rest, long press, focus); no Tooltip around it. -->
                <Button
                    label={$t('risk.assetSet.fitPeriod.button', {values: {start: fitDay(fitOffer.range.start), end: fitDay(fitOffer.range.end)}})}
                    help={$t('risk.assetSet.fitPeriod.hint', {values: {names: fitNames}})}
                    variant="chip"
                    tone="warning"
                    size="sm"
                    compact
                    onclick={() => {
                        if (fitOffer) onfitperiod?.(fitOffer.range);
                    }}
                    data-testid="risk-fit-period-button"
                    data-start={fitOffer.range.start}
                    data-end={fitOffer.range.end}
                />
            </div>
        {/if}
        <!-- Row 1 — what goes on the table: three quick actions and the holdings command, then
             how many assets are in the analysis. The type and currency filters live in the "+":
             beside these buttons they also narrowed them, so "select all" meant "select what the
             filter you forgot about lets through". -->
        <div class="flex flex-wrap items-center gap-2">
            <div class="flex flex-wrap items-center gap-2" data-testid="risk-asset-set-bulk-actions">
                {#each BULK_ACTIONS as { action, icon: Icon, key } (action)}
                    <Button label={$t(`risk.assetSet.bulk.${key}`)} icon={Icon} size="sm" compact onclick={() => runBulkAction(action)} disabled={assets.length === 0 || (action === 'all' && atCapacity) || (action === 'none' && selectedAssetIds.length === 0)} data-testid="risk-bulk-{action}" />
                {/each}

                <SelectPopover bind:open={presetOpen} testId="risk-broker-filter-dropdown" panelClass="w-64">
                    {#snippet trigger({open, toggle})}
                        <!-- The spinner keeps its own test id (`leading`): the specs wait on it. -->
                        <Button label={$t('risk.assetSet.bulk.mine')} size="sm" compact expanded={open} onclick={toggle} disabled={brokerAssetsLoading} data-testid="risk-broker-filter-button">
                            {#snippet leading()}
                                {#if brokerAssetsLoading}
                                    <RefreshCw size={14} class="animate-spin text-lf-link" data-testid="risk-broker-filter-loading" />
                                {:else}
                                    <Briefcase size={14} />
                                {/if}
                            {/snippet}
                        </Button>
                    {/snippet}
                    {#snippet children()}
                        <p class="border-b border-lf-subtle px-3 py-2 text-[11px] leading-snug text-lf-muted">{$t('risk.assetSet.preset.hint')}</p>
                        <div class="p-1">
                            <Button label={$t('risk.assetSet.preset.allMine')} variant="ghost-strong" size="sm" spread class="w-full" onclick={() => choosePreset(null)} data-testid="risk-broker-option-mine">
                                {#snippet leading()}
                                    <span class="flex h-6 w-6 shrink-0 items-center justify-center"><Wallet size={15} class="text-lf-link" /></span>
                                {/snippet}
                            </Button>
                        </div>
                        {#if brokers.length > 0}
                            <p class="border-t border-lf-subtle px-3 pb-1 pt-2 text-[10px] font-semibold uppercase tracking-wide text-lf-muted">{$t('risk.assetSet.preset.byBroker')}</p>
                            <div class="max-h-60 overflow-y-auto p-1 pt-0">
                                {#each brokers as broker (broker.id)}
                                    <Button label={broker.name} variant="ghost-strong" size="sm" spread truncate class="w-full" onclick={() => choosePreset(broker.id)} data-testid="risk-broker-option-{broker.id}">
                                        {#snippet leading()}
                                            <BrokerIcon brokerId={broker.id} iconUrl={broker.icon_url ?? null} portalIconUrl={broker.portal_icon_url ?? null} pluginCode={broker.default_import_plugin ?? null} altText={broker.name} size="sm" />
                                        {/snippet}
                                    </Button>
                                {/each}
                            </div>
                        {/if}
                    {/snippet}
                </SelectPopover>
            </div>

            <Tooltip text={$t('risk.assetSet.selectedCountHint')} position="bottom" maxWidth="360px" wrapperClass="ml-auto">
                <span class="cursor-help text-xs text-lf-muted underline decoration-dotted underline-offset-2" data-testid="risk-selected-count" data-selected={analysedIds.length} data-total={candidates.length} data-parked={parkedCount}>
                    {$t('risk.assetSet.selectedCount', {values: {selected: analysedIds.length, total: candidates.length}})}
                </span>
            </Tooltip>
            <DocsLink path="user/assets/correlation/" label={$t('risk.docsHelp.assetSet')} icon="book" size={16} testId="risk-asset-set-docs" />
        </div>

        {#if brokerLoadFailed}
            <p class="mt-2 text-xs text-lf-danger" data-testid="risk-broker-filter-error">{$t('risk.states.loadFailed')}</p>
        {:else if brokerLoadEmpty}
            <p class="mt-2 text-xs text-lf-warning" data-testid="risk-broker-filter-empty">{$t('risk.assetSet.preset.noneHeld')}</p>
        {/if}
        {#if eligibilityFailed}
            <p class="mt-2 text-xs text-lf-warning" data-testid="risk-eligibility-failed">{$t('risk.assetSet.eligibilityFailed')}</p>
        {/if}

        <!-- Row 2 — what is on the table, and the "+" that adds to it. An asset the engine rules
             out for the period stays here, greyed, with the reason: it is left out of the
             analysis, not out of the selection. -->
        <div class="mt-3 flex flex-wrap items-center gap-2" data-testid="risk-selected-assets">
            {#each selectedAssets as asset (asset.id)}
                {@const verdict = eligibilityView.get(asset.id)}
                {#if verdict && verdict.level !== 'eligible'}
                    <!-- The engine's reason on the whole chip, on hover or on a click anywhere on it
                         (the developer: a small triangle was too small a target). -->
                    <Tooltip text={verdict.texts.join(' · ')} position="top" maxWidth="320px" interactiveChild>
                        {@render chip(asset, verdict)}
                    </Tooltip>
                {:else}
                    {@render chip(asset, verdict)}
                {/if}
            {/each}
            <LabAssetPicker {assets} selected={selectedAssetIds} {room} eligibility={eligibilityView} onadd={addAssets} />
        </div>
        {#if parkedCount > 0}
            <p class="mt-2 text-xs text-lf-muted" data-testid="risk-parked-note">{$t('risk.assetSet.parkedNote', {values: {count: parkedCount}})}</p>
        {/if}
        {#if atCapacity}
            <p class="mt-2 text-xs text-lf-warning">{$t('risk.assetSet.maxAssets')}</p>
        {/if}
    </section>

    <!-- The benchmark picker, drawn by the levels at the top of L3°'s frame, above its table, as
         on the Dashboard (the developer's review, 06/10). Only «What did each of these pay?»
         uses the benchmark, for beta, correlation and its dot. The help stays beside it. -->
    {#snippet benchmarkPicker()}
        <div class="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2" data-testid="risk-asset-set-benchmark-row">
            <!-- TL-E: on a phone the label and its help on the left, the picker at the row's right edge, as on the Dashboard. -->
            <div class="flex w-full min-w-0 items-center justify-between gap-2 sm:w-auto sm:justify-start">
                <!-- R1 (85 BTN-9): the words explain themselves; the help's test id moves to them. -->
                <ExplainLabel class="shrink-0 text-xs text-lf-muted" text={$t('risk.levels.l3.benchmark')} help={$t('risk.assetSet.benchmark.help')} tipPosition="bottom" testId="risk-asset-set-benchmark-help" />
                <div class="min-w-0 w-64 max-w-full">
                    <BenchmarkSelect bind:value={benchmarkValue} bind:state={benchmarkState} verdicts={eligibilityView} boxClass="w-full" testid="risk-asset-set-benchmark" />
                </div>
            </div>
            <!-- The rate sits beside the reference it is read with (81 U25), as in L3 of Dashboard and Broker. -->
            <RiskFreeRateField class="" />
        </div>
    {/snippet}

    {#if analysedIds.length > 0 && eligibilityKnown}
        <!-- The period and the currency the sections below are measured on (RN-11): the line the levels' header uses. -->
        <RiskPeriodLine {dateStart} {dateEnd} currency={targetCurrency} />
        <DataQualityBanner issues={qualityIssues} mode="grouped" onaction={(action, target) => handleQualityAction(action, target)} />
        <RiskPartialNotice partial={notice.partial} reasons={notice.reasons} />
        <AssetSetCorrelationSection bind:this={correlationSection} assetIds={analysedIds} assetLabels={selectionLabels} assetTypes={selectionTypes} {dateStart} {dateEnd} {targetCurrency} refreshVersion={syncGeneration} />
        <AssetSetComparisonLevels
            bind:this={levelsSection}
            assetIds={analysedIds}
            assetLabels={selectionLabels}
            assetIcons={selectionIcons}
            {dateStart}
            {dateEnd}
            {targetCurrency}
            {benchmarkId}
            benchmarkPending={labL3Waits(benchmarkState, eligibilitySettled)}
            {benchmarkPicker}
            refreshVersion={syncGeneration}
        />
        <AssetSetReplaySection bind:this={replaySection} assetIds={analysedIds} assetLabels={selectionLabels} {dateStart} {dateEnd} {targetCurrency} refreshVersion={syncGeneration} />
    {:else if seeding}
        <div class="rounded-xl border border-lf-subtle bg-lf-card p-8 text-center" data-testid="risk-asset-set-seeding">
            <RefreshCw size={20} class="mx-auto animate-spin text-lf-link" />
        </div>
    {:else if analysedIds.length > 0}
        <div class="rounded-xl border border-lf-subtle bg-lf-card p-8 text-center" data-testid="risk-asset-set-eligibility-pending">
            <RefreshCw size={20} class="mx-auto animate-spin text-lf-link" />
        </div>
    {:else}
        <div class="rounded-xl border border-lf-subtle bg-lf-card p-8 text-center text-sm text-lf-muted" data-testid="risk-asset-set-empty">
            {$t('risk.states.noAssets')}
        </div>
    {/if}
</div>

<PageSyncModal bind:open={syncOpen} {dateStart} {dateEnd} assets={syncTargets.assets} fxPairs={syncTargets.fxPairs} onsynced={handleSynced} onclose={() => (syncOpen = false)} />

{#if addPairOpen}
    <FxPairAddModal bind:open={addPairOpen} initialBase={addPairInitial.base} initialQuote={addPairInitial.quote} oncreated={refreshAfterPair} onsynced={refreshAfterPair} />
{/if}
