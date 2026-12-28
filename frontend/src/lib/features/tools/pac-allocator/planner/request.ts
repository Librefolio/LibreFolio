/**
 * Draft → PlannerRequest (C2) and the local problems that block sending (D8).
 *
 * Local checks are shape and same-unit checks only; every economic rule
 * (reachability, fees, FX closure, minimums, feasibility) stays in the
 * backend. A missing price or rate is not a local problem: the backend
 * answers `needs_input` and names it.
 *
 * The wire is compact (plan-phase00PacContractCompaction §1-§3): a field that
 * holds its schema default is left out, and the codec fills it back in. The
 * builder returns both forms: `request`, the body that is sent, and
 * `resolved`, the codec's parsed output, which the result views read.
 */
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import {canonicalInput, compareDecimal, decimalSign, isWholeDecimal, percentToFraction, sumControlPercentages} from '$lib/utils/core/exactDecimal';
import {PLANNER_OPERATION} from './defaults';
import {limitsConflict, parseLimit, shareAboveHundred, wireLimit} from './limits';
import {cashTargetEntries, positionOnlyBrokers, positionQuantityValid, rebalancerHoldings, rebalancerTax, taxProblems, wireFidelity} from './request.rebalancer';
import {OTHER_CASH_KEY, priceIsCopied, routeKey, sameExposures, selectionExceedsAvailable, type CopyRef, type DraftAsset, type DraftBroker, type DraftFee, type DraftMode, type DraftRoute, type PlannerDraft, type TargetRow} from './draft.svelte';
import {hasOwnCashTarget, isInsideOtherCash, otherCashName} from './otherCash';
import {toPlannerId, toPlannerTimestamp} from './source';
import type {
    PlannerRequest,
    PlannerRequestAsset,
    PlannerRequestBroker,
    PlannerRequestCapability,
    PlannerRequestCash,
    PlannerRequestExposure,
    PlannerRequestExposureLabel,
    PlannerRequestFeeSchedule,
    PlannerRequestFundingRoute,
    PlannerRequestOrderRoute,
    PlannerRequestProvenance,
    PlannerResolvedRequest,
    PlannerExactMoney,
    PlannerIssue,
    PlannerStep,
} from './types';
import {entityLabel, issueParamValues} from './issues';
import {formatExactMoneyPlain} from './format';
import {compareExact} from './result/model';
import {isCurrencyCode} from '$lib/utils/currency/currencyCode';

export interface LocalProblem {
    id: string;
    step: PlannerStep;
    /** Suffix under `tools.pacAllocator.planner.problems.`. */
    key: string;
    fallback: string;
    values: Record<string, string>;
    /** Entity label shown before the message (a name, never an amount). */
    entity: string | null;
    /** Other steps where the user can solve it too: one more «Go to» each. */
    otherSteps?: PlannerStep[];
}

/** Wire ids → draft entities, used to route backend issues to steps and labels. */
export interface RequestIdMap {
    routes: Map<string, {assetKey: string; brokerKey: string}>;
    funding: Map<string, {brokerKey: string; fundingKey: string}>;
    capabilities: Map<string, {brokerKey: string; modeKey: string}>;
    provenance: Map<string, {step: PlannerStep; entityKey: string}>;
}

export interface BuiltRequest {
    /** The compact body that is sent. */
    request: PlannerRequest;
    /** `request` as the codec resolves it, every default filled in: the result views read this one. */
    resolved: PlannerResolvedRequest;
    ids: RequestIdMap;
    revision: number;
    fingerprint: string;
    counts: {assets: number; operativeBrokers: number; buyRoutes: number; sellRoutes: number; fxPairs: number};
}

export type BuildOutcome = {ok: true; built: BuiltRequest} | {ok: false; problems: LocalProblem[]};

const SAFE_INTEGER = /^(?:0|[1-9][0-9]*)$/;

export function capabilityId(brokerKey: string, mode: DraftMode): string {
    return `${brokerKey}/mode:${mode.currency}`;
}

export function feeScheduleId(brokerKey: string, mode: DraftMode, side: 'buy' | 'sell' = 'buy'): string {
    return `${brokerKey}/fee:${mode.currency}:${side}`;
}

function copyProvenanceId(stamp: CopyRef): string | null {
    return toPlannerId(`${stamp.copyId}/${stamp.provenanceId}`);
}

function manualProvenanceId(entityKey: string, suffix = ''): string | null {
    return toPlannerId(`manual:${entityKey}${suffix}`);
}

function wireDecimal(text: string): string | null {
    return canonicalInput(text);
}

/** A typed amount below zero; `-0` is zero, and an empty or non-numeric text is not negative. */
function isNegative(decimal: string | null): boolean {
    return decimal !== null && decimalSign(decimal) === -1;
}

function wireFraction(percentText: string): string | null {
    const canonical = canonicalInput(percentText);
    return canonical === null ? null : percentToFraction(canonical);
}

function wireInteger(text: string): number | null {
    const trimmed = text.trim();
    if (!SAFE_INTEGER.test(trimmed)) return null;
    const value = Number(trimmed);
    return Number.isSafeInteger(value) ? value : null;
}

/**
 * `{[key]: value}`, or nothing when `value` is null. The compact wire leaves a
 * field out when it holds its schema default: the key is absent, never
 * `undefined`, because the tool client refuses an `undefined` value.
 */
function field<K extends string, V>(key: K, value: V | null): Partial<Record<K, V>> {
    return value === null ? {} : ({[key]: value} as Partial<Record<K, V>>);
}

/** `value`, or null when it is zero: the default of every rate and fee. */
function nonZero(value: string): string | null {
    return decimalSign(value) === 0 ? null : value;
}

/** `items`, or null when the list is empty: the default of every list. */
function nonEmpty<T>(items: T[]): T[] | null {
    return items.length > 0 ? items : null;
}

/**
 * The fee schedule of one side of a mode, without its zero fields (§3). A rate-only
 * schedule therefore names no currency. For a BUY, null when every fee is zero: a
 * route with no schedule is a BUY without fees. A SALE route requires its
 * schedule, so it travels even when every fee is zero; «same as the purchase»
 * sends the purchase fee.
 */
function feeSchedule(brokerKey: string, mode: DraftMode, side: 'buy' | 'sell' = 'buy'): PlannerRequestFeeSchedule | null {
    const fee: DraftFee = side === 'sell' ? (mode.sale ?? mode) : mode;
    const money = (text: string) => {
        const amount = nonZero(wireDecimal(text) as string);
        return amount === null ? null : {amount, currency: mode.currency};
    };
    const cap = fee.cap.trim() === '' ? null : (wireDecimal(fee.cap) as string);
    const fees = {
        ...field('fixed_fee', money(fee.fixedFee)),
        ...field('rate', nonZero(wireFraction(fee.ratePercent) as string)),
        ...field('variable_floor', money(fee.floor)),
        ...field('variable_cap', cap === null ? null : {kind: 'amount' as const, amount: {amount: cap, currency: mode.currency}}),
    };
    if (side === 'buy' && Object.keys(fees).length === 0) return null;
    return {fee_schedule_id: feeScheduleId(brokerKey, mode, side), capability_id: capabilityId(brokerKey, mode), side, ...fees};
}

function exposuresUnchanged(asset: DraftAsset): boolean {
    return asset.exposureStamp !== null && sameExposures(asset.exposures, asset.copiedExposures);
}

class ProblemList {
    readonly items: LocalProblem[] = [];

    add(step: PlannerStep, key: string, fallback: string, entity: string | null = null, values: Record<string, string> = {}, otherSteps?: PlannerStep[]): void {
        const id = `${step}|${key}|${entity ?? ''}|${JSON.stringify(values)}`;
        if (!this.items.some((item) => item.id === id)) this.items.push({id, step, key, fallback, values, entity, ...(otherSteps ? {otherSteps} : {})});
    }
}

function cashLabel(draft: PlannerDraft, brokerKey: string, currency: string): string {
    return `${draft.broker(brokerKey)?.name ?? brokerKey} · ${currency}`;
}

/** A target row by its name: an Asset's, a cash entry's Broker and currency, or «All the cash». */
function targetRowName(draft: PlannerDraft, row: TargetRow): string {
    if (row.kind === 'asset') return row.asset.name;
    return row.kind === 'cash' ? cashLabel(draft, row.entry.brokerKey, row.entry.currency) : otherCashName(hasOwnCashTarget(draft));
}

/** A limit problem, with the Asset it is about (null for the sum of the share minimums): the line under the table reads its limits. */
export type LimitProblem = Omit<LocalProblem, 'id' | 'step'> & {assetKey: string | null};

/**
 * The limits' own problems (F2 of project 67), in row order: the shape of each field, a share above 100%, a minimum above
 * the maximum in the same form, and the share minimums together above 100% (an exact sum, like the targets'). Shown live
 * under the targets table and part of `localProblems`, so «Continue» and «Calculate» stop on them. Two limits in
 * different forms, or amounts against the plan's total, need the Tool's reference: the backend checks them.
 */
export function limitProblems(draft: PlannerDraft): LimitProblem[] {
    const found: LimitProblem[] = [];
    const shareMinimums: {key: string; inside: boolean; name: string; percent: string}[] = [];
    for (const row of draft.targetRows) {
        const limits = draft.data.limits[row.key];
        if (!limits) continue;
        // A cash entry is named by its Broker and currency; the checks below are the same for every kind of row.
        const asset = row.kind === 'asset' ? row.asset : {key: row.key, name: targetRowName(draft, row)};
        const minimum = parseLimit(limits.minimum);
        const maximum = parseLimit(limits.maximum);
        if (minimum === 'invalid' || maximum === 'invalid') found.push({key: 'limitInvalid', fallback: 'A limit is not an amount or a percentage from 0.', entity: asset.name, assetKey: asset.key, values: {}});
        else if (shareAboveHundred(minimum) || shareAboveHundred(maximum)) found.push({key: 'limitShareAboveHundred', fallback: 'A limit in percent cannot be above 100%.', entity: asset.name, assetKey: asset.key, values: {}});
        else if (limitsConflict(limits)) found.push({key: 'limitMinAboveMax', fallback: 'The minimum is above the maximum.', entity: asset.name, assetKey: asset.key, values: {}});
        // A share above 100% is its own problem: it stays out of the sum, so it is not reported twice.
        if (minimum !== null && minimum !== 'invalid' && minimum.kind === 'share' && !shareAboveHundred(minimum)) shareMinimums.push({key: asset.key, inside: isInsideOtherCash(draft, row), name: asset.name, percent: minimum.percent});
    }
    // «All the cash» holds the cash entries at 0 %: of their minimums together and its own, only the larger counts.
    const all = shareMinimums.find((item) => item.key === OTHER_CASH_KEY);
    const insideTotal = sumControlPercentages(shareMinimums.filter((item) => item.inside).map((item) => item.percent)) ?? '0';
    const insideLarger = all !== undefined && compareDecimal(insideTotal, all.percent) === 1;
    const counted = all === undefined ? shareMinimums : shareMinimums.filter((item) => (insideLarger ? item !== all : !item.inside));
    const shareTotal = sumControlPercentages(counted.map((item) => item.percent));
    if (shareTotal !== null && compareDecimal(shareTotal, '100') === 1) {
        found.push({key: 'limitShareMinimumsAboveHundred', fallback: 'The minimums in percent add up to more than 100%: {assets}.', entity: null, assetKey: null, values: {assets: counted.map((item) => item.name).join(', ')}});
    }
    return found;
}

/**
 * One of the limits' cross checks the last preview names: its code, the target entry it is on (contract 2.0.0) and its
 * params (the sum of the minimums carries the sum it counted and the base it used, TL-4 of project 67).
 */
export type PreviewLimitProblem = Pick<PlannerIssue, 'code' | 'path' | 'params'>;

/** The sentence of each cross check, under `tools.pacAllocator.planner.issues.`: the words «Calculate» shows for it. */
const PREVIEW_LIMIT_FALLBACKS: Record<string, string> = {
    bound_min_above_max: 'The minimum is higher than the maximum.',
    bounds_min_sum_exceeds_reference: 'The minimums add up to {minimums}: more than the cash the plan can invest, {reference}.',
    bound_max_below_current: 'The maximum is below what the plan already holds: only the “Invest and sell” strategy can respect it.',
};

/**
 * The limits' cross checks that need the Tool's reference, as the last preview names them (R1-E of project 67: «mi
 * aspettavo già in 6 un banner»): an amount against the plan's total, a minimum above a maximum in the other form, a maximum
 * below what is held today. They warn in the Targets step; they stop nothing, as the backend's answer may be a draft old:
 * «Calculate» answers them again. The wire names the minimums' sum once per entry: here it is one line naming them all. A
 * problem the page already says (`limitProblems`: a minimum above the maximum in the same form, share minimums above 100%) is
 * not said twice.
 */
export function previewLimitProblems(draft: PlannerDraft, problems: readonly PreviewLimitProblem[]): LimitProblem[] {
    const local = limitProblems(draft);
    const conflicts = new Set(local.filter((problem) => problem.key === 'limitMinAboveMax').map((problem) => problem.assetKey));
    const shareSum = local.some((problem) => problem.key === 'limitShareMinimumsAboveHundred');
    const found: LimitProblem[] = [];
    const sumNames: string[] = [];
    let sumValues: Record<string, string> = {};
    for (const problem of problems) {
        const key = problem.code.replace(/^allocation\./, '');
        if (!(key in PREVIEW_LIMIT_FALLBACKS)) continue;
        const entity = 'entity_kind' in problem.path ? {kind: problem.path.entity_kind, id: problem.path.entity_id} : null;
        const name = entityLabel(draft, entity);
        // A target entry is the row of its Asset, or of its cash entry («<broker>:CURRENCY» on the wire).
        const rowKey = entity === null ? null : entity.kind === 'asset' ? entity.id : entity.kind === 'other_cash' ? OTHER_CASH_KEY : (draft.targetRows.find((row) => row.kind === 'cash' && `${row.entry.brokerKey}:${row.entry.currency}` === entity.id)?.key ?? entity.id);
        if (key === 'bounds_min_sum_exceeds_reference') {
            if (!shareSum && name !== null && !sumNames.includes(name)) sumNames.push(name);
            // Every entry of the sum carries the same two figures: the line says them once.
            sumValues = issueParamValues(problem);
            continue;
        }
        if (key === 'bound_min_above_max' && conflicts.has(rowKey)) continue;
        found.push({key, fallback: PREVIEW_LIMIT_FALLBACKS[key], entity: name, assetKey: rowKey, values: {}});
    }
    if (sumNames.length > 0) found.push({key: 'bounds_min_sum_exceeds_reference', fallback: PREVIEW_LIMIT_FALLBACKS.bounds_min_sum_exceeds_reference, entity: sumNames.join(', '), assetKey: null, values: sumValues});
    return found;
}

/** Whether the preview names `rowKey` in the sum of the minimums: its own line then says what the minimum alone said. */
function inMinimumsSum(problems: readonly PreviewLimitProblem[], rowKey: string): boolean {
    return problems.some((problem) => problem.code === 'allocation.bounds_min_sum_exceeds_reference' && 'entity_kind' in problem.path && problem.path.entity_kind === 'asset' && problem.path.entity_id === rowKey);
}

/** Whether the Asset `assetKey` has a minimum, an amount, above `total` (`minimumsAboveTotal`; its field is drawn red). */
export function minimumAboveTotal(draft: PlannerDraft, assetKey: string, total: PlannerExactMoney | null): boolean {
    if (total === null) return false;
    const minimum = parseLimit(draft.data.limits[assetKey]?.minimum);
    if (minimum === null || minimum === 'invalid' || minimum.kind !== 'amount') return false;
    return compareExact({kind: 'finite_decimal', value: minimum.value}, total.value) === 1;
}

/**
 * The Assets whose minimum, an amount, is alone above the Tool's base (TL-4 of project 67: «mi aspettavo che appena il
 * numero inserito fosse troppo alto il banner comparisse»): said at once, on the base of the last preview (`total`, its
 * figure while a newer one is on its way), before the preview names the sum. An Asset only: for a cash entry the backend
 * counts only the part of the minimum above the cash that reaches no buy, so the page would be stricter than the plan.
 * A share above 100% is `limitProblems`' own. It warns and stops nothing, like the preview's checks; once the preview
 * names the Asset in the sum of the minimums, that line says it, with both figures. No base (no preview yet, or a failed
 * one): nothing to compare with.
 */
export function minimumsAboveTotal(draft: PlannerDraft, total: PlannerExactMoney | null, problems: readonly PreviewLimitProblem[] = []): LimitProblem[] {
    if (total === null) return [];
    const found: LimitProblem[] = [];
    for (const row of draft.targetRows) {
        if (row.kind !== 'asset' || !minimumAboveTotal(draft, row.key, total)) continue;
        if (inMinimumsSum(problems, row.key)) continue;
        found.push({key: 'limitMinimumAboveTotal', fallback: 'The minimum alone is above the cash the plan can invest, {reference}.', entity: row.asset.name, assetKey: row.key, values: {reference: formatExactMoneyPlain(total)}});
    }
    return found;
}

/** D8: problems that stop the request before it is sent. */
export function localProblems(draft: PlannerDraft): LocalProblem[] {
    const problems = new ProblemList();
    const data = draft.data;
    if (!isCurrencyCode(data.valuationCurrency)) problems.add('scenario', 'valuationCurrencyMissing', 'The valuation currency is missing.');

    // Liquidity
    // A step never stops on a later choice (PN §9.8): the Rebalancer may sell to buy, so with no money only «Invest only»
    // stops, at the Strategy step. The PAC always invests money, so it stops at the Cash step.
    if (data.cash.length === 0 && data.contributions.length === 0) {
        if (!draft.profile.positions) problems.add('liquidity', 'noLiquidity', 'Add at least one cash row or contribution.');
        else if (data.policy === 'invest_only') problems.add('strategy', 'noLiquidityInvestOnly', 'With «Invest only» you need money to invest: add it in the Cash step, or choose «Invest and sell».', null, {}, ['liquidity']);
    }
    for (const cash of data.cash) {
        const label = cashLabel(draft, cash.brokerKey, cash.currency);
        const available = wireDecimal(cash.available);
        const selected = wireDecimal(cash.selected);
        if (cash.origin === 'manual' && available === null) problems.add('liquidity', 'declaredMissing', "'Declared cash' is empty or not a number.", label);
        else if (cash.origin === 'manual' && isNegative(available)) problems.add('liquidity', 'declaredNegative', "'Declared cash' cannot be negative.", label);
        if (cash.selected.trim() === '') problems.add('liquidity', 'selectedMissing', "'Amount to use' is empty.", label);
        else if (selected === null) problems.add('liquidity', 'selectedInvalid', "'Amount to use' is not a number.", label);
        else if (isNegative(selected)) problems.add('liquidity', 'selectedNegative', "'Amount to use' cannot be negative.", label);
        // As in the backend (normalize/funding.py, validate_cash): against a negative balance, «exceeds» adds nothing to the negative.
        else if (!isNegative(available) && selectionExceedsAvailable(cash)) problems.add('liquidity', 'selectedExceedsAvailable', "'Amount to use' exceeds the available amount in the same currency.", label);
    }
    for (const item of data.contributions) {
        const label = item.label.trim() || item.currency;
        if (item.label.trim() === '') problems.add('liquidity', 'contributionLabelMissing', 'The contribution label is empty.', label);
        const amount = wireDecimal(item.amount);
        if (amount === null) problems.add('liquidity', 'contributionAmountMissing', 'The contribution amount is empty or not a number.', label);
        else if (isNegative(amount)) problems.add('liquidity', 'contributionAmountNegative', 'The contribution amount cannot be negative.', label);
    }

    // Brokers
    if (draft.operativeBrokers.length === 0) problems.add('brokers', 'noOperativeBroker', 'Add at least one Broker on which orders can be proposed.');
    for (const broker of data.brokers) {
        if (broker.name.trim() === '') problems.add('brokers', 'brokerNameMissing', 'The Broker name is empty.', broker.key);
        if (!broker.fundingOnly && broker.modes.length === 0) problems.add('brokers', 'brokerNoMode', 'The Broker has no order mode.', broker.name);
        const currencies = new Set<string>();
        for (const mode of broker.modes) {
            const label = `${broker.name} · ${mode.currency}`;
            if (currencies.has(mode.currency)) problems.add('brokers', 'modeDuplicateCurrency', 'Two order modes use the same currency.', label);
            currencies.add(mode.currency);
            const step = wireDecimal(mode.step);
            if (step === null) problems.add('brokers', 'modeStepMissing', 'The order step is empty or not a number.', label);
            else if (decimalSign(step) !== 1) problems.add('brokers', 'modeStepNotPositive', 'The order step must be greater than zero.', label);
            else if (mode.kind === 'whole_quantity' && !isWholeDecimal(step)) problems.add('brokers', 'modeStepNotWhole', 'Whole-unit mode: the step must be a whole number of units.', label);
            for (const [field, value] of [
                ['fixedFee', mode.fixedFee],
                ['ratePercent', mode.ratePercent],
                ['floor', mode.floor],
            ] as const) {
                if (wireDecimal(value) === null) problems.add('brokers', 'feeFieldMissing', 'A fee field is empty or not a number.', label, {field});
            }
            if (mode.cap.trim() !== '' && wireDecimal(mode.cap) === null) problems.add('brokers', 'feeFieldMissing', 'A fee field is empty or not a number.', label, {field: 'cap'});
            // A sale fee of its own, where the Tool shows it.
            const sale = draft.profile.positions ? mode.sale : null;
            if (sale && ([sale.fixedFee, sale.ratePercent, sale.floor].some((value) => wireDecimal(value) === null) || (sale.cap.trim() !== '' && wireDecimal(sale.cap) === null))) {
                problems.add('brokers', 'feeFieldMissing', 'A fee field is empty or not a number.', label, {field: 'sale'});
            }
        }
        for (const funding of broker.funding) {
            if (!funding.enabled) continue;
            if (wireInteger(funding.priority) === null) problems.add('brokers', 'fundingPriorityInvalid', 'Funding priority must be a whole number from 0.', broker.name);
            if (funding.cap.trim() !== '' && wireDecimal(funding.cap) === null) problems.add('brokers', 'fundingCapInvalid', 'The transfer cap is not a number.', broker.name);
            if (draft.sourceCurrency(funding.source) === null) problems.add('brokers', 'fundingSourceMissing', 'A funding route points to a source that no longer exists.', broker.name);
        }
    }

    // Assets
    if (data.assets.length === 0) problems.add('assets', 'noAssets', 'Add at least one Asset.');
    for (const asset of data.assets) {
        if (asset.name.trim() === '') problems.add('assets', 'assetNameMissing', 'The Asset name is empty.', asset.key);
        if (!/^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*$/.test(asset.assetClass) || asset.assetClass.length < 3) problems.add('assets', 'assetClassInvalid', 'The Asset class must be a lowercase code of at least 3 characters.', asset.name);
        if (asset.price) {
            if (wireDecimal(asset.price.amount) === null) problems.add('assets', 'priceInvalid', 'The price is empty or not a number.', asset.name);
            if (wireDecimal(asset.price.quoteBaseQuantity) === null) problems.add('assets', 'quoteBasisInvalid', "'Units per price' is empty or not a number.", asset.name);
            if (!isCurrencyCode(asset.price.currency)) problems.add('assets', 'priceCurrencyMissing', 'The price currency is missing.', asset.name);
        }
        for (const exposure of asset.exposures) {
            if (exposure.categoryId.trim() === '' || exposure.label.trim() === '' || wireFraction(exposure.weightPercent) === null) {
                problems.add('assets', 'exposureIncomplete', 'An exposure row is incomplete.', asset.name);
            } else if (toPlannerId(exposure.categoryId.trim()) === null) {
                problems.add('assets', 'exposureIdTooLong', 'An exposure category identifier is too long.', asset.name);
            }
        }
    }

    // Positions (the Rebalancer's): a planning quantity is a number from zero.
    for (const position of draft.profile.positions ? data.positions : []) {
        if (!positionQuantityValid(position)) problems.add('assets', 'positionQuantityInvalid', 'A position quantity is empty, not a number or below zero.', `${draft.asset(position.assetKey)?.name ?? position.assetKey} · ${position.brokerName}`);
    }

    // Routing: a route is checked for the sides the plan can use.
    const tradedRoutes = Object.values(data.routes).filter((route) => route.enabled || draft.sellsOn(route.assetKey, route.brokerKey));
    if (data.assets.length > 0 && draft.operativeBrokers.length > 0 && tradedRoutes.length === 0) problems.add('routing', 'noEnabledRoute', 'No order route is enabled.');
    for (const route of tradedRoutes) {
        const asset = draft.asset(route.assetKey);
        const broker = draft.broker(route.brokerKey);
        const label = `${asset?.name ?? route.assetKey} · ${broker?.name ?? route.brokerKey}`;
        const mode = draft.modeFor(route.assetKey, route.brokerKey);
        if (!mode && (broker?.modes.length ?? 0) > 0) {
            problems.add('routing', 'routeNoMode', 'This Broker has no order mode in {currency}, the price currency of this Asset: add it, or exclude the Asset on this Broker.', label, {currency: asset?.price?.currency ?? ''});
        }
        if (wireInteger(route.priority) === null) problems.add('routing', 'routePriorityInvalid', 'Route priority must be a whole number from 0.', label);
        if (route.enabled && route.cap.trim() !== '' && wireDecimal(route.cap) === null) problems.add('routing', 'routeCapInvalid', 'The route cap is not a number.', label);
        if (route.enabled && route.minimumIfActive.trim() !== '' && wireDecimal(route.minimumIfActive) === null) problems.add('routing', 'routeMinimumInvalid', 'A route minimum is not a number.', label);
        if (draft.sellsOn(route.assetKey, route.brokerKey)) {
            const sale = draft.sale(route.assetKey, route.brokerKey);
            if ([sale.minimum, sale.maximum].some((value) => value.trim() !== '' && wireDecimal(value) === null)) problems.add('routing', 'saleLimitInvalid', 'A sale limit is not a number.', label);
        }
        if (wireFraction(route.marginPercent) === null) problems.add('routing', 'routeMarginInvalid', 'The execution margin is empty or not a number.', label);
    }

    // Targets (control percentages, Q-C0-2)
    for (const row of draft.targetRows) {
        const value = data.targets[row.key] ?? '';
        const name = targetRowName(draft, row);
        if (value.trim() !== '' && (canonicalInput(value) === null || decimalSign(canonicalInput(value) as string) === -1)) problems.add('targets', 'targetInvalid', 'The target is not a number from 0.', name);
    }
    for (const problem of limitProblems(draft)) problems.add('targets', problem.key, problem.fallback, problem.entity, problem.values);
    const total = draft.targetTotal;
    if (data.assets.length > 0 && (total === null || compareDecimal(total, '100') !== 0)) {
        problems.add('targets', 'targetTotalNotHundred', 'The target total is {total}%, it must be 100% (control).', null, {total: total ?? '?'});
    }

    // FX: only the pairs the scenario needs are sent; the spread only matters when cash is converted.
    for (const pair of draft.requiredPairs) {
        const fx = draft.fx(pair);
        if (fx && fx.rate.trim() !== '' && wireDecimal(fx.rate) === null) problems.add('fx', 'fxRateInvalid', 'The rate is not a number.', pair);
    }
    if (draft.conversionPairs.length > 0 && wireFraction(data.fxSpreadPercent) === null) problems.add('fx', 'fxSpreadInvalid', 'The conversion spread is empty or not a number.');

    // Strategy
    if (data.policy === '') problems.add('strategy', 'policyMissing', 'Choose a strategy.');
    // «Custom» fidelity travels as λ, which the preview gives for the euros typed (step 10b of project 67); both Tools since
    // SLIP-C of project 67.
    if (data.fidelity.kind === 'custom') {
        const lambda = canonicalInput(data.fidelity.lambda);
        if (lambda === null || decimalSign(lambda) !== 1) problems.add('strategy', 'fidelityCustomMissing', '«Custom»: write how much you accept to spend for the reference row, a figure above zero.');
    }
    for (const problem of taxProblems(draft)) problems.add(problem.step, problem.key, problem.fallback, problem.entity);
    return problems.items;
}

/**
 * The local problems the scenario preview (F3a of project 67, step 8) passes over: the request is still well formed, and
 * the backend's preview answers them itself (the total and the limits it counts) or does not need them (a route, a
 * strategy, a funding source).
 */
const PREVIEW_TOLERATED = new Set(['targetTotalNotHundred', 'limitInvalid', 'limitShareAboveHundred', 'limitMinAboveMax', 'limitShareMinimumsAboveHundred', 'noEnabledRoute', 'noLiquidity', 'noLiquidityInvestOnly', 'policyMissing', 'fidelityCustomMissing']);

export interface BuildOptions {
    /** `preview`: the request of the scenario preview, built from a draft still being typed (the tolerated problems pass). */
    operation?: 'plan' | 'preview';
}

/**
 * The name of every category the Assets use, once each. Two Assets may name one category differently (one typed by hand):
 * the first in asset id order wins, the order the backend reads the Assets in, so a result shows the same name whichever
 * way the draft lists them. Code unit order, never `localeCompare`: the ids are ASCII and the backend sorts them so.
 */
function exposureLabels(assets: readonly DraftAsset[]): PlannerRequestExposureLabel[] {
    const labels = new Map<string, PlannerRequestExposureLabel>();
    for (const asset of [...assets].sort((left, right) => (left.key < right.key ? -1 : left.key > right.key ? 1 : 0))) {
        for (const exposure of asset.exposures) {
            const categoryId = toPlannerId(exposure.categoryId.trim()) as string;
            const key = `${exposure.dimension} ${categoryId}`;
            if (!labels.has(key)) labels.set(key, {dimension: exposure.dimension, category_id: categoryId, label: exposure.label.trim().slice(0, 128)});
        }
    }
    return [...labels.values()];
}

/**
 * Builds the exact wire request. Returns local problems instead when any
 * shape is wrong, including a structural rejection by the compiled codec.
 */
export function buildRequest(draft: PlannerDraft, now: Date = new Date(), options: BuildOptions = {}): BuildOutcome {
    const preview = options.operation === 'preview';
    const problems = localProblems(draft).filter((problem) => !preview || !PREVIEW_TOLERATED.has(problem.key));
    if (problems.length > 0) return {ok: false, problems};
    const data = draft.data;
    const late = new ProblemList();
    const ids: RequestIdMap = {routes: new Map(), funding: new Map(), capabilities: new Map(), provenance: new Map()};
    const provenance = new Map<string, PlannerRequestProvenance>();
    let newest = now.toISOString();

    const copied = (stamp: CopyRef, step: PlannerStep, entityKey: string): string => {
        const id = copyProvenanceId(stamp);
        const record = draft.copyRecord(stamp);
        const source = record?.provenance.find((item) => item.provenance_id === stamp.provenanceId);
        const capturedAt = source ? toPlannerTimestamp(source.captured_at) : null;
        const sourceRef = source ? toPlannerId(source.source_ref, 256) : null;
        if (!id || !source || !capturedAt || !sourceRef) {
            late.add(step, 'provenanceUnavailable', 'A copied fact lost its source record: copy it again.', entityKey);
            return 'invalid';
        }
        if (!provenance.has(id)) {
            const label = source.source_label?.trim() ? source.source_label.trim().slice(0, 128) : null;
            provenance.set(id, {kind: 'domain_copy', provenance_id: id, domain: source.domain, source_ref: sourceRef, ...field('source_label', label), captured_at: capturedAt});
            ids.provenance.set(id, {step, entityKey});
            if (capturedAt > newest) newest = capturedAt;
        }
        return id;
    };
    const manual = (entityKey: string, suffix: string, label: string, enteredAt: string, step: PlannerStep): string => {
        const id = manualProvenanceId(entityKey, suffix);
        const entered = toPlannerTimestamp(enteredAt) ?? now.toISOString();
        if (!id) {
            late.add(step, 'identifierTooLong', 'An identifier is too long for the planner.', entityKey);
            return 'invalid';
        }
        if (!provenance.has(id)) {
            provenance.set(id, {kind: 'manual', provenance_id: id, label, entered_at: entered});
            ids.provenance.set(id, {step, entityKey});
        }
        return id;
    };

    // Assets. A copied price keeps its date in the draft, where it drives the staleness
    // warnings (plan §5); the wire carries only the price and where it comes from.
    const assets: PlannerRequestAsset[] = data.assets.map((asset) => {
        const price = asset.price;
        const quote = price
            ? {
                  amount: wireDecimal(price.amount) as string,
                  currency: price.currency,
                  quote_base_quantity: wireDecimal(price.quoteBaseQuantity) as string,
                  provenance_id: priceIsCopied(asset) ? copied(asset.priceStamp as CopyRef, 'assets', asset.key) : manual(asset.key, '/quote', 'manual price', asset.enteredAt, 'assets'),
              }
            : null;
        const exposureProvenance = (provenanceId: string | null): string =>
            exposuresUnchanged(asset) && provenanceId && asset.exposureStamp ? copied({copyId: asset.exposureStamp.copyId, provenanceId}, 'assets', asset.key) : manual(asset.key, '/exposures', 'manual exposures', asset.enteredAt, 'assets');
        const ticker = asset.ticker.trim() === '' ? null : asset.ticker.trim().slice(0, 128);
        // One group per dimension and source; the names of the categories travel once, in `exposure_labels`.
        const groups = new Map<string, PlannerRequestExposure>();
        for (const exposure of asset.exposures) {
            const provenanceId = exposureProvenance(exposure.provenanceId);
            const key = `${exposure.dimension} ${provenanceId}`;
            const group = groups.get(key) ?? {dimension: exposure.dimension, provenance_id: provenanceId, category_ids: [], weights: []};
            group.category_ids.push(toPlannerId(exposure.categoryId.trim()) as string);
            group.weights.push(wireFraction(exposure.weightPercent) as string);
            groups.set(key, group);
        }
        return {
            asset_id: asset.key,
            identity:
                asset.sourceAssetId !== null ? {kind: 'domain_asset', source_asset_id: String(asset.sourceAssetId), name: asset.name.trim().slice(0, 128), ticker, asset_class: asset.assetClass} : {kind: 'manual_asset', name: asset.name.trim().slice(0, 128), ticker, asset_class: asset.assetClass},
            quote,
            ...field('exposures', nonEmpty([...groups.values()])),
        };
    });

    // Brokers, capabilities, fee schedules. A mode whose fees are all zero sends no BUY schedule; a mode a sale uses sends
    // its SALE schedule all the same.
    const soldModes = new Set(draft.saleRoutes.map((route) => capabilityId(route.broker.key, draft.modeFor(route.asset.key, route.broker.key) as DraftMode)));
    const sentSchedules = new Set<string>();
    const brokers: PlannerRequestBroker[] = data.brokers.map((broker: DraftBroker) => {
        const provenanceId = broker.origin === 'copied' && broker.stamp ? copied(broker.stamp, 'brokers', broker.key) : manual(broker.key, '', 'manual broker', broker.enteredAt, 'brokers');
        const modes = broker.fundingOnly ? [] : broker.modes;
        for (const mode of modes) ids.capabilities.set(capabilityId(broker.key, mode), {brokerKey: broker.key, modeKey: mode.key});
        const capabilities = modes.map(
            (mode): PlannerRequestCapability =>
                mode.kind === 'whole_quantity'
                    ? {kind: 'whole_quantity', capability_id: capabilityId(broker.key, mode), quantity_unit: 'asset_unit', quantity_step: wireDecimal(mode.step) as string}
                    : {kind: 'monetary_amount', capability_id: capabilityId(broker.key, mode), order_amount_step: {amount: wireDecimal(mode.step) as string, currency: mode.currency}},
        );
        const sold = modes.filter((mode) => soldModes.has(capabilityId(broker.key, mode)));
        const feeSchedules = [...modes.map((mode) => feeSchedule(broker.key, mode)), ...sold.map((mode) => feeSchedule(broker.key, mode, 'sell'))].filter((schedule): schedule is PlannerRequestFeeSchedule => schedule !== null);
        for (const schedule of feeSchedules) sentSchedules.add(schedule.fee_schedule_id);
        return {
            broker_id: broker.key,
            identity: broker.sourceBrokerId !== null ? {kind: 'domain_broker', source_broker_id: String(broker.sourceBrokerId), name: broker.name.trim().slice(0, 128), active: broker.active} : {kind: 'manual_broker', name: broker.name.trim().slice(0, 128)},
            provenance_id: provenanceId,
            conversion_mode: broker.conversionMode,
            ...field('capabilities', nonEmpty(capabilities)),
            ...field('fee_schedules', nonEmpty(feeSchedules)),
        };
    });

    // Cash and contributions
    const existingCash: PlannerRequestCash[] = data.cash.map((cash) => ({
        cash_id: cash.key,
        broker_id: cash.brokerKey,
        available: {amount: wireDecimal(cash.available) as string, currency: cash.currency},
        selected: {amount: wireDecimal(cash.selected) as string, currency: cash.currency},
        provenance_id: cash.origin === 'copied' && cash.stamp ? copied(cash.stamp, 'liquidity', cash.key) : manual(cash.key, '', 'manual cash', cash.enteredAt, 'liquidity'),
    }));
    const contributions = data.contributions.map((item) => ({
        contribution_id: item.key,
        label: item.label.trim().slice(0, 128),
        amount: {amount: wireDecimal(item.amount) as string, currency: item.currency},
        provenance_id: manual(item.key, '', 'contribution', item.enteredAt, 'liquidity'),
    }));

    // Funding routes: every source is allowed to every operative Broker until the user excludes it (syncFunding).
    // An empty transfer cap is left out: the backend then moves the whole selected amount of the source.
    const fundingRoutes: PlannerRequestFundingRoute[] = [];
    for (const broker of data.brokers) {
        for (const funding of broker.funding) {
            if (!funding.enabled) continue;
            const currency = draft.sourceCurrency(funding.source) as string;
            const cap = funding.cap.trim() === '' ? null : (wireDecimal(funding.cap) as string);
            const priority = wireInteger(funding.priority) as number;
            const wireId = toPlannerId(`funding:${broker.key}/${funding.key}`) as string;
            ids.funding.set(wireId, {brokerKey: broker.key, fundingKey: funding.key});
            fundingRoutes.push({
                funding_route_id: wireId,
                source: funding.source.kind === 'cash' ? {kind: 'existing_cash', cash_id: funding.source.cashKey} : {kind: 'contribution', contribution_id: funding.source.contributionKey},
                broker_id: broker.key,
                currency,
                ...field('priority', priority === 0 ? null : priority),
                ...field('transfer_cap', cap === null ? null : {amount: cap, currency}),
                provenance_id: manual(funding.key, '', 'funding route', funding.enteredAt, 'brokers'),
            });
        }
    }

    // Order routes: a side switched off is simply not sent. Both sides of a card share its priority and margin.
    const orderRoutes: PlannerRequestOrderRoute[] = [];
    const orderRoute = (routeId: string, route: DraftRoute, mode: DraftMode, side: 'buy' | 'sell', minimumText: string, capText: string, scheduleId: string | null): void => {
        const minimum: NonNullable<PlannerRequestOrderRoute['minimum_if_active']> | null =
            minimumText.trim() === '' ? null : mode.kind === 'whole_quantity' ? {kind: 'whole_quantity', quantity: wireDecimal(minimumText) as string, unit: 'asset_unit'} : {kind: 'monetary_amount', amount: {amount: wireDecimal(minimumText) as string, currency: mode.currency}};
        const cap: NonNullable<PlannerRequestOrderRoute['cap']> | null =
            capText.trim() === '' ? null : mode.kind === 'whole_quantity' ? {kind: 'quantity', quantity: wireDecimal(capText) as string, unit: 'asset_unit'} : {kind: 'notional', amount: {amount: wireDecimal(capText) as string, currency: mode.currency}};
        const priority = wireInteger(route.priority) as number;
        ids.routes.set(routeId, {assetKey: route.assetKey, brokerKey: route.brokerKey});
        orderRoutes.push({
            route_id: routeId,
            asset_id: route.assetKey,
            broker_id: route.brokerKey,
            capability_id: capabilityId(route.brokerKey, mode),
            side,
            ...field('priority', priority === 0 ? null : priority),
            ...field('minimum_if_active', minimum),
            ...field('cap', cap),
            ...field('execution_margin_rate', nonZero(wireFraction(route.marginPercent) as string)),
            ...field('fee_schedule_id', scheduleId),
            provenance_id: manual(routeId, '', 'order route', route.enteredAt, 'routing'),
        } as PlannerRequestOrderRoute);
    };
    for (const asset of data.assets) {
        for (const broker of draft.operativeBrokers) {
            const route: DraftRoute | undefined = data.routes[routeKey(asset.key, broker.key)];
            const sells = draft.sellsOn(asset.key, broker.key);
            if (!route || !(route.enabled || sells)) continue;
            const mode = draft.modeFor(asset.key, broker.key) as DraftMode;
            if (route.enabled) {
                const scheduleId = feeScheduleId(broker.key, mode);
                orderRoute(route.wireId, route, mode, 'buy', route.minimumIfActive, route.cap, sentSchedules.has(scheduleId) ? scheduleId : null);
            }
            if (sells) {
                const sale = draft.sale(asset.key, broker.key);
                orderRoute(`${route.wireId}/sell`, route, mode, 'sell', sale.minimum, sale.maximum, feeScheduleId(broker.key, mode, 'sell'));
            }
        }
    }

    const fxRates: Record<string, string> = {};
    for (const pair of draft.requiredPairs) {
        const fx = draft.fx(pair);
        const rate = fx ? wireDecimal(fx.rate) : null;
        if (rate !== null) fxRates[pair] = rate;
    }

    const fxSpread = wireFraction(data.fxSpreadPercent) ?? '0';
    const assetTargets = data.assets.map((asset) => ({
        kind: 'asset' as const,
        asset_id: asset.key,
        weight: wireFraction(data.targets[asset.key]?.trim() ? data.targets[asset.key] : '0') as string,
        ...field('minimum', wireLimit(data.limits[asset.key]?.minimum, data.valuationCurrency)),
        ...field('maximum', wireLimit(data.limits[asset.key]?.maximum, data.valuationCurrency)),
    }));
    // The Rebalancer (F3a of project 67, step 11, and F3b): positions, the Brokers that only hold them, cash entries, the
    // fidelity, the chosen strategy, the tax facts when the plan sells; no funding route (contract §5.4).
    const rebalancer = draft.profile.toolCode === 'portfolio_rebalancer';
    const holdings = rebalancer ? rebalancerHoldings(draft, copied, manual) : [];
    const heldOnly = rebalancer ? positionOnlyBrokers(draft, copied) : [];
    const tax = rebalancer ? rebalancerTax(draft, copied, manual) : null;
    if (late.items.length > 0) return {ok: false, problems: late.items};
    // The key order is the PAC's as before (its tests compare the body as JSON); the Rebalancer's keys take the same places.
    const head = {
        operation: preview ? 'preview' : PLANNER_OPERATION,
        snapshot: {snapshot_id: `draft:${draft.revision}`, draft_revision: draft.revision, captured_at: newest},
        as_of: data.asOf,
        valuation_currency: data.valuationCurrency,
        provenance: [...provenance.values()],
        ...field('fx_rates', Object.keys(fxRates).length > 0 ? fxRates : null),
        ...field('fx_spread_rate', nonZero(fxSpread)),
        assets,
        ...field('exposure_labels', nonEmpty(exposureLabels(data.assets))),
        brokers: [...brokers, ...heldOnly],
        ...field('existing_cash', nonEmpty(existingCash)),
        ...field('contributions', nonEmpty(contributions)),
    };
    const request = (
        rebalancer
            ? {
                  ...head,
                  ...field('holdings', nonEmpty(holdings)),
                  target_weights: [...assetTargets, ...cashTargetEntries(draft)],
                  order_routes: orderRoutes,
                  // A draft with no strategy yet reaches here only for the preview, which answers without one.
                  policy: data.policy || 'invest_only',
                  target_fidelity: wireFidelity(data.fidelity, preview),
                  ...field('tax', tax),
              }
            : // The PAC carries the Rebalancer's fidelity (SLIP-A2a and SLIP-C of project 67), in the same place.
              {...head, ...field('funding_routes', nonEmpty(fundingRoutes)), target_weights: [...assetTargets, ...pacCashEntries(draft)], order_routes: orderRoutes, policy: data.policy, target_fidelity: wireFidelity(data.fidelity, preview)}
    ) as PlannerRequest;

    // The codec of the draft's Tool (F1 of project 67). The result views still read the resolved request as the PAC's shape
    // (the Rebalancer's result views come with F4a).
    const parsed = toolContractMap[draft.profile.toolCode][draft.profile.contractVersion].input.safeParse(request);
    if (!parsed.success) {
        const structural = new ProblemList();
        for (const issue of parsed.error.issues.slice(0, 20)) {
            structural.add(stepOfWirePath(issue.path), 'structureInvalid', 'A field does not match the planner contract: {path}.', null, {path: issue.path.join('.')});
        }
        return {ok: false, problems: structural.items};
    }
    return {
        ok: true,
        built: {
            request,
            resolved: parsed.data as PlannerResolvedRequest,
            ids,
            revision: draft.revision,
            fingerprint: draft.fingerprint,
            counts: {assets: assets.length, operativeBrokers: draft.operativeBrokers.length, buyRoutes: orderRoutes.filter((route) => route.side === 'buy').length, sellRoutes: draft.saleRoutes.length, fxPairs: Object.keys(fxRates).length},
        },
    };
}

/** The first segment of a wire path names the step that owns it. */
/**
 * The PAC's cash rows: the Rebalancer's entries, without those that say nothing (no weight and no limit). A PAC cash may
 * have a weight since PN-CASSA of release 1.5; with limits alone it travels with weight zero, as before.
 */
function pacCashEntries(draft: PlannerDraft) {
    return cashTargetEntries(draft).filter((entry) => decimalSign(entry.weight) === 1 || entry.minimum !== undefined || entry.maximum !== undefined);
}

export function stepOfWirePath(path: readonly (string | number)[]): PlannerStep {
    switch (path[0]) {
        case 'assets':
        case 'exposure_labels':
            return 'assets';
        case 'brokers':
        case 'funding_routes':
            return 'brokers';
        case 'holdings':
            return 'assets';
        case 'existing_cash':
        case 'contributions':
            return 'liquidity';
        case 'order_routes':
            return 'routing';
        case 'target_weights':
            return 'targets';
        case 'fx_rates':
        case 'fx_spread_rate':
            return 'fx';
        case 'policy':
        case 'target_fidelity':
            return 'strategy';
        case 'tax':
            return path[1] === 'cost_bases' ? 'assets' : 'tax';
        default:
            return 'scenario';
    }
}
