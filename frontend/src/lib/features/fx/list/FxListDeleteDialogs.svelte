<!--
  FxListDeleteDialogs — the two confirmations that delete FX pairs from the list: one pair (its card or row menu), or the
  pairs selected in the table (the selection panel). Deleting a pair drops its provider routes, then all its stored rates.

  The page asks a dialog with `askOne(pair)` or `askMany(rows)` and learns what was deleted through `ondeleted(slugs)`, to
  take the pairs out of its list and reset the currency filters; `onbulkclosed` tells it the bulk dialog was closed, to clear
  the table's selection. The bulk dialog goes on to its results, one line per pair, each with its own outcome.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {ConfirmModal} from '$lib/components/table';
    import {removeFxStore} from '$lib/features/fx/fxStoreRegistry';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';

    interface PairRef {
        base: string;
        quote: string;
        slug: string;
    }

    interface Props {
        /** The pairs whose rates and routes are gone, after a deletion that took at least one of them. */
        ondeleted: (slugs: string[]) => void;
        /** The bulk dialog was closed (its results read, or cancelled). */
        onbulkclosed: () => void;
    }

    let {ondeleted, onbulkclosed}: Props = $props();

    // Delete (single)
    let deleteDialogOpen = $state(false);
    let deletingPair = $state<PairRef | null>(null);

    // Delete (bulk)
    let bulkDeleteDialogOpen = $state(false);
    let deletingPairs = $state<PairRef[]>([]);
    let bulkFxDeleteResults = $state<{label: string; success: boolean; detail?: string}[]>([]);

    /** Ask whether to delete one pair. */
    export function askOne(detail: PairRef) {
        deletingPair = detail;
        deleteDialogOpen = true;
    }

    /** Ask whether to delete the pairs of some table rows. */
    export function askMany(rows: PairRef[]) {
        deletingPairs = rows.map((r) => ({base: r.base, quote: r.quote, slug: r.slug}));
        bulkDeleteDialogOpen = true;
    }

    async function confirmDelete() {
        if (!deletingPair) return;
        try {
            // Step 1: Delete all provider sources for this pair (single item, no priority = delete all)
            await zodiosApi.delete_routes_bulk_api_v1_fx_providers_routes_delete([
                {
                    base: deletingPair.base,
                    quote: deletingPair.quote,
                },
            ]);

            // Step 2: Delete all historical rates for this pair
            const deleteResponse = await zodiosApi.delete_rates_endpoint_api_v1_fx_currencies_rate_delete([
                {
                    from: deletingPair.base,
                    to: deletingPair.quote,
                    delete_all: true,
                },
            ]);
            const rateCount = (deleteResponse as any)?.results?.[0]?.deleted_count ?? 0;

            // Step 3: Clean up frontend state (the page drops the pair and resets its filters)
            removeFxStore(deletingPair.slug);
            ondeleted([deletingPair.slug]);

            const pairLabel = deletingPair.slug.replace('-', '/');
            toasts.success($_('fx.delete.toastOk', {values: {pair: pairLabel, count: rateCount}}));

            deleteDialogOpen = false;
            deletingPair = null;
        } catch (e: any) {
            logLocalError('Failed to delete pair:', e);
            toasts.error($_('fx.delete.toastFailed', {values: {pair: deletingPair?.slug?.replace('-', '/') ?? ''}}));
        }
    }

    async function confirmBulkDelete() {
        if (deletingPairs.length === 0) return;
        const perPairResults: {label: string; success: boolean; detail?: string}[] = [];
        // The pairs that were deleted, by slug: each result is kept with its own pair, so a failure in the middle of the list
        // never moves the others' outcomes onto the wrong pair.
        const deletedSlugs: string[] = [];
        try {
            for (const pair of deletingPairs) {
                try {
                    await zodiosApi.delete_routes_bulk_api_v1_fx_providers_routes_delete([
                        {
                            base: pair.base,
                            quote: pair.quote,
                        },
                    ]);
                    const deleteResponse = await zodiosApi.delete_rates_endpoint_api_v1_fx_currencies_rate_delete([
                        {
                            from: pair.base,
                            to: pair.quote,
                            delete_all: true,
                        },
                    ]);
                    const rateCount = (deleteResponse as any)?.results?.[0]?.deleted_count ?? 0;
                    removeFxStore(pair.slug);
                    deletedSlugs.push(pair.slug);
                    perPairResults.push({
                        label: `${pair.base}/${pair.quote}`,
                        success: true,
                        detail: $_('fx.delete.resultDeleted', {values: {n: rateCount}}),
                    });
                } catch (pairErr: any) {
                    perPairResults.push({
                        label: `${pair.base}/${pair.quote}`,
                        success: false,
                        detail: pairErr?.message || $_('common.error'),
                    });
                }
            }

            ondeleted(deletedSlugs);

            bulkFxDeleteResults = perPairResults;
        } catch (e: any) {
            console.error('Failed to bulk delete pairs:', e);
        }
    }

    function closeBulkFxDeleteDialog() {
        bulkDeleteDialogOpen = false;
        bulkFxDeleteResults = [];
        deletingPairs = [];
        onbulkclosed();
    }
</script>

<!-- Delete Confirm Dialog (single) -->
<ConfirmModal
    confirmText={$_('common.delete')}
    danger={true}
    description={$_('fx.deletePairWarning')}
    message={$_('fx.deletePairQuestion', {values: {pair: `${deletingPair?.base ?? ''}/${deletingPair?.quote ?? ''}`}})}
    onCancel={() => {
        deleteDialogOpen = false;
        deletingPair = null;
    }}
    onConfirm={confirmDelete}
    open={deleteDialogOpen}
    title={$_('fx.deletePairTitle')}
/>

<!-- Delete Confirm Dialog (bulk) -->
<ConfirmModal
    confirmText={$_('common.delete')}
    danger={true}
    description={$_('fx.deletePairWarning')}
    items={deletingPairs.map((p) => `${getCurrencyInfo(p.base).flag_emoji} ${p.base} / ${getCurrencyInfo(p.quote).flag_emoji} ${p.quote}`)}
    itemsLabel={`${deletingPairs.length} pairs`}
    message={$_('fx.deletePairQuestion', {values: {pair: `${deletingPairs.length} pairs`}})}
    onCancel={closeBulkFxDeleteDialog}
    onConfirm={confirmBulkDelete}
    open={bulkDeleteDialogOpen}
    results={bulkFxDeleteResults}
    title={$_('fx.deletePairTitle')}
/>
