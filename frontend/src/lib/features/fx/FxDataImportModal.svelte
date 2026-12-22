<!--
  FxDataImportModal — FX-specific wrapper around the generic DataImportModal.

  Adds the FX direction bar (currency badges + swap ⇄ + InfoBanner)
  via the headerSlot. The CSV format is 2-column: date;rate with the
  header label driven by the current direction (e.g., "AUD>EUR").
  The file of the pair's own export (`date;base;quote;rate;…`) is read too: its
  lines state the direction.

  Uses Svelte 5 runes.
-->
<script lang="ts">
    import type {CsvColumnDef, ParsedRow} from '$lib/components/ui/data-editor/CsvEditor.svelte';
    import DataImportModal from '$lib/components/ui/data-editor/DataImportModal.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import {CurrencySearchSelect} from '$lib/components/ui/select';
    import {ArrowLeftRight, ArrowRight} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {t} from '$lib/i18n';
    import {exportedFxPairs} from './fxEditorRows';

    // =========================================================================
    // Types
    // =========================================================================

    export interface ImportDirection {
        from: string;
        to: string;
    }

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** Whether the modal is open */
        open?: boolean;
        /** Display base currency (follows page direction) */
        displayBase: string;
        /** Display quote currency (follows page direction) */
        displayQuote: string;
        /** Called when import is confirmed with valid rows + direction */
        onimport?: (rows: ParsedRow[], direction: ImportDirection) => void;
        /** Called when modal is closed/cancelled */
        onclose?: () => void;
    }

    let {open = $bindable(false), displayBase, displayQuote, onimport, onclose}: Props = $props();

    // =========================================================================
    // State
    // =========================================================================

    let directionFrom = $state('');
    let directionTo = $state('');
    let headerMismatchError = $state(false);
    /** The text is a file of the pair's own export: its lines state the direction, so there is nothing to swap. */
    let fromExport = $state(false);
    let modalRef: DataImportModal;

    // Initialize direction on open
    $effect(() => {
        if (open) {
            if (!directionFrom) directionFrom = displayBase;
            if (!directionTo) directionTo = displayQuote;
        } else {
            directionFrom = '';
            directionTo = '';
            headerMismatchError = false;
            fromExport = false;
        }
    });

    // =========================================================================
    // Derived
    // =========================================================================

    let displayFrom = $derived(directionFrom || displayBase);
    let displayTo = $derived(directionTo || displayQuote);
    let headerMismatchMessage = $derived($t('csvImport.headerMismatch'));

    /**
     * CSV column: single rate column with direction in label. The export names it `rate`; an export of the wrong pair
     * keeps the direction label, so its lines are refused as any header of another pair.
     */
    let fxColumns: CsvColumnDef[] = $derived([
        {
            key: 'rate',
            label: fromExport && !headerMismatchError ? 'rate' : `${displayFrom}>${displayTo}`,
            type: 'number' as const,
            required: true,
        },
    ]);

    // =========================================================================
    // Handlers
    // =========================================================================

    function handleSwap() {
        headerMismatchError = false;
        const oldFrom = directionFrom || displayBase;
        const oldTo = directionTo || displayQuote;
        directionFrom = oldTo;
        directionTo = oldFrom;

        // Rewrite CSV header: always output newFrom>newTo (using >)
        // Handles both > and < forms in the existing header
        if (modalRef) {
            const csv = modalRef.getCsvText();
            const lineArray = csv.split('\n');
            const headerIdx = lineArray.findIndex((l) => l.trim() !== '');
            if (headerIdx >= 0) {
                const parts = lineArray[headerIdx].split(';');
                for (let i = 1; i < parts.length; i++) {
                    const trimmed = parts[i].trim();
                    // Match A>B or A<B
                    const gtMatch = trimmed.match(/^(.+)>(.+)$/);
                    const ltMatch = trimmed.match(/^(.+)<(.+)$/);
                    if (gtMatch || ltMatch) {
                        // Always rewrite as newFrom>newTo
                        parts[i] = `${directionFrom}>${directionTo}`;
                    }
                }
                lineArray[headerIdx] = parts.join(';');
            }
            modalRef.setCsvText(lineArray.join('\n'));
        }
    }

    function handleImport(rows: ParsedRow[]) {
        if (headerMismatchError || !isPairDirectionAllowed(displayFrom, displayTo)) return;
        onimport?.(rows, {from: displayFrom, to: displayTo});
    }

    function handleClose() {
        onclose?.();
    }

    /**
     * Handle CSV text changes from user input or file load.
     * Detects direction syntax in the header:
     * - `A<B` means "from B to A" (e.g., `EUR<USD` → from=USD, to=EUR)
     * - `A>B` means "from A to B" (e.g., `EUR>USD` → from=EUR, to=USD)
     * Does NOT rewrite the CSV text — the user should see the original content
     * for verification. Only the swap ⇄ button rewrites with `>`.
     * With no direction in the header, the export's `base`/`quote` columns give it.
     */
    function handleCsvTextChange(text: string) {
        headerMismatchError = false;
        fromExport = false;
        const lineArray = text.split('\n');
        const headerIdx = lineArray.findIndex((l) => l.trim() !== '');
        if (headerIdx < 0) return;

        const headerParts = lineArray[headerIdx].split(';');
        for (let i = 1; i < headerParts.length; i++) {
            const trimmed = headerParts[i].trim();
            // Detect < syntax: A<B means "from B to A"
            const ltMatch = trimmed.match(/^([A-Za-z]{3})\s*<\s*([A-Za-z]{3})$/);
            if (ltMatch) {
                const left = ltMatch[1].toUpperCase();
                const right = ltMatch[2].toUpperCase();
                if (!isPairDirectionAllowed(right, left)) {
                    headerMismatchError = true;
                    return;
                }
                directionFrom = right;
                directionTo = left;
                return;
            }
            // Detect > syntax: A>B means "from A to B"
            const gtMatch = trimmed.match(/^([A-Za-z]{3})\s*>\s*([A-Za-z]{3})$/);
            if (gtMatch) {
                const left = gtMatch[1].toUpperCase();
                const right = gtMatch[2].toUpperCase();
                if (!isPairDirectionAllowed(left, right)) {
                    headerMismatchError = true;
                    return;
                }
                directionFrom = left;
                directionTo = right;
                return;
            }
        }
        readExport(text);
    }

    /** The direction of an export's file: one pair on every line, and this page's. */
    function readExport(text: string) {
        const pairs = exportedFxPairs(text);
        if (!pairs) return;
        fromExport = true;
        if (pairs.length === 0) return;
        const [from, to] = pairs[0].split('>');
        if (pairs.length > 1 || !isPairDirectionAllowed(from, to)) {
            headerMismatchError = true;
            return;
        }
        directionFrom = from;
        directionTo = to;
    }

    function isPairDirectionAllowed(from: string, to: string): boolean {
        const base = displayBase.toUpperCase();
        const quote = displayQuote.toUpperCase();
        return (from === base && to === quote) || (from === quote && to === base);
    }
</script>

<DataImportModal bind:this={modalRef} bind:open columns={fxColumns} onclose={handleClose} onimport={handleImport} oncsvtextchange={handleCsvTextChange} title={$t('csvImport.title')}>
    {#snippet headerSlot()}
        <!-- Direction: currency badges (readonly CurrencySearchSelect, centered) -->
        <div class="flex items-center justify-center gap-2">
            <div class="w-44">
                <CurrencySearchSelect disabled={true} value={displayFrom} />
            </div>
            <ArrowRight class="text-lf-muted shrink-0" size={18} />
            <div class="w-44">
                <CurrencySearchSelect disabled={true} value={displayTo} />
            </div>
        </div>

        <!-- Swap ⇄ + InfoBanner on the same row -->
        <div class="flex items-center gap-2">
            <Button label={$t('common.swapDirection')} icon={ArrowLeftRight} display="icon" disabled={fromExport} onclick={handleSwap} data-testid="fx-import-swap" />
            <div class="flex-1">
                <InfoBanner variant="info">
                    <span>{$t('csvImport.ratesInterpretedAs', {values: {from: displayFrom, to: displayTo}})}</span>
                </InfoBanner>
            </div>
        </div>

        {#if headerMismatchError}
            <div class="rounded-lg border border-lf-danger-line bg-lf-danger-soft px-3 py-2 text-sm text-lf-danger-on-soft" data-testid="fx-import-header-mismatch-error">
                {headerMismatchMessage}
            </div>
        {/if}
    {/snippet}

    {#snippet helpContent()}
        <p class="font-semibold">{$t('csvImport.helpTitle')}</p>
        <p>{$t('csvImport.helpFormat')}</p>
        <pre class="bg-lf-card/50 rounded p-2 text-xs font-mono">date;{displayFrom}>{displayTo}
2024-01-15;1.0823
2024-01-16;1.0845</pre>
        <ul class="list-disc list-inside space-y-1 text-xs">
            <li>{$t('csvImport.helpDateFormat')}</li>
            <li>{$t('csvImport.helpRatePositive')}</li>
            <li>{$t('csvImport.helpSemicolon')}</li>
            <li>{$t('csvImport.helpDecimals')}</li>
            <li>{$t('csvImport.helpDirection')}</li>
        </ul>
    {/snippet}
</DataImportModal>
