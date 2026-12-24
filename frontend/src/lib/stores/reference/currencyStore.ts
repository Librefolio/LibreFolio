/**
 * Currency Store — Session-level cache for currency data from GET /currencies.
 *
 * Loads once per session per language, then provides getCurrencyInfo(code) for any component.
 * Eliminates duplicate API calls from multiple CurrencySearchSelect instances.
 * Automatically invalidates and reloads when the app language changes.
 *
 * Used by: CurrencySearchSelect, FxCard, FxPairAddModal, SettingCurrency, etc.
 *
 * NOTE: The language codes passed here MUST match Babel locale codes (ISO 639-1:
 * 'en', 'it', 'fr', 'es', etc.) to ensure backend returns correctly localized data.
 *
 * @module stores/currencyStore
 */
import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {writable} from 'svelte/store';

// ============================================================================
// TYPES
// ============================================================================

export interface CurrencyInfo {
    code: string;
    name: string;
    symbol: string;
    flag_emoji: string;
    country_codes: string[];
    country_names: string[];
}

// ============================================================================
// INTERNAL STATE
// ============================================================================

let allCurrencies: CurrencyInfo[] = [];
let currencyMap: Map<string, CurrencyInfo> = new Map();
let loaded = false;
let loading = false;
let loadPromise: Promise<void> | null = null;
/** Language used for the last successful load — used to detect language changes. */
let lastLoadedLanguage: string = '';

/**
 * Reactive version counter — incremented every time the currency data changes.
 * Subscribe in components (`void $currencyStoreVersion`) to retrigger derived
 * computations that call `getCurrencyInfo()`.
 */
export const currencyStoreVersion = writable(0);

function bumpVersion() {
    currencyStoreVersion.update((v) => v + 1);
}

// ============================================================================
// PUBLIC API
// ============================================================================

/**
 * Ensure currencies are loaded (idempotent — safe to call from any component).
 * First call triggers the API request; subsequent calls return the same promise
 * or resolve immediately if already loaded.
 *
 * If `language` differs from the last loaded language, the cache is invalidated
 * and data is reloaded in the new language.
 *
 * @param language - ISO 639-1 language code (must match Babel locale codes: 'en', 'it', 'fr', 'es', etc.)
 */
export async function ensureCurrenciesLoaded(language: string = 'en'): Promise<void> {
    // If language changed, invalidate cache
    if (loaded && language !== lastLoadedLanguage) {
        loaded = false;
        loadPromise = null;
    }

    if (loaded) return;
    if (loadPromise) return loadPromise;

    loadPromise = (async () => {
        loading = true;
        try {
            const response = await zodiosApi.list_currencies_api_v1_utilities_currencies_get({
                queries: {language},
            });
            allCurrencies = (response.items ?? []).map((c: any) => ({
                code: c.code,
                name: c.name,
                symbol: c.symbol,
                flag_emoji: c.flag_emoji ?? '🏳️',
                country_codes: c.country_codes ?? [],
                country_names: c.country_names ?? [],
            }));
            currencyMap = new Map(allCurrencies.map((c) => [c.code, c]));
            loaded = true;
            lastLoadedLanguage = language;
            bumpVersion();
        } catch (e) {
            logLocalError('Failed to load currencies:', e);
        } finally {
            loading = false;
            loadPromise = null;
        }
    })();

    return loadPromise;
}

/**
 * Get all currencies (empty array if not loaded yet).
 * Call ensureCurrenciesLoaded() first if you need guaranteed data.
 */
export function getAllCurrencies(): CurrencyInfo[] {
    return allCurrencies;
}

/**
 * Get info for a specific currency code.
 * Returns a sensible fallback if not found or not yet loaded.
 */
export function getCurrencyInfo(code: string): CurrencyInfo {
    return (
        currencyMap.get(code) ?? {
            code,
            name: code,
            symbol: code,
            flag_emoji: '🏳️',
            country_codes: [],
            country_names: [],
        }
    );
}

/** Check if currencies have been loaded. */
export function isCurrenciesLoaded(): boolean {
    return loaded;
}

// ============================================================================
// SUGGESTION FOR A STORED VALUE THAT IS NO ISO CODE (E-19b1)
// ============================================================================

/** What a stored currency value stands for: GET /utilities/currencies/suggest. */
export interface CurrencySuggestion {
    /** The value is stored as an ISO 4217 alphabetic code (upper case, nothing around it). */
    canonical: boolean;
    /** The one ISO 4217 code the value stands for, or null: none, or more than one. */
    suggestion: string | null;
    /** The ISO 4217 codes the value may stand for, sorted. */
    candidates: string[];
}

/** One request per value: the answer, or the request still in flight. A failure is not kept. */
const suggestionCache = new Map<string, Promise<CurrencySuggestion>>();

/**
 * What a stored currency value that is not in the list stands for, such as the `978` or `EURO` an earlier version
 * saved as written (E-19b1): the picker shows it beside the value. Asked once per value; a failed request answers
 * "no suggestion" ({canonical: false, suggestion: null, candidates: []}) without throwing, and a later call asks again.
 */
export function suggestCurrency(value: string): Promise<CurrencySuggestion> {
    const cached = suggestionCache.get(value);
    if (cached) return cached;
    const request: Promise<CurrencySuggestion> = zodiosApi
        .suggest_currency_api_v1_utilities_currencies_suggest_get({queries: {value}})
        .then((answer) => ({canonical: answer.canonical, suggestion: answer.suggestion ?? null, candidates: [...(answer.candidates ?? [])]}))
        .catch((e: unknown) => {
            logLocalError('Failed to suggest a currency code:', e);
            suggestionCache.delete(value);
            return {canonical: false, suggestion: null, candidates: []};
        });
    suggestionCache.set(value, request);
    return request;
}
