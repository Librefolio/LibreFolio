/**
 * The Rebalancer's part of the request (F3a of project 67, step 11; contract 2.0.0 §5.2, §5.4).
 *
 * `buildRequest` writes one request for both Tools; under the Rebalancer's profile it takes from here what only the
 * Rebalancer sends:
 *   - `holdings`: the user's positions (custody, share, planning quantity); a copied position whose planning quantity the
 *     user changed travels with a manual provenance, one still equal to its copy with the copy's;
 *   - the Brokers that only hold positions (not among the scenario's Brokers): their identity and no order mode, so they
 *     can hold and cannot buy (Q-F3a-5b, the consultant's (a); `capabilities` and `fee_schedules` default to empty);
 *   - the cash entries of the targets (`kind: cash`: weight, minimum, maximum);
 *   - the target fidelity (a level, `custom` with the λ the draft keeps, `target_first`);
 *   - the `tax` section (F3b), only when the plan sells (`draft.saleRoutes`): a missing tax fact is left out, for the
 *     backend to name. The page stops only what it sees while the user types (`taxProblems`).
 * No funding route (the normalizer generates deposits and transfers). No calculation: every value is a typed text sent as
 * exact decimal.
 */
import {canonicalInput, compareDecimal, decimalSign, percentToFraction} from '$lib/utils/core/exactDecimal';
import {OTHER_CASH_KEY, costBasisIsManual, positionCostBasis, positionIsCopied, type CopyRef, type DraftFidelity, type DraftPosition, type PlannerDraft} from './draft.svelte';
import {wireLimit} from './limits';
import type {PlannerStep} from './types';
import {DEFAULT_CONVERSION_MODE} from '$lib/features/brokers/profile/brokerOperatingProfile';

type Copied = (stamp: CopyRef, step: PlannerStep, entityKey: string) => string;
type Manual = (entityKey: string, suffix: string, label: string, enteredAt: string, step: PlannerStep) => string;

/** A planning quantity the request can carry: a number from zero. */
export function positionQuantityValid(position: DraftPosition): boolean {
    const value = canonicalInput(position.quantity);
    return value !== null && decimalSign(value) !== -1;
}

/** The positions the request carries: those of an Asset still in the scenario (the Review counts the same). */
export function requestPositions(draft: PlannerDraft): DraftPosition[] {
    return draft.data.positions.filter((position) => draft.asset(position.assetKey) !== undefined);
}

/** The positions as the request's holdings. */
export function rebalancerHoldings(draft: PlannerDraft, copied: Copied, manual: Manual) {
    return requestPositions(draft).map((position) => ({
        holding_id: position.key,
        asset_id: position.assetKey,
        broker_id: position.brokerKey,
        custody_quantity: canonicalInput(position.custody) as string,
        economic_share: canonicalInput(position.ownershipShare) as string,
        planning_quantity: canonicalInput(position.quantity) as string,
        quantity_unit: 'asset_unit' as const,
        provenance_id: positionIsCopied(position) ? copied(position.stamp, 'assets', position.key) : manual(position.key, '/quantity', 'manual position quantity', position.enteredAt, 'assets'),
    }));
}

/** The Brokers that hold a position and are not among the scenario's Brokers: identity only, no order mode. */
export function positionOnlyBrokers(draft: PlannerDraft, copied: Copied) {
    const seen = new Set(draft.data.brokers.map((broker) => broker.key));
    const brokers = [];
    for (const position of draft.data.positions) {
        if (seen.has(position.brokerKey) || draft.asset(position.assetKey) === undefined) continue;
        seen.add(position.brokerKey);
        brokers.push({
            broker_id: position.brokerKey,
            identity: {kind: 'domain_broker' as const, source_broker_id: String(position.sourceBrokerId), name: position.brokerName.trim().slice(0, 128), active: true},
            provenance_id: copied(position.stamp, 'brokers', position.brokerKey),
            conversion_mode: DEFAULT_CONVERSION_MODE,
        });
    }
    return brokers;
}

/** A rate as typed, between 0 and 100 %. */
function rateInRange(percent: string): boolean {
    const value = canonicalInput(percent);
    return value !== null && decimalSign(value) !== -1 && compareDecimal(value, '100') !== 1;
}

/** An amount as typed, not below zero; empty = not said. */
function amountNotNegative(amount: string): boolean {
    if (amount.trim() === '') return true;
    const value = canonicalInput(amount);
    return value !== null && decimalSign(value) !== -1;
}

export interface TaxProblem {
    step: PlannerStep;
    key: string;
    fallback: string;
    entity: string | null;
}

/** What the page sees wrong in the tax facts while the plan sells; the rest is the backend's to answer. */
export function taxProblems(draft: PlannerDraft): TaxProblem[] {
    if (draft.saleRoutes.length === 0) return [];
    const found: TaxProblem[] = [];
    const add = (step: PlannerStep, key: string, fallback: string, entity: string | null) => found.push({step, key, fallback, entity});
    const custom = draft.data.tax.preset === 'custom';
    for (const basket of custom ? draft.data.tax.baskets : []) {
        if (basket.name.trim() === '' || basket.ratePercent.trim() === '') add('tax', 'basketIncomplete', 'Each basket needs a name and a rate.', basket.name.trim() || null);
        else if (!rateInRange(basket.ratePercent)) add('tax', 'taxRateOutOfRange', 'A tax rate must be between 0 and 100%.', basket.name);
    }
    for (const asset of draft.taxAssets) {
        const facts = draft.assetTax(asset.key);
        if (!rateInRange(facts.ratePercent)) add('tax', 'taxRateOutOfRange', 'A tax rate must be between 0 and 100%.', asset.name);
        if (!rateInRange(facts.withholdingPercent)) add('tax', 'withholdingOutOfRange', 'A foreign withholding rate must be between 0 and 100%.', asset.name);
    }
    for (const scope of custom ? draft.lossScopes : []) {
        for (const basket of draft.data.tax.baskets) {
            if (!amountNotNegative(draft.carriedLoss(scope, basket.key))) add('tax', 'carriedLossNegative', 'A loss you already have is an amount from 0.', basket.name);
        }
    }
    // Once the plan sells, the server reads every average cost that travels, not only the sold positions'.
    for (const position of requestPositions(draft)) {
        if (!amountNotNegative(positionCostBasis(position, draft.data.valuationCurrency))) add('assets', 'costBasisNegative', 'The average cost is an amount from 0.', `${draft.asset(position.assetKey)!.name} · ${draft.broker(position.brokerKey)?.name ?? position.brokerName}`);
    }
    return found;
}

/** The average cost of every position the request carries, where one is known in the plan's currency. */
function costBases(draft: PlannerDraft, copied: Copied, manual: Manual) {
    const currency = draft.data.valuationCurrency;
    return requestPositions(draft).flatMap((position) => {
        const amount = canonicalInput(positionCostBasis(position, currency));
        if (amount === null) return [];
        const stamp = costBasisIsManual(position, currency) ? null : position.costBasisStamp;
        return [{holding_id: position.key, average_unit_cost: {amount, currency}, provenance_id: stamp ? copied(stamp, 'assets', position.key) : manual(position.key, '/cost', 'average cost', position.enteredAt, 'assets')}];
    });
}

/**
 * The `tax` section (contract §5.4). The average costs travel with both strategies: the preview counts each position's
 * unrealized gain on them (PN-PL of release 1.5). The other facts travel only when the plan sells; null with neither.
 */
export function rebalancerTax(draft: PlannerDraft, copied: Copied, manual: Manual) {
    const costs = costBases(draft, copied, manual);
    if (draft.saleRoutes.length === 0) return costs.length > 0 ? {cost_bases: costs} : null;
    const data = draft.data;
    const currency = data.valuationCurrency;
    const custom = data.tax.preset === 'custom';
    const fraction = (percent: string) => percentToFraction(canonicalInput(percent) as string) as string;
    const baskets = (custom ? data.tax.baskets : []).map((basket) => ({basket_id: basket.key, name: basket.name.trim().slice(0, 128), reference_rate: fraction(basket.ratePercent)}));
    const assets = draft.taxAssets.map((asset) => {
        const facts = draft.assetTax(asset.key);
        const withholding = fraction(facts.withholdingPercent);
        return {
            asset_id: asset.key,
            gain_basket_id: custom ? facts.gainBasket : null,
            loss_basket_id: custom ? facts.lossBasket : null,
            tax_rate: fraction(facts.ratePercent),
            ...(decimalSign(withholding) === 0 ? {} : {foreign_withholding_rate: withholding}),
            provenance_id: manual(asset.key, '/tax', 'tax facts', asset.enteredAt, 'tax'),
        };
    });
    const brokers = draft.taxBrokers.map((broker) => ({
        broker_id: broker.key,
        tax_regime: broker.taxRegime ?? ('declarative' as const),
        provenance_id: manual(broker.key, '/tax', 'tax regime', broker.enteredAt, 'tax'),
    }));
    const carried = (custom ? draft.lossScopes : []).flatMap((scope) =>
        data.tax.baskets.flatMap((basket) => {
            const amount = canonicalInput(draft.carriedLoss(scope, basket.key));
            if (amount === null || decimalSign(amount) === 0) return [];
            return [
                {
                    scope: scope === 'declared' ? {kind: 'declared' as const} : {kind: 'broker' as const, broker_id: scope},
                    basket_id: basket.key,
                    amount: {amount, currency},
                    provenance_id: manual(`${basket.key}:${scope}`, '/carried', 'carried loss', data.asOf, 'tax'),
                },
            ];
        }),
    );
    return {
        ...(baskets.length > 0 ? {baskets} : {}),
        assets,
        brokers,
        ...(carried.length > 0 ? {carried_losses: carried} : {}),
        ...(costs.length > 0 ? {cost_bases: costs} : {}),
    };
}

/**
 * The cash entries of the targets, «All the cash» last (release 1.5): a weight (an empty field is 0) and, each optional, a
 * minimum and a maximum.
 */
export function cashTargetEntries(draft: PlannerDraft) {
    const data = draft.data;
    const terms = (key: string) => {
        const weight = data.targets[key]?.trim() ? data.targets[key] : '0';
        const minimum = wireLimit(data.limits[key]?.minimum, data.valuationCurrency);
        const maximum = wireLimit(data.limits[key]?.maximum, data.valuationCurrency);
        return {
            weight: percentToFraction(canonicalInput(weight) as string) as string,
            ...(minimum ? {minimum} : {}),
            ...(maximum ? {maximum} : {}),
        };
    };
    return [...data.cashEntries.map((entry) => ({kind: 'cash' as const, broker_id: entry.brokerKey, currency: entry.currency, ...terms(entry.key)})), ...(data.otherCash ? [{kind: 'other_cash' as const, ...terms(OTHER_CASH_KEY)}] : [])];
}

/**
 * The target fidelity on the wire. The preview always sends «Balanced»: no number it answers depends on the fidelity, and
 * the page keys it without the fidelity (R1-F (b) of project 67), so a λ it would refuse can never leave it unanswered.
 * The plan sends the draft's.
 */
export function wireFidelity(fidelity: DraftFidelity, preview = false) {
    if (preview) return {kind: 'level' as const, level: 'balanced' as const};
    if (fidelity.kind === 'custom') return {kind: 'custom' as const, lambda: canonicalInput(fidelity.lambda) as string};
    return fidelity.kind === 'level' ? {kind: 'level' as const, level: fidelity.level} : {kind: 'target_first' as const};
}
