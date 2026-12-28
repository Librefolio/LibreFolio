"""
External service tests: FX providers, asset providers, BRIM providers.
Includes provider discovery for dynamic CLI help.
"""

import re

from . import _common
from ._common import (
    PROJECT_ROOT,
    _build_pytest_cmd,
    _get_category_tests_for_all,
    _run_test_suite,
    add_test,
    make_category,
    print_info,
    print_section,
    print_warning,
    run_command,
)

# ── Provider discovery for dynamic CLI help & filtering ─────────────────

_PROVIDER_CODE_RE = re.compile(
    r'def\s+provider_code\s*\(self\).*?\n\s+(?:"""[^"]*"""\n\s+)?return\s+["\']([^"\']+)["\']',
    re.MULTILINE,
)

_CODE_RE = re.compile(
    r'def\s+code\s*\(self\).*?\n\s+return\s+["\']([^"\']+)["\']',
    re.MULTILINE,
)

_PROVIDER_FOLDERS = {
    "asset": "asset_source_providers",
    "fx": "fx_providers",
    "brim": "brim_providers",
}


def _discover_provider_codes(registry_type: str) -> list[str]:
    """Discover provider codes by scanning source files with regex."""
    folder_name = _PROVIDER_FOLDERS.get(registry_type)
    if not folder_name:
        return []

    target_dir = PROJECT_ROOT / "backend" / "app" / "services" / folder_name
    if not target_dir.exists():
        return []

    codes: list[str] = []
    # A plugin is a folder: its code is in ``<name>/plugin.py`` (helpers are ``_*.py`` beside it, never scanned).
    for py in target_dir.glob("*/plugin.py"):
        try:
            text = py.read_text(encoding="utf-8")
            match = _PROVIDER_CODE_RE.search(text)
            if not match:
                match = _CODE_RE.search(text)
            if match:
                codes.append(match.group(1))
        except Exception:
            continue
    return sorted(codes)


# Cache at module level (discovered once per run)
_ASSET_PROVIDER_CODES: list[str] | None = None
_FX_PROVIDER_CODES: list[str] | None = None
_BRIM_PROVIDER_CODES: list[str] | None = None


def get_asset_provider_codes() -> list[str]:
    """Get available asset provider codes (cached)."""
    global _ASSET_PROVIDER_CODES
    if _ASSET_PROVIDER_CODES is None:
        _ASSET_PROVIDER_CODES = _discover_provider_codes("asset")
    return _ASSET_PROVIDER_CODES


def get_fx_provider_codes() -> list[str]:
    """Get available FX provider codes (cached)."""
    global _FX_PROVIDER_CODES
    if _FX_PROVIDER_CODES is None:
        _FX_PROVIDER_CODES = _discover_provider_codes("fx")
    return _FX_PROVIDER_CODES


def get_brim_provider_codes() -> list[str]:
    """Get available BRIM provider codes (cached)."""
    global _BRIM_PROVIDER_CODES
    if _BRIM_PROVIDER_CODES is None:
        _BRIM_PROVIDER_CODES = _discover_provider_codes("brim")
    return _BRIM_PROVIDER_CODES


def _build_provider_filter_expr(providers: list[str] | None, exclude_providers: list[str] | None) -> str | None:
    """Build a pytest -k expression to include/exclude providers."""
    if providers:
        return " or ".join(providers)
    elif exclude_providers:
        return " and ".join(f"not {p}" for p in exclude_providers)
    return None


def _get_external_extra_args() -> list[tuple]:
    """Generate --providers / --exclude-providers argparse arguments."""
    asset_codes = get_asset_provider_codes()
    fx_codes = get_fx_provider_codes()
    brim_codes = get_brim_provider_codes()
    provider_help = "Only test these provider(s). " f"Asset: {', '.join(asset_codes) or '(none)'}. " f"FX: {', '.join(fx_codes) or '(none)'}. " f"BRIM: {', '.join(brim_codes) or '(none)'}. " "If omitted, ALL providers are tested."
    exclude_help = "Exclude these provider(s) from testing. " f"Asset: {', '.join(asset_codes) or '(none)'}. " f"FX: {', '.join(fx_codes) or '(none)'}. " f"BRIM: {', '.join(brim_codes) or '(none)'}."
    return [
        (
            "--providers",
            {
                "nargs": "+",
                "dest": "providers",
                "metavar": "CODE",
                "help": provider_help,
                "default": None,
            },
        ),
        (
            "--exclude-providers",
            {
                "nargs": "+",
                "dest": "exclude_providers",
                "metavar": "CODE",
                "help": exclude_help,
                "default": None,
            },
        ),
    ]


# ── Test functions ──────────────────────────────────────────────────────


def external_fx_providers(verbose: bool = False, test_names: list = None, providers: list = None, exclude_providers: list = None) -> bool:
    """Run FX providers external tests (network-dependent)."""
    print_section("External: FX Providers Tests (including multi-unit)")
    print_info("Testing: All registered FX providers (ECB, FED, BOE, etc.)")
    print_info("Tests: Metadata, currencies, rate fetching, normalization, multi-unit handling")
    print_info("Note: Multi-unit tests auto-skip for providers without multi-unit support")
    print_warning("Requires internet connection")
    print_warning("May be slow due to API rate limiting")

    if providers:
        print_info(f"🔍 Filter: ONLY providers → {', '.join(providers)}")
    if exclude_providers:
        print_info(f"🚫 Filter: EXCLUDING providers → {', '.join(exclude_providers)}")

    effective_names = list(test_names) if test_names else []
    provider_expr = _build_provider_filter_expr(providers, exclude_providers)
    if provider_expr:
        effective_names.append(provider_expr)

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_fx_providers.py", effective_names or None)
    return run_command(cmd, "FX providers external tests", verbose=verbose)


def external_asset_providers(verbose: bool = False, test_names: list = None, providers: list = None, exclude_providers: list = None) -> bool:
    """Test all registered asset pricing providers."""
    print_section("External: Asset Providers Tests")
    print_info("Testing: All registered asset pricing providers")
    print_info("Tests: Metadata, current value, historical data, search, error handling")
    print_warning("Requires internet connection")
    print_warning("May be slow due to API rate limiting")

    if providers:
        print_info(f"🔍 Filter: ONLY providers → {', '.join(providers)}")
    if exclude_providers:
        print_info(f"🚫 Filter: EXCLUDING providers → {', '.join(exclude_providers)}")

    effective_names = list(test_names) if test_names else []
    provider_expr = _build_provider_filter_expr(providers, exclude_providers)
    if provider_expr:
        effective_names.append(provider_expr)

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_asset_providers.py", effective_names or None)
    return run_command(cmd, "Asset providers tests", verbose=verbose)


def external_justetf_multicurrency(verbose: bool = False, test_names: list = None) -> bool:
    """Test JustETF multi-currency support (EUR/USD/CHF/GBP)."""
    print_section("External: JustETF Multi-Currency Tests")
    print_info("Testing: JustETF provider with all 4 supported currencies")
    print_info("Tests: Current price (EUR-only), history (all 4), search (4× results), params validation")
    print_warning("Requires internet connection")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_justetf_multicurrency.py", test_names or None)
    return run_command(cmd, "JustETF multi-currency tests", verbose=verbose)


def external_enrichers(verbose: bool = False, test_names: list = None) -> bool:
    """Test every real enricher against its source: its test_cases recognized and read, a not-found case, search (plan 68 §C)."""
    print_section("External: Enrichers Tests")
    print_info("Testing: every non-test-only enricher of EnricherRegistry (backend/app/services/enricher_providers/)")
    print_info("Tests: recognize and read of each test case (values declared, stored forms), not found, search")
    print_warning("Requires internet connection")
    # -s: the values each read gives are printed, so the log shows what the source answered today
    cmd = [*_build_pytest_cmd("backend/test_scripts/test_external/test_enrichers.py", test_names or None), "-s"]
    return run_command(cmd, "Enrichers external tests", verbose=verbose)


def external_brim_providers(verbose: bool = False, test_names: list = None, providers: list = None, exclude_providers: list = None) -> bool:
    """Test BRIM providers."""
    print_section("External: BRIM Providers Tests")
    print_info("Testing: Broker Report Import Manager (BRIM) plugins")
    print_info("Tests: Plugin discovery, file parsing, auto-detection, sample coverage")
    print_info("Brokers: Directa, DEGIRO, Trading212, IBKR, eToro, Revolut, Schwab, etc.")

    if providers:
        print_info(f"🔍 Filter: ONLY providers → {', '.join(providers)}")
    if exclude_providers:
        print_info(f"🚫 Filter: EXCLUDING providers → {', '.join(exclude_providers)}")

    effective_names = list(test_names) if test_names else []
    provider_expr = _build_provider_filter_expr(providers, exclude_providers)
    if provider_expr:
        effective_names.append(provider_expr)

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_providers.py", effective_names or None)
    return run_command(cmd, "BRIM providers tests", verbose=verbose)


def external_brim_danske_bank(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Danske Bank report-set plugin (custody XLSX + cash CSV)."""
    print_section("External: BRIM Danske Bank Report-Set Tests")
    print_info("Testing: broker_danske_bank — recognition, reading, classification, rule M, pairing")
    print_info("Tests: zones and outcomes, truth points, combined format, parse of the combined file, sample facts")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_danske_bank.py", test_names or None)
    return run_command(cmd, "BRIM Danske Bank tests", verbose=verbose)


def external_brim_credit_agricole(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Crédit Agricole report-set modules (rows, classes, rule M, pairs, balances)."""
    print_section("External: BRIM Crédit Agricole Report-Set Tests")
    print_info("Testing: broker_credit_agricole — rows, testata, classes, rule M, pairing, balances, truth points")
    print_info("Tests: reading, roles, describe member/set, outcomes, holes and gaps, in-flight cash, opening positions, zones")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_credit_agricole.py", test_names or None)
    return run_command(cmd, "BRIM Crédit Agricole tests", verbose=verbose)


def external_brim_degiro(verbose: bool = False, test_names: list = None) -> bool:
    """Test the DEGIRO plugin (Account Statement by position, any language)."""
    print_section("External: BRIM DEGIRO Tests")
    print_info("Testing: broker_degiro — recognition, reading by position, types, FX pairs, numbers, messages")
    print_info("Tests: Dutch and English samples row by row, orders list, warnings with evidence")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_degiro.py", test_names or None)
    return run_command(cmd, "BRIM DEGIRO tests", verbose=verbose)


def external_brim_traderepublic(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Trade Republic plugin (the Transaction export in both shapes, and the Dutch CSV)."""
    print_section("External: BRIM Trade Republic Tests")
    print_info("Testing: broker_traderepublic — recognition by required columns, the date column, legs read verbatim, notices")
    print_info("Tests: clean and Excel samples row by row, ; variant, tax refunds, unsettled rows, rows not recognised or unreadable, assets")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_traderepublic.py", test_names or None)
    return run_command(cmd, "BRIM Trade Republic tests", verbose=verbose)


def external_brim_fineco(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Fineco plugin's linked charges (project 66, wave P2a); the rest of Fineco is in brim-providers."""
    print_section("External: BRIM Fineco Tests")
    print_info("Testing: broker_fineco — each commission names the trade of its row (also across currencies), the previous version's snapshot, the reimport")
    print_info("Tests: the four samples (Variant B links, Variant A has no charge), structure, only names change, reimport adds nothing, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_fineco.py", test_names or None)
    return run_command(cmd, "BRIM Fineco tests", verbose=verbose)


def external_brim_directa(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Directa plugin's linked charges (project 66, lot P3); the rest of Directa is in brim-providers."""
    print_section("External: BRIM Directa Tests")
    print_info("Testing: broker_directa — commissions, «Rit. etf» and Tobin tax by order reference, withholdings by date and ISIN, «Rit.provento etf» as a TAX")
    print_info("Tests: the sample and invented rows, one candidate only, order kept, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_directa.py", test_names or None)
    return run_command(cmd, "BRIM Directa tests", verbose=verbose)


def external_brim_cointracking(verbose: bool = False, test_names: list = None) -> bool:
    """Test the CoinTracking plugin's linked charges (project 66, lot P4a); the rest of CoinTracking is in brim-providers."""
    print_section("External: BRIM CoinTracking Tests")
    print_info("Testing: broker_cointracking — a fee or a tax linked to the booking of its own row")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_cointracking.py", test_names or None)
    return run_command(cmd, "BRIM CoinTracking tests", verbose=verbose)


def external_brim_delta(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Delta plugin's linked charges (project 66, lot P4a); the rest of Delta is in brim-providers."""
    print_section("External: BRIM Delta Tests")
    print_info("Testing: broker_delta — a fee or a tax linked to the booking of its own row")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_delta.py", test_names or None)
    return run_command(cmd, "BRIM Delta tests", verbose=verbose)


def external_brim_relai(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Relai plugin's linked charges (project 66, lot P4a); the rest of Relai is in brim-providers."""
    print_section("External: BRIM Relai Tests")
    print_info("Testing: broker_relai — a fee or a tax linked to the booking of its own row")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_relai.py", test_names or None)
    return run_command(cmd, "BRIM Relai tests", verbose=verbose)


def external_brim_investimental(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Investimental plugin's linked charges (project 66, lot P4a); the rest of Investimental is in brim-providers."""
    print_section("External: BRIM Investimental Tests")
    print_info("Testing: broker_investimental — a fee or a tax linked to the booking of its own row")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_investimental.py", test_names or None)
    return run_command(cmd, "BRIM Investimental tests", verbose=verbose)


def external_brim_ibkr(verbose: bool = False, test_names: list = None) -> bool:
    """Test the IBKR plugin's linked charges (project 66, lot P4a); the rest of IBKR is in brim-providers."""
    print_section("External: BRIM IBKR Tests")
    print_info("Testing: broker_ibkr — a fee or a tax linked to the booking of its own row")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_ibkr.py", test_names or None)
    return run_command(cmd, "BRIM IBKR tests", verbose=verbose)


def external_brim_parqet(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Parqet plugin's linked charges (project 66, lot P4a); the rest of Parqet is in brim-providers."""
    print_section("External: BRIM Parqet Tests")
    print_info("Testing: broker_parqet — a fee or a tax linked to the booking of its own row")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_parqet.py", test_names or None)
    return run_command(cmd, "BRIM Parqet tests", verbose=verbose)


def external_brim_generic_csv(verbose: bool = False, test_names: list = None) -> bool:
    """Test the generic CSV plugin's linked charges (1.2.0: fee, tax, ref, parent_ref); the rest of it is in brim-providers."""
    print_section("External: BRIM Generic CSV Tests")
    print_info("Testing: broker_generic_csv — fee and tax columns, and fee or tax rows naming their operation by ref")
    print_info("Tests: the guide examples, free charges by rule and their notices, todos, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_generic_csv.py", test_names or None)
    return run_command(cmd, "BRIM generic CSV tests", verbose=verbose)


def external_brim_etoro(verbose: bool = False, test_names: list = None) -> bool:
    """Test the eToro plugin's linked charges (1.5.0, the Position ID column); the rest of eToro is in brim-providers."""
    print_section("External: BRIM eToro Tests")
    print_info("Testing: broker_etoro — a fee or a tax linked to the Open Position of its Position ID")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_etoro.py", test_names or None)
    return run_command(cmd, "BRIM eToro tests", verbose=verbose)


def external_brim_trading212(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Trading 212 plugin's linked charges (project 66, lot P4a); the rest of Trading 212 is in brim-providers."""
    print_section("External: BRIM Trading 212 Tests")
    print_info("Testing: broker_trading212 — a fee or a tax linked to the booking of its own row")
    print_info("Tests: the sample and invented rows, free charges by rule, snapshot of the previous version, reimport, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_trading212.py", test_names or None)
    return run_command(cmd, "BRIM Trading 212 tests", verbose=verbose)


def external_brim_revolut(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Revolut plugin's linked charges (project 66, lot P4a) and Revolut X (#90); the rest of Revolut is in brim-providers."""
    print_section("External: BRIM Revolut Tests")
    print_info("Testing: broker_revolut — a fee or a tax linked to the booking of its own row; Revolut X (1.5.0): dates, staking rewards, Stake/Unstake and near-midnight info notes")
    print_info("Tests: the samples and invented rows, free charges by rule, snapshot of the previous version (plus the added rewards), reimport, version, both date styles, the info notes and their wording")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_revolut.py", test_names or None)
    return run_command(cmd, "BRIM Revolut tests", verbose=verbose)


def external_brim_bitvavo(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Bitvavo plugin's fees: counted once, linked to their operation; the rest of Bitvavo is elsewhere."""
    print_section("External: BRIM Bitvavo Tests")
    print_info("Testing: broker_bitvavo — the operation's cash without the fee, the FEE linked to the operation of its row")
    print_info("Tests: the sample and invented rows, sign and rounding guards, free charges, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_bitvavo.py", test_names or None)
    return run_command(cmd, "BRIM Bitvavo tests", verbose=verbose)


def external_brim_coinbase(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Coinbase plugin's fees: counted once, linked to their operation; the rest of Coinbase is elsewhere."""
    print_section("External: BRIM Coinbase Tests")
    print_info("Testing: broker_coinbase — the operation's cash without the fee, the FEE linked to the operation of its row")
    print_info("Tests: the sample and invented rows, sign and rounding guards, free charges, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_coinbase.py", test_names or None)
    return run_command(cmd, "BRIM Coinbase tests", verbose=verbose)


def external_brim_schwab(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Schwab plugin's fees: counted once, linked to their operation; the rest of Schwab is elsewhere."""
    print_section("External: BRIM Schwab Tests")
    print_info("Testing: broker_schwab — the operation's cash without the fee, the FEE linked to the operation of its row")
    print_info("Tests: the sample and invented rows, sign and rounding guards, free charges, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_schwab.py", test_names or None)
    return run_command(cmd, "BRIM Schwab tests", verbose=verbose)


def external_brim_avanza(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Avanza plugin's charges: the courtage is a FEE linked to its operation; the rest of Avanza is elsewhere."""
    print_section("External: BRIM Avanza Tests")
    print_info("Testing: broker_avanza — the operation's cash without the courtage, the linked FEE")
    print_info("Tests: the sample and invented rows, guards, links, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_avanza.py", test_names or None)
    return run_command(cmd, "BRIM Avanza tests", verbose=verbose)


def external_brim_swissquote(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Swissquote plugin's charges: the costs are a FEE linked to their operation; the rest of Swissquote is elsewhere."""
    print_section("External: BRIM Swissquote Tests")
    print_info("Testing: broker_swissquote — the operation's cash without the costs, the linked FEE")
    print_info("Tests: the sample and invented rows, guards, links, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_swissquote.py", test_names or None)
    return run_command(cmd, "BRIM Swissquote tests", verbose=verbose)


def external_brim_bux(verbose: bool = False, test_names: list = None) -> bool:
    """Test the BUX plugin's charges: a dividend's tax is a TAX linked to it; the rest of BUX is elsewhere."""
    print_section("External: BRIM BUX Tests")
    print_info("Testing: broker_bux — the gross dividend and its linked TAX")
    print_info("Tests: the sample and invented rows, guards, links, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_bux.py", test_names or None)
    return run_command(cmd, "BRIM BUX tests", verbose=verbose)


def external_brim_freetrade(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Freetrade plugin's charges: a dividend's withheld tax is a TAX linked to it; the rest of Freetrade is elsewhere."""
    print_section("External: BRIM Freetrade Tests")
    print_info("Testing: broker_freetrade — the gross dividend and its linked TAX")
    print_info("Tests: the sample and invented rows, guards, links, version")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_freetrade.py", test_names or None)
    return run_command(cmd, "BRIM Freetrade tests", verbose=verbose)


def external_brim_deblock(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Deblock plugin (1.0.0): its crypto transactions CSV export; the parametrized contract is in brim-providers."""
    print_section("External: BRIM Deblock Tests")
    print_info("Testing: broker_deblock — crypto deposits (ADJUSTMENT) and onramps (BUY with linked FEEs)")
    print_info("Tests: detection, the sample, deposits, onramps and their fees, rows not recognized, unreadable rows, the day in the export's zone, blank lines")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_deblock.py", test_names or None)
    return run_command(cmd, "BRIM Deblock tests", verbose=verbose)


def external_brim_scalable(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Scalable Capital plugins (broker account and overnight account)."""
    print_section("External: BRIM Scalable Capital Tests")
    print_info("Testing: broker_scalable and broker_scalable_deposit — recognition by header, refusals with a code, mapping, legs, notices")
    print_info("Tests: PRIME and exporter samples row by row, mirrored internal transfers, synthetic edge cases")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_scalable.py", test_names or None)
    return run_command(cmd, "BRIM Scalable Capital tests", verbose=verbose)


def external_brim_xtb(verbose: bool = False, test_names: list = None) -> bool:
    """Test the XTB plugin: the History report workbook, the only format it reads since 2.0.0 (lane 83)."""
    print_section("External: BRIM XTB Tests")
    print_info("Testing: broker_xtb — the History report workbook (.xlsx)")
    print_info("Tests: samples, account currency, sub-account transfers, partial fills, rows left out, positions outside the period")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_xtb.py", test_names or None)
    return run_command(cmd, "BRIM XTB tests", verbose=verbose)


def external_brim_row_skips(verbose: bool = False, test_names: list = None) -> bool:
    """Test the rows BRIM plugins leave out: known quietly, unknown loudly (W-B86)."""
    print_section("External: BRIM Row Skips Tests")
    print_info("Testing: the shared RowSkips helper, the rows each stable plugin leaves out, the contract over every registered plugin, the catalogue keys")
    print_info("Tests: one file per case (a sample plus one row), report_issue, silent rows, versions, samples, plugin classification")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_row_skips.py", test_names or None)
    return run_command(cmd, "BRIM row skips tests", verbose=verbose)


def external_brim_row_notices(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the warnings of a converted BRIM plugin carry a stable code and their values (io.coded)."""
    print_section("External: BRIM Row Notices Tests")
    print_info("Testing: the coded warnings of the converted plugins (avanza, bux, disnat): code, context and the English fallback text")
    print_info("Tests: one file per skip situation parsed by the real plugin; an AST gate over every broker plugin (one code, one context, one wording)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_row_notices.py", test_names or None)
    return run_command(cmd, "BRIM row notices tests", verbose=verbose)


def external_brim_beta_importers(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a beta BRIM plugin leaves out the rows it cannot import safely with a notice that invites an issue (lot L10)."""
    print_section("External: BRIM Beta Importers Tests")
    print_info("Testing: BRIMProvider.is_beta, the beta mark set by parse_file, Avanza / Bux / Disnat rows grouped through RowSkips, the beta issue form")
    print_info("Tests: the 21 beta plugins against the cards of the import page; real and stub plugins through parse_file; the YAML issue form")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_beta_importers.py", test_names or None)
    return run_command(cmd, "BRIM beta importers tests", verbose=verbose)


def external_brim_values_rounded(verbose: bool = False, test_names: list = None) -> bool:
    """Test that an import rounds a value with more than 15 significant digits to the 15th and says so (lot DF-8c)."""
    print_section("External: BRIM Values Rounded Tests")
    print_info("Testing: parsing._round_significant_values, run by parse_file after the plugin: quantity, cash and cost basis rounded half to even, one notice values_rounded")
    print_info("Tests: prepared outputs through a stub plugin; every sample report of every plugin gets no notice (Bitvavo's two long withdrawals named); one Avanza file end to end")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_values_rounded.py", test_names or None)
    return run_command(cmd, "BRIM values rounded tests", verbose=verbose)


def external_brim_operation_date(verbose: bool = False, test_names: list = None) -> bool:
    """Test that BRIM plugins record the operation date, never the value / settlement date (W-B88)."""
    print_section("External: BRIM Operation Date Tests")
    print_info("Testing: the transaction date is the day of the operation, not the value / settlement date")
    print_info("Tests: rows whose two dates differ, per plugin; the Disnat settlement-date fallback for rows with no trade date")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_operation_date.py", test_names or None)
    return run_command(cmd, "BRIM operation date tests", verbose=verbose)


def external_brim_economic_rows(verbose: bool = False, test_names: list = None) -> bool:
    """Test that eToro, Swissquote, Revolut and Trading 212 import the rows with an economic effect they used to leave out (W-B87)."""
    print_section("External: BRIM Economic Rows Tests")
    print_info("Testing: overnight fees, SDRT, forex pairs and stock splits become transactions; the rows that cannot are still listed")
    print_info("Tests: eToro FEE and TAX, Swissquote FX_CONVERSION pairs, Revolut and Trading 212 ADJUSTMENT with a possible_split todo")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_economic_rows.py", test_names or None)
    return run_command(cmd, "BRIM economic rows tests", verbose=verbose)


def external_brim_date_order(verbose: bool = False, test_names: list = None) -> bool:
    """Test the generic CSV plugin's date_order field: parity with the old behaviour, month_first, the declaration (CP12, W5-8)."""
    print_section("External: BRIM Date Order Tests")
    print_info("Testing: broker_generic_csv parse_date(value, order), the date_order setting and its declaration")
    print_info("Tests: day_first is the old behaviour bit for bit, month_first mirrors the slash, dash and dot dates, the plugin declares the field")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_date_order.py", test_names or None)
    return run_command(cmd, "BRIM date order tests", verbose=verbose)


def external_brim_rewards(verbose: bool = False, test_names: list = None) -> bool:
    """Test rewards in kind imported as REWARD by Coinbase, Crypto.com, Freetrade and the generic CSV (project 79, STK-4a), Bitvavo and CoinTracking (STK-4b)."""
    print_section("External: BRIM Rewards Tests")
    print_info("Testing: reward_unit_value and reward_value_todo, the REWARD rows of four plugins (1.1.0), their value on receipt; Bitvavo 1.1.0 and CoinTracking 1.2.0 staking rewards (STK-4b)")
    print_info("Tests: type, units, no cash, per-unit value and currency, the reward_value todo, rows not imported with a warning, samples")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_rewards.py", test_names or None)
    return run_command(cmd, "BRIM rewards tests", verbose=verbose)


def external_brim_number_parsing(verbose: bool = False, test_names: list = None) -> bool:
    """Test what each BRIM plugin's text-to-Decimal parser reads."""
    print_section("External: BRIM Number Parsing Tests")
    print_info("Testing: the number parser of each BRIM plugin and the shared ones: lone separator per broker, symbols, spaces, signs, empty and non-finite")
    print_info("Tests: today's reading of each parser; with both ',' and '.', the last one is the decimal mark")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_number_parsing.py", test_names or None)
    return run_command(cmd, "BRIM number parsing tests", verbose=verbose)


def external_brim_date_parsing(verbose: bool = False, test_names: list = None) -> bool:
    """Test what each BRIM plugin's text-to-date parser reads."""
    print_section("External: BRIM Date Parsing Tests")
    print_info("Testing: the date parser of each BRIM plugin and the shared ones: accepted formats, pre-processing, spaces, empty, refused formats, impossible dates")
    print_info("Tests: today's reading of each parser, result type included")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_date_parsing.py", test_names or None)
    return run_command(cmd, "BRIM date parsing tests", verbose=verbose)


def external_brim_shared_helpers(verbose: bool = False, test_names: list = None) -> bool:
    """Test the helpers several BRIM plugins share: file recognition, row type rules, coin IDs, combined files."""
    print_section("External: BRIM Shared Helpers Tests")
    print_info("Testing: first_line_has, header_has, the cash sign and asset rules of a row type, crypto_asset_id, the order and reading of a combined file")
    print_info("Tests: the shared behaviour, and the labels the can_parse of each of 15 plugins asks for")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_shared_helpers.py", test_names or None)
    return run_command(cmd, "BRIM shared helpers tests", verbose=verbose)


def external_brim_rabobank(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Rabobank plugin's signs and its dividend tax."""
    print_section("External: BRIM Rabobank Tests")
    print_info("Testing: broker_rabobank — signs and its dividend tax")
    print_info("Tests: A sign the type does not explain leaves the row out, the file's sign kept, interest charged as a FEE, Dividendbelasting linked to the one dividend of its day and ISIN")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_rabobank.py", test_names or None)
    return run_command(cmd, "BRIM Rabobank tests", verbose=verbose)


def external_brim_saxo(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Saxo plugin's signs."""
    print_section("External: BRIM Saxo Tests")
    print_info("Testing: broker_saxo — signs")
    print_info("Tests: A sign the type does not explain leaves the row out, the file's sign kept")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_saxo.py", test_names or None)
    return run_command(cmd, "BRIM Saxo tests", verbose=verbose)


def external_brim_rare_rows(verbose: bool = False, test_names: list = None) -> bool:
    """Test the rare rows of five beta plugins: the ``*-rare-rows.csv`` samples of Bitvavo, CoinTracking, Delta, Rabobank and Saxo."""
    print_section("External: BRIM Rare Rows Tests")
    print_info("Testing: broker_bitvavo, broker_cointracking, broker_delta, broker_rabobank, broker_saxo on their *-rare-rows.csv sample")
    print_info("Tests: each transaction, the linked and the free charges, the rows left out with their reason, the blank rows passed over in silence")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_rare_rows.py", test_names or None)
    return run_command(cmd, "BRIM rare rows tests", verbose=verbose)


def external_brim_broken_rows(verbose: bool = False, test_names: list = None) -> bool:
    """Test that one broken row never stops the rest of the file, in Bitvavo, CoinTracking, Delta, Rabobank and Saxo."""
    print_section("External: BRIM Broken Rows Tests")
    print_info("Testing: broker_bitvavo, broker_cointracking, broker_delta, broker_rabobank, broker_saxo on a file with one row they cannot read")
    print_info("Tests: a row shorter than the header, a NaN in each cell the plugin reads, a currency that is none; the rows beside it imported")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_broken_rows.py", test_names or None)
    return run_command(cmd, "BRIM broken rows tests", verbose=verbose)


def external_brim_unknown_currencies(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a row in a currency code that does not exist never refuses the whole file, in seventeen BRIM plugins."""
    print_section("External: BRIM Unknown Currencies Tests")
    print_info("Testing: Avanza, BUX, Coinbase, Crypto.com, Directa, Disnat, eToro, Fineco, Freetrade, IBKR, Intesa, Parqet, Relai, Revolut, Swissquote, Trade Republic, Trading 212")
    print_info("Tests: the row is listed whole with the code, the rows beside it are imported; a code no money of the row uses changes nothing")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_unknown_currencies.py", test_names or None)
    return run_command(cmd, "BRIM unknown currencies tests", verbose=verbose)


def external_brim_unreadable_charges(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a fee or a tax the importer cannot read is never lost in silence, in sixteen BRIM plugins."""
    print_section("External: BRIM Unreadable Charges Tests")
    print_info("Testing: Avanza, BUX, Coinbase, eToro, Fineco, Freetrade, IBKR, Intesa, Parqet, Relai, Revolut, Scalable (both), Schwab, Swissquote, Trade Republic, Trading 212")
    print_info("Tests: the row is listed whole when the charge is money of its own, imported with a charge_unreadable notice when the amount holds it")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_unreadable_charges.py", test_names or None)
    return run_command(cmd, "BRIM unreadable charges tests", verbose=verbose)


def external_brim_solana(verbose: bool = False, test_names: list = None) -> bool:
    """Test that SOL is Solana, not the old Peruvian sol, in Bitvavo, CoinTracking, Crypto.com and Delta."""
    print_section("External: BRIM Solana Tests")
    print_info("Testing: broker_bitvavo, broker_cointracking, broker_cryptocom, broker_delta on rows in SOL, beside the same rows in ETH")
    print_info("Tests: a trade, a deposit, a withdrawal, a reward and a fee in SOL move units of the coin, never cash; a coin paid in SOL is a swap")

    cmd = _build_pytest_cmd("backend/test_scripts/test_external/test_brim_solana.py", test_names or None)
    return run_command(cmd, "BRIM Solana tests", verbose=verbose)


def external_all(verbose: bool = False, providers: list = None, exclude_providers: list = None) -> bool:
    """Run all external tests (network-dependent)."""
    return _run_test_suite(
        suite_name="External Tests",
        tests=_get_category_tests_for_all("external", verbose, providers=providers, exclude_providers=exclude_providers),
        verbose=verbose,
        info_msgs=[
            "Testing external provider integrations",
            "⚠️  WARNING: Requires internet connection for FX/Asset providers",
            "⚠️  WARNING: May be slow",
        ],
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all external test entries."""
    cat = make_category(
        help_text="External service integration tests (no backend server)",
        description="""
External Services Tests

These tests verify external API integrations:
  • No backend server required
  • Tests network calls to external APIs
  • May be slow or fail if external services are down
""",
    )
    add_test(cat, "fx-providers", external_fx_providers, name="FX Providers", desc="Test FX rate providers (ECB, FED, BOE, SNB)", prereq="Internet connection", tests="ECB, FED, BOE, SNB API calls")
    add_test(cat, "asset-providers", external_asset_providers, name="Asset Providers", desc="Test asset pricing providers", prereq="Internet connection", tests="yfinance, cssscraper, etc.")
    # PURE: no database, no server; network calls to each enricher's own source (justETF today), paced by the plugin
    add_test(
        cat,
        "enrichers",
        external_enrichers,
        name="Enrichers",
        desc="Plan 68 §C: every real enricher's test_cases recognized and read (OK, declared voices, every value passing the catalogue; an ETF has ter, fund_provider, distribution_policy), a well-formed unknown identifier not found, a search for MSCI World bound by ISIN; a 429 fails with its reason",
        prereq="Internet connection",
        tests="justETF: SWDA (ETF), iShares Physical Gold (COMMODITY), Enel not found, search",
        isolation="pure",
    )
    add_test(cat, "justetf-multicurrency", external_justetf_multicurrency, name="JustETF Multi-Currency", desc="Test JustETF provider with EUR/USD/CHF/GBP currencies", prereq="Internet connection", tests="Current price, history, search, params validation")
    add_test(cat, "brim-providers", external_brim_providers, name="BRIM Providers", desc="Test broker report import plugins", prereq="Sample files in test fixtures", tests="Plugin discovery, file parsing, auto-detection")
    add_test(cat, "brim-danske-bank", external_brim_danske_bank, name="BRIM Danske Bank", desc="Test the Danske Bank report-set plugin", prereq="Sample files in test fixtures", tests="Roles, combine (zones, pairing, truth points), parse of the combined file")
    add_test(
        cat,
        "brim-credit-agricole",
        external_brim_credit_agricole,
        name="BRIM Crédit Agricole",
        desc="Test the Crédit Agricole report-set modules",
        prereq="None (synthetic files)",
        tests="Rows and testata, roles, rule M, classes, pairing, balances, holes, truth points, in-flight cash",
        isolation="pure",
    )
    add_test(cat, "brim-degiro", external_brim_degiro, name="BRIM DEGIRO", desc="Test the DEGIRO plugin", prereq="Sample files in test fixtures", tests="Recognition, reading by position, types, FX pairs, numbers, messages, orders list")
    add_test(
        cat,
        "brim-traderepublic",
        external_brim_traderepublic,
        name="BRIM Trade Republic",
        desc="Test the Trade Republic plugin (Transaction export, also re-saved by Excel, and the Dutch CSV)",
        prereq="Sample files in test fixtures",
        tests="Recognition, both shapes and ; identical, sample row by row, date column, tax refund, unsettled rows, duplicates, rows left out, assets, linked charges",
        isolation="pure",
    )
    add_test(
        cat,
        "brim-fineco",
        external_brim_fineco,
        name="BRIM Fineco",
        desc="Test the Fineco plugin's linked charges (project 66, wave P2a)",
        prereq="Sample files in test fixtures",
        tests="Each commission names its trade (EUR fee on a USD trade too), Variant A without charges, structure, snapshot of the previous version, reimport, version",
        # PURE: the samples and tmp_path files; the reimport tests open a private in-memory SQLite each and dispose it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-directa",
        external_brim_directa,
        name="BRIM Directa",
        desc="Test the Directa plugin's linked charges (project 66, lot P3)",
        prereq="Sample files in test fixtures",
        tests="Commission / «Rit. etf» / Tobin tax by order reference, coupon and ETF income withholdings by date and ISIN, «Rit.provento etf» as a TAX, one candidate only, order, snapshot, reimport, version, XLSX",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-cointracking",
        external_brim_cointracking,
        name="BRIM CoinTracking",
        desc="Test the CoinTracking plugin's linked charges (project 66, lot P4a)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-delta",
        external_brim_delta,
        name="BRIM Delta",
        desc="Test the Delta plugin's linked charges (project 66, lot P4a)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-relai",
        external_brim_relai,
        name="BRIM Relai",
        desc="Test the Relai plugin's linked charges (project 66, lot P4a)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-investimental",
        external_brim_investimental,
        name="BRIM Investimental",
        desc="Test the Investimental plugin's linked charges (project 66, lot P4a)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-ibkr",
        external_brim_ibkr,
        name="BRIM IBKR",
        desc="Test the IBKR plugin's linked charges (project 66, lot P4a)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-parqet",
        external_brim_parqet,
        name="BRIM Parqet",
        desc="Test the Parqet plugin's linked charges (project 66, lot P4a)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-generic-csv",
        external_brim_generic_csv,
        name="BRIM Generic CSV",
        desc="Test the generic CSV plugin's linked charges (fee, tax, ref, parent_ref; plugin 1.2.0)",
        prereq="Sample files in test fixtures",
        tests="Column charges and referenced charges, free charges and cost notices, todos, snapshot, reimport, version",
        # PURE: the samples and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-etoro",
        external_brim_etoro,
        name="BRIM eToro",
        desc="Test the eToro plugin's linked charges (Position ID, plugin 1.5.0)",
        prereq="Sample files in test fixtures",
        tests="Fees and SDRT linked to their open position, free charges by rule, snapshot, reimport",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-trading212",
        external_brim_trading212,
        name="BRIM Trading 212",
        desc="Test the Trading 212 plugin's linked charges (project 66, lot P4a)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot, reimport, version",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-revolut",
        external_brim_revolut,
        name="BRIM Revolut",
        desc="Test the Revolut plugin's linked charges (project 66, lot P4a) and Revolut X (#90, 1.5.0)",
        prereq="Sample files in test fixtures",
        tests="Same-row fee and tax linked to their booking, free charges by rule, snapshot (plus the 3 added rewards), reimport, version; Revolut X: both date styles, REWARD + reward_value todo, Stake/Unstake info note, near-midnight info note and its boundaries, four-language wording",
        # PURE: the sample and tmp_path files; the reimport test opens a private in-memory SQLite and disposes it.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-bitvavo",
        external_brim_bitvavo,
        name="BRIM Bitvavo",
        desc="Test the Bitvavo plugin's fees: counted once and linked to their operation",
        prereq="Sample files in test fixtures",
        tests="Operation cash = broker cash + fee, rounding and sign guards, FEE linked to the operation of its row, free charges, a sell below its fee, sample, version",
        # PURE: the sample and tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-coinbase",
        external_brim_coinbase,
        name="BRIM Coinbase",
        desc="Test the Coinbase plugin's fees: counted once and linked to their operation",
        prereq="Sample files in test fixtures",
        tests="Operation cash = broker cash + fee, rounding and sign guards, FEE linked to the operation of its row, free charges, sample, version",
        # PURE: the sample and tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-schwab",
        external_brim_schwab,
        name="BRIM Schwab",
        desc="Test the Schwab plugin's fees: counted once and linked to their operation",
        prereq="Sample files in test fixtures",
        tests="Operation cash = broker cash + fee, rounding and sign guards, FEE linked to the operation of its row, free charges, a dividend with no ticker has no asset, sample, version",
        # PURE: the sample and tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-avanza",
        external_brim_avanza,
        name="BRIM Avanza",
        desc="Test the Avanza plugin's charges: the courtage is a FEE linked to its operation",
        prereq="Sample files in test fixtures",
        tests="Operation cash = Belopp + courtage, rounding and sign guards, another currency, FEE linked to the operation of its row, interest charged as a FEE, a sale below its courtage, sample, version",
        # PURE: the sample and tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-swissquote",
        external_brim_swissquote,
        name="BRIM Swissquote",
        desc="Test the Swissquote plugin's charges: the costs are a FEE linked to their operation",
        prereq="Sample files in test fixtures",
        tests="Operation cash = Net Amount without costs, rounding and sign guards, description, FEE linked to the operation of its row, unchanged rows, interest charged as a FEE, a sale or deposit below its costs, sample, version",
        # PURE: the sample and tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-bux",
        external_brim_bux,
        name="BRIM BUX",
        desc="Test the BUX plugin's charges: a dividend's tax is a TAX linked to it",
        prereq="Sample files in test fixtures",
        tests="Gross less tax exactly the net, Dividend Currency, unchanged rows, TAX linked to the dividend of its row, a dividend withheld in full, sample, version",
        # PURE: the sample and tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-freetrade",
        external_brim_freetrade,
        name="BRIM Freetrade",
        desc="Test the Freetrade plugin's charges: a dividend's withheld tax is a TAX linked to it",
        prereq="Sample files in test fixtures",
        tests="Same-currency dividend with a withheld tax, per-share figure, unchanged rows, TAX linked to the dividend of its row, a dividend withheld in full, a negative one not split, sample, version",
        # PURE: the sample and tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-deblock",
        external_brim_deblock,
        name="BRIM Deblock",
        desc="Test the Deblock plugin: the monthly crypto transactions CSV export",
        prereq="Sample files in test fixtures",
        tests="Detection (comma, semicolon, .csv only, no clash), deposit ADJUSTMENT, onramp BUY + linked FEEs, rows_not_recognized, rows_unreadable, the day in the Timezone column's zone, today, blank lines",
        # PURE: the sample and tmp_path files; server_today is patched; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-scalable",
        external_brim_scalable,
        name="BRIM Scalable Capital",
        desc="Test the Scalable Capital plugins (broker and overnight account)",
        prereq="Sample files in test fixtures",
        tests="Recognition, refusals with a code, PRIME and exporter samples, legs, notices, synthetic edge cases, linked charges",
    )
    add_test(
        cat,
        "brim-xtb",
        external_brim_xtb,
        name="BRIM XTB",
        desc="Test the XTB plugin: the History report workbook (.xlsx only)",
        prereq="Sample files in test fixtures",
        tests="Samples, account currency from Open Positions, sub-account transfer pairs, partial fills, RowSkips, positions outside the period, the old CSV refused",
        # PURE: the samples and workbooks/CSVs written in tmp_path; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-row-skips",
        external_brim_row_skips,
        name="BRIM Row Skips",
        desc="Test the rows BRIM plugins leave out (known quietly, unknown loudly)",
        prereq="Sample files in test fixtures",
        tests="RowSkips helper, report_issue per plugin, silent rows, versions, plugin classification, catalogue keys",
    )
    add_test(
        cat,
        "brim-row-notices",
        external_brim_row_notices,
        name="BRIM Row Notices",
        desc="Test that the warnings of the converted BRIM plugins carry a stable code and context, the text unchanged (io.coded)",
        prereq="None",
        tests="Per plugin and skip situation: code, context, message; gate over the source: literal codes, one code one context and one wording, the catalogue, no money names without a currency, no bare-string warning left",
        # PURE: files of tmp_path and the plugins' source; no server, no database, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-beta-importers",
        external_brim_beta_importers,
        name="BRIM Beta Importers",
        desc="Test that a beta BRIM plugin leaves out a row it cannot import safely and asks the user to open an issue (is_beta, the beta mark of parse_file, RowSkips in Avanza / Bux / Disnat, the issue form)",
        prereq="None",
        tests="is_beta against the cards of the import page, the beta flag on report_issue notices only, grouped skipped rows with their reasons, io.coded kept for two codes, the beta_importer_problem issue form",
        # PURE: files of tmp_path, the plugins and one YAML file; no server, no database, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-values-rounded",
        external_brim_values_rounded,
        name="BRIM Values Rounded",
        desc="Test that an import rounds a value read from the file with more than 15 significant digits to the 15th (half to even) and adds one notice that says so (values_rounded)",
        prereq="None",
        tests="Quantity, cash and cost basis rounded and replaced, the count of values, a charge, the asset cell, the notice last and without report_issue or beta, values left as they were, a huge integer part, a value not finite, the sample reports of every plugin, one Avanza file through parse_file",
        # PURE: prepared outputs, the sample files and a file of tmp_path; no server, no database, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-operation-date",
        external_brim_operation_date,
        name="BRIM Operation Date",
        desc="Test that BRIM plugins date a transaction with the operation date, never the value / settlement date",
        prereq="Sample files in test fixtures",
        tests="Directa, DEGIRO, InvestEngine, Saxo, Credit Agricole, Schwab, Disnat (incl. settlement fallback)",
    )
    add_test(
        cat,
        "brim-economic-rows",
        external_brim_economic_rows,
        name="BRIM Economic Rows",
        desc="Test that eToro, Swissquote, Revolut and Trading 212 import the rows with an economic effect",
        prereq="Sample files in test fixtures",
        tests="eToro overnight fee and SDRT, Swissquote forex pairs, Revolut and Trading 212 stock splits, rows still listed",
    )
    add_test(
        cat,
        "brim-date-order",
        external_brim_date_order,
        name="BRIM Date Order",
        desc="Test the generic CSV plugin's date_order field (CP12, W5-8): day_first parity with the old behaviour, month_first, the declaration",
        prereq="Sample files in test fixtures",
        tests="parse_date parity with a frozen reference, generic samples with and without day_first bound, month_first on slash/dash/dot, field declared as the contract says",
        isolation="pure",
    )
    add_test(
        cat,
        "brim-rewards",
        external_brim_rewards,
        name="BRIM Rewards",
        desc="Test rewards in kind imported as REWARD (project 79, STK-4a): Coinbase, Crypto.com, Freetrade, generic CSV; STK-4b: Bitvavo and CoinTracking staking rewards",
        prereq="Sample files in test fixtures",
        tests="reward_unit_value, reward_value_todo, REWARD type/units/no cash/value per plugin, the todo, rows not imported, samples, version 1.1.0 (generic CSV 1.2.0); Bitvavo 1.1.0 (staking → REWARD + todo, Distributed settled for staking only, negative → ADJUSTMENT, the sample's 9 rewards), CoinTracking 1.2.0 (crypto staking → REWARD + todo, its fee a free FEE, fiat staking still a linked INTEREST)",
        # PURE: untouched samples and files of tmp_path; no server, no database, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-number-parsing",
        external_brim_number_parsing,
        name="BRIM Number Parsing",
        desc="Test what each BRIM plugin's text-to-Decimal parser reads",
        prereq="None",
        tests="Lone separator per broker, symbols, spaces, quotes, parentheses, minus signs, empty, non-finite, two separators (last one is the decimal mark)",
        # PURE: pure functions on literals; no file, no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-date-parsing",
        external_brim_date_parsing,
        name="BRIM Date Parsing",
        desc="Test what each BRIM plugin's text-to-date parser reads",
        prereq="None",
        tests="Accepted formats per broker, pre-processing (suffixes, quotes, cuts), spaces, empty, another broker's format, impossible dates, generic CSV date order, workbook cells",
        # PURE: pure functions on literals; no file, no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-shared-helpers",
        external_brim_shared_helpers,
        name="BRIM Shared Helpers",
        desc="Test the helpers several BRIM plugins share and the labels each can_parse asks for",
        prereq="None",
        tests="first_line_has, header_has, per-plugin header labels, cash sign and asset rules per transaction type, coin fake IDs, combined file order and reading",
        # PURE: literals and files of tmp_path; no server, no database, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-rabobank",
        external_brim_rabobank,
        name="BRIM Rabobank",
        desc="Test the Rabobank plugin's signs and its dividend tax",
        prereq="None (invented rows)",
        tests="A sign the type does not explain leaves the row out, the file's sign kept, interest charged as a FEE, Dividendbelasting linked to the one dividend of its day and ISIN",
        # PURE: tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-saxo",
        external_brim_saxo,
        name="BRIM Saxo",
        desc="Test the Saxo plugin's signs",
        prereq="None (invented rows)",
        tests="A sign the type does not explain leaves the row out, the file's sign kept",
        # PURE: tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-rare-rows",
        external_brim_rare_rows,
        name="BRIM Rare Rows",
        desc="Test the *-rare-rows.csv samples of five beta plugins",
        prereq="Sample files in test fixtures",
        tests="Each transaction, linked and free charges, rows left out with their reason, blank rows passed over in silence",
        # PURE: parses of repository samples; no server, no database, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-broken-rows",
        external_brim_broken_rows,
        name="BRIM Broken Rows",
        desc="Test that one broken row never stops the rest of the file, in five beta plugins",
        prereq="Sample files in test fixtures (their header)",
        tests="A row shorter than the header, a NaN in each cell the plugin reads and in one it does not, a currency that is none: listed with the reason, the other rows imported",
        # PURE: tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-unknown-currencies",
        external_brim_unknown_currencies,
        name="BRIM Unknown Currencies",
        desc="Test that a row in a currency code that does not exist never refuses the whole file, in seventeen BRIM plugins",
        prereq="Sample files in test fixtures (their header)",
        tests="ZZZ and NaN in the currency of an amount, a fee or a tax: the row is listed whole with the code, the rows beside it are imported",
        # PURE: tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-unreadable-charges",
        external_brim_unreadable_charges,
        name="BRIM Unreadable Charges",
        desc="Test that a fee or a tax the importer cannot read is never lost in silence, in sixteen BRIM plugins",
        prereq="Sample files in test fixtures (their header)",
        tests="A row whose charge is money of its own is listed whole, a row whose amount holds the charge keeps its cash and gives a charge_unreadable notice; a dash, a zero and an empty cell give neither",
        # PURE: tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-solana",
        external_brim_solana,
        name="BRIM Solana",
        desc="Test that SOL is Solana, not the old Peruvian sol, in four crypto plugins",
        prereq="Sample files in test fixtures (their header)",
        tests="A trade, a deposit, a withdrawal, a reward and a fee in SOL move units as the same row in ETH does; a coin paid in SOL is a swap, listed",
        # PURE: tmp_path files; no server, no database.
        isolation="pure",
    )
    add_test(cat, "all", external_all, test_names=False, name="All External Tests", desc="Run all external tests")
    registry["external"] = cat
