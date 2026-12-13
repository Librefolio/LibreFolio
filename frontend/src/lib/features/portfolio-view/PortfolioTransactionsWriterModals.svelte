<!--
  PortfolioTransactionsWriterModals — the dialogs of what writes in the portfolio view's Transactions tab (lot 66 TL-13a):
  the bulk workspace and the three charge panels (link, unlink, delete a parent with charges), bound to the page's
  `createTransactionsWriter` object. Moved out of the broker's page so the Dashboard mounts the same (TL-13b).
-->
<script lang="ts">
    import TransactionBulkModal from '$lib/features/transactions/bulk/TransactionBulkModal.svelte';
    import TxChargesActionModal from '$lib/features/transactions/TxChargesActionModal.svelte';
    import type {TransactionsWriterController} from './transactionsWriter.svelte';

    interface Props {
        writer: TransactionsWriterController;
        /** The broker the bulk workspace starts on (still editable); absent, the user picks it. */
        defaultBrokerId?: number;
    }

    let {writer, defaultBrokerId}: Props = $props();
</script>

<TransactionBulkModal open={writer.bulkOpen} intent={writer.bulkIntent} {defaultBrokerId} onClose={writer.closeBulk} onCommitted={writer.bulkCommitted} />
<TxChargesActionModal
    open={writer.chargesLink.open}
    mode="link"
    parents={writer.chargesLink.parent ? [writer.chargesLink.parent] : []}
    charges={writer.chargesLink.charges}
    linked={writer.chargesLink.linked}
    loading={writer.chargesLink.linking}
    onConfirm={writer.chargesLink.confirm}
    onCancel={writer.chargesLink.cancel}
/>
<TxChargesActionModal
    open={writer.chargesUnlink.open}
    mode="unlink"
    parents={writer.chargesUnlink.parents}
    siblings={writer.chargesUnlink.siblings}
    charges={writer.chargesUnlink.charges}
    loading={writer.chargesUnlink.unlinking}
    onConfirm={writer.chargesUnlink.confirm}
    onCancel={writer.chargesUnlink.cancel}
/>
<TxChargesActionModal
    open={writer.chargesDelete.panel != null}
    mode="deleteParent"
    parents={writer.chargesDelete.panel?.plan.map((e) => e.parent) ?? []}
    charges={writer.chargesDelete.panel?.plan.flatMap((e) => e.charges) ?? []}
    counts={writer.chargesDelete.counts}
    onChoose={writer.chargesDelete.choose}
    onCancel={writer.chargesDelete.cancel}
/>
