/** Columns of the duplicate resolver: the rows of one group, with the choice of which to keep. */
import type {ColumnDef} from '$lib/components/table/types';
import {outlierIndexSet} from '$lib/features/transactions/import/importDuplicateResolver';
import type {DuplicateGroup, MergedTx} from '$lib/features/transactions/import/importTypes';
import {getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {decimalDigitCounts} from '$lib/utils/core/parseDecimalInput';
import {formatCompactCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';
import {overflowScrollTextClass} from '$lib/utils/overflowScroll';

/** What the columns call back into the wizard. */
export interface ResolverColumnsContext {
    applyDuplicateResolverChoice: (group: DuplicateGroup, rowIndex: number, selected: boolean) => void;
    defaultKeeperIndices: (group: DuplicateGroup) => Set<number>;
    getSourceFileName: (fileId: string) => string;
    resolverGroupMembers: (group: DuplicateGroup) => MergedTx[];
    resolverSelectionFor: (group: DuplicateGroup, rowIndex: number) => boolean;
}

export function buildResolverMemberColumns(t: (key: string) => string, ctx: ResolverColumnsContext, group: DuplicateGroup): ColumnDef<MergedTx>[] {
    const {applyDuplicateResolverChoice, defaultKeeperIndices, getSourceFileName, resolverGroupMembers, resolverSelectionFor} = ctx;
    const cmpMembers = resolverGroupMembers(group);
    const descOutliers = outlierIndexSet(cmpMembers, (mt) =>
        String(mt.tx.description ?? '')
            .trim()
            .toLowerCase()
            .replace(/\s+/g, ''),
    );
    const cashOutliers = outlierIndexSet(cmpMembers, (mt) => {
        const cash = mt.tx.cash;
        if (cash && typeof cash === 'object' && !Array.isArray(cash)) {
            const c = cash as {code: string; amount: string};
            // The canonical text, not two decimals: the table shows the amount compact, and members that differ past the second decimal differ.
            return `${decimalDigitCounts(String(c.amount).trim())?.stripped ?? String(c.amount)}|${c.code}`;
        }
        return '';
    });
    const diffCls = ' rounded bg-lf-warning-soft/70 px-1';
    return [
        {
            id: 'keep',
            header: () => t('importWizard.resolver.keepColumn'),
            displayName: () => t('importWizard.resolver.keepColumn'),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 84,
            minWidth: 64,
            align: 'center' as const,
            pinned: 'left' as const,
            cell: (mt) => ({
                type: 'editable-checkbox',
                value: resolverSelectionFor(group, mt.index),
                onchange: (v: boolean) => applyDuplicateResolverChoice(group, mt.index, v),
                testId: `import-wizard-resolver-keep-${mt.index}`,
            }),
        },
        {
            id: 'role',
            header: '',
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 104,
            minWidth: 80,
            cell: (mt) => {
                if (defaultKeeperIndices(group).has(mt.index)) {
                    return {type: 'html', html: `<span class="inline-block rounded-full bg-lf-success-soft px-1.5 py-0.5 text-[10px] font-medium text-lf-success">${t('importWizard.resolver.defaultKeeper')}</span>`};
                }
                return {type: 'html', html: `<span class="inline-block rounded-full bg-lf-warning-soft px-1.5 py-0.5 text-[10px] font-medium text-lf-warning">${t('importWizard.resolver.duplicateBadge')}</span>`};
            },
        },
        {
            id: 'date',
            header: () => t('common.date'),
            type: 'date',
            sortable: true,
            filterable: false,
            width: 116,
            minWidth: 96,
            getValue: (mt) => String(mt.tx.date ?? ''),
            cell: (mt) => ({type: 'date', value: mt.tx.date ?? '', format: 'date'}),
        },
        {
            id: 'type',
            header: () => t('common.type'),
            type: 'text',
            sortable: true,
            filterable: false,
            width: 140,
            minWidth: 100,
            getValue: (mt) => String(mt.tx.type ?? ''),
            cell: (mt) => {
                const type = String(mt.tx.type ?? '');
                const slug = type.toLowerCase().replace(/_/g, '-');
                const label = t(`transactions.types.${type}`) || type;
                const isPair = getTypeRule(type).requiresPair;
                const arrow = isPair ? '<span class="shrink-0 mr-0.5">↔</span>' : '';
                return {
                    type: 'html',
                    html: `<span class="inline-flex items-center gap-1.5 text-xs leading-snug"><img src="/icons/transactions/${slug}.png" alt="" style="width:1.5rem;height:1.5rem" class="object-contain shrink-0" data-hide-on-error="display"/>${arrow}<span>${escapeHtml(label)}</span></span>`,
                };
            },
        },
        {
            id: 'cash',
            header: () => t('common.cash'),
            type: 'text',
            sortable: true,
            filterable: false,
            width: 150,
            minWidth: 120,
            align: 'right' as const,
            getValue: (mt) => {
                const cash = mt.tx.cash;
                return cash && typeof cash === 'object' && !Array.isArray(cash) ? Number((cash as {amount: string}).amount) : 0;
            },
            cell: (mt) => {
                const cash = mt.tx.cash;
                const hl = cashOutliers.has(mt.index) ? diffCls : '';
                if (cash && typeof cash === 'object' && !Array.isArray(cash)) {
                    const c = cash as {code: string; amount: string};
                    return {type: 'html', html: `<span class="inline-block${hl}">${formatCompactCurrencyAmountHtml(String(c.amount), c.code, {showSign: true})}</span>`};
                }
                return {type: 'html', html: `<span class="text-lf-muted${hl}">—</span>`};
            },
        },
        {
            id: 'sourceFileId',
            header: () => t('importWizard.sourceFile'),
            displayName: () => t('importWizard.sourceFile'),
            type: 'text',
            sortable: true,
            filterable: false,
            width: 170,
            minWidth: 130,
            getValue: (mt) => getSourceFileName(mt.sourceFileId),
            cell: (mt) => ({type: 'html', html: `<span class="${overflowScrollTextClass} text-xs text-lf-secondary" title="${escapeHtml(getSourceFileName(mt.sourceFileId))}">${escapeHtml(getSourceFileName(mt.sourceFileId))}</span>`}),
        },
        {
            id: 'description',
            header: () => t('common.description'),
            type: 'text',
            sortable: false,
            filterable: false,
            minWidth: 200,
            getValue: (mt) => String(mt.tx.description ?? ''),
            cell: (mt) => {
                const raw = String(mt.tx.description ?? '').trim();
                const hl = descOutliers.has(mt.index) ? diffCls : '';
                return {type: 'html', html: `<span class="${overflowScrollTextClass} text-xs text-lf-primary${hl}" title="${escapeHtml(raw)}">${escapeHtml(raw || '—')}</span>`};
            },
        },
    ];
}
