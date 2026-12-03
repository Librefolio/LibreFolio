<!--
  Dashboard — the shell of the route: the page is `PortfolioView` (Y6-7, delivery 2).

  Its Transactions tab writes as a broker's tab does (66 TL-13b, D-11): the same bar, selection actions, row actions, view
  pencil, bulk workspace and «Uploaded reports» (`createTransactionsWriter`, `PortfolioTransactionsBar`,
  `PortfolioTransactionsWriterModals`), for the brokers of its filter. They are the brokers the user owns, so all
  editable; a row whose pair has a leg in a broker the user only views gets no checkbox (`lockReadOnlyRows`).
  - One editable broker in the filter: «Add transaction» and «Import» start on it, as from its tab.
  - Several: the user picks the broker in the form (or in the import's first step), as on the Transactions page.
  - «Uploaded reports»: the same window, one section per editable broker of the filter.
-->
<script lang="ts">
    import PortfolioView from '$lib/features/portfolio-view/PortfolioView.svelte';
    import PortfolioTransactionsBar from '$lib/features/portfolio-view/PortfolioTransactionsBar.svelte';
    import PortfolioTransactionsWriterModals from '$lib/features/portfolio-view/PortfolioTransactionsWriterModals.svelte';
    import {createTransactionsWriter} from '$lib/features/portfolio-view/transactionsWriter.svelte';
    import BrokerImportFilesModal from '$lib/features/brokers/BrokerImportFilesModal.svelte';
    import TransactionsTable from '$lib/features/transactions/TransactionsTable.svelte';
    import {applyTransactionColumnFilters, buildTransactionsFiltersUrl} from '$lib/features/transactions/filterState';
    import {brokerStoreVersion, canEditBroker, getBrokerInfo} from '$lib/stores/reference/brokerStore';

    let view = $state<PortfolioView>();
    let txTable = $state<TransactionsTable | undefined>(undefined);

    /** The broker «Add transaction» and «Import» start on: the only editable one of the filter, else none. */
    let defaultBrokerId = $state<number | undefined>(undefined);
    let reportsOpen = $state(false);
    let reportBrokers = $state<{id: number; name: string}[]>([]);

    const tx = createTransactionsWriter({
        canWrite: () => true,
        refresh: () => view?.refresh(),
        clearTableSelection: () => txTable?.getTableRef()?.clearSelection(),
        lockReadOnlyRows: true,
    });

    /** The brokers of the filter the user can edit (tracked on the broker store). */
    function editableOf(brokerIds: number[]): number[] {
        void $brokerStoreVersion;
        return brokerIds.filter((id) => canEditBroker(id));
    }

    function onlyBroker(brokerIds: number[]): number | undefined {
        const editable = editableOf(brokerIds);
        return editable.length === 1 ? editable[0] : undefined;
    }

    function transactionsPageUrl(period: {start: string | undefined; end: string | undefined}, brokerIds: number[]): string {
        const brokers = brokerIds.length === 1 ? {broker_id: brokerIds[0]} : {broker_ids: brokerIds};
        return buildTransactionsFiltersUrl({...(applyTransactionColumnFilters({}, tx.columnFilters) ?? {}), date_start: period.start, date_end: period.end, ...brokers});
    }

    function openReports(brokerIds: number[]) {
        reportBrokers = editableOf(brokerIds).map((id) => ({id, name: getBrokerInfo(id)?.name ?? String(id)}));
        reportsOpen = true;
    }
</script>

<PortfolioView bind:this={view} bind:transactionsTable={txTable} {transactionsBar} transactionsWriter={tx.writer} />

{#snippet transactionsBar({table, period, brokerIds}: {table: TransactionsTable | undefined; period: {start: string | undefined; end: string | undefined}; brokerIds: number[]})}
    <PortfolioTransactionsBar
        {table}
        transactionsUrl={transactionsPageUrl(period, brokerIds)}
        canWrite={editableOf(brokerIds).length > 0}
        showReports={editableOf(brokerIds).length > 0}
        onShowReports={() => openReports(brokerIds)}
        onImport={() => {
            defaultBrokerId = onlyBroker(brokerIds);
            tx.openImport();
        }}
        onNew={() => {
            defaultBrokerId = onlyBroker(brokerIds);
            tx.openNew();
        }}
        testIdPrefix="dashboard"
    />
{/snippet}

<PortfolioTransactionsWriterModals writer={tx} {defaultBrokerId} />
<BrokerImportFilesModal open={reportsOpen} brokers={reportBrokers} onClose={() => (reportsOpen = false)} />
