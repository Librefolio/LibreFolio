// @vitest-environment node
/**
 * model — the help the proof badge opens, the catalogue behind every badge, and the ledger's
 * rounding column (Vitest, node).
 *
 * Subject. `resultBadges` turns a ready result into the badges at the head of the result:
 * availability, the Decimal check when the plan carries it, proof and stop reason, each with the
 * explanation it opens on hover or focus (R11.4). Since S4 (developer decision Q6 (ii)) the help
 * of a `not_proven` proof depends on how the run ended:
 *   - no plan (`no_incumbent`): the state's own explanation, since "the best plan found" would be
 *     false with no plan;
 *   - a plan and a `completed` search: `proof.floatingFinished`. The solver closed its search, so
 *     what keeps the proof from holding is the final exact check (P-c) contradicting the solver's
 *     bounds;
 *   - a plan and a `time_limit` or `node_limit` stop: `proof.floatingUnfinished`, the solver did
 *     not close every stage.
 * Before S4 every `not_proven` proof with a plan opened `floatingUnfinished`, so a search that had
 * completed was told it had stopped early: the first case is the one that pins S4. The help of
 * `optimal_proven` and `infeasibility_proven` is pinned alongside.
 *
 * Expectations. The proof badge is found by its `id`, never by its place in the list, and the
 * assertion is on the help's catalogue key: the key decides the sentence in every locale.
 *
 * Catalogue (P-d). A badge carries an English fallback for its label and for its help, and P-d
 * was about fallbacks and catalogue promising different things. For every badge the cases
 * produce, the stop badge included (its key is built from the stop reason), each fallback must
 * equal the EN catalogue's message at its key, and a key with no message in `en.json` is a
 * failure, not a skip. The check compares two sources and never spells a sentence itself.
 * Controls prove that the resolver finds nothing at a missing key or at a subtree, and that the
 * walk reached all four kinds of badge, the Decimal check and the three stop labels. They name no
 * proof help: which help the proof badge opens is the cases' subject, so a wrong help is red there
 * and only there.
 *
 * Results. Minimal objects cast to `PlannerReadyResult`: `outcome`, `stop_reason`, `proof.kind`, and
 * `primary_solution.validation` on the cases with a plan. The contract requires a primary
 * solution on `ready_incumbent` and knows its validation only as `decimal_verified`, so there the
 * Decimal-check badge appears and enters the catalogue check too.
 *
 * Ledger columns (fix A). The ledger table shows a balance column only when some row is not 0
 * there (`ledgerFields`, R9.8). A ledger row's `rounding_delta` is an exact number, a finite
 * decimal or an exact ratio, because a conversion through the reciprocal of a stored rate leaves
 * a residual with no finite decimal (-47/21700 EUR). The filter reads it as such: it hides the
 * column when every residual is an exact zero and shows it for a nonzero ratio or decimal on any
 * row. Before fix A the field was decimal text, and the filter, reading an object as text, threw.
 * The rows are minimal objects cast to `PlannerLedgerRow`, every balance `'0'`, so the rounding
 * residual is the only value that can make its column speak.
 *
 * Environment. `resultBadges` and `ledgerFields` read plain fields and touch no DOM: node is enough.
 */
import {describe, expect, it, vi} from 'vitest';

// The badges module imports the planner's formatter, which reads the currency catalogue store,
// which imports the API client. Nothing here formats an amount: every call resolves to nothing.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
}));

import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import en from '$lib/i18n/en.json';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {catalogCurrencyDigits, formatPlannerMoneyPlain} from '../format';
import type {PlannerExactNumber, PlannerLedgerRow, PlannerProof, PlannerReadyResult} from '../types';
import {
    allocationRows,
    hasPlanSteps,
    LEDGER_FIELDS,
    planBlocks,
    planBuys,
    planLookup,
    planSells,
    planStepCount,
    ledgerFieldList,
    ledgerFields,
    ledgerHelpKey,
    ledgerLabelKey,
    limitedEntries,
    notesBesideLimitsBanner,
    planSteps,
    proofStatusHelpKey,
    resultBadges,
    resultNames,
    TAX_OFFSET_CURRENCIES_KEY,
    type LimitedEntry,
    type PlanBlock,
    type ResultBadge,
    planMarginScale,
} from './model';
import {marginShade} from '$lib/theme/chartColorScales';
import {marginScaleLevel} from '../marginScale';
import type {RebalancerSellRow, RebalancerSolution} from '../types';
import browser from './__fixtures__/rebalancer-browser.json';
import sales from './__fixtures__/rebalancer-sales.json';
import type {PlannerResolvedRequest} from '../types';

interface ProofCase {
    proof: PlannerProof['kind'];
    outcome: PlannerReadyResult['outcome'];
    stop_reason: PlannerReadyResult['stop_reason'];
    /** A not-proven proof's reason, when the case sets one (lot SEEDS of project 67). */
    reason?: string;
    /** The catalogue key of the help the proof badge must open. */
    help: string;
    /** Why that help: the assertion's message when it fails. */
    why: string;
}

/** The states the proof badge's help is decided on. The first is S4's own: a completed search that is still not proven. */
const CASES: ProofCase[] = [
    {proof: 'not_proven', outcome: 'incumbent_found', stop_reason: 'completed', help: 'tools.pacAllocator.planner.result.proof.floatingFinished', why: 'the search completed and is still not proven: the final exact check contradicted the solver bounds'},
    {proof: 'not_proven', outcome: 'incumbent_found', stop_reason: 'time_limit', help: 'tools.pacAllocator.planner.result.proof.floatingUnfinished', why: 'the solver reached its time limit before closing every stage'},
    {proof: 'not_proven', outcome: 'incumbent_found', stop_reason: 'node_limit', help: 'tools.pacAllocator.planner.result.proof.floatingUnfinished', why: 'the solver reached its node limit before closing every stage'},
    {proof: 'not_proven', outcome: 'no_incumbent', stop_reason: 'time_limit', help: 'tools.pacAllocator.planner.result.states.noIncumbent.body', why: 'with no plan, "the best plan found" would be false: the help says what the state says'},
    {
        proof: 'not_proven',
        outcome: 'incumbent_found',
        stop_reason: 'completed',
        reason: 'allocation.proof_not_confirmed',
        help: 'tools.pacAllocator.planner.result.proof.notConfirmed',
        why: 'lot SEEDS: one search ended on this plan and no second one confirmed it; its numbers do match the exact check',
    },
    {
        proof: 'not_proven',
        outcome: 'incumbent_found',
        stop_reason: 'completed',
        reason: 'allocation.limits_leave_no_rounding_room',
        help: 'tools.pacAllocator.planner.result.proof.limitsLeaveNoRoundingRoom',
        why: 'lot SEEDS: a plan of the wide model, found counting the rounding in its favour; the exact check is not the cause',
    },
    {proof: 'not_proven', outcome: 'no_incumbent', stop_reason: 'completed', help: 'tools.pacAllocator.planner.result.states.noIncumbent.completedBody', why: 'lot ZB: the search ended with no plan the exact check accepts; no limit stopped it, so "before the limit" would be false'},
    {proof: 'optimal_proven', outcome: 'incumbent_found', stop_reason: 'completed', help: 'tools.portfolioRebalancer.planner.result.badges.help.optimalProven', why: 'a proven optimum explains its proof: the score, the tie-breaks apart (SLIP-D3)'},
    {proof: 'infeasibility_proven', outcome: 'infeasible_proven', stop_reason: 'completed', help: 'tools.pacAllocator.planner.result.proof.solverInfeasibleWitness', why: 'a proven infeasibility names the solver witness'},
];

/** The stop badge builds its key from the stop reason; the cases reach all three. */
const STOP_KEYS = ['tools.pacAllocator.planner.result.stop.completed', 'tools.pacAllocator.planner.result.stop.time_limit', 'tools.pacAllocator.planner.result.stop.node_limit'];
/** The Decimal-check badge, which every case with a plan carries. */
const DECIMAL_CHECK_KEY = 'tools.pacAllocator.planner.result.badges.decimalVerified';

function caseTitle(c: ProofCase): string {
    return `${c.proof} + ${c.outcome} + ${c.stop_reason}${c.reason ? ` + ${c.reason}` : ''}`;
}

/** Only what `resultBadges` reads. A plan carries its primary solution, as the contract requires. */
function readyResult(c: ProofCase): PlannerReadyResult {
    const plan = c.outcome === 'incumbent_found' ? {primary_solution: {validation: 'decimal_verified'}} : {};
    const proof = c.reason ? {kind: c.proof, reason_code: c.reason} : {kind: c.proof};
    return {outcome: c.outcome, stop_reason: c.stop_reason, proof, ...plan} as unknown as PlannerReadyResult;
}

/** The badge with this id, found by what it is and never by its place in the list. */
function badgeById(badges: ResultBadge[], id: string): ResultBadge {
    const matches = badges.filter((badge) => badge.id === id);
    expect(matches, `one '${id}' badge`).toHaveLength(1);
    return matches[0];
}

/** The EN message at a dotted key; undefined when the key is missing or names a subtree. */
function catalogueMessage(key: string): string | undefined {
    const node = key.split('.').reduce<unknown>((parent, part) => (parent !== null && typeof parent === 'object' ? (parent as Record<string, unknown>)[part] : undefined), en);
    return typeof node === 'string' ? node : undefined;
}

describe('resultBadges — the help the proof badge opens', () => {
    for (const c of CASES) {
        it(`${caseTitle(c)} → ${c.help}`, () => {
            expect(badgeById(resultBadges(readyResult(c)), 'proof').help.key, c.why).toBe(c.help);
        });
    }
});

describe('resultBadges — every fallback is the EN catalogue message at its key (P-d)', () => {
    it('reads a message at a key, and nothing at a missing key or at a subtree', () => {
        expect(catalogueMessage('tools.pacAllocator.planner.result.stop.completed')).toEqual(expect.any(String));
        expect(catalogueMessage('tools.pacAllocator.planner.result.proof.noSuchMessage')).toBeUndefined();
        expect(catalogueMessage('tools.pacAllocator.planner.result.proof')).toBeUndefined();
    });

    it('holds for the label and the help of every badge the cases produce, stop badges included', () => {
        const checkedIds = new Set<string>();
        const checkedKeys = new Set<string>();
        const mismatches: string[] = [];
        for (const c of CASES) {
            for (const badge of resultBadges(readyResult(c))) {
                checkedIds.add(badge.id);
                const pairs: {part: string; key: string; fallback: string}[] = [
                    {part: 'label', key: badge.key, fallback: badge.fallback},
                    {part: 'help', key: badge.help.key, fallback: badge.help.fallback},
                ];
                for (const {part, key, fallback} of pairs) {
                    checkedKeys.add(key);
                    const message = catalogueMessage(key);
                    const where = `${caseTitle(c)}, ${badge.id} ${part} at ${key}`;
                    if (message === undefined) mismatches.push(`${where}: en.json has no message there`);
                    else if (message !== fallback) mismatches.push(`${where}: the fallback says ${JSON.stringify(fallback)}, en.json says ${JSON.stringify(message)}`);
                }
            }
        }
        // The walk reached what it claims to cover: all four kinds of badge, the Decimal check and the three stop labels.
        expect([...checkedIds]).toEqual(expect.arrayContaining(['availability', 'validation', 'proof', 'stop']));
        expect([...checkedKeys]).toEqual(expect.arrayContaining([DECIMAL_CHECK_KEY, ...STOP_KEYS]));
        expect(mismatches).toEqual([]);
    });
});

// Fix A: a ledger row's rounding residual is an exact number, no longer decimal text.

const ZERO_RESIDUAL: PlannerExactNumber = {kind: 'finite_decimal', value: '0'};
/** A USD funding converted to EUR through the reciprocal of a stored EUR/USD: no finite decimal. */
const RATIO_RESIDUAL: PlannerExactNumber = {kind: 'exact_ratio', numerator: '-47', denominator: '21700', display_decimal: '-0.002166', display_scale: 6, display_authority: 'non_authoritative'};
/** A terminating residual below the minor unit. */
const DECIMAL_RESIDUAL: PlannerExactNumber = {kind: 'finite_decimal', value: '-0.0021'};

/** A ledger row of `broker-one` whose balances are all 0, so only its rounding residual can make a column speak. */
function ledgerRow(currency: string, rounding_delta: PlannerExactNumber): PlannerLedgerRow {
    const zeros = Object.fromEntries(LEDGER_FIELDS.map((field) => [field, '0']));
    return {...zeros, broker_id: 'broker-one', currency, rounding_delta} as unknown as PlannerLedgerRow;
}

describe('ledgerFields — the rounding column reads an exact number', () => {
    it('hides the rounding column when every residual is an exact zero', () => {
        const rows = [ledgerRow('EUR', ZERO_RESIDUAL), ledgerRow('USD', ZERO_RESIDUAL)];
        // Control: `all` brings every column back without reading a value.
        expect(ledgerFields(rows, true)).toEqual([...LEDGER_FIELDS]);

        const fields = ledgerFields(rows, false);
        expect(fields, 'the anchors are always shown').toEqual(expect.arrayContaining(['initial_selected', 'final_spendable']));
        expect(fields).not.toContain('rounding_delta');
    });

    it('shows it for a residual with no finite decimal, an exact ratio', () => {
        expect(ledgerFields([ledgerRow('EUR', RATIO_RESIDUAL), ledgerRow('USD', ZERO_RESIDUAL)], false)).toContain('rounding_delta');
    });

    it('shows it for a nonzero finite decimal on any row, not only the first', () => {
        expect(ledgerFields([ledgerRow('EUR', ZERO_RESIDUAL), ledgerRow('USD', DECIMAL_RESIDUAL)], false)).toContain('rounding_delta');
    });
});

describe('limitedEntries — the entries with a limit, read from the resolved request (F2 of project 67, M20)', () => {
    it('keeps every entry with a minimum or a maximum, in wire order, and nothing else', () => {
        const amount = {kind: 'amount', amount: {amount: '500', currency: 'EUR'}};
        const share = {kind: 'share', share: '0.35'};
        const resolved = {
            target_weights: [
                {kind: 'asset', asset_id: 'a-free', weight: '0.2', minimum: null, maximum: null},
                {kind: 'asset', asset_id: 'a-max', weight: '0.3', minimum: null, maximum: share},
                {kind: 'cash', broker_id: 'b-1', currency: 'USD', weight: '0', minimum: amount, maximum: null},
                {kind: 'asset', asset_id: 'a-min', weight: '0.5', minimum: amount, maximum: null},
            ],
        } as unknown as PlannerResolvedRequest;

        expect(limitedEntries(resolved)).toEqual([
            {kind: 'asset', id: 'a-max', brokerId: null, currency: null, minimum: null, maximum: share},
            {kind: 'cash', id: 'b-1:USD', brokerId: 'b-1', currency: 'USD', minimum: amount, maximum: null},
            {kind: 'asset', id: 'a-min', brokerId: null, currency: null, minimum: amount, maximum: null},
        ]);
    });

    it('a request without limits has no limited entry', () => {
        const resolved = {target_weights: [{kind: 'asset', asset_id: 'a', weight: '1', minimum: null, maximum: null}]} as unknown as PlannerResolvedRequest;
        expect(limitedEntries(resolved)).toEqual([]);
    });
});

describe('notesBesideLimitsBanner — the backend notes that would repeat the limits banner (F2, M20)', () => {
    const BOUNDS = {code: 'allocation.bounds_unsatisfiable'};
    const OTHER = {code: 'allocation.something_else'};
    const ENTRY: LimitedEntry = {kind: 'asset', id: 'a', brokerId: null, currency: null, minimum: {kind: 'share', share: '1'}, maximum: null};
    const result = (state: string) => ({result_state: state, issues: [BOUNDS, OTHER]}) as unknown as PlannerReadyResult;

    it('drops the per-entry «bounds unsatisfiable» notes when the banner lists the entries', () => {
        expect(notesBesideLimitsBanner(result('ready_infeasible'), [ENTRY])).toEqual([OTHER]);
    });

    it('keeps every note when there is no banner: no limit, or a state other than infeasible', () => {
        expect(notesBesideLimitsBanner(result('ready_infeasible'), [])).toEqual([BOUNDS, OTHER]);
        expect(notesBesideLimitsBanner(result('ready_no_incumbent'), [ENTRY])).toEqual([BOUNDS, OTHER]);
    });
});

/**
 * The plan's steps on the backend counter (F4a of project 67, step 1; contract §6.3). The fixture is the engine's own
 * answer to the G5 browser scenario, in the executable order the engine gives it: under the cash rule (lot CR) the euros
 * travel to the Broker that spends them (1), which changes them into dollars (2), then the purchases (3–7). The lists come
 * in their own order (the transfers apart); the steps follow `sequence` and nothing else, with no rule of the frontend
 * about which kind goes first. The purchases are not steps here: they are listed per Broker.
 */
describe('planSteps — the backend counter, transfers included (F4a step 1)', () => {
    const solution = browser.result.primary_solution as unknown as RebalancerSolution;

    it('plan steps follow the backend counter: the transfer, then the conversion it pays for', () => {
        const steps = planSteps(solution.funding_actions, solution.conversions, solution.transfers);
        expect(steps.map((step) => [step.kind, step.sequence])).toEqual([
            ['transfer', 1],
            ['conversion', 2],
        ]);
    });

    it('follows the counter, not the kind: a conversion numbered first comes first', () => {
        // The same two steps with their numbers swapped (built here, the fixture untouched).
        const conversions = solution.conversions.map((row) => (row.sequence === null ? row : {...row, sequence: 1}));
        const transfers = solution.transfers.map((row) => ({...row, sequence: 2}));
        const steps = planSteps(solution.funding_actions, conversions, transfers);
        expect(steps.map((step) => [step.kind, step.sequence])).toEqual([
            ['conversion', 1],
            ['transfer', 2],
        ]);
    });

    it('a plan of transfers only is still a plan', () => {
        const transfersOnly = {funding_actions: [], conversions: [], order_rows: [], transfers: solution.transfers};
        expect(hasPlanSteps(transfersOnly)).toBe(true);
        expect(hasPlanSteps({funding_actions: [], conversions: [], order_rows: [], transfers: []})).toBe(false);
        // The PAC's solution carries no transfers at all.
        expect(hasPlanSteps({funding_actions: [], conversions: [], order_rows: []})).toBe(false);
    });
});

/**
 * The allocation's rows (F4a of project 67, step 3; contract §6.2): one per Asset, one per cash entry, then the
 * «uninvested» row, last. On the engine's G5 answer: seven Assets, two cash entries with a target, the uninvested row. The
 * rows are the published ones, in the published order: nothing is computed. The PAC's solution has its Assets only.
 */
describe('allocationRows — before, target and after (F4a step 3)', () => {
    const solution = browser.result.primary_solution as unknown as RebalancerSolution;

    it('before, target and after rows include cash entries and the uninvested row’s two parts, last (TL-5)', () => {
        const rows = allocationRows(solution);
        expect(rows.map((row) => row.kind)).toEqual([...solution.asset_rows.map(() => 'asset'), ...solution.cash_rows.map(() => 'cash'), 'untargeted_cash', 'costs']);
        expect(rows.map((row) => row.id)).toEqual([...solution.asset_rows.map((row) => row.asset_id), ...solution.cash_rows.map((row) => `cash:${row.broker_id}:${row.currency}`), 'untargeted_cash', 'costs']);
        expect(rows.at(-2)?.row).toBe(solution.uninvested_row.untargeted_cash);
        expect(rows.at(-1)?.row).toBe(solution.uninvested_row.costs);
    });

    it('the PAC has its Assets only', () => {
        const rows = allocationRows({asset_rows: solution.asset_rows});
        expect(rows.map((row) => row.kind)).toEqual(solution.asset_rows.map(() => 'asset'));
    });
});

/**
 * The balances' columns per Tool (F4a of project 67, step 5; contract §6.5). The Rebalancer moves money between Brokers as
 * transfers, published as `transfer_in` and `transfer_out`; the PAC never does, and keeps its fourteen columns, four of them
 * «always 0 in a PAC». Since the Rebalancer sells (lot PN-F4b of release 1.5) its sale and tax columns say what they hold,
 * and the foreign withholding has a column of its own after the Broker's tax. The keys are tested, never the texts.
 */
describe('the ledger columns per Tool (F4a step 5)', () => {
    const PAC_SHARED = 'tools.pacAllocator.planner.result.ledger';
    const REBALANCER = 'tools.portfolioRebalancer.planner.result.ledger';

    it('PAC ledger still marks four columns as always zero, and has no transfer nor foreign withholding column', () => {
        expect(ledgerFieldList('pac')).toEqual([...LEDGER_FIELDS]);
        expect(LEDGER_FIELDS).toHaveLength(14);
        expect(ledgerFieldList('pac')).not.toContain('transfer_in');
        expect(ledgerFieldList('pac')).not.toContain('foreign_withholding_tax');
        const alwaysZero = ledgerFieldList('pac').filter((field) => ledgerHelpKey(field, 'pac') === `${PAC_SHARED}.help.alwaysZero`);
        expect(alwaysZero).toEqual(['gross_sell_credit', 'sell_fees', 'broker_withheld_tax', 'self_reserved_tax']);
        expect(ledgerHelpKey('funding_in', 'pac')).toBe(`${PAC_SHARED}.help.funding_in`);
        expect(ledgerLabelKey('funding_in')).toBe(`${PAC_SHARED}.fields.funding_in`);
    });

    it('the Rebalancer has the transfer columns after the funding ones, in the order of the ledger identity', () => {
        const fields = ledgerFieldList('rebalancer');
        expect(fields.slice(0, 5)).toEqual(['initial_selected', 'funding_in', 'funding_out', 'transfer_in', 'transfer_out']);
        expect(fields.filter((field) => !field.startsWith('transfer_') && field !== ('foreign_withholding_tax' as string))).toEqual([...LEDGER_FIELDS]);
        expect(ledgerLabelKey('transfer_in')).toBe(`${REBALANCER}.fields.transfer_in`);
        expect(ledgerLabelKey('transfer_out')).toBe(`${REBALANCER}.fields.transfer_out`);
    });

    it('the foreign withholding is a column of the Rebalancer, right after the tax the Broker withholds', () => {
        const fields: string[] = [...ledgerFieldList('rebalancer')];
        expect(fields).toContain('foreign_withholding_tax');
        expect(fields.indexOf('foreign_withholding_tax')).toBe(fields.indexOf('broker_withheld_tax') + 1);
        // The name is the one of the money lost's entry: one word for one figure.
        expect(ledgerLabelKey('foreign_withholding_tax')).toBe('tools.portfolioRebalancer.planner.result.kpi.foreignWithholding');
    });

    it('the Rebalancer help: deposits, no funding out, its transfers, its own words for sales and taxes; never the PAC note', () => {
        const help = Object.fromEntries(ledgerFieldList('rebalancer').map((field) => [field, ledgerHelpKey(field, 'rebalancer')]));
        expect(Object.values(help)).not.toContain(`${PAC_SHARED}.help.alwaysZero`);
        expect(help.funding_in).toBe(`${REBALANCER}.help.funding_in`);
        expect(help.funding_out).toBe(`${REBALANCER}.help.funding_out`);
        expect(help.transfer_in).toBe(`${REBALANCER}.help.transfer_in`);
        expect(help.transfer_out).toBe(`${REBALANCER}.help.transfer_out`);
        for (const field of ['gross_sell_credit', 'sell_fees', 'broker_withheld_tax', 'foreign_withholding_tax', 'self_reserved_tax']) expect(help[field], field).toBe(`${REBALANCER}.help.${field}`);
        expect(help.buy_debit).toBe(`${PAC_SHARED}.help.buy_debit`);
    });

    it('every name and help the two Tools may read is in the catalogue', () => {
        for (const text of ['pac', 'rebalancer'] as const)
            for (const field of ledgerFieldList(text)) {
                expect(catalogueMessage(ledgerLabelKey(field)), ledgerLabelKey(field)).toBeTypeOf('string');
                expect(catalogueMessage(ledgerHelpKey(field, text)), ledgerHelpKey(field, text)).toBeTypeOf('string');
            }
    });

    it("on the engine's G5 answer the transfer columns speak", () => {
        const rows = (browser.result.primary_solution as unknown as RebalancerSolution).ledger_rows;
        expect(ledgerFields(rows, false, ledgerFieldList('rebalancer'))).toEqual(expect.arrayContaining(['transfer_in', 'transfer_out']));
        expect(ledgerFields(rows, true, ledgerFieldList('rebalancer'))).toEqual(ledgerFieldList('rebalancer'));
    });
});

/**
 * F4a of project 67, step 6 (the D4 follow-up): a tie-break can be unfinished without any limit, its plan set aside by the
 * exact comparison; the «Status» help says so. SLIP-D3: the PAC's cascade is the Rebalancer's since A2b, so one help.
 */
describe('the «Status» help of the solver stages', () => {
    it('names the tie-break set aside, in both Tools', () => {
        expect(proofStatusHelpKey()).toBe('tools.portfolioRebalancer.planner.result.proof.help.status');
        expect(catalogueMessage(proofStatusHelpKey()), 'the key is in the catalogue').toBeTypeOf('string');
    });
});

/**
 * F4a of project 67, step 7: the «Proven optimal» badge says what is proven, the objective (the score, or the distance
 * then the money lost), not «objective by objective in the order chosen in Strategy»: the tie-breaks may stop earlier,
 * and they only choose among plans as good. SLIP-D3: the PAC's cascade is the Rebalancer's since A2b, so one help.
 */
describe('resultBadges — the proof badge', () => {
    const proven: ProofCase = {proof: 'optimal_proven', outcome: 'incumbent_found', stop_reason: 'time_limit', help: '', why: ''};
    it('names the objective it proves, the tie-breaks apart', () => {
        const help = badgeById(resultBadges(readyResult(proven)), 'proof').help;
        expect(help.key).toBe('tools.portfolioRebalancer.planner.result.badges.help.optimalProven');
        expect(catalogueMessage(help.key), 'the key is in the catalogue').toBeTypeOf('string');
    });
});

/**
 * Lot MG of project 67 (the developer's «ottimo dimostrato» / «ottimo locale (entro X)»): a plan not proven reads «local
 * optimum», with its margin in parentheses when the backend publishes one (`proof.margin`, in the valuation currency), and
 * its help says what the margin is, with «should» (the bound is the solver's). The margin is money: personal, masked with
 * privacy on. Without a margin, «local optimum» alone. Keys are tested, never the texts.
 */
describe('resultBadges — a result with no plan is not a «local optimum» (lot MG)', () => {
    it('the no-plan states keep their own name for the proof', () => {
        for (const c of CASES.filter((item) => item.outcome === 'no_incumbent')) expect(badgeById(resultBadges(readyResult(c)), 'proof').key, caseTitle(c)).toBe('tools.pacAllocator.planner.result.badges.noPlanNotProven');
        expect(catalogueMessage('tools.pacAllocator.planner.result.badges.noPlanNotProven')).toBeTypeOf('string');
    });
});

describe('resultBadges — «local optimum» and its margin (lot MG)', () => {
    const digits = catalogCurrencyDigits([{currency: 'EUR', minor_unit: '0.01'}]);
    const notProven = (margin: {amount: string; currency: string} | null) =>
        ({outcome: 'incumbent_found', stop_reason: 'completed', proof: {kind: 'not_proven', reason_code: 'allocation.proof_not_confirmed', margin}, primary_solution: {validation: 'decimal_verified'}}) as unknown as PlannerReadyResult;

    it('names the margin in the badge, and the help says what it is', () => {
        const badge = badgeById(resultBadges(notProven({amount: '0.14', currency: 'EUR'}), digits), 'proof');
        expect(badge.key).toBe('tools.pacAllocator.planner.result.badges.notProvenWithin');
        expect(badge.values?.margin).toBe(formatPlannerMoneyPlain('0.14', 'EUR', {digits}));
        expect(badge.help.extra?.key).toBe('tools.pacAllocator.planner.result.badges.help.margin');
        expect(badge.help.extra?.values?.margin).toBe(badge.values?.margin);
        for (const key of [badge.key, badge.help.extra?.key as string]) expect(catalogueMessage(key), key).toBeTypeOf('string');
    });

    it('without a margin, «local optimum» alone', () => {
        const badge = badgeById(resultBadges(notProven(null), digits), 'proof');
        expect(badge.key).toBe('tools.pacAllocator.planner.result.badges.notProven');
        expect([badge.values, badge.help.extra]).toEqual([undefined, undefined]);
    });

    it('the margin is personal: masked with privacy on', () => {
        setPrivacyEnabled(true);
        try {
            expect(badgeById(resultBadges(notProven({amount: '0.14', currency: 'EUR'}), digits), 'proof').values?.margin).toContain(PRIVACY_PLACEHOLDER);
        } finally {
            setPrivacyEnabled(false);
        }
    });
});

/**
 * TL-8 of project 67 (the developer's answer of 23/11): «Operational plan» counts every numbered step and every order, the
 * same rule in both Tools; an exchange the Broker makes by itself is no step. Built from the lists alone: `planSteps` reads
 * a step's `sequence` and an exchange's `mode`.
 */
describe('planStepCount — the steps of the plan, in both Tools (TL-8)', () => {
    const deposit = (sequence: number) => ({action_id: `deposit:${sequence}`, sequence}) as unknown as RebalancerSolution['funding_actions'][number];
    const exchange = (mode: 'manual' | 'automatic', sequence: number | null) => ({conversion_id: `fx:${mode}`, mode, sequence, broker_id: 'broker:1'}) as unknown as RebalancerSolution['conversions'][number];
    const orders = (count: number) => Array.from({length: count}, (_, index) => ({order_id: `order:${index}`, sequence: 10 + index}));

    it('a PAC plan of cash only, two deposits: 2', () => {
        expect(planStepCount({funding_actions: [deposit(1), deposit(2)], conversions: [], order_rows: []})).toBe(2);
    });

    it('a PAC plan with two deposits and five orders: 7, where it showed the orders alone', () => {
        expect(planStepCount({funding_actions: [deposit(1), deposit(2)], conversions: [], order_rows: orders(5)})).toBe(7);
    });

    it('an exchange you make counts, one the Broker makes when it buys does not', () => {
        expect(planStepCount({funding_actions: [], conversions: [exchange('manual', 1), exchange('automatic', null)], order_rows: orders(1)})).toBe(2);
    });

    it('the Rebalancer: unchanged — deposits, exchanges, transfers and orders', () => {
        const solution = browser.result.primary_solution as unknown as RebalancerSolution;
        const manual = solution.conversions.filter((action) => action.mode === 'manual').length;
        expect(planStepCount(solution)).toBe(solution.funding_actions.length + manual + solution.transfers.length + solution.order_rows.length);
    });
});

/**
 * A plan that sells (lot PN-F4b of release 1.5). `rebalancer-sales.json` is an engine answer (`plan_rebalancing`) to a
 * scenario with invented data, never edited; read through the Rebalancer's own codecs, as the run does. Its counter: a
 * deposit (1), three sales on Broker X (2–4), one on Broker Y (5), two transfers (6–7), a conversion (8), a purchase (9).
 *
 * The plan is a list of blocks in the counter's order: consecutive steps are one block, consecutive sales of one Broker one
 * block, and the purchases stay apart, per Broker. The frontend has no rule about which kind, or which sale, goes first: the
 * variants renumber a clone in ways the engine would not, and the blocks must follow the numbers.
 */
describe('a plan that sells (lot PN-F4b)', () => {
    const contract = toolContractMap.portfolio_rebalancer['2.1.0'];

    function answer() {
        const result = contract.output.parse(sales.result) as unknown as PlannerReadyResult;
        const request = contract.input.parse(sales.request) as unknown as PlannerResolvedRequest;
        return {result, request, solution: (result as unknown as {primary_solution: RebalancerSolution}).primary_solution};
    }

    /** The solution with its counter rewritten: `numbers` maps a published number to the new one. */
    function renumbered(numbers: Record<number, number>): RebalancerSolution {
        const solution = structuredClone(answer().solution);
        const rows: {sequence: number | null}[] = [...solution.funding_actions, ...solution.conversions, ...solution.transfers, ...solution.order_rows];
        for (const row of rows) if (row.sequence !== null) row.sequence = numbers[row.sequence] ?? row.sequence;
        return solution;
    }

    /** A block as the tests read it: its kind, its Broker, and the numbers it holds, in its order. */
    const shape = (blocks: readonly PlanBlock[]) => blocks.map((block) => (block.kind === 'steps' ? ['steps', block.steps.map((step) => step.sequence)] : ['sells', block.brokerId, block.orders.map((order) => order.sequence)]));

    it('control: the published counter of the fixture, through the codecs', () => {
        const {solution} = answer();
        const rows = [
            ...solution.funding_actions.map((row) => [row.sequence, 'funding', row.destination_broker_id]),
            ...solution.transfers.map((row) => [row.sequence, 'transfer', row.source_broker_id]),
            ...solution.conversions.map((row) => [row.sequence, row.mode, row.broker_id]),
            ...solution.order_rows.map((row) => [row.sequence, row.kind, row.broker_id]),
        ].sort((a, b) => Number(a[0]) - Number(b[0]));
        expect(rows).toEqual([
            [1, 'funding', 'broker-y'],
            [2, 'sell', 'broker-x'],
            [3, 'sell', 'broker-x'],
            [4, 'sell', 'broker-x'],
            [5, 'sell', 'broker-y'],
            [6, 'transfer', 'broker-x'],
            [7, 'transfer', 'broker-x'],
            [8, 'manual', 'broker-y'],
            [9, 'buy', 'broker-y'],
        ]);
    });

    it('the sales and the purchases are two lists, each by number whatever the order of the rows', () => {
        const solution = structuredClone(answer().solution);
        solution.order_rows.reverse();
        const sells: RebalancerSellRow[] = planSells(solution);
        expect(sells.map((row) => [row.kind, row.sequence])).toEqual([
            ['sell', 2],
            ['sell', 3],
            ['sell', 4],
            ['sell', 5],
        ]);
        expect(planBuys(solution.order_rows).map((row) => row.sequence)).toEqual([9]);
    });

    it('a plan that only buys has no sale, and all its orders are purchases', () => {
        const solution = browser.result.primary_solution as unknown as RebalancerSolution;
        expect(planSells(solution)).toEqual([]);
        expect(planBuys(solution.order_rows).map((row) => row.order_id)).toEqual([...solution.order_rows].sort((a, b) => a.sequence - b.sequence).map((row) => row.order_id));
    });

    it('steps and sales are blocks in the counter’s order, one block of sales per Broker', () => {
        const blocks = planBlocks(answer().solution);
        expect(shape(blocks)).toEqual([
            ['steps', [1]],
            ['sells', 'broker-x', [2, 3, 4]],
            ['sells', 'broker-y', [5]],
            ['steps', [6, 7, 8]],
        ]);
        expect(new Set(blocks.map((block) => block.id)).size, 'one id per block').toBe(blocks.length);
    });

    it('a transfer numbered between two sales of a Broker splits them into two blocks, with their own ids', () => {
        const blocks = planBlocks(renumbered({6: 3, 3: 4, 4: 5, 5: 6}));
        expect(shape(blocks)).toEqual([
            ['steps', [1]],
            ['sells', 'broker-x', [2]],
            ['steps', [3]],
            ['sells', 'broker-x', [4, 5]],
            ['sells', 'broker-y', [6]],
            ['steps', [7, 8]],
        ]);
        expect(new Set(blocks.map((block) => block.id)).size, 'one id per block').toBe(blocks.length);
    });

    it('a gain numbered before a loss stays first: no rule about losses here', () => {
        const [, block] = planBlocks(renumbered({2: 3, 3: 2}));
        expect(block.kind).toBe('sells');
        expect(block.kind === 'sells' && block.orders.map((order) => order.asset_id)).toEqual(['fund', 'stock-loss', 'stock-us']);
    });

    it('a plan that only buys is one block of steps, and none when it has no step', () => {
        const solution = browser.result.primary_solution as unknown as RebalancerSolution;
        expect(shape(planBlocks(solution))).toEqual([['steps', [1, 2]]]);
        const emptied: RebalancerSolution = {...solution, funding_actions: [], conversions: [], transfers: []};
        expect(planBlocks(emptied)).toEqual([]);
    });

    it('the count of the plan includes the sales: nine', () => {
        expect(planStepCount(answer().solution)).toBe(9);
    });

    it('the key of the offset across currencies is the one two of the four sales carry', () => {
        expect(TAX_OFFSET_CURRENCIES_KEY).toBe('portfolio_rebalancer.tax_offset_across_currencies');
        expect(
            planSells(answer().solution)
                .filter((row) => row.explanation_keys.includes(TAX_OFFSET_CURRENCIES_KEY))
                .map((row) => row.sequence),
        ).toEqual([3, 4]);
    });

    it('the lookup names a basket of the request, and nothing for one it does not hold or for a request with no tax', () => {
        const {result, request} = answer();
        const basket = (sales.request.tax.baskets as {basket_id: string; name: string}[])[0];
        const lookup = planLookup(result, request, resultNames(result));
        expect(lookup.basket(basket.basket_id)).toBe(basket.name);
        expect(lookup.basket('basket:none')).toBeNull();
        const invest = contract.input.parse(browser.request) as unknown as PlannerResolvedRequest;
        expect(planLookup(result, invest, resultNames(result)).basket(basket.basket_id)).toBeNull();
    });
});

/**
 * PN-R2B of release 1.5: the colour of a margin. Full yellow at the plan's base × 0,00025 (10 € on a base of
 * 40 000 €), green at zero, mixed between: `t = min(1, margin / (base × 0,00025))`. It colours, it is never a figure;
 * the only figure is the end of the scale, masked by its formatter like every money of the plan.
 */
function marginResult(margin: {amount: string; currency: string} | null, base = '40000', currency = 'EUR'): PlannerReadyResult {
    return {outcome: 'incumbent_found', proof: {kind: 'not_proven', margin}, primary_solution: {accounting: {fixed_reference: {value: {kind: 'finite_decimal', value: base}, currency}}}} as unknown as PlannerReadyResult;
}

const euros = (amount: string) => ({amount, currency: 'EUR'});

describe('the margin scale (PN-R2B)', () => {
    it.each([
        ['0', '40000', 0],
        ['5', '40000', 0.5],
        ['10', '40000', 1],
        ['25', '40000', 1],
        ['0.1', '1000', 0.4],
    ])('a margin of %s on a base of %s is at %s', (margin, base, level) => {
        expect(planMarginScale(marginResult(euros(margin), base))?.level).toBeCloseTo(level, 9);
    });

    it('is nothing without a published margin', () => {
        expect(planMarginScale(marginResult(null))).toBeNull();
    });

    it('is full yellow when the base cannot compare: zero, or another currency', () => {
        for (const result of [marginResult(euros('1'), '0'), marginResult(euros('1'), '40000', 'USD')]) {
            expect(planMarginScale(result)).toEqual({level: 1, end: null});
        }
    });

    it("ends at base × 0,00025, in the plan's currency", () => {
        const end = planMarginScale(marginResult(euros('1'), '40000'))?.end;
        expect(end?.currency).toBe('EUR');
        expect(Number(end?.amount)).toBeCloseTo(10, 6);
        expect(end?.amount).not.toContain('e');
    });

    it('the level of two numbers is bounded, and full when the base is not a positive number', () => {
        expect(marginScaleLevel(-1, 40000)).toBe(0);
        expect(marginScaleLevel(1e9, 40000)).toBe(1);
        expect([marginScaleLevel(1, 0), marginScaleLevel(1, -5), marginScaleLevel(1, Number.NaN)]).toEqual([1, 1, 1]);
    });

    it('the shade mixes the success and warning roles in oklab, by the level', () => {
        const half = marginShade(0.5);
        expect(half.background).toBe('color-mix(in oklab, var(--lf-success-soft), var(--lf-warning-soft) 50%)');
        expect(half.border).toBe('color-mix(in oklab, var(--lf-success-line), var(--lf-warning-line) 50%)');
        expect(half.text).toBe('color-mix(in oklab, var(--lf-success-on-soft), var(--lf-warning-on-soft) 50%)');
        expect(marginShade(0).background).toContain(' 0%)');
        expect(marginShade(1).text).toContain(' 100%)');
    });
});
