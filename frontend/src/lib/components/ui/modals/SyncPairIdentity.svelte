<!--
  SyncPairIdentity — what an FX result row is about: the pair, each currency with its flag.
-->
<script lang="ts">
    import {ArrowLeftRight} from 'lucide-svelte';
    import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';

    interface Props {
        /** The pair's slug, `BASE-QUOTE`. */
        pair: string;
    }

    let {pair}: Props = $props();

    const pairBase = $derived(pair.split('-')[0] ?? '');
    const pairQuote = $derived(pair.split('-')[1] ?? '');
</script>

<span class="inline-flex items-center gap-0.5 whitespace-nowrap">
    <span class="emoji-flag">{getCurrencyInfo(pairBase).flag_emoji}</span>
    {pairBase}
    <ArrowLeftRight size={10} class="shrink-0 text-lf-muted" />
    <span class="emoji-flag">{getCurrencyInfo(pairQuote).flag_emoji}</span>
    {pairQuote}
</span>
