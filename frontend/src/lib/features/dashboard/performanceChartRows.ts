/**
 * The rows of the Performance chart: what a position or an «other effect» of the period becomes on the chart (`ChartRow`),
 * how a narrow container splits each row into a label slot and a bar slot (`DisplaySlot`), and the bound of the x axis.
 * Pure: `PerformanceChart.svelte` keeps the state and the rendering, and the series, tooltip and label modules read these rows.
 */
import {safeDecimal, safeNumber, safeString} from '$lib/types';

export interface AssetPeriodContribution {
    asset_id: number;
    asset_name: string;
    asset_ticker?: string | (string | null)[] | null;
    asset_type: string;
    /** None for an asset summed over several brokers (project 74, «Globale»). */
    broker_id: number | (number | null)[] | null;
    broker_name: string | (string | null)[] | null;
    period_unrealized_delta?: string | (string | null)[] | null;
    period_realized_gain_loss?: string | (string | null)[] | null;
    period_income?: string | (string | null)[] | null;
    period_fees_taxes?: string | (string | null)[] | null;
    period_pnl?: string | (string | null)[] | null;
    period_pnl_percent?: string | (string | null)[] | null;
    period_unrealized_delta_percent?: string | (string | null)[] | null;
    period_realized_gain_loss_percent?: string | (string | null)[] | null;
    period_income_percent?: string | (string | null)[] | null;
    period_fees_taxes_percent?: string | (string | null)[] | null;
    start_value?: string | (string | null)[] | null;
    end_value?: string | (string | null)[] | null;
    is_fully_sold?: boolean;
}

export interface OtherPeriodEffect {
    description: string;
    /** The backend's fixed code of the rows told by it (`fx_on_cash`). */
    code?: string | (string | null)[] | null;
    category: 'Income' | 'Cost' | 'Other' | string;
    period_pnl: string;
    broker_id?: number | (number | null)[] | null;
    broker_name?: string | (string | null)[] | null;
}

export type ComponentKey = 'unrealized' | 'realized' | 'income' | 'costs';

export interface AssetRow {
    key: string;
    kind: 'asset';
    label: string;
    assetId: number;
    assetTicker: string | null;
    brokerName: string;
    startValue: number;
    endValue: number;
    net: number;
    /** The net's return on the period's base (the start value + what entered), as the backend gives it (`period_pnl_percent`, a fraction): null shows none. */
    netPct: number | null;
    isFullySold: boolean;
    components: Record<ComponentKey, number>;
    /** Each component's return on the same base, as the backend gives it (`period_*_percent`, fractions): null shows none. */
    componentPcts: Record<ComponentKey, number | null>;
}

export interface OtherRow {
    key: string;
    kind: 'other';
    label: string;
    /** The backend's fixed code of the rows told by it (`fx_on_cash`); null for the others. */
    code: string | null;
    category: string;
    brokerName: string | null;
    net: number;
}

export interface SectionRow {
    key: string;
    kind: 'section';
    label: string;
    net: 0;
}

export type ChartRow = AssetRow | OtherRow | SectionRow;

/** The four bar components of an asset row, in the order they stack. */
export const COMPONENT_KEYS: readonly ComponentKey[] = ['unrealized', 'realized', 'income', 'costs'];

export interface DisplaySlot {
    row: ChartRow;
    /** 'full' = desktop, label+bar on the same axis row. On mobile each
     *  chartRow becomes two consecutive axis rows: 'label' (text only,
     *  no bar) then 'bar' (bar only, no text) — giving the bar its own
     *  full-width row instead of squeezing it next to the label. */
    slot: 'full' | 'label' | 'bar';
}

// Not `safeNumber` from $lib/types: this one parses a decimal *string*
// and substitutes 0 for a missing or unparseable value, because a chart
// series cannot carry a null. Keep the two apart.
/** Local name for this chart's numeric unwrap, which treats "missing" as
 *  zero — a chart axis has no room for "unknown". The parsing itself is the
 *  shared `safeDecimal`; only the fallback is this file's own choice. */
export const parseNumberOrZero = (value: unknown): number => safeDecimal(value) ?? 0;

/** The rows of the chart, from the period's positions and effects: the largest movers first, a section row, then the effects. */
export function buildChartRows(positions: ReadonlyArray<AssetPeriodContribution>, otherEffects: ReadonlyArray<OtherPeriodEffect>, otherEffectsLabel: string): ChartRow[] {
    const assetRows: AssetRow[] = positions.map((position, index) => {
        const feesTaxes = parseNumberOrZero(position.period_fees_taxes);
        // Positive like period_fees_taxes: a cost, shown with the costs' sign as `costs` below.
        const feesTaxesPct = safeDecimal(position.period_fees_taxes_percent);
        return {
            key: `asset-${safeNumber(position.broker_id) ?? 'all'}-${position.asset_id}-${index}`,
            kind: 'asset',
            label: position.asset_name,
            assetId: position.asset_id,
            assetTicker: safeString(position.asset_ticker),
            brokerName: safeString(position.broker_name) ?? '',
            startValue: parseNumberOrZero(position.start_value),
            endValue: parseNumberOrZero(position.end_value),
            net: parseNumberOrZero(position.period_pnl),
            netPct: safeDecimal(position.period_pnl_percent),
            isFullySold: position.is_fully_sold ?? false,
            components: {
                unrealized: parseNumberOrZero(position.period_unrealized_delta),
                realized: parseNumberOrZero(position.period_realized_gain_loss),
                income: parseNumberOrZero(position.period_income),
                costs: feesTaxes === 0 ? 0 : -Math.abs(feesTaxes),
            },
            componentPcts: {
                unrealized: safeDecimal(position.period_unrealized_delta_percent),
                realized: safeDecimal(position.period_realized_gain_loss_percent),
                income: safeDecimal(position.period_income_percent),
                costs: feesTaxesPct == null || feesTaxesPct === 0 ? feesTaxesPct : -Math.abs(feesTaxesPct),
            },
        };
    });

    const effectRows: OtherRow[] = otherEffects.map((effect, index) => ({
        key: `effect-${safeNumber(effect.broker_id) ?? 'none'}-${index}`,
        kind: 'other',
        label: effect.description,
        code: safeString(effect.code),
        category: effect.category,
        brokerName: safeString(effect.broker_name),
        net: parseNumberOrZero(effect.period_pnl),
    }));

    // Sort by impact (largest movers first, gain or loss) — mirrors the same
    // convention already used by the Performance table (abs(period_pnl) desc).
    assetRows.sort((a, b) => Math.abs(b.net) - Math.abs(a.net));
    effectRows.sort((a, b) => Math.abs(b.net) - Math.abs(a.net));

    if (assetRows.length > 0 && effectRows.length > 0) {
        return [
            ...assetRows,
            {
                key: 'section-other-effects',
                kind: 'section',
                label: otherEffectsLabel,
                net: 0,
            },
            ...effectRows,
        ];
    }

    return [...assetRows, ...effectRows];
}

/** The axis rows: one per chart row, or two (a label slot, then a bar slot) on a narrow container. */
export function buildDisplayRows(chartRows: ChartRow[], isMobile: boolean): DisplaySlot[] {
    if (!isMobile) return chartRows.map((row) => ({row, slot: 'full' as const}));
    return chartRows.flatMap((row) => [
        {row, slot: 'label' as const},
        {row, slot: 'bar' as const},
    ]);
}

/** The x axis runs from minus to plus this bound: 105% of the largest magnitude on either side, at least 1. */
export function computeAxisBound(chartRows: ChartRow[]): number {
    let absoluteMax = 0;
    for (const row of chartRows) {
        if (row.kind === 'section') continue;
        if (row.kind === 'asset') {
            const positives = Object.values(row.components).reduce((sum, value) => (value > 0 ? sum + value : sum), 0);
            const negatives = Object.values(row.components).reduce((sum, value) => (value < 0 ? sum + Math.abs(value) : sum), 0);
            absoluteMax = Math.max(absoluteMax, positives, negatives, Math.abs(row.net));
        } else {
            absoluteMax = Math.max(absoluteMax, Math.abs(row.net));
        }
    }
    // 105% of the largest magnitude on either side — no "nice number" rounding
    // (niceAxisBound rounds up to the nearest 1/2/5×10^n, e.g. 2433 → 5000, which
    // was inflating the scale far beyond the data and made every bar look tiny).
    return Math.max(absoluteMax * 1.05, 1);
}

export function componentValue(row: ChartRow, componentKey: ComponentKey): number {
    return row.kind === 'asset' ? row.components[componentKey] : 0;
}

// Rounded corners must only appear on the outermost segment of each stack side
// (the one farthest from zero) — applying a static borderRadius to every series
// rounds EVERY segment's corners uniformly, which looks broken at the internal
// joints between stacked components. ECharts series-level itemStyle.borderRadius
// can't be a per-datapoint callback, so instead each data point carries its own
// itemStyle override (data items support per-item style in ECharts bar series).
export function lastPositiveKey(row: ChartRow): ComponentKey | null {
    if (row.kind !== 'asset') return null;
    let last: ComponentKey | null = null;
    for (const key of COMPONENT_KEYS) {
        if (row.components[key] > 0) last = key;
    }
    return last;
}

export function lastNegativeKey(row: ChartRow): ComponentKey | null {
    if (row.kind !== 'asset') return null;
    let last: ComponentKey | null = null;
    for (const key of COMPONENT_KEYS) {
        if (row.components[key] < 0) last = key;
    }
    return last;
}
