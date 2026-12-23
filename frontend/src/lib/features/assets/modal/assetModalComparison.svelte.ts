/**
 * assetModalComparison.svelte.ts — «Ask provider»: the metadata read and its comparison with the form.
 *
 * ── A search selection asks each identifier question once (R18) ──
 * Picking a search result can open the primary-identifier chooser at once *and* start the metadata read whose
 * comparison asks the same ISIN again. That comparison waits while any prompt of the selection is open, and loses the
 * rows the chooser already put to the user — whether the answer came before or after the read.
 * `providerComparisonQueue.ts` decides.
 *
 * @module features/assets/modal/assetModalComparison
 */

import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {IDENTIFIER_TYPES} from '$lib/utils/assetTypes';
import {getAssetProviderName} from '$lib/utils/providerHelpers';
import type {DiffItem} from '../ProviderComparisonModal.svelte';
import {compareMetadata, type ComparisonAction, type ComparisonScope, type ComparisonSnapshot} from '../assetMetadataComparison';
import {proposeQuoteBase, quoteBaseNote, type QuoteBaseSource, type QuoteBaseSuggestion} from '../assetFormState';
import {fieldToIdType, withIdentifier, mergeOtherIdentifierValues, type IdentifierRow} from '../assetIdentifiers';
import {decideComparison, type IdentifierQuestion} from '../providerComparisonQueue';
import {probeRateLimitMessage} from '../resolveProviderError';
import type {createProviderProbeState, ProviderRequestTicket} from '../providerProbeState.svelte';

// Z-32 (d): the provider's suggestion behind the current quote base, shown under the field while it holds for the
// provider line it came from (`key`, that line's `providerConfigKey`); null for a typed value or a type default.
export interface QuoteBaseHint {
    key: string;
    provider: string;
    quoteCurrency: string | null;
    quantity: number;
}

/** A provider's display name, its code when unknown. */
export function providerDisplayName(code: string | null | undefined): string {
    return code ? getAssetProviderName(code) || code : '';
}

/** The hint under the quote base field for a proposal of a provider line (Z-32 d): only for its suggestion. */
export function suggestionHint(source: QuoteBaseSource, code: string | null | undefined, key: string): QuoteBaseHint | null {
    return source.kind === 'suggestion' ? {key, provider: providerDisplayName(code), quoteCurrency: source.quoteCurrency, quantity: source.quantity} : null;
}

/** The form fields a comparison reads and writes: the window keeps them. */
export interface AssetComparisonFields {
    displayName: string;
    assetType: string;
    currency: string;
    readonly currencyUserSet: boolean;
    iconUrl: string | null;
    quoteBaseQuantity: number;
    identifierRows: IdentifierRow[];
    quoteBaseHint: QuoteBaseHint | null;
    lineQuoteBaseSuggestion: {key: string; suggestion: QuoteBaseSuggestion} | null;
}

/** What else the window holds and the comparison reads: getters, so each is read where it changes. */
export interface AssetComparisonDeps {
    fields: AssetComparisonFields;
    providerProbe: ReturnType<typeof createProviderProbeState>;
    manualFieldRevisions: Map<string, number>;
    selectionQuestions: () => IdentifierQuestion[];
    selectionPromptOpen: () => boolean;
    open: () => boolean;
    saving: () => boolean;
    hasProvider: () => boolean;
    providerConfigKey: () => string;
    getIdentifierByType: (type: string) => string;
    /** The page's `$t`, read at each use so a language change is seen. */
    translate: () => (key: string, options?: {values?: Record<string, string | number | boolean | Date | null | undefined>}) => string;
}

export function createAssetComparison(deps: AssetComparisonDeps) {
    const {fields} = deps;
    const translate = $derived(deps.translate());
    let autoFilledFields: Set<string> = $state(new Set());
    let showComparisonModal = $state(false);
    let comparisonDifferences: DiffItem[] = $state([]);
    let comparisonContext: ProviderRequestTicket | null = null;
    let comparisonIntent = new Map<string, number>();
    let heldComparison: {differences: DiffItem[]; context: ProviderRequestTicket; intent: Map<string, number>} | null = null;

    /** A new provider draft: what was compared for the one before is gone. */
    function reset() {
        comparisonContext = null;
        comparisonIntent.clear();
        showComparisonModal = false;
        comparisonDifferences = [];
        heldComparison = null;
    }

    /** A form loaded anew: nothing is marked as filled by a provider. */
    function clear() {
        autoFilledFields = new Set();
        showComparisonModal = false;
        comparisonDifferences = [];
    }

    /** The provider line changed: what was read for another one is dropped. */
    function reconcile(reconfigured: boolean) {
        if (reconfigured) autoFilledFields = new Set();
        if (comparisonContext && !deps.providerProbe.isMetadataCurrent(comparisonContext)) {
            showComparisonModal = false;
            comparisonDifferences = [];
            comparisonContext = null;
        }
        if (heldComparison && !deps.providerProbe.isMetadataCurrent(heldComparison.context)) heldComparison = null;
    }

    /** Set or update an identifier row by type */
    function setIdentifierByType(type: string, val: string) {
        fields.identifierRows = withIdentifier(fields.identifierRows, type, val);
    }

    /**
     * Merge provider "soft" identifiers (identifier_other, a JSON list) as separate OTHER rows.
     * Additive + deduped: never route the array through the string-oriented compare path
     * (which would stuff the whole list into one row.value and throw `.trim` at save time).
     * Returns how many new rows were added.
     */
    function mergeOtherIdentifiers(raw: unknown): number {
        const merged = mergeOtherIdentifierValues(fields.identifierRows, raw);
        if (merged.added > 0) fields.identifierRows = merged.rows;
        return merged.added;
    }

    /**
     * Unified metadata fetch + comparison logic.
     * Used by: handleAskProvider() [global], handleAskProviderSection() [per-section],
     *          and applySearchResult() [auto after search].
     *
     * @param scope Which fields to compare. 'all' = everything, others = section-specific.
     */
    async function fetchAndCompareMetadata(scope: ComparisonScope, origin: 'manual' | 'selection' = 'manual') {
        if (!deps.hasProvider() || deps.saving()) return;
        const request = deps.providerProbe.beginMetadata();
        const requestIntent = new Map(deps.manualFieldRevisions);
        const manuallyChanged = (field: string) => (deps.manualFieldRevisions.get(field) ?? 0) !== (requestIntent.get(field) ?? 0);
        autoFilledFields = new Set();
        showComparisonModal = false;
        comparisonContext = null;
        heldComparison = null;

        try {
            const response = (await zodiosApi.probe_provider_config_api_v1_assets_provider_probe_post(deps.providerProbe.requestPayload(request, ['metadata']))) as any;
            if (!deps.open() || deps.saving() || !deps.providerProbe.isMetadataCurrent(request)) return;

            const meta = response.metadata;
            // R1: the provider's explicit suggestion for this line is remembered, for a later probe without one
            const probeSuggestion: QuoteBaseSuggestion | null = meta?.quote_base_suggestion ?? null;
            if (probeSuggestion && proposeQuoteBase(probeSuggestion, fields.assetType).kind === 'suggestion') fields.lineQuoteBaseSuggestion = {key: request.key, suggestion: probeSuggestion};
            if (!meta?.success || !meta.patch_data) {
                toasts.info(translate('assets.identifiers.askProviderHint') + ' — no data from provider');
                return;
            }
            // The decision is pure (./assetMetadataComparison.ts); the writes are applied here, in order.
            const lineSuggestion = fields.lineQuoteBaseSuggestion?.key === request.key ? fields.lineQuoteBaseSuggestion.suggestion : null;
            const providerName = providerDisplayName(request.configuration.providerCode);
            const {actions, differences} = compareMetadata(
                meta.patch_data,
                comparisonSnapshot(),
                scope,
                manuallyChanged,
                {
                    name: translate('common.name'),
                    type: translate('common.type'),
                    currency: translate('common.currency'),
                    icon: translate('common.icon'),
                    quoteBase: translate('assets.modal.quoteBaseQuantity'),
                    quoteBaseNote: (source) => {
                        const note = quoteBaseNote(source, providerName);
                        return note ? translate(note.key, {values: note.values}) : undefined;
                    },
                },
                lineSuggestion,
            );
            for (const action of actions) applyComparisonAction(action);

            // --- RESULTS ---
            if (differences.length > 0) {
                const intent = new Map(deps.manualFieldRevisions);
                if (origin === 'manual') {
                    openComparison(differences, request, intent);
                } else {
                    // Every row answered by the chooser is a silent drop: no dialog, and no "all
                    // match" either — the differences existed, the user has already settled them.
                    const decision = decideComparison({differences, questions: deps.selectionQuestions(), promptOpen: deps.selectionPromptOpen(), current: true});
                    if (decision.kind === 'open') openComparison(decision.differences, request, intent);
                    else if (decision.kind === 'hold') heldComparison = {differences: decision.differences, context: request, intent};
                }
            } else {
                toasts.success(translate('assets.comparison.allMatch'));
            }
        } catch (e: any) {
            if (!deps.open() || deps.saving() || !deps.providerProbe.isMetadataCurrent(request)) return;
            logLocalError(`Ask Provider (${scope}) failed:`, e);
            // The probe's own limit (X-R66) says when to try again; any other failure stays generic
            toasts.error(probeRateLimitMessage(e, translate) ?? translate('common.errorOccurred'));
        } finally {
            deps.providerProbe.finishMetadata(request);
        }
    }

    function openComparison(differences: DiffItem[], context: ProviderRequestTicket, intent: Map<string, number>) {
        comparisonDifferences = differences;
        comparisonContext = context;
        comparisonIntent = intent;
        showComparisonModal = true;
    }

    /** Open the comparison held behind the selection's prompts, if it is still current and still asks something. */
    function releaseHeldComparison() {
        const held = heldComparison;
        if (!held) return;
        heldComparison = null;
        const decision = decideComparison({differences: held.differences, questions: deps.selectionQuestions(), promptOpen: false, current: deps.open() && !deps.saving() && deps.providerProbe.isMetadataCurrent(held.context)});
        if (decision.kind === 'open') openComparison(decision.differences, held.context, held.intent);
    }

    /** Global "Ask Provider" — compares all fields */
    function handleAskProvider() {
        fetchAndCompareMetadata('all');
    }

    /** Per-section "Ask Provider" — compares only the given section (the identifiers: plan 68 E9 left them alone) */
    function handleAskProviderSection(section: Exclude<ComparisonScope, 'all'>) {
        fetchAndCompareMetadata(section);
    }

    /** The form values a metadata comparison reads (see ./assetMetadataComparison.ts). */
    function comparisonSnapshot(): ComparisonSnapshot {
        return {
            identifiers: Object.fromEntries(IDENTIFIER_TYPES.filter((type) => type !== 'OTHER').map((type) => [type, deps.getIdentifierByType(type)])),
            displayName: fields.displayName,
            assetType: fields.assetType,
            currency: fields.currency,
            currencyUserSet: fields.currencyUserSet,
            iconUrl: fields.iconUrl ?? '',
            quoteBaseQuantity: fields.quoteBaseQuantity,
        };
    }

    /** Apply one write of a metadata comparison and mark its field auto-filled. */
    function applyComparisonAction(action: ComparisonAction) {
        switch (action.kind) {
            case 'fill':
                setFieldValue(action.field, action.value);
                break;
            case 'mergeOther':
                if (mergeOtherIdentifiers(action.values) === 0) return;
                break;
            case 'agree':
                break;
        }
        autoFilledFields = new Set([...autoFilledFields, action.field]);
    }

    /** Generic setter used by comparison logic */
    function setFieldValue(field: string, value: string) {
        if (field.startsWith('identifier_')) {
            const idType = fieldToIdType(field);
            setIdentifierByType(idType, value);
        } else {
            switch (field) {
                case 'display_name':
                    fields.displayName = value;
                    break;
                case 'asset_type':
                    fields.assetType = value;
                    break;
                case 'quote_base_quantity':
                    fields.quoteBaseQuantity = Number(value);
                    break;
                case 'currency':
                    fields.currency = value;
                    break;
                case 'icon_url':
                    // The provider's logo (project 76, P3)
                    fields.iconUrl = value || null;
                    break;
            }
        }
    }

    /**
     * Apply selected fields from ProviderComparisonModal.
     *
     * Identifier rows carry a `resolution` (P3/B-04): the chosen value lands in the
     * structured column and everything else is merged into `identifier_other` instead of
     * being discarded. Keeping the loser matters — for an Italian BTP the two ISINs are
     * two phases of one security, and losing either breaks a future reimport.
     */
    function handleComparisonApply(selectedFields: string[], resolutions: Record<string, {primary: string; alternates: string[]}> = {}) {
        if (!comparisonContext || !deps.providerProbe.isMetadataCurrent(comparisonContext)) {
            showComparisonModal = false;
            return;
        }
        const changed = comparisonDifferences.some((diff) => selectedFields.includes(diff.field) && (deps.manualFieldRevisions.get(diff.field) ?? 0) !== (comparisonIntent.get(diff.field) ?? 0));
        if (changed) {
            void fetchAndCompareMetadata('all');
            return;
        }
        for (const diff of comparisonDifferences) {
            if (selectedFields.includes(diff.field)) {
                if (diff.type === 'string') {
                    const resolution = resolutions[diff.field];
                    if (resolution) {
                        setFieldValue(diff.field, resolution.primary);
                        mergeOtherIdentifiers(resolution.alternates);
                    } else {
                        setFieldValue(diff.field, diff.providerValue);
                    }
                    if (diff.field === 'quote_base_quantity') fields.quoteBaseHint = diff.quoteBaseSource ? suggestionHint(diff.quoteBaseSource, comparisonContext?.configuration.providerCode, comparisonContext?.key ?? deps.providerConfigKey()) : null;
                }
                autoFilledFields = new Set([...autoFilledFields, diff.field]);
            }
        }
        showComparisonModal = false;
    }

    return {
        reset,
        clear,
        reconcile,
        fetchAndCompareMetadata,
        releaseHeldComparison,
        handleAskProvider,
        handleAskProviderSection,
        handleComparisonApply,
        get showComparisonModal() {
            return showComparisonModal;
        },
        set showComparisonModal(value) {
            showComparisonModal = value;
        },
        get comparisonDifferences() {
            return comparisonDifferences;
        },
    };
}
