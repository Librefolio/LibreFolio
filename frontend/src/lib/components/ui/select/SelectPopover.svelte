<!--
  SelectPopover — the dropdown shell of the select family's panels (`AssetPickerPanel`, `CheckMenu`),
  and of any menu that should open, close and look like them. Moved from the Asset Global lab
  (`risk/LabPopover.svelte`), where it served the selection card's menus, unchanged.

  The trigger lives inside the same root as the panel, and the outside press is measured against
  that root. A listener that only knows the panel closes it on the press that lands on the trigger,
  and the click that follows opens it again: the menu could not be closed from the button that
  opened it.

  It closes on a **completed click** outside — not on the press. Closing on `pointerdown` removed
  the panel between the press and the release: the page got shorter and scrolled back, the release
  landed on whatever slid under the pointer, and no click reached the button that was pressed.
  Moving from one open filter menu to the other took two presses (F-6, `risk-lab.spec.ts`). A click
  whose press began inside the panel — a text selection dragged out of the search box — is not an
  outside click either.

  It also closes on Escape, and through the `close` the content receives. By default it opens under
  the trigger, and moves to the trigger's right edge when it would cross the viewport's; where it fits
  neither side (a phone), it slides to stay inside the screen (`hangingPanelPlace`). With a
  `placement`, it is placed in viewport coordinates instead (`dropdownPlacement`): on the side with
  room, at least `minWidth` wide (and `readableWidth` from 640 px of viewport), inside the screen on a phone, and out
  of any clipping container; a panel of another size gives its own room, margin and height bounds (`AssetEventPicker`).
-->
<script lang="ts">
    import type {Snippet} from 'svelte';

    import {followViewport} from '$lib/utils/layout/anchoredPanel';
    import {dropdownPlacement, hangingPanelPlace, type DropdownPlacementOptions} from './assetPicker';

    interface Props {
        open?: boolean;
        trigger: Snippet<[{open: boolean; toggle: () => void}]>;
        children: Snippet<[{close: () => void}]>;
        panelClass?: string;
        testId?: string;
        /** Classes of the root, which holds the trigger and the panel. */
        rootClass?: string;
        /** Viewport placement, as `SearchSelect` places its dropdown. Without it, the panel hangs under the trigger. */
        placement?: DropdownPlacementOptions;
    }

    let {open = $bindable(false), trigger, children, panelClass = '', testId, rootClass = 'relative inline-flex', placement}: Props = $props();

    let root = $state<HTMLDivElement>();
    let panel = $state<HTMLDivElement>();
    let hang = $state<'start' | 'end' | number>('start');
    let fixedStyle = $state('');
    /** Where the press that the next click completes began: inside this popover, or not. */
    let pressStartedInside = false;

    function toggle(): void {
        open = !open;
    }

    function close(): void {
        open = false;
    }

    $effect(() => {
        if (!open || !panel || !root || placement) {
            hang = 'start';
            return;
        }
        // The layout viewport: on a phone `innerWidth` can grow with a panel that hangs past the edge.
        hang = hangingPanelPlace(root.getBoundingClientRect(), panel.getBoundingClientRect().width, document.documentElement.clientWidth || window.innerWidth);
    });

    function place(): void {
        if (!placement || !root) return;
        const where = dropdownPlacement(root.getBoundingClientRect(), {width: window.innerWidth, height: window.innerHeight}, placement);
        const vertical = where.side === 'bottom' ? `top:${where.top}px` : `bottom:${where.bottom}px`;
        fixedStyle = `position:fixed; ${vertical}; left:${where.left}px; width:${where.width}px; max-height:${where.maxHeight}px; z-index:9999;`;
    }

    /** A placed panel follows its trigger while the page scrolls or the window resizes. */
    $effect(() => {
        if (!open || !placement) return;
        place();
        return followViewport(place);
    });

    function handlePointerDown(event: PointerEvent): void {
        pressStartedInside = !!root && root.contains(event.target as Node);
    }

    /**
     * Captured, so it runs before the target's own handler and a `stopPropagation`
     * there cannot hide the click from an open menu. A click made from the keyboard
     * (`detail` 0) completes no press, so the press flag does not apply to it.
     */
    function handleClick(event: MouseEvent): void {
        const startedInside = event.detail !== 0 && pressStartedInside;
        pressStartedInside = false;
        if (!open || !root || startedInside) return;
        if (!root.contains(event.target as Node)) open = false;
    }

    function handleKeydown(event: KeyboardEvent): void {
        if (open && event.key === 'Escape') open = false;
    }
</script>

<svelte:window onpointerdowncapture={handlePointerDown} onclickcapture={handleClick} onkeydown={handleKeydown} />

<div class={rootClass} bind:this={root}>
    {@render trigger({open, toggle})}
    {#if open}
        {#if placement}
            <div bind:this={panel} class="flex flex-col overflow-hidden rounded-lg border border-lf-raised bg-lf-card text-lf-primary shadow-lg shadow-lf-shadow {panelClass}" style={fixedStyle} data-testid={testId}>
                {@render children({close})}
            </div>
        {:else}
            <div
                bind:this={panel}
                class="absolute top-full z-40 mt-1 max-w-[calc(100vw-1rem)] rounded-lg border border-lf-raised bg-lf-card text-lf-primary shadow-lg shadow-lf-shadow {hang === 'end' ? 'right-0' : 'left-0'} {panelClass}"
                style={typeof hang === 'number' ? `left:${hang}px` : undefined}
                data-testid={testId}
            >
                {@render children({close})}
            </div>
        {/if}
    {/if}
</div>
