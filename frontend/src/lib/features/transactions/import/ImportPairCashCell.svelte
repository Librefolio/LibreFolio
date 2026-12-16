<!--
  The cash cell of a converted pair in the import preview: the From and To amounts, and the implied rate (H2-4). The
  market rate is asked for when the rate's tooltip opens.
-->
<script lang="ts">
    import FxImpliedRateBadge from '$lib/features/fx/FxImpliedRateBadge.svelte';
    import {fxMarketKey, type FxMarketLookup} from '$lib/features/fx/fxMarketLookup';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
    import {IMPORT_PAIR_RATE_CHIP} from './pairCellHtml';

    interface Props {
        /** The From and To lines, already escaped. */
        linesHtml: string;
        from: {code: string; amount: number};
        to: {code: string; amount: number};
        date: string;
        rates: FxMarketLookup;
    }

    let {linesHtml, from, to, date, rates}: Props = $props();

    let marketPoint = $derived(rates.point(fxMarketKey(from.code, to.code, date)));
</script>

<div class="inline-flex flex-col items-end gap-0.5" data-testid="import-tx-pair-cash">
    {@html sanitizeHtml(linesHtml)}
    <FxImpliedRateBadge {from} {to} {marketPoint} loading={marketPoint === undefined} onopen={() => rates.request(from.code, to.code, date)} variant="pair" chipClass={IMPORT_PAIR_RATE_CHIP} testId="import-tx-pair-rate" />
</div>
