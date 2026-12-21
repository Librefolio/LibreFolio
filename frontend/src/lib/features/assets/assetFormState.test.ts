/**
 * assetFormState — pure unit tests for the AssetModal form derivations.
 *
 * The quote base ladder (Z-32 d) replaces the bond seed (`shouldSeedBondQuoteBase`): the plugin's explicit suggestion
 * for the line, else the asset type's default — 100 for a BOND, 1 for every other type — and the note that says where
 * the proposal comes from, as an i18n key with its values (never the text). RED until the three functions and the
 * defaults table exist: today the imports below are undefined and each case throws «is not a function».
 */
import {describe, expect, it} from 'vitest';
import {ASSET_TYPES} from '$lib/utils/assetTypes';
import {
    isQuoteBaseQuantityInvalid,
    quoteBaseQuantityErrorKey,
    QUOTE_BASE_TYPE_DEFAULTS,
    defaultQuoteBaseQuantity,
    proposeQuoteBase,
    quoteBaseNote,
    type QuoteBaseSource,
    computeHasProvider,
    computeProviderDirty,
    groupImportNotices,
    blankFormValues,
    storedFormValues,
    prefillFormValues,
    type AssetFormSource,
} from './assetFormState';

describe('isQuoteBaseQuantityInvalid', () => {
    it('accepts a positive integer', () => {
        expect(isQuoteBaseQuantityInvalid(1)).toBe(false);
        expect(isQuoteBaseQuantityInvalid(100)).toBe(false);
    });

    it('rejects non-finite, sub-1 and fractional values', () => {
        expect(isQuoteBaseQuantityInvalid(NaN)).toBe(true);
        expect(isQuoteBaseQuantityInvalid(Infinity)).toBe(true);
        expect(isQuoteBaseQuantityInvalid(0)).toBe(true);
        expect(isQuoteBaseQuantityInvalid(-3)).toBe(true);
        expect(isQuoteBaseQuantityInvalid(1.5)).toBe(true);
    });
});

describe('quoteBaseQuantityErrorKey', () => {
    it('returns the min message for non-finite or sub-1 values', () => {
        expect(quoteBaseQuantityErrorKey(0)).toBe('assets.modal.quoteBaseMin');
        expect(quoteBaseQuantityErrorKey(-1)).toBe('assets.modal.quoteBaseMin');
        expect(quoteBaseQuantityErrorKey(NaN)).toBe('assets.modal.quoteBaseMin');
    });

    it('returns the integer message for a finite ≥1 non-integer', () => {
        expect(quoteBaseQuantityErrorKey(2.5)).toBe('assets.modal.quoteBaseInteger');
    });
});

// =========================================================================
// The quote base ladder (Z-32 d) — replaces the bond seed. RED: none of these exports exists yet.
// =========================================================================

describe('QUOTE_BASE_TYPE_DEFAULTS', () => {
    it('lists the one type not quoted per unit: a BOND, per 100 nominal', () => {
        expect(QUOTE_BASE_TYPE_DEFAULTS).toEqual({BOND: 100});
    });
});

describe('defaultQuoteBaseQuantity', () => {
    it('is 100 for a BOND, whatever the case of its code', () => {
        expect(defaultQuoteBaseQuantity('BOND')).toBe(100);
        expect(defaultQuoteBaseQuantity('bond')).toBe(100);
        expect(defaultQuoteBaseQuantity('Bond')).toBe(100);
    });

    it('is 1 for every other asset type — a bond ETF included, which is quoted per share', () => {
        const others = ASSET_TYPES.filter((type) => type !== 'BOND');
        // Premise: the enum still holds BOND and the neighbours this case is about.
        expect(ASSET_TYPES).toContain('BOND');
        expect(others).toEqual(expect.arrayContaining(['STOCK', 'ETF', 'ETF_BOND', 'FUND', 'CRYPTO', 'OTHER']));
        expect(Object.fromEntries(others.map((type) => [type, defaultQuoteBaseQuantity(type)]))).toEqual(Object.fromEntries(others.map((type) => [type, 1])));
    });

    it('is 1 for an empty or unknown type', () => {
        expect(defaultQuoteBaseQuantity('')).toBe(1);
        expect(defaultQuoteBaseQuantity('NOT_A_TYPE')).toBe(1);
    });
});

describe('proposeQuoteBase', () => {
    it('takes the plugin’s suggestion — a whole number of 1 or more — with its quote currency as the provider wrote it', () => {
        expect(proposeQuoteBase({quantity: 100, quote_currency: 'GBp'}, 'STOCK')).toEqual({kind: 'suggestion', quantity: 100, quoteCurrency: 'GBp'});
    });

    it('reads a missing or null quote currency as null', () => {
        expect(proposeQuoteBase({quantity: 10}, 'STOCK')).toEqual({kind: 'suggestion', quantity: 10, quoteCurrency: null});
        expect(proposeQuoteBase({quantity: 10, quote_currency: null}, 'STOCK')).toEqual({kind: 'suggestion', quantity: 10, quoteCurrency: null});
    });

    it('lets a suggestion win over the type: 1 for a BOND is a suggestion too, and so is 1000', () => {
        expect(proposeQuoteBase({quantity: 1}, 'BOND')).toEqual({kind: 'suggestion', quantity: 1, quoteCurrency: null});
        expect(proposeQuoteBase({quantity: 1000, quote_currency: 'EUR'}, 'BOND')).toEqual({kind: 'suggestion', quantity: 1000, quoteCurrency: 'EUR'});
    });

    it('without a suggestion, proposes the type’s default and names the type', () => {
        expect(proposeQuoteBase(null, 'BOND')).toEqual({kind: 'typeDefault', assetType: 'BOND', quantity: 100});
        expect(proposeQuoteBase(undefined, 'STOCK')).toEqual({kind: 'typeDefault', assetType: 'STOCK', quantity: 1});
    });

    it.each<{label: string; suggestion: unknown}>([
        {label: 'zero', suggestion: {quantity: 0}},
        {label: 'negative', suggestion: {quantity: -100}},
        {label: 'fractional', suggestion: {quantity: 2.5}},
        {label: 'NaN', suggestion: {quantity: Number.NaN}},
        {label: 'infinite', suggestion: {quantity: Number.POSITIVE_INFINITY}},
        {label: 'a numeric string', suggestion: {quantity: '100', quote_currency: 'GBp'}},
        {label: 'null', suggestion: {quantity: null}},
        {label: 'missing', suggestion: {quote_currency: 'GBp'}},
    ])('counts a suggestion whose quantity is $label as none: the type’s default', ({suggestion}) => {
        // The backend validates the suggestion; the form does not trust that to keep a division by zero out of a price.
        expect(proposeQuoteBase(suggestion as never, 'BOND')).toEqual({kind: 'typeDefault', assetType: 'BOND', quantity: 100});
        expect(proposeQuoteBase(suggestion as never, 'STOCK')).toEqual({kind: 'typeDefault', assetType: 'STOCK', quantity: 1});
    });
});

describe('quoteBaseNote', () => {
    const suggestion = (quantity: number, quoteCurrency: string | null): QuoteBaseSource => ({kind: 'suggestion', quantity, quoteCurrency});
    const typeDefault = (assetType: string, quantity: number): QuoteBaseSource => ({kind: 'typeDefault', assetType, quantity});

    it('names the provider, the quote currency and the quantity of a suggestion that has a currency', () => {
        expect(quoteBaseNote(suggestion(100, 'GBp'), 'Yahoo Finance')).toEqual({key: 'assets.modal.quoteBaseSuggested', values: {provider: 'Yahoo Finance', currency: 'GBp', quantity: 100}});
    });

    it('takes the plain message, with no currency among its values, for a suggestion without one', () => {
        expect(quoteBaseNote(suggestion(10, null), 'Owned source')).toEqual({key: 'assets.modal.quoteBaseSuggestedPlain', values: {provider: 'Owned source', quantity: 10}});
    });

    it('gives a BOND’s default the bond hint, which has no values', () => {
        expect(quoteBaseNote(typeDefault('BOND', 100), 'Owned source')).toEqual({key: 'assets.modal.bondQuoteBaseHint', values: {}});
    });

    it.each([{type: 'STOCK'}, {type: 'ETF'}, {type: 'ETF_BOND'}, {type: 'FUND'}, {type: ''}])('says nothing about the default of «$type»', ({type}) => {
        expect(quoteBaseNote(typeDefault(type, 1), 'Owned source')).toBeNull();
    });
});

describe('computeHasProvider', () => {
    it('is false when the provider is explicitly removed', () => {
        expect(computeHasProvider(true, 'yahoo', 'AAPL', 'TICKER')).toBe(false);
    });

    it('is false when there is no provider code', () => {
        expect(computeHasProvider(false, '', 'AAPL', 'TICKER')).toBe(false);
    });

    it('needs an identifier unless the type is AUTO_GENERATED', () => {
        expect(computeHasProvider(false, 'yahoo', '', 'TICKER')).toBe(false);
        expect(computeHasProvider(false, 'yahoo', '', 'AUTO_GENERATED')).toBe(true);
        expect(computeHasProvider(false, 'yahoo', 'AAPL', 'TICKER')).toBe(true);
    });
});

describe('computeProviderDirty', () => {
    const initial = {code: 'yahoo', identifier: 'AAPL', identifierType: 'TICKER'};

    it('in create mode equals hasProvider (no snapshot)', () => {
        expect(computeProviderDirty(false, true, {code: '', identifier: '', identifierType: '', params: null}, '', initial)).toBe(true);
        expect(computeProviderDirty(false, false, {code: '', identifier: '', identifierType: '', params: null}, '', initial)).toBe(false);
    });

    it('in edit mode is false when nothing changed', () => {
        const cur = {...initial, params: {a: 1}};
        expect(computeProviderDirty(true, true, cur, JSON.stringify({a: 1}), initial)).toBe(false);
    });

    it('in edit mode detects each field change', () => {
        expect(computeProviderDirty(true, true, {...initial, code: 'justetf', params: null}, 'null', initial)).toBe(true);
        expect(computeProviderDirty(true, true, {...initial, identifier: 'MSFT', params: null}, 'null', initial)).toBe(true);
        expect(computeProviderDirty(true, true, {...initial, identifierType: 'ISIN', params: null}, 'null', initial)).toBe(true);
    });

    it('in edit mode detects a params change via canonical JSON', () => {
        expect(computeProviderDirty(true, true, {...initial, params: {a: 2}}, JSON.stringify({a: 1}), initial)).toBe(true);
    });

    it('treats an absent initial params snapshot as the string "null"', () => {
        // current params null → JSON 'null'; empty initial snapshot → 'null' → equal → not dirty.
        expect(computeProviderDirty(true, true, {...initial, params: null}, '', initial)).toBe(false);
    });
});

describe('groupImportNotices', () => {
    it('returns [] for null/undefined/empty input', () => {
        expect(groupImportNotices(null)).toEqual([]);
        expect(groupImportNotices(undefined)).toEqual([]);
        expect(groupImportNotices([])).toEqual([]);
    });

    it('drops null notices and notices without a reason', () => {
        expect(groupImportNotices([null, {kind: 'x'}, {kind: 'x', reason: ''}])).toEqual([]);
    });

    it('buckets by kind and defaults a missing kind to generic', () => {
        const out = groupImportNotices([{reason: 'r1'}, {kind: 'fx', reason: 'r2'}]);
        expect(out).toEqual([
            {kind: 'generic', reasons: [{reason: 'r1', code: null}]},
            {kind: 'fx', reasons: [{reason: 'r2', code: null}]},
        ]);
    });

    it('dedupes identical reasons within a kind, preserving order', () => {
        const out = groupImportNotices([
            {kind: 'fx', reason: 'a'},
            {kind: 'fx', reason: 'a'},
            {kind: 'fx', reason: 'b'},
        ]);
        expect(out).toEqual([
            {
                kind: 'fx',
                reasons: [
                    {reason: 'a', code: null},
                    {reason: 'b', code: null},
                ],
            },
        ]);
    });
});

describe('groupImportNotices — the reason code', () => {
    it('keeps the code of a notice beside its fallback sentence', () => {
        expect(groupImportNotices([{kind: 'maturity_suspected', reason: 'frase del plugin', reason_code: 'maturity_detected'}])).toEqual([{kind: 'maturity_suspected', reasons: [{reason: 'frase del plugin', code: 'maturity_detected'}]}]);
    });

    it('dedupes by code when there is one, so two plugin sentences for one code show once', () => {
        const out = groupImportNotices([
            {kind: 'k', reason: 'uno', reason_code: 'c'},
            {kind: 'k', reason: 'due', reason_code: 'c'},
            {kind: 'k', reason: 'uno'},
        ]);
        expect(out[0].reasons.map((r) => r.reason)).toEqual(['uno', 'uno']);
        expect(out[0].reasons.map((r) => r.code)).toEqual(['c', null]);
    });

    it('treats an empty code as no code', () => {
        expect(groupImportNotices([{kind: 'k', reason: 'r', reason_code: ''}])[0].reasons).toEqual([{reason: 'r', code: null}]);
    });
});

// =========================================================================
// The values the form opens with: blank, a stored asset, an import's prefill.
// =========================================================================

/** An identifier row without its id, which is random. */
const typeAndValue = ({type, value}: {type: string; value: string}) => ({type, value});

const STORED: AssetFormSource = {display_name: 'Synthetic Atlas', currency: 'USD', asset_type: 'ETF'};

describe('blankFormValues', () => {
    it('is an empty active STOCK quoted per unit, in the currency given, with no provider and none removed', () => {
        expect(blankFormValues('CHF')).toEqual({
            displayName: '',
            currency: 'CHF',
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
        });
    });
});

describe('storedFormValues', () => {
    it.each<{label: string; quoteBase: number | null | undefined}>([
        {label: 'missing', quoteBase: undefined},
        {label: 'null', quoteBase: null},
        {label: 'zero', quoteBase: 0},
        {label: 'negative', quoteBase: -100},
    ])('reads a $label quote base as 1, a BOND’s too', ({quoteBase}) => {
        expect(storedFormValues({...STORED, asset_type: 'BOND', quote_base_quantity: quoteBase}).quoteBaseQuantity).toBe(1);
    });

    it('keeps a positive quote base', () => {
        expect(storedFormValues({...STORED, quote_base_quantity: 100}).quoteBaseQuantity).toBe(100);
    });

    it.each<{label: string; code: string | null | undefined}>([
        {label: 'missing', code: undefined},
        {label: 'null', code: null},
        {label: 'empty', code: ''},
    ])('marks a $label provider code as «no provider»', ({code}) => {
        expect(storedFormValues({...STORED, provider_code: code})).toMatchObject({providerNoProvider: true, providerCode: '', providerIdentifier: '', providerIdentifierType: 'TICKER', providerParams: null, providerUserUrl: ''});
    });

    it('carries the stored provider, flags and identifiers into the form', () => {
        const values = storedFormValues({
            ...STORED,
            active: false,
            is_benchmark: true,
            identifier_isin: 'XS0000000001',
            provider_code: 'synthetic_atlas',
            provider_identifier: 'SYN-ATLAS',
            provider_identifier_type: 'ISIN',
            provider_params: {note: 'n'},
            provider_user_url: 'https://example.test/atlas',
        });

        expect(values).toMatchObject({
            displayName: 'Synthetic Atlas',
            currency: 'USD',
            assetType: 'ETF',
            active: false,
            isBenchmark: true,
            providerNoProvider: false,
            providerCode: 'synthetic_atlas',
            providerIdentifier: 'SYN-ATLAS',
            providerIdentifierType: 'ISIN',
            providerParams: {note: 'n'},
            providerUserUrl: 'https://example.test/atlas',
        });
        expect(values.identifierRows.map(typeAndValue)).toEqual([{type: 'ISIN', value: 'XS0000000001'}]);
    });
});

describe('prefillFormValues', () => {
    // Not the blank form's defaults, so «kept» is seen.
    const blank = {currency: 'CHF', assetType: 'ETF'};

    it.each<{label: string; data: Partial<AssetFormSource>; name: string}>([
        {label: 'the name, trimmed', data: {display_name: '  Synthetic Atlas  ', identifier_isin: 'XS0000000001'}, name: 'Synthetic Atlas'},
        {label: 'the ISIN without a name', data: {identifier_isin: ' XS0000000001 ', identifier_ticker: 'SYNA'}, name: 'XS0000000001'},
        {label: 'the ISIN when the name is only spaces', data: {display_name: '   ', identifier_isin: 'XS0000000001'}, name: 'XS0000000001'},
        {label: 'the ticker without a name or an ISIN', data: {identifier_ticker: ' SYNA '}, name: 'SYNA'},
        {label: 'nothing when the import has none of the three', data: {}, name: ''},
    ])('names the asset from $label', ({data, name}) => {
        expect(prefillFormValues(data, blank).displayName).toBe(name);
    });

    it('keeps the blank form’s currency and type when the import lacks them', () => {
        expect(prefillFormValues({currency: '', asset_type: ''}, blank)).toMatchObject({currency: 'CHF', assetType: 'ETF', quoteBaseQuantity: 1});
        expect(prefillFormValues({}, blank)).toMatchObject({currency: 'CHF', assetType: 'ETF'});
    });

    it('takes the currency and type the import gives, and a BOND is quoted per 100 by default', () => {
        expect(prefillFormValues({currency: 'USD', asset_type: 'BOND'}, blank)).toMatchObject({currency: 'USD', assetType: 'BOND', quoteBaseQuantity: 100});
        expect(prefillFormValues({asset_type: 'BOND', quote_base_quantity: 0}, blank).quoteBaseQuantity).toBe(100);
    });

    it('keeps a quote base the import gives, even 1 for a BOND', () => {
        expect(prefillFormValues({asset_type: 'BOND', quote_base_quantity: 1}, blank).quoteBaseQuantity).toBe(1);
        expect(prefillFormValues({asset_type: 'STOCK', quote_base_quantity: 1000}, blank).quoteBaseQuantity).toBe(1000);
    });

    it('turns the import’s identifiers into rows as written, and lists them trimmed and upper-cased', () => {
        const prefill = prefillFormValues({identifier_isin: 'xs0000000001', identifier_ticker: ' syna ', identifier_other: ['soft-code', '   ']}, blank);

        expect(prefill.identifierRows.map(typeAndValue)).toEqual(
            expect.arrayContaining([
                {type: 'ISIN', value: 'xs0000000001'},
                {type: 'TICKER', value: ' syna '},
                {type: 'OTHER', value: 'soft-code'},
            ]),
        );
        expect(prefill.identifierRows).toHaveLength(3);
        expect(prefill.prefilledIdentifiers).toEqual(new Set(['XS0000000001', 'SYNA', 'SOFT-CODE']));
    });
});
