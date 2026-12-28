<!--
  The «Unrealized gain» cell of a position (PN-PL of release 1.5, the Rebalancer): the server's figure, from the preview of
  the draft, in the valuation currency; the page counts nothing. «—» before an answer, and with the server's reason behind
  it when there is no figure. Muted while a newer draft waits for its answer, or while the step reads a rate; «missing
  rate» is not said then, only once the read ends without one (PN §9.10). Personal: masked in privacy mode.
-->
<script lang="ts">
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import MoneyText from './MoneyText.svelte';
    import {t} from '$lib/i18n';
    import {signTone} from '$lib/theme/toneClasses';
    import {formatExactMoneyPlain} from '../format';
    import type {FxRateReader} from '../fxRead.svelte';
    import {issueMessageKey} from '../issues';
    import type {PlannerPreview} from '../preview.svelte';
    import {getPlannerProfile, testId} from '../profile';
    import {exactSign} from '../result/model';

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();

    interface Props {
        preview: PlannerPreview | null;
        positionKey: string;
        rates?: FxRateReader | null;
    }

    let {preview, positionKey, rates = null}: Props = $props();

    const gain = $derived(preview?.positions?.find((row) => row.holding_id === positionKey)?.unrealized_gain ?? null);
    const stale = $derived((preview?.positionsStale ?? false) || (rates?.busy ?? false));
    /** A missing rate still being read, or answered about an older draft: the cell waits and gives no reason. */
    const awaitingRate = $derived(stale && gain?.kind === 'unavailable' && gain.reason === 'allocation.fx_rate_missing');
    const reason = $derived(gain?.kind === 'unavailable' && !awaitingRate ? gain.reason : null);
    const tone = $derived(gain?.kind === 'available' && !stale ? signTone(exactSign(gain.value.value) ?? 0, 'portfolio') : 'text-lf-muted');
</script>

<span class="font-mono {tone}" data-testid={testId('position-gain', profile)} data-position-key={positionKey} data-reason={reason ?? undefined} data-stale={stale ? 'true' : 'false'}>
    {#if gain?.kind === 'available'}
        <MoneyText text={formatExactMoneyPlain(gain.value, {signed: true})} currency={gain.value.currency} />
    {:else if reason}
        <ExplainLabel text="—" name={$t('common.note')} help={$t(issueMessageKey(reason, 'rebalancer'))} />
    {:else}
        —
    {/if}
</span>
