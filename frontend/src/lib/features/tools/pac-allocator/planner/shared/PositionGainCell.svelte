<!--
  The «Unrealized gain» cell of a position (PN-PL of release 1.5, the Rebalancer): the server's figure, from the preview of
  the draft, in the valuation currency; the page counts nothing. «—» before an answer, and with the server's reason behind
  it when there is no figure. Muted while a newer draft waits for its answer. Personal: masked in privacy mode.
-->
<script lang="ts">
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import {t} from '$lib/i18n';
    import {signTone} from '$lib/theme/toneClasses';
    import {formatExactMoneyPlain} from '../format';
    import {issueMessageKey} from '../issues';
    import type {PlannerPreview} from '../preview.svelte';
    import {getPlannerProfile, testId} from '../profile';
    import {exactSign} from '../result/model';

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();

    interface Props {
        preview: PlannerPreview | null;
        positionKey: string;
    }

    let {preview, positionKey}: Props = $props();

    const gain = $derived(preview?.positions?.find((row) => row.holding_id === positionKey)?.unrealized_gain ?? null);
    const stale = $derived(preview?.positionsStale ?? false);
    const tone = $derived(gain?.kind === 'available' && !stale ? signTone(exactSign(gain.value.value) ?? 0, 'portfolio') : 'text-lf-muted');
</script>

<span class="whitespace-nowrap font-mono {tone}" data-testid={testId('position-gain', profile)} data-position-key={positionKey} data-reason={gain?.kind === 'unavailable' ? gain.reason : undefined} data-stale={stale ? 'true' : 'false'}>
    {#if gain?.kind === 'available'}
        {formatExactMoneyPlain(gain.value, {signed: true})}
    {:else if gain}
        <ExplainLabel text="—" name={$t('common.note')} help={$t(issueMessageKey(gain.reason, 'rebalancer'))} />
    {:else}
        —
    {/if}
</span>
