import type {AiExportAnalysisId} from '../catalog/shared';

export interface AiExportResponseContractSection {
    readonly title: string;
    readonly requirements: readonly string[];
}

interface AiExportResponseContractIdentity {
    readonly id: string;
    readonly version: 1;
    readonly analysisId: AiExportAnalysisId;
}

/** Today's shape: the sections the answer must follow, in order. */
export interface AiExportSectionsResponseContract extends AiExportResponseContractIdentity {
    readonly shape: 'sections';
    readonly sections: readonly AiExportResponseContractSection[];
}

/**
 * The new shape (plan 78, L1): no sections any more. The contract keeps its identity (the backend handshake protects it)
 * and carries the analysis's usual follow-up questions, which «How to Answer» offers at the end of the first reply.
 */
export interface AiExportFollowUpsResponseContract extends AiExportResponseContractIdentity {
    readonly shape: 'follow_ups';
    readonly followUps: string;
}

export type AiExportResponseContractTemplate = AiExportSectionsResponseContract | AiExportFollowUpsResponseContract;

function section(title: string, ...requirements: readonly string[]): AiExportResponseContractSection {
    return {title, requirements};
}

function contract(analysisId: AiExportAnalysisId, sections: readonly AiExportResponseContractSection[]): AiExportSectionsResponseContract {
    return {id: `${analysisId}.response`, version: 1, analysisId, shape: 'sections', sections};
}

function followUps(analysisId: AiExportAnalysisId, line: string): AiExportFollowUpsResponseContract {
    return {id: `${analysisId}.response`, version: 1, analysisId, shape: 'follow_ups', followUps: line};
}

/** The market-driver analyses' usual follow-ups: version 7 of `78_aiExportPrompts/bozze-AIX.md`, copied as written. */
const PERFORMANCE_MARKET_DRIVER_FOLLOW_UPS =
    "Usual follow-ups for this analysis: the secondary causes with their evidence; the earlier episodes of the same move; what remains unexplained, holding by holding; the detail of one holding; the sources one by one with their quality; how the period's result splits into realised and unrealised, income and new money.";

/** Protection Strategies' usual follow-ups (78 L8a): version 6 of `78_aiExportPrompts/bozze-AIX.md`, copied as written. */
const PROTECTION_STRATEGIES_FOLLOW_UPS =
    "Usual follow-ups for this analysis: the risk measures holding by holding; the hedging instruments the user's brokers offer, with the capital each needs and its costs; what a hedge of a given size would cost and avoid here; what funding a hedge by selling holdings really amounts to; the tax side of each option under the user's regime; the signals to watch so as to decide earlier next time; the detail of one holding.";

/** Market Regime's usual follow-ups (78 R2): version 1.3 of `78_aiExportPrompts/bozze-AIX.md` §11, copied as written. */
const MARKET_REGIME_FOLLOW_UPS =
    "Usual follow-ups for this analysis: the plan for one of the other courses; the thresholds holding by holding; whether a hedge is worth it, and which one (LibreFolio's Protection Strategies analysis); the orders for a rebalance or for a tranche (LibreFolio's tools); the risk measures holding by holding; the tax side of a sale under the user's regime; the detail of one holding.";

/** The PAC's usual follow-ups (78 L4a, L4b): version 5 of `78_aiExportPrompts/bozze-AIX.md` §4, copied as written. */
const PAC_PLANNING_FOLLOW_UPS = "Usual follow-ups for this analysis: each alternative plan in detail; investing at once compared with investing in stages; what the plan does to the concentration of the whole portfolio; the brokers' fees and minimum orders; the detail of one holding.";

/** The rebalancing's usual follow-ups (78 L4b): version 2 of `78_aiExportPrompts/bozze-AIX.md` §4 ter, copied as written. */
const REBALANCING_FOLLOW_UPS = 'Usual follow-ups for this analysis: each way of closing the gap in detail; what a sale would realise, position by position, and its tax side; how long new contributions alone would take; what the holdings without a market price limit; the detail of one holding.';

const facts = section('Key Facts', 'Cite only the supplied facts your conclusions rely on, briefly, with their units, currencies, signs, dates, periods, scope, coverage, and data-quality limits where they matter. Do not restate or summarize the rest of the Snapshot Data.');
const evidence = section('Evidence and Interpretation', 'Connect conclusions to supplied evidence. Separate observation, calculation, interpretation, assumption, and uncertainty; never invent missing evidence.');
const limits = section('Assumptions, Limits, and Questions', 'List material data gaps, assumptions, unresolved user inputs, and interpretation limits. Ask only questions that could change the result.');
const scenarioThesis = section(
    'Scenario Thesis',
    'This section is mandatory for this task. Give every material scenario an explicit conditional thesis with horizon, supplied evidence, assumptions, expected mechanism, trade-offs, trigger conditions, invalidation conditions, and missing user decisions.',
    'Keep theses conditional. Do not present a forecast, promise, recommendation, legal conclusion, or automatic action.',
);
const externalContext = section(
    'External Context',
    'When external research is used, keep it separate from LibreFolio facts and provide publisher, title, URL, publication date, access date, source type, and source-quality assessment.',
    'If web access is unavailable, state that clearly and never fabricate a citation, date, URL, or current event.',
);
const drawdownContext = section(
    'Drawdown Context',
    'Use only supplied current and maximum peak-relative drawdown, episode dates, recovery status, recovered or remaining-to-peak percentages, duration, calculation basis, coverage, and data-quality status.',
    'Never infer a missing Risk metric from Drawdown. Drawdown is historical and not by itself a forecast, buy/sell signal, volatility measure, Sharpe ratio, VaR, or broader Risk metric.',
);

/** The fiscal lots' usual follow-ups (78 L5a): version 1 of `78_aiExportPrompts/bozze-AIX.md` §5a, copied as written; both domains. */
const FISCAL_LOTS_FOLLOW_UPS =
    "Usual follow-ups for this analysis: the lots of one holding in the order a sale would take them; the rules of the user's country one by one, with sources; each way forward in detail; the cost of selling and buying back a holding; the picture broker by broker; what was realized in the period, holding by holding.";

export const AI_EXPORT_RESPONSE_CONTRACTS: Readonly<Record<AiExportAnalysisId, AiExportResponseContractTemplate>> = {
    'portfolio.pac_planning': followUps('portfolio.pac_planning', PAC_PLANNING_FOLLOW_UPS),
    'portfolio.rebalancing': followUps('portfolio.rebalancing', REBALANCING_FOLLOW_UPS),
    'portfolio.performance_market_drivers': followUps('portfolio.performance_market_drivers', PERFORMANCE_MARKET_DRIVER_FOLLOW_UPS),
    'portfolio.fiscal_lots': followUps('portfolio.fiscal_lots', FISCAL_LOTS_FOLLOW_UPS),
    'portfolio.protection_strategies': followUps('portfolio.protection_strategies', PROTECTION_STRATEGIES_FOLLOW_UPS),
    'portfolio.market_regime': followUps('portfolio.market_regime', MARKET_REGIME_FOLLOW_UPS),
    'broker.review': contract('broker.review', [
        facts,
        section('Holdings, Cash, and Concentration', 'Describe only the selected broker scope. Separate position, asset type, sector, geography, currency, and cash dimensions and disclose coverage gaps.'),
        section('Performance, Flows, Income, and Costs', 'Keep performance methodologies, external flows, income, fees, taxes, ratios, and reconciliation distinct.'),
        section('Economic FIFO and Market Context', 'Present FIFO as economic evidence and compact per-Asset market context as secondary historical evidence. Do not infer full histories or legal tax treatment.'),
        evidence,
        drawdownContext,
        limits,
    ]),
    'broker.performance_market_drivers': followUps('broker.performance_market_drivers', PERFORMANCE_MARKET_DRIVER_FOLLOW_UPS),
    'broker.fiscal_lots': followUps('broker.fiscal_lots', FISCAL_LOTS_FOLLOW_UPS),
    'asset.position_review': contract('asset.position_review', [
        facts,
        section(
            'Cost, Value, and P&L',
            'Keep quantity, broker distribution, valuation source, current value, cost basis, realized and unrealized P&L, income, combined period fees/taxes, cumulative lot-allocated fees and taxes, and performance distinct.',
            'Respect supplied zero semantics. Do not interpret excluded Broker-level unallocated costs as zero or as allocated to this Asset.',
        ),
        section('Economic Lots and Legal Boundary', 'Use supplied lots only as economic FIFO evidence. Distinguish lot-allocated costs from Broker-level unallocated costs. Do not infer jurisdiction-specific legal tax treatment or a definitive taxable result.'),
        section('Portfolio Role and Concentration', 'Use the supplied portfolio-role weight basis and broker scope; do not recompute another denominator or infer missing look-through exposure.'),
        section('Focused Market Context', 'Use supplied trend, momentum, volatility, drawdown, limited history, and recent events without reconstructing a complete Asset Market Analysis.'),
        drawdownContext,
        section('Conditional Position Considerations', 'If alternatives are compared, apply the shared Scenario Thesis rule and keep goals, horizon, liquidity, risk tolerance, tax treatment, and execution constraints explicit.'),
        limits,
    ]),
    'asset.market_analysis': contract('asset.market_analysis', [
        facts,
        section('Price, Return, and Coverage', 'State current observation, requested and available periods, OHLC or return evidence, extrema and dates, coverage, source, staleness, and data-quality status.'),
        section('Trend, Momentum, Volatility, and Drawdown', 'Separate short-, medium-, and long-horizon evidence and preserve dated states, transitions, extrema, and drawdown semantics.'),
        section('Technical and Market Events', 'List material dated transitions and distinguish observed events from interpretation. Technical evidence is historical, not predictive.'),
        externalContext,
        evidence,
        limits,
    ]),
    'fx.pair_analysis': contract('fx.pair_analysis', [
        facts,
        section('Rate Direction and Coverage', 'Use quote currency per one unit of base currency. State current rate, source, conversion provenance, requested and available periods, extrema dates, returns, volatility, coverage, and staleness.'),
        section('Trend, Momentum, Volatility, and Events', 'Separate short-, medium-, and long-horizon evidence and preserve quote-per-base direction. Never invert the pair silently.'),
        externalContext,
        evidence,
        limits,
    ]),
    'fx.exposure_impact': contract('fx.exposure_impact', [
        facts,
        section('Direct Exposure Links', 'Separate cash, trading-currency, and valuation-currency links and preserve supplied valuation and conversion provenance.'),
        section('Conditional Directional Impact', 'Describe how base appreciation or depreciation could affect the supplied direct links. Keep rate, return, volatility, trend, event, and coverage evidence distinct from scenario assumptions.'),
        section('No Look-Through Inference', 'Do not infer issuer revenue, supply-chain, domicile, hedging, or other economic exposure that the snapshot does not contain.'),
        section('Exposure Scenarios', 'If multiple future FX paths are compared, apply the shared Scenario Thesis rule and state horizon, triggers, invalidation conditions, concentration, and missing links.'),
        externalContext,
        limits,
    ]),
};

export function findAiExportResponseContract(analysisId: AiExportAnalysisId): AiExportResponseContractTemplate {
    return AI_EXPORT_RESPONSE_CONTRACTS[analysisId];
}
