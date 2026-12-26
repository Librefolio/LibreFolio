"""
Backend schema validation tests: computed fields, common, assets, transactions, brokers.
"""

from scripts.cli_base import pipenv_prefix

from . import _common
from ._common import (
    _build_pytest_cmd,
    _get_category_tests_for_all,
    _run_test_suite,
    add_test,
    make_category,
    print_info,
    print_section,
    run_command,
)


def schemas_computed_fields(verbose: bool = False, test_names: list = None) -> bool:
    """Test computed properties across all schemas."""
    print_section("Schemas: Computed Fields")
    print_info("Testing: computed properties at 0% across brokers, common, fx, prices, transactions schemas")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_schema_computed_fields.py", test_names)
    return run_command(cmd, "Schema computed fields tests", verbose=verbose)


def schemas_common(verbose: bool = False, test_names: list = None) -> bool:
    """Test common Pydantic schemas."""
    print_section("Schemas: Common (Currency, DateRangeModel, OldNew)")
    print_info("Testing: backend/app/schemas/common.py")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_common_schemas.py", test_names)
    return run_command(cmd, "Common schemas tests", verbose=verbose)


def schemas_assets(verbose: bool = False, test_names: list = None) -> bool:
    """Test asset-related Pydantic schemas."""
    print_section("Schemas: Assets (FAGeographicArea, FAInterestRatePeriod, etc.)")
    print_info("Testing: backend/app/schemas/assets/ (scheduled_investment.py, metadata.py, assets.py)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_asset_schemas.py", test_names)
    return run_command(cmd, "Asset schemas tests", verbose=verbose)


def schemas_scheduled_investment_bounds(verbose: bool = False, test_names: list = None) -> bool:
    """R13-SEC7-2: the bounds of a scheduled investment schedule."""
    print_section("Schemas: Scheduled Investment Bounds (R13-SEC7-2)")
    print_info("Testing: backend/app/schemas/assets/scheduled_investment.py (dates, span, periods, grace), ScheduledInvestmentProvider.validate_params")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_scheduled_investment_bounds.py", test_names)
    return run_command(cmd, "Scheduled investment bounds tests", verbose=verbose)


def schemas_secret_validator_messages(verbose: bool = False, test_names: list = None) -> bool:
    """A-38: a validator of a secret field never puts the value in its message."""
    print_section("Schemas: Secret Validator Messages (A-38)")
    print_info("Testing: backend/app/schemas/*.py read as source (ast): no field_validator of a password, token, secret, key or credential formats the value")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_secret_validator_messages.py", test_names)
    return run_command(cmd, "Secret validator messages tests", verbose=verbose)


def schemas_period_changes_bounds(verbose: bool = False, test_names: list = None) -> bool:
    """R13-SEC8 (MF-P2b): the as_of floor of a fixed-period changes item."""
    print_section("Schemas: Period Changes Bounds (R13-SEC8, MF-P2b)")
    print_info("Testing: backend/app/schemas/prices.py (FAPeriodChangesQueryItem), backend/app/schemas/fx.py (FXPeriodChangesRequest)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_period_changes_bounds.py", test_names)
    return run_command(cmd, "Period changes bounds tests", verbose=verbose)


def schemas_portfolio_history(verbose: bool = False, test_names: list = None) -> bool:
    """79 STK1-fix: an income history point without reward (an answer or a captured report from before 1.4) validates."""
    print_section("Schemas: Portfolio History (79 STK1-fix)")
    print_info("Testing: backend/app/schemas/portfolio/history.py (IncomeHistoryPoint.reward optional on the wire)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_portfolio_history_schema.py", test_names)
    return run_command(cmd, "Portfolio history schema tests", verbose=verbose)


def schemas_portfolio_contract_fields(verbose: bool = False, test_names: list = None) -> bool:
    """CF-5a: the portfolio answers leave out the fields no client reads; the backend still holds them."""
    print_section("Schemas: Portfolio Contract Fields (CF-5a)")
    print_info("Testing: backend/app/schemas/portfolio/ (data quality, summary, report, yield on cost: fields off the wire)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_portfolio_contract_fields.py", test_names)
    return run_command(cmd, "Portfolio contract fields tests", verbose=verbose)


def schemas_price_write_point(verbose: bool = False, test_names: list = None) -> bool:
    """N92 (i): the write model of a manual price ("clear" | number | null) and an answer model that checks no sign."""
    print_section("Schemas: Price Write Point (N92)")
    print_info("Testing: backend/app/schemas/prices.py (FAPriceWritePoint, FAUpsert, FAPricePoint)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_price_write_point.py", test_names)
    return run_command(cmd, "Price write point tests", verbose=verbose)


def schemas_brim_asset_notice(verbose: bool = False, test_names: list = None) -> bool:
    """The optional ``reason_code`` of a BRIM per-asset notice."""
    print_section("Schemas: BRIM Asset Notice")
    print_info("Testing: backend/app/schemas/brim.py (BRIMAssetNotice.reason_code)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_brim_asset_notice.py", test_names)
    return run_command(cmd, "BRIM asset notice tests", verbose=verbose)


def schemas_currency_write_strict(verbose: bool = False, test_names: list = None) -> bool:
    """MF-SEC9b (E-18): strict ISO 4217 codes on the write paths, tolerant reads."""
    print_section("Schemas: Currency Write Strict (MF-SEC9b, E-18)")
    print_info("Testing: backend/app/schemas/common.py (iso_currency_code, IsoCurrencyCode, IsoCurrencyAmount) and the write schemas")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_currency_write_strict.py", test_names)
    return run_command(cmd, "Currency write strict tests", verbose=verbose)


def schemas_currency_suggestion(verbose: bool = False, test_names: list = None) -> bool:
    """E-19a: the ISO code a stored currency value stands for, the 422 naming it, a user's base currency strict."""
    print_section("Schemas: Currency Suggestion (E-19a)")
    print_info("Testing: backend/app/schemas/common.py (suggested_iso_currency, iso_currency_code's text), schemas/settings.py (base_currency)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_currency_suggestion.py", test_names)
    return run_command(cmd, "Currency suggestion tests", verbose=verbose)


def schemas_currency_candidates(verbose: bool = False, test_names: list = None) -> bool:
    """E-19b1: the ISO codes a stored currency value may stand for, the public base of the suggestion."""
    print_section("Schemas: Currency Candidates (E-19b1)")
    print_info("Testing: backend/app/schemas/common.py (iso_currency_candidates, suggested_iso_currency)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_currency_candidates.py", test_names)
    return run_command(cmd, "Currency candidates tests", verbose=verbose)


def schemas_tx_contract_fields(verbose: bool = False, test_names: list = None) -> bool:
    """CF-3: the transaction contract publishes no field nobody reads and keeps the ones the views show."""
    print_section("Schemas: Transaction Contract Fields (CF-3)")
    print_info("Testing: schemas/transactions/type_metadata.py, schemas/wac.py, schemas/transactions/event_suggest.py (fields off the wire / kept)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_tx_contract_fields.py", test_names)
    return run_command(cmd, "Transaction contract fields tests", verbose=verbose)


def schemas_asset_contract_fields(verbose: bool = False, test_names: list = None) -> bool:
    """CF-2: the asset contract publishes no field nobody reads and keeps the ones the views show."""
    print_section("Schemas: Asset Contract Fields (CF-2)")
    print_info("Testing: schemas/assets/{assets,profile}.py, schemas/provider.py, schemas/prices.py (fields off the wire / kept)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_asset_contract_fields.py", test_names)
    return run_command(cmd, "Asset contract fields tests", verbose=verbose)


def schemas_admin_contract_fields(verbose: bool = False, test_names: list = None) -> bool:
    """CF-7b: the settings, scheduler, backup, link and other answers leave out the fields no client reads."""
    print_section("Schemas: Admin Contract Fields (CF-7b)")
    print_info("Testing: schemas/backup.py, settings.py, email.py, sleep_wake.py, uploads.py, utilities.py, hosting_panel.py (fields off the wire / kept, the panel's views)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_admin_contract_fields.py", test_names)
    return run_command(cmd, "Admin contract fields tests", verbose=verbose)


def schemas_account_contract_fields(verbose: bool = False, test_names: list = None) -> bool:
    """CF-7c: the user and broker answers leave out the fields no client reads."""
    print_section("Schemas: Account Contract Fields (CF-7c)")
    print_info("Testing: schemas/users.py, schemas/brokers.py (fields off the wire / removed / kept)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_account_contract_fields.py", test_names)
    return run_command(cmd, "Account contract fields tests", verbose=verbose)


def schemas_excluded_fields_gate(verbose: bool = False, test_names: list = None) -> bool:
    """CF-7a-bis: no field leaves the wire while staying required, so every answer reads back what it writes."""
    print_section("Schemas: Excluded Fields Gate (CF-7a-bis)")
    print_info("Testing: every model of backend.app.schemas and of the routes (fields with exclude=True and no default)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_excluded_fields_gate.py", test_names)
    return run_command(cmd, "Excluded fields gate", verbose=verbose)


def schemas_transactions(verbose: bool = False, test_names: list = None) -> bool:
    """Test transaction Pydantic schemas."""
    print_section("Schemas: Transactions (TXCreateItem, TXReadItem, etc.)")
    print_info("Testing: backend/app/schemas/transactions/transactions.py")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_transaction_schemas.py", test_names)

    return run_command(cmd, "Transaction schemas tests", verbose=verbose)


def schemas_brokers(verbose: bool = False, test_names: list = None) -> bool:
    """Test broker Pydantic schemas."""
    print_section("Schemas: Brokers (BRCreateItem, BRReadItem, etc.)")
    print_info("Testing: backend/app/schemas/brokers.py")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_broker_schemas.py", test_names)

    return run_command(cmd, "Broker schemas tests", verbose=verbose)


def schemas_fx_routes(verbose: bool = False, test_names: list = None) -> bool:
    """Test FX route request and response metadata contracts."""
    print_section("Schemas: FX Routes")
    print_info("Testing: backend/app/schemas/fx.py route input/output separation")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_fx_route_schemas.py", test_names)
    return run_command(cmd, "FX route schema tests", verbose=verbose)


def schemas_signals(verbose: bool = False, test_names: list = None) -> bool:
    """Test library-independent technical signal schemas."""
    print_section("Schemas: Technical Signals")
    print_info("Testing: backend/app/schemas/signals/")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_signal_schemas.py", test_names)
    return run_command(cmd, "Signal schemas tests", verbose=verbose)


def schemas_risk(verbose: bool = False, test_names: list = None) -> bool:
    """Test canonical risk-series and metadata schemas."""
    print_section("Schemas: Risk Analysis")
    print_info("Testing: backend/app/schemas/risk/ and DataQualityReport extensions")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_risk_schemas.py", test_names)
    return run_command(cmd, "Risk schemas tests", verbose=verbose)


def schemas_pac_planner(verbose: bool = False, test_names: list = None) -> bool:
    """Test the strict PAC/Rebalancer v2 planner wire contract."""
    print_section("Schemas: PAC/Rebalancer Planner")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_pac_planner_schemas.py", test_names)
    return run_command(cmd, "PAC/Rebalancer planner schema tests", verbose=verbose)


def schemas_ai_export(verbose: bool = False, test_names: list = None) -> bool:
    """Test AI Export request, response, and catalog schemas."""
    print_section("Schemas: AI Export")
    print_info("Testing: component-based public runtime contracts")

    cmd = _build_pytest_cmd(
        "backend/test_scripts/test_schemas/test_ai_export_runtime_schemas.py",
        test_names,
    )
    return run_command(cmd, "AI Export schemas tests", verbose=verbose)


def schemas_refusals(verbose: bool = False, test_names: list = None) -> bool:
    """Test what the risk, planner and AI Export validators refuse, one edit of an accepted payload at a time."""
    print_section("Schemas: Refusals")
    print_info("Testing: the tables of backend/test_scripts/refusal_tables.py over schemas/risk/, schemas/pac_allocator/, schemas/ai_export_runtime.py")
    cmd = [
        *pipenv_prefix(),
        "python",
        "-m",
        "pytest",
        "backend/test_scripts/test_schemas/test_risk_output_refusals.py",
        "backend/test_scripts/test_schemas/test_risk_input_refusals.py",
        "backend/test_scripts/test_schemas/test_pac_planner_refusals.py",
        "backend/test_scripts/test_schemas/test_ai_export_runtime_refusals.py",
        "-v",
    ]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "Schema refusal tests", verbose=verbose)


def schemas_tools(verbose: bool = False, test_names: list = None) -> bool:
    """Test strict Tool transport contracts with private Pydantic fixtures."""
    print_section("Schemas: Tools")
    print_info("Testing: Tool envelopes, discriminators, policies and metrics")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_tools_schemas.py", test_names)
    return run_command(cmd, "Tool schemas tests", verbose=verbose)


def schemas_icon_address(verbose: bool = False, test_names: list = None) -> bool:
    """PV-I3: every address of an icon or an avatar in an answer is served by the instance, and is read back as the original."""
    print_section("Schemas: Icon Address (PV-I3)")
    print_info("Testing: schemas/common.py (IconAddress, StoredIconAddress), every icon, avatar, logo and favicon field of the models, the routes and the tools; portal_icon_url")
    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_icon_address.py", test_names)
    return run_command(cmd, "Icon address tests", verbose=verbose)


def schemas_openapi_client_text(verbose: bool = False, test_names: list = None) -> bool:
    """Test the texts the API client generator pastes unescaped into the TypeScript client (backlog E-5)."""
    print_section("Schemas: OpenAPI Client Text")
    print_info("Testing: app.openapi() texts openapi-zod-client 1.18.3 writes unescaped into frontend/src/lib/api/generated.ts")

    cmd = _build_pytest_cmd("backend/test_scripts/test_schemas/test_openapi_client_text.py", test_names)
    return run_command(cmd, "OpenAPI client text tests", verbose=verbose)


def schemas_all(verbose: bool = False) -> bool:
    """Run all schema validation tests."""
    if _common.nothing_left_to_run("schemas"):
        return _common.consolidated_verdict("schemas")
    return _run_test_suite(
        suite_name="Schema Validation Tests",
        tests=_get_category_tests_for_all("schemas", verbose),
        verbose=verbose,
        info_msgs=["Testing Pydantic schema validation rules"],
        summary_title="Schema Tests Summary",
        success_msg="All schema tests passed! 🎉",
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all schema test entries."""
    cat = make_category(
        help_text="Pydantic schema validation tests (computed fields, assets, transactions, brokers)",
        description="""
Schema Validation Tests

Tests for Pydantic/SQLModel schema validation:
  • Computed fields, Common schemas, Asset schemas
  • Transaction schemas, Broker schemas
""",
        # Pydantic validation: no shared state to contend for.
        default_isolation="write-scoped",
    )
    add_test(cat, "computed-fields", schemas_computed_fields, name="Computed Fields", desc="Computed properties across all schemas")
    add_test(cat, "common", schemas_common, name="Common Schemas", desc="Currency, DateRangeModel, OldNew")
    add_test(cat, "assets", schemas_assets, name="Asset Schemas", desc="FAGeographicArea, FAInterestRatePeriod")
    add_test(cat, "transactions", schemas_transactions, name="Transaction Schemas", desc="TXCreateItem, TXReadItem")
    add_test(
        cat,
        "tx-contract-fields",
        schemas_tx_contract_fields,
        name="Transaction Contract Fields",
        desc="CF-3: validation_codes, split rules, pair constraints and the cost preview's asset price are off the wire, distance_days is gone; compatible_tx_types and ranges stay and the suggestions read the event table",
        # Reads app.openapi() like openapi-client-text: no isolation= on purpose, so the category's write-scoped holds.
    )
    add_test(
        cat,
        "asset-contract-fields",
        schemas_asset_contract_fields,
        name="Asset Contract Fields",
        desc="CF-2: provider capabilities, price originals, profile change authors, patch and merge echoes are off the wire; the counts, reference day, last fetch and page size the views show stay",
        # Reads app.openapi() like openapi-client-text: no isolation= on purpose, so the category's write-scoped holds.
    )
    add_test(
        cat,
        "admin-contract-fields",
        schemas_admin_contract_fields,
        name="Admin Contract Fields",
        desc="CF-7b: 27 fields of the restore, onboarding, scheduler, email, price refresh, file preview and currency answers stay on the models and leave the answers; the panel's restore views keep the origin, revisions and confirmed_via; the failures in a row, the retry pauses, the sealed recipients and the link's expiry stay",
        # PURE: builds schema models in memory and reads app.openapi(); no row, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "account-contract-fields",
        schemas_account_contract_fields,
        name="Account Contract Fields",
        desc="CF-7c: the account ids of a link and of a deletion preview, the waiting accounts and the broker's deleted count leave the answers; the names, the invite's creator and the counts the tests read stay",
        # PURE: builds schema models in memory and reads app.openapi(); no row, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "excluded-fields-gate",
        schemas_excluded_fields_gate,
        name="Excluded Fields Gate",
        desc="CF-7a-bis: a field with exclude=True has a default, so model_validate(model_dump()) holds for every schema and route model; the exceptions list starts empty and each entry says why",
        # PURE: walks the models and the app's routes in memory; no row, no server, no network.
        isolation="pure",
    )
    add_test(cat, "brokers", schemas_brokers, name="Broker Schemas", desc="BRCreateItem, BRReadItem")
    add_test(cat, "fx-routes", schemas_fx_routes, name="FX Route Schemas", desc="Request validation and response-only chain/provider membership metadata")
    add_test(cat, "signals", schemas_signals, name="Signal Schemas", desc="Plugin, catalog, canonical output, status and availability contracts")
    add_test(cat, "risk", schemas_risk, name="Risk Schemas", desc="Canonical valuations, returns, metadata and data-quality contracts")
    add_test(
        cat,
        "pac-planner",
        schemas_pac_planner,
        name="PAC/Rebalancer Planner Schemas",
        desc="Strict v2 request/result codecs, exact-number evidence, Option-B wire bounds and fixture roundtrips",
        isolation="pure",
    )
    add_test(cat, "ai-export", schemas_ai_export, name="AI Export Schemas", desc="Strict requests, responses, catalog, and typed problem contracts")
    add_test(
        cat,
        "refusals",
        schemas_refusals,
        name="Schema Refusals",
        desc="Risk, planner and AI Export validators: each case edits an accepted payload and names the rule that refuses it",
        isolation="pure",
    )
    add_test(
        cat,
        "tools",
        schemas_tools,
        name="Tool Schemas",
        desc="Strict transport, required metadata, correlation IDs, resource policies and platform outcomes",
        isolation="pure",
    )
    add_test(
        cat,
        "icon-address",
        schemas_icon_address,
        name="Icon Address",
        desc="PV-I3 (Privacy): in the JSON an icon's or an avatar's address is the one the instance serves it at, signed, in the process the original; a served address read back gives the original, 500 characters counted on it; the gate: every icon, avatar, logo or favicon field of the models and the routes behaves so, or is listed with its reason; a tool's input and output hold none; no maxLength in the answers; the OpenAPI document and the tools' schemas sign nothing; portal_icon_url; an old job-log line, a new instance key",
        # Imports backend.app.main like openapi-client-text: no isolation= on purpose, so the category's write-scoped holds.
        # Otherwise pure: models in memory, one instance key from the environment; no row, no server, no network.
    )
    add_test(
        cat,
        "openapi-client-text",
        schemas_openapi_client_text,
        name="OpenAPI Client Text",
        desc="Text the API client generator writes unescaped: endpoint descriptions, JSDoc",
        # No isolation= on purpose, so the category's write-scoped holds: no row, no server, no network, but importing
        # backend.app.main (the real document, read as api sync reads it) runs configure_logging, which creates
        # <data dir>/logs/ and opens librefolio.log there, the lane's log that the shared backend writes too.
    )
    add_test(cat, "scheduled-investment-bounds", schemas_scheduled_investment_bounds, name="Scheduled Investment Bounds", desc="R13-SEC7-2 (N73): period dates 1900-2200, span ≤ 36 525 days, ≤ 1 200 periods, grace ≤ 36 525 days")
    add_test(
        cat,
        "secret-validator-messages",
        schemas_secret_validator_messages,
        name="Secret Validator Messages",
        desc="A-38: no field_validator of a secret field (password, token, secret, key, credential) puts the value in its message: the 422 keeps msg and ctx",
        # PURE: reads the schemas' source with ast; no import of the app, no row, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-history",
        schemas_portfolio_history,
        name="Portfolio History",
        desc="79 STK1-fix: IncomeHistoryPoint.reward is optional on the wire; a point without it validates and the OpenAPI document does not require it",
        # PURE: validates schema models and reads app.openapi(); no row, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-contract-fields",
        schemas_portfolio_contract_fields,
        name="Portfolio Contract Fields",
        desc="CF-5a: 36 fields of the data quality, summary, holding, report metadata and Yield on Cost provenance stay on the models and leave the answers, and MissingPriceAsset with them; the OpenAPI document reaches none of them",
        # PURE: builds schema models in memory and reads app.openapi(); no row, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "period-changes-bounds",
        schemas_period_changes_bounds,
        name="Period Changes Bounds",
        desc="X5-6 (R13-SEC8 withdrawn): the as_of and range_start of an asset or FX period-changes item are any day of the calendar (0001-01-01 …, no floor, no upper bound); range_start not after as_of",
        # PURE: imports schemas.prices and schemas.fx only and validates items; no row, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "price-write-point",
        schemas_price_write_point,
        name="Price Write Point",
        desc="N92 (i): a manual price's open, high, low and volume take a number of 0 or more, 'clear' (empty the stored value) or null (leave it); -1, any other text, a value not finite and a boolean refused on their field (422); close above 0; FAUpsert reads write points; FAPricePoint, the provider's and the answer's model, checks no sign",
        # PURE: imports schemas.prices only and validates items; no row, no server, no network, no file.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-asset-notice",
        schemas_brim_asset_notice,
        name="BRIM Asset Notice",
        desc="BRIMAssetNotice.reason_code: optional text, last field, default None, round-trip and JSON schema; the two older fields unchanged",
        # PURE: imports schemas.brim only and validates models; no row, no server, no network, no file.
        isolation="pure",
    )
    add_test(
        cat,
        "currency-write-strict",
        schemas_currency_write_strict,
        name="Currency Write Strict",
        desc="MF-SEC9b (E-18): write paths take ISO 4217 alpha-3 codes only; read paths stay tolerant",
        # PURE: schemas and plain functions only; no row, no server, no network, no file.
        isolation="pure",
    )
    add_test(
        cat,
        "currency-suggestion",
        schemas_currency_suggestion,
        name="Currency Suggestion",
        desc="E-19a: the ISO code a stored currency value stands for (none when ambiguous or a subunit), the 422 naming it, base_currency strict",
        # PURE: schemas and plain functions over pycountry's data; no row, no server, no network, no file.
        isolation="pure",
    )
    add_test(
        cat,
        "currency-candidates",
        schemas_currency_candidates,
        name="Currency Candidates",
        desc="E-19b1: the ISO codes a stored currency value may stand for (VED and VES for Bolívar Soberano), the base of the suggestion",
        # PURE: plain functions over pycountry's data; no row, no server, no network, no file.
        isolation="pure",
    )
    add_test(cat, "all", schemas_all, test_names=False, name="All Schema Tests", desc="Run all schema tests")
    registry["schemas"] = cat
