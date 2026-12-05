<!--
  GeographyMap — Choropleth world map for geographic distribution visualization.

  Shows countries colored by weight using ECharts map series.
  Data keys are ISO 3166-1 Alpha-3 codes (USA, DEU, ITA, etc.)
  mapped to the GeoJSON country names via the ISO_A3 property embedded in world.json.

  Country names, ISO-2 codes, and flag emoji are resolved via countryStore
  (backed by GET /api/v1/utilities/countries).

  Props:
  - data: Record<string, number> — ISO A3 code → weight (0-1)
  - height: CSS height (default "320px")
  - language: Language code for localized names (e.g. 'it', 'en')
  - pointed (optional): an ISO A3 code the caller points at; the country is drawn as under the mouse
  - onCountryDoubleClick (optional): two presses on a country (a double click, a double tap), its ISO A3 code

  Requires:
  - /data/world.json (ECharts GeoJSON with ISO_A3 property) in static folder, loaded once per visit (`worldMap.ts`)
  - countryStore loaded for the current language

  Used by:
  - Asset Detail Page (metadata section)
-->
<script lang="ts">
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from '$lib/components/charts/echartsAnimationConfig';
    import {scheduleFirstRenderStabilityFix} from '$lib/components/charts/echartsTooltipHelpers';
    import {ensureCountriesLoaded, getCountryInfo} from '$lib/stores/reference/countryStore';
    import {_ as t} from '$lib/i18n';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {buildChoroplethData, buildGeoLabel, centroidOf, choroplethMax, computeUnknownPct} from '$lib/components/charts/geographyMapHelpers';
    import {loadWorldMap, registeredWorldMap, WORLD_MAP_NAME, WorldMapHttpError} from '$lib/components/charts/worldMap';
    import {createDoublePress} from '$lib/components/charts/doublePress';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {themed} from '$lib/theme/themePair';
    import {chartNeutrals, GEO_MAP_COLORS} from '$lib/theme/chartTheme';
    import {GEO_CHOROPLETH_SCALE} from '$lib/theme/chartPalettes';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** Geographic distribution: key = ISO A3 code, value = weight (0-1) */
        data: Record<string, number>;
        /** Absolute amounts per ISO A3 code in base currency (optional) */
        amounts?: Record<string, number>;
        /** CSS height of the chart container */
        height?: string;
        /** Language code for localized country names (e.g. 'it', 'en') */
        language?: string;
        /** Currency code for absolute amount formatting */
        currency?: string;
        /** A country the caller points at (ISO A3): drawn as under the mouse, until it points elsewhere or nowhere. */
        pointed?: string | null;
        /** Two presses on a country, as a double click or a double tap make them: its ISO A3. */
        onCountryDoubleClick?: (iso3: string) => void;
    }

    let {data = {}, amounts = {}, height = '320px', language = 'en', currency = 'EUR', pointed = null, onCountryDoubleClick}: Props = $props();

    // =========================================================================
    // State
    // =========================================================================

    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | null = null;
    const resizeWatcher = createResizeWatcher(() => {
        chartInstance?.resize();
    });
    /** A map mounted after another one finds the world registered, and draws without waiting. */
    const known = registeredWorldMap();
    let mapRegistered = $state(known !== null);
    let mapError = $state<string | null>(null);
    let needsInitialLayoutStabilityPass = false;
    /** True once the user has zoomed in beyond the default "whole world" fit
     *  (scaleLimit.min is 1) — i.e. there is actually something to pan. Gates the
     *  two-finger pan handler below so it never bothers dispatching a guaranteed no-op
     *  at the default zoom. Two-finger touch never competes with native single-finger
     *  scroll, so — unlike an earlier single-finger attempt — this no longer needs to
     *  toggle `touch-action` on the container at all; a stray 1-finger swipe over the
     *  map always scrolls the page, zoomed or not. Kept in sync via the 'georoam' chart
     *  event (fired on every zoom/pan), reading back the true cumulative zoom from
     *  getOption() rather than the event payload's per-tick delta. */
    let isZoomedIn = $state(false);
    /** Tracks an in-progress manual two-finger pan drag (see the doc comment on
     *  `handleTouchPanStart` below for why two fingers, not one). Null when not dragging. */
    let touchPanState: {x: number; y: number} | null = null;

    /** Stable series id so manually-dispatched `geoRoam` actions (see handleTouchPanMove)
     *  target this exact series — matches what ECharts' own roam→action dispatch does
     *  internally (`api.dispatchAction({seriesId: seriesModel.id, type: 'geoRoam', dx, dy})`
     *  in zrender's roamHelper.js), just with an explicit id instead of an auto-assigned one. */
    const GEO_SERIES_ID = 'geo-distribution-map';

    /** Percentage of value with no geographic classification (key "Unknown" or "Other" in data).
     *  "Other" is a provider placeholder for "rest of world" — treated as unclassified. */
    const unknownPct = $derived(computeUnknownPct(data));

    /** ISO A3 → GeoJSON feature name (built dynamically from loaded world.json) */
    let iso3ToGeoName: Record<string, string> = known?.iso3ToGeoName ?? {};
    /** GeoJSON feature name → ISO A3 (reverse of above) */
    let geoNameToIso3: Record<string, string> = known?.geoNameToIso3 ?? {};

    /** The feature highlighted for the caller (`pointed`). */
    let shownPoint: string | null = null;
    const doublePress = createDoublePress();

    // =========================================================================
    // Lifecycle
    // =========================================================================

    onMount(() => {
        registerWorldMap();
        // Re-render on dark mode toggle, and on the Designer Lab's colour edits (C4)
        const observer = onThemeClassChange(() => renderChart());
        const chartColors = onChartColorsChange(() => renderChart());
        return () => {
            observer.disconnect();
            chartColors.disconnect();
            cleanup();
        };
    });

    // Load country data from backend via countryStore when language changes
    $effect(() => {
        ensureCountriesLoaded(language).then(() => {
            // Re-render chart with new localized names
            renderChart();
        });
    });

    $effect(() => {
        // `data` is a Record, not an array: read every value synchronously so this
        // effect tracks its CONTENT, not merely the truthiness of the object
        // reference. An object is always truthy, so the previous
        // `if (chartContainer && data && mapRegistered)` guard never re-fired when
        // the parent rebuilt the weights — the defect that made SemiDonutChart
        // render blank.
        for (const key of Object.keys(data)) void data[key];

        if (chartContainer && mapRegistered) {
            tick().then(() => {
                setupResizeObserver();
                renderChart();
            });
        }
    });

    // On its own: pointing never redraws the map.
    $effect(() => {
        applyPointed();
    });

    /** Draws the country the caller points at as under the mouse, and puts the one before it back. */
    function applyPointed() {
        const wanted = pointed;
        if (!chartInstance) return;
        const name = wanted ? (iso3ToGeoName[wanted] ?? null) : null;
        if (shownPoint && shownPoint !== name) chartInstance.dispatchAction({type: 'downplay', seriesId: GEO_SERIES_ID, name: shownPoint});
        if (name) chartInstance.dispatchAction({type: 'highlight', seriesId: GEO_SERIES_ID, name});
        shownPoint = name;
    }

    function setupResizeObserver() {
        resizeWatcher.observe(chartContainer);
    }

    function cleanup() {
        resizeWatcher.disconnect();
        if (chartContainer) {
            chartContainer.removeEventListener('touchstart', handleTouchPanStart);
            chartContainer.removeEventListener('touchmove', handleTouchPanMove);
            chartContainer.removeEventListener('touchend', handleTouchPanEnd);
            chartContainer.removeEventListener('touchcancel', handleTouchPanEnd);
        }
        chartInstance?.dispose();
        chartInstance = null;
    }

    /** Manual TWO-finger drag-to-pan bridge for touch devices.
     *
     *  WHY TWO FINGERS, NOT ONE (verified by reading zrender's source, not guessed): on any
     *  modern mobile browser (Pointer Events API support, `'onpointerdown' in window`),
     *  zrender's `HandlerProxy` translates `pointerdown`/`pointerup` into the internal
     *  mousedown/mouseup zrender relies on regardless of origin — but its `pointermove`
     *  handler does `if (!isPointerFromTouch(event)) { ...translate to mousemove... }`, i.e.
     *  touch-sourced pointer movement is explicitly EXCLUDED from ever reaching
     *  `RoamController`'s pan tracking. That alone was fixable by tracking touch drags
     *  ourselves — but a SECOND, unrelated and unfixable problem showed up with a
     *  single-finger implementation: a browser decides "this touch gesture is native scroll"
     *  vs "this touch gesture is handled by JS" once, at the START of the gesture, and will
     *  NOT hand it back to native scrolling mid-gesture — so once a single-finger drag starts
     *  panning a zoomed map, reaching the edge (nothing left to pan) could not seamlessly
     *  continue as page scroll within that same continuous drag; the user would have to lift
     *  and re-touch. Reserving ONE finger exclusively for scrolling (always, with zero
     *  exceptions) and using TWO fingers for pan sidesteps the conflict entirely — a
     *  single-finger drag is never intercepted at all, so it always scrolls the page
     *  normally, edge or no edge.
     *
     *  Dispatches the exact same `geoRoam` action ECharts' own desktop mouse-drag path would
     *  have dispatched (`api.dispatchAction({seriesId, type:'geoRoam', dx, dy})`, per
     *  zrender's roamHelper.js), computed from the CENTROID of the two touches — fully
     *  reusing ECharts' own transform/render logic. Runs independently of whatever already
     *  drives pinch-to-zoom (untouched by this fix, it was already working) — this only ever
     *  adjusts position, never scale, so the two naturally compose on a real 2-finger
     *  gesture that both translates and pinches at once. */
    function handleTouchPanStart(e: TouchEvent) {
        if (e.touches.length !== 2 || !isZoomedIn) {
            touchPanState = null;
            return;
        }
        touchPanState = centroidOf(e.touches);
    }

    function handleTouchPanMove(e: TouchEvent) {
        if (e.touches.length !== 2) {
            // Finger count changed mid-gesture (e.g. one lifted) — stop tracking rather than
            // computing a bogus delta against a stale reference point.
            touchPanState = null;
            return;
        }
        if (!touchPanState || !chartInstance) return;
        const centroid = centroidOf(e.touches);
        const dx = centroid.x - touchPanState.x;
        const dy = centroid.y - touchPanState.y;
        touchPanState = centroid;
        // Two-finger gestures never compete with native single-finger scroll, so this
        // preventDefault only ever suppresses the browser's own pinch-zoom-the-page
        // gesture — it can't block page scroll, which is exactly the point.
        e.preventDefault();
        chartInstance.dispatchAction({type: 'geoRoam', seriesId: GEO_SERIES_ID, dx, dy});
    }

    function handleTouchPanEnd(e: TouchEvent) {
        // Re-arm if exactly 2 touches remain (e.g. a 3rd finger lifted back to 2); otherwise
        // stop — a drop to 0 or 1 remaining touch ends the pan gesture.
        touchPanState = e.touches.length === 2 && isZoomedIn ? centroidOf(e.touches) : null;
    }

    // =========================================================================
    // Map Registration
    // =========================================================================

    async function registerWorldMap() {
        if (mapRegistered) return;
        try {
            const maps = await loadWorldMap();
            iso3ToGeoName = maps.iso3ToGeoName;
            geoNameToIso3 = maps.geoNameToIso3;
            mapRegistered = true;
        } catch (error) {
            console.error('Failed to load world map GeoJSON:', error);
            mapError = error instanceof WorldMapHttpError ? error.message : 'Failed to load map data';
        }
    }

    // =========================================================================
    // Chart Rendering
    // =========================================================================

    function renderChart() {
        if (!chartContainer || !mapRegistered) return;

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            attachChartReady(chartInstance, chartContainer, 'geography-map');
            needsInitialLayoutStabilityPass = true;
            chartInstance.on('georoam', () => {
                const opt = chartInstance?.getOption() as {series?: Array<{zoom?: number}>} | undefined;
                const zoom = opt?.series?.[0]?.zoom ?? 1;
                isZoomedIn = zoom > 1.01;
            });
            chartInstance.on('click', (params) => {
                const iso3 = geoNameToIso3[params.name];
                if (iso3 && doublePress(iso3)) onCountryDoubleClick?.(iso3);
            });
            // {passive: false} is required — we conditionally call preventDefault() in
            // handleTouchPanMove, which a passive listener would silently ignore.
            chartContainer.addEventListener('touchstart', handleTouchPanStart, {passive: true});
            chartContainer.addEventListener('touchmove', handleTouchPanMove, {passive: false});
            chartContainer.addEventListener('touchend', handleTouchPanEnd, {passive: true});
            chartContainer.addEventListener('touchcancel', handleTouchPanEnd, {passive: true});
        }

        const isDark = isDarkTheme();
        const neutrals = chartNeutrals(isDark, chartContainer);

        // Convert ISO A3 → GeoJSON country name + percentage (skip unclassified)
        const chartData = buildChoroplethData(data, iso3ToGeoName);

        const maxValue = choroplethMax(chartData);

        // Fixed label — show flag + translated country name + % + absolute amount on hover
        const labelFormatter = (params: any) =>
            buildGeoLabel(params, {
                geoNameToIso3,
                amounts,
                currency,
                getInfo: (iso3) => getCountryInfo(iso3),
                formatAmount: (amt, cur) => formatCurrencyAmountPlain(amt, cur, {showSign: false}),
            });

        const fixedLabelStyle = {
            show: true,
            formatter: labelFormatter,
            color: neutrals.geoMap.label,
            fontSize: 10,
            backgroundColor: neutrals.geoMap.labelBackground,
            borderRadius: 4,
            padding: [1, 3],
        };

        const option: echarts.EChartsOption = {
            visualMap: {
                min: 0,
                max: maxValue,
                text: [formatPercent(maxValue, {digits: 0, signed: false}), formatPercent(0, {digits: 0, signed: false})],
                realtime: false,
                calculable: false,
                inRange: {
                    color: themed(GEO_CHOROPLETH_SCALE, isDark),
                },
                textStyle: {color: neutrals.dashboard.text, fontSize: 11},
                left: 'left',
                bottom: 10,
                orient: 'horizontal',
                itemWidth: 12,
                itemHeight: 80,
            },
            series: [
                {
                    name: 'Distribution',
                    type: 'map',
                    map: WORLD_MAP_NAME,
                    id: GEO_SERIES_ID,
                    roam: true,
                    scaleLimit: {min: 1, max: 5},
                    emphasis: {
                        label: fixedLabelStyle,
                        itemStyle: {areaColor: themed(GEO_MAP_COLORS.highlight, isDark)},
                    },
                    select: {
                        label: fixedLabelStyle,
                        itemStyle: {areaColor: themed(GEO_MAP_COLORS.highlight, isDark)},
                    },
                    itemStyle: {
                        areaColor: themed(GEO_MAP_COLORS.land, isDark),
                        borderColor: neutrals.geoMap.border,
                        borderWidth: 0.5,
                    },
                    // Always show translated fixed labels for countries that have data.
                    label: {show: false},
                    labelLayout: {hideOverlap: true},
                    data: chartData,
                },
            ],
        };

        chartInstance.setOption(option, CHART_SET_OPTION_OPTS);
        // A new series starts with nothing highlighted.
        applyPointed();
        if (needsInitialLayoutStabilityPass) {
            needsInitialLayoutStabilityPass = false;
            scheduleFirstRenderStabilityFix(chartInstance, chartContainer);
        }
    }
</script>

{#if mapError}
    <div class="flex items-center justify-center text-sm text-lf-muted italic" style="height: {height};">
        {mapError}
    </div>
{:else}
    <!-- Outer wrapper takes the exact allocated height; chart fills flex-1 so the
         optional "unclassified" paragraph doesn't push the canvas outside bounds. -->
    <div class="flex flex-col" style="height: {height};">
        <div bind:this={chartContainer} class="w-full flex-1 min-h-0"></div>
        {#if unknownPct > 0}
            <p class="mt-1 text-[11px] text-lf-muted italic text-center leading-snug">
                {$t('dashboard.geoUnclassified', {values: {pct: unknownPct}})}
            </p>
        {/if}
    </div>
{/if}
