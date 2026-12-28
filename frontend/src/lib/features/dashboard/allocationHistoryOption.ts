/**
 * The option AllocationHistoryChart hands ECharts: one stacked area per category (per family, on the type dimension), its
 * colours and labels, the tooltip of a day, the axes and the dataZoom.
 *
 * The component hands in a view: what it holds at the moment it builds (the theme, the zoomed range, the axis policy it
 * measured) and, for what a tooltip reads when it is shown, getters (the resolution, the line shape, the pointed day).
 * `scope` is the chart's own element, where the colour roles are read, so a themed chart inside another scope keeps its
 * colours.
 *
 * @module features/dashboard/allocationHistoryOption
 */

import {translateOr} from '$lib/utils/core/translateOr';
import type * as echarts from 'echarts';
import {buildAllocationHierarchy} from '$lib/components/charts/allocationHierarchy';
import {CHART_ANIMATION_CONFIG, namedPoint} from '$lib/components/charts/echartsAnimationConfig';
import {buildRemainderRow, buildTooltipByThreshold, buildTooltipHeader, buildTooltipRow, buildTooltipTheme, tooltipPositionSide, type TooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {sumOf} from '$lib/utils/core/sumOf';
import {applyLineShape, type LineShape} from '$lib/components/charts/lineShape';
import {bucketSpanUpTo, formatMonthLabel} from '$lib/components/charts/priceChartHelpers';
import type {buildResponsiveXAxisPolicy} from '$lib/components/charts/responsiveXAxis';
import type {ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {debug} from '$lib/debug';
import {getAssetTypeEmoji} from '$lib/features/dashboard/allocationTypeEmoji';
import {getCountryInfo} from '$lib/stores/reference/countryStore';
import {getSectorEmoji} from '$lib/stores/reference/sectorStore';
import {categoryColor, countryColors, COUNTRY_SEQUENCE, LINE_SEQUENCE, isMissingCategory, isUnclassifiedCountry, sequenceColor} from '$lib/theme/chartCategories';
import {shadePoles} from '$lib/theme/chartShades';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {withHexAlpha} from '$lib/theme/colorAlpha';
import {NO_DATA_BACKGROUND, noDataFill} from '$lib/theme/missingHatch';
import {chartRoles} from '$lib/theme/roleColors';
import {assetTypeFamily, sectorI18nKey} from '$lib/utils/assetTypes';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatDay, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {indexHoldingDay} from '$lib/utils/stepSeries';
import {buildDataZoomOption, type AggregatedAllocationDataset, type AllocationHistoryPoint, type LogicalRange, type SeriesStyle, type TemporalBucketRow} from './allocationHistoryData';

/** A translator: a key and, for a message with a placeholder, its values. */
export type AllocationTranslate = (key: string, options?: {values?: Record<string, string>}) => string;

/** What a category's name and emoji depend on. */
export interface AllocationLabelView {
    dimension: 'type' | 'sector' | 'geo' | 'asset';
    t: AllocationTranslate;
    _: AllocationTranslate;
}

/** What the colour of a category depends on. */
export interface AllocationStyleView {
    dimension: 'type' | 'sector' | 'geo' | 'asset';
    /** The history, as the caller sent it: the asset dimension reads each asset's id off it. */
    data: readonly AllocationHistoryPoint[];
    /** Asset dimension only: the colour rank of each asset id. */
    colorRanks?: ReadonlyMap<number, number>;
    /** Geography only: the order the countries take their colours in. */
    colorOrder: readonly string[] | null;
    /** The chart's own element, where the colour roles are read. */
    scope: HTMLElement | undefined;
}

export interface AllocationOptionView extends AllocationLabelView, AllocationStyleView {
    isDark: boolean;
    skipAnimation: boolean;
    /** A stretch of days shaded over the areas, both included. */
    highlight: {from: string; through: string} | null;
    /** What a tooltip reads when it is shown, not when the option is built. */
    resolution: () => ChartResolution;
    lineShape: () => LineShape;
    pointedDay: () => string | null;
    /** The range the chart shows, for the dataZoom. */
    logicalRange: LogicalRange | null;
    /** The time axis' plan and the grid's right edge, which the component measured (and keeps, to follow a resize). */
    xAxisPolicy: ReturnType<typeof buildResponsiveXAxisPolicy>;
    gridRight: number | string;
}

// Every category wears its own colour (GR1 of the designer's round 2, D-T17), read through
// `categoryColor` (lib/theme/chartCategories): a family or a sector is the same colour as in
// the pie, whatever its rank, in every portfolio, broker and period. The countries have no
// colour of their own: they take the country sequence by rank (round 3, §1.4), a GR4 shade
// of it past the fourteenth, never a silent repeat; the unclassified one keeps its own.

/**
 * What is sold short: the reserved component both histories send, below zero, in every dimension (SH-5). No category:
 * no emoji, the colour of «unclassified», its own translated name.
 */
const SHORTS_BUCKET = 'Short';

/** The emoji or icon label for a category. */
export function categoryEmoji(dimension: AllocationOptionView['dimension'], rawName: string): string {
    if (rawName === SHORTS_BUCKET) return '';
    if (dimension === 'sector') return getSectorEmoji(rawName);
    if (dimension === 'geo') {
        if (rawName === 'Other' || rawName === 'Unknown') return '🏳️';
        return getCountryInfo(rawName).flag_emoji || '🌍';
    }
    if (dimension === 'type') return getAssetTypeEmoji(rawName);
    return '';
}

/** Localize category label. Temporal resolution pipeline stays fully separate. */
export function localizeName({dimension, t, _}: AllocationLabelView, rawName: string): string {
    if (rawName === SHORTS_BUCKET) return translateOr(t, 'dashboard.allocationShortsSeries', rawName);
    if (dimension === 'geo') {
        // Two entries, two names: what a provider files under «Other» has data, what is hatched has none.
        if (rawName === 'Unknown') return translateOr(t, 'sectors.Unknown', rawName);
        if (rawName === 'Other') return _('common.other') || 'Other';
        const info = getCountryInfo(rawName);
        return info.name || rawName;
    }
    if (dimension === 'sector') {
        const key = `sectors.${sectorI18nKey(rawName)}`;
        return translateOr(t, key, rawName);
    }
    if (dimension === 'type') {
        // The engine injects the cash slice as "Liquidity" (capitalized) while every
        // other type is an uppercase enum — normalize so `assets.types.LIQUIDITY`
        // resolves instead of leaking the raw i18n path into the chart.
        const key = `assets.types.${rawName.toUpperCase()}`;
        return translateOr(t, key, rawName);
    }
    return rawName;
}

/**
 * Every day of the header is written in the interface language, never as raw ISO (plan 52, C2). The week
 * still running ends on its last day with data, never on the Sunday still to come: the price charts' rule.
 */
function buildAllocationTooltipHeader(row: TemporalBucketRow, mutedColor: string, resolution: ChartResolution, t: AllocationTranslate): string {
    if (resolution === 'weekly') {
        const span = bucketSpanUpTo(row.date, row);
        return (
            buildTooltipHeader(t('chart.tooltip.weekRange', {values: {start: formatDay(span.bucketStart), end: formatDay(span.bucketEnd)}}), mutedColor, {from: span.bucketStart, to: span.bucketEnd}) + buildTooltipHeader(t('chart.tooltip.valueAt', {values: {date: formatDay(row.date)}}), mutedColor)
        );
    }

    if (resolution === 'monthly') {
        return buildTooltipHeader(t('chart.tooltip.monthLabel', {values: {month: formatMonthLabel(row.bucketStart)}}), mutedColor, {from: row.bucketStart, to: row.date}) + buildTooltipHeader(t('chart.tooltip.valueAt', {values: {date: formatDay(row.date)}}), mutedColor);
    }

    return buildTooltipHeader(formatDayWithWeekday(row.date), mutedColor, {from: row.date, to: row.date});
}

/** Whether an area stands for missing data: hatched, like its slice in the pie. An asset never does, whatever its name. */
function isMissing({dimension}: Pick<AllocationLabelView, 'dimension'>, id: string): boolean {
    return dimension !== 'asset' && isMissingCategory(id);
}

/** What the dot of a tooltip row is painted with. */
function dotOf(view: AllocationLabelView, {id, color}: Pick<SeriesStyle, 'id' | 'color'>): string {
    return isMissing(view, id) ? NO_DATA_BACKGROUND : color;
}

function displayName(view: AllocationLabelView, rawName: string): string {
    const emoji = categoryEmoji(view.dimension, rawName);
    const localized = localizeName(view, rawName);
    return emoji ? `${emoji} ${localized}` : localized;
}

/** One entry per asset family, in the hierarchy's group order, with the family's own colour and its raw members. */
function familyStyling(dataset: AggregatedAllocationDataset, isDark: boolean, scope: HTMLElement | undefined): SeriesStyle[] {
    const hierarchy = buildAllocationHierarchy(
        // The shorts are no asset type: left in, they would be netted into a family.
        dataset.sortedNames.filter((name) => name !== SHORTS_BUCKET).map((name) => ({key: name, weight: dataset.avgWeights[name] ?? 0, item: name})),
        // One area per family and no shades (D375): a member never needs a colour of its own here.
        {resolvePrimary: assetTypeFamily, colorOf: (primary) => categoryColor('type', primary, isDark, scope), shade: (base) => base},
    );
    const families: SeriesStyle[] = [];
    for (const entry of hierarchy) {
        const current = families[families.length - 1];
        // A group's first member has depth 0, so its colour is the family's own.
        if (current && current.id === entry.primary) current.members.push(entry.item);
        else families.push({id: entry.primary, color: entry.color, members: [entry.item]});
    }
    if (dataset.sortedNames.includes(SHORTS_BUCKET)) families.push({id: SHORTS_BUCKET, color: categoryColor('sector', 'Unknown', isDark, scope), members: [SHORTS_BUCKET]});
    return families;
}

/**
 * One entry per asset, named as sent. An asset takes the colour of its rank in `colorRanks` (the pie's rule: the
 * designer's sequence, a shade of it past the last); the cash slice, which has no id, keeps the Liquidity colour,
 * and an id without a rank the Unknown one.
 */
function assetStyling(dataset: AggregatedAllocationDataset, isDark: boolean, view: AllocationStyleView): SeriesStyle[] {
    const {data, colorRanks, scope} = view;
    const idByName = new Map<string, number | null>();
    for (const point of data) for (const component of point.components) if (!idByName.has(component.name) || idByName.get(component.name) == null) idByName.set(component.name, component.id ?? null);
    const poles = shadePoles(isDark, chartRoles(isDark, scope).color('--lf-surface-card'));
    return dataset.sortedNames.map((name) => {
        const id = idByName.get(name) ?? null;
        const rank = id == null ? undefined : colorRanks?.get(id);
        const color = id == null ? categoryColor('type', 'Liquidity', isDark, scope) : rank === undefined ? categoryColor('type', 'Unknown', isDark, scope) : sequenceColor(LINE_SEQUENCE, rank, isDark, poles, scope);
        return {id: name, color, members: [name]};
    });
}

/**
 * One entry per sector, or per country, each with its colour. A sector wears its own; a country has none: it takes
 * the country sequence (§1.4) by rank among the classified countries, a GR4 shade of it past the fourteenth (GR5),
 * while the unclassified one keeps its own colour.
 */
function keyedStyling(dataset: AggregatedAllocationDataset, isDark: boolean, view: AllocationStyleView): SeriesStyle[] {
    const {dimension, colorOrder, scope} = view;
    if (dimension === 'asset') return assetStyling(dataset, isDark, view);
    if (dimension === 'sector') return dataset.sortedNames.map((name) => ({id: name, color: categoryColor('sector', name, isDark, scope), members: [name]}));
    const poles = shadePoles(isDark, chartRoles(isDark, scope).color('--lf-surface-card'));
    const rounds = COUNTRY_SEQUENCE.length * 7;
    // The caller's order first (a profile ranks over its whole history, whatever the resolution), then the rest in the chart's own.
    const order = colorOrder ? [...colorOrder, ...dataset.sortedNames.filter((name) => !colorOrder.includes(name))] : dataset.sortedNames;
    const colors = countryColors(order, isDark, poles, scope);
    const rank = order.filter((name) => !isUnclassifiedCountry(name)).length;
    const styling = dataset.sortedNames.map((name) => ({id: name, color: colors.get(name) ?? categoryColor('sector', 'Unknown', isDark, scope), members: [name]}));
    // The sequence and its six shades give 98 colours: past them a colour comes back. Announce it rather than let it pass.
    if (rank > rounds) debug.warn('AllocationHistoryChart', `${rank} countries for ${rounds} distinct colours: ${rank - rounds} repeat an earlier colour`);
    return styling;
}

/**
 * The type tooltip under D375: families ranked by the day's value, then, under a family,
 * the members present that day — the generic one first, captioned as the pie captions it,
 * then the subtypes by value. A family holding only its own key is a single row. More
 * than six families: the top five and the rest summed, as before.
 */
function buildFamilyTooltipRows(styling: readonly SeriesStyle[], dataset: AggregatedAllocationDataset, idx: number, theme: TooltipTheme, remainingLabel: string, view: AllocationLabelView): string {
    const valueAt = (key: string) => dataset.rawDataByName[key]?.[idx] ?? 0;
    const percent = (value: number) => formatPercent(value, {digits: 1, signed: false});
    const families = styling
        .map((family) => {
            const members = family.members.map((key) => ({key, value: valueAt(key), pure: key.toUpperCase() === family.id})).filter((member) => Math.abs(member.value) > 0.01);
            return {...family, members, value: sumOf(members, (member) => member.value)};
        })
        .filter((family) => Math.abs(family.value) > 0.01)
        .sort((left, right) => right.value - left.value);
    // Negative cash (decision 49) is listed on its own, after the positives: the top-five rule and «Remaining» count
    // the positive families only, so an overdraft is never folded into a sum of holdings.
    const positives = families.filter((family) => family.value > 0);
    const negatives = families.filter((family) => family.value < 0);
    const shown = positives.length <= 6 ? positives : positives.slice(0, 5);
    const rest = positives.slice(shown.length);

    const familyHtml = (family: (typeof families)[number]): string => {
        let rows = buildTooltipRow(escapeHtml(displayName(view, family.id)), percent(family.value), dotOf(view, family));
        if (!(family.members.length === 1 && family.members[0].pure)) {
            const ordered = [...family.members].sort((left, right) => (left.pure !== right.pure ? (left.pure ? -1 : 1) : right.value - left.value));
            for (const member of ordered) {
                const label = member.pure ? view.t('dashboard.allocationGeneric', {values: {type: localizeName(view, family.id)}}) : displayName(view, member.key);
                rows += `<div data-allocation-member="${escapeHtml(member.key)}" style="padding-left:16px">${buildTooltipRow(escapeHtml(label), percent(member.value))}</div>`;
            }
        }
        return `<div data-allocation-family="${escapeHtml(family.id)}">${rows}</div>`;
    };

    let html = shown.map(familyHtml).join('');
    html += buildRemainderRow(remainingLabel, rest, percent, theme);
    return html + negatives.map(familyHtml).join('');
}

export function buildAllocationOption(dataset: AggregatedAllocationDataset, view: AllocationOptionView): echarts.EChartsOption {
    const {isDark, skipAnimation, scope, dimension, highlight, xAxisPolicy, gridRight} = view;
    const neutrals = chartNeutrals(isDark, scope);
    const textColor = neutrals.dashboard.text;
    const gridColor = neutrals.dashboard.gridLine;
    const tooltipBg = neutrals.tooltip.box.background;
    const tooltipBorder = neutrals.tooltip.box.border;

    // Order and colour are decided together, once, and consumed by both the
    // series and the tooltip — they must not drift apart.
    //
    // By type, one area per family (D375, developer, 05/10/2026: «Una sola area per
    // famiglia (ETF = somma di tutti), con i sottotipi solo nel tooltip»). The family
    // order is the pie's, from buildAllocationHierarchy by vehicle, and so is its colour,
    // its own (GR1); no member is shaded here, so the stack never shows two
    // near-identical bands that read as an overlap.
    //
    // Deliberately not cached on the dataset: the dataset survives theme
    // changes, the colours do not.
    const categories: SeriesStyle[] = dimension === 'type' ? familyStyling(dataset, isDark, scope) : keyedStyling(dataset, isDark, view);
    const styling = categories.map((entry) => (entry.id === SHORTS_BUCKET ? {...entry, color: categoryColor('sector', 'Unknown', isDark, scope)} : entry));

    const series: echarts.SeriesOption[] = applyLineShape(
        styling.map(({id, color, members}) => {
            const emoji = categoryEmoji(dimension, id);
            const averageWeight = sumOf(members, (member) => dataset.avgWeights[member] ?? 0);
            const showLabel = averageWeight >= 3 && emoji;

            return {
                id,
                name: displayName(view, id),
                type: 'line',
                stack: 'allocation',
                // Positives stack up from 0, a negative cash share down from it (decision 49): said, not left to the default.
                stackStrategy: 'samesign',
                data:
                    members.length === 1
                        ? dataset.seriesDataByName[members[0]]
                        : dataset.rows.map((row) =>
                              namedPoint(
                                  row.date,
                                  sumOf(members, (member) => row.valuesByName[member] ?? 0),
                              ),
                          ),
                symbol: 'none',
                lineStyle: {color, width: 1, opacity: 0.7},
                // The hatch is opaque: seen through, its lines would fall under 3:1 on the card.
                areaStyle: isMissing(view, id) ? {color: noDataFill(isDark, scope), opacity: 1} : {color: withHexAlpha(color, '88')},
                itemStyle: {color},
                emphasis: {focus: 'series'},
                label: showLabel
                    ? {
                          show: true,
                          position: 'inside',
                          formatter: () => emoji,
                          fontSize: 14,
                          color: neutrals.allocation.historyAreaLabel,
                          textShadowColor: neutrals.allocation.historyAreaLabelShadow,
                          textShadowBlur: 2,
                      }
                    : {show: false},
            };
        }),
        view.lineShape(),
    );
    // The stretch the caller asks to see (87 B3), on the first area: one shade over the whole stack
    if (highlight && series.length > 0) {
        const focus = chartRoles(isDark, scope).color('--lf-focus');
        series[0] = {...series[0], markArea: {silent: true, itemStyle: {color: withHexAlpha(focus, '22'), borderColor: focus, borderWidth: 1}, data: [[{xAxis: highlight.from}, {xAxis: highlight.through}]]}} as echarts.SeriesOption;
    }

    return {
        ...(skipAnimation ? {animation: false, animationDuration: 0, animationDurationUpdate: 0} : CHART_ANIMATION_CONFIG),
        backgroundColor: 'transparent',
        grid: {left: '3%', right: gridRight, bottom: '40px', top: '10px', containLabel: true},
        tooltip: {
            trigger: 'axis',
            // Bugfix: `appendToBody` moves the tooltip DOM to `document.body`, which
            // requires ECharts/zrender to convert our chart-local position into
            // document-absolute coordinates (accounting for scroll) — the exact same
            // class of bug already fixed once in PriceChartFull.svelte (see commit
            // fcdd89e8: "Fix mobile tooltip scroll offset ... instead of
            // cursor-relative positioning that shifted with vertical scroll") and again
            // in GrowthChart.svelte, by dropping `appendToBody` entirely. Without it,
            // the tooltip stays nested inside this chart's own container (forced to
            // `position:relative`), scrolling as ONE unit with the rest of the page —
            // no coordinate conversion needed at all, so it can't drift out of sync
            // with scroll. Not needed for clipping either: this card (AllocationPanel)
            // has no `overflow-hidden` ancestor around the chart itself.
            confine: true,
            position: tooltipPositionSide,
            // `snap: false`: the pointer's own day, which the tooltip of a step line reads (`pointedDay`).
            axisPointer: {type: 'line', snap: false, lineStyle: {color: neutrals.axisPointer.line}},
            backgroundColor: tooltipBg,
            borderColor: tooltipBorder,
            borderWidth: 1,
            textStyle: {color: neutrals.tooltip.box.text, fontSize: 12},
            formatter: (params: unknown) => {
                const items = Array.isArray(params) ? params : [params];
                // The steps themselves: the row holding the day the pointer is on, not the drawn row nearest to it.
                const day = view.lineShape() === 'steps' ? view.pointedDay() : null;
                const idx = day !== null ? indexHoldingDay(dataset.rows, day) : ((items[0] as {dataIndex?: number} | undefined)?.dataIndex ?? 0);
                const row = dataset.rows[idx];
                if (!row) return '';

                const theme = buildTooltipTheme(isDark, scope);
                const header = buildAllocationTooltipHeader(day !== null ? {...row, date: day, bucketStart: day, bucketEnd: day} : row, theme.mutedColor, view.resolution(), view.t);
                const remainingLabel = view._('common.remaining') || 'Remaining';
                if (dimension === 'type') return header + buildFamilyTooltipRows(styling, dataset, idx, theme, remainingLabel, view);

                const allItems = styling
                    .map((entry) => ({
                        name: displayName(view, entry.id),
                        value: dataset.rawDataByName[entry.id]?.[idx] ?? 0,
                        color: dotOf(view, entry),
                    }))
                    .filter((item) => Math.abs(item.value) > 0.01);
                // Negative cash (decision 49) gets its own rows, after the others: a share below zero is never part of «Remaining».
                const negativeRows = allItems
                    .filter((item) => item.value < 0)
                    .map((item) => buildTooltipRow(escapeHtml(item.name), formatPercent(item.value, {digits: 1, signed: false}), item.color))
                    .join('');

                return (
                    header +
                    buildTooltipByThreshold(
                        allItems.filter((item) => item.value > 0),
                        3,
                        theme,
                        remainingLabel,
                    ) +
                    negativeRows
                );
            },
        },
        legend: {
            bottom: 0,
            left: 'center',
            textStyle: {color: textColor, fontSize: 14},
            itemWidth: 12,
            itemHeight: 8,
            type: 'scroll',
            width: '90%',
            pageTextStyle: {color: textColor},
            pageIconColor: textColor,
            pageIconInactiveColor: neutrals.legendPageIconInactive,
            // Every series, in order: a hatched area has a swatch of its area, since the usual line and dot cannot show it.
            data: styling.map(({id}) => (isMissing(view, id) ? {name: displayName(view, id), icon: 'roundRect', itemStyle: {color: noDataFill(isDark, scope)}} : {name: displayName(view, id)})),
        },
        dataZoom: buildDataZoomOption(dataset, view.logicalRange),
        xAxis: {
            type: 'time',
            axisPointer: {snap: false},
            ...(xAxisPolicy.compact ? {splitNumber: xAxisPolicy.splitNumber} : {}),
            axisLabel: {color: textColor, fontSize: 14, rotate: 0, formatter: xAxisPolicy.formatter, ...(xAxisPolicy.axisLabel ?? {})},
            axisLine: {lineStyle: {color: gridColor}},
            splitLine: {show: false},
        },
        yAxis: {
            type: 'value',
            // Shares of the NET total: with negative cash the positives add up above 100 and the cash sits below 0
            // (decision 49), so the bounds follow the stack, to the next ten. Within a point of 0–100 they stay there:
            // shares rounded to two decimals can add up to 100.01, which must not open a new band of axis.
            min: (extent: {min: number}) => (extent.min >= -1 ? 0 : Math.floor(extent.min / 10) * 10),
            max: (extent: {max: number}) => (extent.max <= 101 ? 100 : Math.ceil(extent.max / 10) * 10),
            axisLabel: {color: textColor, fontSize: 14, formatter: (value: number) => formatPercent(value, {digits: 2, signed: false, trim: true})},
            axisLine: {show: false},
            splitLine: {lineStyle: {color: gridColor, type: 'dashed'}},
        },
        series,
    };
}
