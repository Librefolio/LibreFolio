<!--
  SignalStyleEditor — Reusable signal line style editor.

  Features:
  - Color picker
  - SVG line preview button (opens popover)
  - Popover with: marker grids (start/end), line type selector, line width selector
  - Optional `simplified` mode: hides marker grids (for MeasurePanel)

  Used by: ChartSignalsSection, MeasurePanel.
  85 BTN-8: the preview is a `Button` (its name the setting it opens); the choices are radios in named radiogroups,
  each named in the user's language (a control of its own kind: not counted by the button gate, C11).
  Uses Svelte 5 runes.
-->
<script lang="ts">
    import {onDestroy} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {debounce} from '$lib/utils/core/debounce';
    import {dismissOnOutsideClick, followViewport, placeAgainst} from '$lib/utils/layout/anchoredPanel';
    import type {MarkerType, SignalStyle} from '$lib/features/signals';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** The style as it is shown: the caller converts a saved colour first (`signalColour.ts`); measure and role colours come as they are. */
        style: SignalStyle;
        onstylechange: (key: keyof SignalStyle, value: any) => void;
        /** Hide marker grids (start/end) — used for measure signals */
        simplified?: boolean;
        /** Hide the lineType selector — for signals where lineType is zone-driven (e.g. RSI) */
        hideLineType?: boolean;
        /** Hide the line width selector — useful for bar-only components. */
        hideWidth?: boolean;
    }

    let {style, onstylechange, simplified = false, hideLineType = false, hideWidth = false}: Props = $props();

    // =========================================================================
    // Constants
    // =========================================================================

    const LINE_TYPES: ('solid' | 'dashed' | 'dotted')[] = ['solid', 'dashed', 'dotted'];
    const MARKER_OPTIONS: (MarkerType | null)[] = [null, 'arrow', 'circle', 'diamond', 'rect', 'pin'];
    const MARKER_SYMBOLS_START: Record<string, string> = {arrow: '◁', circle: '●', diamond: '◆', rect: '■', pin: '📍'};
    const MARKER_SYMBOLS_END: Record<string, string> = {arrow: '▷', circle: '●', diamond: '◆', rect: '■', pin: '📍'};

    // =========================================================================
    // State
    // =========================================================================

    let popoverOpen = $state(false);

    function togglePopover() {
        popoverOpen = !popoverOpen;
    }

    function closePopover() {
        popoverOpen = false;
    }

    let previewBox: HTMLDivElement | undefined = $state();
    let popoverEl: HTMLDivElement | undefined = $state();
    /** The popover's offset inside the preview's box, from the placement engine; empty until it is measured. */
    let popoverStyle = $state('');

    /**
     * The placement engine (FS-P3): centred over the preview, 4 px above it, never closer than 8 px to a side edge of
     * the viewport. Still `absolute` inside the preview's box, so it scrolls with the page; the engine's viewport
     * position is turned into an offset from that box. Before the first measure the CSS classes draw the same place.
     */
    function placePopover(): void {
        if (!previewBox || !popoverEl) return;
        const placed = placeAgainst(previewBox, popoverEl, {side: 'top', flip: 'none', align: 'center', gap: 4, margin: 8});
        const box = previewBox.getBoundingClientRect();
        const left = placed.left - box.left - previewBox.clientLeft;
        const top = placed.top - box.top - previewBox.clientTop;
        popoverStyle = `left: ${left}px; top: ${top}px; bottom: auto; margin: 0; translate: none;`;
    }

    $effect(() => {
        if (!popoverOpen || !popoverEl) {
            popoverStyle = '';
            return;
        }
        placePopover();
        return followViewport(placePopover);
    });

    // A click outside the popover closes it and goes no further, the preview's included: what its full-screen backdrop
    // did (FS-P3).
    $effect(() => {
        if (!popoverOpen) return;
        return dismissOnOutsideClick((el) => !!popoverEl?.contains(el), closePopover);
    });

    /** While the picker is dragged: the last colour, once it stops for 100 ms. */
    const sendColor = debounce((value: string) => onstylechange('color', value), 100);
    // Closing the editor keeps the colour still waiting.
    onDestroy(sendColor.flush);

    function handleColorInput(e: Event) {
        sendColor((e.currentTarget as HTMLInputElement).value);
    }

    /** The picker's own confirmation: at once, in place of the one waiting. */
    function handleColorChange(e: Event) {
        sendColor.cancel();
        onstylechange('color', (e.currentTarget as HTMLInputElement).value);
    }
</script>

<svelte:window
    onkeydown={(event) => {
        if (event.key === 'Escape') closePopover();
    }}
/>

<div class="flex items-center gap-1.5">
    <input class="w-6 h-6 p-0 border border-lf-subtle rounded cursor-pointer shrink-0" onchange={handleColorChange} oninput={handleColorInput} title={$t('chartSettings.style.color')} type="color" value={style.color} />
    {#if !simplified || !hideLineType || !hideWidth}
        <div bind:this={previewBox} class="flex-1 relative min-w-[50px]">
            <Button label={$t(hideLineType ? 'chartSettings.style.width' : 'chartSettings.style.lineType')} variant="ghost" size="sm" class="h-7 w-full" aria-expanded={popoverOpen} onclick={togglePopover}>
                <svg class="absolute inset-0" height="24" width="100%" aria-hidden="true">
                    {#if hideLineType}
                        <line stroke={style.color} stroke-width={style.lineWidth} x1="2%" x2="98%" y1="14" y2="14" />
                    {:else}
                        <line stroke={style.color} stroke-dasharray={style.lineType === 'dashed' ? '8,4' : style.lineType === 'dotted' ? '2,4' : 'none'} stroke-width={style.lineWidth} x1="2%" x2="98%" y1="14" y2="14" />
                    {/if}
                </svg>
            </Button>

            <!-- Style popover -->
            {#if popoverOpen}
                <!-- svelte-ignore a11y_no_static_element_interactions -->
                <!-- svelte-ignore a11y_click_events_have_key_events -->
                <div
                    bind:this={popoverEl}
                    style={popoverStyle}
                    class="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 z-50
                    bg-lf-card border border-lf-raised
                    rounded-lg shadow-lg shadow-lf-shadow p-3 w-max"
                    data-testid="signal-style-popover"
                    onclick={(e) => e.stopPropagation()}
                >
                    <div class="flex items-center gap-4">
                        {#if !simplified}
                            <!-- Start marker grid -->
                            <div class="flex flex-col items-center">
                                <span class="text-[9px] text-lf-muted uppercase block mb-1.5" aria-hidden="true">{$t('common.start')}</span>
                                <div class="grid grid-cols-2 gap-1.5" role="radiogroup" aria-label={$t('chartSettings.style.markerStart')}>
                                    {#each MARKER_OPTIONS as mk}
                                        <button
                                            type="button"
                                            role="radio"
                                            aria-checked={style.markerStart === mk}
                                            aria-label={$t(`chartSettings.style.marker.${mk ?? 'none'}`)}
                                            class="w-8 h-8 flex items-center justify-center rounded border transition-colors
                                            {style.markerStart === mk ? 'border-lf-checked bg-lf-selected' : 'border-lf-subtle hover:border-lf-input'}"
                                            onclick={() => onstylechange('markerStart', mk)}
                                        >
                                            {#if mk === null}<span class="text-[10px] {style.markerStart === mk ? 'text-lf-secondary' : 'text-lf-muted'}">✕</span>
                                            {:else}<span style="color: {style.color}" class="text-sm leading-none">{MARKER_SYMBOLS_START[mk]}</span>{/if}
                                        </button>
                                    {/each}
                                </div>
                            </div>
                        {/if}
                        <!-- Line type + Width -->
                        {#if !hideLineType || !hideWidth}
                            <div class="flex flex-col items-center {simplified ? '' : 'border-x border-lf-subtle px-4'}">
                                {#if !hideLineType}
                                    <span class="text-[9px] text-lf-muted uppercase block mb-1.5">{$t('chartSettings.style.lineType')}</span>
                                    <div class="flex gap-1.5 {hideWidth ? '' : 'mb-3'}" role="radiogroup" aria-label={$t('chartSettings.style.lineType')}>
                                        {#each LINE_TYPES as lt}
                                            <button
                                                type="button"
                                                role="radio"
                                                aria-checked={style.lineType === lt}
                                                aria-label={$t(`chartSettings.style.line.${lt}`)}
                                                class="w-10 h-6 flex items-center justify-center rounded border transition-colors
                                                    {style.lineType === lt ? 'border-lf-checked bg-lf-selected' : 'border-lf-subtle hover:border-lf-input'}"
                                                onclick={() => onstylechange('lineType', lt)}
                                            >
                                                <svg width="32" height="6">
                                                    <line x1="2" y1="3" x2="30" y2="3" stroke={style.color} stroke-width="2" stroke-dasharray={lt === 'dashed' ? '5,3' : lt === 'dotted' ? '2,3' : 'none'} />
                                                </svg>
                                            </button>
                                        {/each}
                                    </div>
                                {/if}
                                {#if !hideWidth}
                                    <span class="text-[9px] text-lf-muted uppercase block mb-1.5">{$t('chartSettings.style.width')}</span>
                                    <div class="flex gap-1.5" role="radiogroup" aria-label={$t('chartSettings.style.width')}>
                                        {#each [1, 2, 3, 4] as w}
                                            <button
                                                type="button"
                                                role="radio"
                                                aria-checked={style.lineWidth === w}
                                                aria-label={$t('chartSettings.style.widthPx', {values: {n: w}})}
                                                class="w-7 h-6 flex items-center justify-center rounded border transition-colors
                                                    {style.lineWidth === w ? 'border-lf-checked bg-lf-selected' : 'border-lf-subtle hover:border-lf-input'}"
                                                onclick={() => onstylechange('lineWidth', w)}
                                            >
                                                <svg width="20" height="10">
                                                    <line x1="2" y1="5" x2="18" y2="5" stroke={style.color} stroke-width={w} />
                                                </svg>
                                            </button>
                                        {/each}
                                    </div>
                                {/if}
                            </div>
                        {/if}
                        {#if !simplified}
                            <!-- End marker grid -->
                            <div class="flex flex-col items-center">
                                <span class="text-[9px] text-lf-muted uppercase block mb-1.5" aria-hidden="true">{$t('common.end')}</span>
                                <div class="grid grid-cols-2 gap-1.5" role="radiogroup" aria-label={$t('chartSettings.style.markerEnd')}>
                                    {#each MARKER_OPTIONS as mk}
                                        <button
                                            type="button"
                                            role="radio"
                                            aria-checked={style.markerEnd === mk}
                                            aria-label={$t(`chartSettings.style.marker.${mk ?? 'none'}`)}
                                            class="w-8 h-8 flex items-center justify-center rounded border transition-colors
                                            {style.markerEnd === mk ? 'border-lf-checked bg-lf-selected' : 'border-lf-subtle hover:border-lf-input'}"
                                            onclick={() => onstylechange('markerEnd', mk)}
                                        >
                                            {#if mk === null}<span class="text-[10px] {style.markerEnd === mk ? 'text-lf-secondary' : 'text-lf-muted'}">✕</span>
                                            {:else}<span style="color: {style.color}" class="text-sm leading-none">{MARKER_SYMBOLS_END[mk]}</span>{/if}
                                        </button>
                                    {/each}
                                </div>
                            </div>
                        {/if}
                    </div>
                </div>
            {/if}
        </div>
    {/if}
</div>
