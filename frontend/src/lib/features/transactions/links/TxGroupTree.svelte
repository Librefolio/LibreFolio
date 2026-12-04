<!--
  TxGroupTree.svelte — one tree of «The group» (lane 66, DLG-1): a list, one row per transaction, the same shape at every
  width (it never pans sideways). Each row has two zones:
    - the data: «↳» for a charge under its parent, the type's logo, the type's name, the amount (signed, masked as a
      personal figure under privacy) at the right;
    - the badges: the reference (`#1042`, «row 2»), then «this row», «already saved», «selected» when they hold.
  The rows come from `txGroupRows` (order, roles, badges). `flat` draws every row at one level (the rows apart of «Link»,
  before); `boxed` drops the frame, for a tree inside a coloured box (the «after» of «Link»), whose text colour it takes.
  Selectors: `tx-group-tree` (`data-part`), `tx-group-row` (`data-tx-id` saved or `data-row-ref` new, `data-role`, and
  `data-current` / `data-saved` / `data-selected` only with their badge), `tx-group-badge` (`data-badge`).
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {getTransactionTypeIconUrl} from '../transactionTypeStore';
    import type {TXReadItem} from '../types';
    import type {GroupRow} from './txGroupRows';

    interface Props {
        rows: GroupRow[];
        /** Published as `data-part` («before» / «after» of «Link»). */
        part?: 'before' | 'after';
        /** Every row at one level: no «↳». */
        flat?: boolean;
        /** Inside a coloured box: no frame, no dividers, the box's text colour. */
        boxed?: boolean;
    }

    let {rows, part, flat = false, boxed = false}: Props = $props();

    const typeLabel = (type: string): string => $t(`transactions.types.${type}`) || type;
    /** One format in every row of every tree: the sign, the currency, masked as a personal figure. */
    const amountOf = (tx: TXReadItem): string => (tx.cash ? formatCurrencyAmountPlain(Number(tx.cash.amount), tx.cash.code, {showSign: true, sensitivity: 'personal'}) : '—');
</script>

<ul class={boxed ? 'flex flex-col gap-2' : 'rounded-lg border border-lf-subtle divide-y divide-lf-subtle text-lf-primary'} data-testid="tx-group-tree" data-part={part}>
    {#each rows as row (row.key)}
        {@const indent = !flat && row.role === 'charge'}
        <li
            class="relative flex flex-col gap-1 text-sm {boxed ? '' : 'px-2.5 py-2'} {indent ? (boxed ? 'pl-6' : 'pl-9') : ''}"
            data-testid="tx-group-row"
            data-tx-id={row.tx.id > 0 ? row.tx.id : undefined}
            data-row-ref={row.tx.id > 0 ? undefined : row.ref}
            data-role={row.role}
            data-indent={indent ? 'true' : undefined}
            data-current={row.current ? 'true' : undefined}
            data-saved={row.saved ? 'true' : undefined}
            data-selected={row.selected ? 'true' : undefined}
        >
            {#if indent}
                <span class="absolute top-2 leading-5 {boxed ? 'left-0' : 'left-3 text-lf-secondary'}" aria-hidden="true">↳</span>
            {/if}
            <div class="flex items-center gap-1.5">
                {#if getTransactionTypeIconUrl(row.tx.type)}
                    <img src={getTransactionTypeIconUrl(row.tx.type)} alt="" class="w-5 h-5 object-contain shrink-0" data-testid="tx-group-type-icon" />
                {/if}
                <span class="flex-1 min-w-0 font-medium" data-testid="tx-group-type">{typeLabel(row.tx.type)}</span>
                <span class="shrink-0 whitespace-nowrap tabular-nums" data-testid="tx-group-amount">{amountOf(row.tx)}</span>
            </div>
            <div class="flex flex-wrap gap-x-1.5 gap-y-1 pl-6.5">
                <span class="inline-flex items-center rounded-full px-2 text-xs font-medium leading-5 whitespace-nowrap bg-lf-neutral text-lf-secondary" data-testid="tx-group-badge" data-badge="ref">{row.ref}</span>
                {#if row.current}
                    <span class="inline-flex items-center rounded-full px-2 text-xs font-medium leading-5 whitespace-nowrap bg-lf-checked text-lf-on-checked" data-testid="tx-group-badge" data-badge="current">{$t('transactions.links.thisRow')}</span>
                {/if}
                {#if row.selected}
                    <span class="inline-flex items-center rounded-full px-2 text-xs font-medium leading-5 whitespace-nowrap bg-lf-checked text-lf-on-checked" data-testid="tx-group-badge" data-badge="selected">{$t('transactions.links.selected')}</span>
                {/if}
                {#if row.saved}
                    <span class="inline-flex items-center rounded-full border border-lf-warning-line px-2 text-xs font-medium leading-5 whitespace-nowrap bg-lf-warning-soft text-lf-warning-on-soft" data-testid="tx-group-badge" data-badge="saved">{$t('transactions.links.saved')}</span>
                {/if}
            </div>
        </li>
    {/each}
</ul>
