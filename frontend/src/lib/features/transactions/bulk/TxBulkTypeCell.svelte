<!--
  The Type cell of the Bulk when it carries «↰ was under #id» (66 TL-14): the cell's HTML as before (the type, the charges
  chip, «loses N»), then the jump as the standard `Button` (85 BTN-0: never a hand-written <button> in a cell's HTML).
  The click is caught by the grid in the capture phase (`captureChargeChip` reads `data-tx-bulk-was-under`), so the button
  has no handler of its own and never ticks the row.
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

    interface Props {
        /** The cell's HTML, built and escaped by the Bulk. */
        html: string;
        wasUnder: WasUnder;
    }

    let {html, wasUnder}: Props = $props();
</script>

<div class="flex flex-col items-start gap-1" style="white-space:normal">
    <!-- eslint-disable-next-line svelte/no-at-html-tags -- built and escaped by the Bulk, as the cell's `html` was -->
    {@html html}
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
</div>
