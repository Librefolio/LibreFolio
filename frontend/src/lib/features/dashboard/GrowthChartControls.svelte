<!--
  GrowthChartControls — the controls GrowthChart lays over its plot: the P&L submode toggle with the resolution badge
  (top left, on the plot's left edge) and, under the ladder (Candles and Income), the candle-width ladder (top right).

  Props in, callbacks out: the chart owns the submode and the width of its box (the labels fold on it), the chart's
  resolution state (`growthResolution.svelte.ts`) the rung, the resolution and the plot's edges the controls line up with.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import ResolutionBadge from '$lib/components/charts/ResolutionBadge.svelte';
    import {Button, ButtonGroup} from '$lib/components/ui/button';
    import {ChartLine, ChartCandlestick, Coins} from 'lucide-svelte';
    import type {CandleWidth} from './growthChartData';
    import type {GrowthMode, PnlSubmode} from './growthChartSeries';
    import type {GrowthResolution} from './growthResolution.svelte';

    interface Props {
        viewMode: GrowthMode;
        pnlSubmode: PnlSubmode;
        /** Candles or Income: the ladder chooses the bucket width, and the badge steps aside. */
        ladderActive: boolean;
        /** The chart's resolution state, read through its getters: the resolution, the rungs on offer, the pressed one and its caption, the plot's edges. */
        resolution: Pick<GrowthResolution, 'currentResolution' | 'availableCandleWidths' | 'candleWidth' | 'candleWidthLabel' | 'plotLeftPx' | 'plotTopPx'>;
        /** The width of the chart's box: the labels fold on it, not on the viewport. */
        containerWidthPx: number;
        selectSubmode: (submode: PnlSubmode) => void;
        selectCandleWidth: (width: CandleWidth) => void;
    }

    let {viewMode, pnlSubmode, ladderActive, resolution, containerWidthPx, selectSubmode, selectCandleWidth}: Props = $props();

    const currentResolution = $derived(resolution.currentResolution);
    /** The rungs the geometry can draw, in order: one button each. */
    const availableCandleWidths = $derived(resolution.availableCandleWidths);
    const candleWidth = $derived(resolution.candleWidth);
    /** The rung's caption in the interface language (the chart's tooltip writes the same one). */
    const candleWidthLabel = (width: CandleWidth) => resolution.candleWidthLabel(width);
    /** The plot's left edge and top, measured on the laid-out grid: the controls line up with them. */
    const plotLeftPx = $derived(resolution.plotLeftPx);
    const plotTopPx = $derived(resolution.plotTopPx);

    const CONTROLS_COMPACT_BELOW_PX = 640;
    const controlsCompact = $derived.by(() => containerWidthPx > 0 && containerWidthPx < CONTROLS_COMPACT_BELOW_PX);
    /** A phone: the chart-type buttons turn square and the candle-width ladder takes the smallest size, or one covers the other. */
    const LADDER_TIGHT_BELOW_PX = 360;
    const ladderTight = $derived(containerWidthPx > 0 && containerWidthPx < LADDER_TIGHT_BELOW_PX);
</script>

<!-- Top-left cluster: P&L submode toggle + resolution badge on ONE row.
         The submode toggle moved here (developer review: "il selettore su linea,
         candela e income doveva essere a sinistra"), which collided with the
         badge's former solo top-left slot. Reconciled using PriceChartFull's own
         established pattern — its controls and ResolutionBadge already share a
         single left-aligned flex row with the badge last — rather than inventing
         a new placement or silently displacing the badge. -->
<div class="absolute z-10 flex flex-wrap items-center gap-1.5" style="left: {plotLeftPx}px; top: {plotTopPx}px; transform: translateY(-50%)">
    {#if viewMode === 'pnl'}
        <!-- Icon + label. While the chart is narrow (`controlsCompact`, measured on its box) the label folds
                 away and only the icon remains (developer review): the button then names itself (long press, rest,
                 Tab). On a phone (`ladderTight`) they are square icon buttons, so the group leaves room to the
                 ladder. `data-testid` is deliberately identical in every state — a testid that changes with the
                 width would make every E2E selector viewport-dependent. -->
        <div class="rounded-lg shadow-sm opacity-75 hover:opacity-100 transition-opacity">
            <ButtonGroup label={$_('chart.typeGroup')}>
                <Button label={$_('chart.typeLineShort')} icon={ChartLine} display={ladderTight ? 'icon' : 'auto'} hideWord={controlsCompact} size="sm" compact pressed={pnlSubmode === 'line'} onclick={() => selectSubmode('line')} data-testid="growth-pnl-submode-line" />
                <Button label={$_('chart.typeCandlestickShort')} icon={ChartCandlestick} display={ladderTight ? 'icon' : 'auto'} hideWord={controlsCompact} size="sm" compact pressed={pnlSubmode === 'candles'} onclick={() => selectSubmode('candles')} data-testid="growth-pnl-submode-candles" />
                <Button label={$_('dashboard.pnlSubmodeIncome')} icon={Coins} display={ladderTight ? 'icon' : 'auto'} hideWord={controlsCompact} size="sm" compact pressed={pnlSubmode === 'income'} onclick={() => selectSubmode('income')} data-testid="growth-pnl-submode-income" />
            </ButtonGroup>
        </div>
    {/if}
    <div class="pointer-events-none">
        <!-- Hidden under the ladder: there the width is the user's explicit choice and the
                 selector already states it, so a second caption could only ever disagree.
                 The badge stays where the resolution is chosen FOR the user (Value / %). -->
        {#if !ladderActive}
            <ResolutionBadge resolution={currentResolution} />
        {/if}
    </div>
</div>
{#if ladderActive}
    <!-- Candle-width ladder, top-RIGHT. Shown only where a body exists to widen:
             Candles and Income. It selects HOW MANY DAYS one body covers — the axis
             keeps showing the whole history — which is what the developer asked for
             originally: "non rappresentano il tempo da mostrare, ma la larghezza in
             giorni, che una candela copre".
             This replaces a visible-range selector that had been built here by
             mistake and then renamed `zoom*`, which made the wrong reading look like
             settled vocabulary. The Line submode has no selector: a line has no body
             whose width could change. -->
    <div class="absolute right-0 z-10 flex items-center gap-1.5" style="top: {plotTopPx}px; transform: translateY(-50%)">
        <div class="rounded-lg shadow-sm opacity-75 hover:opacity-100 transition-opacity">
            <ButtonGroup label={$_('dashboard.barPeriod')} data-testid="growth-candle-width">
                <!-- One button per drawable rung. A rung that the current geometry
                         cannot render is REMOVED, not disabled: a disabled control still
                         claims the chart could show that width, which is the same lie the
                         old silent aggregation told. -->
                {#each availableCandleWidths as width (width)}
                    <Button label={candleWidthLabel(width)} size={ladderTight ? 'xs' : 'sm'} compact pressed={candleWidth === width} onclick={() => selectCandleWidth(width)} data-testid="growth-candle-width-{width.toLowerCase()}" />
                {/each}
            </ButtonGroup>
        </div>
    </div>
{/if}
