// The component versions whose payload the compact renderers know.
import {type JsonRecord} from './types';

// Component versions whose schema-1 payload the compact renderer knows. A version bump that changes
// only semantics text keeps the payload shape, so that version renders exactly like its v1. The lot
// and FIFO bumps (B3b) only make amounts nullable, which the generic renderer already prints as `null`; the
// reconciliation bump (C-53) only changes what `reconciled` means for a rounding-size residual. The drawdown
// bump (MF-D2) only lets a total loss keep its section with `remaining_to_peak_ratio` null. The FIFO lots and
// lot detail bumps (J-12) add the reconstruction status and the FAILED assets (identity and codes only), which
// the generic renderer prints as a scalar and a table. The price series bumps (E-AI503) add the eligible assets
// without a price series and a single asset's null currency, each with its reason code, which the continuous-series
// renderer prints with the local meaning of the code. The gap bumps (E-23: `fx.rate_ohlc`, the price components
// already at 2) add the merged runs of empty buckets, which the continuous-series renderer prints as a gap table.
// The lot bumps of EX-B1 (`*.fifo_summary`, `*.fifo_lots`, `asset.lot_detail`) give every method-dependent field as a
// FIFO/LIFO pair, which the generic renderer prints as adjacent columns (`methodPairs.ts`); the provenance bumps of
// EX-B1 only change the lot methodology text. The position bumps of EX-B2 (`*.positions`, `asset.positions_by_broker`)
// give `unit_price` as quoted, per `quote_base_quantity` units: the same payload shape. The bump of SH-6
// (`asset.position_scope`) adds the direction of each row and the text on shorts, both null without a short.
export const COMPACT_COMPONENT_VERSIONS: ReadonlyMap<string, ReadonlySet<number>> = new Map([
    ['portfolio.provenance', new Set([1, 2, 3, 4, 5])],
    ['broker.provenance', new Set([1, 2, 3, 4, 5])],
    ['portfolio.positions', new Set([1, 2, 3])],
    ['broker.positions', new Set([1, 2, 3])],
    ['portfolio.technical_prices', new Set([1, 2])],
    ['broker.technical_prices', new Set([1, 2])],
    ['asset.ohlc_returns', new Set([1, 2])],
    ['fx.rate_ohlc', new Set([1, 2])],
    ['asset.provenance', new Set([1, 2])],
    // Plan 68 D5: the classification left identity for its own component, asset.profile.
    ['asset.identity', new Set([1, 2])],
    ['asset.positions_by_broker', new Set([1, 2, 3])],
    // EX-B4: the engine's cost basis, never WAC × quantity (v2)
    ['asset.cost_value_pl', new Set([1, 2])],
    // 78 L10b: `broker_scope_mode` names where the brokers come from, OWNED_BROKERS or REQUESTED_BROKERS.
    ['asset.position_scope', new Set([1, 2, 3])],
    ['asset.lot_detail', new Set([1, 2, 3, 4, 5, 6])],
    ['portfolio.fifo_lots', new Set([1, 2, 3, 4, 5])],
    ['broker.fifo_lots', new Set([1, 2, 3, 4])],
    ['portfolio.fifo_summary', new Set([1, 2, 3, 4, 5])],
    ['broker.fifo_summary', new Set([1, 2, 3, 4])],
    // TJ-P0b: the performance rows start from the period's opening, 0, same fields (v2)
    ['portfolio.performance', new Set([1, 2])],
    ['broker.performance', new Set([1, 2])],
    ['portfolio.reconciliation', new Set([1, 2])],
    ['broker.reconciliation', new Set([1, 2])],
    // DEC-7 (EX-B3): the income total is native cash's, also when partial, with the missing pairs (v4)
    ['portfolio.income_timeline', new Set([1, 2, 3, 4])],
    ['broker.cost_efficiency', new Set([1, 2])],
    ['portfolio.drawdown_summary', new Set([1, 2, 3])],
    ['broker.drawdown_summary', new Set([1, 2])],
    ['asset.drawdown_summary', new Set([1, 2])],
    ['portfolio.asset_drawdown_snapshot', new Set([1, 2])],
    // TJ-P3: the portfolio's bad month and volatility are rows, `portfolio_history` and `todays_holdings`, and the risk
    // concentration names its volatility after today's holdings. Only v2: v1's field names have no public name any more.
    ['portfolio.risk_concentration', new Set([2])],
    ['portfolio.tail_risk', new Set([2])],
    ['portfolio.recent_volatility', new Set([2])],
    // The allocation bump (MF-C2) only lets a slice percent be null; the concentration bump (T-U9) moves two shares
    // through the one percentage formula and splits the reason code of an unavailable comparison.
    // 78 L6 S7: the cash per broker (v3); S1: the per-asset volatility in the two asset market contexts (v2); the FX summary's
    // volatility on the same definition (v2). R7 (EX-B3): the one Liquidity sentence, a text only (allocations v4,
    // concentration context v3).
    ['portfolio.allocations_cash', new Set([1, 2, 3, 4])],
    ['portfolio.asset_market_context', new Set([1, 2])],
    ['broker.asset_market_context', new Set([1, 2])],
    ['fx.market_summary', new Set([1, 2])],
    // 78 L6 S2: the asset's position row declares only what it reports (no PPO, ROC or weight) and gains the volatility
    ['asset.position_market_context', new Set([1, 2])],
    // 78 L6 S2b: the timing context's volatility on the same definition as the FX summary's (sample)
    ['fx.timing_context', new Set([1, 2])],
    // 78 L6 S2b: each bucket's volatility on the same definition (sample)
    ['fx.returns_volatility', new Set([1, 2])],
    ['broker.concentration_context', new Set([1, 2, 3])],
    // 78 L10b: the comparison's base is the user's owned brokers, whole; a broker not owned is unavailable.
    ['broker.concentration_comparison', new Set([1, 2, 3])],
    // F-AI (b): a `code` on every effect row and the portfolio's `fx_on_cash_effects`; the shape is otherwise the same.
    ['portfolio.flows_income', new Set([1, 2])],
    ['portfolio.fees_taxes', new Set([1, 2])],
    ['broker.flows_income_costs', new Set([1, 2])],
    // 78 L7: at Compact the history publishes a reduced Signal set and names the instances it does not list (v2)
    ['portfolio.technical_indicators', new Set([1, 2, 3])],
    ['broker.technical_indicators', new Set([1, 2, 3])],
    ['asset.indicators', new Set([1, 2])],
    ['fx.indicators', new Set([1, 2])],
    ['portfolio.technical_events', new Set([1, 2])],
    ['broker.technical_events', new Set([1, 2])],
    ['asset.states_events', new Set([1, 2])],
    ['fx.states_events', new Set([1, 2])],
    // A share of a zero total is null, not 0 (covered weight; technical_indicators above); asset.performance gives no
    // percentage while a broker is missing; the FX cash rows convert the amount itself, and the linked positions whose
    // value is not known and the cash without a rate are listed apart (the prompt reads as before without them).
    ['portfolio.technical_coverage', new Set([1, 2])],
    ['broker.technical_coverage', new Set([1, 2])],
    ['portfolio.technical_breadth', new Set([1, 2])],
    ['broker.technical_breadth', new Set([1, 2])],
    ['asset.performance', new Set([1, 2])],
    ['fx.exposure_base_quote', new Set([1, 2])],
]);
export const DEFAULT_COMPACT_VERSIONS: ReadonlySet<number> = new Set([1]);

export function isCompactVersion(componentId: string, section: JsonRecord): boolean {
    if (section.schema_version !== 1 || typeof section.component_version !== 'number') return false;
    return (COMPACT_COMPONENT_VERSIONS.get(componentId) ?? DEFAULT_COMPACT_VERSIONS).has(section.component_version);
}
