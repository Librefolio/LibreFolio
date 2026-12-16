<script lang="ts">
    import DataImportModal from '$lib/components/ui/data-editor/DataImportModal.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import {_ as t} from '$lib/i18n';
    import {importedWeightFraction, weightsComplete, weightsTotal} from '$lib/utils/core/distributionWeights';
    import type {CsvColumnDef, CsvIdentityDef, ParsedRow} from '$lib/components/ui/data-editor/CsvEditor.svelte';

    interface Props {
        open?: boolean;
        title: string;
        resolveName: (raw: string) => string | null;
        onimport?: (distribution: Record<string, number>) => void;
        onclose?: () => void;
    }

    let {open = $bindable(false), title, resolveName, onimport, onclose}: Props = $props();

    const identity: CsvIdentityDef = {
        key: 'name',
        label: 'name',
        parse: (raw) => resolveName(raw),
    };

    const columns: CsvColumnDef[] = [
        {
            key: 'weight',
            label: 'weight',
            type: 'number',
            required: true,
            validate: (value) => (typeof value === 'number' && value >= 0 && value <= 100 ? null : $t('assets.distribution.weightRange')),
        },
    ];

    function validateRows(rows: ParsedRow[]): string | null {
        const total = weightsTotal(rows.map((row) => Number(row.values.weight)));
        return weightsComplete(total) ? null : $t('assets.distribution.weightsTotal', {values: {total}});
    }

    function handleImport(rows: ParsedRow[]) {
        const distribution: Record<string, number> = {};
        for (const row of rows) {
            if (row.kind !== 'identified') return;
            distribution[row.identity] = importedWeightFraction(Number(row.values.weight));
        }
        onimport?.(distribution);
    }
</script>

<DataImportModal bind:open {columns} {identity} {title} strict={true} {validateRows} onimport={handleImport} {onclose}>
    {#snippet headerActions()}
        <DocsLink path="user/assets/create-edit/#importing-a-distribution-csv" icon="book" size={18} testId="distribution-import-docs" />
    {/snippet}
</DataImportModal>
