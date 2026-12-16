/**
 * The translated name of a transaction type, for a label.
 *
 * Kept apart from `transactionTypeStore.ts`, which several tests replace with a mock.
 */
import {translateOr, type Translate} from '$lib/utils/core/translateOr';

/** The name of `type`; the code itself when no name exists; `''` while the type is not known yet. */
export function transactionTypeName(translate: Translate, type: string): string {
    return type ? translateOr(translate, `transactions.types.${type}`, type) : '';
}
