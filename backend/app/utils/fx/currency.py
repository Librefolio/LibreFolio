"""
Currency utilities with multi-language support via Babel.

Provides normalization and listing of currencies with localized names and symbols.
Uses pycountry as source-of-truth for active ISO 4217 currencies.
Babel is used only for localized names, symbols, and territory→currency mapping.
"""

from functools import lru_cache
from typing import List

import pycountry
import structlog
from babel.core import get_global
from babel.numbers import get_currency_name, get_currency_symbol

from backend.app.utils.asset.geo import iso2_to_flag_emoji
from backend.app.utils.asset.translation import get_babel_locale

logger = structlog.get_logger(__name__)

# =============================================================================
# CURRENCY → FLAG EMOJI MAPPING
# =============================================================================

# Multi-country currency overrides (flag for the "representative" entity)
# These currencies are used by multiple territories; pycountry iterates alphabetically
# so a smaller territory (e.g., American Samoa) would win over the main country (US).
_CURRENCY_FLAG_OVERRIDES: dict[str, str] = {
    # Supranational currencies
    "EUR": "🇪🇺",  # European Union (not a single country)
    "XAF": "🌍",  # CFA franc BEAC — Central Africa (multi-country)
    "XOF": "🌍",  # CFA franc BCEAO — West Africa (multi-country)
    "XCD": "🌍",  # East Caribbean dollar (multi-country)
    "XPF": "🌍",  # CFP franc — French Pacific (multi-country)
    # Major currencies used by multiple territories (alphabetical first ≠ main country)
    "USD": "🇺🇸",  # United States (not American Samoa 🇦🇸)
    "INR": "🇮🇳",  # India (not Bhutan 🇧🇹)
    "NOK": "🇳🇴",  # Norway (not Bouvet Island 🇧🇻)
    "NZD": "🇳🇿",  # New Zealand (not Cook Islands 🇨🇰)
    "ZAR": "🇿🇦",  # South Africa (not Lesotho 🇱🇸)
}

# Currencies no country uses any more, with the country that issued them: the ones the FX providers' history holds (the
# ECB's reference rates since 1999). The map above takes only the currencies in use, so without this table they would
# lose their flag the day their country adopts the euro (BGN with Babel 2.19, Bulgaria in the euro since 1/1/2026).
# Written out: Babel's history cannot say which country a past currency belonged to (DEM was used last in Montenegro,
# FRF first in the French Southern Territories).
_HISTORICAL_CURRENCY_COUNTRY: dict[str, str] = {
    "BGN": "BG",  # Bulgarian lev, euro since 2026
    "HRK": "HR",  # Croatian kuna, euro since 2023
    "LTL": "LT",  # Lithuanian litas, euro since 2015
    "LVL": "LV",  # Latvian lats, euro since 2014
    "EEK": "EE",  # Estonian kroon, euro since 2011
    "SKK": "SK",  # Slovak koruna, euro since 2009
    "CYP": "CY",  # Cypriot pound, euro since 2008
    "MTL": "MT",  # Maltese lira, euro since 2008
    "SIT": "SI",  # Slovenian tolar, euro since 2007
    "ROL": "RO",  # Romanian leu before the 2005 redenomination (now RON)
    "TRL": "TR",  # Turkish lira before the 2005 redenomination (now TRY)
}


@lru_cache(maxsize=1)
def _build_currency_to_flag_map() -> dict[str, str]:
    """
    Build mapping: currency_code → flag_emoji.

    Uses Babel's territory_currencies data to find which country uses each currency
    as legal tender, then converts country ISO-2 → flag emoji.

    Multi-country currencies (EUR, XAF, etc.) use explicit overrides.
    Babel territory_currencies format: dict[territory_iso2] → list of tuples
    Each tuple: (currency_code, start_date_tuple, end_date_tuple_or_None, is_tender)
    Example: ('USD', (1792, 1, 1), None, True)
    - end=None means still active
    - tender=True means legal tender
    """
    currency_to_flag: dict[str, str] = {}

    # Start with overrides (they win over auto-detected)
    currency_to_flag.update(_CURRENCY_FLAG_OVERRIDES)

    # Get Babel's territory→currencies mapping
    territory_currencies = get_global("territory_currencies")

    # Iterate all countries from pycountry
    for country in pycountry.countries:
        iso2 = country.alpha_2
        entries = territory_currencies.get(iso2, [])

        for entry in entries:
            # entry is tuple: (code, start, end, tender)
            code, _start, end, tender = entry

            # Only current (end=None) and legal tender currencies
            if end is not None or not tender:
                continue

            # Don't override multi-country currencies already set
            if code not in currency_to_flag:
                currency_to_flag[code] = iso2_to_flag_emoji(iso2)

    # A currency no country uses any more keeps its country's flag: a pair of the past stays recognisable
    for code, iso2 in _HISTORICAL_CURRENCY_COUNTRY.items():
        currency_to_flag.setdefault(code, iso2_to_flag_emoji(iso2))

    return currency_to_flag


# =============================================================================
# CURRENCY → COUNTRY CODES MAPPING (for search by nation)
# =============================================================================


@lru_cache(maxsize=1)
def _build_currency_to_countries_map() -> dict[str, list[str]]:
    """
    Build mapping: currency_code → list of ISO-2 country codes that use it.

    Only includes active legal tender currencies (end=None, tender=True).
    Used to enable searching currencies by country name.
    """
    currency_to_countries: dict[str, list[str]] = {}
    territory_currencies = get_global("territory_currencies")

    for country in pycountry.countries:
        iso2 = country.alpha_2
        entries = territory_currencies.get(iso2, [])

        for entry in entries:
            code, _start, end, tender = entry
            if end is not None or not tender:
                continue
            if code not in currency_to_countries:
                currency_to_countries[code] = []
            currency_to_countries[code].append(iso2)

    return currency_to_countries


# Map of common currency symbols to possible ISO codes
SYMBOL_TO_ISO = {
    "$": ["USD", "CAD", "AUD", "NZD", "HKD", "SGD", "MXN", "ARS", "CLP", "COP"],
    "€": ["EUR"],
    "£": ["GBP"],
    "¥": ["JPY", "CNY"],
    "₹": ["INR"],
    "₽": ["RUB"],
    "₩": ["KRW"],
    "₺": ["TRY"],
    "₱": ["PHP"],
    "₴": ["UAH"],
    "₡": ["CRC"],
    "₦": ["NGN"],
    "₨": ["PKR", "LKR", "NPR"],
    "₫": ["VND"],
    "₪": ["ILS"],
    "₮": ["MNT"],
    "₵": ["GHS"],
    "₸": ["KZT"],
    "฿": ["THB"],
    "﷼": ["IRR", "OMR", "QAR", "SAR", "YER"],
    "Fr": ["CHF"],
    "kr": ["SEK", "NOK", "DKK", "ISK"],
    "zł": ["PLN"],
    "Ft": ["HUF"],
    "Kč": ["CZK"],
    "лв": ["BGN"],
    "lei": ["RON", "MDL"],
    "R": ["ZAR"],
    "R$": ["BRL"],
}


def normalize_currency(input_str: str, language: str = "en") -> dict:  # noqa: C901 — sequential ISO/symbol/name match attempts with early returns
    """
    Normalize currency input to ISO 4217 code(s).

    Accepts:
    - ISO code (USD, EUR, etc.)
    - Currency symbol ($, €, etc.)
    - Localized currency name (Dollar, Euro, etc.)

    Args:
        input_str: Currency identifier in any format
        language: Language for name matching (default: 'en')

    Returns:
        Dict with:
        - query: Original input
        - iso_codes: List of matching ISO codes
        - match_type: 'exact', 'symbol_ambiguous', 'multi-match', 'not_found'
        - error: Error message if any
    """
    if not input_str:
        return {
            "query": input_str,
            "iso_codes": [],
            "match_type": "not_found",
            "error": "Empty input",
        }

    input_clean = input_str.strip().upper()
    locale = get_babel_locale(language)

    # Try direct ISO code match — accept only **strict 3-letter alpha_3 codes**
    # validated against pycountry's active list.
    # NOTE: ``babel.numbers.get_currency_symbol`` echoes the input back for
    # unknown codes, so it cannot be used as a validator. Likewise
    # ``pycountry.currencies.lookup`` does fuzzy NAME matching ("SWISS FRANC"
    # → CHF) which would skip the dedicated symbol/name branches below.
    if len(input_clean) == 3 and input_clean.isalpha():
        is_iso = pycountry.currencies.get(alpha_3=input_clean) is not None
        if is_iso:
            return {
                "query": input_str,
                "iso_codes": [input_clean],
                "match_type": "exact",
                "error": None,
            }

    # Try symbol match
    if input_clean in SYMBOL_TO_ISO or input_str.strip() in SYMBOL_TO_ISO:
        symbol_key = input_clean if input_clean in SYMBOL_TO_ISO else input_str.strip()
        candidates = SYMBOL_TO_ISO[symbol_key]
        if len(candidates) == 1:
            return {
                "query": input_str,
                "iso_codes": candidates,
                "match_type": "exact",
                "error": None,
            }
        else:
            return {
                "query": input_str,
                "iso_codes": candidates,
                "match_type": "symbol_ambiguous",
                "error": f"Symbol '{input_str}' matches multiple currencies",
            }

    # Try name match (search all currencies)
    try:
        all_currencies = list(locale.currencies.keys())
        matches = []
        input_lower = input_str.lower()

        for code in all_currencies:
            try:
                name = get_currency_name(code, locale=locale)
                if name and input_lower in name.lower():
                    matches.append(code)
            except Exception:
                continue

        if len(matches) == 1:
            return {"query": input_str, "iso_codes": matches, "match_type": "exact", "error": None}
        elif len(matches) > 1:
            return {
                "query": input_str,
                "iso_codes": matches,
                "match_type": "multi-match",
                "error": f"Multiple currencies match '{input_str}'",
            }
    except Exception as e:
        logger.debug(f"Name search failed for '{input_str}'", error=str(e))

    return {
        "query": input_str,
        "iso_codes": [],
        "match_type": "not_found",
        "error": f"No currency found for '{input_str}'",
    }


def list_currencies(language: str = "en") -> List[dict]:
    """
    List all active currencies with localized names, symbols, flag emoji, country codes, and country names.

    Source-of-truth: pycountry (only active ISO 4217 currencies).
    Babel is used only for localized names, symbols, and country name translations.

    Args:
        language: ISO 639-1 language code (default: 'en')

    Returns:
        List of dicts with 'code', 'name', 'symbol', 'flag_emoji', 'country_codes', 'country_names'
    """
    locale = get_babel_locale(language)
    en_locale = get_babel_locale("en")  # Universal symbols ($, £, ¥) regardless of UI language
    flag_map = _build_currency_to_flag_map()
    countries_map = _build_currency_to_countries_map()
    currencies = []

    # Pre-build localized territory names from Babel
    territory_names = locale.territories  # dict: ISO-2 → localized name

    # 1. Active ISO 4217 currencies from pycountry (source-of-truth)
    for currency in sorted(pycountry.currencies, key=lambda c: c.alpha_3):
        code = currency.alpha_3
        try:
            name = get_currency_name(code, locale=locale) or currency.name
            symbol = get_currency_symbol(code, locale=en_locale) or code
        except Exception:
            name = currency.name
            symbol = code

        country_codes = sorted(countries_map.get(code, []))
        # Resolve localized country names via Babel territories
        country_names = []
        for cc in country_codes:
            localized = territory_names.get(cc)
            if localized:
                country_names.append(localized)
            else:
                # Fallback to pycountry English name
                country = pycountry.countries.get(alpha_2=cc)
                country_names.append(country.name if country else cc)

        currencies.append(
            {
                "code": code,
                "name": name,
                "symbol": symbol,
                "flag_emoji": flag_map.get(code, "🏳️"),
                "country_codes": country_codes,
                "country_names": country_names,
            }
        )

    return currencies
