<!--
  BrokerListNotice — the Broker list could not be read, with «Retry» (BRK-2).

  `box` stands in place of a page's contents; `top` sits above what the screen still shows. `incomplete` adds the sentence
  that the figures below may be incomplete: pass it only while rows or figures that depend on the list are on screen.
  Red when the failure leaves nothing to show, amber with that sentence. A screen whose figures do not need the list, and
  only misses a choice, passes `tone="warning"` alone.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import RetryNotice from '$lib/components/ui/feedback/RetryNotice.svelte';

    interface Props {
        layout?: 'box' | 'top';
        incomplete?: boolean;
        tone?: 'danger' | 'warning';
        onretry: () => unknown;
        class?: string;
    }

    let {layout = 'top', incomplete = false, tone, onretry, class: extraClass = ''}: Props = $props();
    const shownTone = $derived(tone ?? (incomplete ? 'warning' : 'danger'));
</script>

<div class={extraClass} data-testid="broker-list-failed" data-layout={layout} data-incomplete={incomplete} data-tone={shownTone}>
    <RetryNotice variant={shownTone === 'warning' ? 'warning' : 'error'} size={layout === 'box' ? 'md' : 'sm'} {onretry} retryTestId="broker-list-retry">
        <p>{$_('brokers.listLoadFailed')}</p>
        {#if incomplete}
            <p>{$_('brokers.listDataIncomplete')}</p>
        {/if}
    </RetryNotice>
</div>
