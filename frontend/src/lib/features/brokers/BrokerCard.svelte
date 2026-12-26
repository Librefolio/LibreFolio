<script lang="ts">
    /**
     * BrokerCard - Display a broker with cash balances and quick actions
     */
    import {_} from '$lib/i18n';
    import {uiLocaleStore} from '$lib/stores/app/uiLocale';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
    import {Crown, ExternalLink, Eye, Pencil, Share2, Trash2, Wallet} from 'lucide-svelte';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {signTone} from '$lib/theme/toneClasses';
    import {safeDecimal} from '$lib/types/common';

    type BrokerBreakdownCard = {
        broker_id: number;
        net_worth: {code: string; amount: number | string};
        gain_loss: {code: string; amount: number | string};
        gain_loss_percent: string;
        cash_balances?: Array<{code: string; amount: number | string}>;
    };

    interface Props {
        broker: {
            id: number;
            name: string;
            description?: string | null;
            portal_url?: string | null;
            portal_icon_url?: string | null;
            icon_url?: string | null;
            default_import_plugin?: string | null;
            allow_cash_overdraft: boolean;
            allow_asset_shorting: boolean;
            is_active?: boolean;
            user_role?: string | null;
            user_share_percentage?: number | string | null;
        };
        /** This broker's entry of the report. The report has one for an empty broker too: without it nothing is known, and the card writes «—», never zero. */
        summary?: BrokerBreakdownCard | null;
        assetCount?: number;
        targetCurrency?: string;
        onedit?: (data: {id: number}) => void;
        ondelete?: (data: {id: number; name: string}) => void;
        onshare?: (data: {id: number}) => void;
    }

    let {broker, summary = null, assetCount = 0, targetCurrency = 'EUR', onedit, ondelete, onshare}: Props = $props();

    /** An amount the report sends as a decimal string; an unreadable one counts as zero. */
    function toNumber(value: number | string | null | undefined): number {
        return safeDecimal(value) ?? 0;
    }

    function handleEdit(event: MouseEvent) {
        event.preventDefault();
        event.stopPropagation();
        onedit?.({id: broker.id});
    }

    function handleDelete(event: MouseEvent) {
        event.preventDefault();
        event.stopPropagation();
        ondelete?.({id: broker.id, name: broker.name});
    }

    function handleShare(event: MouseEvent) {
        event.preventDefault();
        event.stopPropagation();
        onshare?.({id: broker.id});
    }

    function handleOpenPortal(event: MouseEvent) {
        event.preventDefault();
        event.stopPropagation();
        if (broker.portal_url) window.open(broker.portal_url, '_blank', 'noopener,noreferrer');
    }
</script>

<a
    href="/brokers/{broker.id}"
    class="flex flex-col h-full w-full text-left bg-lf-card text-lf-primary rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle overflow-hidden cursor-pointer
           transition-all duration-200 hover:shadow-lg hover:border-lf-link/30 hover:bg-lf-selected/50
           focus:outline-none focus:ring-2 focus:ring-lf-focus focus:ring-offset-2"
    class:opacity-60={broker.is_active === false}
    data-testid="broker-card-{broker.id}"
>
    <!-- Header -->
    <div class="p-4 border-b border-lf-subtle">
        <div class="flex items-start justify-between">
            <div class="flex items-center gap-3 flex-1 min-w-0">
                <!-- Broker Icon -->
                <BrokerIcon brokerId={broker.id} altText={broker.name} iconUrl={broker.icon_url} pluginCode={broker.default_import_plugin} portalIconUrl={broker.portal_icon_url} size="md" />

                <div class="min-w-0">
                    <div class="flex items-center gap-2">
                        {#if broker.user_role}
                            <span
                                class="inline-flex items-center justify-center w-5 h-5 rounded-full flex-shrink-0
                                {broker.user_role === 'OWNER' ? 'bg-lf-warning-soft text-lf-warning-on-soft' : broker.user_role === 'EDITOR' ? 'bg-lf-info-soft text-lf-info-on-soft' : 'bg-lf-neutral text-lf-secondary'}"
                                title={$_(broker.user_role === 'OWNER' ? 'brokers.sharing.roleOwnerShort' : broker.user_role === 'EDITOR' ? 'brokers.sharing.roleEditorShort' : 'brokers.sharing.roleViewerShort')}
                            >
                                {#if broker.user_role === 'OWNER'}<Crown size={11} />{:else if broker.user_role === 'EDITOR'}<Pencil size={11} />{:else}<Eye size={11} />{/if}
                            </span>
                        {/if}
                        <h3 use:scrollOnOverflow class="{overflowScrollTextClass} text-lg font-semibold text-lf-primary" title={broker.name}>{broker.name}</h3>
                    </div>
                    {#if broker.description}
                        <p class="text-sm text-lf-muted mt-0.5 line-clamp-1">{broker.description}</p>
                    {/if}
                </div>
            </div>

            <!-- Actions -->
            <div class="flex items-center space-x-1 ml-2">
                <Button label={$_('brokers.sharing.title')} icon={Share2} display="icon" variant="ghost" onclick={handleShare} data-testid="broker-share-{broker.id}" />
                <Button label={$_('common.edit')} icon={Pencil} display="icon" variant="ghost" onclick={handleEdit} data-testid="broker-edit-{broker.id}" />
                <Button label={$_('common.delete')} icon={Trash2} display="icon" variant="danger" onclick={handleDelete} data-testid="broker-delete-{broker.id}" />
                {#if broker.portal_url}
                    <Button label={$_('brokers.openPortal')} icon={ExternalLink} display="icon" variant="ghost" onclick={handleOpenPortal} data-testid="broker-portal-{broker.id}" />
                {:else}
                    <span class="p-2 text-lf-muted rounded-lg" aria-hidden="true">
                        <ExternalLink size={16} />
                    </span>
                {/if}
            </div>
        </div>
    </div>

    <!-- Cash Balances: the body takes the room the grid cell gives, so the footer ends on the card's bottom edge (81 U24) -->
    <div class="p-4 flex-1" data-testid="broker-card-body-{broker.id}">
        <div class="space-y-1.5 mb-4 text-sm">
            <div class="flex items-center justify-between gap-3">
                <span class="text-lf-muted">{$_('brokers.nav')}</span>
                <span class="font-medium text-lf-primary">
                    {#if summary}
                        <CurrencyAmount amount={toNumber(summary.net_worth.amount)} code={summary.net_worth.code} />
                    {:else}
                        —
                    {/if}
                </span>
            </div>
            <div class="flex items-center justify-between gap-3">
                <span class="text-lf-muted">{$_('brokers.gainLoss')}</span>
                <span class="font-medium {signTone(summary ? toNumber(summary.gain_loss.amount) : 0, 'brokerCard')}">
                    {#if summary}
                        <CurrencyAmount amount={toNumber(summary.gain_loss.amount)} code={targetCurrency} options={{showSign: true}} />
                        <span class="ml-1 text-xs">({formatPercent(toNumber(summary.gain_loss_percent), {scale: 100, signed: false, locale: $uiLocaleStore})})</span>
                    {:else}
                        <span class="text-lf-primary">—</span>
                    {/if}
                </span>
            </div>
        </div>

        <div class="flex items-center space-x-2 text-sm text-lf-muted mb-3">
            <Wallet size={16} />
            <span>{$_('brokers.cashBalances')}</span>
        </div>

        {#if !summary}
            <p class="text-sm text-lf-primary">—</p>
        {:else if summary.cash_balances && summary.cash_balances.length > 0}
            <div class="flex flex-wrap gap-2">
                {#each [...summary.cash_balances].sort((a, b) => toNumber(b.amount) - toNumber(a.amount)) as balance}
                    <span class="inline-flex items-center px-3 py-1.5 bg-lf-panel rounded-lg text-sm font-medium text-lf-primary" data-testid="broker-card-cash-{broker.id}" data-currency={balance.code}>
                        <!-- One piece of the flex chip: as pieces of its row, the amount and its currency lose their spaces. -->
                        <span class="whitespace-nowrap"><CurrencyAmount amount={toNumber(balance.amount)} code={balance.code} /></span>
                    </span>
                {/each}
            </div>
        {:else}
            <p class="text-sm text-lf-muted italic" data-testid="broker-card-no-cash-{broker.id}">{$_('brokers.noCashBalances')}</p>
        {/if}
    </div>

    <!-- Footer Stats -->
    <div class="px-4 py-3 bg-lf-panel border-t border-lf-subtle flex items-center justify-between text-xs text-lf-muted" data-testid="broker-card-footer-{broker.id}">
        <span>
            {$_('brokers.assets', {values: {n: summary ? assetCount : '—'}})}
        </span>
        <span>
            {$_('brokers.currencies', {values: {n: summary ? (summary.cash_balances?.length ?? 0) : '—'}})}
        </span>
    </div>
</a>
