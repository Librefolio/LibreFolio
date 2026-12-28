<!--
  A panel that starts closed: a title line with a chevron, and a body that opens under it.

  Used for the settings an administrator rarely needs (the space limit under the Files page's space bar, the automatic
  clean-up of the backups). It is a native `<details>`: the keyboard and assistive technology work as they should, and
  the body stays mounted while closed, so what was typed in it is kept.

  An optional `count` sits at the right end of the title line, small and muted: how many choices inside are on («1 of 6»),
  readable without opening the panel.

  An optional `control` (a switch for everything inside) sits at the right end of the title line too, after the count. It is
  beside the line and not inside it: a control inside a `<summary>` is not reachable on its own, and a folded `<details>`
  hides everything else it holds.

  `filled` is the look of the asset form's sections: a filled title line and a chevron that swaps instead of turning.
  The optional props below came with them; each is off by default.
  - `lazy`: the body is mounted only while open.
  - `locked`: the title line does not open the panel; a dash stands where the chevron was (filled only).
  - `titleExtra`: after the title, a mark of the panel's state (filled only).
  - `aside`: a switch at the right end, *inside* the filled title line, where the form has it: its clicks and keys stop
    there, so they never fold the panel. `control`, beside the line, is the one to prefer for a new panel.

  Published state: `data-open` (`true|false`) on the root, which carries `testId`; the count, when given, is
  `{testId}-count`. A filled panel also publishes `data-expanded` on the root and on the title line, whose test id is
  `toggleTestId`.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {ChevronDown, ChevronRight, Minus} from 'lucide-svelte';

    interface Props {
        /** The title line, already translated. */
        title: string;
        /** A short text at the right end of the title line, already translated («1 of 6»). Nothing is drawn when empty. */
        count?: string;
        testId?: string;
        /** Open when mounted (default: closed). */
        open?: boolean;
        /** A control at the right end of the title line, outside it. */
        control?: Snippet;
        /** The filled title line of the asset form's sections. */
        filled?: boolean;
        /** Test id of the title line (default `{testId}-toggle`). */
        toggleTestId?: string;
        /** Mount the body only while the panel is open (default: it stays mounted). */
        lazy?: boolean;
        /** The title line does not open the panel (filled only). */
        locked?: boolean;
        /** After the title, inside its group (filled only). */
        titleExtra?: Snippet;
        /** At the right end, inside the title line (filled only). */
        aside?: Snippet;
        children: Snippet;
    }

    let {title, count, testId, open = $bindable(false), control, filled = false, toggleTestId, lazy = false, locked = false, titleExtra, aside, children}: Props = $props();

    /** The panel opens from state, not from the browser's own toggle, so that `locked` can refuse. */
    function toggleFromTitle(event: MouseEvent) {
        event.preventDefault();
        if (!locked) open = !open;
    }

    /** A click in the `aside` is its own: it must not reach the title line, nor open the `<details>` by itself. */
    function keepInAside(event: MouseEvent) {
        event.stopPropagation();
        // Between two controls the click would be the summary's: a control or its label keeps its own action.
        if (!(event.target as Element).closest('input, label, button, a, select, textarea')) event.preventDefault();
    }
</script>

{#snippet fold()}
    <details class="group rounded-lg border border-lf-subtle" data-testid={testId} data-open={open ? 'true' : 'false'} bind:open>
        <summary
            class="flex cursor-pointer list-none items-center gap-2 rounded-lg py-2 pl-3 text-sm font-medium text-lf-secondary hover:bg-lf-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lf-focus [&::-webkit-details-marker]:hidden {control
                ? 'pr-[4.5rem]'
                : 'pr-3'}"
            data-testid={toggleTestId ?? (testId ? `${testId}-toggle` : undefined)}
        >
            <ChevronRight class="shrink-0 transition-transform group-open:rotate-90" size={16} aria-hidden="true" />
            {title}
            {#if count}
                <span class="ml-auto whitespace-nowrap text-xs font-normal tabular-nums text-lf-muted" data-testid={testId ? `${testId}-count` : undefined}>{count}</span>
            {/if}
        </summary>
        <div class="space-y-3 border-t border-lf-subtle px-3 py-3">
            {#if !lazy || open}
                {@render children()}
            {/if}
        </div>
    </details>
{/snippet}

{#snippet filledFold()}
    <details class="border border-lf-subtle rounded-lg" data-testid={testId} data-open={open ? 'true' : 'false'} data-expanded={open} bind:open>
        <!-- svelte-ignore a11y_no_redundant_roles (these title lines have always published role=button, and browsers do not announce a <summary>'s own role alike) -->
        <summary
            class="w-full flex items-center justify-between px-4 py-2.5 text-sm font-medium text-lf-secondary bg-lf-panel transition-colors select-none list-none [&::-webkit-details-marker]:hidden {locked ? '' : 'group/fold hover:bg-lf-panel-hover cursor-pointer'}"
            role="button"
            tabindex="0"
            aria-expanded={open && !locked}
            data-testid={toggleTestId ?? (testId ? `${testId}-toggle` : undefined)}
            data-expanded={open}
            onclick={toggleFromTitle}
        >
            <div class="flex items-center gap-2">
                {#if locked}
                    <Minus size={16} class="text-lf-muted" />
                {:else if open}
                    <ChevronDown size={16} />
                {:else}
                    <ChevronRight size={16} />
                {/if}
                <span>{title}</span>
                {@render titleExtra?.()}
            </div>
            {#if aside}
                <!-- svelte-ignore a11y_no_static_element_interactions, a11y_click_events_have_key_events -->
                <div onclick={keepInAside} onkeydown={(e) => e.stopPropagation()}>{@render aside()}</div>
            {/if}
        </summary>

        {#if !locked && (!lazy || open)}
            <div class="px-4 py-3 border-t border-lf-subtle">
                {@render children()}
            </div>
        {/if}
    </details>
{/snippet}

{#if filled}
    {@render filledFold()}
{:else if control}
    <div class="relative">
        {@render fold()}
        <div class="absolute right-3 top-1.5 flex h-6 items-center">{@render control()}</div>
    </div>
{:else}
    {@render fold()}
{/if}
