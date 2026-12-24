<!--
  AssetPriceSummary.svelte — Price + delta + currency selector.

  Post-Blocco I cleanup: removed 3 redundant inline warnings that duplicated the
  full-width `requiredFxPairs` banners already present in `+page.svelte`:
  - `fxConversionMissing` tooltip + "Add pair" button (was banner #5)
  - `onsyncfx` / `fxSyncing` button (was banner #6)
  - `currency_breakdown` intra-series mismatch banner (was banner #7)

  Kept:
  - `livePriceConversionFailed` (banner #4 - semantically distinct: "FX rate missing
    TODAY" vs the generic "no-data" range coverage in banner #3).
  - Currency selector via `CurrencySearchSelect`.

  Uses Svelte 5 runes.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {goto} from '$app/navigation';
    import {TrendingUp, TrendingDown, AlertTriangle, Coins} from 'lucide-svelte';
    import {CurrencySearchSelect} from '$lib/components/ui/select';
    import TrendFigure from '$lib/components/ui/display/TrendFigure.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {Button} from '$lib/components/ui/button';
    import type {LayoutMode} from '$lib/utils/layout/responsiveLayout.svelte';
    import type {LivePriceDirection} from '$lib/services/livePriceService';
    import {formatPrice} from '$lib/utils/core/formatFixed';
    import {formatPercent, roundPercent} from '$lib/utils/core/formatPercent';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {signTone} from '$lib/theme/toneClasses';

    interface Props {
        /** Last (closing) price */
        lastPrice: number | null;
        /** The currency `lastPrice` is in, written beside it: not always the one selected (its prices are still loading, or no rate converts them). */
        priceCurrency: string;
        /** Period delta in percent */
        deltaPercent: number | null;
        /** Period delta in absolute value */
        deltaAbs: number | null;
        /** The day the change is measured from (CF-2): its tooltip names it; null/absent, no tooltip. */
        rangeReferenceDate?: string | null;
        /** Currently selected display currency (bindable) */
        displayCurrency: string;
        /** Asset's native currency */
        assetCurrency: string;
        /** Current responsive layout mode */
        layoutMode: LayoutMode;
        /** True when the Filters+Summary zone is stacked below the DateRangePicker
         *  (stackFilters/oneColumn) — drives "giustificata" alignment (start-aligned, never
         *  centered) instead of the beside-the-picker centered look used at oneRow/denseRow. */
        filtersStacked: boolean;
        /** Mirrors the DateRangePicker's own effective max-width (see PageToolbar's
         *  `effectiveMaxWidth`/`pickerMaxWidth` pattern) — applied as this component's own
         *  max-width when `filtersStacked`, so it lines up pixel-perfect with the picker above
         *  it instead of stretching to the wider outer column. */
        maxWidth?: number;
        /**
         * True when live price FX conversion failed (pair exists but rate unavailable
         * for today specifically). Surfaced as a small warning icon + tooltip next
         * to the price, not as a full-width banner - the full-width banner (#3
         * `no-data`) in `+page.svelte` handles the range-level "no rates" case.
         */
        livePriceConversionFailed?: boolean;
        /**
         * Direction of the latest live-price tick vs the previous poll (native
         * currency — see `+page.svelte`'s `_fetchLivePrice`). 'neutral' (default)
         * means no active flash — the price renders in its normal resting colour.
         * Drives a transient flash-then-decay animation on the price text (see
         * `.lf-price-flash-up`/`.lf-price-flash-down` in `app.css`).
         */
        livePriceDirection?: LivePriceDirection;
        /**
         * Monotonic counter incremented by the parent on every non-neutral tick.
         * Used purely as a Svelte `{#key}` so the flash element is torn down and
         * recreated on each tick — otherwise two consecutive same-direction ticks
         * (e.g. up, then up again) would not restart the CSS animation, since the
         * class list wouldn't actually change.
         */
        livePriceFlashToken?: number;
        /**
         * Optional URL to the FX pair detail page.
         * Parent should pass it only when the FX pair is **healthy** (configured + has
         * data for the current range) — otherwise the full-width FX banner already
         * surfaces the issue and we want to avoid a dead/incoherent CTA here.
         * When undefined/empty → icon is hidden.
         */
        fxPairUrl?: string;
        /** Opens the "create FX pair" modal from the currency selector's footer action. */
        onCreateForex?: () => void;
    }

    let {
        lastPrice,
        priceCurrency,
        deltaPercent,
        deltaAbs,
        rangeReferenceDate = null,
        displayCurrency = $bindable(),
        assetCurrency,
        layoutMode,
        filtersStacked,
        maxWidth,
        livePriceConversionFailed = false,
        livePriceDirection = 'neutral',
        livePriceFlashToken = 0,
        fxPairUrl,
        onCreateForex,
    }: Props = $props();
</script>

<div class="flex flex-wrap {layoutMode === 'oneRow' ? 'flex-row items-center gap-4 px-3' : filtersStacked ? 'flex-col items-start gap-2 w-full' : 'flex-col items-center gap-2'}" style={filtersStacked && maxWidth ? `max-width: ${maxWidth}px` : ''}>
    {#if lastPrice !== null}
        <!-- The price, one column in every layout; no attribution line under it (project 76, TL42: CoinGecko's own pages carry it) -->
        <div class="flex flex-col gap-0.5 {layoutMode === 'oneRow' ? '' : 'w-full'}">
            <div class="flex items-center gap-2 {layoutMode === 'oneRow' ? '' : filtersStacked ? 'justify-around w-full' : 'justify-center w-full'}">
                <div class="flex items-center gap-1.5">
                    {#key livePriceFlashToken}
                        <span
                            class="font-mono text-lg font-semibold transition-colors duration-300 {livePriceDirection === 'up' ? 'lf-price-flash-up' : livePriceDirection === 'down' ? 'lf-price-flash-down' : 'text-lf-secondary'}"
                            data-testid="asset-detail-live-price"
                            data-live-price-direction={livePriceDirection}
                        >
                            {formatPrice(lastPrice)}
                        </span>
                    {/key}
                    <span class="text-xs text-lf-muted" data-testid="asset-price-summary-currency">{priceCurrency}</span>
                    {#if livePriceConversionFailed}
                        <Tooltip text={$t('assetDetail.livePriceConversionFailed', {values: {currency: assetCurrency}})} label={$t('common.warning')} position="bottom">
                            <span class="text-lf-warning">
                                <AlertTriangle size={13} />
                            </span>
                        </Tooltip>
                    {/if}
                    {#if deltaAbs !== null}
                        <span class="text-xs text-lf-muted" data-testid="asset-price-summary-range-delta-abs">
                            ({formatPrice(deltaAbs, {signed: true})})
                        </span>
                    {/if}
                </div>

                {#if deltaPercent !== null}
                    {#snippet rangeDelta(percent: number)}
                        {@const shown = roundPercent(percent)}
                        <TrendFigure
                            value={shown}
                            text={formatPercent(Math.abs(shown), {signed: false})}
                            icons={{up: TrendingUp, down: TrendingDown}}
                            class="flex items-center gap-0.5 text-xs font-medium {signTone(shown, 'market')}"
                            data-testid="asset-price-summary-range-delta"
                            data-reference-date={rangeReferenceDate}
                        />
                    {/snippet}
                    {#if rangeReferenceDate}
                        <Tooltip text={$t('assets.rangeChangeSince', {values: {date: formatDay(rangeReferenceDate)}})} position="bottom">
                            {@render rangeDelta(deltaPercent)}
                        </Tooltip>
                    {:else}
                        {@render rangeDelta(deltaPercent)}
                    {/if}
                {/if}
            </div>
        </div>
    {/if}

    <div class="flex items-center gap-2 {filtersStacked ? 'justify-around w-full' : ''}">
        <!-- Round 13 bugfix: label + selector share one wrapper — a single semantic unit
             ("Converti in: [selector]"), not two independent items to spread apart under
             justify-around (same mistake found and fixed in brokers/[id]'s equivalent row). The
             optional FX-pair-link icon stays a separate sibling (a distinct supplementary
             action, not part of the currency-selection control itself). -->
        <div class="flex items-center gap-1.5">
            <span class="text-[10px] uppercase font-semibold text-lf-muted tracking-wider">
                {$t('assetDetail.displayCurrency')}
            </span>
            <div class="w-32 sm:w-36">
                <CurrencySearchSelect bind:value={displayCurrency} compact={true} configuredOnly={true} createForexLabel={$t('common.createForex')} {onCreateForex} originalCurrency={assetCurrency} placeholder={$t('assetDetail.displayCurrency')} />
            </div>
        </div>
        {#if fxPairUrl}
            <!--
              Quick link to FX pair detail (only shown when displayCurrency≠assetCurrency AND pair is healthy).
              NOTE: a button with goto(...) rather than an <a href>: wrapped in a <Tooltip>, a native <a> used to trigger a
              full-page reload (breaking SPA navigation and the navigationStore stack that goBack() reads on the
              destination page). The standard button shows its own name now (long press, rest, Tab); the navigation stays
              a goto, as the signal cards of the dashboard do.
            -->
            <Button
                label={$t('assetDetail.openFxPair')}
                icon={Coins}
                display="icon"
                variant="ghost"
                size="sm"
                tipPosition="bottom"
                data-testid="asset-detail-fx-pair-link"
                onclick={() => {
                    if (fxPairUrl) goto(fxPairUrl);
                }}
            />
        {/if}
    </div>
</div>
