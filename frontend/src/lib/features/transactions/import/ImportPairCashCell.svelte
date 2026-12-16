<!--
  The cash cell of a converted pair in the import preview: the From and To amounts, and the implied rate (H2-4). The
  rate is the one the parse computed for the pair (`pair_rates`, DF-8h-8), compact as a table number; none when the
  parse gave none; computed from the amounts once the user changed one. The market rate is asked for when the rate's tooltip opens.
-->
<script lang="ts">
    import FxImpliedRateBadge from '$lib/features/fx/FxImpliedRateBadge.svelte';
    import type {FxConversionInfo} from '$lib/features/fx/fxConversionHelper';
    import {fxMarketKey, type FxMarketLookup} from '$lib/features/fx/fxMarketLookup';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
    import {IMPORT_PAIR_RATE_CHIP} from './pairCellHtml';

    interface Props {
        /** The From and To lines, already escaped. */
        linesHtml: string;
        from: {code: string; amount: string};
        to: {code: string; amount: string};
        /** The rate the parse computed for the pair (`parsedPairRate`); null when it gave none; undefined when a leg's
         *  amount changed after the parse: the chip then computes the rate from the amounts, exact. */
        rate: FxConversionInfo | null | undefined;
        date: string;
        rates: FxMarketLookup;
    }

    let {linesHtml, from, to, rate, date, rates}: Props = $props();

    let marketPoint = $derived(rates.point(fxMarketKey(from.code, to.code, date)));
</script>

<div class="inline-flex flex-col items-end gap-0.5" data-testid="import-tx-pair-cash">
    {@html sanitizeHtml(linesHtml)}
    <FxImpliedRateBadge {from} {to} parsed={rate} compact {marketPoint} loading={marketPoint === undefined} onopen={() => rates.request(from.code, to.code, date)} variant="pair" chipClass={IMPORT_PAIR_RATE_CHIP} testId="import-tx-pair-rate" />
</div>
