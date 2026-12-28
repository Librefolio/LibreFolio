<!--
  AssetModalProvider — the provider assignment of the asset in AssetModal: a collapsible header with the test status
  and the "No provider" switch, and the assignment form (ProviderAssignmentSection). The provider fields are bound to
  the modal; every change asks the modal to reconcile its provider context.
  Svelte 5 runes.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {Loader2} from 'lucide-svelte';
    import FoldPanel from '$lib/components/ui/display/FoldPanel.svelte';
    import ProviderAssignmentSection from './ProviderAssignmentSection.svelte';
    import type {ProviderProbeState, ProviderTestStatus} from './providerProbeState.svelte';

    interface Props {
        /** The assignment form is open. */
        expanded: boolean;
        noProvider: boolean;
        providerCode: string;
        /** The provider saved on the asset: never switched off in the choice (project 76, N3b). Empty for a new asset. */
        savedProviderCode?: string;
        /** When the saved provider was last read (ISO instant); null: never, or a new asset. */
        lastFetchAt?: string | null;
        identifier: string;
        identifierType: string;
        providerParams: Record<string, any> | null;
        providerUrl: string | null;
        probeState: ProviderProbeState;
        testStatus: ProviderTestStatus;
        saving: boolean;
        /** The provider configuration changed. */
        onreconcile: () => void;
    }

    let {expanded = $bindable(), noProvider = $bindable(), providerCode = $bindable(), savedProviderCode = '', lastFetchAt = null, identifier = $bindable(), identifierType = $bindable(), providerParams = $bindable(), providerUrl, probeState, testStatus, saving, onreconcile}: Props = $props();
</script>

<!-- Provider Assignment (collapsible) -->
<FoldPanel filled lazy locked={noProvider} title={$t('assets.provider.assignment')} toggleTestId="asset-modal-provider-header" bind:open={expanded}>
    {#snippet titleExtra()}
        <span class="contents" data-testid="asset-modal-provider-status" data-status={testStatus}>
            {#if testStatus === 'passed'}
                <span class="text-lf-success text-xs ml-1">✅</span>
            {:else if testStatus === 'failed'}
                <span class="text-lf-danger text-xs ml-1">❌</span>
            {:else if testStatus === 'testing'}
                <Loader2 size={12} class="animate-spin text-lf-muted ml-1" />
            {/if}
        </span>
    {/snippet}

    <!-- No Provider checkbox in header -->
    {#snippet aside()}
        <div class="flex items-center gap-1.5 text-xs text-lf-muted group-hover/fold:text-lf-secondary cursor-pointer">
            <input
                type="checkbox"
                id="no-provider-checkbox"
                data-testid="asset-modal-no-provider"
                checked={noProvider}
                onchange={() => {
                    noProvider = !noProvider;
                    if (noProvider) {
                        expanded = false;
                    }
                    onreconcile();
                }}
                class="rounded border-lf-input text-lf-link focus:ring-lf-focus/50"
            />
            <label for="no-provider-checkbox">{$t('assets.provider.noProvider')}</label>
        </div>
    {/snippet}

    <ProviderAssignmentSection bind:providerCode {savedProviderCode} {lastFetchAt} bind:identifier bind:identifierType bind:providerParams {providerUrl} {probeState} bind:noProvider onchange={onreconcile} disabled={saving} />
</FoldPanel>
