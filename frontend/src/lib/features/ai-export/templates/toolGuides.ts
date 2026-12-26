/**
 * «Calcolalo in LibreFolio» (plan 78, L4a): the LibreFolio tools an analysis can send the user to.
 *
 * The backend declares only which tool an analysis suggests (`suggested_tools`, a `tool_code`); this table says how to
 * write its path and its inputs. Every label of the tool comes from the tool's own i18n keys, so a label that changes in
 * the tool changes in the prompt too; the AI Export adds only the fixed sentences around them (`aiExport.tool.*`). The
 * block is written in the interface language, like «Additional LibreFolio Data»: the labels must be the ones the user sees.
 */

/** One input of the tool: its step's label, the sentence that says what to enter, and the tool labels that sentence names. */
export interface AiExportToolGuideStep {
    /** The tool's own key for the step's name. */
    readonly labelKey: string;
    /** The AI Export's sentence; each `{name}` placeholder takes a tool label from `values`, quoted. */
    readonly explanationKey: string;
    /** Placeholder → the tool's own i18n key of the label it names. */
    readonly values?: Readonly<Record<string, string>>;
}

export interface AiExportToolGuide {
    readonly toolCode: string;
    /** The tool's own key for its name: the card the user opens in «Tools». */
    readonly nameKey: string;
    readonly whenKey: string;
    readonly returnsKey: string;
    readonly steps: readonly AiExportToolGuideStep[];
}

/** The Tools page in the sidebar (`Sidebar.svelte`). */
export const AI_EXPORT_TOOLS_NAV_KEY = 'tools.title';

const PAC = 'tools.pacAllocator.planner';
const REB = 'tools.portfolioRebalancer.planner';

/** The three buttons of the Liquidity step, the same in both Tools (78 L4b: the sentence names all three, not one). */
const LIQUIDITY_SOURCES = {contribution: `${PAC}.liquidity.addContribution`, fromBrokers: `${PAC}.liquidity.copy`, external: `${PAC}.liquidity.addManual`} as const;

/** The PAC allocator (`bozze-AIX.md` §4 bis): its nine steps, in the planner's order. */
const PAC_ALLOCATOR_GUIDE: AiExportToolGuide = {
    toolCode: 'pac_allocator',
    nameKey: 'tools.pacAllocator.name',
    whenKey: 'aiExport.tool.pacAllocator.when',
    returnsKey: 'aiExport.tool.pacAllocator.returns',
    steps: [
        {labelKey: `${PAC}.steps.scenario`, explanationKey: 'aiExport.tool.pacAllocator.steps.scenario', values: {currency: `${PAC}.scenario.currency`}},
        {labelKey: `${PAC}.steps.liquidity`, explanationKey: 'aiExport.tool.pacAllocator.steps.liquidity', values: LIQUIDITY_SOURCES},
        {labelKey: `${PAC}.steps.brokers`, explanationKey: 'aiExport.tool.pacAllocator.steps.brokers', values: {copyBroker: `${PAC}.brokers.copy`}},
        {labelKey: `${PAC}.steps.assets`, explanationKey: 'aiExport.tool.pacAllocator.steps.assets', values: {auto: `${PAC}.mode.auto`}},
        {labelKey: `${PAC}.steps.routing`, explanationKey: 'aiExport.tool.pacAllocator.steps.routing', values: {allowAll: `${PAC}.routing.allowAll`}},
        {labelKey: `${PAC}.steps.targets`, explanationKey: 'aiExport.tool.pacAllocator.steps.targets'},
        {labelKey: `${PAC}.steps.fx`, explanationKey: 'aiExport.tool.pacAllocator.steps.fx', values: {auto: `${PAC}.mode.auto`}},
        {labelKey: `${PAC}.steps.strategy`, explanationKey: 'aiExport.tool.pacAllocator.steps.strategy', values: {proportional: `${PAC}.policies.proportional`}},
        {labelKey: `${PAC}.steps.review`, explanationKey: 'aiExport.tool.pacAllocator.steps.review', values: {calculate: `${PAC}.review.calculate`}},
    ],
};

/**
 * The Portfolio rebalancer (78 L4b, `bozze-AIX.md` §4 bis): the PAC's planner with its own profile, so the same nine steps
 * and their shared names, plus «Tax», which the planner shows only with «Invest and sell». Its labels are placeholders only
 * where lane 67 no longer changes them; the Targets step and the custom fidelity value are described by their role.
 */
const PORTFOLIO_REBALANCER_GUIDE: AiExportToolGuide = {
    toolCode: 'portfolio_rebalancer',
    nameKey: 'tools.portfolioRebalancer.name',
    whenKey: 'aiExport.tool.portfolioRebalancer.when',
    returnsKey: 'aiExport.tool.portfolioRebalancer.returns',
    steps: [
        {labelKey: `${PAC}.steps.scenario`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.scenario', values: {currency: `${PAC}.scenario.currency`}},
        {labelKey: `${PAC}.steps.liquidity`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.liquidity', values: {...LIQUIDITY_SOURCES, investAndSell: `${REB}.strategy.investAndSell`}},
        {labelKey: `${PAC}.steps.brokers`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.brokers', values: {copyBroker: `${PAC}.brokers.copy`}},
        {labelKey: `${PAC}.steps.assets`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.assets', values: {positions: `${REB}.positions.title`, costBasis: `${REB}.positions.costBasis`, auto: `${PAC}.mode.auto`}},
        {labelKey: `${PAC}.steps.routing`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.routing', values: {allowAll: `${PAC}.routing.allowAll`, sell: `${REB}.routing.sell`}},
        {labelKey: `${PAC}.steps.targets`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.targets'},
        {labelKey: `${PAC}.steps.fx`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.fx', values: {auto: `${PAC}.mode.auto`}},
        {
            labelKey: `${PAC}.steps.strategy`,
            explanationKey: 'aiExport.tool.portfolioRebalancer.steps.strategy',
            values: {
                investOnly: `${REB}.strategy.investOnly`,
                investAndSell: `${REB}.strategy.investAndSell`,
                fidelity: `${REB}.strategy.fidelityTitle`,
                costAware: `${REB}.strategy.fidelity.costAware`,
                balanced: `${REB}.strategy.fidelity.balanced`,
                faithful: `${REB}.strategy.fidelity.faithful`,
                targetFirst: `${REB}.strategy.fidelity.targetFirst`,
            },
        },
        {labelKey: `${PAC}.steps.tax`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.tax', values: {investAndSell: `${REB}.strategy.investAndSell`}},
        {labelKey: `${PAC}.steps.review`, explanationKey: 'aiExport.tool.portfolioRebalancer.steps.review', values: {calculate: `${PAC}.review.calculate`}},
    ],
};

export const AI_EXPORT_TOOL_GUIDES: Readonly<Record<string, AiExportToolGuide>> = {
    pac_allocator: PAC_ALLOCATOR_GUIDE,
    portfolio_rebalancer: PORTFOLIO_REBALANCER_GUIDE,
};

/** Whether the frontend can write the block of a tool the backend suggests; an unknown code closes the catalog. */
export function isAiExportToolCode(toolCode: string): boolean {
    return Object.hasOwn(AI_EXPORT_TOOL_GUIDES, toolCode);
}

/**
 * The short form of the block (78 R2b): the analyses that point to tools and analyses without the tools' steps, a name,
 * «When to use it» and the way to each. Presentation only: the backend declares what is suggested, not how it is written.
 */
export const AI_EXPORT_SHORT_TOOL_POINTER_ANALYSES: ReadonlySet<string> = new Set(['portfolio.market_regime']);

/** The sentence that says what a suggested analysis does (78 R2b); its `{page}` and `{feature}` take the page's labels. */
export const AI_EXPORT_ANALYSIS_POINTER_KEYS: Readonly<Record<string, string>> = {
    'portfolio.protection_strategies': 'aiExport.tool.analysisPointer.portfolio.protection_strategies',
};

/** Whether the frontend can write the pointer to an analysis the backend suggests; an unknown one closes the catalog. */
export function isAiExportAnalysisPointer(analysisId: string): boolean {
    return Object.hasOwn(AI_EXPORT_ANALYSIS_POINTER_KEYS, analysisId);
}
