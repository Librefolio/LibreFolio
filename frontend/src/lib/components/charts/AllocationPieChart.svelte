<!--
  AllocationPieChart — Pie chart for allocation distribution (sector or asset type).

  Supports three modes:
  - 'sector' (default): shows each sector's emoji inside its slice — read from the sector
    store, i.e. the backend's one map (GET /utilities/sectors), never from the data;
  - 'type': translates asset-type keys via assets.types.*; shows the PNG icon
    inside each slice (ECharts rich text), icon + label in the legend; the tooltip opens with
    the icon and the type's badge (the Liquidity slice, the cash and not an asset type, gets the
    Liquidity badge, in the colour of the cash bar of the net-worth card);
  - 'asset': one ring, one slice per asset, the name exactly as sent (nobody's translation
    key, no emoji, no families), each slice in the colour of its weight rank (`colorRanks`,
    asset id -> rank) in the designer's sequence; an entry without an id (the cash) wears
    the Liquidity type colour; each slice shows its asset's icon (its own, else its type's, the cash's the Liquidity one), and the pie has no legend:
    the icons and the tooltip name the slices; the tooltip opens with the icon and the type's
    badge, the Liquidity one for the cash.

  Every slice wears its category's own colour (GR1 of the designer's round 2): the same
  family or sector is the same colour in every view, portfolio and period, read through
  `categoryColor` (lib/theme/chartCategories). Subtypes are GR4 shades of their family.

  Props:
  - data: AllocationEntry[] — name, value (0-100%), amount (abs)
  - height: CSS height (default "280px")
  - mode: 'sector' | 'type' | 'asset' (default 'sector')
  - colorRanks: asset id -> colour rank, read in 'asset' mode only
  - currency: currency code for absolute value formatting (default 'EUR')
  - pointed (optional): a slice the caller points at; it is drawn as under the mouse, tooltip included
  - onSliceDoubleClick (optional): two presses on a slice (a double click, a double tap), the entry it stands for

  Used by:
  - Dashboard page (allocation panel, both type and sector tabs)
  - Asset Detail Page (metadata section, sector distribution)
-->
<script lang="ts">
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {onMount, tick} from 'svelte';
    import * as echarts from 'echarts';
    import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
    import {chartInitOptions} from '$lib/components/charts/chartPixelRatio';
    import {attachChartReady} from '$lib/utils/chartReady';
    import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
    import {CHART_ANIMATION_CONFIG} from '$lib/components/charts/echartsAnimationConfig';
    import {scheduleFirstRenderStabilityFix, tooltipPositionAboveFinger} from '$lib/components/charts/echartsTooltipHelpers';
    import {_ as t} from '$lib/i18n';
    import {ASSET_TYPES, LIQUIDITY_KEY, assetTypeBadgeHtml, assetTypeFamily, sectorI18nKey, getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import {buildAllocationHierarchy} from '$lib/components/charts/allocationHierarchy';
    import {buildAllocationRingData, buildAllocationRings, type AllocationRingDatum} from '$lib/components/charts/allocationRings';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {ALLOCATION_CHART_COLORS, chartNeutrals} from '$lib/theme/chartTheme';
    import {CATEGORY_SEQUENCE, categoryColor, sequenceColor} from '$lib/theme/chartCategories';
    import {familyShade, shadePoles} from '$lib/theme/chartShades';
    import {chartRoles} from '$lib/theme/roleColors';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {ensureSectorsLoaded, getSectorEmoji, sectorEmojiVersion} from '$lib/stores/reference/sectorStore';
    import {assetSliceIconUrl, createIconProbe} from './assetPieIcons';
    import {createDoublePress} from './doublePress';

    // =========================================================================
    // Types & Props
    // =========================================================================

    export interface AllocationEntry {
        name: string;
        /** Percentage share of the NET total: with negative cash the positive shares add up above 100 (decision 49). */
        value: number;
        /** Absolute amount in base currency */
        amount: number;
        /** The asset's id, in 'asset' mode: the key of its colour rank. The cash slice has none. */
        id?: number | null;
        /** The asset's own icon, in 'asset' mode. */
        iconUrl?: string | null;
        /** The asset's type, in 'asset' mode: its icon when it has none of its own. */
        assetType?: string | null;
    }

    /** A family of asset types with the figures the backend sums for it. */
    export interface AllocationFamily {
        /** The family as the backend keys it (`ETF`, `CROWDFUND`, `Liquidity`). */
        name: string;
        /** Its share in percent; `null` when the slices have none. */
        value: number | null;
        amount: number | null;
    }

    interface Props {
        /** Allocation data array from backend AllocationItem[] */
        data: AllocationEntry[];
        /** CSS height of the chart container */
        height?: string;
        /** Display mode: 'sector' uses the sector store's emoji + i18n labels; 'type' uses asset type PNG icons */
        mode?: 'sector' | 'type' | 'asset';
        /** 'asset' mode: asset id -> rank of its colour in the designer's sequence (0 = the heaviest held asset) */
        colorRanks?: ReadonlyMap<number, number>;
        /**
         * Legend placement strategy.
         * - 'auto' (default): legend on the right when wide, below when narrow (<400px)
         * - 'bottom': legend always below the pie (better for constrained-height panels)
         */
        legendPosition?: 'auto' | 'bottom';
        /** Currency code for absolute amount formatting */
        currency?: string;
        /**
         * 'type' mode: the families' figures (`allocation_by_type_family`), read by the inner ring and by a member's family
         * line. A family the list does not name shows «—». A caller whose answer carries no family list leaves this out,
         * and the pie sums the members.
         */
        families?: AllocationFamily[];
        /** A slice the caller points at, by what it is: the entry's `name` as sent and, in 'asset' mode, its id. */
        pointed?: SliceIdentity | null;
        /**
         * Two presses on a slice, as a double click or a double tap make them: the entry it stands for. On the two-ring type pie
         * a family's inner arc that no entry names stands for the family's heaviest entry.
         */
        onSliceDoubleClick?: (slice: SliceIdentity) => void;
    }

    /** What a slice is, whatever it is called on screen. */
    export interface SliceIdentity {
        name: string;
        id?: number | null;
    }

    /** What every arc the pie draws carries. */
    interface DrawnSlice {
        rawName: string;
        assetId?: number | null;
        ringRole?: string;
        filler?: boolean;
    }

    let {data = [], height = '280px', mode = 'sector', legendPosition = 'auto', currency = 'EUR', colorRanks, pointed = null, onSliceDoubleClick, families}: Props = $props();

    // =========================================================================
    // State
    // =========================================================================

    let chartContainer: HTMLDivElement | undefined = $state(undefined);
    let chartInstance: echarts.ECharts | null = null;
    const resizeWatcher = createResizeWatcher(() => {
        // Bugfix: chartInstance.resize() is required to make ECharts actually re-measure
        // the container and resize the underlying <canvas> pixel dimensions — setOption()
        // alone re-applies percentage-based geometry (pieCenter/pieRadius) against the
        // STALE canvas size from the last init()/resize(), so the chart appeared "frozen"
        // at the old size/position on window/panel resize (every sibling chart component
        // — GeographyMap, SemiDonutChart, LineChart, etc. — already calls resize() here).
        chartInstance?.resize();
        // Container size ALSO affects layout (pieCenter/pieRadius/legend orientation) which
        // the fast-path below skips — force a full rebuild so resizing actually
        // repositions the chart. Skip the enter/update animation for this specific
        // call: a live window drag-resize can fire the observer many times in rapid
        // succession, and animating every intermediate frame (800ms update transition)
        // would queue up and look janky. Data/dark-mode driven rebuilds still animate
        // smoothly as before.
        chartFullyInitialized = false;
        renderChart({skipAnimation: true});
    });
    let lastDark: boolean | null = null;
    /** The interface locale of the last full build: its legend names and formatters belong to it. */
    let lastLocale: string | null = null;
    let chartFullyInitialized = false;
    // Tracks the distinct set of raw type keys (mode='type') used to build richStyles
    // during the last FULL render — the fast-path data-only update below must NOT be
    // taken if the current data introduces a type not covered by that set, otherwise its
    // icon (and, previously, its translation via a since-removed name-based fallback)
    // would never be registered until some unrelated full rebuild (dark mode/resize).
    let lastRawTypeKeys = '';
    // Whether the last full build drew the two rings (D72). Switching layout changes the
    // number of series, and `setOption` merges series by index: going from three series
    // back to one would leave the two ring series of the old option on screen. Only that
    // transition asks ECharts to replace the series; every other rebuild merges as before.
    let lastRings = false;
    // The mode of the last full build. One mounted pie changes its mode (the «Allocazione» tab): nothing the old mode
    // drew may survive it, so the new mode's whole option replaces the old one.
    let lastMode: Props['mode'] | null = null;
    /** The colour ranks the last full build painted the asset pie with: new ranks rebuild in full. */
    let lastRanksKey = '';
    let needsInitialLayoutStabilityPass = false;
    /** The sector store's version the last full build wrote its emoji from: a new list rebuilds the names. */
    let lastEmojiVersion = -1;
    /** The own icons known to load ('asset' mode); each answer redraws the pie, which writes the icons in its labels. */
    let iconsVersion = $state(0);
    const iconProbe = createIconProbe(undefined, () => (iconsVersion += 1));

    // =========================================================================
    // Lifecycle
    // =========================================================================

    onMount(() => {
        const observer = onThemeClassChange(() => renderChart());
        // A colour changed without a theme switch (a Designer Lab edit, contract C4): rebuild the whole option, never
        // the data-only fast path below.
        const colors = onChartColorsChange(() => {
            chartFullyInitialized = false;
            renderChart();
        });
        return () => {
            observer.disconnect();
            colors.disconnect();
            iconProbe.dispose();
            cleanup();
        };
    });

    // The sector emoji come from the sector store (the backend's one map), in every view.
    $effect(() => {
        if (mode === 'sector') void ensureSectorsLoaded();
    });

    $effect(() => {
        // Read every element synchronously so this effect tracks the CONTENT of
        // `data`, not merely the truthiness of the array reference: an array is
        // always truthy, so the previous `if (chartContainer && data)` guard never
        // re-fired when the parent rebuilt the slices. Same defect that made
        // SemiDonutChart render blank — see its $effect for the reference fix.
        void data.map((slice) => ({...slice}));
        void families?.map((family) => ({...family}));
        // Labels and amounts are written in the interface locale: a language switch redraws them (M-18).
        void uiLocale();
        // The sector names carry their emoji, which arrive with the sector store: a new list redraws them.
        if (mode === 'sector') void sectorEmojiVersion();
        // The asset colours are a function of the ranks, not of the data: new ranks redraw the pie.
        if (mode === 'asset') void [...(colorRanks ?? [])];
        // The icons: an own icon that loads replaces the type's one.
        if (mode === 'asset') {
            iconProbe.ask(data.map((slice) => ({assetId: slice.id ?? null, iconUrl: slice.iconUrl, assetType: slice.assetType})));
            void iconsVersion;
        }

        if (chartContainer) {
            tick().then(() => {
                setupResizeObserver();
                renderChart();
            });
        }
    });

    // On its own: pointing never redraws the pie.
    $effect(() => {
        applyPointed();
    });

    /** The arcs of the last render, one list per series, in series order. */
    let drawn: DrawnSlice[][] = [];
    /** The arc highlighted for the caller (`pointed`). */
    let shownPoint: {seriesIndex: number; dataIndex: number} | null = null;
    const doublePress = createDoublePress();

    /**
     * Where a slice is drawn: the outer ring first, where a type has its own arc while the inner one holds its family.
     * The names are compared without case: the two rings file a family under its upper-case key (the cash: `LIQUIDITY`).
     */
    function arcOf(slice: SliceIdentity): {seriesIndex: number; dataIndex: number} | null {
        const name = slice.name.toUpperCase();
        for (let seriesIndex = drawn.length - 1; seriesIndex >= 0; seriesIndex--) {
            const dataIndex = drawn[seriesIndex].findIndex((arc) => !arc.filler && (slice.id != null ? arc.assetId === slice.id : arc.assetId == null && arc.rawName.toUpperCase() === name));
            if (dataIndex >= 0) return {seriesIndex, dataIndex};
        }
        return null;
    }

    /** Draws the slice the caller points at as under the mouse, tooltip included, and puts the one before it back. */
    function applyPointed() {
        const wanted = pointed;
        if (!chartInstance) return;
        const arc = wanted ? arcOf(wanted) : null;
        if (shownPoint && (shownPoint.seriesIndex !== arc?.seriesIndex || shownPoint.dataIndex !== arc.dataIndex)) {
            chartInstance.dispatchAction({type: 'downplay', ...shownPoint});
            if (!arc) chartInstance.dispatchAction({type: 'hideTip'});
        }
        if (arc) {
            chartInstance.dispatchAction({type: 'highlight', ...arc});
            chartInstance.dispatchAction({type: 'showTip', ...arc});
        }
        shownPoint = arc;
        // A canvas has nothing to read: the element says which slice stands out.
        if (arc && wanted) chartContainer?.setAttribute('data-pointed', String(wanted.id ?? wanted.name));
        else chartContainer?.removeAttribute('data-pointed');
    }

    /** The entry an arc stands for. */
    function entryOf(arc: DrawnSlice): SliceIdentity {
        if (arc.ringRole === 'base' && !data.some((entry) => entry.name === arc.rawName)) {
            const heaviest = data.filter((entry) => assetTypeFamily(entry.name) === arc.rawName).sort((a, b) => b.value - a.value)[0];
            if (heaviest) return {name: heaviest.name, id: heaviest.id ?? null};
        }
        return {name: arc.rawName, id: arc.assetId ?? null};
    }

    function setupResizeObserver() {
        resizeWatcher.observe(chartContainer);
    }

    function cleanup() {
        resizeWatcher.disconnect();
        chartInstance?.dispose();
        chartInstance = null;
    }

    // =========================================================================
    // Chart Rendering
    // =========================================================================

    function renderChart(opts: {skipAnimation?: boolean} = {}) {
        if (!chartContainer) return;

        if (!chartInstance) {
            chartInstance = echarts.init(chartContainer, CHART_INIT_THEME, chartInitOptions(chartContainer));
            attachChartReady(chartInstance, chartContainer, 'allocation-pie');
            // ECharts draws to a canvas, so a colour has no DOM an E2E could read.
            // Exposing the instance is the only way a test can assert that the
            // hierarchy actually reached the option — same hook, same name, as
            // PriceChartFull.svelte.
            (chartContainer as unknown as Record<string, unknown>).__lfChart = chartInstance;
            needsInitialLayoutStabilityPass = true;
            chartInstance.on('click', (params) => {
                const arc = params.data as DrawnSlice | undefined;
                // A filler is the empty space beside a family the outer ring does not split: not a slice.
                if (arc?.rawName && !arc.filler && doublePress(`${params.seriesIndex}:${arc.rawName}:${arc.assetId ?? ''}`)) onSliceDoubleClick?.(entryOf(arc));
            });
        }

        const isDark = isDarkTheme();
        const neutrals = chartNeutrals(isDark, chartContainer);
        const tr = $t;
        // GR4: a subtype is a shade of its family's colour, toward white in the light theme and toward the card the
        // chart sits on in the dark one.
        const poles = shadePoles(isDark, chartRoles(isDark, chartContainer).color('--lf-surface-card'));
        const shade = (base: string, rank: number) => familyShade(base, rank, poles);
        const emojiVersion = sectorEmojiVersion();

        const entries = data.filter((e) => e.value > 0);
        if (entries.length === 0) return; // Keep old chart visible, don't clear

        // Build chart data with name for ECharts diffing
        const mappedEntries = entries.map((entry) => {
            let displayName: string;
            if (mode === 'asset') {
                // An asset's name is nobody's translation key: shown exactly as sent.
                displayName = entry.name;
            } else if (mode === 'sector') {
                const i18nKey = `sectors.${sectorI18nKey(entry.name)}`;
                const translated = tr(i18nKey) !== i18nKey ? tr(i18nKey) : entry.name.replace(/_/g, ' ');
                const emoji = getSectorEmoji(entry.name);
                displayName = emoji ? `${emoji} ${translated}` : translated;
            } else {
                // Bugfix: namespace is plural "assets.types.X" (matches en.json) — the
                // singular "asset.types.X" key does not exist, so this translation was
                // silently failing and falling back to the raw untranslated type string.
                const typeKey = `assets.types.${entry.name.toUpperCase()}`;
                const translated = tr(typeKey);
                displayName = translated !== typeKey ? translated : entry.name;
            }
            return {name: displayName, value: entry.value, amount: entry.amount, rawName: entry.name, assetId: entry.id ?? null, iconUrl: entry.iconUrl ?? null, assetType: entry.assetType ?? null};
        });

        // Asset-type subtypes sit inside their family, adjacent to it: two similar colours
        // on opposite sides of the circle read as an accident. The family is the
        // **vehicle** (developer's decision of 24/09/2026, R12 option B), as K's taxonomy
        // files it (`assetTypeFamily`): every ETF subtype belongs to ETF, real-estate
        // crowdfunding to Crowdfund. Its colour is its own (GR1), whatever its rank.
        //
        // 'type' only: the sector dimension has no taxonomy to fold. A sector wears its
        // own colour too, in the plain value order below.
        const hierarchy =
            mode === 'type'
                ? buildAllocationHierarchy(
                      mappedEntries.map((item) => ({key: item.rawName, weight: item.value, item})),
                      {resolvePrimary: assetTypeFamily, colorOf: (primary) => categoryColor('type', primary, isDark, chartContainer), shade},
                  )
                : [];
        // 'asset': the colour is the asset's rank in the designer's sequence; no id (the cash) is the Liquidity type,
        // an id the ranks do not know is an unknown type.
        const assetColor = (item: {assetId: number | null}) => {
            if (item.assetId == null) return categoryColor('type', 'Liquidity', isDark, chartContainer);
            const rank = colorRanks?.get(item.assetId);
            return rank === undefined ? categoryColor('type', 'Unknown', isDark, chartContainer) : sequenceColor(CATEGORY_SEQUENCE, rank, isDark, poles, chartContainer);
        };
        const chartData =
            mode === 'type'
                ? hierarchy.map(({item, color, primary, groupSize, primaryTotal}) => ({
                      ...item,
                      itemStyle: {color},
                      primaryKey: primary,
                      groupSize,
                      primaryTotal,
                  }))
                : mappedEntries.sort((a, b) => b.value - a.value).map((item) => ({...item, itemStyle: {color: mode === 'asset' ? assetColor(item) : categoryColor('sector', item.rawName, isDark, chartContainer)}}));

        // D72: as soon as one family contains a subtype, the relation is drawn as a
        // second ring, separate from the first, instead of a shade (R12). With no
        // subtype on screen the layout says so, and the single legacy ring below is
        // drawn untouched.
        const layout = mode === 'type' ? buildAllocationRings(hierarchy, {weightOf: (item) => item.value, shade}) : null;
        const rings = layout?.rings === true;

        const typeLabel = (key: string) => {
            const i18nKey = `assets.types.${key.toUpperCase()}`;
            const translated = tr(i18nKey);
            return translated !== i18nKey ? translated : key;
        };
        // Percentages arrive with two decimals; a family's sum must not surface as
        // 3.5299999%, and a member and its family are always shown at the same precision.
        const roundedPercent = (value: number) => Math.round(value * 100) / 100;
        // The families are keyed without case, as the rings file them: the backend writes `Liquidity`, the arc `LIQUIDITY`.
        const familyByKey = families && new Map(families.map((family) => [family.name.toUpperCase(), family]));
        const familyFigures =
            familyByKey &&
            ((primary: string) => {
                const family = familyByKey.get(primary.toUpperCase());
                return {share: family?.value ?? null, amount: family?.amount ?? null};
            });
        const ringData = rings
            ? buildAllocationRingData(layout!, {
                  familyFigures,
                  familyLabel: typeLabel,
                  memberLabel: (item) => item.name,
                  // $t, not the tr alias: the i18n audit only sees $t( and t( call sites.
                  genericCaption: (family) => $t('dashboard.allocationGeneric', {values: {type: family}}),
                  amountOf: (item) => item.amount,
                  round: roundedPercent,
              })
            : null;
        const ringItem = ({color, ...datum}: AllocationRingDatum) => ({...datum, itemStyle: {color}});
        // An outer filler is empty space: invisible, silent, and without a border, or the
        // family it spans would show a seam and read as split.
        const transparentStyle = {color: 'transparent', borderWidth: 0};
        const baseRingData = ringData ? ringData.base.map(ringItem) : [];
        const outerRingData = ringData ? ringData.outer.map((datum) => (datum.filler ? {...ringItem(datum), itemStyle: transparentStyle, label: {show: false}, labelLine: {show: false}, emphasis: {disabled: true}, tooltip: {show: false}} : ringItem(datum))) : [];

        drawn = rings ? [baseRingData, outerRingData] : [chartData];

        // Data-only update when chart is already initialized, dark mode hasn't changed,
        // AND (mode='type' only) no new asset type has appeared since the last full
        // build — a new type needs richStyles/legend/label formatters rebuilt so its
        // icon actually registers (see lastRawTypeKeys declaration above for why).
        const currentRawTypeKeys = mode === 'type' ? [...new Set(chartData.map((d) => d.rawName.toUpperCase()))].sort().join(',') + (rings ? '|rings' : '') : '';
        const ranksKey = mode === 'asset' ? chartData.map((d) => `${d.assetId ?? ''}:${d.assetId == null ? '' : (colorRanks?.get(d.assetId) ?? '')}:${assetSliceIconUrl(d, iconProbe.loaded)}`).join(',') : '';
        // The asset colours follow the ranks, and the icons their probes: a new rank order or a new icon is not a data-only change.
        const sameTypeSet = (mode !== 'type' || currentRawTypeKeys === lastRawTypeKeys) && ranksKey === lastRanksKey;
        // A change of the ranks alone (same assets, same amounts) forces a full rebuild.
        // A language switch rebuilds in full, as a theme switch does: the legend's name map and
        // the label formatters were built for the previous language (M-18). So does a new list of
        // sector emoji: the names carry them.
        const locale = uiLocale();
        const modeSwitched = lastMode !== null && lastMode !== mode;
        if (chartFullyInitialized && !modeSwitched && lastDark === isDark && lastLocale === locale && lastEmojiVersion === emojiVersion && sameTypeSet) {
            // Bugfix: preserve the FULL data item (not just {name, value}) — formatters
            // (tooltip especially) read params.data.rawName/amount, and stripping them
            // here silently broke the fallback path for any type whose translated name
            // does not equal its raw enum after uppercasing (e.g. IT/FR/ES "Crowdfunding" != "CROWDFUND").
            //
            // With two rings every series has to be refreshed, not the first one: a
            // `[{data}]` here would update the base ring and leave the outer one on the
            // previous numbers — stale arcs, no error, no symptom.
            //
            // The animation settings go with every data update: the full build of the resize
            // watcher turns animation off (its first call comes right after the mount), the
            // instance keeps that, and the arcs would jump to the new answer.
            chartInstance.setOption({
                ...CHART_ANIMATION_CONFIG,
                series: rings
                    ? [
                          {id: 'alloc-base', data: baseRingData},
                          {id: 'alloc-outer', data: outerRingData},
                      ]
                    : [{data: chartData}],
            });
            applyPointed();
            return;
        }
        lastRawTypeKeys = currentRawTypeKeys;
        lastRanksKey = ranksKey;

        // Build ECharts rich-text image styles for type mode (one key per asset type)
        const richStyles: Record<string, any> = {};
        // Bugfix: legend formatter only receives the (already-translated) display name
        // string from ECharts, not the full data item — build a lookup back to the raw
        // backend type key (e.g. "CROWDFUND") so it can re-translate/find the icon
        // correctly instead of re-deriving a key from the translated name itself (which
        // produced a mismatched key for languages whose translation differs from the
        // enum, e.g. IT/FR/ES "Crowdfunding" -> "CROWDFUNDING" != "CROWDFUND").
        const rawKeyByName: Record<string, string> = {};
        if (mode === 'type') {
            for (const {name, rawName} of chartData) {
                const safeKey = `img_${rawName.toUpperCase().replace(/[^A-Z_]/g, '')}`;
                richStyles[safeKey] = {
                    backgroundColor: {image: getAssetTypeIconUrl(rawName)},
                    width: 16,
                    height: 16,
                    align: 'center',
                };
                rawKeyByName[name] = rawName.toUpperCase().replace(/[^A-Z_]/g, '');
            }
            // A family's base arc may name a type that is not in the data at all — a
            // lone `ETF_STOCK` is drawn under "Stock" — so its icon is registered too.
            for (const {name, rawName} of [...baseRingData, ...outerRingData]) {
                const rawKey = rawName.toUpperCase().replace(/[^A-Z_]/g, '');
                richStyles[`img_${rawKey}`] ??= {backgroundColor: {image: getAssetTypeIconUrl(rawName)}, width: 16, height: 16, align: 'center'};
                rawKeyByName[name] ??= rawKey;
            }
        }

        // 'asset': one icon per slice, the asset's own if it loads, else its type's (the cash: Liquidity's).
        const assetIconKey = (assetId: number | null) => `img_a${assetId ?? 'cash'}`;
        if (mode === 'asset') {
            for (const item of chartData) richStyles[assetIconKey(item.assetId)] = {backgroundColor: {image: assetSliceIconUrl(item, iconProbe.loaded)}, width: 16, height: 16, align: 'center'};
        }

        // Responsive: narrow containers → legend below the pie
        const containerWidth = chartContainer.getBoundingClientRect().width;
        const isNarrow = containerWidth < 400;
        const legendBelow = legendPosition === 'bottom' || isNarrow;

        // Legend — always scrollable to avoid 4+ unwrapped rows
        const legendBaseTextStyle: any = {color: neutrals.dashboard.text, fontSize: 11};
        const legendTextStyle = mode === 'type' ? {...legendBaseTextStyle, rich: richStyles} : legendBaseTextStyle;

        const legendTypeExtras =
            mode === 'type'
                ? {
                      formatter: (name: string) => {
                          // Bugfix: look up the raw key from the translated name (see
                          // rawKeyByName above) instead of re-deriving it from `name`
                          // itself, which is already translated and would produce a
                          // mismatched key. Defensive fallback for safety.
                          const rawKey = rawKeyByName[name] ?? name.toUpperCase().replace(/[^A-Z_]/g, '');
                          const safeKey = `img_${rawKey}`;
                          const translated = tr(`assets.types.${rawKey}`) || name;
                          return `{${safeKey}|} ${translated}`;
                      },
                      // With two rings the legend lists families only, and stays clickable:
                      // every arc of a family — inner and outer — carries the family's name,
                      // so a click hides all of them at once and the rings still sum alike.
                  }
                : {};

        const legendConfig: any = legendBelow
            ? {
                  ...legendTypeExtras,
                  type: 'scroll',
                  orient: 'horizontal',
                  bottom: 0,
                  left: 'center',
                  width: '95%',
                  textStyle: legendTextStyle,
                  pageTextStyle: {color: neutrals.dashboard.text, fontSize: 10},
                  pageIconColor: neutrals.dashboard.text,
                  pageIconInactiveColor: neutrals.legendPageIconInactive,
                  pageButtonGap: 4,
              }
            : {
                  ...legendTypeExtras,
                  type: 'scroll',
                  orient: 'vertical',
                  right: 10,
                  top: 20,
                  bottom: 20,
                  textStyle: legendTextStyle,
                  pageTextStyle: {color: neutrals.dashboard.text},
                  pageIconColor: neutrals.dashboard.text,
                  pageIconInactiveColor: neutrals.legendPageIconInactive,
              };

        // 'asset' has no legend: the pie takes the room (the icons and the tooltip name the slices).
        const noLegend = mode === 'asset';
        const pieCenter = noLegend ? ['50%', '50%'] : legendBelow ? ['50%', '40%'] : ['35%', '50%'];
        const pieRadius = noLegend ? ['30%', '70%'] : legendBelow ? ['25%', '55%'] : ['35%', '70%'];

        // Inner label — sector: emoji only (from the sector store, in the display name); type: PNG icon via rich text;
        // asset: the asset's icon (own, else its type's), through rich text too.
        const labelConfig: any =
            mode === 'asset'
                ? {
                      show: true,
                      position: 'inner',
                      formatter: (params: any) => `{${assetIconKey(params.data?.assetId ?? null)}|}`,
                      rich: richStyles,
                      backgroundColor: ALLOCATION_CHART_COLORS.iconBubble,
                      borderRadius: 20,
                      padding: [4, 4],
                  }
                : mode === 'sector'
                  ? {
                        show: true,
                        position: 'inner',
                        // Show only the emoji (first token before the space in display name)
                        formatter: (params: any) => {
                            const first = (params.name as string).split(' ')[0];
                            // If it looks like an emoji (non-ASCII), use it; otherwise skip
                            return first && first.codePointAt(0)! > 127 ? first : '';
                        },
                        fontSize: 14,
                        backgroundColor: ALLOCATION_CHART_COLORS.iconBubble,
                        borderRadius: 20,
                        padding: [4, 4],
                    }
                  : {
                        show: true,
                        position: 'inner',
                        formatter: (params: any) => {
                            // Bugfix: use the raw backend type carried on the data item
                            // (params.data.rawName) instead of re-deriving a key from
                            // params.name (already translated — would produce a mismatched
                            // key for languages whose translation differs from the enum,
                            // e.g. IT/FR/ES "Crowdfunding" -> "CROWDFUNDING" != "CROWDFUND").
                            const rawSource = params.data?.rawName ?? params.name;
                            const rawKey = (rawSource as string).toUpperCase().replace(/[^A-Z_]/g, '');
                            return `{img_${rawKey}|}`;
                        },
                        rich: richStyles,
                        backgroundColor: ALLOCATION_CHART_COLORS.iconBubble,
                        borderRadius: 20,
                        padding: [4, 4],
                    };

        // Build amount lookup by display name for tooltip
        const amountByName: Record<string, number> = {};
        for (const item of chartData) {
            amountByName[item.name] = item.amount;
        }

        // Tooltip — emoji + translated label + percentage + absolute amount (on new line)
        const tooltipFormatter = (params: any) => {
            // The data item carries its own amount. With two rings a family and its pure
            // member share a display name ("Bonds") but not an amount, so a lookup by
            // name would give the family's arc the member's figure or vice versa.
            // A family arc with no figure says `null`: never the amount of the member that shares its name.
            const absAmount = params.data?.amount !== undefined ? params.data.amount : amountByName[params.name];
            const amountLine = absAmount != null && absAmount > 0 ? `<br/><span style="font-size:11px;opacity:0.8">${escapeHtml(formatCurrencyAmountPlain(absAmount, currency, {showSign: false}))}</span>` : '';
            if (mode === 'type') {
                // Bugfix: same as above — use the raw backend type from the data item
                // rather than re-deriving from the already-translated params.name.
                const rawSource = params.data?.rawName ?? params.name;
                const rawKey = (rawSource as string).toUpperCase().replace(/[^A-Z_]/g, '');
                // On the rings the arc carries its own caption: "ETF azionario", or the
                // generic member of a split family, which must not read as the family.
                const translated = params.data?.caption ?? (tr(`assets.types.${rawKey}`) || params.name);
                // One icon, the type's own: a subtype's is K's composite, which already names
                // its vehicle and its content (the review of R12, 24/09/2026, asked for both).
                const iconUrl = getAssetTypeIconUrl(rawKey);
                const iconHtml = `<img src="${escapeHtml(iconUrl)}" style="width:14px;height:14px;vertical-align:middle;margin-right:5px;">`;
                // T-3c: the same first line as the asset pie's, the icon then the type's badge (without the type's icon: it is
                // already beside it), the name on its own line. The Liquidity slice is the cash, not an asset type, but it wears
                // the Liquidity badge (R-6): the badge helper maps `LIQUIDITY` to the cash's own roles.
                const hasBadge = (ASSET_TYPES as readonly string[]).includes(rawKey) || rawKey === LIQUIDITY_KEY;
                const badgeLine = hasBadge ? `<span style="display:inline-flex;align-items:center;gap:4px;vertical-align:middle">${iconHtml}${assetTypeBadgeHtml(rawKey, tr(`assets.types.${rawKey}`) || rawKey, {icon: false})}</span><br/>` : '';
                // The shading says "this belongs to that mass"; this line says how big
                // the mass is. Only when there is actually a sibling — otherwise it
                // would restate the slice's own number.
                const groupSize: number = params.data?.groupSize ?? 1;
                const primaryKey: string | undefined = params.data?.primaryKey;
                // On the outer ring the family is the whole point, even as a family of
                // one. On the inner ring it would restate the arc's own number.
                const onOuterRing = params.data?.ringRole === 'member';
                const showParent = rings ? onOuterRing : groupSize > 1;
                let parentLine = '';
                if (showParent && primaryKey) {
                    const parentI18nKey = `assets.types.${primaryKey}`;
                    const parentTranslated = tr(parentI18nKey);
                    const parentLabel = parentTranslated !== parentI18nKey ? parentTranslated : primaryKey;
                    // Same precision as the member's own figure: two decimals beside one read
                    // as two different quantities (review of R12, 24/09/2026).
                    const parentTotal: number | null = params.data?.primaryTotal ?? null;
                    const parentShare = parentTotal === null ? '—' : formatPercent(roundedPercent(parentTotal), {digits: 2, signed: false, trim: true});
                    parentLine = `<br/><span style="font-size:11px;opacity:0.7">↳ ${escapeHtml(parentLabel)} ${parentShare}</span>`;
                }
                // A ring's arc says its own share; `value` is its angle, which on a family arc is the members' sum.
                const ownShare: number | null = params.data?.share !== undefined ? params.data.share : Number(params.value);
                const ownPercent = ownShare === null ? '—' : formatPercent(ownShare, {digits: 2, signed: false, trim: true});
                const nameLine = `${escapeHtml(String(translated))}: ${ownPercent}${amountLine}${parentLine}`;
                return hasBadge ? `${badgeLine}${nameLine}` : `${iconHtml}${nameLine}`;
            }
            if (mode === 'asset') {
                // The icon of the slice: the asset's own once it is known to load, else its type's (the cash: Liquidity).
                const slice = {assetId: params.data?.assetId ?? null, iconUrl: params.data?.iconUrl ?? null, assetType: params.data?.assetType ?? null};
                const drawnIcon = assetSliceIconUrl(slice, iconProbe.loaded);
                const iconHtml = `<img src="${escapeHtml(drawnIcon)}" alt="" style="width:14px;height:14px;vertical-align:middle;margin-right:5px;">`;
                const nameLine = `${escapeHtml(String(params.name ?? ''))}: ${formatPercent(Number(params.value), {digits: 2, signed: false, trim: true})}${amountLine}`;
                // T-3: an asset's first line is its icon and its type's badge (without the type's icon: the slice's is beside it);
                // the name follows on its own line. The cash slice (no id) wears the Liquidity badge, as on the type pie (R-6);
                // an asset with no type keeps one line.
                const badgeType = slice.assetId === null ? LIQUIDITY_KEY : slice.assetType;
                if (!badgeType) return `${iconHtml}${nameLine}`;
                const badge = assetTypeBadgeHtml(badgeType, tr(`assets.types.${badgeType}`) || badgeType, {icon: false});
                return `<span style="display:inline-flex;align-items:center;gap:4px;vertical-align:middle">${iconHtml}${badge}</span><br/>${nameLine}`;
            }
            // Sector: display name already contains the emoji prefix
            return `${escapeHtml(String(params.name ?? ''))}: ${formatPercent(Number(params.value), {digits: 2, signed: false, trim: true})}${amountLine}`;
        };

        const option: echarts.EChartsOption = {
            ...CHART_ANIMATION_CONFIG,
            ...(opts.skipAnimation ? {animation: false} : {}),
            tooltip: {
                trigger: 'item',
                formatter: tooltipFormatter,
                position: tooltipPositionAboveFinger,
                backgroundColor: neutrals.tooltip.box.background,
                borderColor: neutrals.tooltip.box.border,
                textStyle: {color: neutrals.tooltip.box.text, fontSize: 12},
            },
            legend: noLegend ? {show: false} : legendConfig,
            series: rings
                ? ringSeries()
                : [
                      {
                          type: 'pie',
                          radius: pieRadius,
                          center: pieCenter,
                          avoidLabelOverlap: true,
                          padAngle: 1,
                          itemStyle: {
                              borderRadius: 4,
                              borderColor: neutrals.allocation.sliceBorder,
                              borderWidth: 2,
                          },
                          label: labelConfig,
                          labelLayout: {hideOverlap: true},
                          // A slice too thin for its icon draws none (the tooltip names it).
                          ...(mode === 'asset' ? {minShowLabelAngle: 12} : {}),
                          emphasis: {
                              // Tooltip is sufficient on hover — hide inner label instead of replacing it with text
                              label: {show: false},
                              scaleSize: 5,
                          },
                          labelLine: {show: false},
                          data: chartData,
                      },
                  ],
        };

        // The two rings of D72, as the developer chose them on 24/09/2026 (R12, option B):
        //
        // - `alloc-base`, the inner ring: one arc per family, with the family's icon;
        // - `alloc-outer`, a thinner ring **separated** from it by a visible gap: the
        //   members of the split families, each with a caption outside, and an invisible
        //   filler under every other family. A first version drew the outer band glued
        //   to the inner one to avoid a seam; from outside it read as one ring, and on a
        //   small slice the member's icon covered the band — rejected in review.
        //
        // No angular padding on either ring: `padAngle` removes one pad per arc, and the
        // rings do not have the same number of arcs — padded, they would drift apart. The
        // white border separates the slices instead, identically on both rings.
        function ringSeries(): echarts.PieSeriesOption[] {
            const [start, end] = pieRadius.map((value) => Number.parseFloat(value));
            const span = end - start;
            const innerEnd = `${start + span * 0.67}%`;
            const outerStart = `${start + span * 0.8}%`;
            const border = {borderRadius: 4, borderColor: neutrals.allocation.sliceBorder, borderWidth: 2};
            const shared = {type: 'pie' as const, center: pieCenter, avoidLabelOverlap: true, padAngle: 0, itemStyle: border, labelLayout: {hideOverlap: true}};
            const captionConfig = {
                show: true,
                position: 'outside' as const,
                formatter: (params: any) => `${params.data?.caption ?? params.name}\n${formatPercent(Number(params.value), {digits: 2, signed: false, trim: true})}`,
                fontSize: 11,
                lineHeight: 14,
                color: neutrals.allocation.caption,
            };
            return [
                // Family icons only where they fit: a 0.01% "Liquidity" arc would otherwise
                // wear an icon wider than itself, drawn across its neighbours. 18° is 5% of
                // the circle, the threshold of the mockup the developer approved.
                {...shared, id: 'alloc-base', radius: [pieRadius[0], innerEnd], label: labelConfig, labelLine: {show: false}, minShowLabelAngle: 18, emphasis: {label: {show: false}, scaleSize: 5}, data: baseRingData},
                {...shared, id: 'alloc-outer', radius: [outerStart, pieRadius[1]], label: captionConfig, labelLine: {show: true, length: 8, length2: 8}, emphasis: {scaleSize: 3}, data: outerRingData},
            ];
        }

        // Replace the series only when the layout switches between one ring and two:
        // merged by index, the old ring series would otherwise stay on screen.
        // A change of mode replaces everything: merged, the outer ring of Type, the hidden legend of Asset and the
        // formatters that read type icons would stay under the new slices.
        const layoutSwitched = mode === 'type' && rings !== lastRings;
        chartInstance.setOption(option, modeSwitched ? {notMerge: true} : layoutSwitched ? {notMerge: false, replaceMerge: ['series']} : {notMerge: false});
        lastRings = mode === 'type' ? rings : false;
        lastMode = mode;
        chartFullyInitialized = true;
        lastDark = isDark;
        lastLocale = locale;
        lastEmojiVersion = emojiVersion;
        applyPointed();
        if (needsInitialLayoutStabilityPass) {
            needsInitialLayoutStabilityPass = false;
            scheduleFirstRenderStabilityFix(chartInstance, chartContainer);
        }
    }
</script>

<div bind:this={chartContainer} class="w-full" style="height: {height};"></div>
