<script lang="ts">
    import {onDestroy, onMount, tick} from 'svelte';
    import {browser} from '$app/environment';
    import {goto, replaceState} from '$app/navigation';
    import {page} from '$app/stores';
    import {_} from '$lib/i18n';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {Plus, Upload, Pencil, Copy, Trash2, RefreshCw, Link2, Unlink} from 'lucide-svelte';
    import PageBackButton from '$lib/components/layout/PageBackButton.svelte';

    import {zodiosApi} from '$lib/api';
    import {commitTransactions} from '$lib/features/transactions/txCommitApi';
    import {commitRefusalMessage} from '$lib/features/transactions/commitRefusal';
    import type {ResolverContext} from '$lib/features/transactions/resolveValidationMessage';
    import {ensureAssetsLoaded, getAllAssets} from '$lib/stores/reference/assetStore';
    import {ensureBrokersLoaded, getAccessibleBrokers, brokerStoreVersion} from '$lib/stores/reference/brokerStore';
    import {ensurePluginIconsLoaded, getBrokerIconHtmlById} from '$lib/utils/broker/brokerHelpers';
    import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {currentLanguage} from '$lib/stores/app/language';
    import {guideAnchor, guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
    import {findPromoteMatch, ensureTypesLoaded, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import type {BrokerLike} from '$lib/utils/broker/brokerColors';
    import type {FilterValue} from '$lib/components/table/types';
    import PromoteMergeModal from '$lib/features/transactions/bulk/PromoteMergeModal.svelte';
    import TransactionActionModal from '$lib/features/transactions/TransactionActionModal.svelte';
    import TxChargesActionModal from '$lib/features/transactions/TxChargesActionModal.svelte';
    import {txRowRef} from '$lib/features/transactions/chargeLinkRules';
    import {createChargesLinkFlow} from '$lib/features/transactions/chargesLinkFlow.svelte';
    import {createChargesUnlinkFlow} from '$lib/features/transactions/chargesUnlinkFlow.svelte';
    import {createChargesDeleteFlow} from '$lib/features/transactions/chargesDeleteFlow.svelte';
    import EventReconciliationModal from '$lib/features/transactions/EventReconciliationModal.svelte';
    import TransactionBulkModal from '$lib/features/transactions/bulk/TransactionBulkModal.svelte';
    import TransactionFormModal from '$lib/features/transactions/form/TransactionFormModal.svelte';
    import TransactionsTable from '$lib/features/transactions/TransactionsTable.svelte';
    import {resolveFormItemsForView, type FormModalItems} from '$lib/features/transactions/resolveFormItems';
    import {ageTransactionsList, heldTransactionsList, readTransactionsList, type TransactionsList} from '$lib/features/transactions/transactionsListCache';
    import {withRequestId} from '$lib/api/requestIdMessage';
    import type {BulkAction} from '$lib/components/table/types';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import {canEditBroker, canEditPaired} from '$lib/stores/reference/brokerStore';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import {getBrokerRole} from '$lib/stores/reference/brokerStore';
    import {txStoreSetAll, txStoreGet, txStoreCanEdit, txStoreAddExtras, txStoreInvalidate} from '$lib/features/transactions/txStore.svelte';
    import {guardEditableRows} from '$lib/features/transactions/bulk/selectionGuards';
    import {promoteNotesDiverge} from '$lib/features/transactions/bulk/promoteHelpers';
    import {invalidate as invalidatePortfolioCache} from '$lib/stores/portfolio/portfolioStore.svelte';
    import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
    import {applyTransactionColumnFilters, buildTransactionsFiltersUrl, parseTransactionFilters, toTransactionColumnFilters, type TransactionFilterMap} from '$lib/features/transactions/filterState';
    import type {TXReadItem, AssetEvent} from '$lib/features/transactions/types';

    // =========================================================================
    // Types (local, derived from generated.ts shapes)
    // =========================================================================

    // =========================================================================
    // State
    // =========================================================================

    /** The onboarding guide's two header steps (85 BTN-4): anchored on the Buttons themselves. */
    let importButtonEl = $state<HTMLElement | undefined>(undefined);
    let addButtonEl = $state<HTMLElement | undefined>(undefined);
    $effect(() => {
        if (importButtonEl) return guideAnchors.register('transactions.page.import', importButtonEl);
    });
    $effect(() => {
        if (addButtonEl) return guideAnchors.register('transactions.page.add', addButtonEl);
    });

    let mainRows = $state<TXReadItem[]>([]);
    let partnerRows = $state<TXReadItem[]>([]);
    /** Becomes true after ensurePluginIconsLoaded() resolves — used as a reactive
     *  dependency in the brokers $derived so that icon-only brokers (step 3 of
     *  the fallback chain) appear correctly without a manual reload. */
    let pluginIconsReady = $state(false);
    /** Brokers are sourced from the global `brokerStore` cache; this derived
     *  re-evaluates whenever the store version bumps (load/merge/invalidate),
     *  so icon/name edits propagate without a manual reload. */
    let brokers = $derived.by<BrokerLike[]>(() => {
        void $brokerStoreVersion;
        void pluginIconsReady; // Re-run after plugin icon cache is populated
        return getAccessibleBrokers() as BrokerLike[];
    });
    let eventTooltipMap = $state<Map<number, AssetEvent>>(new Map());

    let loading = $state(true);
    let error = $state<string | null>(null);

    let filters = $state<TransactionFilterMap>({});
    let urlInitialized = $state(false);

    // =========================================================================
    // URL ↔ filters
    // =========================================================================

    function syncUrl() {
        if (!browser || !urlInitialized) return;
        if ($page.url.searchParams.has('highlight')) return;
        const next = buildTransactionsFiltersUrl(filters);
        if (next !== `${$page.url.pathname}${$page.url.search}`) {
            goto(next, {replaceState: true, noScroll: true, keepFocus: true});
        }
    }

    /**
     * Build the `initialFilters` map (keyed by column `urlKey`) for the
     * DataTable header filter UI from the current `filters` state. This is
     * computed once at mount; subsequent UI changes flow back through
     * `handleColumnFiltersChange` instead.
     */
    /**
     * Receive header column filter changes (keyed by `urlKey`) from the
     * DataTable and reduce them into the page-level `filters` state.
     * URL sync happens automatically via the existing `$effect` below.
     *
     * NOTE: `DataTable` emits this on every internal reactivity tick (e.g. when
     * the `columns` prop reference changes due to upstream `$derived`), even
     * if the underlying filter set didn't change. We therefore deep-compare
     * the incoming record against the current `filters` and bail out on
     * no-op emits to avoid an infinite reload loop.
     */
    function handleColumnFiltersChange(record: Record<string, FilterValue>) {
        // Skip filter resets during initialization — DataTable emits an empty
        // record on first render before `initialFilters` is applied.
        if (!urlInitialized) return;
        const next = applyTransactionColumnFilters(filters, record);
        if (!next) return;
        filters = next;
        // No reload(): filtering is now 100% client-side (W28). Use the
        // explicit Refresh button to re-fetch from the backend.
    }

    // =========================================================================
    // Data loading
    // =========================================================================

    async function loadBrokers(): Promise<void> {
        // Sourced from the shared brokerStore cache. `ensureBrokersLoaded` is
        // a no-op after the first successful load (until invalidated); the
        // local `brokers` is a $derived snapshot reactive on $brokerStoreVersion.
        await ensureBrokersLoaded();
        // Pre-load plugin icon cache so getBrokerIconUrl can resolve
        // brokers that only have default_import_plugin (no icon_url/portal_url).
        await ensurePluginIconsLoaded();
        pluginIconsReady = true;
    }

    /** «Relink events» (N68): the transactions without their asset event, with the event of the same day to link. */
    let reconcileOpen = $state(false);

    /** The rows on screen are known old (PERF-5): the session's list, whose refresh has not been applied. Seen, not
     *  acted on: the commit has no precondition on the row, so an edit opened on an old one would write it back. */
    let listStale = $state(false);
    /** A request that will replace them is on the way. */
    let refreshing = $state(false);
    /** Only the latest request lands: an older one answering late changes nothing. */
    let listRequest = 0;
    let pageAlive = true;

    /** `old`: the list is only looked at. `txStore`, which the editors read their rows from (the Bulk's «Search and add»,
     *  its «Open», the import's comparison), then holds none of it: they ask the server by id instead. */
    function showList(list: TransactionsList, old = false): void {
        mainRows = list.main;
        partnerRows = list.partners;
        eventTooltipMap = list.eventTooltipMap;
        // Populate txStore (single source of truth for modals).
        if (old) txStoreInvalidate();
        else txStoreSetAll(list.main, list.partners);
    }

    /** `soft`: after a save, the rows stay on screen; `background`: they were drawn from the session's list, and a
     *  failure keeps them and says so. */
    async function reload(opts?: {soft?: boolean; background?: boolean}): Promise<void> {
        const sessionGeneration = getClientSessionGeneration();
        const request = ++listRequest;
        if (!opts?.soft && !opts?.background) loading = true;
        refreshing = listStale;
        error = null;
        // Any soft reload means a transaction mutation succeeded — bust the portfolio cache.
        if (opts?.soft) invalidatePortfolioCache();
        try {
            const [list] = await Promise.all([readTransactionsList(), ensureAssetsLoaded()]);
            // A page already left draws nothing: the table on screen now owns `txStore`. The session's list has the answer.
            if (request !== listRequest || !pageAlive || !isClientSessionCurrent(sessionGeneration)) return;
            showList(list);
            listStale = false;
        } catch (e) {
            if (request !== listRequest) return;
            if (!opts?.background) error = e instanceof Error ? e.message : String(e);
            else if (pageAlive && isClientSessionCurrent(sessionGeneration)) sayListNotRefreshed(e);
        } finally {
            if (request === listRequest) {
                loading = false;
                refreshing = false;
            }
        }
    }

    function sayListNotRefreshed(failure: unknown): void {
        notify({name: 'tx.list.reload-failed', detail: {}, toast: {variant: 'error', message: withRequestId($_, $_('transactions.reloadFailed'), failure)}});
    }

    /** The list at mount (PERF-5, rule E1): what the session holds is drawn at once, and the server is asked only when
     *  that may have changed. */
    async function openList(): Promise<void> {
        if (!heldTransactionsList()) return reload();
        try {
            await ensureAssetsLoaded();
        } catch {
            return reload();
        }
        if (!pageAlive) return;
        const held = heldTransactionsList();
        if (!held) return reload();
        listStale = !held.current;
        showList(held.list, listStale);
        loading = false;
        if (listStale) await reload({background: true});
    }

    // =========================================================================
    // Lifecycle
    // =========================================================================

    onMount(async () => {
        if (browser) {
            filters = parseTransactionFilters($page.url.searchParams);
        }
        // Hydrate currency cache so cell builders that call
        // `formatCurrencyAmountPlain/Html` (event tooltip, cash cell, link
        // tooltip) render with the proper "$ 🇺🇸 USD" format instead of the
        // bare-code fallback. `$currencyStoreVersion` is referenced inside
        // the cell builders so they re-render once data arrives.
        // The first load holds the page's Refresh button (Y11): the reference lists, then the transactions.
        await pageBusy.track('tx-first-load', async () => {
            await Promise.all([ensureTypesLoaded(), loadBrokers(), ensureCurrenciesLoaded($currentLanguage)]);
            await openList();
        });
        urlInitialized = true;
        onboardingGuide.maybeStartContextual('transactions_page_guide');
    });

    $effect(() => {
        // Touch tracked fields so Svelte runs this effect on any filter change.
        void filters.broker_id;
        void filters.broker_ids;
        void filters.asset_id;
        void filters.asset_ids;
        void filters.without_asset;
        void filters.types;
        void filters.date_start;
        void filters.date_end;
        void filters.tags;
        void filters.currency;
        void filters.cash;
        void filters.id_min;
        void filters.id_max;
        void filters.qty_min;
        void filters.qty_max;
        void filters.page;
        void filters.page_size;
        syncUrl();
    });

    function openBulk(intent: import('$lib/features/transactions/bulk/TransactionBulkModal.svelte').WorkspaceIntent) {
        if (onboardingGuide.active?.flow === 'transactions_page_guide') {
            onboardingGuide.dismissHost();
        }
        onboardingGuide.queueContextual('transaction_bulk_guide', 'transaction.bulk.workspace');
        bulkIntent = intent;
        bulkOpen = true;
    }

    function onAddTransaction() {
        openBulk({action: 'create'});
    }
    function onImportFromBroker() {
        openBulk({action: 'import'});
    }

    // =========================================================================
    // Table interactions (Steps 5–10)
    // =========================================================================

    let selectedRows = $state<TXReadItem[]>([]);

    // Form modal (single tx: create / edit / duplicate / view).
    let formOpen = $state(false);
    let formMode = $state<'create' | 'edit' | 'view'>('create');
    let formItems = $state<FormModalItems | null>(null);
    /** Project 66 (F3): the transaction the user came from with «Open», highlighted in the form. */
    let formHighlightId = $state<number | null>(null);
    let highlightDrivenViewTxId = $state<number | null>(null);
    let lastHighlightParam = $state<string | null>(null);
    let highlightConsumeSeq = 0;

    // Bulk modal (unified batch editor on DataTable).
    let bulkOpen = $state(false);
    /** Declarative intent for BulkModal — replaces bulkInitial/autoOpenForm/initialStatus. */
    let bulkIntent = $state<import('$lib/features/transactions/bulk/TransactionBulkModal.svelte').WorkspaceIntent | undefined>(undefined);

    // B1-17: Selection-based promote (replaces PromotePairWizardModal).
    let promoteConfirmOpen = $state(false);
    let promoteTarget = $state<{targetType: string; targetLabel: string; idA: number; idB: number} | null>(null);
    let promoting = $state(false);
    let promoteMergeOpen = $state(false);
    let promoteMergeData = $state<{txA: any; txB: any; targetTypeLabel: string} | null>(null);

    // Split state
    let splitConfirmOpen = $state(false);
    let splitConfirmTx = $state<TXReadItem | null>(null);
    let splitConfirmPartner = $state<TXReadItem | null>(null);
    let splitting = $state(false);

    function handleSelectionChange(rows: TXReadItem[]) {
        selectedRows = rows;
    }

    /**
     * Empty both selections: the table's own (the checkboxes) and the page's (the toolbar). The table
     * reports `onSelectionChange([])`, so `selectedRows` follows; it is also reset here in case the table
     * is not mounted. Called after every executed operation, never on a cancelled one.
     */
    function clearSelection() {
        transactionsTableComponent?.getTableRef()?.clearSelection();
        selectedRows = [];
    }

    /** The rows of the selection the user can edit; `null` (with the reason shown) when there are none. The rule is shared with the broker page (`selectionGuards.ts`). */
    function guardViewerOnly(rows: TXReadItem[]): TXReadItem[] | null {
        return guardEditableRows(rows, txStoreCanEdit, toasts, $_);
    }

    /** Edit the rows the panel hands (the ones the user can edit, 77 SEL-B); the guard stays as a net. */
    function onEditBulk(rows: TXReadItem[] = selectedRows) {
        if (rows.length === 0) return;
        const editable = guardViewerOnly(rows);
        if (!editable) return;
        openBulk({action: 'edit', txIds: editable.map((r) => r.id)});
    }
    function onCloneBulk(rows: TXReadItem[] = selectedRows) {
        if (rows.length === 0) return;
        openBulk({action: 'clone', txIds: rows.map((r) => r.id)});
    }
    function handleFormCommitted() {
        formOpen = false;
        void pageBusy.track('tx-reload', () => reload({soft: true}));
    }
    function handleBulkCommitted(resp: unknown) {
        bulkOpen = false;
        // Whatever the workspace saved — edits, clones, deletions, new or imported rows — the rows the
        // selection pointed at may have changed or gone.
        clearSelection();
        // F11: improved toast with localized summary — bulleted list with emoji
        const r = resp as {results?: Array<{operation: string; status: string}>};
        if (r?.results) {
            const created = r.results.filter((x) => x.operation === 'create' && x.status === 'success').length;
            const updated = r.results.filter((x) => x.operation === 'update' && x.status === 'success').length;
            const deleted = r.results.filter((x) => x.operation === 'delete' && x.status === 'success').length;
            const split = r.results.filter((x) => x.operation === 'split' && x.status === 'success').length;
            const promoted = r.results.filter((x) => x.operation === 'promote' && x.status === 'success').length;
            const total = created + updated + deleted + split + promoted;
            if (total > 0) {
                const mainMsg = $_('transactions.toast.commitSummary', {values: {n: total}}) || `Saved ${total} transactions`;
                const lines: string[] = [];
                if (created) lines.push(`➕ ${created} ${$_('transactions.toast.created') || 'created'}`);
                if (updated) lines.push(`✏️ ${updated} ${$_('transactions.toast.updated') || 'updated'}`);
                if (deleted) lines.push(`🗑️ ${deleted} ${$_('transactions.toast.deleted') || 'deleted'}`);
                if (split) lines.push(`✂️ ${$_('transactions.toast.splitCount', {values: {n: split}}) || `${split} split`}`);
                if (promoted) lines.push(`🔗 ${$_('transactions.toast.promoteCount', {values: {n: promoted}}) || `${promoted} promoted`}`);
                const body = lines.length > 0 ? `\n${lines.map((l) => `• ${l}`).join('\n')}` : '';
                toasts.success(`✅ ${mainMsg}${body}`);
            }
        }
        void pageBusy.track('tx-reload', () => reload({soft: true}));
    }

    // =========================================================================
    // Bulk delete → reuse BulkModal with initialStatus: 'delete' (B23 Step 1-2)
    // =========================================================================

    async function onBulkDelete(rows: TXReadItem[] = selectedRows) {
        if (rows.length === 0) return;
        const editableRows = guardViewerOnly(rows);
        if (!editableRows) return;
        await startDelete(editableRows);
    }

    // =========================================================================
    // 66 F6 — a parent with charges: the V1 panel («Keep the charges» / «Delete all») before the Bulk
    // =========================================================================

    /**
     * Delete `rows` through the Bulk, as today; when a parent among them has charges left out of the selection, the V1
     * panel asks first (`chargesDeleteFlow.svelte.ts`, shared with the broker's Transactions tab).
     */
    const chargesDelete = createChargesDeleteFlow({
        openBulk: (intent) => openBulk(intent),
        onReadFailed: () => toasts.error($_('transactions.chargesDelete.loadFailed') || 'Could not read the charges of this transaction'),
    });

    function startDelete(rows: TXReadItem[]): Promise<void> {
        return chargesDelete.start(rows);
    }

    // =========================================================================
    // Promote pair wizard (Step 9 — Round 4 rewrite)
    // =========================================================================

    /**
     * True when the current selection is a compatible DEPOSIT+WITHDRAWAL pair
     * with no existing link. Used to seed the wizard slots with the selected
     * rows; otherwise the wizard opens empty and the user picks from
     * "Saved transactions" / "Create new".
     */
    // B1-17: Selection-based promote — uses server-driven promote_from metadata.
    let promoteMatch = $derived.by(() => {
        void $typesVersion; // re-evaluate when type cache is populated
        if (selectedRows.length !== 2) return null;
        const [a, b] = selectedRows;
        // Both must be unpaired DB rows
        if (a.related_transaction_id != null || b.related_transaction_id != null) return null;
        // Access guard: both brokers must be EDITOR+
        if (!canEditBroker(a.broker_id) || !canEditBroker(b.broker_id)) return null;
        return findPromoteMatch(a.type, b.type, $_, {
            brokerA: a.broker_id,
            brokerB: b.broker_id,
            currencyA: a.cash?.code,
            currencyB: b.cash?.code,
            assetA: a.asset_id,
            assetB: b.asset_id,
            qtyA: Number(a.quantity ?? 0),
            qtyB: Number(b.quantity ?? 0),
            eventA: a.asset_event_id ?? null,
            eventB: b.asset_event_id ?? null,
        });
    });

    /** 66 C22: a pair the linked charges of a row forbid (rule 6) is offered off, with the reason; the backend stays the
     *  defence (`chargesBlockParentType`). The one place the off state is born: to drop it, return null here. */
    let promoteChargesHolder = $derived(promoteMatch ? (selectedRows.find((row) => (row.charges_count ?? 0) > 0) ?? null) : null);
    let promoteHint = $derived(promoteChargesHolder ? $_('transactions.promote.chargesBlock', {values: {type: $_(`transactions.types.${promoteChargesHolder.type}`) || promoteChargesHolder.type, ref: txRowRef(promoteChargesHolder.id, null, $_)}}) : '');

    function onPromotePair() {
        if (selectedRows.length !== 2 || !promoteMatch || promoteChargesHolder) return;
        const a = selectedRows[0];
        const b = selectedRows[1];
        promoteTarget = {
            targetType: promoteMatch.targetType,
            targetLabel: promoteMatch.targetLabel,
            idA: a.id,
            idB: b.id,
        };
        // Check if fields diverge → MergeModal, else direct ConfirmModal
        const descA = a.description ?? '',
            descB = b.description ?? '';
        const tagsA = a.tags ?? [],
            tagsB = b.tags ?? [];
        const dateA = a.date,
            dateB = b.date;
        const cbA = a.cost_basis_override ?? '',
            cbB = b.cost_basis_override ?? '';
        const diverges = promoteNotesDiverge(a, b);
        if (diverges) {
            promoteMergeData = {
                txA: {label: `#${a.id}`, description: descA, tags: tagsA, date: dateA, cost_basis_override: cbA},
                txB: {label: `#${b.id}`, description: descB, tags: tagsB, date: dateB, cost_basis_override: cbB},
                targetTypeLabel: promoteMatch.targetLabel,
            };
            promoteMergeOpen = true;
        } else {
            promoteConfirmOpen = true;
        }
    }

    /** What a refusal's reasons name (brokers, assets), resolved as the bulk editor resolves them (W-B39). */
    function issueContext(): ResolverContext {
        return {
            brokers: brokers as unknown as Array<{id: number; name: string}>,
            assets: getAllAssets() as unknown as Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null}>,
            getBrokerIconHtml: (brokerId: number) =>
                getBrokerIconHtmlById(brokerId, brokers as any[], {
                    width: 16,
                    height: 16,
                    style: 'display:inline-block;vertical-align:middle;margin-right:2px;border-radius:2px',
                }),
        };
    }

    // =========================================================================
    // 66 F6 — «Link the charges» from the selection bar (Z): one parent + N charges, saved after the confirmation
    // =========================================================================

    const chargesLink = createChargesLinkFlow({
        selection: () => selectedRows,
        onLinked: async () => {
            clearSelection();
            await pageBusy.track('tx-reload', () => reload({soft: true}));
        },
        issueContext: () => issueContext(),
    });

    /** 66 TL-9 — «Unlink the charges» from the selection bar: the selected linked charges, saved after the confirmation. */
    const chargesUnlink = createChargesUnlinkFlow({
        onUnlinked: async () => {
            clearSelection();
            await pageBusy.track('tx-reload', () => reload({soft: true}));
        },
        issueContext: () => issueContext(),
    });

    /**
     * 77 SEL-B: the bulk actions of the table's selection panel, through the rule of `resolveSelectionAction`. Edit and
     * Delete take the rows the user can edit (their number says how many); Clone takes every row. «Link as pair» and
     * «Link the charges» are decided by the whole selection, as before: hidden when it is not theirs, and off with
     * their reason when the selection blocks them (66 C21: a row with charges; 66 F6). «Unlink the charges» takes the
     * linked charges among them, with their number (66 TL-9).
     */
    let selectionActions = $derived<BulkAction<TXReadItem>[]>([
        {id: 'edit', icon: Pencil, label: () => $_('common.edit') || 'Edit', primary: true, appliesTo: (row) => txStoreCanEdit(row.id), onClick: (rows) => onEditBulk(rows)},
        {id: 'clone', icon: Copy, label: () => $_('transactions.actions.clone') || 'Clone', onClick: (rows) => onCloneBulk(rows)},
        {
            id: 'promote',
            icon: Link2,
            label: () => `🔗 ${$_('transactions.actions.promotePair') || 'Link as pair'}`,
            pointless: () => !promoteMatch,
            // 66 C21: a selected row with charges keeps «Link as pair» off, with its reason (rule 8: a pair leg has no charges).
            blocked: () => (promoteChargesHolder ? {hint: () => promoteHint, reason: 'hasCharges'} : null),
            onClick: () => onPromotePair(),
        },
        chargesLink.action,
        chargesUnlink.action,
        {id: 'delete', icon: Trash2, label: () => $_('common.delete') || 'Delete', variant: 'danger', appliesTo: (row) => txStoreCanEdit(row.id), onClick: (rows) => onBulkDelete(rows)},
    ]);

    async function confirmPromote() {
        if (!promoteTarget) return;
        // Direct commit (no merge needed — fields identical)
        await onPromoteMergeConfirm({});
    }

    async function onPromoteMergeConfirm(resolved: Record<string, unknown>) {
        if (!promoteTarget) return;
        promoting = true;
        try {
            const payload: Record<string, unknown> = {
                promotes: [{id_a: promoteTarget.idA, id_b: promoteTarget.idB, ...(Object.keys(resolved).length > 0 ? {resolved_fields: resolved} : {})}],
            };
            const result = await commitTransactions(payload, {fallback: $_('transactions.promote.failed') || 'Promote failed'});
            if (result.committed) {
                promoteMergeOpen = false;
                promoteConfirmOpen = false;
                promoteTarget = null;
                promoteMergeData = null;
                clearSelection();
                await pageBusy.track('tx-reload', () => reload({soft: true}));
            } else {
                // W-B39: a refusal says why; the confirmation stays open.
                toasts.error(commitRefusalMessage(result, $_('transactions.promote.failed') || 'Promote failed', $_, issueContext()));
            }
        } finally {
            promoting = false;
        }
    }

    function handleSplitRow(row: TXReadItem) {
        splitConfirmTx = row;
        splitConfirmPartner = row.related_transaction_id ? ((txStoreGet(row.related_transaction_id) as TXReadItem | null) ?? null) : null;
        splitConfirmOpen = true;
    }

    async function confirmSplit() {
        if (!splitConfirmTx) return;
        if (!splitConfirmPartner) {
            toasts.error($_('transactions.split.noPartner') || 'Cannot split: partner not found');
            return;
        }
        splitting = true;
        try {
            const result = await commitTransactions({splits: [{id_a: splitConfirmTx.id, id_b: splitConfirmPartner.id}]}, {fallback: $_('transactions.split.failed') || 'Split failed'});
            if (result.committed) {
                toasts.success($_('transactions.split.success') || 'Pair unlinked successfully');
                splitConfirmOpen = false;
                splitConfirmTx = null;
                splitConfirmPartner = null;
                clearSelection();
                await pageBusy.track('tx-reload', () => reload({soft: true}));
            } else {
                // W-B39: a refusal says why; the confirmation stays open.
                toasts.error(commitRefusalMessage(result, $_('transactions.split.failed') || 'Split failed', $_, issueContext()));
            }
        } finally {
            splitting = false;
        }
    }

    let highlightClearTimer: ReturnType<typeof setTimeout> | null = null;
    /** The row marked by the last highlight: the mark stays on it until the next highlight or the end of the page (W-B76). */
    let markedRow: HTMLElement | null = null;

    function pulseElement(el: HTMLElement) {
        if (highlightClearTimer != null) clearTimeout(highlightClearTimer);
        if (markedRow && markedRow !== el) markedRow.removeAttribute('data-highlighted');
        el.classList.remove('tx-row-highlight');
        void el.offsetWidth; // force reflow → restart animation
        el.classList.add('tx-row-highlight');
        // The pulse is over in 1.4 s; this mark says which row was opened, to the user (a bar on the row) and to a test.
        el.setAttribute('data-highlighted', 'true');
        markedRow = el;
        el.scrollIntoView({behavior: 'smooth', block: 'center'});
        highlightClearTimer = setTimeout(() => {
            el.classList.remove('tx-row-highlight');
            highlightClearTimer = null;
        }, 1600);
    }

    onDestroy(() => {
        pageAlive = false;
        markedRow?.removeAttribute('data-highlighted');
        markedRow = null;
    });

    function parseHighlightId(raw: string | null): number | null {
        if (!raw) return null;
        const id = Number(raw);
        return Number.isInteger(id) && id > 0 ? id : null;
    }

    function cleanHighlightParam(expectedRaw?: string) {
        if (!browser) return;
        const currentRaw = $page.url.searchParams.get('highlight');
        if (!currentRaw || (expectedRaw != null && currentRaw !== expectedRaw)) return;
        const url = new URL($page.url);
        url.searchParams.delete('highlight');
        replaceState(`${url.pathname}${url.search}${url.hash}`, $page.state);
    }

    function findLoadedTransaction(txId: number): TXReadItem | null {
        // A list known old (its refresh has not landed) is not read from: the row is asked by id.
        if (listStale) return null;
        return mainRows.find((r) => r.id === txId) ?? partnerRows.find((r) => r.id === txId) ?? txStoreGet(txId) ?? null;
    }

    async function fetchTransactionById(txId: number): Promise<TXReadItem | null> {
        try {
            const res = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {ids: [txId]}} as never)) as TXReadItem[];
            return (res ?? []).find((r) => r.id === txId) ?? null;
        } catch (e) {
            console.warn('[transactions] failed to fetch highlighted transaction:', e);
            return null;
        }
    }

    function rowFromTestId(txId: number): HTMLElement | null {
        const marker =
            document.querySelector<HTMLElement>(`[data-testid="tx-id-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-type-icon-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-cash-cell-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-desc-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-tag-list-${txId}"]`);
        const row = marker?.closest('tr');
        return row instanceof HTMLElement ? row : null;
    }

    function findTransactionElement(txId: number): HTMLElement | null {
        return rowFromTestId(txId) ?? document.querySelector<HTMLElement>(`[data-row-id="tx-${txId}"]`) ?? document.querySelector<HTMLElement>(`[data-row-id="ghost-${txId}"]`);
    }

    async function waitForDomFrame(): Promise<void> {
        await tick();
        await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()));
    }

    async function waitForTransactionsTable(): Promise<void> {
        for (let i = 0; i < 60; i++) {
            if (!loading && transactionsTableComponent) {
                await waitForDomFrame();
                return;
            }
            await waitForDomFrame();
        }
    }

    async function mergeFetchedTransaction(row: TXReadItem, sessionGeneration: number): Promise<void> {
        if (!isClientSessionCurrent(sessionGeneration)) return;
        if (mainRows.some((r) => r.id === row.id) || partnerRows.some((r) => r.id === row.id)) return;
        mainRows = [row, ...mainRows];

        const justRead = [row];
        const partnerId = row.related_transaction_id;
        if (partnerId != null && !mainRows.some((r) => r.id === partnerId) && !partnerRows.some((r) => r.id === partnerId)) {
            const partner = await fetchTransactionById(partnerId);
            if (!isClientSessionCurrent(sessionGeneration)) return;
            if (partner) {
                partnerRows = [...partnerRows, partner];
                justRead.push(partner);
            }
        }

        // On a list known old the store takes only the rows just read.
        if (listStale) txStoreAddExtras(justRead);
        else txStoreSetAll(mainRows, partnerRows);
        await waitForDomFrame();
    }

    async function resolveHighlightedTransaction(txId: number): Promise<TXReadItem | null> {
        const sessionGeneration = getClientSessionGeneration();
        const loaded = findLoadedTransaction(txId);
        if (loaded) return loaded;
        const fetched = await fetchTransactionById(txId);
        if (!fetched || !isClientSessionCurrent(sessionGeneration)) return null;
        await mergeFetchedTransaction(fetched, sessionGeneration);
        return isClientSessionCurrent(sessionGeneration) ? fetched : null;
    }

    async function pulseTransactionRow(txId: number): Promise<boolean> {
        if (!browser) return false;
        await waitForDomFrame();
        let el = findTransactionElement(txId);
        if (!el) {
            await transactionsTableComponent?.navigateToPartner(txId);
            await waitForDomFrame();
            el = findTransactionElement(txId);
        }
        if (!el) {
            transactionsTableComponent?.getTableRef()?.navigateToRowId(`tx-${txId}`);
            await waitForDomFrame();
            el = findTransactionElement(txId);
        }
        if (!el) return false;
        pulseElement(el);
        return true;
    }

    async function consumeHighlightParam(raw: string): Promise<void> {
        const token = ++highlightConsumeSeq;
        const txId = parseHighlightId(raw);
        if (txId == null) {
            cleanHighlightParam(raw);
            return;
        }

        await waitForTransactionsTable();
        if (token !== highlightConsumeSeq) return;

        const row = await resolveHighlightedTransaction(txId);
        if (token !== highlightConsumeSeq) return;
        if (!row) {
            cleanHighlightParam(raw);
            return;
        }

        await pulseTransactionRow(txId);
        if (token !== highlightConsumeSeq) return;
        highlightDrivenViewTxId = txId;
        handleViewRow(row);
        cleanHighlightParam(raw);
    }

    $effect(() => {
        if (!browser || !urlInitialized) return;
        const raw = $page.url.searchParams.get('highlight');
        if (!raw) {
            lastHighlightParam = null;
            return;
        }
        if (raw === lastHighlightParam) return;
        lastHighlightParam = raw;
        void consumeHighlightParam(raw);
    });

    function findPartnerElement(partnerId: number): HTMLElement | null {
        return document.querySelector<HTMLElement>(`[data-row-id="tx-${partnerId}"]`) ?? document.querySelector<HTMLElement>(`[data-row-id="ghost-${partnerId}"]`);
    }

    async function handleLinkedPairClick(row: TXReadItem) {
        // A pair's partner, or (F5) the parent of a linked charge.
        const parentId = (row.parent_transaction_id ?? 0) > 0 ? row.parent_transaction_id! : null;
        const partnerId = row.related_transaction_id ?? parentId;
        if (partnerId == null) return;

        // Try current page first (fast path).
        let el = findPartnerElement(partnerId);
        if (el) {
            pulseElement(el);
            return;
        }

        // Partner on a different page — navigate there, then pulse.
        await transactionsTableComponent?.navigateToPartner(partnerId);

        el = findPartnerElement(partnerId);
        if (el) {
            pulseElement(el);
            return;
        }
        // F5: a parent the filters hide (a filter on the type) opens in the view window instead.
        if (parentId !== null) {
            const parent = mainRows.find((r) => r.id === parentId);
            if (parent) handleViewRow(parent);
        }
    }

    function handleEditRow(row: TXReadItem) {
        openBulk({action: 'edit', txIds: [row.id]});
    }

    function handleCloneRow(row: TXReadItem) {
        openBulk({action: 'clone', txIds: [row.id]});
    }

    function handleViewRow(row: TXReadItem) {
        formHighlightId = null;
        formMode = 'view';
        formItems = resolveFormItemsForView(row, txStoreGet as (id: number) => TXReadItem | undefined, getBrokerRole);
        formOpen = true;
    }

    /** «Open» in the form (project 66, F3): the same modal shows that transaction, in the same mode, and highlights the
     *  one the user came from. */
    async function handleFormOpenTransaction(id: number) {
        const from = formItems?.[0] && 'id' in formItems[0] ? (formItems[0] as TXReadItem).id : null;
        const row = findLoadedTransaction(id) ?? (await fetchTransactionById(id));
        // A late answer: the modal was closed, or it shows another transaction by now.
        const shown = formItems?.[0] && 'id' in formItems[0] ? (formItems[0] as TXReadItem).id : null;
        if (!formOpen || shown !== from) return;
        if (!row) {
            notify({name: 'tx.form.open.failed', detail: {id}, toast: {variant: 'error', message: $_('transactions.form.openFailed')}});
            return;
        }
        formHighlightId = from;
        formItems = resolveFormItemsForView(row, txStoreGet as (id: number) => TXReadItem | undefined, getBrokerRole);
    }

    function handleFormClose() {
        formOpen = false;
        if (highlightDrivenViewTxId == null) return;
        const txId = highlightDrivenViewTxId;
        highlightDrivenViewTxId = null;
        void pulseTransactionRow(txId);
    }

    /** Bug3-fix: determine if the view→edit switch should be allowed. */
    let formCanEdit = $derived.by(() => {
        // The window is outside the inert list: on a list known old it shows, and offers no edit (PERF-5).
        if (listStale) return false;
        const row = formItems?.[0] ?? null;
        if (!row) return true;
        if (row.related_transaction_id == null) return canEditBroker(row.broker_id);
        // Paired — check both brokers
        const partnerBid = row.partner_broker_id;
        if (partnerBid == null) return false; // partner unknown → can't edit
        return canEditPaired(row.broker_id, partnerBid);
    });

    // =========================================================================
    // Single-row delete → routed through the bulk workspace (T4)
    // =========================================================================

    /**
     * Single-row delete opens the bulk workspace with the row pre-marked for
     * deletion, consistent with single-row edit/clone. The workspace
     * auto-includes a linked partner (resolveInitialRows), and the backend's
     * linked-pair guard (`pairDeleteIncomplete`) covers the case of a partner
     * the user cannot access — surfaced inline by the row validation.
     */
    function handleDeleteRow(row: TXReadItem) {
        void startDelete([row]);
    }
    function handlePageChange(page: number) {
        filters = {...filters, page};
    }

    function handlePageSizeChange(pageSize: number) {
        filters = {...filters, page_size: pageSize, page: 1};
        // No reload(): client-side pagination only (W28).
    }

    /** Reference to the TransactionsTable component for visibility/selection control. */
    let transactionsTableComponent = $state<TransactionsTable | undefined>(undefined);

    /** Bugfix-5 §U20: aggregated tag list for autocomplete in the form
     *  modals — sourced from the already-loaded transactions (main + partner
     *  rows) so no extra backend endpoint is required. */
    let availableTags = $derived.by<string[]>(() => {
        const seen = new Set<string>();
        for (const r of mainRows) for (const tg of r.tags ?? []) if (tg) seen.add(tg);
        for (const r of partnerRows) for (const tg of r.tags ?? []) if (tg) seen.add(tg);
        return [...seen].sort((a, b) => a.localeCompare(b));
    });
</script>

<div class="space-y-6 text-lf-primary" aria-busy={loading || refreshing} data-busy={loading || refreshing ? 'true' : 'false'} data-testid="transactions-page">
    <!-- Header -->
    <div class="flex items-center justify-between flex-wrap gap-4">
        <div class="flex items-center gap-3">
            <PageBackButton fallback="/dashboard" testId="transactions-back-btn" />
            <div use:guideAnchor={'transactions.page.overview'} data-testid="transactions-page-overview-guide-target">
                <h2 class="text-lg font-semibold text-lf-secondary flex items-center gap-2">
                    {$_('transactions.title')}
                    {#if mainRows.length > 0}
                        <span data-testid="tx-count-badge" class="text-xs font-mono px-1.5 py-0.5 rounded-full bg-lf-selected text-lf-link">{mainRows.length}</span>
                    {/if}
                </h2>
                <p class="text-lf-muted text-sm">{$_('transactions.subtitle')}</p>
            </div>
        </div>
        <div class="flex items-center gap-2 ml-auto">
            <div use:guideAnchor={'transactions.page.columns'} data-testid="transactions-columns-guide-target">
                <ColumnVisibilityToggle tableRef={transactionsTableComponent?.getTableRef()} />
            </div>
            <Button
                label={$_('transactions.refresh') || 'Refresh from server'}
                icon={RefreshCw}
                display="icon"
                size="sm"
                busy={pageBusy.busy}
                data-testid="tx-refresh-button"
                data-busy={pageBusy.busy ? 'true' : 'false'}
                onclick={() => {
                    // Reset column filters, selection, and URL filter state before reloading.
                    transactionsTableComponent?.resetFilters();
                    clearSelection();
                    filters = {...filters, types: undefined, tags: undefined, broker_id: undefined, asset_id: undefined, without_asset: undefined, date_start: undefined, date_end: undefined, cash: undefined, page: 1};
                    ageTransactionsList();
                    void pageBusy.track('tx-refresh', () => reload());
                }}
            />
            <Button label={$_('transactions.reconcile.button')} help={$_('transactions.reconcile.buttonTitle')} icon={Link2} display="auto" hideWordBelow="sm" size="sm" data-testid="tx-reconcile-events-button" onclick={() => (reconcileOpen = true)} />
            <Button label={$_('common.import')} icon={Upload} display="auto" hideWordBelow="sm" size="sm" bind:element={importButtonEl} data-testid="tx-import-button" onclick={onImportFromBroker} />
            <Button label={$_('transactions.addTransaction')} icon={Plus} display="auto" hideWordBelow="sm" size="sm" variant="primary" bind:element={addButtonEl} data-testid="tx-add-button" onclick={onAddTransaction} />
            <DocsLink path="user/transactions/" label={$_('transactions.docsHelp.list')} icon="book" size={16} testId="transactions-docs" />
        </div>
    </div>

    {#if loading}
        <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle" data-testid="tx-loading">
            <div class="inline-flex items-center justify-center w-16 h-16 bg-lf-selected rounded-full mb-4">
                <RefreshCw class="text-lf-link animate-spin" size={32} />
            </div>
            <p class="text-lf-muted">{$_('common.loading')}</p>
        </div>
    {:else if error}
        <div class="bg-lf-danger-soft border border-lf-danger-line rounded-xl p-4" data-testid="tx-error">
            <p class="text-lf-danger-on-soft text-sm">{error}</p>
        </div>
    {:else}
        <!-- PERF-5: an old list that nothing on the way will replace (its refresh failed) says so for as long as it stays. -->
        {#if listStale && !refreshing}
            <div data-testid="tx-list-stale-notice">
                <InfoBanner variant="warning" message={$_('transactions.reloadFailed')} />
            </div>
        {/if}
        <!-- PERF-5: a list known old is seen and not acted on until the fresh one is applied. -->
        <div data-testid="tx-list" data-stale={listStale ? 'true' : 'false'} inert={listStale}>
            <TransactionsTable
                bind:this={transactionsTableComponent}
                {mainRows}
                {partnerRows}
                {brokers}
                {eventTooltipMap}
                currentPage={filters.page ?? 1}
                pageSize={filters.page_size ?? 50}
                initialFilters={toTransactionColumnFilters(filters)}
                onSelectionChange={handleSelectionChange}
                onLinkedPairClick={handleLinkedPairClick}
                onEditRow={handleEditRow}
                onCloneRow={handleCloneRow}
                onDeleteRow={handleDeleteRow}
                onViewRow={handleViewRow}
                onSplitRow={handleSplitRow}
                onPageChange={handlePageChange}
                onPageSizeChange={handlePageSizeChange}
                onFiltersChange={handleColumnFiltersChange}
                {selectionActions}
            />
        </div>
    {/if}
</div>

<TransactionFormModal
    open={formOpen}
    mode={formMode}
    items={formItems}
    {availableTags}
    canEdit={formCanEdit}
    onClose={handleFormClose}
    onCommitted={handleFormCommitted}
    onOpenTransaction={handleFormOpenTransaction}
    highlightTxId={formHighlightId}
    onSwitchToEdit={() => {
        highlightDrivenViewTxId = null;
        formOpen = false;
        const row = formItems?.[0];
        if (!row) return;
        // A row reached with «Open» may have been saved after the page loaded: the bulk workspace reads the originals
        // from the store, so add it there first (as the broker tab does).
        txStoreAddExtras([row]);
        handleEditRow(row);
    }}
/>
<TransactionBulkModal
    open={bulkOpen}
    intent={bulkIntent}
    {availableTags}
    onClose={() => {
        bulkOpen = false;
        bulkIntent = undefined;
    }}
    onCommitted={handleBulkCommitted}
/>
<ConfirmModal
    open={promoteConfirmOpen}
    title={`🔗 ${$_('transactions.actions.promotePair') || 'Link as pair'}`}
    message={promoteTarget ? `${selectedRows[0]?.type ?? ''} + ${selectedRows[1]?.type ?? ''} → ${promoteTarget.targetLabel}` : ''}
    confirmText={promoting ? $_('common.saving') || 'Saving...' : `🔗 ${$_('transactions.actions.promotePair') || 'Link'}`}
    cancelText={$_('common.cancel')}
    onConfirm={confirmPromote}
    onCancel={() => {
        promoteConfirmOpen = false;
        promoteTarget = null;
    }}
/>
<TxChargesActionModal open={chargesLink.open} mode="link" parents={chargesLink.parent ? [chargesLink.parent] : []} charges={chargesLink.charges} linked={chargesLink.linked} loading={chargesLink.linking} onConfirm={chargesLink.confirm} onCancel={chargesLink.cancel} />
<TxChargesActionModal open={chargesUnlink.open} mode="unlink" parents={chargesUnlink.parents} siblings={chargesUnlink.siblings} charges={chargesUnlink.charges} loading={chargesUnlink.unlinking} onConfirm={chargesUnlink.confirm} onCancel={chargesUnlink.cancel} />
<TxChargesActionModal
    open={chargesDelete.panel != null}
    mode="deleteParent"
    parents={chargesDelete.panel?.plan.map((e) => e.parent) ?? []}
    charges={chargesDelete.panel?.plan.flatMap((e) => e.charges) ?? []}
    counts={chargesDelete.counts}
    onChoose={chargesDelete.choose}
    onCancel={chargesDelete.cancel}
/>
<PromoteMergeModal
    open={promoteMergeOpen}
    txA={promoteMergeData?.txA}
    txB={promoteMergeData?.txB}
    targetTypeLabel={promoteMergeData?.targetTypeLabel ?? ''}
    {availableTags}
    onConfirm={onPromoteMergeConfirm}
    onCancel={() => {
        promoteMergeOpen = false;
        promoteMergeData = null;
    }}
/>
<EventReconciliationModal bind:open={reconcileOpen} onlinked={() => void pageBusy.track('tx-reconcile', () => reload({soft: true}))} />
<TransactionActionModal
    open={splitConfirmOpen}
    mode="split"
    transaction={splitConfirmTx}
    partner={splitConfirmPartner}
    loading={splitting}
    onConfirm={confirmSplit}
    onCancel={() => {
        splitConfirmOpen = false;
        splitConfirmTx = null;
        splitConfirmPartner = null;
    }}
/>
