<!--
  TxLinksCell — the «Links» cell of the transactions table: up to two standard icon `Button`s (85 BTN-3, G4), the event
  dot and the 🔗 of a linked row, each with a short name (`label`) and its long text as `help` (no `Tooltip` wrapper).

  The buttons have no `onclick` of their own: the table catches their clicks by delegation, in the capture phase, through
  their `data-*` (`TransactionsTable.svelte`, `handleTableClick`: `data-tx-event`, `data-tx-charges-toggle`,
  `data-tx-link`). The marker classes `tx-event-dot` and `tx-link-icon` stay on the `<button>`: the table's CSS draws the
  dot and the 🔗 through them, and the specs read them.
-->
<script lang="ts">
    import Button from '$lib/components/ui/button/Button.svelte';

    /** The event dot: the transaction realises an asset event (a visual indicator, no action). */
    interface EventLink {
        txId: number;
        /** Short name. */
        label: string;
        /** The event's description (type, date, value, notes), plain text on lines; omitted when it says no more than the name. */
        help?: string;
    }

    /**
     * The 🔗 of a linked row:
     * - `pair`: one leg of a linked pair → the other leg (`data-tx-link`), with the ⬆/⬇ of its direction;
     * - `charge-of`: a charge → its parent (`data-tx-link`);
     * - `charges-toggle`: a parent while the table folds its charges → opens or closes them (`data-tx-charges-toggle`).
     */
    interface RowLink {
        kind: 'pair' | 'charge-of' | 'charges-toggle';
        txId: number;
        /** Short name. */
        label: string;
        /** The long text (plain), when there is one. */
        help?: string;
        /** `pair` only: ⬆ for the receiving leg, ⬇ for the giving one; none when the pair has no anchor. */
        arrow?: 'up' | 'down' | null;
        /** `charges-toggle` only: whether its charges are open. */
        expanded?: boolean;
    }

    interface Props {
        event?: EventLink | null;
        link?: RowLink | null;
    }

    let {event = null, link = null}: Props = $props();
</script>

{#snippet chain()}🔗{/snippet}

<div class="tx-links-cell">
    {#if event}
        <Button variant="ghost" size="xs" display="icon" dense class="tx-event-dot" label={event.label} help={event.help} data-tx-event={event.txId} data-testid="tx-event-dot-{event.txId}" />
    {/if}
    {#if link}
        <!-- The slot keeps the ⬆/⬇ against its 🔗, out of the cell's gap, as before. -->
        <span class="tx-links-slot">
            {#if link.kind === 'pair' && link.arrow}<span class="tx-pair-arrow">{link.arrow === 'up' ? '⬆' : '⬇'}</span>{/if}
            {#if link.kind === 'charges-toggle'}
                <Button variant="ghost" size="xs" display="icon" dense class="tx-link-icon" label={link.label} help={link.help} leading={chain} aria-expanded={link.expanded ? 'true' : 'false'} data-tx-charges-toggle={link.txId} data-testid="tx-charges-toggle-{link.txId}" />
            {:else}
                <Button variant="ghost" size="xs" display="icon" dense class="tx-link-icon" label={link.label} help={link.help} leading={chain} data-tx-link={link.txId} data-testid="tx-link-icon-{link.txId}" />
            {/if}
        </span>
    {/if}
</div>

<style>
    .tx-links-cell {
        display: inline-flex;
        align-items: center;
        gap: 0.25rem;
    }
    .tx-links-slot {
        display: inline-flex;
        align-items: center;
    }
</style>
