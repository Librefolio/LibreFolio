/**
 * assetFormState — pure derivations behind the AssetModal form.
 *
 * These are the boolean/derivation expressions that used to live inline in
 * `$derived(...)` inside `AssetModal.svelte`. Each is a function of its inputs, so
 * extracting them makes every branch (the quote-base validity ladder, the
 * has-provider gate, the create-vs-edit dirty rule, the notice grouping) testable
 * without mounting the modal. The `$derived` wrappers stay in the component and
 * just call these.
 *
 * The values the form opens with (blank, a stored asset, an import's prefill) are here too: the component writes them.
 *
 * @module features/assets/assetFormState
 */
import {columnsToIdentifierRows, type IdentifierColumns, type IdentifierRow} from './assetIdentifiers';

/**
 * A quote base of zero or less is a division-by-zero waiting to happen in every
 * price conversion, and a fractional base is not a quotation unit. Invalid when the
 * value is non-finite, below 1, or not an integer.
 */
export function isQuoteBaseQuantityInvalid(q: number): boolean {
    return !Number.isFinite(q) || q < 1 || !Number.isInteger(q);
}

/**
 * The quote base an asset type starts from when no provider suggests one (Z-32 d): bonds are quoted per 100 nominal
 * (BTP/BOT and most MOT bonds), every other type per unit. One entry per exception.
 */
export const QUOTE_BASE_TYPE_DEFAULTS: Readonly<Record<string, number>> = Object.freeze({BOND: 100});

/** The quote base of an asset type without a provider's suggestion: `QUOTE_BASE_TYPE_DEFAULTS`, else 1. */
export function defaultQuoteBaseQuantity(assetType: string): number {
    return QUOTE_BASE_TYPE_DEFAULTS[(assetType ?? '').toUpperCase()] ?? 1;
}

/** A provider's quote base suggestion, as the API sends it (`FAQuoteBaseSuggestion`). */
export interface QuoteBaseSuggestion {
    quantity: number;
    quote_currency?: string | null;
}

/** Where a proposed quote base comes from: the provider's explicit suggestion, or the asset type's default. */
export type QuoteBaseSource = {kind: 'suggestion'; quantity: number; quoteCurrency: string | null} | {kind: 'typeDefault'; assetType: string; quantity: number};

/**
 * The quote base the form proposes (Z-32 d, the developer's ladder): the provider's explicit suggestion when it is a
 * whole number of at least 1, else the asset type's default. A search selection writes it like the name; "Ask the
 * provider" offers it as a comparison row when it differs from the field.
 */
export function proposeQuoteBase(suggestion: QuoteBaseSuggestion | null | undefined, assetType: string): QuoteBaseSource {
    const quantity = suggestion?.quantity;
    if (typeof quantity === 'number' && Number.isInteger(quantity) && quantity >= 1) {
        return {kind: 'suggestion', quantity, quoteCurrency: suggestion?.quote_currency ?? null};
    }
    return {kind: 'typeDefault', assetType, quantity: defaultQuoteBaseQuantity(assetType)};
}

/**
 * The note that says why a quote base is proposed: the provider's suggestion (with its quote currency when it gave
 * one), or the bond convention; none for another type's default of 1.
 */
export function quoteBaseNote(source: QuoteBaseSource, provider: string): {key: string; values: Record<string, string | number>} | null {
    if (source.kind === 'suggestion') {
        return source.quoteCurrency ? {key: 'assets.modal.quoteBaseSuggested', values: {provider, currency: source.quoteCurrency, quantity: source.quantity}} : {key: 'assets.modal.quoteBaseSuggestedPlain', values: {provider, quantity: source.quantity}};
    }
    return source.assetType.toUpperCase() === 'BOND' ? {key: 'assets.modal.bondQuoteBaseHint', values: {}} : null;
}

/**
 * The i18n key for the quote-base validation message: the "min" message when the
 * value is non-finite or below 1, otherwise the "integer" message (a finite,
 * ≥1 but non-integer value).
 */
export function quoteBaseQuantityErrorKey(q: number): string {
    return !Number.isFinite(q) || q < 1 ? 'assets.modal.quoteBaseMin' : 'assets.modal.quoteBaseInteger';
}

/**
 * A provider is "configured enough" to act on when it is not explicitly removed,
 * has a code, and either carries an identifier or is an AUTO_GENERATED type (which
 * needs none).
 */
export function computeHasProvider(providerNoProvider: boolean, providerCode: string, providerIdentifier: string, providerIdentifierType: string): boolean {
    return !providerNoProvider && providerCode !== '' && (providerIdentifier !== '' || providerIdentifierType === 'AUTO_GENERATED');
}

/** The four provider fields whose change makes the provider block dirty. */
export interface ProviderFields {
    code: string;
    identifier: string;
    identifierType: string;
    params: unknown;
}

/**
 * Whether the provider block differs from its load-time snapshot. In create mode
 * (no snapshot) any configured provider counts as dirty; in edit mode it is a
 * field-by-field comparison, with params compared as canonical JSON (an absent
 * initial snapshot reads as the string `'null'`).
 */
export function computeProviderDirty(editMode: boolean, hasProvider: boolean, current: ProviderFields, initialParamsJson: string, initial: Omit<ProviderFields, 'params'>): boolean {
    if (!editMode) return hasProvider;
    return current.code !== initial.code || current.identifier !== initial.identifier || current.identifierType !== initial.identifierType || JSON.stringify(current.params ?? null) !== (initialParamsJson || 'null');
}

/** One raw import advisory, as authored by a broker-import plugin. */
export interface ImportNotice {
    kind?: string | null;
    reason?: string | null;
    /** Stable code of the motivation; the UI words it in the user's language, `reason` stays the fallback. */
    reason_code?: string | null;
}

/** Advisories grouped by category, ready to render as one banner per `kind`. */
export interface GroupedNotice {
    kind: string;
    reasons: GroupedReason[];
}

/** One bullet of a banner: the plugin's sentence and, when it sent one, the code the UI translates instead. */
export interface GroupedReason {
    reason: string;
    code: string | null;
}

/**
 * Group import advisories by category (`kind`, defaulting to `'generic'`),
 * deduping within a category (by code when the notice has one, else by sentence)
 * and dropping any notice that is null or carries no reason. Insertion order of
 * both categories and reasons is preserved.
 */
export function groupImportNotices(notices: readonly (ImportNotice | null | undefined)[] | null | undefined): GroupedNotice[] {
    const groups = new Map<string, GroupedReason[]>();
    for (const n of notices ?? []) {
        if (!n || !n.reason) continue;
        const kind = n.kind || 'generic';
        const bucket = groups.get(kind) ?? [];
        const code = n.reason_code || null;
        if (!bucket.some((r) => (code !== null ? r.code === code : r.code === null && r.reason === n.reason))) bucket.push({reason: n.reason, code});
        groups.set(kind, bucket);
    }
    return [...groups.entries()].map(([kind, reasons]) => ({kind, reasons}));
}

// ── The values the form opens with ────────────────────────────────────────────

/** An asset as the window receives it: stored (edit) or partial (an import's prefill). */
export interface AssetFormSource extends IdentifierColumns {
    display_name: string;
    currency: string;
    asset_type: string;
    icon_url?: string | null;
    quote_base_quantity?: number | null;
    active?: boolean;
    is_benchmark?: boolean;
    provider_code?: string | null;
    provider_identifier?: string;
    provider_identifier_type?: string;
    provider_params?: Record<string, any> | null;
    provider_user_url?: string;
}

/** The form's own fields, the provider block's included. */
export interface AssetFormValues {
    displayName: string;
    currency: string;
    assetType: string;
    iconUrl: string | null;
    quoteBaseQuantity: number;
    active: boolean;
    isBenchmark: boolean;
    identifierRows: IdentifierRow[];
    providerCode: string;
    providerIdentifier: string;
    providerIdentifierType: string;
    providerParams: Record<string, any> | null;
    providerUserUrl: string;
    providerNoProvider: boolean;
}

/** An empty create form, in the user's base currency. */
export function blankFormValues(baseCurrency: string): AssetFormValues {
    return {
        displayName: '',
        currency: baseCurrency,
        assetType: 'STOCK',
        iconUrl: null,
        quoteBaseQuantity: 1,
        active: true,
        isBenchmark: false,
        identifierRows: [],
        providerCode: '',
        providerIdentifier: '',
        providerIdentifierType: 'TICKER',
        providerParams: null,
        providerUserUrl: '',
        providerNoProvider: false,
    };
}

/** The form of a stored asset. A quote base that is missing or not positive reads as 1. */
export function storedFormValues(data: AssetFormSource): AssetFormValues {
    return {
        displayName: data.display_name,
        currency: data.currency,
        assetType: data.asset_type ?? 'STOCK',
        iconUrl: data.icon_url ?? null,
        quoteBaseQuantity: data.quote_base_quantity && data.quote_base_quantity > 0 ? data.quote_base_quantity : 1,
        active: data.active !== false,
        isBenchmark: data.is_benchmark === true,
        identifierRows: columnsToIdentifierRows(data),
        providerCode: data.provider_code ?? '',
        providerIdentifier: data.provider_identifier ?? '',
        providerIdentifierType: data.provider_identifier_type ?? 'TICKER',
        providerParams: data.provider_params ?? null,
        providerUserUrl: data.provider_user_url ?? '',
        providerNoProvider: !data.provider_code,
    };
}

/** What an import's partial data writes over a blank form. */
export interface PrefillValues extends Pick<AssetFormValues, 'displayName' | 'currency' | 'assetType' | 'quoteBaseQuantity' | 'identifierRows'> {
    /** The codes the documents gave, upper-cased. */
    prefilledIdentifiers: Set<string>;
}

/** The name falls back to the ISIN, then the ticker; what the import lacks stays as the blank form has it. */
export function prefillFormValues(data: Partial<AssetFormSource>, blank: Pick<AssetFormValues, 'currency' | 'assetType'>): PrefillValues {
    const assetType = data.asset_type || blank.assetType;
    // Identifier rows from the prefilled columns (OTHER is a JSON list)
    const identifierRows = columnsToIdentifierRows(data as AssetFormSource);
    return {
        displayName: data.display_name?.trim() || data.identifier_isin?.trim() || data.identifier_ticker?.trim() || '',
        currency: data.currency || blank.currency,
        assetType,
        // A base the import gives stays; else the type's default (Z-32 d: 100 for a bond)
        quoteBaseQuantity: data.quote_base_quantity && data.quote_base_quantity > 0 ? data.quote_base_quantity : defaultQuoteBaseQuantity(assetType),
        identifierRows,
        prefilledIdentifiers: new Set(identifierRows.map((r) => r.value.trim().toUpperCase()).filter((v) => v !== '')),
    };
}
