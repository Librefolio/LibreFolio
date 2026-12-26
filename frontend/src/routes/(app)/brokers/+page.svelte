<script lang="ts">
    import {onMount, untrack} from 'svelte';
    import {goto} from '$app/navigation';
    import {_} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {fetchReport} from '$lib/stores/portfolio/portfolioStore.svelte';
    import {requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
    import {defaultDisplayCurrency} from '$lib/stores/app/settings';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import {Briefcase, Plus, RefreshCw} from 'lucide-svelte';
    import PageBackButton from '$lib/components/layout/PageBackButton.svelte';
    import BrokerCard from '$lib/features/brokers/BrokerCard.svelte';
    import BrokerDiscoveryCard from '$lib/features/brokers/BrokerDiscoveryCard.svelte';
    import BrokerModal from '$lib/features/brokers/BrokerModal.svelte';
    import BrokerSharingModal from '$lib/features/brokers/BrokerSharingModal.svelte';
    import DeleteBrokerDialog from '$lib/features/brokers/DeleteBrokerDialog.svelte';
    import CurrencySearchSelect from '$lib/components/ui/select/CurrencySearchSelect.svelte';
    import {refreshAllBrokers, areBrokersLoaded, getAllBrokers, getAccessibleBrokers, invalidateBroker} from '$lib/stores/reference/brokerStore';
    import BrokerListNotice from '$lib/features/brokers/BrokerListNotice.svelte';
    import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {guideAnchor, guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import type {Broker} from '$lib/types';
    import {safeString} from '$lib/types/common';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';

    type CurrencyLike = {code: string; amount: number | string};
    type PageBroker = {
        id: number;
        name: string;
        description?: string | null;
        portal_url?: string | null;
        portal_icon_url?: string | null;
        icon_url?: string | null;
        default_import_plugin?: string | null;
        allow_cash_overdraft: boolean;
        allow_asset_shorting: boolean;
        is_active?: boolean;
        user_role?: string | null;
        user_share_percentage?: number | string | null;
        opened_at?: string | null;
    };
    type BrokerBreakdownView = {
        broker_id: number;
        broker_name: string;
        net_worth: CurrencyLike;
        gain_loss: CurrencyLike;
        gain_loss_percent: string;
        cash_total: CurrencyLike;
        cash_balances?: CurrencyLike[];
    };
    type PortfolioHoldingLike = {broker_id?: number | null};
    type DiscoveryBroker = {id: number; name: string; icon_url?: string | null};

    let brokers = $state.raw<PageBroker[]>([]);
    let inaccessibleBrokers = $state.raw<DiscoveryBroker[]>([]);
    let brokerBreakdownById = $state.raw<Record<number, BrokerBreakdownView>>({});
    let brokerAssetCountById = $state.raw<Record<number, number>>({});
    let loading = $state(true);
    let error = $state<string | null>(null);
    /** BRK-2: the last read of the Broker list failed, and whether it ever arrived. An unread list is not an empty one:
     *  the box stands in place of the contents, and no new Broker is offered before the list is read. */
    let listFailed = $state(false);
    let listRead = $state(false);

    let targetCurrency = $state(untrack(() => $defaultDisplayCurrency));
    let targetCurrencyManuallySet = false;

    let modalOpen = $state(false);
    let brokerTourPreview = $state(false);
    let modalMode = $state<'create' | 'edit'>('create');
    let editingBrokerId = $state<number | null>(null);
    let editingBrokerData = $state.raw<{
        name?: string;
        description?: string | null;
        portal_url?: string | null;
        portal_icon_url?: string | null;
        icon_url?: string | null;
        default_import_plugin?: string | null;
        allow_cash_overdraft?: boolean;
        allow_asset_shorting?: boolean;
        is_active?: boolean;
        opened_at?: string | null;
    }>({});

    let deleteDialogOpen = $state(false);
    let deletingBroker = $state.raw<{id: number; name: string} | null>(null);
    let deletingTransactionCount = $state(0);
    let deleteBlocked = $state(false);
    let deleteLoading = $state(false);

    let sharingModalOpen = $state(false);
    let sharingBrokerId = $state<number | null>(null);
    let sharingBrokerName = $state('');
    let sharingReadOnly = $state(false);

    const baseCurrency = $derived($defaultDisplayCurrency);

    // The default currency can change while the page is open (the user's settings saved meanwhile): unless the user picked
    // one here, the page follows it.
    $effect(() => {
        const base = baseCurrency;
        untrack(() => {
            if (targetCurrencyManuallySet || targetCurrency === base) return;
            targetCurrency = base;
            // Guard with !loading: the change can land AFTER onMount's own loadBrokers() already started — without this
            // guard, a second concurrent loadBrokers() could fire and race the first one while reassigning
            // brokers/brokerBreakdownById mid-flight.
            if (brokers.length > 0 && !loading) {
                void pageBusy.track('brokers-currency', loadBrokers);
            }
        });
    });

    onMount(async () => {
        // The first load holds the page's Refresh button (Y11).
        await pageBusy.track('brokers-first-load', loadBrokers);
        startPageGuide();
    });

    /** The page guide points at the contents and at «Add broker»: it starts once the list is read. */
    function startPageGuide() {
        if (listRead) onboardingGuide.maybeStartContextual('broker_page_guide');
    }

    async function retryList() {
        await pageBusy.track('brokers-retry', () => loadBrokers());
        startPageGuide();
    }

    function asBrokerBreakdowns(value: unknown): BrokerBreakdownView[] {
        return Array.isArray(value) ? (value as BrokerBreakdownView[]) : [];
    }

    function asPortfolioHoldings(value: unknown): PortfolioHoldingLike[] {
        return Array.isArray(value) ? (value as PortfolioHoldingLike[]) : [];
    }

    function firstBoolean(value: unknown): boolean {
        if (typeof value === 'boolean') return value;
        if (Array.isArray(value)) {
            const first = value.find((item) => typeof item === 'boolean');
            return typeof first === 'boolean' ? first : false;
        }
        return false;
    }

    function normalizeBroker(raw: Broker): PageBroker {
        const rawShare = raw.user_share_percentage;
        return {
            id: raw.id,
            name: raw.name,
            description: safeString(raw.description),
            portal_url: safeString(raw.portal_url),
            portal_icon_url: safeString(raw.portal_icon_url),
            icon_url: safeString(raw.icon_url),
            default_import_plugin: safeString(raw.default_import_plugin),
            allow_cash_overdraft: firstBoolean(raw.allow_cash_overdraft),
            allow_asset_shorting: firstBoolean(raw.allow_asset_shorting),
            is_active: firstBoolean(raw.is_active),
            user_role: safeString(raw.user_role),
            user_share_percentage: Array.isArray(rawShare) ? (typeof rawShare[0] === 'string' ? rawShare[0] : null) : (rawShare ?? null),
            opened_at: safeString(raw.opened_at),
        };
    }

    /** `force` asks the cards' report again even when its cache is fresh: only the page's Refresh does (Y-14). */
    async function loadBrokers(force = false) {
        loading = true;
        error = null;
        try {
            // Single ensureBrokersLoaded-backed refresh: brokerStore's loader already
            // merges accessible + inaccessible brokers (see brokerStore.ts), so both
            // `brokers` and `inaccessibleBrokers` come from this ONE network call —
            // no separate `include_inaccessible` fetch needed here.
            await refreshAllBrokers();
            // The refresh resolves also when its request failed, leaving the list empty.
            listFailed = !areBrokersLoaded();
            if (listFailed) return;
            listRead = true;
            brokers = getAccessibleBrokers().map((broker) => normalizeBroker(broker as unknown as Broker));
            inaccessibleBrokers = getAllBrokers()
                .filter((broker) => broker.user_role == null)
                .map((broker) => ({id: broker.id, name: broker.name, icon_url: broker.icon_url ?? null}));

            const brokerIds = brokers.map((broker) => broker.id);
            // Reuse portfolioStore.fetchReport (cache + in-flight de-dup + shared
            // invalidation on transaction CRUD/price sync) instead of a raw direct
            // call — same principle already applied everywhere else in the app.
            // includeHistory/includeAllocationHistory=false: this page only reads
            // summary.by_broker/holdings below — the daily series can be several MB
            // for a long-lived portfolio and was previously fetched unconditionally,
            // its JSON.parse blocking the main thread long enough to make card clicks
            // feel unresponsive while it was in flight.
            const report = brokerIds.length > 0 ? await fetchReport(brokerIds, undefined, undefined, targetCurrency, force, false, true, false, false) : null;

            const breakdowns = asBrokerBreakdowns((report?.summary as {by_broker?: unknown} | null)?.by_broker);
            brokerBreakdownById = Object.fromEntries(breakdowns.map((item) => [item.broker_id, item]));

            const holdings = asPortfolioHoldings((report?.summary as {holdings?: unknown} | null)?.holdings);
            brokerAssetCountById = holdings.reduce<Record<number, number>>((acc, holding) => {
                if (holding.broker_id == null) return acc;
                acc[holding.broker_id] = (acc[holding.broker_id] ?? 0) + 1;
                return acc;
            }, {});
        } catch (e) {
            logLocalError('Failed to load brokers:', e);
            error = $_('brokers.loadFailed');
        } finally {
            loading = false;
        }
    }

    /**
     * «Aggiorna» recalculates everything, as on the Dashboard and a broker's page: every portfolio view is marked
     * stale, then the list and the cards' report are asked again, the report forced (Y-14). Holds the button (Y11).
     */
    function handleRefresh() {
        requestPortfolioRefresh();
        return pageBusy.track('brokers-refresh', () => loadBrokers(true));
    }

    // «Add broker» is a Button, and a component takes no action: it registers its own element as the guide's anchor of
    // the add step (the target is the button itself, `add-broker-button`).
    let addBrokerButton = $state<HTMLElement>();

    $effect(() => {
        if (addBrokerButton) return guideAnchors.register('broker.page.add', addBrokerButton);
    });

    function openCreateModal() {
        if (onboardingGuide.active?.flow === 'broker_page_guide') {
            onboardingGuide.dismissHost();
        }
        brokerTourPreview = false;
        modalMode = 'create';
        editingBrokerId = null;
        editingBrokerData = {};
        modalOpen = true;
        onboardingGuide.maybeStartContextual('broker_guide');
    }

    function handleEdit(data: {id: number}) {
        const broker = brokers.find((item) => item.id === data.id);
        if (!broker) return;

        modalMode = 'edit';
        editingBrokerId = broker.id;
        editingBrokerData = {
            name: broker.name,
            description: broker.description,
            portal_url: broker.portal_url,
            portal_icon_url: broker.portal_icon_url,
            icon_url: broker.icon_url,
            default_import_plugin: broker.default_import_plugin,
            allow_cash_overdraft: broker.allow_cash_overdraft,
            allow_asset_shorting: broker.allow_asset_shorting,
            is_active: broker.is_active,
            opened_at: broker.opened_at,
        };
        modalOpen = true;
    }

    function handleDelete(data: {id: number; name: string}) {
        deletingBroker = data;
        deletingTransactionCount = 0;
        deleteBlocked = false;
        deleteDialogOpen = true;
    }

    function closeDeleteDialog() {
        deleteDialogOpen = false;
        deletingBroker = null;
        deletingTransactionCount = 0;
        deleteBlocked = false;
    }

    function openSharingModal(brokerId: number, brokerName: string, readOnly: boolean) {
        sharingBrokerId = brokerId;
        sharingBrokerName = brokerName;
        sharingReadOnly = readOnly;
        sharingModalOpen = true;
    }

    function handleShare(data: {id: number}) {
        const broker = brokers.find((item) => item.id === data.id);
        if (!broker) return;
        openSharingModal(broker.id, broker.name, broker.user_role !== 'OWNER');
    }

    function handleDiscoveryShare(data: {id: number}) {
        const broker = inaccessibleBrokers.find((item) => item.id === data.id);
        if (!broker) return;
        openSharingModal(broker.id, broker.name, true);
    }

    async function confirmDelete(data: {force: boolean}) {
        if (!deletingBroker) return;

        const target = deletingBroker;
        const sessionGeneration = getClientSessionGeneration();
        deleteLoading = true;
        try {
            const result = await zodiosApi.delete_brokers_api_v1_brokers_delete(undefined, {queries: {ids: [target.id], force: data.force}});
            if (!isClientSessionCurrent(sessionGeneration)) return;
            const deleteResult = result.results.find((item) => item.id === target.id);
            if (!deleteResult) {
                notify({
                    name: 'broker.delete.failed',
                    detail: {brokerId: target.id, reason: 'missing-result'},
                    toast: {variant: 'error', message: $_('brokers.deleteFailed')},
                });
                return;
            }
            const transactionCount = deleteResult.success ? (deleteResult.transactions_deleted ?? 0) : (deleteResult.transaction_count ?? 0);
            if (!deleteResult.success && !data.force && transactionCount > 0) {
                deletingTransactionCount = transactionCount;
                deleteBlocked = true;
                // No toast: the dialog switches to its "blocked" state, which says more
                // than a toast could and offers the way out.
                notify({name: 'broker.delete.blocked', detail: {brokerId: target.id, transactionCount}});
                return;
            }
            if (!deleteResult.success) {
                notify({
                    name: 'broker.delete.failed',
                    detail: {brokerId: target.id, reason: deleteResult.message ?? 'unknown'},
                    toast: {variant: 'error', message: deleteResult.message ? `${$_('brokers.deleteFailed')}: ${deleteResult.message}` : $_('brokers.deleteFailed')},
                });
                return;
            }
            const deletedId = target.id;
            invalidateBroker(deletedId);
            closeDeleteDialog();
            notify({
                name: 'broker.deleted',
                detail: {brokerId: deletedId, transactionCount},
                toast: {
                    variant: 'success',
                    message: escapeHtml($_(transactionCount > 0 ? 'brokers.deletedWithTransactions' : 'brokers.deleted', {values: {name: target.name, count: transactionCount}})),
                },
            });
            await pageBusy.track('brokers-reload', loadBrokers);
        } catch (e) {
            if (!isClientSessionCurrent(sessionGeneration)) return;
            notify({
                name: 'broker.delete.failed',
                detail: {brokerId: target.id, reason: (e as Error)?.message ?? 'exception'},
                toast: {variant: 'error', message: $_('brokers.deleteFailed')},
            });
        } finally {
            deleteLoading = false;
        }
    }

    async function viewBrokerTransactions() {
        if (!deletingBroker || deleteLoading) return;
        const brokerId = deletingBroker.id;
        closeDeleteDialog();
        await goto(`/transactions?broker_id=${brokerId}`);
    }

    function handleModalClose() {
        modalOpen = false;
        brokerTourPreview = false;
        if (onboardingGuide.active?.flow === 'broker_guide') {
            onboardingGuide.dismissHost({restartAtFirst: true});
        }
    }

    async function handleCreated() {
        await pageBusy.track('brokers-reload', loadBrokers);
    }

    async function handleUpdated() {
        await pageBusy.track('brokers-reload', loadBrokers);
    }
</script>

<div class="space-y-6 text-lf-primary" aria-busy={loading} data-busy={loading ? 'true' : 'false'} data-testid="brokers-page">
    <!-- Header: Title left, controls right. Round 14.1 bugfix: `lg:` is a VIEWPORT breakpoint
         (1024px) — wraps unconditionally below that width regardless of whether the actual
         header row has room. Plain `flex-wrap` reacts to the row's OWN available width instead
         (see fx/+page.svelte's equivalent header for the full note). -->
    <div class="flex flex-wrap items-start justify-between gap-4">
        <div class="flex items-center gap-3">
            <PageBackButton fallback="/dashboard" testId="brokers-back-btn" />
            <div use:guideAnchor={'broker.page.overview'} data-testid="broker-page-overview-guide-target">
                <h2 class="text-lg font-semibold text-lf-secondary">{$_('brokers.title')}</h2>
                <p class="text-lf-muted text-sm">{$_('brokers.subtitle')}</p>
            </div>
        </div>

        <div class="flex flex-wrap items-center gap-2 justify-end">
            <div class="flex items-center gap-1.5 text-xs text-lf-muted" use:guideAnchor={'broker.page.currency'} data-testid="broker-page-currency">
                <span class="whitespace-nowrap">{$_('common.currency')}:</span>
                <div class="w-28">
                    <CurrencySearchSelect
                        bind:value={targetCurrency}
                        compact={true}
                        testId="broker-page-target-currency"
                        dropdownPosition="bottom"
                        placeholder={baseCurrency}
                        onchange={() => {
                            targetCurrencyManuallySet = true;
                            void pageBusy.track('brokers-currency', loadBrokers);
                        }}
                    />
                </div>
            </div>

            <Button label={$_('dashboard.syncData')} icon={RefreshCw} display="icon" variant="ghost" busy={pageBusy.busy} onclick={handleRefresh} data-testid="brokers-refresh" data-busy={pageBusy.busy ? 'true' : 'false'} />
            {#if listRead && !listFailed}
                <Button label={$_('brokers.addBroker')} icon={Plus} display="auto" hideWordBelow="sm" variant="primary" bind:element={addBrokerButton} onclick={openCreateModal} data-testid="add-broker-button" />
            {/if}
            <DocsLink path="user/brokers/" label={$_('brokers.docsHelp.list')} icon="book" size={16} testId="brokers-docs" />
        </div>
    </div>

    {#if listFailed}
        <BrokerListNotice layout="box" onretry={retryList} />
    {:else if loading && brokers.length === 0 && inaccessibleBrokers.length === 0}
        <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle" use:guideAnchor={'broker.page.views'} data-testid="broker-page-views">
            <div class="inline-flex items-center justify-center w-16 h-16 bg-lf-selected rounded-full mb-4">
                <RefreshCw class="text-lf-link animate-spin" size={32} />
            </div>
            <p class="text-lf-muted">{$_('common.loading')}</p>
        </div>
    {:else if error}
        <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-danger-line" use:guideAnchor={'broker.page.views'} data-testid="broker-page-views">
            <div class="inline-flex items-center justify-center w-16 h-16 bg-lf-danger-soft rounded-full mb-4">
                <Briefcase class="text-lf-danger" size={32} />
            </div>
            <h3 class="text-lg font-semibold text-lf-secondary mb-2">{$_('common.error')}</h3>
            <p class="text-lf-muted mb-4">{error}</p>
            <Button label={$_('common.retry')} variant="primary" onclick={() => pageBusy.track('brokers-retry', () => loadBrokers())} />
        </div>
    {:else}
        {#if brokers.length === 0}
            <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle" use:guideAnchor={'broker.page.views'} data-testid="broker-page-views">
                <div class="inline-flex items-center justify-center w-16 h-16 bg-lf-info-soft rounded-full mb-4">
                    <Briefcase class="text-lf-info" size={32} />
                </div>
                <h3 class="text-lg font-semibold text-lf-secondary mb-2">{$_('brokers.noBrokers')}</h3>
                <p class="text-lf-muted mb-4">{$_('brokers.noBrokersMessage')}</p>
                <Button label={$_('brokers.addBroker')} icon={Plus} variant="primary" onclick={openCreateModal} />
            </div>
        {:else}
            <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4" use:guideAnchor={'broker.page.views'} data-testid="broker-page-views">
                {#each brokers as broker (broker.id)}
                    <BrokerCard {broker} assetCount={brokerAssetCountById[broker.id] ?? 0} summary={brokerBreakdownById[broker.id] ?? null} {targetCurrency} onedit={handleEdit} ondelete={handleDelete} onshare={handleShare} />
                {/each}
            </div>
        {/if}

        {#if inaccessibleBrokers.length > 0}
            <section class="space-y-4" data-testid="brokers-other-existing">
                <div>
                    <h3 class="text-base font-semibold text-lf-secondary">{$_('brokers.otherExisting')}</h3>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                    {#each inaccessibleBrokers as broker (broker.id)}
                        <BrokerDiscoveryCard {broker} onshare={handleDiscoveryShare} />
                    {/each}
                </div>
            </section>
        {/if}
    {/if}
</div>

<BrokerModal brokerId={editingBrokerId} initialData={editingBrokerData} isOpen={modalOpen} mode={modalMode} tourPreview={brokerTourPreview} onclose={handleModalClose} oncreated={handleCreated} onupdated={handleUpdated} />

<DeleteBrokerDialog
    brokerName={deletingBroker?.name ?? ''}
    isOpen={deleteDialogOpen}
    loading={deleteLoading}
    oncancel={() => {
        closeDeleteDialog();
    }}
    onconfirm={confirmDelete}
    onviewTransactions={viewBrokerTransactions}
    blocked={deleteBlocked}
    transactionCount={deletingTransactionCount}
/>

{#if sharingBrokerId !== null}
    <BrokerSharingModal open={sharingModalOpen} brokerId={sharingBrokerId} brokerName={sharingBrokerName} readOnly={sharingReadOnly} onClose={() => (sharingModalOpen = false)} onChanged={handleUpdated} />
{/if}
