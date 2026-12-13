<!--
  PortfolioTransactionsBar — the commands above the portfolio view's Transactions tab (lot 66 TL-13a): «Uploaded reports»,
  «View in Transactions», the columns, and for who can write «Import» and «Add transaction». Moved out of the broker's
  page so the Dashboard shows the same commands (TL-13b): the same labels, icons and components.

  Every command is the standard `Button` at the size of «Columns» (`sm`); the bar and its two groups stretch their items,
  so every command takes the line's height, whatever its variant or its word, also where «Columns» stands alone in its
  group (a reader who cannot write) (the developer, 01/12/2026). The buttons publish `<testIdPrefix>-…` test ids
  (`broker-…` on the broker's page).
-->
<script lang="ts">
    import {ArrowRightLeft, FileText, Plus, Upload} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import type TransactionsTable from '$lib/features/transactions/TransactionsTable.svelte';

    interface Props {
        /** The table, for the columns toggle. */
        table: TransactionsTable | undefined;
        /** The Transactions page with this tab's filters and period. */
        transactionsUrl: string;
        /** «Import» and «Add transaction» are offered. */
        canWrite: boolean;
        /** «Uploaded reports» is offered. */
        showReports: boolean;
        onShowReports: () => void;
        onImport: () => void;
        onNew: () => void;
        testIdPrefix?: string;
    }

    let {table, transactionsUrl, canWrite, showReports, onShowReports, onImport, onNew, testIdPrefix = 'broker'}: Props = $props();
</script>

<div class="flex flex-wrap items-stretch justify-between gap-2" data-testid={`${testIdPrefix}-transactions-actions`}>
    <div class="flex items-stretch gap-2">
        {#if showReports}
            <Button size="sm" display="auto" hideWordBelow="sm" icon={FileText} label={$_('brokers.showImportHistory')} onclick={onShowReports} data-testid={`${testIdPrefix}-show-import-history`} />
        {/if}
        <Button size="sm" display="auto" hideWordBelow="sm" icon={ArrowRightLeft} label={$_('brokers.viewInTransactions')} help={$_('brokers.viewInTransactionsHint')} href={transactionsUrl} data-testid={`${testIdPrefix}-view-in-transactions`} />
    </div>
    <div class="flex items-stretch gap-2">
        <ColumnVisibilityToggle tableRef={table?.getTableRef()} />
        {#if canWrite}
            <Button size="sm" display="auto" hideWordBelow="sm" icon={Upload} label={$_('common.import')} onclick={onImport} data-testid={`${testIdPrefix}-import-transactions`} />
            <Button variant="primary" size="sm" display="auto" hideWordBelow="sm" icon={Plus} label={$_('transactions.addTransaction')} onclick={onNew} data-testid={`${testIdPrefix}-new-transaction`} />
        {/if}
    </div>
</div>
