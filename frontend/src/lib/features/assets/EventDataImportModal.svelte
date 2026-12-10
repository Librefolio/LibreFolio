<!--
  EventDataImportModal — Asset event CSV import modal.

  Wraps DataImportModal with event-specific columns:
  - Required: type, amount (read from `value` when no `amount` column is present)
  - Optional: currency, notes, source (the events export's MANUAL / PROVIDER)

  Header slot shows an InfoBanner with valid event types and a link to docs.
  Uses Svelte 5 runes.
-->
<script lang="ts" module>
    /**
     * The series CSV export writes a formula-like text (`=`, `+`, `-`, `@`, a tab or a CR, after any apostrophes) with
     * one more leading apostrophe, so that a spreadsheet shows it as text (B-39): an imported note drops exactly one
     * again, and an exported events file imports back as it was.
     */
    export function unescapeFormulaText(raw: string): string {
        return raw.replace(/^'(?='*[=+\-@\t\r])/, '');
    }
</script>

<script lang="ts">
    import type {CsvColumnDef, ParsedRow} from '$lib/components/ui/data-editor/CsvEditor.svelte';
    import DataImportModal from '$lib/components/ui/data-editor/DataImportModal.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import {_ as t} from '$lib/i18n';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        open?: boolean;
        onimport?: (rows: ParsedRow[]) => void;
        onclose?: () => void;
    }

    let {open = $bindable(false), onimport, onclose}: Props = $props();

    // =========================================================================
    // Column definitions for asset events
    // =========================================================================

    // `value` is the name the events export (`GET /backup/asset/{id}/events`) gives the amount
    // column: the alias lets an exported file come back in.
    const eventColumns: CsvColumnDef[] = [
        {key: 'currency', label: 'currency', type: 'string', required: false},
        {key: 'type', label: 'type', type: 'string', required: true, matchKey: true},
        {key: 'amount', label: 'amount', aliases: ['value'], type: 'number', required: true},
        {key: 'notes', label: 'notes', type: 'string', required: false, parse: unescapeFormulaText},
        // The events export tells who wrote each event (MANUAL / PROVIDER): read so that the editor can leave out the
        // provider's own events of an asset that has a provider (W-B16); never stored on a row
        {key: 'source', label: 'source', type: 'string', required: false},
    ];
</script>

<DataImportModal bind:open columns={eventColumns} {onclose} {onimport} title={$t('import.csv.titleEvents')}>
    {#snippet headerSlot()}
        <InfoBanner variant="info">
            <div class="flex items-start gap-2">
                <div class="flex-1 space-y-1">
                    <p><strong>{$t('import.csv.eventsFormatLabel')}:</strong> <code class="bg-lf-neutral/50 px-1 rounded">date;currency;type;amount;notes</code></p>
                    <p class="text-[11px] opacity-80">
                        <strong>{$t('import.csv.eventsTypesLabel')}:</strong>
                        <code class="bg-lf-neutral/50 px-1 rounded">DIVIDEND</code>
                        <code class="bg-lf-neutral/50 px-1 rounded">INTEREST</code>
                        <code class="bg-lf-neutral/50 px-1 rounded">SPLIT</code>
                        <code class="bg-lf-neutral/50 px-1 rounded">PRICE_ADJUSTMENT</code>
                        <code class="bg-lf-neutral/50 px-1 rounded">MATURITY_SETTLEMENT</code>
                    </p>
                    <p class="text-[11px] opacity-80">{$t('import.csv.extraColumnsIgnored')}</p>
                </div>
                <DocsLink path="user/assets/detail/events/" icon="book" size={16} />
            </div>
        </InfoBanner>
    {/snippet}

    {#snippet helpContent()}
        <p class="font-semibold">{$t('assets.csvHelp.event.title')}</p>
        <p>{$t('assets.csvHelp.event.intro')} <code>type</code>, <code>amount</code></p>
        <pre class="bg-lf-card/50 rounded p-2 text-xs font-mono">date;currency;type;amount;notes
2024-03-15;USD;DIVIDEND;1.25;Q1 payout
2024-06-01;;SPLIT;2;2:1 split
2024-09-15;USD;DIVIDEND;1.30;</pre>
        <ul class="list-disc list-inside space-y-1 text-xs">
            <li>{$t('csvImport.helpDateFormat')}</li>
            <li>{$t('assets.csvHelp.event.types')} <code>DIVIDEND</code>, <code>INTEREST</code>, <code>SPLIT</code>, <code>PRICE_ADJUSTMENT</code>, <code>MATURITY_SETTLEMENT</code></li>
            <li>{$t('assets.csvHelp.event.amount')}</li>
            <li>{$t('assets.csvHelp.event.optional')} <code>;;</code></li>
        </ul>
    {/snippet}
</DataImportModal>
