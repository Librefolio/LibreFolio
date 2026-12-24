/**
 * «All the cash» (release 1.5, PN-CASSA-G): the one target entry for the cash that has no target of its own, wherever it
 * is. These are the two things the page must know about it: how it is called, and which cash entries are inside it.
 */
import {get} from 'svelte/store';
import {t} from '$lib/i18n';
import {canonicalInput, decimalSign} from '$lib/utils/core/exactDecimal';
import type {PlannerDraft, TargetRow} from './draft.svelte';

/** Whether this target, as typed, is above 0: an empty field is 0. */
function targeted(value: string | undefined): boolean {
    const canonical = canonicalInput(value ?? '');
    return canonical !== null && decimalSign(canonical) === 1;
}

/** Another cash has a target of its own: «All the cash» is then what is left of it, and is named so. */
export function hasOwnCashTarget(draft: PlannerDraft): boolean {
    return draft.data.cashEntries.some((entry) => targeted(draft.data.targets[entry.key]));
}

/** A cash entry at 0 % is inside «All the cash», its limits included; one with a weight is outside. */
export function isInsideOtherCash(draft: PlannerDraft, row: TargetRow): boolean {
    return draft.data.otherCash && row.kind === 'cash' && !targeted(draft.data.targets[row.key]);
}

/** The entry's name, for a text built outside a component (a problem's line); a component uses `$t` with the same keys. */
export function otherCashName(rest: boolean): string {
    return rest ? get(t)('tools.portfolioRebalancer.planner.targets.otherCashRest') : get(t)('tools.portfolioRebalancer.planner.targets.otherCash');
}
