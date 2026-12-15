<script lang="ts">
    import {_} from '$lib/i18n';
    import {Share2} from 'lucide-svelte';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';

    interface Props {
        broker: {
            id: number;
            name: string;
            icon_url?: string | null;
        };
        onshare?: (data: {id: number}) => void;
    }

    let {broker, onshare}: Props = $props();

    function handleShare(event: MouseEvent) {
        event.stopPropagation();
        onshare?.({id: broker.id});
    }
</script>

<div class="w-full bg-lf-card text-lf-primary rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle overflow-hidden" data-testid="broker-discovery-card-{broker.id}">
    <div class="p-4 flex items-center justify-between gap-3">
        <div class="flex items-center gap-3 min-w-0">
            <BrokerIcon brokerId={broker.id} altText={broker.name} iconUrl={broker.icon_url} size="md" />
            <h3 use:scrollOnOverflow class="{overflowScrollTextClass} text-lg font-semibold text-lf-primary" title={broker.name}>{broker.name}</h3>
        </div>

        <Button label={$_('brokers.sharing.title')} icon={Share2} display="icon" variant="ghost" class="shrink-0" onclick={handleShare} data-testid="broker-share-{broker.id}" />
    </div>
</div>
