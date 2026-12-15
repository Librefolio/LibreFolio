/** Columns of the step 2 tables: the reports each broker already holds. */
import type {ColumnDef} from '$lib/components/table/types';
import ImportPluginSelect from '$lib/components/ui/select/ImportPluginSelect.svelte';
import type {BrimFile} from '$lib/types';
import {FileText} from 'lucide-svelte';
import type {FileSelection} from './wizardTypes';

export interface BrokerFileColumnsDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string) => string;
    selectedFiles: () => FileSelection[];
    updateFilePlugin: (fileId: string, pluginCode: string) => void;
    getFileStatus: (file: BrimFile) => string;
}

export function buildBrokerFileColumns({t, selectedFiles, updateFilePlugin, getFileStatus}: BrokerFileColumnsDeps): ColumnDef<BrimFile>[] {
    return [
        {
            id: 'filename',
            header: () => t('common.name'),
            cell: (row) => ({type: 'icon-text', icon: FileText, text: row.filename}) as const,
            type: 'text',
            sortable: true,
            filterable: true,
            width: 200,
            minWidth: 200,
        },
        {
            id: 'plugin',
            header: () => t('importWizard.pluginLabel'),
            cell: (row) => {
                const sel = selectedFiles().find((s) => s.fileId === row.file_id);
                if (!sel) return '—';
                const compatible = (row.compatible_plugins as string[] | undefined) ?? [];
                return {
                    type: 'custom',
                    component: ImportPluginSelect,
                    props: {
                        value: sel.pluginCode,
                        compatiblePlugins: compatible.length > 0 ? compatible : undefined,
                        onchange: (v: string) => updateFilePlugin(row.file_id, v),
                        placeholder: t('importWizard.selectPlugin'),
                        compact: true,
                    },
                } as const;
            },
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 200,
            minWidth: 180,
        },
        {
            id: 'uploaded_at',
            header: () => t('common.date'),
            cell: (row) => ({type: 'date', value: row.uploaded_at, format: 'date'}) as const,
            type: 'date',
            sortable: true,
            filterable: false,
            width: 110,
            minWidth: 110,
        },
        {
            id: 'status',
            header: () => t('common.status'),
            cell: (row) => {
                const status = getFileStatus(row);
                const variant = status === 'parsed' ? 'success' : status === 'stale' ? 'warning' : status === 'error' ? 'error' : 'default';
                return {type: 'badge', text: t(`importWizard.fileStatus.${status}`), variant} as const;
            },
            type: 'enum',
            enumOptions: [
                {value: 'uploaded', label: t('importWizard.fileStatus.uploaded')},
                {value: 'parsed', label: t('importWizard.fileStatus.parsed')},
                {value: 'stale', label: t('importWizard.fileStatus.stale')},
                {value: 'error', label: t('importWizard.fileStatus.error')},
            ],
            getValue: (row) => getFileStatus(row),
            sortable: false,
            filterable: true,
            width: 90,
            minWidth: 90,
        },
        {
            id: 'size',
            header: () => t('uploads.fileSize'),
            cell: (row) => ({type: 'size', bytes: row.size_bytes}) as const,
            type: 'size',
            sortable: true,
            filterable: false,
            width: 80,
            minWidth: 60,
            hiddenByDefault: true,
        },
    ];
}
