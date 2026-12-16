/**
 * A transaction's type as a table cell draws it: the type's icon, «↔» for a type that needs a pair, its translated name.
 * The bulk editor, the import review and the duplicate resolver share it (H2-3).
 */
import {getTransactionTypeIconUrl, getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import type {Translate} from '$lib/utils/core/translateOr';

export interface TypeCellOptions {
    /** The side of the type's icon. */
    iconSize: '1.5rem' | '1.75rem';
    /** The name may break onto a second line (the bulk editor's narrow column). */
    wrap?: boolean;
    /** Trusted HTML before the icon and after the name: the import review's charge marks. */
    before?: string;
    after?: string;
}

export function transactionTypeCellHtml(type: string, translate: Translate, {iconSize, wrap = false, before = '', after = ''}: TypeCellOptions): string {
    const style = wrap ? ' style="white-space:normal"' : '';
    const arrow = getTypeRule(type).requiresPair ? '<span class="shrink-0 mr-0.5">↔</span>' : '';
    const icon = `<img src="${getTransactionTypeIconUrl(type)}" alt="" style="width:${iconSize};height:${iconSize}" class="object-contain shrink-0" data-hide-on-error="display"/>`;
    return `<span class="inline-flex items-center gap-1.5 text-xs leading-snug"${style}>${before}${icon}${arrow}<span>${escapeHtml(transactionTypeName(translate, type))}</span>${after}</span>`;
}
