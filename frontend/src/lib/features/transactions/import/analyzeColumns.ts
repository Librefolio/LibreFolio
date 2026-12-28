/** Columns and row actions of the step 3 table: one row per analysed file or report set. */
import type {ColumnDef, RowAction} from '$lib/components/table/types';
import BrokerBadge from '$lib/components/ui/display/BrokerBadge.svelte';
import {getBrokerInfo} from '$lib/stores/reference/brokerStore';
import type {BrimPlugin} from '$lib/types';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {Eye, FileText, RefreshCw} from 'lucide-svelte';
import {noticeCountsCell, noticeSortValue} from './importNotices';
import type {ParsedFileResult} from './wizardTypes';

/** The component's translator, read at every call so a language change is picked up. */
type Translate = (key: string) => string;

export interface AnalyzeRowActionsDeps {
    t: Translate;
    openParseDetail: (row: ParsedFileResult) => void;
    reparseSingleFile: (row: ParsedFileResult) => void;
    openPreview: (fileId: string) => void;
}

export function buildAnalyzeColumns({t, heldImportPlugins}: {t: Translate; heldImportPlugins: () => BrimPlugin[]}): ColumnDef<ParsedFileResult>[] {
    return [
        {
            id: 'fileName',
            header: () => t('common.name'),
            cell: (row) => {
                if (!row.set) return {type: 'icon-text', icon: FileText, text: row.fileName} as const;
                // A set is one row: its label, and the files it was combined from underneath.
                const members = row.set.memberNames.map((member) => escapeHtml(member)).join(' + ');
                return {type: 'html', html: `<div class="min-w-0" data-testid="parse-row-set"><div class="truncate font-medium">${escapeHtml(row.fileName)}</div><div class="truncate text-xs text-lf-muted">${members}</div></div>`} as const;
            },
            type: 'text',
            sortable: true,
            width: 250,
            minWidth: 200,
            getValue: (row) => row.fileName,
        },
        {
            id: 'brokerName',
            header: () => t('common.broker'),
            cell: (row) =>
                ({
                    type: 'custom',
                    component: BrokerBadge,
                    props: {
                        broker: getBrokerInfo(row.brokerId) ?? {id: row.brokerId, name: row.brokerName},
                        size: 20,
                        showName: true,
                        tooltip: row.brokerName,
                    },
                }) as const,
            type: 'text',
            sortable: true,
            width: 130,
            minWidth: 130,
            getValue: (row) => row.brokerName,
        },
        {
            id: 'pluginName',
            header: () => t('importWizard.pluginLabel'),
            cell: (row) => {
                const plugin = heldImportPlugins().find((p) => p.code === row.pluginUsed);
                const iconUrl = (plugin as {icon_url?: string | null} | undefined)?.icon_url;
                const name = row.pluginName || row.pluginUsed;
                const initialClass = 'w-5 h-5 rounded-full bg-lf-neutral items-center justify-center text-xs font-bold text-lf-secondary shrink-0';
                const initial = escapeHtml(name.charAt(0).toUpperCase());
                // An icon that cannot load gives way to the initial's circle, hidden after it.
                const icon = iconUrl ? `<img src="${escapeHtml(iconUrl)}" class="w-5 h-5 rounded-full object-cover shrink-0" alt="" data-hide-on-error="next-sibling"><span class="${initialClass}" style="display:none">${initial}</span>` : `<span class="flex ${initialClass}">${initial}</span>`;
                return {type: 'html', html: `<div class="flex items-center gap-1.5 min-w-0">${icon}<span class="truncate text-xs">${escapeHtml(name)}</span></div>`} as const;
            },
            type: 'text',
            sortable: true,
            width: 130,
            minWidth: 130,
            getValue: (row) => row.pluginName,
        },
        {
            id: 'status',
            header: () => t('common.status'),
            cell: (row) => {
                if (row.status === 'parsing') {
                    return {type: 'badge', text: t('importWizard.fileParsing'), variant: 'info'} as const;
                }
                // Failed rows carry the reason in a tooltip: a bare "Error" badge tells
                // the user nothing about what went wrong.
                if (row.status === 'error') {
                    return {
                        type: 'html',
                        html: `<span class="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-lf-danger-soft text-lf-danger">${escapeHtml(t('common.error'))}</span>`,
                        tooltip: {text: row.errorMessage ?? t('common.error'), position: 'top', maxWidth: '28rem'},
                    } as const;
                }
                const variantMap: Record<string, 'default' | 'success' | 'warning' | 'error'> = {
                    pending: 'default',
                    done: 'success',
                    error: 'error',
                };
                const labelMap: Record<string, string> = {
                    pending: t('importWizard.filePending'),
                    parsing: t('importWizard.fileParsing'),
                    done: t('importWizard.fileDone'),
                    error: t('common.error'),
                };
                return {type: 'badge', text: labelMap[row.status] ?? row.status, variant: variantMap[row.status] ?? 'default'} as const;
            },
            type: 'enum',
            enumOptions: [
                {value: 'pending', label: t('importWizard.filePending')},
                {value: 'parsing', label: t('importWizard.fileParsing')},
                {value: 'done', label: t('importWizard.fileDone')},
                {value: 'error', label: t('common.error')},
            ],
            getValue: (row) => row.status,
            sortable: false,
            width: 100,
            minWidth: 100,
        },
        {
            id: 'txCount',
            header: () => '📊',
            headerTooltip: () => t('importWizard.colTip.txCount'),
            cell: (row) => (row.response?.transactions?.length != null ? row.response.transactions.length : '—'),
            type: 'number',
            width: 40,
            minWidth: 32,
        },
        {
            id: 'assetCount',
            header: () => '🏦',
            headerTooltip: () => t('importWizard.colTip.assetCount'),
            cell: (row) => {
                if (!row.response?.asset_mappings?.length) return '—';
                return row.response.asset_mappings.length;
            },
            type: 'number',
            width: 40,
            minWidth: 32,
        },
        {
            id: 'unresolvedCount',
            header: () => '✗',
            headerTooltip: () => t('importWizard.colTip.unresolvedCount'),
            cell: (row) => {
                if (!row.response?.asset_mappings?.length) return '—';
                const unresolved = row.response.asset_mappings.filter((m) => m.selected_asset_id == null).length;
                if (unresolved === 0) return 0;
                return {type: 'html', html: `<span class="text-lf-danger font-medium">${unresolved}</span>`} as const;
            },
            type: 'number',
            width: 40,
            minWidth: 32,
        },
        {
            id: 'issueCount',
            header: () => '🔴',
            headerTooltip: () => t('importWizard.colTip.issueCount'),
            cell: (row) => {
                const count = (row.response?.validation_issues as unknown[] | undefined)?.length ?? 0;
                if (row.status !== 'done') return '—';
                if (count === 0) return 0;
                return {type: 'html', html: `<span class="text-lf-warning font-medium">${count}</span>`} as const;
            },
            type: 'number',
            width: 40,
            minWidth: 32,
        },
        {
            id: 'todoCount',
            header: () => '🔧',
            headerTooltip: () => t('importWizard.colTip.todoCount'),
            cell: (row) => {
                if (row.status !== 'done') return '—';
                const todos = (row.response?.field_todos as {severity: string}[] | undefined) ?? [];
                if (todos.length === 0) return 0;
                const hasBlocker = todos.some((todo) => todo.severity === 'blocker');
                const color = hasBlocker ? 'text-lf-danger' : 'text-lf-warning';
                return {type: 'html', html: `<span class="${color} font-medium">${todos.length}</span>`} as const;
            },
            type: 'number',
            width: 40,
            minWidth: 32,
        },
        {
            // B-51: the warnings (amber) and the notes (blue) apart; a note is not a warning. A new id, not
            // `warningCount`: the table keeps each column's width by id, and a width saved at 40 px would crush two counts.
            id: 'noticeCount',
            header: () => '⚠️ ℹ️',
            headerTooltip: () => t('importWizard.colTip.noticeCount'),
            cell: (row) => noticeCountsCell(row.response?.warnings),
            getValue: (row) => noticeSortValue(row.response?.warnings),
            type: 'number',
            width: 72,
            minWidth: 64,
        },
    ];
}

export function buildAnalyzeRowActions({t, openParseDetail, reparseSingleFile, openPreview}: AnalyzeRowActionsDeps): RowAction<ParsedFileResult>[] {
    return [
        {
            id: 'viewDetail',
            label: () => t('importWizard.viewDetail'),
            icon: Eye,
            // A read that failed has no detail (its message and «Read again» stay); one still running says so (77 SEL-M, D3)
            visible: (row) => row.status !== 'error',
            blocked: (row) => (row.status !== 'done' ? {hint: () => t('importWizard.viewDetailReading'), reason: 'reading'} : null),
            onClick: (row) => openParseDetail(row),
        },
        {
            id: 'reparse',
            label: () => t('importWizard.reparseSingle'),
            icon: RefreshCw,
            visible: (row) => row.status === 'done' || row.status === 'error',
            onClick: (row) => reparseSingleFile(row),
        },
        {
            id: 'preview',
            label: () => t('importWizard.previewFile'),
            icon: FileText,
            visible: (row) => row.status === 'done',
            onClick: (row) => openPreview(row.fileId),
        },
    ];
}
