<script lang="ts">
    /** An `OidcNotice` as a banner: the reason, the remedy, the link to open again and a control under them when there is one. */
    import type {Snippet} from 'svelte';
    import {_} from '$lib/i18n';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import type {OidcNotice} from './oidcErrors';
    import ReasonRemedy from './ReasonRemedy.svelte';

    interface Props {
        notice: OidcNotice;
        /** The provider's name, for `{provider}`. */
        provider: string;
        /** The address to open instead, for `{address}`. */
        address?: string;
        testId: string;
        /** What happened, for the tests: a code, never the text. */
        code?: string;
        children?: Snippet;
    }

    let {notice, provider, address = '', testId, code, children}: Props = $props();

    const values = $derived(address ? {provider, address} : {provider});
</script>

<div data-code={code} data-testid={testId}>
    <InfoBanner size="md" variant={notice.tone}>
        <ReasonRemedy reason={$_(notice.reason, {values})} remedy={notice.remedy ? $_(notice.remedy, {values}) : undefined} />
        {#if notice.again}<p class="pt-1 break-words">{$_(notice.again)}</p>{/if}
        {#if children}
            <div class="pt-2">{@render children()}</div>
        {/if}
    </InfoBanner>
</div>
