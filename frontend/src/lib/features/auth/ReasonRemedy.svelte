<script lang="ts">
    /**
     * A notice says two things, always in this order: why, then what to do, on a line of its own.
     *
     * Inside a banner it takes the banner's colour and size. On its own (`plain`) it is the small text under a control:
     * under a button that is off, for example.
     */
    interface Props {
        reason: string;
        /** Absent when `reason` says both. */
        remedy?: string;
        plain?: boolean;
    }

    let {reason, remedy, plain = false}: Props = $props();
</script>

{#if plain}
    <div class="space-y-0.5 text-xs break-words" data-testid="reason-remedy">
        <p class="text-lf-secondary">{reason}</p>
        {#if remedy}<p class="text-lf-muted">{remedy}</p>{/if}
    </div>
{:else}
    <div class="space-y-1 break-words" data-testid="reason-remedy">
        <p class={remedy ? 'font-medium' : ''}>{reason}</p>
        {#if remedy}<p>{remedy}</p>{/if}
    </div>
{/if}
