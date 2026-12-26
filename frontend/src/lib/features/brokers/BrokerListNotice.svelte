<!--
  BrokerListNotice — the Broker list could not be read, with «Retry» (BRK-2).

  `box` stands in place of a page's contents; `top` sits above what the screen still shows. `incomplete` adds the sentence
  that the figures below may be incomplete: pass it only while rows or figures that depend on the list are on screen.
  Red when the failure leaves nothing to show, amber with that sentence. A screen whose figures do not need the list, and
  only misses a choice, passes `tone="warning"` alone.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';

    interface Props {
        layout?: 'box' | 'top';
        incomplete?: boolean;
        tone?: 'danger' | 'warning';
        onretry: () => unknown;
        class?: string;
    }

    let {layout = 'top', incomplete = false, tone, onretry, class: extraClass = ''}: Props = $props();
    const shownTone = $derived(tone ?? (incomplete ? 'warning' : 'danger'));

    let retrying = $state(false);

    async function retry() {
        retrying = true;
        try {
            await onretry();
        } finally {
            retrying = false;
        }
    }
</script>

<div class={extraClass} data-testid="broker-list-failed" data-layout={layout} data-incomplete={incomplete} data-tone={shownTone}>
    <InfoBanner variant={shownTone === 'warning' ? 'warning' : 'error'} size={layout === 'box' ? 'md' : 'sm'}>
        <p>{$_('brokers.listLoadFailed')}</p>
        {#if incomplete}
            <p>{$_('brokers.listDataIncomplete')}</p>
        {/if}
        <Button label={$_('common.retry')} variant="chip" tone={shownTone} size="sm" class="mt-2" busy={retrying} onclick={() => void retry()} data-testid="broker-list-retry" />
    </InfoBanner>
</div>
