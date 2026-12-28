/** Columns of the step 1 table: the files waiting to be uploaded. */
import type {ColumnDef} from '$lib/components/table/types';
import {BrokerSearchSelect} from '$lib/components/ui/select';
import type {BrokerInfo} from '$lib/stores/reference/brokerStore';
import {formatBytes} from '$lib/utils/files/upload';
import type {PendingFileEntry} from './wizardTypes';

export interface PendingFileColumnsDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string) => string;
    brokers: () => BrokerInfo[];
    /** False until the Broker list is read: the row's picker then offers no new Broker (BRK-2). */
    canCreateBroker: () => boolean;
    renamePendingFile: (rowId: string, newName: string) => void;
    onFileBrokerChange: (rowId: string, brokerId: number | null) => void;
    requestCreateBroker: (rowId: string) => void;
}

export function buildPendingFileColumns({t, brokers, canCreateBroker, renamePendingFile, onFileBrokerChange, requestCreateBroker}: PendingFileColumnsDeps): ColumnDef<PendingFileEntry>[] {
    return [
        {
            id: 'fileName',
            header: () => t('common.name'),
            cell: (row) => ({
                type: 'editable-text',
                value: row.fileName,
                placeholder: 'filename.csv',
                onchange: (newValue: string) => renamePendingFile(row.id, newValue),
            }),
            type: 'text',
            sortable: false,
            filterable: false,
            width: 250,
            minWidth: 120,
        },
        {
            id: 'size',
            header: () => t('uploads.fileSize'),
            cell: (row) => formatBytes(row.file.size),
            type: 'text',
            sortable: false,
            filterable: false,
            width: 80,
            minWidth: 60,
        },
        {
            id: 'broker',
            header: () => t('common.broker'),
            cell: (row) =>
                row.status === 'error'
                    ? '—'
                    : ({
                          type: 'custom',
                          component: BrokerSearchSelect,
                          props: {
                              brokers: brokers(),
                              value: row.brokerId,
                              onchange: (v: number | null) => onFileBrokerChange(row.id, v),
                              placeholder: t('common.broker'),
                              createLabel: t('common.createNew'),
                              onCreateNew: canCreateBroker() ? () => requestCreateBroker(row.id) : undefined,
                          },
                      } as const),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 220,
            minWidth: 160,
        },
        {
            id: 'status',
            header: () => t('common.status'),
            cell: (row) => {
                if (row.status === 'error') return {type: 'badge', text: row.errorMessage ?? 'Error', variant: 'error'} as const;
                if (row.status === 'uploading') return {type: 'badge', text: t('common.loading'), variant: 'warning'} as const;
                if (row.status === 'uploaded') return {type: 'badge', text: t('importWizard.fileStatus.uploaded'), variant: 'success'} as const;
                return {type: 'badge', text: t('importWizard.ready'), variant: 'default'} as const;
            },
            type: 'text',
            sortable: false,
            filterable: false,
            width: 100,
            minWidth: 70,
        },
    ];
}
