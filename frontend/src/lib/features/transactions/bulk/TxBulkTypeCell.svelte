<!--
  The Type cell of the Bulk when it carries a control (85 BTN-0: never a hand-written <button> in a cell's HTML):
  - the charges chip of a parent (66 F7-c1, 85 BTN-3 G4): «N charges» as the standard `Button`, the chip of the transactions
    table (`TxTypeIconCell`), with the same `data-*`; a click opens or closes the group;
  - «↰ was under #id» on a lost charge (66 TL-14): the jump to the parent's row.
  The cell's HTML as before around them: the type (and the split's transition) before the chip, «loses N» after it.
  Both clicks are caught by the grid in the capture phase (`captureChargeChip` reads `data-tx-bulk-charges-toggle` and
  `data-tx-bulk-was-under`), so the buttons have no handler of their own and never tick the row.
-->
<script lang="ts">
    import {CornerLeftUp} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface WasUnder {
        parentId: number;
        /** The row the jump leads to (`tempId` or the context row's id); `null` while the parent cannot be shown. */
        target: string | null;
        /** `ready`, `loading` or `error`: whether the parent's row can be shown. */
        state: string;
        label: string;
        help: string;
    }

    /** A parent's linked charges in the grid. */
    interface ChargesChip {
        /** The parent row's `tempId`: the group the chip opens and closes. */
        parentTempId: string;
        count: number;
        /** «N charges». */
        label: string;
        help: string;
        expanded: boolean;
        /** A charge of the group is not unchanged: the `•` before the word, `data-charges-modified`. */
        modified: boolean;
    }

    interface Props {
        /** The cell's HTML before the chip (the type), built and escaped by the Bulk. */
        html: string;
        charges?: ChargesChip | null;
        /** The cell's HTML after the chip («loses N»), built and escaped by the Bulk. */
        afterHtml?: string;
        wasUnder?: WasUnder | null;
    }

    let {html, charges = null, afterHtml = '', wasUnder = null}: Props = $props();
</script>

{#snippet modifiedDot()}<span class="text-lf-warning">•</span>{/snippet}

<div class="flex flex-col items-start gap-1" style="white-space:normal">
    <!-- eslint-disable-next-line svelte/no-at-html-tags -- built and escaped by the Bulk, as the cell's `html` was -->
    {@html html}
    {#if charges}
        <Button
            variant="secondary"
            size="xs"
            pill
            dense
            class="ml-1"
            label={charges.label}
            help={charges.help}
            expanded={charges.expanded}
            leading={charges.modified ? modifiedDot : undefined}
            data-tx-bulk-charges-toggle={charges.parentTempId}
            data-testid="tx-bulk-charges-toggle-{charges.parentTempId}"
            data-expanded={charges.expanded ? 'true' : 'false'}
            data-charges-count={charges.count}
            data-charges-modified={charges.modified ? 'true' : undefined}
        />
    {/if}
    {#if afterHtml}
        <!-- eslint-disable-next-line svelte/no-at-html-tags -- built and escaped by the Bulk -->
        {@html afterHtml}
    {/if}
    {#if wasUnder}
        <Button
            variant="secondary"
            size="xs"
            pill
            dense
            icon={CornerLeftUp}
            label={wasUnder.label}
            help={wasUnder.help}
            disabled={wasUnder.target === null}
            data-testid="tx-bulk-was-under"
            data-tx-bulk-was-under={wasUnder.target ?? ''}
            data-parent-id={wasUnder.parentId}
            data-parent-state={wasUnder.state}
        />
    {/if}
</div>
