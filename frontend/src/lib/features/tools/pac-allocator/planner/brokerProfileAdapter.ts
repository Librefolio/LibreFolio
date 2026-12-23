/**
 * The planner's order modes ↔ the broker's operating profile (P3 of project 67).
 *
 * The only place where the planner knows the shape of the shared panel (`features/brokers/profile`): a planner mode is a
 * currency, an order kind, a step, the purchase fee and, when it differs, the sale fee, in the draft's own text fields
 * (`DraftMode`); the Rebalancer alone shows and sends the sale fee (F3b of project 67). Pure: no calculation, only fields
 * moved across. The panel writes an empty fee field for zero, the planner `'0'` (`DEFAULT_FEE`); the cap stays empty for «none»
 * on both sides.
 */
import {DEFAULT_CONVERSION_MODE, toDraft, type ConversionMode, type FeeDraft, type OperatingProfileDocument, type ProfileDraft, type RuleDraft, type TaxRegime} from '$lib/features/brokers/profile/brokerOperatingProfile';
import {DEFAULT_FEE} from './defaults';
import type {DraftFee, DraftMode} from './draft.svelte';

function orZero(text: string, zero: string): string {
    return text.trim() === '' ? zero : text;
}

/** One side's fee of a panel rule, with the planner's zero for an empty field. */
function feeFromRule(fee: FeeDraft): DraftFee {
    return {
        fixedFee: orZero(fee.fixed, DEFAULT_FEE.fixed),
        ratePercent: orZero(fee.ratePercent, DEFAULT_FEE.ratePercent),
        floor: orZero(fee.minimum, DEFAULT_FEE.floor),
        cap: fee.maximum,
    };
}

/** A panel rule as a planner mode; its sale fee only when it is not «same as the purchase». */
function modeFromRule(rule: RuleDraft, key: string): DraftMode {
    return {
        key,
        currency: rule.currency,
        kind: rule.orderKind,
        step: rule.step,
        ...feeFromRule(rule.buy),
        ...(rule.sellSameAsBuy ? {} : {sale: feeFromRule(rule.sell)}),
    };
}

function ruleFee(fee: DraftFee): FeeDraft {
    return {minimum: fee.floor, ratePercent: fee.ratePercent, maximum: fee.cap, fixed: fee.fixedFee};
}

/**
 * The modes of a stored profile, one per rule, keys from `nextKey`; `null` when the profile has no order mode (D11: the
 * planner then gives its default modes, as without a profile).
 */
export function modesFromProfile(profile: OperatingProfileDocument | null, nextKey: () => string): DraftMode[] | null {
    const rules = toDraft(profile).rules;
    return rules.length === 0 ? null : rules.map((rule) => modeFromRule(rule, nextKey()));
}

/**
 * The panel's draft of a Broker's modes: one rule per mode, keyed by the mode's own key so the way back keeps it (the
 * request's capability ids and the issues' routing read it). A mode with no sale fee of its own is «same as the
 * purchase», its sale fields empty; `taxRegime` is `null` when not chosen.
 */
export function profileDraftOf(modes: readonly DraftMode[], conversionMode: ConversionMode, taxRegime: TaxRegime | null = null): ProfileDraft {
    return {
        rules: modes.map(
            (mode): RuleDraft => ({
                key: mode.key,
                currency: mode.currency,
                orderKind: mode.kind,
                step: mode.step,
                buy: ruleFee(mode),
                sell: mode.sale ? ruleFee(mode.sale) : {minimum: '', ratePercent: '', maximum: '', fixed: ''},
                sellSameAsBuy: !mode.sale,
            }),
        ),
        conversionMode,
        taxRegime,
    };
}

/**
 * The key of the mode a rule becomes: a rule that came from a mode keeps that mode's key; a rule added in the panel takes
 * a new one from `nextKey` once, and keeps it at every later edit.
 */
export function modeKeys(knownKeys: Iterable<string>, nextKey: () => string): (ruleKey: string) => string {
    const known = new Set(knownKeys);
    const added = new Map<string, string>();
    return (ruleKey) => {
        if (known.has(ruleKey)) return ruleKey;
        let key = added.get(ruleKey);
        if (key === undefined) {
            key = nextKey();
            added.set(ruleKey, key);
        }
        return key;
    };
}

/** The modes of a panel draft; the conversion mode the panel leaves unchosen is the planner's default, `manual`. */
export function modesOf(draft: ProfileDraft, keyFor: (ruleKey: string) => string): {modes: DraftMode[]; conversionMode: ConversionMode} {
    return {
        modes: draft.rules.map((rule) => modeFromRule(rule, keyFor(rule.key))),
        conversionMode: draft.conversionMode ?? DEFAULT_CONVERSION_MODE,
    };
}
