<script lang="ts">
    import Button from '$lib/components/ui/button/Button.svelte';
    import type {Snippet} from 'svelte';
    import {CARD, SECTION_TITLE} from '../ui';
    import {getPlannerProfile, domId, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        id: string;
        title: string;
        /** Shown next to the title when collapsed (e.g. the number of orders). */
        count?: number | null;
        /** R10.8: the section's explanation, the `help` of its title's toggle (R2, 67 BTN-1). */
        help?: string | null;
        open: boolean;
        ontoggle: (id: string) => void;
        /** Header actions, rendered only while open. */
        actions?: Snippet;
        children: Snippet;
    }

    let {id, title, count = null, help = null, open, ontoggle, actions, children}: Props = $props();
</script>

<section class="{CARD} scroll-mt-20" aria-labelledby={domId(`section-${id}-title`, profile)} data-testid={testId('result-section', profile)} data-section={id} data-open={open ? 'true' : 'false'}>
    <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex min-w-0 items-center gap-1">
            <h3 id={domId(`section-${id}-title`, profile)} class="min-w-0">
                <!-- A disclosure whose word is the section's title; its explanation is the button's help (R2, 67 BTN-1). -->
                <Button variant="ghost" inline wrap label={count !== null ? `${title} (${count})` : title} help={help ?? undefined} expanded={open} aria-controls={domId(`section-${id}-body`, profile)} data-testid={testId('result-section-toggle', profile)} onclick={() => ontoggle(id)}>
                    {#snippet children()}<span class={SECTION_TITLE}>{title}</span>{#if count !== null}<span class="font-normal normal-case tabular-nums">{' '}({count})</span>{/if}{/snippet}
                </Button>
            </h3>
        </div>
        {#if open && actions}
            <div class="flex flex-wrap items-center gap-2">{@render actions()}</div>
        {/if}
    </div>
    <div id={domId(`section-${id}-body`, profile)} class="mt-3" hidden={!open}>
        {#if open}{@render children()}{/if}
    </div>
</section>
