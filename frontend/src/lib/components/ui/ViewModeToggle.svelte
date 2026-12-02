<!--
  ViewModeToggle — a segmented toggle of view modes, each an icon (and, when asked, a label): a `ButtonGroup` of `pressed`
  Buttons (85 BTN-2d, C2), each naming itself (long press, rest, Tab). Svelte 5 runes, colour roles.

  Without `options` it is the grid/list toggle of the /assets and /fx list pages, persisted per user in localStorage under
  `storageKey`. With `options` it toggles any set of modes (project 74: the Positions panel's «Globale / Broker»); the
  caller may then own the persistence (no `storageKey`), so that the mode is known before the first request.
  With `fitLabels` (86 ICONE, developer 02/12: «solo se il testo non entra») each label stays beside its icon while the whole
  group fits in the room its place gives it, and only the icons stay when it does not: the room and the group with its labels
  are measured (a hidden copy, no ids, inside a box of no size), never guessed from the screen's width, so a longer language
  or a larger phone decides by itself. The root publishes `data-labels="shown|hidden"`; the place must give the toggle a
  width that does not depend on it (a block, a `flex-1`, a stretched grid cell).
-->
<script lang="ts" module>
    import type {ComponentType} from 'svelte';

    export interface ViewModeOption {
        value: string;
        /** A lucide icon (a legacy class component, as `CheckMenu` and `TabBar` type it). */
        icon: ComponentType;
        /** The button's accessible name, its tooltip and, with `showLabels`, its text. */
        label: string;
        /** A longer tooltip than the label; the label when absent. */
        hint?: string;
        testId: string;
    }
</script>

<script lang="ts">
    import {LayoutGrid, List} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import {_ as t} from '$lib/i18n';
    import {getUserStorage, setUserStorage} from '$lib/utils/storage';

    interface Props {
        /** Current view mode */
        mode: string;
        /** Base key for localStorage persistence (will be user-scoped); none: the caller persists the mode itself. */
        storageKey?: string;
        /** Callback when mode changes */
        onchange?: (mode: string) => void;
        /** The modes; default: grid and list. */
        options?: ViewModeOption[];
        /** Show each option's label beside its icon, from the `sm` breakpoint up; below it the icon alone (the tooltip says it). */
        showLabels?: boolean;
        /** The height of the panel toggles beside it (`text-xs`, a 14 px icon) instead of a page header's. */
        compact?: boolean;
        /** Accessible name of the group; «View» when absent. */
        groupLabel?: string;
        /** Labels beside the icons while the group fits in its room, measured; icons alone when it does not (wins over `showLabels`). */
        fitLabels?: boolean;
        testId?: string;
    }

    let {mode = $bindable('grid'), storageKey, onchange, options, showLabels = false, compact = false, groupLabel, fitLabels = false, testId}: Props = $props();

    /** `fitLabels`: the width the place gives the toggle, and the width of the group with every label (its hidden copy). */
    let room = $state(0);
    let needed = $state(0);
    /** Before the first measure both are 0: the labels show, as without layout (a jsdom render, a first frame). */
    let labelsFit = $derived(needed <= room);

    let items = $derived<ViewModeOption[]>(
        options ?? [
            {value: 'grid', icon: LayoutGrid, label: $t('sharedResource.viewGrid'), testId: 'view-mode-grid'},
            {value: 'list', icon: List, label: $t('sharedResource.viewTable'), testId: 'view-mode-list'},
        ],
    );

    // Load the stored value on mount, when the toggle persists it itself
    $effect(() => {
        if (!storageKey) return;
        const stored = getUserStorage(storageKey, items[0]?.value ?? 'grid');
        if (items.some((item) => item.value === stored)) mode = stored;
    });

    function setMode(newMode: string) {
        mode = newMode;
        if (storageKey) setUserStorage(storageKey, newMode);
        onchange?.(newMode);
    }
</script>

{#snippet group(hideWords: boolean, live: boolean)}
    <!-- A click stays the button's own: it never reaches a clickable parent around the toggle. -->
    <ButtonGroup label={groupLabel ?? $t('sharedResource.viewMode')} data-testid={live ? testId : undefined}>
        {#each items as item (item.value)}
            <Button
                label={item.label}
                help={item.hint}
                icon={item.icon}
                display={fitLabels ? 'auto' : showLabels ? 'auto' : 'icon'}
                hideWordBelow={fitLabels ? undefined : 'sm'}
                hideWord={fitLabels ? hideWords : false}
                size={compact ? 'sm' : 'md'}
                {compact}
                pressed={mode === item.value}
                tipPosition="bottom"
                onclick={(event) => {
                    event.stopPropagation();
                    setMode(item.value);
                }}
                data-testid={live ? item.testId : undefined}
            />
        {/each}
    </ButtonGroup>
{/snippet}

{#if fitLabels}
    <div class="relative min-w-0" bind:clientWidth={room} data-labels={labelsFit ? 'shown' : 'hidden'} data-testid={testId ? `${testId}-room` : undefined}>
        {@render group(!labelsFit, true)}
        <!-- The group with every label, never seen nor reached: what it would take. A box of no size holds it, so it never widens the page. -->
        <div class="pointer-events-none invisible absolute left-0 top-0 h-0 w-0 overflow-hidden" aria-hidden="true" inert>
            <div class="w-max" bind:clientWidth={needed}>
                {@render group(false, false)}
            </div>
        </div>
    </div>
{:else}
    {@render group(false, true)}
{/if}
