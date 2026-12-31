"""
Backend service tests: FX conversion, asset source, provider registry, transactions, etc.
"""

from scripts.cli_base import pipenv_prefix

from . import _common
from ._backend_db import db_create
from ._common import (
    _build_pytest_cmd,
    _get_category_tests_for_all,
    _run_test_suite,
    add_test,
    make_category,
    print_error,
    print_header,
    print_info,
    print_section,
    print_success,
    print_warning,
    run_command,
)

AI_EXPORT_SERVICE_TEST_PATHS = (
    "backend/test_scripts/test_services/test_ai_export_asset_volatility_and_broker_cash.py",
    "backend/test_scripts/test_services/test_ai_export_broker_fifo_summary_scope_boundary.py",
    "backend/test_scripts/test_services/test_ai_export_component_runtime.py",
    "backend/test_scripts/test_services/test_ai_export_components_asset.py",
    "backend/test_scripts/test_services/test_ai_export_components_asset_fx_integration.py",
    "backend/test_scripts/test_services/test_ai_export_components_broker_adequacy.py",
    "backend/test_scripts/test_services/test_ai_export_components_drawdown_context.py",
    "backend/test_scripts/test_services/test_ai_export_components_risk_evidence.py",
    "backend/test_scripts/test_services/test_ai_export_components_recent_volatility.py",
    "backend/test_scripts/test_services/test_ai_export_components_fx.py",
    "backend/test_scripts/test_services/test_ai_export_components_portfolio_broker_financial.py",
    "backend/test_scripts/test_services/test_ai_export_components_portfolio_broker_integration.py",
    "backend/test_scripts/test_services/test_ai_export_components_portfolio_income.py",
    "backend/test_scripts/test_services/test_ai_export_components_technical.py",
    "backend/test_scripts/test_services/test_ai_export_composer.py",
    "backend/test_scripts/test_services/test_ai_export_dataset_analysis_catalogs.py",
    "backend/test_scripts/test_services/test_ai_export_drawdown_broker_scope.py",
    "backend/test_scripts/test_services/test_ai_export_export_scope.py",
    "backend/test_scripts/test_services/test_ai_export_fifo_failed_reconstruction.py",
    "backend/test_scripts/test_services/test_ai_export_fx_missing_rates.py",
    "backend/test_scripts/test_services/test_ai_export_fx_unvalued_positions.py",
    "backend/test_scripts/test_services/test_ai_export_linked_charges.py",
    "backend/test_scripts/test_services/test_ai_export_lot_methods.py",
    "backend/test_scripts/test_services/test_ai_export_lots_ownership_share.py",
    "backend/test_scripts/test_services/test_ai_export_owned_broker_scope.py",
    "backend/test_scripts/test_services/test_ai_export_portfolio_fifo_summary_in_transit.py",
    "backend/test_scripts/test_services/test_ai_export_price_day_budget.py",
    "backend/test_scripts/test_services/test_ai_export_quoted_unit_price.py",
    "backend/test_scripts/test_services/test_ai_export_risk_evidence_cash_share.py",
    "backend/test_scripts/test_services/test_ai_export_risk_evidence_real_history.py",
    "backend/test_scripts/test_services/test_ai_export_runtime_service.py",
    "backend/test_scripts/test_services/test_ai_export_short_positions.py",
    "backend/test_scripts/test_services/test_ai_export_structural_invariants.py",
    "backend/test_scripts/test_services/test_ai_export_telemetry.py",
    "backend/test_scripts/test_services/test_ai_export_temporal.py",
)

# Pure-calculation AI Export contracts: value-object invariants and observed-math
# helpers only. Kept apart from AI_EXPORT_SERVICE_TEST_PATHS (which builds against
# the shared DB) so the unit can honestly declare PURE isolation and run beside
# anything.
AI_EXPORT_PURE_TEST_PATHS = (
    "backend/test_scripts/test_services/test_ai_export_broker_scope_contract.py",
    "backend/test_scripts/test_services/test_ai_export_build_failure_log.py",
    "backend/test_scripts/test_services/test_ai_export_catalog_reads_brokers.py",
    "backend/test_scripts/test_services/test_ai_export_components_drawdown_total_loss.py",
    "backend/test_scripts/test_services/test_ai_export_fx_bucket_volatility.py",
    "backend/test_scripts/test_services/test_ai_export_fx_payload_invariants.py",
    "backend/test_scripts/test_services/test_ai_export_fx_timing_invariants.py",
    "backend/test_scripts/test_services/test_ai_export_int_validation.py",
    "backend/test_scripts/test_services/test_ai_export_market_context_columns.py",
    "backend/test_scripts/test_services/test_ai_export_suggested_tools.py",
    "backend/test_scripts/test_services/test_ai_export_requires_acceptance.py",
    "backend/test_scripts/test_services/test_ai_export_suggested_analyses.py",
    "backend/test_scripts/test_services/test_ai_export_technical_payload_invariants.py",
    "backend/test_scripts/test_services/test_ai_export_technical_shared_pure.py",
    "backend/test_scripts/test_services/test_ai_export_temporal_aggregator_invariants.py",
)

# Provider error paths: what the price and FX providers do when the source
# misbehaves. Every HTTP client is doubled, so these never leave the machine —
# which is also the only way the assertions can be exact rather than "something
# arrived". No session and no server either, hence PURE and its own unit: folding
# them into a DB-backed unit would demote them to that unit's isolation class and
# waste the parallelism on tests that touch nothing.
PROVIDER_ERROR_TEST_PATHS = (
    "backend/test_scripts/test_services/test_borsa_italiana_errors.py",
    "backend/test_scripts/test_services/test_fx_parse_errors.py",
    "backend/test_scripts/test_services/test_fx_banxico.py",
    "backend/test_scripts/test_services/test_fx_bcb.py",
    "backend/test_scripts/test_services/test_fx_cbc.py",
    "backend/test_scripts/test_services/test_fx_cbk.py",
    "backend/test_scripts/test_services/test_fx_cbn.py",
    "backend/test_scripts/test_services/test_fx_bcra.py",
    "backend/test_scripts/test_services/test_fx_bcrp.py",
    "backend/test_scripts/test_services/test_fx_bdi.py",
    "backend/test_scripts/test_services/test_fx_bnr.py",
    "backend/test_scripts/test_services/test_fx_boc.py",
    "backend/test_scripts/test_services/test_fx_boe_quotes.py",
    "backend/test_scripts/test_services/test_fx_bog.py",
    "backend/test_scripts/test_services/test_fx_boi.py",
    "backend/test_scripts/test_services/test_fx_bok.py",
    "backend/test_scripts/test_services/test_fx_cnb.py",
    "backend/test_scripts/test_services/test_fx_fed_quotes.py",
    "backend/test_scripts/test_services/test_fx_nbp.py",
    "backend/test_scripts/test_services/test_fx_nbu.py",
    "backend/test_scripts/test_services/test_fx_norges.py",
    "backend/test_scripts/test_services/test_fx_rbi.py",
    "backend/test_scripts/test_services/test_fx_sarb.py",
    "backend/test_scripts/test_services/test_fx_trm.py",
    "backend/test_scripts/test_services/test_justetf_errors.py",
    "backend/test_scripts/test_services/test_snb_errors.py",
    "backend/test_scripts/test_services/test_yahoo_finance_errors.py",
    "backend/test_scripts/test_services/test_yahoo_finance_fund_metadata.py",
)

RISK_SERVICE_TEST_PATHS = (
    "backend/test_scripts/test_services/test_quantlib_smoke.py",
    "backend/test_scripts/test_services/test_market_calendar.py",
    "backend/test_scripts/test_services/test_series_preparation.py",
    "backend/test_scripts/test_services/test_market_series_union_calendar.py",
    "backend/test_scripts/test_services/test_risk_metrics.py",
    "backend/test_scripts/test_services/test_risk_metrics_oracle.py",
    "backend/test_scripts/test_services/test_risk_refusals.py",
    "backend/test_scripts/test_services/test_risk_rolling_windows.py",
    "backend/test_scripts/test_services/test_risk_trajectory.py",
    "backend/test_scripts/test_services/test_risk_trajectory_portfolio.py",
    "backend/test_scripts/test_services/test_risk_trajectory_service.py",
    "backend/test_scripts/test_services/test_risk_yearly_returns.py",
    "backend/test_scripts/test_services/test_risk_closing_move.py",
    "backend/test_scripts/test_services/test_risk_benchmark_days.py",
    "backend/test_scripts/test_services/test_risk_registry.py",
    "backend/test_scripts/test_services/test_risk_signal_plugins.py",
    "backend/test_scripts/test_services/test_risk_service.py",
    "backend/test_scripts/test_services/test_risk_sliced_portfolio.py",
    "backend/test_scripts/test_services/test_risk_scenario_catalog.py",
    "backend/test_scripts/test_services/test_risk_analytics.py",
    "backend/test_scripts/test_services/test_risk_asset_set.py",
    "backend/test_scripts/test_services/test_risk_simulation.py",
    "backend/test_scripts/test_services/test_risk_optimization.py",
    "backend/test_scripts/test_services/test_risk_spawn_worker.py",
    "backend/test_scripts/test_services/test_data_quality_thresholds.py",
    "backend/test_scripts/test_services/test_risk_warnings_i18n.py",
    "backend/test_scripts/test_services/test_risk_eligibility.py",
    "backend/test_scripts/test_services/test_risk_quote_days.py",
    "backend/test_scripts/test_services/test_risk_zero_price.py",
    "backend/test_scripts/test_services/test_risk_exclusion_reasons.py",
    "backend/test_scripts/test_services/test_risk_price_day_budget.py",
    "backend/test_scripts/test_services/test_risk_replay_range_bounds.py",
    "backend/test_scripts/test_services/test_risk_rate_shock.py",
    "backend/test_scripts/test_services/test_risk_derived_figures.py",
    "backend/test_scripts/test_services/test_risk_return_historical.py",
)

PAC_PLANNER_CORE_TEST_PATHS = (
    "backend/test_scripts/test_services/test_pac_planner_exact.py",
    "backend/test_scripts/test_services/test_pac_planner_normalize.py",
    "backend/test_scripts/test_services/test_pac_planner_engine_boundaries.py",
    "backend/test_scripts/test_services/test_pac_planner_model_refusals.py",
)
PAC_PLANNER_EVALUATOR_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_evaluator.py"
PAC_PLANNER_ORACLE_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_oracle.py"
PAC_PLANNER_POLICIES_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_policies.py"
PAC_PLANNER_SOLVER_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_solver.py"
PAC_PLANNER_SALES_TEST_PATHS = (
    "backend/test_scripts/test_services/test_pac_planner_sales.py",
    "backend/test_scripts/test_services/test_pac_planner_sales_cash.py",
    "backend/test_scripts/test_services/test_pac_planner_sales_plan.py",
)
PAC_PLANNER_TAXES_TEST_PATHS = (
    "backend/test_scripts/test_services/test_pac_planner_taxes.py",
    "backend/test_scripts/test_services/test_pac_planner_taxes_model.py",
    "backend/test_scripts/test_services/test_pac_planner_tax_rows.py",
    "backend/test_scripts/test_services/test_pac_planner_refinement.py",
)
PAC_PLANNER_PROPERTIES_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_properties.py"
PAC_PLANNER_PROOF_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_proof.py"
PAC_PLANNER_WIRE_NUMBERS_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_wire_numbers.py"
PAC_PLANNER_REPORT_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_report.py"
PAC_PLANNER_SERVICE_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_planner.py"
PAC_PLANNER_SEQUENCE_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_plan_sequence.py"
PAC_PLANNER_CASH_RULE_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_cash_rule.py"
PAC_PLANNER_SEEDS_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_seeds.py"
PAC_PLANNER_CENTS_OUTSIDE_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_cents_outside.py"
PAC_PLANNER_SOUNDNESS_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_soundness.py"
PAC_PLANNER_SECOND_PROOF_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_second_proof.py"
PAC_PLANNER_WASTED_FEE_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_wasted_fee.py"
PAC_PLANNER_OTHER_CASH_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_other_cash.py"
PAC_PLANNER_IDLE_CASH_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_idle_cash.py"
PAC_PLANNER_LIMIT_MARGIN_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_limit_margin.py"
PAC_PLANNER_REFUSED_PLAN_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_refused_plan.py"
PAC_PLANNER_KEPT_CENT_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_kept_cent.py"
PAC_PLANNER_WIDE_QUESTION_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_wide_question.py"
PAC_PLANNER_PREVIEW_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_preview.py"
PAC_PLANNER_REFERENCE_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_reference.py"
PAC_PLANNER_SLIP_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_slip.py"
PAC_PLANNER_PAC_CASH_TEST_PATH = "backend/test_scripts/test_services/test_pac_planner_pac_cash.py"


def services_pac_planner_core(verbose: bool = False, test_names: list = None) -> bool:
    """Test exact PAC/Rebalancer primitives, models, normalization, and the engine's data boundary."""
    print_section("Services: PAC/Rebalancer Exact Core")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *PAC_PLANNER_CORE_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "PAC/Rebalancer exact core tests", verbose=verbose)


def services_pac_planner_evaluator(verbose: bool = False, test_names: list = None) -> bool:
    """Test exact PAC/Rebalancer policy views, ledger replay, and evaluation."""
    print_section("Services: PAC/Rebalancer Exact Evaluator")
    cmd = _build_pytest_cmd(PAC_PLANNER_EVALUATOR_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer exact evaluator tests", verbose=verbose)


def services_pac_planner_oracle(verbose: bool = False, test_names: list = None) -> bool:
    """Test the exhaustive oracle, a test-only referee with zero SCIP dependency, over one policy view's discrete domain."""
    print_section("Services: PAC/Rebalancer Exhaustive Oracle")
    cmd = _build_pytest_cmd(PAC_PLANNER_ORACLE_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer exhaustive oracle tests", verbose=verbose)


def services_pac_planner_policies(verbose: bool = False, test_names: list = None) -> bool:
    """Test the SCIP policy compiler: scenario facts, hard constraints, objective cascade and scope guard."""
    print_section("Services: PAC/Rebalancer Policy Compiler")
    cmd = _build_pytest_cmd(PAC_PLANNER_POLICIES_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer policy compiler tests", verbose=verbose)


def services_pac_planner_solver(verbose: bool = False, test_names: list = None) -> bool:
    """Test the lexicographic SCIP search adapter against the exhaustive oracle's exact optimum."""
    print_section("Services: PAC/Rebalancer Lexicographic Solver")
    cmd = _build_pytest_cmd(PAC_PLANNER_SOLVER_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer lexicographic solver tests", verbose=verbose)


def services_pac_planner_sales(verbose: bool = False, test_names: list = None) -> bool:
    """Test the sales of «Invest and sell»: every row of the SCIP model against the exact replay, then the published plan."""
    print_section("Services: Rebalancer Sales")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *PAC_PLANNER_SALES_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "Rebalancer sales tests", verbose=verbose)


def services_pac_planner_taxes(verbose: bool = False, test_names: list = None) -> bool:
    """Test the taxes of «Invest and sell»: the exact replay, the SCIP model against it, the published tax rows."""
    print_section("Services: Rebalancer Taxes")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *PAC_PLANNER_TAXES_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "Rebalancer tax tests", verbose=verbose)


def services_pac_planner_properties(verbose: bool = False, test_names: list = None) -> bool:
    """Test the properties of the Rebalancer's score over every plan of a small scenario."""
    print_section("Services: Rebalancer Score Properties")
    cmd = _build_pytest_cmd(PAC_PLANNER_PROPERTIES_TEST_PATH, test_names)
    return run_command(cmd, "Rebalancer score property tests", verbose=verbose)


def services_pac_planner_proof(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a proof comes only from SCIP's own closed statuses, through a sealed witness."""
    print_section("Services: PAC/Rebalancer Proof Semantics")
    cmd = _build_pytest_cmd(PAC_PLANNER_PROOF_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer proof semantics tests", verbose=verbose)


def services_pac_planner_wire_numbers(verbose: bool = False, test_names: list = None) -> bool:
    """Test the exact-rational to wire-number projection every published figure passes through."""
    print_section("Services: PAC/Rebalancer Wire Numbers")
    cmd = _build_pytest_cmd(PAC_PLANNER_WIRE_NUMBERS_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer wire number tests", verbose=verbose)


def services_pac_planner_report(verbose: bool = False, test_names: list = None) -> bool:
    """Test the wire projection: rows, exposure closure, solver evidence and proof."""
    print_section("Services: PAC/Rebalancer Wire Projection")
    cmd = _build_pytest_cmd(PAC_PLANNER_REPORT_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer wire projection tests", verbose=verbose)


def services_pac_planner_soundness(verbose: bool = False, test_names: list = None) -> bool:
    """Test the distance's writing: one variable under every square, and the G5 seed that misled SCIP's cuts."""
    print_section("Services: Rebalancer Distance Soundness")
    cmd = _build_pytest_cmd(PAC_PLANNER_SOUNDNESS_TEST_PATH, test_names)
    return run_command(cmd, "Rebalancer distance soundness tests", verbose=verbose)


def services_pac_planner_second_proof(verbose: bool = False, test_names: list = None) -> bool:
    """Test the PAC's «Target first»: a closed distance is proven again before a plan is called the best."""
    print_section("Services: PAC Second Proof")
    cmd = _build_pytest_cmd(PAC_PLANNER_SECOND_PROOF_TEST_PATH, test_names)
    return run_command(cmd, "PAC second proof tests", verbose=verbose)


def services_pac_planner_wasted_fee(verbose: bool = False, test_names: list = None) -> bool:
    """Test the distance with a cash that has a target: paying a cost never brings a plan nearer."""
    print_section("Services: Planner Wasted Fee")
    cmd = _build_pytest_cmd(PAC_PLANNER_WASTED_FEE_TEST_PATH, test_names)
    return run_command(cmd, "Planner wasted fee tests", verbose=verbose)


def services_pac_planner_idle_cash(verbose: bool = False, test_names: list = None) -> bool:
    """Test the cash of a PAC that reaches no target: the plan never buys with it."""
    print_section("Services: Planner Idle Cash")
    cmd = _build_pytest_cmd(PAC_PLANNER_IDLE_CASH_TEST_PATH, test_names)
    return run_command(cmd, "Planner idle cash tests", verbose=verbose)


def services_pac_planner_limit_margin(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a plan exactly on a limit can win, whatever the amounts."""
    print_section("Services: Planner Limit Margin")
    cmd = _build_pytest_cmd(PAC_PLANNER_LIMIT_MARGIN_TEST_PATH, test_names)
    return run_command(cmd, "Planner limit margin tests", verbose=verbose)


def services_pac_planner_refused_plan(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a search ending on a plan the exact replay refuses runs once more, finer."""
    print_section("Services: Planner Refused Plan")
    cmd = _build_pytest_cmd(PAC_PLANNER_REFUSED_PLAN_TEST_PATH, test_names)
    return run_command(cmd, "Planner refused plan tests", verbose=verbose)


def services_pac_planner_kept_cent(verbose: bool = False, test_names: list = None) -> bool:
    """Test the plans whose money is enough to the cent: found, and proven."""
    print_section("Services: Planner Kept Cent")
    cmd = _build_pytest_cmd(PAC_PLANNER_KEPT_CENT_TEST_PATH, test_names)
    return run_command(cmd, "Planner kept cent tests", verbose=verbose)


def services_pac_planner_wide_question(verbose: bool = False, test_names: list = None) -> bool:
    """Test the question asked of the wide model before a plan is called proven: when it is asked, and how it ends."""
    print_section("Services: Planner Wide Question")
    cmd = _build_pytest_cmd(PAC_PLANNER_WIDE_QUESTION_TEST_PATH, test_names)
    return run_command(cmd, "Planner wide question tests", verbose=verbose)


def services_pac_planner_other_cash(verbose: bool = False, test_names: list = None) -> bool:
    """Test «all the cash» as a target: the cash with no target of its own, wherever it is."""
    print_section("Services: Planner Other Cash")
    cmd = _build_pytest_cmd(PAC_PLANNER_OTHER_CASH_TEST_PATH, test_names)
    return run_command(cmd, "Planner other cash tests", verbose=verbose)


def services_pac_planner_sequence(verbose: bool = False, test_names: list = None) -> bool:
    """Test the plan's step counter: an order the balances can follow, checked on the engine's own plans."""
    print_section("Services: PAC/Rebalancer Step Counter")
    cmd = _build_pytest_cmd(PAC_PLANNER_SEQUENCE_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer step counter tests", verbose=verbose)


def services_pac_planner_cash_rule(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Rebalancer's cash rule: no cash goes round, converted money never travels, transfers read off the balances."""
    print_section("Services: Rebalancer Cash Rule")
    cmd = _build_pytest_cmd(PAC_PLANNER_CASH_RULE_TEST_PATH, test_names)
    return run_command(cmd, "Rebalancer cash rule tests", verbose=verbose)


def services_pac_planner_seeds(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Rebalancer's seeded runs: three runs in processes, their outcome, the rule that reads them."""
    print_section("Services: Rebalancer Seeded Runs")
    cmd = _build_pytest_cmd(PAC_PLANNER_SEEDS_TEST_PATH, test_names)
    return run_command(cmd, "Rebalancer seeded runs tests", verbose=verbose)


def services_pac_planner_cents_outside(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Rebalancer's continuous money: no rounding variable, the solver's view equal to SCIP's, the published values kept."""
    print_section("Services: Rebalancer Cents Outside the Solver")
    cmd = _build_pytest_cmd(PAC_PLANNER_CENTS_OUTSIDE_TEST_PATH, test_names)
    return run_command(cmd, "Rebalancer cents outside the solver tests", verbose=verbose)


def services_pac_planner_service(verbose: bool = False, test_names: list = None) -> bool:
    """Test the plan orchestration end to end, from a wire request to a wire result."""
    print_section("Services: PAC/Rebalancer Plan Orchestration")
    cmd = _build_pytest_cmd(PAC_PLANNER_SERVICE_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer plan orchestration tests", verbose=verbose)


def services_pac_planner_preview(verbose: bool = False, test_names: list = None) -> bool:
    """Test the scenario preview of both Tools: the total, today's items, the λ of the fidelity levels, no table, no SCIP."""
    print_section("Services: PAC/Rebalancer Scenario Preview")
    cmd = _build_pytest_cmd(PAC_PLANNER_PREVIEW_TEST_PATH, test_names)
    return run_command(cmd, "PAC/Rebalancer scenario preview tests", verbose=verbose)


def services_pac_planner_reference(verbose: bool = False, test_names: list = None) -> bool:
    """Test the PAC's reference values: the comparison rules R1-R7 and every corpus case planned against the recorded file."""
    print_section("Services: PAC Reference Values")
    cmd = _build_pytest_cmd(PAC_PLANNER_REFERENCE_TEST_PATH, test_names)
    return run_command(cmd, "PAC reference values tests", verbose=verbose)


def services_pac_planner_slip(verbose: bool = False, test_names: list = None) -> bool:
    """Test the PAC on the common engine (SLIP of project 67): REB's probes of SLIP-0 §3, seeded."""
    print_section("Services: PAC on the Common Engine")
    cmd = _build_pytest_cmd(PAC_PLANNER_SLIP_TEST_PATH, test_names)
    return run_command(cmd, "PAC on the common engine tests", verbose=verbose)


def services_pac_planner_pac_cash(verbose: bool = False, test_names: list = None) -> bool:
    """Test a weight on cash in the PAC (PN-CASSA of release 1.5): the refusals, the base, the rows, the preview."""
    print_section("Services: PAC Cash as a Target")
    cmd = _build_pytest_cmd(PAC_PLANNER_PAC_CASH_TEST_PATH, test_names)
    return run_command(cmd, "PAC cash as a target tests", verbose=verbose)


def services_fx_conversion(verbose: bool = False, test_names: list = None) -> bool:
    """Test FX conversion service logic."""
    print_section("Services: FX Conversion Logic")
    print_info("Testing: backend/app/services/fx/conversion.py (convert_bulk)")
    print_info("Scenarios: Identity, Direct, Inverse, Roundtrip, Different Dates, Forward-fill")
    print_info("Safety: Verifies test database usage before modifying data")
    print_info("Note: Mock FX rates automatically inserted for 3 dates")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_conversion.py", test_names)
    return run_command(cmd, "FX conversion service tests", verbose=verbose)


def services_fx_rate_steps(verbose: bool = False, test_names: list = None) -> bool:
    """P3: unit_rate_steps, one unit of a currency in another as steps, == convert_bulk on every window day (private in-memory DB)."""
    print_section("Services: FX Rate Steps (P3)")
    print_info("Testing: backend/app/services/fx/conversion.py (unit_rate_steps, UnitRateSteps; convert_bulk the oracle)")
    print_info("Tests: at/rate_day_at == convert_bulk(Currency(1)) bit for bit on every window day, direct and inverse; the step calendar; unusable rates skipped; 501/1 035 pairs in convert_bulk's chunks; ValueError cases")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_rate_steps.py", test_names)
    return run_command(cmd, "FX rate steps tests", verbose=verbose)


def services_asset_source(verbose: bool = False, test_names: list = None) -> bool:
    """Test Asset Source service logic."""
    print_section("Services: Asset Source Logic")
    print_info("Testing: backend/app/services/assets/")
    print_info("Tests: Helper functions, Provider assignment, Synthetic yield")
    print_info("Note: Test assets automatically created and cleaned up")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_source.py", test_names)
    return run_command(cmd, "Asset source service tests", verbose=verbose)


def services_asset_source_refresh(verbose: bool = False, test_names: list = None) -> bool:
    """Smoke test: Asset Source refresh orchestration."""
    print_section("Services: Asset Source Refresh (smoke)")
    print_info("Testing: backend/app/services/assets/refresh.py bulk refresh orchestration (smoke)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_source_refresh.py", test_names)
    return run_command(cmd, "Asset source refresh smoke test", verbose=verbose)


#: X-R55's ceiling (N75) and Z-25's bulk caps (N77): one family of denial of service, one action, both files PURE.
CALCULATION_POOL_TEST_PATHS = (
    "backend/test_scripts/test_services/test_calculation_pool.py",
    "backend/test_scripts/test_services/test_calculation_shutdown.py",
)

RANGE_CEILING_TEST_PATHS = (
    "backend/test_scripts/test_services/test_range_ceiling.py",
    "backend/test_scripts/test_services/test_bulk_limits.py",
)


def services_range_ceiling(verbose: bool = False, test_names: list = None) -> bool:
    """X-R55 (N75): date ranges capped at tomorrow (server calendar) and 100 years; Z-25 (N77): items and item-days per bulk request capped."""
    print_section("Services: Date Range Ceiling (X-R55) and Bulk Limits (Z-25)")
    print_info("Testing: get_prices_bulk + _build_backward_filled_series, the POST /fx/currencies/convert handler, refresh._fetch_refresh_item")
    print_info("Extreme ranges (0001-01-01 … 9999-12-31) bounded by the wall clock and by fuses inside the per-day loops")
    print_info("Bulk caps: 1 000 items per request, 1 M item-days (R13-SEC9-2) (the fill's span, warm-up and comparisons included), lowered per case")
    print_info("X-R65 (N83): a stored date no later than tomorrow, no floor since 19/10: the helpers, and the 422 date_out_of_range of POST /assets/prices and POST /fx/currencies/rate")
    print_info("Z-30: a full-history price load starts at the earlier of 1900-01-01 and the finite warm-up's start; an older row only seeds the fill")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *RANGE_CEILING_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "Date range ceiling and bulk limit tests", verbose=verbose)


def services_price_query_sampling(verbose: bool = False, test_names: list = None) -> bool:
    """Z-29a (N90, revised 19/10): an item of POST /assets/prices/query sampled for a compact chart — by max_points, resolution or sample_like."""
    print_section("Services: Price Query Sampling (Z-29a)")
    print_info("Testing: price_sampling (bucket_of, fill_counts, choose_resolution, sample_dates, SampleReferenceError), FAPriceQueryItem (key, max_points, resolution, sample_like), FAPriceQueryResult (resolution, sample_bounds), get_prices_bulk, the query route's 422")
    print_info("Per item, on its own fill after the X-R55 ceiling: the step chosen (max_points), asked (resolution) or followed (sample_like, from the later first day); prices the last day of each ISO week or month, each the daily answer's point; sample_bounds on the first day and the cut end")
    print_info("Wrong references refused before any read (unknown or duplicate key, chained, range mismatch: 422 sample_reference); one read per asset: a whole daily read serves its samples, else one bucket statement per range and step")
    print_info("Day budget counts the sampled points + 2 bounds, checked before the bucket rows; no daily fill built; at most buckets + 2 price rows read per asset")
    print_info("Case table shared with the chart: frontend/src/lib/components/charts/__tests__/compactDensityCases.json")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_price_query_sampling.py", test_names)
    return run_command(cmd, "Price query sampling tests", verbose=verbose)


def services_price_query_observations(verbose: bool = False, test_names: list = None) -> bool:
    """X-Q1/Q2/S1 («formule veloci»): the price query reads a series by observation and converts once for each stretch of unchanged price row and rate row."""
    print_section("Services: Price Query Observations (X-Q1, X-Q2)")
    print_info("Testing: observed_prices (observe, observe_together, series_points, ObservedPrices), get_prices_bulk")
    print_info("Parity: the public points and conversion errors equal the 14bb7d59e pipeline's (a copy in the test), on 18 asset/target/window cases and 7 signal cases (EMA, calendar rolling return, drawdown)")
    print_info("Count: convert_bulk is handed one conversion for each stretch of unchanged price row and rate row, not one for each day")
    print_info("Object: first_point_date, observation_dates and point_on(day), the point the public series has on that day (J's R1)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_price_query_observations.py", test_names)
    return run_command(cmd, "Price query observation tests", verbose=verbose)


def services_price_asset_series(verbose: bool = False, test_names: list = None) -> bool:
    """EX-P7b: the price rows of a call are read at once, and one asset's series is computed by a plain function."""
    print_section("Services: Price Asset Series (EX-P7b)")
    print_info("Testing: price_rows (read_price_rows), asset_series (compute_asset_series), PriceQueryOperations.get_prices_bulk")
    print_info("Reads: two statements for any number of assets. Parity: the series computed from pickled values equals the road of before; no cache, source plugin or engine loaded with it; built off the serving thread")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_price_asset_series.py", test_names)
    return run_command(cmd, "Price asset series tests", verbose=verbose)


def services_price_point_fx_rate_parity(verbose: bool = False, test_names: list = None) -> bool:
    """MF-A13: a converted price point is its native price times the day's unit rate, the portfolio engine's formula."""
    print_section("Services: Price Point FX Rate Parity (MF-A13)")
    print_info("Testing: FAPricePoint.fx_rate, observed_prices (via get_prices_bulk), against unit_rate_steps and AskedDayRates")
    print_info("Direct pair: every point bit-identical to the pre-MF-A13 pass (a copy in the test); inverse pair: the last of 28 digits at most, a rounded value only across a tie")
    print_info("One formula: original_* x AskedDayRates[(src, tgt, day)] is the point's close/open/high/low to the digit; fx_rate is the day's step, None on a point that did not convert")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_price_point_fx_rate_parity.py", test_names)
    return run_command(cmd, "Price point FX rate parity tests", verbose=verbose)


def services_fx_stretch_conversion(verbose: bool = False, test_names: list = None) -> bool:
    """X-Q3: POST /fx/currencies/convert converts once for each stretch of days on which the rate row is the same."""
    print_section("Services: FX Stretch Conversion (X-Q3)")
    print_info("Testing: convert_by_stretch (services/fx/stretch_conversion.py), convert_currency_bulk")
    print_info("Parity: item for item, convert_bulk's results and error texts (direct, inverse, identity, no rate, rate gap, exponent of the amount); the handler's answer with every day converted")
    print_info("Count: convert is handed one conversion for each distinct (amount, pair, rate row)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_stretch_conversion.py", test_names)
    return run_command(cmd, "FX stretch conversion tests", verbose=verbose)


def services_ai_export_performance_steps(verbose: bool = False, test_names: list = None) -> bool:
    """MF-P4b: the AI Export performance buckets and the average NAV read the portfolio history as steps (date, through)."""
    print_section("Services: AI Export Performance Steps (MF-P4b)")
    print_info("Testing: build_performance_bucket_rows (payloads/portfolio_broker.py), broker_cost_efficiency._average_nav")
    print_info("Parity: the rows built from steps equal the day-by-day function's (a frozen copy in the test) on the history expanded to days: extremes and their days, previous close, flow, P&L, return, index")
    print_info("Average NAV: the mean of every day weighted by the step's length, the count in days, the period from the first date to the last through")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_ai_export_performance_steps.py", test_names)
    return run_command(cmd, "AI Export performance steps tests", verbose=verbose)


def services_release_check(verbose: bool = False, test_names: list = None) -> bool:
    """Test the update check the server makes: its switch, the GitHub lookup and its two routes (PV-U1)."""
    print_section("Services: Release Check")
    print_info("Testing: backend/app/services/platform/release_check.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_release_check.py", test_names)
    return run_command(cmd, "Release check tests", verbose=verbose)


def services_provider_registry(verbose: bool = False, test_names: list = None) -> bool:
    """Test registry dei provider (asset & fx)."""
    print_section("Services: Provider Registry")
    print_info("Testing: backend/app/services/platform/provider_registry.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_registry.py", test_names)
    return run_command(cmd, "Provider registry tests", verbose=verbose)


def services_quantlib_runtime(verbose: bool = False, test_names: list = None) -> bool:
    """Smoke test the pinned QuantLib runtime and deterministic path generation."""
    print_section("Services: QuantLib Runtime")
    print_info("Testing: QuantLib version, required APIs and seeded path reproducibility")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_quantlib_smoke.py", test_names)
    return run_command(cmd, "QuantLib runtime smoke tests", verbose=verbose)


def services_risk_simulation(verbose: bool = False, test_names: list = None) -> bool:
    """Test serializable stochastic simulation contracts and numerical engine."""
    print_section("Services: Risk Simulation")
    print_info("Testing: contracts, sampling, seed, moments, chunking and cache")
    cmd = _build_pytest_cmd(
        "backend/test_scripts/test_services/test_risk_simulation.py",
        test_names,
    )
    return run_command(cmd, "Risk simulation tests", verbose=verbose)


def services_risk_asset_set(verbose: bool = False, test_names: list = None) -> bool:
    """Test the weightless ASSET_SET analytic family and the shapes that keep an aggregate inexpressible."""
    print_section("Services: Risk Asset Set")
    print_info("Testing: five per-asset analytics, one preparation per request, refused set-level aggregate")
    cmd = _build_pytest_cmd(
        "backend/test_scripts/test_services/test_risk_asset_set.py",
        test_names,
    )
    return run_command(cmd, "Risk asset-set tests", verbose=verbose)


def services_risk_optimization(verbose: bool = False, test_names: list = None) -> bool:
    """Test Riskfolio strategies, estimators, constraints and cache."""
    print_section("Services: Risk Optimization")
    print_info("Testing: objectives, risk contribution, frontier, sensitivity and cache")
    cmd = _build_pytest_cmd(
        "backend/test_scripts/test_services/test_risk_optimization.py",
        test_names,
    )
    return run_command(cmd, "Risk optimization tests", verbose=verbose)


def services_risk_workers(verbose: bool = False, test_names: list = None) -> bool:
    """Test spawned quantitative worker lifecycle and failure isolation."""
    print_section("Services: Risk Workers")
    print_info("Testing: lazy spawn, queues, timeout, recycle and cancellation")
    cmd = _build_pytest_cmd(
        "backend/test_scripts/test_services/test_risk_spawn_worker.py",
        test_names,
    )
    return run_command(cmd, "Risk worker tests", verbose=verbose)


def services_risk_oracle(verbose: bool = False, test_names: list = None) -> bool:
    """Pin hand-written risk mathematics against riskfolio, NumPy and SciPy."""
    print_section("Services: Risk Metrics Oracle")
    print_info("Testing: risk/metrics.py and risk/rolling.py against independent references")
    print_info("Guards: the four name traps, undefined-window semantics, matrix/scalar consistency")
    print_info("Note: riskfolio is imported here and only here — never in the web process")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_risk_metrics_oracle.py", test_names)
    return run_command(cmd, "Risk metrics oracle tests", verbose=verbose)


def services_risk_rolling_windows(verbose: bool = False, test_names: list = None) -> bool:
    """Pin the windows counted in calendar days against the scalar risk functions in a loop."""
    print_section("Services: Risk Rolling Windows")
    print_info("Testing: risk/rolling.py dated windows, positions, ratios and comparisons, window by window")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_risk_rolling_windows.py", test_names)
    return run_command(cmd, "Risk rolling windows tests", verbose=verbose)


def services_risk_trajectory(verbose: bool = False, test_names: list = None) -> bool:
    """Test the trajectory, its instants, tracks and four layers, the returns by calendar year, the day that closes a period, and the benchmark beside it, through the risk service."""
    print_section("Services: Risk Trajectory")
    print_info("Testing: risk/trajectory.py and risk/portfolio_track.py, the four layers, and their one preparation per window; risk/yearly.py; closing_move of risk/level_chain.py; risk/benchmark_days.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_risk_trajectory.py", test_names)
    for name in ("test_risk_trajectory_portfolio.py", "test_risk_trajectory_service.py", "test_risk_yearly_returns.py", "test_risk_closing_move.py", "test_risk_benchmark_days.py"):
        cmd.insert(cmd.index("-v"), f"backend/test_scripts/test_services/{name}")
    return run_command(cmd, "Risk trajectory tests", verbose=verbose)


def services_risk_quote_days(verbose: bool = False, test_names: list = None) -> bool:
    """Test the quote days of several assets read together, against the preparation of each one alone."""
    print_section("Services: Risk Quote Days")
    print_info("Testing: risk/eligibility.py, quote_days and the facts of a window, and the statements of load_held_history")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_risk_quote_days.py", test_names)
    return run_command(cmd, "Risk quote days tests", verbose=verbose)


def services_risk_zero_price(verbose: bool = False, test_names: list = None) -> bool:
    """Test a held asset with a price of zero through every surface of the risk page (TJ-B6)."""
    print_section("Services: Risk Of An Asset With A Price Of Zero (TJ-B6)")
    print_info("Testing: RiskService.execute and asset_eligibility, and the risk signals of the price query")
    print_info("Tests: every request answers, the portfolio keeps the days of the asset left out, the tracks lose only the windows that hold the zero, the weight left out (private SQLite files)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_risk_zero_price.py", test_names)
    return run_command(cmd, "Risk of an asset with a price of zero tests", verbose=verbose)


def services_risk_sliced_portfolio(verbose: bool = False, test_names: list = None) -> bool:
    """Test what a slice of the portfolio reads: its own series in historical mode, today's holdings elsewhere (TJ-P2a)."""
    print_section("Services: Risk Of A Slice Of The Portfolio (TJ-P2a)")
    print_info("Testing: RiskService.execute on a portfolio scope with asset_ids (risk/scope.py, risk/results.py)")
    print_info("Tests: the four readers of the slice's own series, sold assets included, the assets each measure names, a day without a value, another user's asset (private SQLite files)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_risk_sliced_portfolio.py", test_names)
    return run_command(cmd, "Risk of a slice of the portfolio tests", verbose=verbose)


def services_risk_all(verbose: bool = False, test_names: list = None) -> bool:
    """Run the complete risk-analysis service test set."""
    print_section("Services: Risk Analysis")
    print_info("Testing canonical series, analytics, QuantLib, Riskfolio and workers")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *RISK_SERVICE_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "Risk analysis service tests", verbose=verbose)


def services_series_preparation(verbose: bool = False, test_names: list = None) -> bool:
    """Test canonical target-currency valuation and return preparation."""
    print_section("Services: Canonical Series Preparation")
    print_info("Testing: joint calendar, FX/price provenance, annualization and fingerprints")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_series_preparation.py", test_names)
    return run_command(cmd, "Canonical series preparation tests", verbose=verbose)


def services_union_calendar(verbose: bool = False, test_names: list = None) -> bool:
    """Test the preparation on the union calendar, each asset from its own first price."""
    print_section("Services: Union Calendar Series")
    print_info("Testing: union calendar and its id, first price days, reference days, parity with today's mode")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_market_series_union_calendar.py", test_names)
    return run_command(cmd, "Union calendar series tests", verbose=verbose)


def services_signal_registry(verbose: bool = False, test_names: list = None) -> bool:
    """Test SignalPlugin base, strict registry and discovery."""
    print_section("Services: Signal Plugin Registry")
    print_info("Testing: library-agnostic SignalPlugin + strict discovery")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_registry.py", test_names)
    return run_command(cmd, "Signal plugin registry tests", verbose=verbose)


def services_signal_runtime(verbose: bool = False, test_names: list = None) -> bool:
    """Test composite-stack fail-fast and startup integration."""
    print_section("Services: Signal Runtime")
    print_info("Testing: pandas-ta-classic + TA-Lib fail-fast")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_runtime.py", test_names)
    return run_command(cmd, "Signal runtime tests", verbose=verbose)


def services_signal_contracts(verbose: bool = False, test_names: list = None) -> bool:
    """Test auto-discovered test-only signal plugin fixtures."""
    print_section("Services: Signal Plugin Contracts")
    print_info("Testing: line, band/composite, warm-up, failure and event fixtures")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_contracts.py", test_names)
    return run_command(cmd, "Signal plugin contract tests", verbose=verbose)


def services_signal_service(verbose: bool = False, test_names: list = None) -> bool:
    """Test SignalService planning, availability, execution and slicing."""
    print_section("Services: Signal Service")
    print_info("Testing: dedup, warm-up, coverage, gaps, events, isolation and output validation")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_service.py", test_names)
    return run_command(cmd, "Signal service tests", verbose=verbose)


def services_signal_annotations(verbose: bool = False, test_names: list = None) -> bool:
    """Test cross/threshold annotation primitives."""
    print_section("Services: Signal Annotations")
    print_info("Testing: extended-range crossing, gaps, observed-only, dedup and sampling")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_annotations.py", test_names)
    return run_command(cmd, "Signal annotation tests", verbose=verbose)


def services_signal_aggregation(verbose: bool = False, test_names: list = None) -> bool:
    """Z-29r: the one home of the signals' per-bucket selection rule (services/signals/aggregation.py) and AI Export through it."""
    print_section("Services: Signal Aggregation (Z-29r)")
    print_info("Testing: backend/app/services/signals/aggregation.py (Selector, SCALAR_PROFILE_SELECTORS, BAND_ENVELOPE_SELECTORS, select_point, scalar_representative, band_envelope)")
    print_info("Parity: timeSeriesAggregation.ts (selectSignalRepresentative, bandRepresentative, the envelope) and fixtures/signals/aggregation_profiles.v1.json")
    print_info("One home: ai_export/temporal/aggregators.py goes through the module, its outputs unchanged")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_aggregation.py", test_names)
    return run_command(cmd, "Signal aggregation tests", verbose=verbose)


def services_signal_plugins_core(verbose: bool = False, test_names: list = None) -> bool:
    """Test EMA, RSI, MACD and Bollinger production plugins."""
    print_section("Services: Core Signal Plugins")
    print_info("Testing: TA-Lib delegation, numerical parity, warm-up and canonical output")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_plugins_core.py", test_names)
    return run_command(cmd, "Core signal plugin tests", verbose=verbose)


def services_signal_plugins_close_only(verbose: bool = False, test_names: list = None) -> bool:
    """Test SMA, ROC, StochRSI, KAMA and PPO plugins."""
    print_section("Services: Close-only Signal Plugins")
    print_info("Testing: TA-Lib delegation, warm-up, composite output and Asset/FX parity")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_plugins_close_only.py", test_names)
    return run_command(cmd, "Close-only signal plugin tests", verbose=verbose)


def services_signal_plugins_ohlc(verbose: bool = False, test_names: list = None) -> bool:
    """Test ATR, ADX, NATR, Aroon, Donchian and CCI plugins."""
    print_section("Services: OHLC Signal Plugins")
    print_info("Testing: strict input coverage, TA-Lib delegation, Donchian native path and warm-up")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_plugins_ohlc.py", test_names)
    return run_command(cmd, "OHLC signal plugin tests", verbose=verbose)


def services_signal_plugins_volume(verbose: bool = False, test_names: list = None) -> bool:
    """Test OBV and MFI plugins."""
    print_section("Services: Volume Signal Plugins")
    print_info("Testing: zero/missing volume, OBV rebasing, MFI levels and TA-Lib delegation")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_plugins_volume.py", test_names)
    return run_command(cmd, "Volume signal plugin tests", verbose=verbose)


def services_signal_plugin_matrix(verbose: bool = False, test_names: list = None) -> bool:
    """Run the uniform 17-plugin regression matrix."""
    print_section("Services: Full Signal Plugin Matrix")
    print_info("Testing: all 17 plugins, domains, fields, gaps, boundaries and isolation")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_signal_plugin_matrix.py", test_names)
    return run_command(cmd, "Full signal plugin matrix", verbose=verbose)


def services_asset_signals(verbose: bool = False, test_names: list = None) -> bool:
    """Test AssetSourceManager signal integration."""
    print_section("Services: Asset Signals")
    print_info("Testing: extended bulk load, FX-before-compute, signal-only payload and isolation")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_signals.py", test_names)
    return run_command(cmd, "Asset signal service tests", verbose=verbose)


def services_period_changes(verbose: bool = False, test_names: list = None) -> bool:
    """Test the MF-P2 fixed-period changes of asset prices and FX rates."""
    print_section("Services: Period Changes (MF-P2)")
    print_info("Testing: assets/period_changes.py (get_period_changes_bulk), fx/period_changes.py (get_fx_period_changes_bulk)")
    print_info("Parity: the Assets page's computePeriodDelta on the price query's series, the FX page's on per-day conversions")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_period_changes.py", test_names)
    return run_command(cmd, "Period changes service tests", verbose=verbose)


def services_provider_contracts(verbose: bool = False, test_names: list = None) -> bool:
    """Test provider interface contracts (FX, Asset, BRIM)."""
    print_section("Services: Provider Contract Tests")
    print_info("Testing: Interface compliance for ALL registered providers (offline, no HTTP)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_contracts.py", test_names)
    return run_command(cmd, "Provider contract tests", verbose=verbose)


def services_provider_policy(verbose: bool = False, test_names: list = None) -> bool:
    """Test where the asset providers stand in the asset search (F21): tier, priority and search order."""
    print_section("Services: Asset Provider Policy")
    print_info("Testing: LIBREFOLIO_ASSET_PROVIDERS_PREMIUM/ORDER, provider_policy (tier, priority, search order), AssetSourceProvider declarations, AssetSearchService.search order (offline, no DB)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_policy.py", test_names)
    return run_command(cmd, "Asset provider policy tests", verbose=verbose)


def services_providers_enabled(verbose: bool = False, test_names: list = None) -> bool:
    """Test the instance allow-lists of the asset and FX providers (project 76, X1)."""
    print_section("Services: Providers Enabled")
    print_info("Testing: LIBREFOLIO_ASSET_PROVIDERS_ENABLED / LIBREFOLIO_FX_PROVIDERS_ENABLED, the registry hook, lists, assignments, routes, prices, refresh, FX sync, search, plugin settings and groups")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_providers_enabled.py", test_names)
    return run_command(cmd, "Providers enabled tests", verbose=verbose)


def services_call_counter(verbose: bool = False, test_names: list = None) -> bool:
    """Test the per-instance call counter of the plugins that call an external service (project 76, U1)."""
    print_section("Services: Plugin Call Counter")
    print_info("Testing: window_starts/window_end in UTC, one atomic upsert per call, window resets, limits (refused and not counted, the window ending last named, 0 = stopped), database failure lets the call go, read_counts never writes, two processes on one file")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_call_counter.py", test_names)
    return run_command(cmd, "Plugin call counter tests", verbose=verbose)


def services_call_limits_assets(verbose: bool = False, test_names: list = None) -> bool:
    """Test the asset boundary counting and limiting the calls of a plugin to its external service (project 76, U2)."""
    print_section("Services: Asset Call Limits")
    print_info("Testing: assets/core.py (call_provider, call_owner), assets/base.py (calls_external_service, AssetCallLimitError), plugin_settings/groups (shares_credits)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_call_limits_assets.py", test_names)
    return run_command(cmd, "Asset call limit tests", verbose=verbose)


def services_call_limits_fx(verbose: bool = False, test_names: list = None) -> bool:
    """Test the FX boundary counting and limiting the calls of a plugin to its external service (project 76, U3)."""
    print_section("Services: FX Call Limits")
    print_info("Testing: fx/runtime.py (call_fx_provider), fx/base.py (calls_external_service, FXCallLimitError), platform/call_counter.py (call_owner), platform/provider_cooldown.py (the limit pause), fx/catalog.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_call_limits_fx.py", test_names)
    return run_command(cmd, "FX call limit tests", verbose=verbose)


def services_enricher_call_limits(verbose: bool = False, test_names: list = None) -> bool:
    """Test the enrichers' read boundary counting and limiting the calls of a plugin to its external service (project 76, K1)."""
    print_section("Services: Enricher Call Limits")
    print_info("Testing: enrichers/refresh.py (read_bindings), platform/call_counter.py (count_and_check, call_owner)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_call_limits.py", test_names)
    return run_command(cmd, "Enricher call limit tests", verbose=verbose)


def services_enricher_shared_calls(verbose: bool = False, test_names: list = None) -> bool:
    """Test the calls an enricher makes outside its reads, counted on the credit-sharing group it reads (lane 82, lot CG-C)."""
    print_section("Services: Enricher Shared Calls")
    print_info("Testing: backend/app/services/enrichers/admission.py (recognize, search, the search and test routes)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_shared_calls.py", test_names)
    return run_command(cmd, "Enricher Shared Calls tests", verbose=verbose)


def services_coingecko_prices(verbose: bool = False, test_names: list = None) -> bool:
    """Test the CoinGecko provider's prices (project 76, P2): current, in bulk, the daily history, freshness."""
    print_section("Services: CoinGecko Prices")
    print_info("Testing: asset_source_providers/coingecko/plugin.py (get_current_value, get_current_values_bulk, get_history_value, current_min_refresh_seconds)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_coingecko_prices.py", test_names)
    return run_command(cmd, "CoinGecko prices tests", verbose=verbose)


def services_provider_attribution(verbose: bool = False, test_names: list = None) -> bool:
    """Test a provider's attribution line, CoinGecko's «Powered by CoinGecko» (project 76, P4)."""
    print_section("Services: Provider Attribution")
    print_info("Testing: schemas/provider.py (FAProviderAttribution, FAProviderInfo.attribution), assets/base.py, coingecko/plugin.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_attribution.py", test_names)
    return run_command(cmd, "Provider attribution tests", verbose=verbose)


def services_coingecko_search(verbose: bool = False, test_names: list = None) -> bool:
    """Test the CoinGecko provider's search, metadata and page, and the COINGECKO_ID input type (project 76, P3)."""
    print_section("Services: CoinGecko Search")
    print_info("Testing: asset_source_providers/coingecko/plugin.py (search, fetch_asset_metadata, get_asset_url), db/models.py ProviderInputType.COINGECKO_ID, assets/base.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_coingecko_search.py", test_names)
    return run_command(cmd, "CoinGecko search tests", verbose=verbose)


def services_search_result_icon(verbose: bool = False, test_names: list = None) -> bool:
    """Test the icon a search result may carry (project 76, S3)."""
    print_section("Services: Search Result Icon")
    print_info("Testing: schemas/provider.py FAProviderSearchResultItem.icon_url, assets/search.py (search and search_stream)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_search_result_icon.py", test_names)
    return run_command(cmd, "Search result icon tests", verbose=verbose)


def services_refresh_history_starts(verbose: bool = False, test_names: list = None) -> bool:
    """Test the first day a source has prices for, in the refresh's outcome (project 76, P2b)."""
    print_section("Services: Refresh History Starts")
    print_info("Testing: assets/refresh.py (FARefreshResult.history_starts), schemas/prices.py, coingecko/plugin.py (Demo vs Pro)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_refresh_history_starts.py", test_names)
    return run_command(cmd, "Refresh history starts tests", verbose=verbose)


def services_coingecko_provider(verbose: bool = False, test_names: list = None) -> bool:
    """Test the CoinGecko provider (project 76, P1): its shared group, its settings and parameters, the SDK's door."""
    print_section("Services: CoinGecko Provider")
    print_info("Testing: asset_source_providers/coingecko/plugin.py, services/coingecko (sdk, currencies), plugin_settings/groups/coingecko.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_coingecko_provider.py", test_names)
    return run_command(cmd, "CoinGecko provider tests", verbose=verbose)


def services_field_missing_phrase(verbose: bool = False, test_names: list = None) -> bool:
    """Test a settings field's own phrase for the «to configure» window (project 76, N3a2)."""
    print_section("Services: Field Missing Phrase")
    print_info("Testing: plugin_settings/fields.py (PluginSettingField.missing_key), service._field_read")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_field_missing_phrase.py", test_names)
    return run_command(cmd, "Field missing phrase tests", verbose=verbose)


def services_call_limit_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test the call limits as core settings of their owner, and their usage in the catalogue (project 76, U4)."""
    print_section("Services: Call Limit Settings")
    print_info("Testing: plugin_settings/call_limits.py, register(), register_group(), readiness.plugin_may_be_unconfigured, catalogue call_usage, call_counter.read_counts_many, mockcount")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_call_limit_settings.py", test_names)
    return run_command(cmd, "Call limit settings tests", verbose=verbose)


def services_synthetic_yield(verbose: bool = False, test_names: list = None) -> bool:
    """Test synthetic yield calculation for SCHEDULED_YIELD assets."""
    print_section("Services: Synthetic Yield Calculation")
    print_info("Testing: SCHEDULED_YIELD asset valuation (ACT/365 SIMPLE interest)")
    print_info("Covers: Rate lookup, accrued interest, full valuation, DB integration, the accrual golden (33 schedules, every number)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_synthetic_yield.py", test_names)
    return run_command(cmd, "Synthetic yield tests", verbose=verbose)


def services_scheduled_investment_cost_bounds(verbose: bool = False, test_names: list = None) -> bool:
    """R13-SEC7-2: the Scheduled Investment provider's cost."""
    print_section("Services: Scheduled Investment Cost Bounds (R13-SEC7-2)")
    print_info("Testing: scheduled_investment/plugin.py (COMPOUND late interest closed form, late history, cache cap, late horizon)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduled_investment_cost_bounds.py", test_names)
    return run_command(cmd, "Scheduled investment cost bounds tests", verbose=verbose)


def services_scheduled_investment_min_start(verbose: bool = False, test_names: list = None) -> bool:
    """MF-SI1: the Scheduled Investment history from "min"."""
    print_section('Services: Scheduled Investment History From "min" (MF-SI1)')
    print_info('Testing: scheduled_investment/plugin.py get_history_value(start_date="min"), explicit-start parity')
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduled_investment_min_start.py", test_names)
    return run_command(cmd, "Scheduled investment min start tests", verbose=verbose)


def services_scheduled_investment_late_alignment(verbose: bool = False, test_names: list = None) -> bool:
    """J's note on R13-SEC7-2: one late value per day, whoever reads it."""
    print_section("Services: Scheduled Investment Late Alignment")
    print_info("Testing: scheduled_investment/plugin.py COMPOUND late interest: current value = history close = settlement = closed form, by str")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduled_investment_late_alignment.py", test_names)
    return run_command(cmd, "Scheduled investment late alignment tests", verbose=verbose)


def services_synthetic_yield_integration(verbose: bool = False, test_names: list = None) -> bool:
    """Test E2E synthetic yield integration scenarios."""
    print_section("Services: Synthetic Yield Integration E2E")
    print_info("Testing: ScheduledInvestmentProvider end-to-end scenarios")
    print_info("Scenarios: P2P loan (grace + late), bond compound quarterly, mixed SIMPLE/COMPOUND")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_synthetic_yield_integration.py", test_names)
    return run_command(cmd, "Synthetic yield integration E2E tests", verbose=verbose)


def services_transaction(verbose: bool = False, test_names: list = None) -> bool:
    """Test TransactionService CRUD operations, balance validation, and link resolution."""
    print_section("Services: Transaction Service")
    print_info("Testing: backend/app/services/transactions/transaction_service.py")
    print_info("Tests: CRUD, balance validation, link resolution, balance queries")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_service.py", test_names)

    return run_command(cmd, "Transaction service tests", verbose=verbose)


def services_transaction_cost_basis_rule(verbose: bool = False, test_names: list = None) -> bool:
    """Test which transaction rows need a cost basis (read from TX_TYPE_METADATA) and when a batch holds them to it."""
    print_section("Services: Transaction Cost Basis Rule")
    print_info("Testing: backend/app/services/transactions/validation.py (_requires_cost_basis) + batch_costs.py (validate_cost_basis)")
    print_info("Tests: the rule follows TX_TYPE_METADATA; creates without a cost refused on their row; updates held to it when they change type, quantity or cost; notes/tags edits of rows stored without a cost")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_cost_basis_rule.py", test_names)
    return run_command(cmd, "Transaction cost basis rule tests", verbose=verbose)


def services_balance_validator_cash_rule(verbose: bool = False, test_names: list = None) -> bool:
    """Test the batch balance validator's cash rule (W6-12): the opening cash of a broker without the overdraft flag, and the walk against the frozen one."""
    print_section("Services: Balance Validator Cash Rule")
    print_info("Testing: backend/app/services/transactions/balances.py (_validate_broker_balances) over financial_math/native_cash.py (first_negative_cash)")
    print_info("Tests: a negative opening cash with no transaction from from_date refused without the overdraft flag; the error fields, batch index, same-day and cash-vs-asset order; a differential against a frozen copy of the old walk")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_balance_validator_cash_rule.py", test_names)
    return run_command(cmd, "Balance validator cash rule tests", verbose=verbose)


def services_broker_update_bulk_refusal(verbose: bool = False, test_names: list = None) -> bool:
    """Test that BrokerService.update_bulk puts a refused item back in the session itself (checkpoint 6)."""
    print_section("Services: Broker update_bulk Refusal")
    print_info("Testing: backend/app/services/brokers/broker_service.py (update_bulk)")
    print_info("Tests: a refused overdraft/shorting turn-off leaves the broker exactly as it was, in the session and after a caller's commit on a partial success; valid turn-offs, rename-only, unknown id, access denied and duplicate name keep their results")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_broker_update_bulk_refusal.py", test_names)
    return run_command(cmd, "Broker update_bulk refusal tests", verbose=verbose)


def services_linked_adjustment_pair(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a batch refuses to link two ADJUSTMENTs (pairAdjustmentNotAllowed), and what it still lets through."""
    print_section("Services: Linked Adjustment Pair")
    print_info("Testing: backend/app/services/transactions/validation.py (_validate_linked_pair) + batch_creates.py (the link_uuid groups)")
    print_info("Tests: two ADJUSTMENTs under one link_uuid refused on the first create, commit and validate; a TRANSFER pair, the Bulk promote, unlinked ADJUSTMENTs and stored pairs untouched; the message in 4 languages")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_linked_adjustment_pair.py", test_names)
    return run_command(cmd, "Linked adjustment pair tests", verbose=verbose)


def services_transaction_charges(verbose: bool = False, test_names: list = None) -> bool:
    """Test the rules of the link of a charge (FEE, TAX) to its parent transaction (project 66, lot R2)."""
    print_section("Services: Transaction Charges")
    print_info("Testing: backend/app/services/transactions/charges.py + schemas/transactions/type_metadata.py (charge_role)")
    print_info(
        "Tests: the charge and parent type lists of the type table; each rule of a link (type, pair, parent found, broker, asset) in order; date and currency free; a parent with charges keeps a parent type; the reader of the charges of some parents through idx_transactions_parent; the messages in 4 languages"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_charges.py", test_names)
    return run_command(cmd, "Transaction charges tests", verbose=verbose)


def services_transaction_charge_links(verbose: bool = False, test_names: list = None) -> bool:
    """Test the batch stage that links a charge to its parent (project 66, lot R3)."""
    print_section("Services: Transaction Charge Links")
    print_info("Testing: backend/app/services/transactions/charges.py (link_charges) + the create items (ref, parent_ref, parent_transaction_id)")
    print_info("Tests: a parent created in the batch or saved; unknown or duplicated names; a parent missing, not visible or deleted by the batch; the rules on the final state; the messages in 4 languages")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_charge_links.py", test_names)
    return run_command(cmd, "Transaction charge links tests", verbose=verbose)


def services_transaction_charge_edits(verbose: bool = False, test_names: list = None) -> bool:
    """Test the deletes and updates of linked charges and their parents (project 66, lots R4 and R5)."""
    print_section("Services: Transaction Charge Edits")
    print_info("Testing: backend/app/services/transactions/charges.py (link_charges: unlink, relink, deleted parents, touched parents) + the update items")
    print_info("Tests: a parent deleted with its charges left is refused; deleted with them, or with them unlinked, goes; updates link, unlink and relink; a promoted parent with charges is refused; a broker with linked rows is deleted")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_charge_edits.py", test_names)
    return run_command(cmd, "Transaction charge edits tests", verbose=verbose)


def services_linked_cash_pair(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a batch refuses a linked CASH_TRANSFER or FX_CONVERSION that contradicts its type (W6-7)."""
    print_section("Services: Linked Cash Pair")
    print_info("Testing: backend/app/services/transactions/validation.py (_validate_linked_pair) + batch_creates.py (the link_uuid groups)")
    print_info("Tests: a CASH_TRANSFER pair in two currencies or with amounts that are not opposite, and an FX_CONVERSION in one currency, refused on the first create (commit and validate); coherent pairs and stored pairs untouched; the rule follows TX_TYPE_METADATA; the messages in 4 languages")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_linked_cash_pair.py", test_names)
    return run_command(cmd, "Linked cash pair tests", verbose=verbose)


def services_transaction_clear_notes(verbose: bool = False, test_names: list = None) -> bool:
    """Test that an update sending an empty description or empty tags clears them (1.5, FM-14)."""
    print_section("Services: Transaction Clear Notes")
    print_info("Testing: backend/app/services/transactions/batch_edits.py (_apply_update_values, validate_updated_pairs)")
    print_info("Tests: null, [], an empty text and spaces only clear; a field left out stays; one row of a pair emptied alone is refused, both rows go")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_clear_notes.py", test_names)
    return run_command(cmd, "Transaction clear notes tests", verbose=verbose)


def services_generic_csv_cost_todo(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the generic CSV asks for an inherited cost only where it is missing: a typed 0 is a cost (W6-5)."""
    print_section("Services: Generic CSV Cost Todo")
    print_info("Testing: backend/app/services/brim_providers/broker_generic_csv/plugin.py (needs_cost_basis_todo)")
    print_info("Tests: an incoming ADJUSTMENT with a cost of 0 is not asked again; without a cost it is; an outgoing one and other types never are; the todos of a parsed file")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_generic_csv_cost_todo.py", test_names)
    return run_command(cmd, "Generic CSV cost todo tests", verbose=verbose)


def services_generic_csv_columns(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the generic CSV reads FX_CONVERSION pairs, tags, the cost basis and the asset columns, and words its six new notices (PV-X0)."""
    print_section("Services: Generic CSV Columns")
    print_info("Testing: backend/app/services/brim_providers/broker_generic_csv/plugin.py (link, tags, cost_basis*, asset_isin/symbol/name) + the importWizard.brimNotice.generic_* texts")
    print_info(
        "Tests: type names; FX pairs by link (uuid, orphans, positions after removal, a charge on a leg); TRANSFER and CASH_TRANSFER refused with a notice; tags; cost basis, currency and mode; the direct asset columns and their identity; the new sample; the six notices in 4 languages and as the plugin's message"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_generic_csv_columns.py", test_names)
    return run_command(cmd, "Generic CSV columns tests", verbose=verbose)


def services_transfer_pair_order(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a linked TRANSFER / CASH_TRANSFER arriving before it departs is saved as sent and warned (pairArrivalBeforeDeparture)."""
    print_section("Services: Transfer Pair Order")
    print_info("Testing: backend/app/services/transactions/batch_creates.py (resolve_create_links) + batch_edits.py (validate_updated_pairs) + TXBatchResponse.warnings")
    print_info("Tests: arrival dated before departure on create and on a date edit gives a non-blocking warning; equal/normal order, FX_CONVERSION, ADJUSTMENT, unlinked rows and untouched stored pairs give none; the data is saved as sent; the message in 4 languages")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transfer_pair_order.py", test_names)
    return run_command(cmd, "Transfer pair order tests", verbose=verbose)


def services_transaction_decimal_places(verbose: bool = False, test_names: list = None) -> bool:
    """Test how many decimal places a transaction keeps, where a batch refuses more, and the balances summed exactly (C-97a)."""
    print_section("Services: Transaction Decimal Places")
    print_info("Testing: transaction_batch_stages.py (check_decimal_limits) + transactions/balances.py + assets/crud_list.py (held) + BRIMProvider._create_transaction")
    print_info("Tests: quantities read back to 10 decimals; over the limit refused at /validate and /commit on its row, never rounded; exact balances; held set; BRIM parse does not refuse (D2)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_decimal_places.py", test_names)
    return run_command(cmd, "Transaction decimal places tests", verbose=verbose)


def services_brim_parse_pool(verbose: bool = False, test_names: list = None) -> bool:
    """Test that parsing off-loads to a process pool and degrades safely."""
    print_section("Services: BRIM Parse Pool")
    print_info("Testing: backend/app/services/brim/brim_parse_pool.py")
    print_info("Tests: real parse through the pool, pickle round-trip, thread fallback")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_parse_pool.py", test_names)

    return run_command(cmd, "BRIM parse pool tests", verbose=verbose)


def services_memory_limits(verbose: bool = False, test_names: list = None) -> bool:
    """Test how much memory the process may still take, and what a set of processes holds."""
    print_section("Services: Memory Limits")
    print_info("Testing: backend/app/services/platform/memory_limits.py")
    print_info("Tests: the machine's free memory, cgroup v2 and v1 limits, every ancestor, files the kernel can drop, unreadable files, the processes' own share")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_memory_limits.py", test_names)
    return run_command(cmd, "Memory limits tests", verbose=verbose)


def services_memory_cleanup(verbose: bool = False, test_names: list = None) -> bool:
    """Test Python's cleaning of abandoned objects, made rarer once the server has started."""
    print_section("Services: Memory Cleanup")
    print_info("Testing: backend/app/services/platform/memory_cleanup.py")
    print_info("Tests: the last step of the start, what it sets apart, called twice, a ring of abandoned objects still cleaned")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_memory_cleanup.py", test_names)
    return run_command(cmd, "Memory cleanup tests", verbose=verbose)


def services_owned_workers(verbose: bool = False, test_names: list = None) -> bool:
    """Test a spawned worker that its server ends at once, whole, and that leaves with its server."""
    print_section("Services: Owned Workers")
    print_info("Testing: SpawnWorkerPool(owns_workers=True) of backend/app/services/risk/quant/spawn_worker.py, backend/app/services/platform/worker_process.py")
    print_info("Tests: a job cancelled, timed out or crashed, a long request to a worker that starts, the shutdown, a group that cannot be ended, a server killed")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_spawn_worker_owned.py", test_names)
    return run_command(cmd, "Owned workers tests", verbose=verbose)


def services_calculation_pool(verbose: bool = False, test_names: list = None) -> bool:
    """Test a calculation shared out among processes, with small tasks in place of the real ones."""
    print_section("Services: Calculation Pool")
    print_info("Testing: backend/app/services/platform/calculation_pool.py and calculation_chief.py")
    print_info("Tests: who works and in which order, a process killed, a call cancelled, two calls, the memory, a server stopped or killed")

    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *CALCULATION_POOL_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "Calculation pool tests", verbose=verbose)


def services_broker(verbose: bool = False, test_names: list = None) -> bool:
    """Test BrokerService CRUD operations, initial balances, and flag validation."""
    print_section("Services: Broker Service")
    print_info("Testing: backend/app/services/brokers/broker_service.py")
    print_info("Tests: CRUD, initial deposits, get_summary, flag validation")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_broker_service.py", test_names)

    return run_command(cmd, "Broker service tests", verbose=verbose)


def services_user_profile(verbose: bool = False, test_names: list = None) -> bool:
    """Test user profile update service."""
    print_section("Services: User Profile")
    print_info("Testing: backend/app/services/accounts/user_service.py (update_profile)")
    print_info("Tests: Update username/email, uniqueness validation, error handling")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_user_profile.py", test_names)
    return run_command(cmd, "User profile service tests", verbose=verbose)


def services_account_tokens(verbose: bool = False, test_names: list = None) -> bool:
    """Test the single-use account tokens: invites, password resets, e-mail verification, admin setup."""
    print_section("Services: Account Tokens")
    print_info("Testing: backend/app/services/accounts/token_service.py")
    print_info("Tests: hash-only storage, one purpose per token, expiry boundary, atomic single use, revocation, caller-owned transaction, no plaintext in logs")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_account_tokens.py", test_names)
    return run_command(cmd, "Account token service tests", verbose=verbose)


def services_login_throttle(verbose: bool = False, test_names: list = None) -> bool:
    """Test the limit on failed sign-ins (F15): per identifier and per address, its switch."""
    print_section("Services: Login Throttle")
    print_info("Testing: backend/app/services/accounts/login_throttle.py")
    print_info("Tests: 10 failures per identifier and 50 per address in 15 minutes, a refusal not counted, an attempt counted before its check and given back unless wrong, a success forgets the identifier, LIBREFOLIO_LOGIN_LIMIT=off")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_login_throttle.py", test_names)
    return run_command(cmd, "Login throttle service tests", verbose=verbose)


def services_attempt_store(verbose: bool = False, test_names: list = None) -> bool:
    """Test the limits on attempts that outlive the process: their file, its fallback, one count for every process."""
    print_section("Services: Attempt Store")
    print_info("Testing: backend/app/services/platform/attempt_store.py")
    print_info("Tests: the time asleep or off counts, a restart keeps a wait, a date set back, one count over processes, an unusable or damaged file")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_attempt_store.py", test_names)
    return run_command(cmd, "Attempt store service tests", verbose=verbose)


def services_accounts_checks(verbose: bool = False, test_names: list = None) -> bool:
    """Test the accounts' configuration check and its switch: LIBREFOLIO_LOGIN_LIMIT."""
    print_section("Services: Accounts Configuration Checks")
    print_info("Testing: backend/app/config/accounts.py (login_limit_enabled), backend/app/services/accounts/checks.py")
    print_info("Tests: on/off/invalid, the check in CONFIG_CHECKS, the startup audit stopping on an invalid value")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_accounts_checks.py", test_names)
    return run_command(cmd, "Accounts configuration check tests", verbose=verbose)


def services_default_language_variable(verbose: bool = False, test_names: list = None) -> bool:
    """Test LIBREFOLIO_DEFAULT_LANGUAGE: the instance default language until an administrator chose one (CL-10)."""
    print_section("Services: LIBREFOLIO_DEFAULT_LANGUAGE")
    print_info("Testing: backend/app/services/accounts/global_settings_service.py (get_setting_value), settings_service.py (readers, get_or_create_user_settings), email/flows.py")
    print_info("Tests: the variable wins over a row nobody saved, the administrator's row wins even when it says en, the emails and a new account follow")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_default_language_variable.py", test_names)
    return run_command(cmd, "Default language variable tests", verbose=verbose)


def services_default_currency_timezone_variables(verbose: bool = False, test_names: list = None) -> bool:
    """Test LIBREFOLIO_DEFAULT_CURRENCY and LIBREFOLIO_DEFAULT_TIMEZONE: the instance defaults until an administrator chose them (CL-13)."""
    print_section("Services: LIBREFOLIO_DEFAULT_CURRENCY and LIBREFOLIO_DEFAULT_TIMEZONE")
    print_info("Testing: backend/app/config/accounts.py (default_currency, default_timezone), global_settings_service.py (effective_stored_value, get_setting_value), settings_service.py, scheduler/settings.py")
    print_info("Tests: the readers, the per-key rule (row missing or never saved gives way, an administrator's save wins even as the default), the settings page, the scheduler, a new account's currency")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_default_currency_timezone_variables.py", test_names)
    return run_command(cmd, "Default currency and timezone variables tests", verbose=verbose)


def services_registration(verbose: bool = False, test_names: list = None) -> bool:
    """Test who may create an account: registration modes, invitations, the user limit, and their variables."""
    print_section("Services: Registration")
    print_info("Testing: backend/app/services/accounts/registration_service.py, backend/app/config/accounts.py, the registration_mode setting")
    print_info("Tests: the four variables, the effective mode (variable over row, invalid closes), usage, invitations, every register_user branch, the limit under a race, bcrypt off the loop")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_registration_service.py", test_names)
    return run_command(cmd, "Registration service tests", verbose=verbose)


def services_account_links(verbose: bool = False, test_names: list = None) -> bool:
    """Test the account links administrators see (lot UA3): their state, the names they refer to, their revocation."""
    print_section("Services: Account Links")
    print_info("Testing: backend/app/services/accounts/account_links.py")
    print_info("Tests: link_state order (revoked, used, expired, open; retired reads revoked), list_links newest first with usernames, revoke_link revoked/not_found/not_revocable, flush without commit")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_account_links.py", test_names)
    return run_command(cmd, "Account links service tests", verbose=verbose)


def services_admin_bootstrap(verbose: bool = False, test_names: list = None) -> bool:
    """Test F02, the initial administrator: its variables, the startup bootstrap, the setup link, setup-link."""
    print_section("Services: Initial Administrator (F02)")
    print_info("Testing: backend/app/config/accounts.py admin_bootstrap_config, services/accounts/bootstrap_admin_service.py, token_service.issue_token(token=), user_usage, scripts/user_cli.py setup-link")
    print_info("Tests: the variables and their errors, created/ignored/pending/rearmed/expired, two workers, the link logged once and emailed, setup completed, the waiting administrator in the usage")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_admin_bootstrap.py", test_names)
    return run_command(cmd, "Initial administrator tests", verbose=verbose)


def services_owner_email_change(verbose: bool = False, test_names: list = None) -> bool:
    """Test A5-1b part 2: the instance owner's flag, the startup sync and the confirmation link of its new address."""
    print_section("Services: Instance Owner Email Change (A5-1b)")
    print_info("Testing: services/accounts/instance_owner.py (run_owner_sync, deliver_owner_change_link, startup_owner_sync, owner_change_status), user_service.account_protection, bootstrap_admin_service, email messages, the owner-sync startup step")
    print_info("Tests: the owner flag and the protection rule, each branch of the sync (heal, same, conflict, live link, new link by email, no link in the log), the status, the four-language email, the step order")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_owner_email_change.py", test_names)
    return run_command(cmd, "Instance owner email change tests", verbose=verbose)


def services_email_change(verbose: bool = False, test_names: list = None) -> bool:
    """Test project 71, block 2: the change of address a user asks for from Profile."""
    print_section("Services: Profile Email Change (project 71)")
    print_info("Testing: services/accounts/email_change.py, user_service.py (revoke_pending_email_change, email_refusal, move_email), api/v1/auth.py change_password")
    print_info("Tests: the revocations and the helpers; the request, resend, cancel, limits, the click with the account's session (D10), two clicks, refusals at the click, link_flow, pending_ids, the logs")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_change.py", test_names)
    return run_command(cmd, "Profile email change tests", verbose=verbose)


def services_owner_assignment(verbose: bool = False, test_names: list = None) -> bool:
    """Test A5-2: a restore on a managed instance gives the instance to the owner the administrator chose."""
    print_section("Services: Owner Assignment after a Restore (A5-2)")
    print_info("Testing: services/accounts/instance_owner.py assign_owner_and_send_reset, auth_service.unusable_password_hash, user_service.create_password_reset(email=)")
    print_info(
        "Tests: the four precondition codes, the owner flag moved, an unusable password and ended sessions, the planted tokens of a backup neutralised (the four attacks), one new reset link (sent; link_only; the link in no log line and never in the result), a second call starting again, two calls at once"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_owner_assignment.py", test_names)
    return run_command(cmd, "Owner assignment tests", verbose=verbose)


def services_owner_link(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-C6: the owner's link in no log, sent again on request, and its state for the hosting panel."""
    print_section("Services: Instance Owner Link (OD-C6)")
    print_info("Testing: services/accounts/instance_owner.py (resend_owner_link, owner_link_status, owner_email_confirmed, the two deliveries), token_service.mark_sent, email/delivery.py _redacted, the reprs of IssuedToken and EmailContent")
    print_info(
        "Tests: no token in any log line, sent_at only after the email went, the checks that leave the old link valid, the refusals that lose both links, what counts as pending, sent / unsent / expired / none; which opened link confirms the owner's address, what a hand-over deletes, nothing else that deletes a link"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_owner_link.py", test_names)
    return run_command(cmd, "Instance owner link tests", verbose=verbose)


def services_user_limit(verbose: bool = False, test_names: list = None) -> bool:
    """Test A5-7: the accounts over LIBREFOLIO_MAX_USERS, and the administrator's choice of who keeps the access."""
    print_section("Services: Over the User Limit (A5-7)")
    print_info("Testing: services/accounts/user_limit_service.py over_limit_state, list_for_choice, resolve")
    print_info("Tests: the state only when active > limit (never for a limit that cannot be read), the protected accounts, the example of 5 accounts and a limit of 3, nothing deleted, the refusals, the invitations revoked only as far as needed, one commit")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_user_limit.py", test_names)
    return run_command(cmd, "User limit tests", verbose=verbose)


def services_user_limit_api(verbose: bool = False, test_names: list = None) -> bool:
    """Test A5-7: the guard and the two routes of the state over the user limit, on the app in process."""
    print_section("Services: Over the User Limit on the API (A5-7)")
    print_info("Testing: api/v1/user_limit.py refuse_when_over_limit and its lists, GET /users/over-limit, POST /users/over-limit/resolve")
    print_info(
        "Tests: 423 user_limit_exceeded for an ordinary user, the allowed routes, the administrator's choice and backup, the order of the guards, an instance not over the limit or with an unreadable limit changes no answer, the lists pinned, exact keys, the refusals with their codes, the example through the API"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_user_limit_api.py", test_names)
    return run_command(cmd, "User limit API tests", verbose=verbose)


def services_email_case(verbose: bool = False, test_names: list = None) -> bool:
    """Test P18: email addresses unique regardless of A–Z case, in the rule, the index, the lookups and the writes."""
    print_section("Services: Email Addresses Regardless of Case (P18)")
    print_info("Testing: user_service.email_fold/same_email, the index ux_users_email_lower, get_user_by_email and get_user_by_username_or_email, create_user, register_user, update_profile, the F02 bootstrap")
    print_info("Tests: A–Z folded and nothing else, the index refusing a case variant through the ORM and plain SQL, lookups in any case, case-only changes of one's own address, the non-ASCII limit")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_case.py", test_names)
    return run_command(cmd, "Email case tests", verbose=verbose)


def services_username_rules(verbose: bool = False, test_names: list = None) -> bool:
    """Test A-21a, rules 1 and 2: no new username with an @, no address that is another account's username."""
    print_section("Services: Username Rules (A-21a)")
    print_info("Testing: config/accounts.py admin_bootstrap_config, user_service.create_user/update_profile, register_user, scripts/user_cli.py create-user/set-email")
    print_info("Tests: the @ refused in every new username and nothing else of the character set, legacy names left as they are, an address equal to a username refused in any A–Z case")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_username_rules.py", test_names)
    return run_command(cmd, "Username rules tests", verbose=verbose)


def services_account_protection(verbose: bool = False, test_names: list = None) -> bool:
    """Test A5-1: on a managed instance the account of LIBREFOLIO_ADMIN_EMAIL is protected; the command line is not bound by it."""
    print_section("Services: Account Protection (A5-1)")
    print_info("Testing: config/accounts.py owner_admin_email, user_service.account_protection, scripts/user_cli.py deactivate and demote")
    print_info("Tests: the reader never raises, the managed profile protects the address of the variable in any A-Z case, any other profile or an unusable variable protects nobody, the command line and the deleting service stay above the protection")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_account_protection.py", test_names)
    return run_command(cmd, "Account protection tests", verbose=verbose)


def services_username_lookup(verbose: bool = False, test_names: list = None) -> bool:
    """Test A-21a, rule 3: the sign-in's lookup reads an identifier with an @ as an address first."""
    print_section("Services: Username Lookup (A-21a)")
    print_info("Testing: user_service.get_user_by_username_or_email")
    print_info("Tests: an address finds its owner before a legacy name written like it, in both orders of the rows; the exact legacy fallback; without an @ a username only, exact")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_username_lookup.py", test_names)
    return run_command(cmd, "Username lookup tests", verbose=verbose)


def services_whats_new(verbose: bool = False, test_names: list = None) -> bool:
    """Test C-54, «What's new since your last version»: the base release, who has something new to see, create_user and mark_seen."""
    print_section("Services: What's New (C-54)")
    print_info("Testing: backend/app/services/accounts/whats_new_service.py, user_service.create_user")
    print_info("Tests: the base release of a version (git describe, tags, hashes), the running one read at each call, LIBREFOLIO_DISABLE_WHATS_NEW, pending_for by release (NULL, older, newer, unknown), create_user writes the running release, mark_seen commits it, idempotent")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_whats_new_service.py", test_names)
    return run_command(cmd, "What's new service tests", verbose=verbose)


def services_password_policy(verbose: bool = False, test_names: list = None) -> bool:
    """Test the password rules in one place: what a new password must meet, for the API, the CLI and the app."""
    print_section("Services: Password Policy")
    print_info("Testing: backend/app/services/accounts/password_policy.py")
    print_info("Tests: the five rules published in order, failed_rules in the policy's order, Unicode classes (Lu, Ll, Nd, symbols), length in code points")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_password_policy.py", test_names)
    return run_command(cmd, "Password policy tests", verbose=verbose)


def services_email_config(verbose: bool = False, test_names: list = None) -> bool:
    """Test the SMTP configuration accessors of the optional e-mail: LIBREFOLIO_SMTP_* read at call time."""
    print_section("Services: E-mail Configuration")
    print_info("Testing: backend/app/config/email.py")
    print_info("Tests: blank is unset, TLS modes and their ports, ASCII-digit port and hourly limit, one mailbox for From and Reply-To, password through env_secret, EmailConfigError codes, no password in a message")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_config.py", test_names)
    return run_command(cmd, "E-mail configuration tests", verbose=verbose)


def services_email_messages(verbose: bool = False, test_names: list = None) -> bool:
    """Test the e-mail texts: typed builders, the four-language catalogue and the composed message."""
    print_section("Services: E-mail Messages")
    print_info("Testing: backend/app/services/email/messages.py, backend/app/services/email/templates/")
    print_info("Tests: languages, keyword-only builders, http(s) links only, escaping, no user data in subjects, Babel durations, catalogue guard, headers and multipart/alternative, one recipient, every value on one line")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_messages.py", test_names)
    return run_command(cmd, "E-mail message tests", verbose=verbose)


def services_email_delivery(verbose: bool = False, test_names: list = None) -> bool:
    """Test SMTP delivery against a fake server on 127.0.0.1, the configuration state, the hourly budget and send_email."""
    print_section("Services: E-mail Delivery")
    print_info("Testing: backend/app/services/email/smtp.py, backend/app/services/email/delivery.py")
    print_info("Tests: the fake SMTP server, error codes (TLS never falls back to plain), config state and its one-time log, budget on a fake clock, smtplib off the event loop, no secret in the logs, a blocked instance sends nothing")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_delivery.py", test_names)
    return run_command(cmd, "E-mail delivery tests", verbose=verbose)


def services_email_checks(verbose: bool = False, test_names: list = None) -> bool:
    """Test the configuration checks of the optional e-mail (email.smtp, email.smtp_encryption, email.links)."""
    print_section("Services: E-mail Configuration Checks")
    print_info("Testing: backend/app/services/email/checks.py, their place in backend/app/services/platform/config_audit.py")
    print_info("Tests: off/ok/invalid with problem and variable, plain text local or public, links ok/missing/invalid, EMAIL_CONFIG_CHECKS, no password, host, user or sender in a detail")
    print_info("Tests: the end of CONFIG_CHECKS, run_config_checks, either module imported first in a fresh interpreter, the startup log")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_checks.py", test_names)
    return run_command(cmd, "E-mail configuration check tests", verbose=verbose)


def services_email_flows(verbose: bool = False, test_names: list = None) -> bool:
    """Test what an action of the application sends: the language of an account's emails, the test email, the links an administrator emails and the forgotten password."""
    print_section("Services: E-mail Flows")
    print_info("Testing: backend/app/services/email/flows.py")
    print_info("Tests: account language (its own, else default_language, else English; no settings row created), the test email to the account's own address in its language, nothing sent when e-mail is off or unusable, configuration read off the event loop")
    print_info("Tests: send_link_email (order of refusals, token states, recipients, languages, the PUBLIC_URL link)")
    print_info("Tests: forgotten password admission (limits per address and identifier, budget) and work (per-account limits, revocation, silence, never raises)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_flows.py", test_names)
    return run_command(cmd, "E-mail flow tests", verbose=verbose)


def services_email_verification(verbose: bool = False, test_names: list = None) -> bool:
    """Test the verification of an email address at sign-up (developer decision 44): the hold, the emailed link, the click and «resend»."""
    print_section("Services: E-mail Verification")
    print_info("Testing: backend/app/services/email/verification.py")
    print_info("Tests: the option and whether a link can go, hold_for_verification, awaiting_verification, registration_email_work, confirm_email, resend_verification (limits per address and per account, the password as the login checks it), no secret in the logs")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_verification.py", test_names)
    return run_command(cmd, "E-mail verification tests", verbose=verbose)


def services_email_verification_hooks(verbose: bool = False, test_names: list = None) -> bool:
    """Test the email-verification hooks in A's services (lot E5b): user_usage, register_user, the changes of status, holds_place, the setting's guard."""
    print_section("Services: E-mail Verification Hooks")
    print_info("Testing: registration_service.user_usage/register_user, user_service.update_user_status/set_user_active, verification.holds_place/place_holders, settings_service._refuse_what_cannot_turn_on")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_verification_hooks.py", test_names)
    return run_command(cmd, "E-mail verification hooks tests", verbose=verbose)


def services_email_links(verbose: bool = False, test_names: list = None) -> bool:
    """Test the links an email carries: built from LIBREFOLIO_PUBLIC_URL alone (developer decision 45)."""
    print_section("Services: E-mail Links")
    print_info("Testing: backend/app/services/email/links.py")
    print_info("Tests: links_state missing/invalid/ready (an address no link can start from, trailing slash, path prefix, never raises, never echoes), the instance host with its port, require_links, email_link = base + page + token in the fragment, email_instance_config in every combination")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_email_links.py", test_names)
    return run_command(cmd, "E-mail link tests", verbose=verbose)


def services_provider_cooldown(verbose: bool = False, test_names: list = None) -> bool:
    """Test the process's provider pauses after HTTP 429 and their two variables."""
    print_section("Services: Provider Cooldown")
    print_info("Testing: backend/app/services/platform/provider_cooldown.py, backend/app/config/sleep_wake.py")
    print_info("Tests: LIBREFOLIO_PROVIDER_COOLDOWN_BASE/MAX_SECONDS and settings, instance read per call, (domain, provider, scope) keys, base/max read at each refusal, in-flight answers ignored, base 0 off, defaults if invalid, logged once per (variable, code) per process (fake clock)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_cooldown.py", test_names)
    return run_command(cmd, "Provider cooldown tests", verbose=verbose)


def services_rate_limit_errors(verbose: bool = False, test_names: list = None) -> bool:
    """Test the «too many requests» errors of the asset and FX domains and the helpers that recognise a refusal (X-RL X1/X2)."""
    print_section("Services: Rate-Limit Errors")
    print_info("Testing: backend/app/services/assets/base.py, backend/app/services/fx/base.py, the CSS scraper's cooldown_scope")
    print_info("Tests: AssetRateLimitedError/FXRateLimitedError, a 429 (httpx, requests) with Retry-After in seconds or as an HTTP date, «status (code) 429» / «HTTP (Error) 429» / «Too Many Requests» text but never «4290» or «4291», passthrough, cooldown_scope hook, longest_refusal")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_rate_limit_errors.py", test_names)
    return run_command(cmd, "Rate-limit error tests", verbose=verbose)


def services_rate_limit_boundaries(verbose: bool = False, test_names: list = None) -> bool:
    """Test the pauses after «too many requests» at the asset and FX provider-call boundaries (X-RL X4)."""
    print_section("Services: Rate-Limit Boundaries")
    print_info("Testing: backend/app/services/assets/core.py (call_provider, cooldown_scope_for), backend/app/services/fx/runtime.py (call_fx_provider)")
    print_info("Tests: pause = max(base, Retry-After), no plugin call while paused, one trial after it, an answer ends it, another error or a cancellation frees the trial, pauses off, one pause per CSS host, test doubles, foreign and secret-bearing refusals (private Cooldowns, fake clock)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_rate_limit_boundaries.py", test_names)
    return run_command(cmd, "Rate-limit boundary tests", verbose=verbose)


def services_rate_limit_http_providers(verbose: bool = False, test_names: list = None) -> bool:
    """Test the CSS scraper and the four FX providers on an HTTP 429 (X-RL X3)."""
    print_section("Services: Rate-Limit HTTP Providers")
    print_info("Testing: css_scraper, fx_providers/ecb, fed, boe, snb on an httpx.MockTransport")
    print_info("Tests: refusals with Retry-After and host scope, other statuses unchanged, FED/BOE whole-call refusal with the longest wait, ECB stopping at the first refused currency, SNB map and data, an ECB 429 through the FX boundary")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_rate_limit_http_providers.py", test_names)
    return run_command(cmd, "Rate-limit HTTP provider tests", verbose=verbose)


def services_rate_limit_results(verbose: bool = False, test_names: list = None) -> bool:
    """Test the results that carry a provider refusal: live price, refresh, FX sync, probe, search (X-RL X5)."""
    print_section("Services: Rate-Limit Results")
    print_info("Testing: assets/price_query.py, assets/refresh.py, fx/sync.py, assets/provider_management.py, assets/search.py")
    print_info("Tests: error_code RATE_LIMITED and retry_after on each result, the last known price kept, data kept beside a refusal, the shortest wait of a pair's refused providers, INFO not tracebacks, the SSE provider_error fields (private DB, private Cooldowns)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_rate_limit_results.py", test_names)
    return run_command(cmd, "Rate-limit result tests", verbose=verbose)


def services_shutdown_budget(verbose: bool = False, test_names: list = None) -> bool:
    """Test the shutdown time budget: the server exits within about 8 s of SIGTERM or SIGINT (decision 35)."""
    print_section("Services: Shutdown Budget")
    print_info("Testing: backend/app/services/platform/shutdown_budget.py, backend/app/config/sleep_wake.py, entrypoint.sh, the shutdown grace of the runner and of Playwright")
    print_info(
        "Tests: LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS, its 3/8 drain, entrypoint.sh, graces >= budget + 2 s, the watchdog (once, exit 75 on fakes) only under uvicorn's handle_exit, its wrappers, the call a signal queues on the event loop (budget 0 too), deadlines that never arm it, the child step idle without it, children terminated then killed"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_shutdown_budget.py", test_names)
    return run_command(cmd, "Shutdown budget tests", verbose=verbose)


def services_shutdown_process(verbose: bool = False, test_names: list = None) -> bool:
    """Test the shutdown budget in real server processes under the uvicorn CLI, signalled with SIGTERM and SIGINT."""
    print_section("Services: Shutdown Budget in a Server Process")
    print_info("Testing: backend/app/services/platform/lifecycle.py and shutdown_budget.py under uvicorn, the wiring of backend/app/services/platform/app_lifespan.py")
    print_info("Tests: budget 2 s, drain 1 s: a request in flight cancelled, a step that never ends cut, SIGINT with a blocked thread ended by the watchdog, a child ignoring SIGTERM killed, budget 0 runs a 4 s step to its end, nothing pending exits at once; first and last steps")
    print_info("Tests, with the Tools on their real wiring (budget 8 s, and 0): an open stream, paused or searching, ends whole with its result line at SIGTERM or SIGINT, and after two SIGTERM; a plain compute answers the item's error; no traceback, no process left")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_shutdown_budget_process.py", test_names)
    return run_command(cmd, "Shutdown budget process tests", verbose=verbose)


def services_sleep_wake_activity(verbose: bool = False, test_names: list = None) -> bool:
    """Test the process's record of the user's presence and of the work in progress, read by sleep and wake (lot Z2a)."""
    print_section("Services: Sleep and Wake Activity")
    print_info("Testing: backend/app/services/platform/sleep_wake/activity.py, its entry in backend/app/services/platform/middleware.py")
    print_info("Tests: request_kind, Activity on a fake clock (in flight and stamped, return listeners, idle seconds, busy spans and checks, threads), current_activity, ActivityMiddleware (scopes, probes, wake-sync, 404, streaming, background tasks, errors), activity first in MIDDLEWARE_STACK")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_sleep_wake_activity.py", test_names)
    return run_command(cmd, "Sleep and wake activity tests", verbose=verbose)


def services_sleep_wake_suspend(verbose: bool = False, test_names: list = None) -> bool:
    """Test the idle suspension of a Fly machine: its configuration, the suspender, the idle monitor and its hooks (lot Z2b)."""
    print_section("Services: Sleep and Wake Suspend")
    print_info("Testing: backend/app/config/sleep_wake.py, backend/app/services/platform/sleep_wake/suspend.py and idle_monitor.py, their hooks in backend/app/api/v1/system/wake.py and backend/app/services/platform/app_lifespan.py")
    print_info(
        "Tests: IDLE_SUSPEND_MODE/MINUTES, FlySuspender on a MockTransport (request, 2xx, http_<status>, connection, not_on_fly, socket, timeout) and on a real socket (permission_denied), IdleMonitor.check (outcomes, backoff, a warning per reason in a streak), the loop, requested checks, start/stop, busy checks, wake hook, lifespan steps"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_sleep_wake_suspend.py", test_names)
    return run_command(cmd, "Sleep and wake suspend tests", verbose=verbose)


def services_session_version(verbose: bool = False, test_names: list = None) -> bool:
    """Test session revocation through the session version (the sv claim of the session cookie)."""
    print_section("Services: Session Version")
    print_info("Testing: auth_service.py (SessionClaims, sv), api/v1/auth.py (get_current_user), user_service.py (end_sessions, reset/active/admin, the version an account is born with)")
    print_info(
        "Tests: claims round trip, cookies without sv at version 0, untrusted tokens never raise, another version refused, raised by one only by reset/deactivate/demote, bcrypt off the loop; A-27, the live reset links revoked by reset_password and a real address change, and by nothing else; every account born in create_user, at the time in milliseconds or above the largest"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_session_version.py", test_names)
    return run_command(cmd, "Session version tests", verbose=verbose)


def services_password_login_policy(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-1: accounts without a password, and who may sign in with one (LIBREFOLIO_PASSWORD_LOGIN, password_login)."""
    print_section("Services: Password Sign-in Policy")
    print_info("Testing: auth_service.py (NO_PASSWORD, has_password), password_login.py, the gates of api/v1/auth.py, registration and resend, the password_login setting")
    print_info("Tests: one bcrypt check and the same 401 for a closed password, PASSWORD_LOGIN_CLOSED elsewhere with nothing spent, the mode in force and why, the three refused choices, who each choice leaves out")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_password_login_policy.py", test_names)
    return run_command(cmd, "Password sign-in policy tests", verbose=verbose)


def services_config_oidc(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-1: the configuration of the sign-in provider and what the start makes of it."""
    print_section("Services: Sign-in Provider Configuration")
    print_info("Testing: config/oidc.py, password_login_override (config/accounts.py), log_configuration_audit")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_config_oidc.py", test_names)
    return run_command(cmd, "Sign-in provider configuration tests", verbose=verbose)


def services_oidc_client(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-2: the conversation with the sign-in provider and what is believed of its ticket."""
    print_section("Services: Sign-in Provider Client")
    print_info("Testing: oidc_client.py against an httpx.MockTransport with keys of its own")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_oidc_client.py", test_names)
    return run_command(cmd, "Sign-in provider client tests", verbose=verbose)


def services_oidc_identity(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-2: who comes in from the sign-in provider, and the cookie of a round."""
    print_section("Services: Sign-in Provider Identity")
    print_info("Testing: oidc_identity.py, oidc_flow.py, open_account (registration_service.py), confirm_by_provider and resend_to_waiting (email/verification.py)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_oidc_identity.py", test_names)
    return run_command(cmd, "Sign-in provider identity tests", verbose=verbose)


def services_oidc_login(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-2: whole rounds through the routes, with the fake provider of the test lanes."""
    print_section("Services: Sign-in through a Provider")
    print_info("Testing: api/v1/auth_oidc.py, api/fake_oidc_provider.py, the provider in GET /system/instance")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_oidc_login.py", test_names)
    return run_command(cmd, "Sign-in through a provider tests", verbose=verbose)


def services_oidc_link(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-3: an account linked to the sign-in provider, unlinked, synchronised, and brought back by an administrator's link."""
    print_section("Services: Link to a Sign-in Provider")
    print_info("Testing: services/accounts/oidc_linking.py, api/v1/auth_oidc.py, the ways in of GET /users, forgot password")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_oidc_link.py", test_names)
    return run_command(cmd, "Link to a sign-in provider tests", verbose=verbose)


def services_session_limits(verbose: bool = False, test_names: list = None) -> bool:
    """Test OD-S: how long a session lasts, and the cookie renewed by a change."""
    print_section("Services: Session Limits")
    print_info("Testing: auth_service.py (origin, expiry, session_length), api/v1/auth.py (get_current_user, renew_session_cookie, /auth/me)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_session_limits.py", test_names)
    return run_command(cmd, "Session limits tests", verbose=verbose)


def services_address_probe(verbose: bool = False, test_names: list = None) -> bool:
    """Test the address probe: the signed nonce of the Invite dialog's server-address check (A6a, D-A3)."""
    print_section("Services: Address Probe")
    print_info("Testing: backend/app/services/accounts/address_probe.py (issue_probe_nonce, verify_probe_nonce)")
    print_info("Tests: 56-byte layout under derive_key('accounts.address-probe.v1'), valid while expiry >= now, every forgery and malformed text refused, another instance refused, hmac.compare_digest, never raises")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_address_probe.py", test_names)
    return run_command(cmd, "Address probe tests", verbose=verbose)


def services_account_deletion_preview(verbose: bool = False, test_names: list = None) -> bool:
    """Test what deleting an account would take, the one helper both deletions use, and the hook of lot A7 (A6a)."""
    print_section("Services: Account Deletion Preview")
    print_info("Testing: backend/app/services/accounts/user_service.py (preview_user_deletion, delete_account, account_protection)")
    print_info(
        "Tests: the preview is what delete_user then deletes in seven scenarios, transaction counts, transfers left unpaired in both directions, writes nothing; report files removed once after the commit, off the loop, never when nothing is deleted or the deletion fails; the hook protects nobody"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_account_deletion_preview.py", test_names)
    return run_command(cmd, "Account deletion preview service tests", verbose=verbose)


def services_edge_cases(verbose: bool = False, test_names: list = None) -> bool:
    """Test edge cases and regression scenarios for transactions."""
    print_section("Services: Transaction Edge Cases")
    print_info("Testing: Edge cases, boundary conditions, regression scenarios")
    print_info("Tests: Decimal precision, currency validation, date edge cases, null handling")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_transaction_edge_cases.py", test_names)
    return run_command(cmd, "Transaction edge cases tests", verbose=verbose)


def services_global_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test GlobalSettingsService."""
    print_section("Services: Global Settings Service")
    print_info("Testing: backend/app/services/accounts/global_settings_service.py")
    print_info("Tests: Type conversion, DB reads with defaults, TTL/upload getters, the registration_mode row")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_global_settings_service.py", test_names)
    return run_command(cmd, "Global settings service tests", verbose=verbose)


def services_fx_core(verbose: bool = False, test_names: list = None) -> bool:
    """Test FX core helpers."""
    print_section("Services: FX Core Helpers")
    print_info("Testing: backend/app/services/fx/ (core functions not covered by fx-conversion)")
    print_info("Tests: normalize_rate, upsert_rates_bulk, delete_rates_bulk, _count_actual_changes")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_core.py", test_names)
    return run_command(cmd, "FX core helpers tests", verbose=verbose)


def services_fx_catalog(verbose: bool = False, test_names: list = None) -> bool:
    """Test the cached supported-currency catalog of the FX providers (X-R8)."""
    print_section("Services: FX Provider Currency Catalog")
    print_info("Testing: backend/app/services/fx/catalog.py (get_supported_currencies_cached, behind GET /fx/providers)")
    print_info("Tests: 24 h cache and copies, last known list on failure/timeout, 5-minute retry delay, one fetch per event loop, cache panel")
    print_info("Fake providers only — no network, no database, no server")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_catalog.py", test_names)
    return run_command(cmd, "FX provider currency catalog tests", verbose=verbose)


def services_static_uploads(verbose: bool = False, test_names: list = None) -> bool:
    """Test static uploads service."""
    print_section("Services: Static Uploads")
    print_info("Testing: backend/app/services/files/static_uploads.py")
    print_info("Tests: File save/list/get/delete, security validation, user filtering")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_static_uploads.py", test_names)
    return run_command(cmd, "Static uploads service tests", verbose=verbose)


def services_upload_files(verbose: bool = False, test_names: list = None) -> bool:
    """Test how an uploaded file reaches the disk (UP-1): in blocks, never whole in memory."""
    print_section("Services: Upload Files")
    print_info("Testing: utils/runtime/upload_files.py, services/files/upload_leftovers.py, the two savers and the two upload routes")
    print_info("Tests: provisional file and rename, nothing left by a failure, the clean-up at startup, 400/413/507, the memory of a 50 MB upload")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_upload_files.py", test_names)
    return run_command(cmd, "Upload files tests", verbose=verbose)


def services_brim_detection(verbose: bool = False, test_names: list = None) -> bool:
    """Test which plugins recognise a report, and how much of the file they read to tell."""
    print_section("Services: BRIM Detection")
    print_info("Testing: can_parse of every BRIM plugin, _brim_io.read_head_rows, BRIMProviderRegistry.get_compatible_plugins")
    print_info("Tests: the exact plugins of every sample report, the head against the whole read, Excel files easy to read wrong, the memory")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_detection.py", test_names)
    return run_command(cmd, "BRIM detection tests", verbose=verbose)


def services_brim_parse_error(verbose: bool = False, test_names: list = None) -> bool:
    """Test BRIMParseError exception class."""
    print_section("Services: BRIM Parse Error")
    print_info("Testing: backend/app/services/brim/brim_provider.py (BRIMParseError)")
    print_info("Tests: Constructor, message/details attributes, exception hierarchy")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_parse_error.py", test_names)
    return run_command(cmd, "BRIM parse error tests", verbose=verbose)


def services_brim_parse_race(verbose: bool = False, test_names: list = None) -> bool:
    """Test parse resilience when the file is renamed underfoot."""
    print_section("Services: BRIM Parse Race")
    print_info("Testing: backend/app/services/brim/storage.py (uploaded → parsed rename race)")
    print_info("Tests: retry after the rename, no retry on a genuine read error, path resolution on stale metadata, re-detection, the per-broker metadata lock (no link followed, created 0o600)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_parse_race.py", test_names)
    return run_command(cmd, "BRIM parse race tests", verbose=verbose)


def services_brim_parse_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test the BRIM parse hook of the plugin settings: the parent resolves, the child binds, a secret never leaves."""
    print_section("Services: BRIM Parse Settings")
    print_info("Testing: backend/app/services/brim/brim_parse_pool.py (parse_file_offloaded, user_id), parsing.parse_file (settings), plugin_settings/runtime.py (bound_settings_for)")
    print_info("Tests: no field = parsed exactly as before, fields = BoundSettings handed to the child, errors and logs masked, the endpoint passes the user, pickle round-trip")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_parse_settings.py", test_names)
    return run_command(cmd, "BRIM parse settings tests", verbose=verbose)


def services_brim_parse_failure_detail(verbose: bool = False, test_names: list = None) -> bool:
    """Test the 400 of a failed BRIM parse: an object the wizard translates, not an English sentence (W5-5, C-70b)."""
    print_section("Services: BRIM Parse Failure Detail")
    print_info("Testing: backend/app/api/v1/brokers/parse.py (parse_file), brim_parse_pool.parse_file_offloaded, brim_provider guard")
    print_info("Tests: BRIMParseError with/without a code, the guard's coded and silent refusals, unknown plugin stays a string, 404 unchanged")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_parse_failure_detail.py", test_names)
    return run_command(cmd, "BRIM parse failure detail tests", verbose=verbose)


def services_brim_parse_error_codes(verbose: bool = False, test_names: list = None) -> bool:
    """Test that every BRIMParseError of a BRIM plugin carries a code the wizard translates (W5-6, E-21)."""
    print_section("Services: BRIM Parse Error Codes")
    print_info("Testing: backend/app/services/brim_providers/** (static ast scan), frontend/src/lib/features/transactions/import/i18n/{en,it,fr,es}.json")
    print_info("Tests: every raise coded, not swallowed by a broad except, text in the four catalogues, placeholders agree, generic CSV and DEGIRO codes")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_parse_error_codes.py", test_names)
    return run_command(cmd, "BRIM parse error codes tests", verbose=verbose)


def services_brim_field_contract(verbose: bool = False, test_names: list = None) -> bool:
    """Test the contract of a field in a BRIM plugin: declaration, default = old behaviour, per-user value, stale parse."""
    print_section("Services: BRIM Field Contract")
    print_info("Testing: plugin_settings/resolver.py (default_settings_fingerprint, settings_changed_since), the worked example of the BRIM plugin guide")
    print_info("Tests: a BRIM plugin declares a field and registers, the default is the old behaviour, the parse sees the importing user's value, a parse is stale exactly when the values a re-parse would receive differ")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_field_contract.py", test_names)
    return run_command(cmd, "BRIM field contract tests", verbose=verbose)


def services_brim_file_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test the wiring of a BRIM plugin's settings: the value reaches the pool worker, the fingerprint is stored, a changed setting makes a parse stale."""
    print_section("Services: BRIM File Settings")
    print_info("Testing: brim_parse_pool.parse_file_offloaded (bound), storage.save_parse_result (settings_fingerprint), services/brim/brim_file_settings.py (apply_settings_staleness)")
    print_info("Tests: the value reaches the subprocess, the fingerprint is stored and never served, stale by the user's own value")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_file_settings.py", test_names)
    return run_command(cmd, "BRIM file settings tests", verbose=verbose)


def services_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test settings service: user settings CRUD, get_effective_base_currency."""
    print_section("Services: Settings Service")
    print_info("Testing: backend/app/services/accounts/settings_service.py")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_settings_service.py", test_names)
    return run_command(cmd, "Settings service tests", verbose=verbose)


def services_current_price_bootstrap(verbose: bool = False, test_names: list = None) -> bool:
    """Test F.2/F.3 unit helper `_extend_ohlc_bounds` in assets.price_query."""
    print_section("Services: Current Price Bootstrap (F.2/F.3)")
    print_info("Testing OHLC widening helper used by /assets/prices/current side-effect")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_current_price_bootstrap.py", test_names)
    return run_command(cmd, "Current price bootstrap tests", verbose=verbose)


def services_scheduled_investment_param_change(verbose: bool = False, test_names: list = None) -> bool:
    """Test #R6-4 symmetric wipe on scheduled_investment provider_params change."""
    print_section("Services: Scheduled Investment Param-Change Wipe (#R6-4)")
    print_info("Testing bulk_assign_providers wipe: prices + auto-events + tx disconnect")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduled_investment_param_change.py", test_names)
    return run_command(cmd, "Scheduled investment param-change tests", verbose=verbose)


def services_brim_provider_base(verbose: bool = False, test_names: list = None) -> bool:
    """Test BRIMProvider abstract base default properties."""
    print_section("Services: BRIMProvider Base Defaults (G-batch6)")
    print_info("Testing default property values inherited by all BRIM provider subclasses")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_provider_base.py", test_names)
    return run_command(cmd, "BRIM provider base tests", verbose=verbose)


def services_brim_report_sets(verbose: bool = False, test_names: list = None) -> bool:
    """Test BRIM report-set schemas, plugin-contract defaults and combined-file storage."""
    print_section("Services: BRIM Report Sets")
    print_info("Testing: backend/app/schemas/brim.py + backend/app/services/brim/brim_provider.py, combined_files.py (report roles, truth points, combined files)")
    print_info("Tests: schemas, BRIMProvider set defaults, two-role fake plugin, batch_id, combined-file write/save/reuse/stale/delete/list")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_report_sets.py", test_names)
    return run_command(cmd, "BRIM report sets tests", verbose=verbose)


def services_brim_report_set_core(verbose: bool = False, test_names: list = None) -> bool:
    """Test the shared core of the report-set BRIM plugins: helpers, readers, rule M, pairing, timeline."""
    print_section("Services: BRIM Report-set Core")
    print_info("Testing: backend/app/services/brim/brim_report_set_core.py (shared by the Danske Bank and Crédit Agricole plugins)")
    print_info("Tests: norm/plain/money/business days, layout and header scan, xlsx/csv readers, RoleMerge (rule M), assign/pair_by_key, merge_spans/build_timeline/zone")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_report_set_core.py", test_names)
    return run_command(cmd, "BRIM report-set core tests", verbose=verbose)


def services_brim_gap_fix(verbose: bool = False, test_names: list = None) -> bool:
    """Test the BRIM gap-fix: LibreFolio's balances at a date, the gap-fix schemas and compute_gap_fix."""
    print_section("Services: BRIM Gap-fix")
    print_info("Testing: backend/app/services/brim/brim_gap_fix.py + TransactionService balances at a date + gap-fix schemas in backend/app/schemas/brim.py")
    print_info("Tests: exclude_tx_ids, get_balances_at_end_of, request/response schemas, proposals, cost todos, explanation, verifications, one import vs three")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_gap_fix.py", test_names)
    return run_command(cmd, "BRIM gap-fix tests", verbose=verbose)


def services_brim_pair_rates(verbose: bool = False, test_names: list = None) -> bool:
    """Test the implied rate of each linked From/To pair of a parse (DF-8h-8)."""
    print_section("Services: BRIM Pair Rates")
    print_info("Testing: backend/app/services/brim/pair_rates.py (pair_rates_of) + BRIMPairRate in backend/app/schemas/brim.py")
    print_info("Tests: From is the paying leg, 15 significant digits half-even, no entry without a two-leg pair of two currencies, order, plain decimal text")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_pair_rates.py", test_names)
    return run_command(cmd, "BRIM pair rates tests", verbose=verbose)


def services_brim_linked_charges(verbose: bool = False, test_names: list = None) -> bool:
    """Test the linked-charge helpers of BRIMProvider (project 66, P1a): _create_linked_charge, _ensure_ref, the structure check, the reimport criterion."""
    print_section("Services: BRIM Linked Charges")
    print_info("Testing: BRIMProvider._create_linked_charge and _ensure_ref (brim_provider.py), backend/test_scripts/brim_charge_links.py (structure check, assert_reimport_adds_nothing)")
    print_info("Tests: valid link (parent_ref, parent's broker and asset), free charge on an invalid parent, ValueError on a non-charge type, names r<n> by identity, orphan parent_ref reported, reimport adds nothing")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_linked_charges.py", test_names)
    return run_command(cmd, "BRIM linked charges tests", verbose=verbose)


def services_brim_create_transaction(verbose: bool = False, test_names: list = None) -> bool:
    """Test BRIMProvider._create_transaction: its issues through the shared rule of utils/pydantic_errors.py (W-B70)."""
    print_section("Services: BRIM Create Transaction")
    print_info("Testing: BRIMProvider._create_transaction (issues: field and params by utils.pydantic_errors)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_create_transaction.py", test_names)
    return run_command(cmd, "BRIM create-transaction tests", verbose=verbose)


def services_financial_math(verbose: bool = False, test_names: list = None) -> bool:
    """Test the financial_math layer: average cost, native cash, returns, periods, ledger control totals, and the boundaries of the whole layer."""
    print_section("Services: Financial Math (average cost, native cash, returns, periods, ledger totals, layer boundaries)")
    print_info("Testing: backend/app/services/financial_math/ (average_cost.py, native_cash.py, returns.py, portfolio/period.py, portfolio/perimeter_returns.py, ledger_totals.py, fees.py, taxes.py; imports and packages of every module)")
    print_info(
        "Tests: average costs and cost movements, native cash and cash movements, the first negative cash day (first_negative_cash), effective share, exchange results, rebasing and ratios, the verified MWRR root, periods and unit costs, control totals, fees, the tax on sales, the daily returns of a perimeter (the whole scope or a slice of assets), the returns across days of unknown value, layer boundaries"
    )
    print_info("Pure — convert_bulk is stubbed: no server, no shared DB (the ledger totals, the perimeter returns and the books with days of unknown value read private SQLite files under tmp_path)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial_math/", test_names)
    return run_command(cmd, "Financial math tests", verbose=verbose)


def services_roi_fifo_engine(verbose: bool = False, test_names: list = None) -> bool:
    """Test ROI, FIFO, and PortfolioService pure-math utilities."""
    print_section("Services: ROI / FIFO / Portfolio Utils")
    print_info("Testing: backend/app/services/financial_math/returns.py")
    print_info("Testing: backend/app/services/portfolio/portfolio_service.py (compute_wac_iterative, get_report)")
    print_info("Tests: TWRR/MWRR/SimpleROI + series, FIFO lots (FifoLotEngine), price marks, WAC")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/", test_names)
    return run_command(cmd, "ROI/FIFO/Portfolio service tests", verbose=verbose)


def services_orphan_transfer_numbers(verbose: bool = False, test_names: list = None) -> bool:
    """Test the lots and the Dashboard of a broker whose TRANSFER partner was deleted with its broker (V-3, D-J4)."""
    print_section("Services: Orphan Transfer After Broker Delete (V-3 numbers)")
    print_info("Testing: LotsAnalysisService and PortfolioService after BrokerService.delete_bulk leaves the other half of a TRANSFER")
    print_info("Tests: TRANSFER_PAIR_MISSING vs the ADJUSTMENT-in lot, in-kind capital at market value vs at cost basis, against a control book")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_orphan_transfer_after_broker_delete.py", test_names)
    return run_command(cmd, "Orphan transfer numbers tests", verbose=verbose)


def services_split_adjustment_ledger(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Lots and the Dashboard numbers of the incoming ADJUSTMENT a broker's split row becomes (W5-2b)."""
    print_section("Services: Split Adjustment Ledger (W5-2b numbers)")
    print_info("Testing: LotsAnalysisService (FIFO lots, average-cost lines) and PortfolioService.get_summary over a SPLIT event and its linked incoming ADJUSTMENT rows")
    print_info("Tests: a row at cost 0 against a row without cost, a rounded row (FIFO follows the ratio, the average cost the row), a sale before the split, an unlinked row, two brokers, two splits on one day")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_split_adjustment_ledger.py", test_names)
    return run_command(cmd, "Split adjustment ledger tests", verbose=verbose)


def services_lifo_lot_engine(verbose: bool = False, test_names: list = None) -> bool:
    """Test the lot engine replayed in FIFO or in LIFO (project 69, lot L1)."""
    print_section("Services: Lot Engine in LIFO (project 69, L1)")
    print_info("Testing: backend/app/services/financial_math/fifo/engine.py (matching_method, _broker_fragments, _event_sort_key)")
    print_info("Tests: the most recent lot first for sales, outgoing adjustments, short covers and transfers; inflows before outflows within a day; D10; the same lots and the same closed total in both methods")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_lifo_lot_engine.py", test_names)
    return run_command(cmd, "Lot engine LIFO tests", verbose=verbose)


def services_fifo_same_day_transfer(verbose: bool = False, test_names: list = None) -> bool:
    """Test a transfer that leaves on the day its units are bought (LIFO-1, lane K8 of 1.5)."""
    print_section("Services: Lot Engine, same-day buy and transfer (LIFO-1)")
    print_info("Testing: backend/app/services/financial_math/fifo/engine.py (_waits_for_the_days_inflows, _run_postponed_departures)")
    print_info("Tests: the departure waits whole for the day's inflows and follows the method; same-day and later arrival; what still misses; the days that keep today's replay (enough units, shorting, a split day)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_fifo_same_day_buy_and_transfer.py", test_names)
    return run_command(cmd, "Lot engine same-day transfer tests", verbose=verbose)


def services_lot_event_states(verbose: bool = False, test_names: list = None) -> bool:
    """Test the lot's state before and after each row of its event history (L4, lane K8 of 1.5)."""
    print_section("Services: Lot Event States (L4)")
    print_info("Testing: backend/app/services/financial_math/fifo/engine.py (_apply_recorded, _lot_state), backend/app/services/portfolio/lots_analysis_rows.py (_lot_state_fields)")
    print_info("Tests: the opening row, a split and a sale on one day in replay order, a sale over two fragments, transfers, the opening rate, a missing rate, a short covered first, a merged reward")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_lot_event_states.py", test_names)
    return run_command(cmd, "Lot event state tests", verbose=verbose)


def services_dust_threshold(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the daily state holds a position only above QUANTITY_DUST_THRESHOLD (MF6-2, backlog MF-A6)."""
    print_section("Services: Daily State Dust Threshold (MF6-2)")
    print_info("Testing: backend/app/services/financial_math/portfolio/daily_state.py (DailyStateBuilder: valuation loop, start and end snapshots)")
    print_info("Tests: a residual at the threshold counts nothing (market value, cost, NAV, allocation, broker contribution, frames, snapshots), an unpriced one is not MISSING, one just above is held")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_daily_state_dust_threshold.py", test_names)
    return run_command(cmd, "Daily state dust threshold tests", verbose=verbose)


def services_portfolio_coupon_calendar(verbose: bool = False, test_names: list = None) -> bool:
    """Test the bonds' coupon calendar, a section of the portfolio report (PF-C5 of release 1.5)."""
    print_section("Services: Portfolio Coupon Calendar (PF-C5)")
    print_info("Testing: backend/app/services/portfolio/coupon_calendar.py (build_coupon_calendar, linked_event_days) and PortfolioService.get_report(include_coupon_calendar)")
    print_info("Tests: owner share, payment days and states, held stretches, FX at the day of each income, quote base, loyalty bonus, redemption apart, the report cache, one engine run, the day after")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_portfolio_coupon_calendar.py", test_names)
    return run_command(cmd, "Portfolio coupon calendar tests", verbose=verbose)


def services_classification_from_profile(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the portfolio engine reads each asset's countries and sectors from the asset profile, per day (project 68, lot D2)."""
    print_section("Services: Classification From Profile (project 68, D2)")
    print_info("Testing: backend/app/services/financial_math/portfolio/engine.py (_load_asset_classifications, calculate) over the profile store")
    print_info("Tests: one ClassificationStep list per voice carried back to date_from, None for an asset without rows (classification_params are not read), Decimal weights, a NULL row; by_geography and by_sector of each day, the change day's segment")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_classification_from_profile.py", test_names)
    return run_command(cmd, "Classification from profile tests", verbose=verbose)


def services_external_cash_leg_pools(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a cash leg crossing the perimeter, or orphan, moves K/R as a DEPOSIT or a WITHDRAWAL (B3, MF-J3)."""
    print_section("Services: External Cash Leg Pools (B3 / MF-J3)")
    print_info("Testing: backend/app/services/financial_math/portfolio/daily_state.py (_apply_pool_rule) and PortfolioService.get_history with broker_ids")
    print_info("Tests: linked-external and orphan CASH_TRANSFER / FX_CONVERSION legs against their DEPOSIT / WITHDRAWAL twin (K, R, W, cash breakdown, BUY funding); parity of baseline, NAV, linked-internal pairs")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_external_cash_leg_pools.py", test_names)
    engine_ok = run_command(cmd, "External cash leg pools — engine", verbose=verbose)
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_external_cash_leg_pools_service.py", test_names)
    service_ok = run_command(cmd, "External cash leg pools — PortfolioService", verbose=verbose)
    return engine_ok and service_ok


def services_transfer_cost_estimate(verbose: bool = False, test_names: list = None) -> bool:
    """Test that an unpriced asset transferred in from outside the scope is valued at the transfer's cost as a price (W-B94 road (b))."""
    print_section("Services: Transfer Cost Estimate (W-B94 road (b))")
    print_info("Testing: backend/app/services/financial_math/price_marks.py (build_asset_price_series) through DailyStateBuilder")
    print_info("Tests: an orphan or linked-external TRANSFER-in of an asset with no price, LAST_TRADE_PRICE at its cost at each day's rate, transaction-implied, the leg neutral on its day; a quoted asset transferred in at a weekend keeps its carried quote")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_transfer_cost_estimate.py", test_names)
    engine_ok = run_command(cmd, "Transfer cost estimate — engine", verbose=verbose)
    print_info("Tests: the TRANSACTION_IMPLIED grace of such an asset counts from its arrival (PortfolioService.get_summary on a private SQLite file)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_transfer_cost_estimate_grace.py", test_names)
    grace_ok = run_command(cmd, "Transfer cost estimate — data-quality grace", verbose=verbose)
    return engine_ok and grace_ok


def services_fifo_income_after_close(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a cash income paid after its broker's position closed goes to the lots of the last day held, within 90 days."""
    print_section("Services: FIFO Income After Close")
    print_info("Testing: backend/app/services/financial_math/fifo/eligibility.py (income_cutoff), economics.py (_cash_income_cutoff)")
    print_info("Tests: lots of the last day held, by the method; units in transit; 90 days in, 91 orphan; linked charges and the free TAX of its day follow it; a FEE, a REWARD and a broker that never held unchanged")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_fifo_income_after_close.py", test_names)
    return run_command(cmd, "FIFO income after close tests", verbose=verbose)


def services_fifo_reward_linked_charge(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a FEE or TAX linked to a REWARD, or a free TAX on its day, goes where the reward's income goes, in both views (IP-7b, IP-7c)."""
    print_section("Services: FIFO Reward Linked Charge (IP-7b, IP-7c)")
    print_info("Testing: backend/app/services/financial_math/fifo/economics.py (_linked_reward, _reward_charge_operations, _waiting_parent, _income_day_operations, _rewards_operations)")
    print_info("Tests: OWN_LOT on the income's lots or the reward's own lot, MERGED on the lots that took its units; same-day trades and the charge's day play no part; orphan with its income; waits for a reward after the end; another broker keeps the ladder")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_fifo_reward_linked_charge.py", test_names)
    return run_command(cmd, "FIFO reward linked charge tests", verbose=verbose)


def services_portfolio_price_anchor(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the portfolio engine loads each asset's prices from its anchor, with the old whole-history load's results (L10)."""
    print_section("Services: Portfolio Price Anchor (L10)")
    print_info("Testing: backend/app/services/financial_math/portfolio/engine.py (_load_price_rows) through calculate and PortfolioService.get_report")
    print_info("Tests: each asset's rows from its last close before the day before its first movement; daily states, marks and report equal to the old load's on three periods; a quote currency used only before it; the price API keeps the whole history")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_price_anchor_load.py", test_names)
    return run_command(cmd, "Portfolio price anchor tests", verbose=verbose)


def services_engine_shared_run(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the Portfolio page's report, Performance table, positions chart and BUY funding share one engine run (FB-14)."""
    print_section("Services: Engine Shared Run (FB-14)")
    print_info("Testing: backend/app/services/portfolio/portfolio_service.py (_engine_run: get_report, get_positions_contribution, get_positions_series, get_acquisition_funding_history)")
    print_info("Tests: one build for the report then the series, for both concurrent (single-flight), none for the standalone contribution and funding after the report; every output equal to the old per-caller flags' (PortfolioService on a private SQLite file)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_engine_shared_run.py", test_names)
    return run_command(cmd, "Engine shared run tests", verbose=verbose)


def services_ownership_share_option(verbose: bool = False, test_names: list = None) -> bool:
    """Test the report and the positions series with the owner's share ignored, apply_ownership_share (MF6-3, D4)."""
    print_section("Services: Ownership Share Option (MF6-3)")
    print_info("Testing: backend/app/services/portfolio/portfolio_service.py (get_report, get_positions_series, _engine_run, the L2 key) and financial_math/portfolio/engine.py (calculate: broker_shares, the blob key)")
    print_info(
        "Tests: apply_ownership_share=False equals the default for an owner at 100 %, an editor, a viewer; equals the editor's view for an owner at 30 %, 0 %, and 30 %/60 % with transfers (no share mismatch); caches never swap the two answers; the risk scope of one broker is share-invariant by default, whole with the option, stress amounts included (PortfolioService on a private SQLite file)"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_ownership_share_option.py", test_names)
    return run_command(cmd, "Ownership share option tests", verbose=verbose)


def services_portfolio_twrr_new_money(verbose: bool = False, test_names: list = None) -> bool:
    """Test the TWRR of a day whose new money is invested, and the days the risk page reads that series on (TJ-P0b)."""
    print_section("Services: Portfolio TWRR And New Money (TJ-P0b)")
    print_info("Testing: PortfolioService.get_report (twrr_percent, history), the engine's purchase gain, RiskService.execute (risk/results.py, risk/scope.py)")
    print_info("Tests: the day split at the purchase (linked fees and taxes, same-day sale, split, FX, share), the days that keep the old rule, the observation days, one replay per request, a TWRR at or below -100 % (private SQLite files)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_portfolio_twrr_new_money.py", test_names)
    return run_command(cmd, "Portfolio TWRR and new money tests", verbose=verbose)


def services_portfolio_short_rows(verbose: bool = False, test_names: list = None) -> bool:
    """Test the positions sold short in the rows, the pies, the allocation history, the filtered allocation and the chart."""
    print_section("Services: Positions Sold Short In Rows And Pies")
    print_info("Testing: PortfolioService (get_report, get_allocation, get_positions_series), AssetCRUDService.list_assets, AiExportSnapshotService.build_snapshot")
    print_info("Tests: the row of a short, groups of owned units with the shorts apart, the filters, one asset owned and short, the period, transfers, unknown values, the asset list, the AI Exports (private SQLite files)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_portfolio_short_rows.py", test_names)
    return run_command(cmd, "Positions sold short in rows and pies tests", verbose=verbose)


def services_portfolio_twrr_zero_start(verbose: bool = False, test_names: list = None) -> bool:
    """Test the TWRR of a day that starts from nothing and of the costs without a link, on card, line and risk page (TJ-P0b)."""
    print_section("Services: Portfolio TWRR From Zero And Free Costs (TJ-P0b)")
    print_info("Testing: PortfolioService.get_report (twrr_percent, history), the engine's purchase gain, RiskService.execute (risk/results.py, risk/scope.py)")
    print_info("Tests: the nine measured cases however the period is asked, the FX slip, the ownership share, the risk baseline and its observations (private SQLite files)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_portfolio_twrr_zero_start_and_free_costs.py", test_names)
    return run_command(cmd, "Portfolio TWRR from zero and free costs tests", verbose=verbose)


def services_closed_by(verbose: bool = False, test_names: list = None) -> bool:
    """Test how a closed position closed: AssetPeriodContribution.closed_by and closed_to_broker_id (MF-CB)."""
    print_section("Services: Closed By (MF-CB)")
    print_info("Testing: backend/app/services/portfolio/portfolio_service.py (get_positions_contribution, get_report) and backend/app/schemas/portfolio.py (AssetPeriodContribution)")
    print_info(
        "Tests: a fully sold row says SELL, TRANSFER (with the receiving broker when the user has access to it) or ADJUSTMENT, from the move of its last close; two exits, the later; same-day exits, the later id; another user's broker or an orphan names no broker; open and income-only rows say nothing; a row closed before the period says how; no figure changes (PortfolioService on a private SQLite file)"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_financial/test_closed_by.py", test_names)
    return run_command(cmd, "Closed by tests", verbose=verbose)


def services_lone_transfer_legs(verbose: bool = False, test_names: list = None) -> bool:
    """Test decision 47's conversion of the lone giving TRANSFER legs a broker deletion left before 1.3."""
    print_section("Services: Lone Transfer Legs (decision 47)")
    print_info("Testing: backend/app/services/transactions/lone_transfer_legs.py, its startup step (app_lifespan) and the offline post-migration script")
    print_info("Tests: handed over at the leg's own broker's Auto cost, a missing conversion left a TRANSFER, receiving and linked legs untouched, dry run, second run, startup step and wrapper, script lines and exit code")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_lone_transfer_legs.py", test_names)
    return run_command(cmd, "Lone transfer legs tests", verbose=verbose)


def services_probe_rate_limit(verbose: bool = False, test_names: list = None) -> bool:
    """Test the per-user limit of POST /assets/provider/probe (MF-SI2)."""
    print_section("Services: Probe Rate Limit")
    print_info("Testing: config/plugins.py (probe_rate_limit), api/v1/assets/providers.py (probe_limiter, PROBES_BY_LIMIT, probe_provider_config), dev.py (cmd_server lane env)")
    print_info(
        "Tests: 30 probes per 60 s per user; past it 429 PROBE_RATE_LIMITED, retry_after = Retry-After = ceil(wait) >= 1, manager not called, refusal not counted; per user; free again after the window; LIBREFOLIO_PROBE_RATE_LIMIT read at each probe (30, 0 off, unusable → 30, logged once per value), the lanes off"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_probe_rate_limit.py", test_names)
    return run_command(cmd, "Probe rate-limit tests", verbose=verbose)


def services_enricher_rate_limit(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the enricher routes draw from the probe's per-user limit (plan 68 C0)."""
    print_section("Services: Enricher Rate Limit")
    print_info("Testing: api/v1/assets/enrichers.py (recognize_enrichers, test_enricher, search_enricher), api/v1/assets/profile.py (ask_profile, refresh_profile), api/v1/assets/providers.py (probe_limiter)")
    print_info(
        "Tests: recognize, test, search and ask count one hit each on probe_limiter() before anything else; past it 429 PROBE_RATE_LIMITED, retry_after = Retry-After = ceil(wait) >= 1, nothing reached, refusal not counted; per user; free again after the window; one count shared with the probe; off at 0; refresh not limited"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_rate_limit.py", test_names)
    return run_command(cmd, "Enricher rate-limit tests", verbose=verbose)


def services_enricher_search_refusal(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a source's refusal of an enricher's search is a 429 RATE_LIMITED with Retry-After (ENR-3b)."""
    print_section("Services: Enricher Search Refusal")
    print_info("Testing: api/v1/assets/enrichers.py (search_enricher, source_refused), services/enrichers/base.py (EnricherRateLimited)")
    print_info("Tests: EnricherRateLimited(retry_after) -> 429 RATE_LIMITED, Retry-After = ceil(wait) >= 1, 60 when none named; another failure is not a 429; an answer is returned")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_search_refusal.py", test_names)
    return run_command(cmd, "Enricher search refusal tests", verbose=verbose)


def services_quote_base_suggestion(verbose: bool = False, test_names: list = None) -> bool:
    """Z-32 (d): a provider's quote base suggestion (FAQuoteBaseSuggestion) in its search results and in the probe's metadata."""
    print_section("Services: Quote Base Suggestion (Z-32 d)")
    print_info("Testing: schemas/provider.py (FAQuoteBaseSuggestion; quote_base_suggestion on FAProviderSearchResultItem and ProbeMetadataResult), AssetSearchService.search, AssetSourceProvider.suggest_quote_base, probe_provider_config, the Yahoo Finance and mockprov plugins")
    print_info("Search: a plugin's suggestion (dict or model) reaches its result; an invalid one is dropped with a warning, the result kept")
    print_info("Probe: asked after the metadata answered, through core.call_provider with 5 s; never after a failed metadata, never of a provider keeping the base class's hook")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_quote_base_suggestion.py", test_names)
    return run_command(cmd, "Quote base suggestion tests", verbose=verbose)


def services_bulk_reads_chunked(verbose: bool = False, test_names: list = None) -> bool:
    """MF-SEC9a (rest): bulk reads of the BRIM candidate search and of the WAC FX evidence in statements SQLite can parse (private in-memory DB)."""
    print_section("Services: Bulk Reads Chunked (MF-SEC9a, X-R45 reverted, X-R45b)")
    print_info(
        "Testing: services/brim/candidates.py (search_asset_candidates_bulk, _classify_candidates, _contains_matcher vs search_asset_candidates), services/pac_allocator/source/wac.py (_load_wac_fx_rows), services/pac_allocator/source/fx_quotes.py (_load_latest_planner_fx_rows, build_planner_fx_quotes), services/fx/conversion.py (convert_bulk), services/fx/period_changes.py (_first_rate_days_inside), schemas/portfolio.py (PortfolioPlannerSourceIssueCode), schemas/pac_allocator/base.py (PlannerIssueCode)"
    )
    print_info(
        "Tests: 300 isin+symbol+name and 150 name-only triples without «Expression tree is too large», each answer == the per-asset search (ids, confidences, order, auto-select), 50 triples guard; 1 500 WAC keys + 10 missing exact (500/501 at the chunk edge); barriers: one OR of 1 500 refused, a nested OR counts every term; MF-SEC9g: classification off the loop (thread + loop handshake), compiles ≤ needles and dumps ≤ assets, 300×1 011 parity guard, exact-hit order guard; X-R45 reverted: the planner's latest saved FX row and the WAC row of its exact date are read as stored (a legacy 0, inf or 1E+14); X-R45b: a latest saved rate of 0 or inf falls back to the previous valid one with one allocation.saved_fx_skipped warning (pair, skipped_date, used_date), over a run of two too; no valid rate before → the latest row's quote with no rate and allocation.saved_fx_invalid; 1E+14 quoted as read back; the code a source issue code, not a tool one; guards: the latest usable rate wins, convert_bulk and _first_rate_days_inside still skip unusable rates"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_bulk_reads_chunked.py", test_names)
    return run_command(cmd, "Bulk reads chunked tests", verbose=verbose)


def services_bulk_writes_chunked(verbose: bool = False, test_names: list = None) -> bool:
    """MF-SEC9a: bulk writes of rates and prices in chunks SQLite can parse, a 10 000-item cap, no echoed error (private in-memory DB)."""
    print_section("Services: Bulk Writes Chunked (MF-SEC9a)")
    print_info("Testing: utils/sql_chunks.py, services/fx/storage.py (upsert_rates_bulk, delete_rates_bulk), services/assets/price_store.py (bulk_delete_prices), services/fx/sync.py (_stored_rates, ensure_rates_multi_source), api/v1/fx/currencies.py and api/v1/assets/prices.py (caps, 500s)")
    print_info("Tests: 1 500-item upserts/deletions exact, no «Expression tree is too large» (500/501 at the chunk edge); change detection over 1 035 pairs; > 10 000 items 422 bulk_too_many_items before any write, 10 000 pass; no 500 or item error echoes its SQL; barrier: one OR of 1 500 refused")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_bulk_writes_chunked.py", test_names)
    return run_command(cmd, "Bulk writes chunked tests", verbose=verbose)


def services_bulk_current_values(verbose: bool = False, test_names: list = None) -> bool:
    """Project 76 C1+C2+C3: the bulk current-price read of asset providers (C1 pure; C2 and C3 on a private SQLite, no server, no network)."""
    print_section("Services: Bulk Current Values (project 76, C1+C2+C3)")
    print_info("Testing: schemas/prices.py (FACurrentValueRequest), services/assets/base.py (supports_bulk_current, bulk_current_max_items, get_current_values_bulk), asset_source_providers/mockprov/plugin.py, services/assets/bulk_current.py and price_query.get_current_prices_bulk (C2)")
    print_info(
        "Tests: the default refuses (NOT_SUPPORTED); class-definition guards (TypeError); the request refuses extra fields and an empty key; mockprov answers per key like get_current_value, omits on command, answers NOT_FOUND per item, refuses the whole call when rate limited, and records every call"
    )
    print_info(
        "C2: one provider call per group and chunk; aligned expiry (every active asset of the provider read, answers cached per asset); the 120 s group stamp (DB fallback without a call, re-read after it or for a new member); single-flight on the group lock; RATE_LIMITED on every requested item with no stamp left; a failed call falls back to the DB with a short stamp; a per-item error falls back alone; today's row only for requested assets"
    )
    print_info("C3: the history refresh reads today's current value in one bulk call per group before the history, shares the live read's group and stamp, asks nothing for a past range, fails RATE_LIMITED without asking the history, notes an unstorable value (X-R51)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_bulk_current_values.py", test_names)
    return run_command(cmd, "Bulk current values tests", verbose=verbose)


def services_yahoo_finance_bulk(verbose: bool = False, test_names: list = None) -> bool:
    """Project 76 C5: Yahoo Finance reads current values in bulk (recorded v7 response; no DB, no server, no network)."""
    print_section("Services: Yahoo Finance Bulk Current Values (project 76, C5)")
    print_info("Testing: asset_source_providers/yahoo_finance/plugin.py (get_current_values_bulk, _fetch_v7_quotes, _quote_from_info, _bulk_quote_available)")
    print_info("Tests: same result as get_current_value on the recorded quotes, exchange-zone dates, one request, absent key for an unreturned symbol, previous-close fallback and NO_DATA, 429 raised once, ISIN resolution, wrong identifier type, capability, same symbol twice")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_yahoo_finance_bulk.py", test_names)
    return run_command(cmd, "Yahoo Finance bulk tests", verbose=verbose)


def services_yahoo_search_crypto_eur(verbose: bool = False, test_names: list = None) -> bool:
    """Project 76 Y1: Yahoo's search adds a crypto's euro ticker beside its dollar one (fake yf, replaced v7 wire)."""
    print_section("Services: Yahoo Search, a Crypto's Euro Ticker (project 76, Y1)")
    print_info("Testing: asset_source_providers/yahoo_finance/plugin.py (search, _with_euro_twins)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_yahoo_search_crypto_eur.py", test_names)
    return run_command(cmd, "Yahoo search crypto EUR tests", verbose=verbose)


def services_current_prices_bulk(verbose: bool = False, test_names: list = None) -> bool:
    """R13-SEC9-1/-3/-4 + Y's D1: POST /assets/prices/current (no lane DB, no server, no network)."""
    print_section("Services: Current Prices Bulk (R13-SEC9, Y's D1)")
    print_info("Testing: api/v1/assets/prices.py (get_current_prices_bulk, query_prices_bulk), services/assets/price_query.py (_live_quote_item, get_current_prices_bulk)")
    print_info(
        "Tests: a repeated id fetched and written back once; one cache key waiting for the slot, one provider call; 1 001 ids refused before any read; range_start/target_currency refused by their parameters; the range change once per distinct id, its target handed through; a 500 never echoes its error"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_current_prices_bulk.py", test_names)
    return run_command(cmd, "Current prices bulk tests", verbose=verbose)


def services_reward_values(verbose: bool = False, test_names: list = None) -> bool:
    """79 STK-4b: the value on receipt of a reward from the stored price history (no lane DB, no server, no network)."""
    print_section("Services: Reward Values on Receipt (79 STK-4b)")
    print_info("Testing: services/assets/reward_values.py (reward_unit_value_from_close, reward_values_on_receipt), api/v1/assets/prices.py (query_reward_values)")
    print_info("Tests: close ÷ quote base rounded to the cost-basis column, no value without a positive close; the close of that very day only, NO_PRICE_THAT_DAY / NO_HISTORY, the price row's currency, request order; 1 001 items 422")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_reward_values.py", test_names)
    return run_command(cmd, "Reward values tests", verbose=verbose)


def services_current_price_fetched_at(verbose: bool = False, test_names: list = None) -> bool:
    """MF-FA: today's price row keeps fetched_at = the time of its last change (private SQLite, no server, no network)."""
    print_section("Services: Current Price fetched_at (MF-FA)")
    print_info("Testing: services/assets/price_query.py (get_current_prices_bulk F.2/F.3), financial_math/portfolio/engine.py (compute_price_fingerprint)")
    print_info(
        "Tests: the same quote again keeps close, fetched_at and the price fingerprint; a numerically equal quote (102.50 after 102.5, 15 digits) is no change; a quote above the high, below the low or inside the bounds moves the row and stamps it; F.2 creates and stamps; a missing bound is filled and stamped; a db:last_known fallback on today's row writes nothing"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_current_price_fetched_at.py", test_names)
    return run_command(cmd, "Current price fetched_at tests", verbose=verbose)


def services_data_mark(verbose: bool = False, test_names: list = None) -> bool:
    """CLD-14: the «data changed» mark a hosting provider compares with its last backup (private SQLite, no server, no network)."""
    print_section("Services: Data Changed Mark (CLD-14)")
    print_info("Testing: services/platform/data_mark.py (read_mark, mark_changed, mark_start, note_change, the Session listener, the table and column classification), db/session.py")
    print_info("Tests: what moves the mark and what does not, commit, rollback and savepoints, only <dir>/sqlite/app.db, the file itself, every start that creates the app's async engine (backup create and pending create none), the weekly profile read and a price refresh")
    print_info("Tests (outside the listener): manual prices and FX rates, uploads, broker reports, a restore, a refresh that writes a provider's event")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_data_mark.py", test_names)
    cmd.insert(cmd.index("-v"), "backend/test_scripts/test_services/test_data_mark_outside.py")
    return run_command(cmd, "Data changed mark tests", verbose=verbose)


def services_fx_pairs_per_query(verbose: bool = False, test_names: list = None) -> bool:
    """R13-SEC9-2: rate queries read 1 000+ pairs in chunks SQLite can parse (private in-memory DB)."""
    print_section("Services: FX Pairs per Query (R13-SEC9-2)")
    print_info("Testing: services/fx/conversion.py (convert_bulk), services/fx/period_changes.py (_first_rate_days_inside)")
    print_info("Tests: 1 000 and 1 035 distinct pairs answered without «Expression tree is too large»; a barrier proves one OR of that many is refused")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_pairs_per_query.py", test_names)
    return run_command(cmd, "FX pairs per query tests", verbose=verbose)


def services_auto_cost_unreadable_pool(verbose: bool = False, test_names: list = None) -> bool:
    """Test W-B69: an Auto cost is never computed over a pool holding a row it cannot read."""
    print_section("Services: Auto Cost over an Unreadable Pool (W-B69)")
    print_info("Testing: backend/app/services/transactions/auto_cost.py (_auto_cost, UnreadablePoolError) and BrokerService.delete_bulk with force")
    print_info("Tests: the raise and its count (quantity, amount, stored cost basis), readable pool and rows outside the pool as guards, a broker deletion over such a pool failing whole")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_auto_cost_unreadable_pool.py", test_names)
    return run_command(cmd, "Auto cost unreadable pool tests", verbose=verbose)


def services_portfolio_allocation_source(verbose: bool = False, test_names: list = None) -> bool:
    """Test the read-only PAC/Rebalancer portfolio source snapshot."""
    print_section("Services: Portfolio Allocation Source")
    print_info("Testing: backend/app/services/pac_allocator/source/")
    print_info("Tests: selectors, exact facts, saved evidence, provenance and no side effects")

    cmd = _build_pytest_cmd(
        "backend/test_scripts/test_services/test_portfolio_allocation_source.py",
        test_names,
    )
    return run_command(cmd, "Portfolio allocation-source tests", verbose=verbose)


def services_lots_analysis_pure(verbose: bool = False, test_names: list = None) -> bool:
    """Run the pure lots-analysis builders (no DB, no server, no network)."""
    print_section("Services: Lots Analysis Pure Builders")
    print_info("Testing: backend/app/services/financial_math/lots/ and lots_analysis_service.py (sync, argument-driven builders)")
    print_info("Tests: SHORT lots, estimated_mode, price-series gaps, ADJUSTMENT cost basis, transfer scope, the reference price and the days at cost")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_lots_analysis_pure.py", test_names)
    return run_command(cmd, "Lots Analysis pure builder tests", verbose=verbose)


def services_asset_source_guards(verbose: bool = False, test_names: list = None) -> bool:
    """Run the AssetSourceManager integrity guards and event FX conversion tests."""
    print_section("Services: Asset Source Guards")
    print_info("Testing: backend/app/services/assets/ (bulk_upsert_prices, get_prices_bulk, list_assets)")
    print_info(
        "Tests: OHLC rejection policy (X-R78: a manual lone bound on the wrong side of the close is refused, a provider's widens), close-only bound widening, identifier filters, event FX pass, X-R65 stored date bounds, X-R70 the refresh does not count refused candles, X-R29 stored-price counts"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_source_upsert_guards.py", test_names)
    return run_command(cmd, "Asset Source guard tests", verbose=verbose)


def services_asset_event_store(verbose: bool = False, test_names: list = None) -> bool:
    """Run the manual asset-event store contract tests (release 1.3, W E1a: decisions 20-23)."""
    print_section("Services: Asset Event Store")
    print_info("Testing: backend/app/services/assets/event_store.py, backend/app/schemas/assets/events.py")
    print_info("Tests: type normalisation, all-or-nothing upsert with located errors, create mode, event_ids, delete scoped by asset")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_event_store.py", test_names)
    return run_command(cmd, "Asset Event Store tests", verbose=verbose)


def services_asset_type_rules(verbose: bool = False, test_names: list = None) -> bool:
    """Run the asset type rules: the family of a type and the INDEX rule (lane 65, lot B1)."""
    print_section("Services: Asset Type Rules")
    print_info("Testing: backend/app/services/assets/type_rules.py")
    print_info("Tests: every AssetType has a family, ETF_*/CROWDFUND_* roll up, family change, INDEX with and without transactions, the content of a type = the frontend's PRIMARY_TYPE_MAP (lane 80)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_type_rules.py", test_names)
    return run_command(cmd, "Asset type rules tests", verbose=verbose)


def services_asset_profile_catalogue(verbose: bool = False, test_names: list = None) -> bool:
    """Run the asset profile catalogue: its voices and the stored form of their values (project 68, lot A1)."""
    print_section("Services: Asset Profile Catalogue")
    print_info("Testing: backend/app/services/assets/profile/catalogue.py, backend/app/schemas/assets/profile.py")
    print_info("Tests: the 37 voices in order with shape, sign, groups and flags; get_voice; normalize_value for every shape; determinism and idempotency")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_profile_catalogue.py", test_names)
    return run_command(cmd, "Asset profile catalogue tests", verbose=verbose)


def services_asset_profile_store(verbose: bool = False, test_names: list = None) -> bool:
    """Run the asset profile store: write a voice only when it changes, read it as steps (project 68, lot A3)."""
    print_section("Services: Asset Profile Store")
    print_info("Testing: backend/app/services/assets/profile/store.py")
    print_info("Tests: profile_today in the scheduler's zone; now = last row in (read_on, id); writes only on a different stored form, force_source, None, order, refusals, read_on, the write lock; steps, carry_back, min; forget; recent changes and the volatile panel")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_profile_store.py", test_names)
    return run_command(cmd, "Asset profile store tests", verbose=verbose)


def services_asset_coupon_calendar(verbose: bool = False, test_names: list = None) -> bool:
    """Run the coupon calendar of a list of assets: the profile's rule read once, the calendar counted (PF-C2)."""
    print_section("Services: Asset Coupon Calendar")
    print_info("Testing: backend/app/services/assets/coupons.py")
    print_info("Tests: three assets in one call in order (calendar, missing voice, Asset not found); profile read once for the list; rule changed by hand, nothing stored; floating from the history; reference and today; known_since; step-up; corrupt value absent")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_coupon_calendar.py", test_names)
    return run_command(cmd, "Asset coupon calendar tests", verbose=verbose)


def services_asset_profile_freshness(verbose: bool = False, test_names: list = None) -> bool:
    """Run «now» not up to date for the volatile voices of the asset profile (project 68, lot D1d)."""
    print_section("Services: Asset Profile Freshness")
    print_info("Testing: backend/app/services/assets/profile/freshness.py")
    print_info("Tests: the last confirmation from the enrichers' state, the 30 days, by hand and old states count from the row, the voices that never age, the scheduler's zone, the signal only on a step reaching today")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_profile_freshness.py", test_names)
    return run_command(cmd, "Asset profile freshness tests", verbose=verbose)


def services_asset_profile_from(verbose: bool = False, test_names: list = None) -> bool:
    """Run «use the source's value» ({"from": code}) in the profile writes of POST/PATCH /assets (project 68, lot B5b)."""
    print_section("Services: Asset Profile From")
    print_info("Testing: AssetCRUDService.create_assets_bulk / patch_assets_bulk with {'from': code} profile values")
    print_info("Tests: cache hit or read now, the row in the source's name (force, same source no row), the item's new binding, refusals profileValueInvalid, seen and profileSourceChanged, dry run, POST")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_profile_from.py", test_names)
    return run_command(cmd, "Asset profile from tests", verbose=verbose)


def services_asset_profile_merge(verbose: bool = False, test_names: list = None) -> bool:
    """Run what merging two assets and deleting an asset do to the asset profile (project 68, lot A5)."""
    print_section("Services: Asset Profile Merge")
    print_info("Testing: AssetCRUDService.merge_assets / delete_assets_bulk on the profile and the enrichers")
    print_info("Tests: a voice only the source holds now moves whole (same ids, read_on, order); shared, empty-now and target-emptied voices stay the target's; the column follows the moved classification voices; enrichers; dry run; no orphan; delete")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_profile_merge.py", test_names)
    return run_command(cmd, "Asset profile merge tests", verbose=verbose)


def services_asset_profile_since(verbose: bool = False, test_names: list = None) -> bool:
    """Run the day a value by hand is true from («Vero dal») in the profile writes of POST/PATCH /assets (project PF, lot PF-M1)."""
    print_section("Services: Asset Profile Since")
    print_info("Testing: AssetCRUDService.create_assets_bulk / patch_assets_bulk with profile_since")
    print_info(
        "Tests: a voice with a past day is written on that day in the user's name and now does not move, the same value in force writes nothing, today is a value as before, refusals profileSinceInvalid (future, no value, from a source) refuse the whole batch and the dry run too, POST fails the item and creates no asset"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_profile_since.py", test_names)
    return run_command(cmd, "Asset profile since tests", verbose=verbose)


def services_asset_digit_limits(verbose: bool = False, test_names: list = None) -> bool:
    """Run the C-97a digit limits: manual prices and events refused beyond them, provider prices truncated."""
    print_section("Services: Asset Digit Limits")
    print_info("Testing: backend/app/services/assets/price_store.py, event_store.py, backend/app/api/v1/assets/events.py")
    print_info("Tests: manual prices (12 decimals) and events (6) beyond the limit or 15 significant digits refused with nothing written, provider prices truncated, what fits read back exactly")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_digit_limits.py", test_names)
    return run_command(cmd, "Asset digit limit tests", verbose=verbose)


def services_current_price_storable(verbose: bool = False, test_names: list = None) -> bool:
    """Run X-R40 + W-B62 + N92: the current price and the price refresh serve, cache and announce only what the database can keep."""
    print_section("Services: Current Price Storable")
    print_info("Testing: backend/app/services/assets/price_query.py (get_current_prices_bulk), refresh.py (bulk_refresh_prices)")
    print_info("Tests: an unstorable quote never served nor cached (database fallback) and logged once per value, a valid one served and cached as the database keeps it, a refresh's changed_points and current-value cache limited to what is stored, a fallback past an unreadable close")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_current_price_storable.py", test_names)
    return run_command(cmd, "Current price storable tests", verbose=verbose)


def services_test_only_providers(verbose: bool = False, test_names: list = None) -> bool:
    """Run X-R44: outside test mode a test-only provider (mockprov, MOCKFX) is not served by its registry."""
    print_section("Services: Test-Only Providers")
    print_info("Testing: backend/app/services/platform/provider_registry.py (get_plugin, list_plugin_codes, list_providers), assets/core.configured_provider, fx/runtime, schemas/provider.py")
    print_info("Tests: outside test mode mockprov/MOCKFX found by no lookup or list and refused as an unknown provider; in test mode, and for real providers or families without the flag, nothing changes")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_test_only_providers.py", test_names)
    return run_command(cmd, "Test-only provider tests", verbose=verbose)


def services_market_data_wipe_keeps_splits(verbose: bool = False, test_names: list = None) -> bool:
    """Run N68: the market-data wipe and the currency change keep the SPLIT events."""
    print_section("Services: Market Data Wipe Keeps Splits")
    print_info("Testing: backend/app/services/assets/currency_change.py (wipe_market_data_for_currency_change), backend/app/services/assets/crud_patch.py (patch_assets_bulk), backend/app/api/v1/assets/market_data.py")
    print_info("Tests: the wipe service and the currency PATCH delete the prices and the non-split events, unlink their transactions and keep every SPLIT with the transactions linked to it, never refusing; summary keys incl. splits_kept")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_market_data_wipe_keeps_splits.py", test_names)
    return run_command(cmd, "Market data wipe keeps splits tests", verbose=verbose)


def services_routes_generic_500(verbose: bool = False, test_names: list = None) -> bool:
    """Run X-R74: the asset and FX routes answer a generic 500, the error logged, never echoed."""
    print_section("Services: Routes Generic 500")
    print_info("Testing: backend/app/api/v1/assets/{providers,crud,events,market_data}.py, backend/app/api/v1/fx/{providers,currencies}.py")
    print_info("Tests: each of the 22 failure paths answers 500 with a message naming no error, the error logged with its exception; the authored refusals unchanged")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_routes_generic_500.py", test_names)
    return run_command(cmd, "Routes generic 500 tests", verbose=verbose)


def services_provider_wipe_split_guard(verbose: bool = False, test_names: list = None) -> bool:
    """Run X-R49: a parametric provider's change refuses while a SPLIT it generated has incoming adjustments without a purchase cost."""
    print_section("Services: Provider Wipe Split Guard")
    print_info("Testing: backend/app/services/assets/provider_management.py (bulk_assign_providers), backend/app/services/assets/split_guard.py, backend/app/api/v1/assets/providers.py")
    print_info("Tests: a plan's new params or leaving it refused with PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST (HTTP 409), only the caller's adjustments named, nothing written; else the save is as before")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_wipe_split_guard.py", test_names)
    return run_command(cmd, "Provider wipe split guard tests", verbose=verbose)


def services_provider_removal_link_guard(verbose: bool = False, test_names: list = None) -> bool:
    """Run X-R69 (was X-R62): removing a provider unlinks the transactions linked to the events it generated; only a SPLIT with costless adjustments refuses."""
    print_section("Services: Provider Removal Link Guard")
    print_info("Testing: backend/app/services/assets/provider_management.py (bulk_remove_providers), backend/app/services/assets/event_links.py, backend/app/services/assets/split_guard.py, backend/app/api/v1/assets/providers.py")
    print_info(
        "Tests: a removal unlinks (asset_event_id NULL) every transaction linked to an event of the assignment and deletes the assignment with its events; a SPLIT with costless adjustments is refused with PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST (HTTP 409), only the caller's transactions named, nothing written; a link made meanwhile is PROVIDER_REMOVAL_CONFLICT (409, no SQL); else the removal is as before"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_removal_link_guard.py", test_names)
    return run_command(cmd, "Provider removal link guard tests", verbose=verbose)


def services_provider_change_impact(verbose: bool = False, test_names: list = None) -> bool:
    """Run X-R69 / C-65a: the dry run of a provider change or removal (POST /assets/provider/impact) tells what would be deleted and unlinked, and writes nothing."""
    print_section("Services: Provider Change Impact")
    print_info("Testing: backend/app/services/assets/provider_management.py (provider_change_impact), backend/app/schemas/provider.py (FAProviderImpact*), backend/app/api/v1/assets/providers.py (POST /provider/impact)")
    print_info("Tests: per assignment or removal, the reason (none, params_changed, provider_changed, provider_removed) and the prices, events and transactions that would go, the blocking SPLITs as the caller may see them; parity with the real operation; route 200, 401, 422")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_change_impact.py", test_names)
    return run_command(cmd, "Provider change impact tests", verbose=verbose)


def services_event_split_ratio(verbose: bool = False, test_names: list = None) -> bool:
    """Run X-R47: a SPLIT event's ratio checked when it is written, manual SPLITs of 0 or below refused, a provider's dropped; and R13-SEC7: the P-10 refusal shows only the caller's transactions."""
    print_section("Services: Event Split Ratio")
    print_info("Testing: backend/app/services/assets/event_store.py (bulk_upsert_events, _upsert_asset_events, _reject_split_retype_without_costs), backend/app/api/v1/assets/events.py")
    print_info("Tests: a manual SPLIT of ratio 0 or below refused with EVENT_INVALID_SPLIT_RATIO (HTTP 400) in every way it is written, nothing written; a provider's dropped with one warning; valid ratios accepted; the P-10 refusal naming only the caller's transactions")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_event_split_ratio.py", test_names)
    return run_command(cmd, "Event split ratio tests", verbose=verbose)


def services_portfolio_engine_vnext(verbose: bool = False, test_names: list = None) -> bool:
    """Test Portfolio Engine vNext: inline WAC, last_buy_price, 3-pool, position states."""
    print_section("Services: Portfolio Engine vNext")
    print_info("Testing: backend/app/services/financial_math/portfolio/daily_state.py (DailyStateBuilder)")
    print_info("Tests: inline WAC, last_buy_price fallback, 3-pool K/R/W, position snapshots, period accumulators, one replay with states from date_from")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_portfolio_engine_vnext.py", test_names)
    return run_command(cmd, "Portfolio Engine vNext tests", verbose=verbose)


def services_asset_sync_counts(verbose: bool = False, test_names: list = None) -> bool:
    """Test asset sync count tracking."""
    print_section("Services: Asset Sync Counts")
    print_info("Testing: Asset sync count logic")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_asset_sync_counts.py", test_names)
    return run_command(cmd, "Asset sync counts tests", verbose=verbose)


def services_scheduler_state(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler state persistence (load/save/atomic/corrupt)."""
    print_section("Services: Scheduler State Persistence")
    print_info("Testing: backend/app/services/platform/scheduler/state.py")
    print_info("Tests: load/save, atomic write, corrupt/partial JSON recovery")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_state.py", test_names)
    return run_command(cmd, "Scheduler state persistence tests", verbose=verbose)


def services_scheduler_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler settings parsing (_parse_times, _parse_days)."""
    print_section("Services: Scheduler Settings Parsing")
    print_info("Testing: backend/app/services/platform/scheduler/settings.py")
    print_info("Tests: _parse_times, _parse_days — pure functions, no DB")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_settings.py", test_names)
    return run_command(cmd, "Scheduler settings parsing tests", verbose=verbose)


def services_scheduler_due(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler due-check logic (due_current_price, due_history_sync)."""
    print_section("Services: Scheduler Due-Check Logic")
    print_info("Testing: backend/app/services/platform/scheduler/scheduler.py")
    print_info("Tests: SD-001..022 — never run, overdue, wrong day, multi-slot, midnight crossing, time zones, DST, missed slots of the last 7 days (D-Z3-1)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_due.py", test_names)
    return run_command(cmd, "Scheduler due-check tests", verbose=verbose)


def services_scheduler_leader(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler leader election (mocked psutil)."""
    print_section("Services: Scheduler Leader Election")
    print_info("Testing: backend/app/services/platform/scheduler/leader.py")
    print_info("Tests: SL-001..007 — single/multi-worker, zombie, PID1, --reload, exception safe")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_leader.py", test_names)
    return run_command(cmd, "Scheduler leader election tests", verbose=verbose)


def services_scheduler_run_lock(verbose: bool = False, test_names: list = None) -> bool:
    """Test the scheduler's lock across processes: scheduler_run_lock, a flock on the data directory's .scheduler.lock (Z-11, N71)."""
    print_section("Services: Scheduler Lock Across Processes")
    print_info("Testing: backend/app/services/platform/scheduler/run_lock.py (scheduler_run_lock, cross_process_lock_available, run_lock_path), against real child processes")
    print_info(
        "Tests: RL-001..016 — the block waits while another process holds the lock (LOCK_EX | LOCK_NB, POLL_SECONDS apart) and runs once it lets go or is killed; a cancelled wait, even with an attempt in flight, leaves no descriptor nor lock; released on an exception; 0o600 file kept, symlink refused; open/flock/close off the loop; constants, availability, path; without fcntl; Z-26 (N79): LOCK_WAIT_SECONDS, SchedulerRunLockTimeout, the deadline keyword — gives up at it, never before, nothing in flight nor left; a free lock taken past it, a held one tried once; a holder letting go before it; an attempt in flight awaited across it; the wait cut to it"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_run_lock.py", test_names)
    return run_command(cmd, "Scheduler lock across processes tests", verbose=verbose)


def services_scheduler_multiprocess(verbose: bool = False, test_names: list = None) -> bool:
    """Test two real processes running the scheduler's due jobs at once: each job once, behind the lock across processes (Z-11, N71)."""
    print_section("Services: Scheduler Across Two Processes")
    print_info("Testing: backend/app/services/platform/scheduler/scheduler.py (run_due_jobs) with run_lock.py, in two child processes on one data directory")
    print_info("Tests: MP-001..002 — each due job once across the two, one report ok, the other not_due, never not_leader nor am_i_leader; the state written once per job and re-read inside the lock; the data directory's .scheduler.lock")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_multiprocess.py", test_names)
    return run_command(cmd, "Scheduler across processes tests", verbose=verbose)


def services_scheduler_loop(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler loop integration (due_* + state roundtrip, no real loop)."""
    print_section("Services: Scheduler Loop Integration")
    print_info("Testing: due_* functions with real SchedulerSettings/SchedulerState objects")
    print_info("Tests: SLO-001..003 — both jobs due, enabled flag, state serialization roundtrip")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_loop.py", test_names)
    return run_command(cmd, "Scheduler loop integration tests", verbose=verbose)


def services_scheduler_catchup(verbose: bool = False, test_names: list = None) -> bool:
    """Test the scheduler's catch-up on return and its shared lock: run_due_jobs and scheduler_loop (lot Z3)."""
    print_section("Services: Scheduler Catch-up and Lock")
    print_info("Testing: backend/app/services/platform/scheduler/scheduler.py (run_due_jobs, scheduler_loop), with sleep_wake/activity.py")
    print_info(
        "Tests: SCU-001..039 — constants, types, busy span, settle before clock and lock, a lock per event loop, short circuits in order, the lock across processes or the leader without fcntl (Z-11), off-loop I/O, jobs and outcomes, failures by class name, cancellation, status, blocked then caught up, the loop: listener, nudges, shutdown; Z-26 (N79): one deadline after the settle for both waits, a give-up at either lock answers not_leader, the jobs never bounded"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_catchup.py", test_names)
    return run_command(cmd, "Scheduler catch-up tests", verbose=verbose)


def services_scheduler_backoff(verbose: bool = False, test_names: list = None) -> bool:
    """Test the scheduler's retry of deferred items and its backoff after a job that raises (lot Z7b)."""
    print_section("Services: Scheduler Retry and Backoff")
    print_info("Testing: backend/app/services/platform/scheduler/scheduler.py (due_current_price, due_history_sync, run_due_jobs, JobOutcome)")
    print_info(
        "Tests: SBO-001..012 — next_attempt_at holds a job back, retry_at makes it due before its regular round, unreadable timestamps absent; a job or its save that raises: failure recorded and saved, backoff 60 s doubling to its cap, each job its own, reset by a run that ends; outcomes: items_deferred, retry_at"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_backoff.py", test_names)
    return run_command(cmd, "Scheduler retry and backoff tests", verbose=verbose)


def services_scheduler_profile_read(verbose: bool = False, test_names: list = None) -> bool:
    """Test the scheduler's third job, the weekly read of the enrichers, and refresh_assets(hold_deferred=…) (project 68, lot B6)."""
    print_section("Services: Scheduler Profile Read")
    print_info("Testing: backend/app/services/platform/scheduler/jobs.py (run_profile_read), joblog.py, enrichers/refresh.py (hold_deferred, read_since)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_profile_read.py", test_names)
    return run_command(cmd, "Scheduler profile read tests", verbose=verbose)


def services_scheduler_price_refresh(verbose: bool = False, test_names: list = None) -> bool:
    """Test «Aggiornamento prezzi…»: the catch-up tracker PRICE_REFRESH, its wiring in run_due_jobs and scheduler_loop (lot Z5)."""
    print_section("Services: Scheduler Price Refresh")
    print_info("Testing: backend/app/services/platform/scheduler/scheduler.py (PriceRefreshTracker, PRICE_REFRESH, run_due_jobs, scheduler_loop), with sleep_wake/activity.py's response headers")
    print_info(
        "Tests: SPR-001..032 — names and types, idle/starting/running, announce and runs (first reason kept, overlap, no-op end, reset), jobs ran/refreshed, tick never shown; run_due_jobs: an unknown reason counts nothing, run_started before the settle, finished on raise and cancel, job_finished(None) on cancel; the loop: startup announced, header published then removed and reset, return announced on the request, the answers' header"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_price_refresh.py", test_names)
    return run_command(cmd, "Scheduler price refresh tests", verbose=verbose)


def services_brim_versioning(verbose: bool = False, test_names: list = None) -> bool:
    """Test BRIM provider versioning."""
    print_section("Services: BRIM Versioning")
    print_info("Testing: BRIM provider version detection and compatibility")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_brim_versioning.py", test_names)
    return run_command(cmd, "BRIM versioning tests", verbose=verbose)


def services_config_misc(verbose: bool = False, test_names: list = None) -> bool:
    """Test config.get_data_dir test-mode/env-override branches and the LIBREFOLIO_PROFILE setting."""
    print_section("Services: Config Helpers")
    print_info("Testing: backend/app/config/__init__.py (get_data_dir, LIBREFOLIO_PROFILE)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_config_misc.py", test_names)
    return run_command(cmd, "Config helper tests", verbose=verbose)


def services_config_package(verbose: bool = False, test_names: list = None) -> bool:
    """Test the config package: env vars read only in backend/app/config/, section accessors keep their semantics."""
    print_section("Services: Config Package")
    print_info("Testing: backend/app/config/ (env reads, section accessors)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_config_package.py", test_names)
    return run_command(cmd, "Config package tests", verbose=verbose)


def services_config_secrets(verbose: bool = False, test_names: list = None) -> bool:
    """Test secrets given as NAME or NAME_FILE: precedence, file rules and errors, secrets set twice."""
    print_section("Services: Config Secrets")
    print_info("Testing: backend/app/config/__init__.py (env_secret, read_secret_file, secrets_set_twice)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_config_secrets.py", test_names)
    return run_command(cmd, "Config secrets tests", verbose=verbose)


def services_config_instance_key(verbose: bool = False, test_names: list = None) -> bool:
    """Test the instance key: HKDF-SHA256, key sources, first-use generation, never replaced, race between processes."""
    print_section("Services: Instance Key")
    print_info("Testing: backend/app/services/platform/instance_key.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_instance_key.py", test_names)
    return run_command(cmd, "Instance key tests", verbose=verbose)


def services_config_audit(verbose: bool = False, test_names: list = None) -> bool:
    """Test the startup configuration checks: states, no secret in results, startup stops on a broken configured secret."""
    print_section("Services: Configuration Checks")
    print_info("Testing: backend/app/services/platform/config_audit.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_config_audit.py", test_names)
    return run_command(cmd, "Configuration checks tests", verbose=verbose)


def services_stored_currencies(verbose: bool = False, test_names: list = None) -> bool:
    """E-19a: the stored currency codes that are not ISO 4217 codes, found read-only, logged at startup, listed by the CLI."""
    print_section("Services: Stored Currencies (E-19a)")
    print_info("Testing: backend/app/services/platform/stored_currencies.py (14 places, findings, summary, startup warning, CLI)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_stored_currency_audit.py", test_names)
    return run_command(cmd, "Stored currencies tests", verbose=verbose)


def services_gap_fix_currency_guard(verbose: bool = False, test_names: list = None) -> bool:
    """E-19a: the gap-fix refuses a broker whose cash is held in codes that are not ISO 4217 codes."""
    print_section("Services: Gap-fix Currency Guard (E-19a)")
    print_info("Testing: backend/app/services/brim/brim_gap_fix.py (_refuse_non_iso_cash)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_gap_fix_currency_guard.py", test_names)
    return run_command(cmd, "Gap-fix currency guard tests", verbose=verbose)


def services_plugin_secrets_check(verbose: bool = False, test_names: list = None) -> bool:
    """Test the startup check of the stored plugin secrets: its result, its log, never raising, no key generated (H-15)."""
    print_section("Services: Plugin Secrets Check")
    print_info("Testing: backend/app/services/platform/plugin_secrets_check.py (check_plugin_secrets, log_plugin_secrets_check)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_secrets_check.py", test_names)
    return run_command(cmd, "Plugin secrets check tests", verbose=verbose)


def services_config_env_example(verbose: bool = False, test_names: list = None) -> bool:
    """Test the .env.example guard: every variable read is documented, the uncommented lines unchanged."""
    print_section("Services: .env.example Guard")
    print_info("Testing: .env.example against backend/app/, Settings and the compose files")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_env_example.py", test_names)
    return run_command(cmd, ".env.example guard tests", verbose=verbose)


def services_config_brim(verbose: bool = False, test_names: list = None) -> bool:
    """Test LIBREFOLIO_BRIM_PREWARM: unset or blank follows the test mode, the on/off words, any other value an error."""
    print_section("Services: Config BRIM")
    print_info("Testing: backend/app/config/brim.py (brim_prewarm_enabled, BrimConfigError)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_config_brim.py", test_names)
    return run_command(cmd, "Config BRIM tests", verbose=verbose)


def services_profile_defaults(verbose: bool = False, test_names: list = None) -> bool:
    """Test the profile defaults of the settings: PROFILE_DEFAULTS, applied only to the fields nobody set (D5, F27)."""
    print_section("Services: Profile Defaults")
    print_info("Testing: backend/app/config/__init__.py (PROFILE_DEFAULTS, its Settings validator, LIBREFOLIO_FRAME_PROTECTION, LIBREFOLIO_CSP_REPORT_ONLY; ENVIRONMENT_PROFILE_DEFAULTS and profile_default(), H-17)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_profile_defaults.py", test_names)
    return run_command(cmd, "Profile defaults tests", verbose=verbose)


def services_request_float_inputs(verbose: bool = False, test_names: list = None) -> bool:
    """Test that every float a request can carry refuses infinity and NaN in its schema (H-32)."""
    print_section("Services: Request Float Inputs")
    print_info("Testing: every route of backend.app.main (iter_route_contexts): bodies, nested models, query, path, header and cookie parameters")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_request_float_inputs.py", test_names)
    return run_command(cmd, "Request float inputs tests", verbose=verbose)


def services_response_validation(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a response breaking its model is logged without its content, and answered 500 (H-33)."""
    print_section("Services: Response Validation")
    print_info("Testing: backend/app/api/response_validation.py (install_response_validation_handler) and its install in backend/app/main.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_response_validation.py", test_names)
    return run_command(cmd, "Response validation tests", verbose=verbose)


def services_server_errors(verbose: bool = False, test_names: list = None) -> bool:
    """Test the request id and the 5xx answers: id in every answer and log line, the HTTPException handler, the unhandled 500, H-33's 500, D4 (H-60)."""
    print_section("Services: Request Id and Server Errors")
    print_info("Testing: services/platform/request_id.py, api/server_errors.py, services/platform/failure_report.py, the unhandled 500 of security_headers.py, api/response_validation.py, client_log_level of /system/instance")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_server_errors.py", test_names)
    return run_command(cmd, "Request id and server error tests", verbose=verbose)


def services_hosting_panel_access(verbose: bool = False, test_names: list = None) -> bool:
    """Test the hosting panel's shared access (H-61, L1): the status token's reader, panel_access per scope (off 404, unusable 503, Bearer 401), the limiter's 429 and the line of each call, without secrets."""
    print_section("Services: Hosting Panel Access")
    print_info("Testing: backend/app/config/hosting_panel.py, backend/app/services/platform/hosting_panel/access.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_hosting_panel_access.py", test_names)
    return run_command(cmd, "Hosting panel access tests", verbose=verbose)


def services_hosting_panel_tickets(verbose: bool = False, test_names: list = None) -> bool:
    """Test the hosting panel's signed tickets (H-61, L2): the readers of the keys, the clock tolerance and the audience, and verify_ticket, pure."""
    print_section("Services: Hosting Panel Tickets")
    print_info("Testing: backend/app/config/hosting_panel.py (L2 readers), backend/app/services/platform/hosting_panel/tickets.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_hosting_panel_tickets.py", test_names)
    return run_command(cmd, "Hosting panel ticket tests", verbose=verbose)


def services_hosting_panel_registry(verbose: bool = False, test_names: list = None) -> bool:
    """Test the registry of used panel tickets (H-61, L2): one jti accepted once, across restarts, threads and processes; pruning; an unusable file gives 503."""
    print_section("Services: Hosting Panel Ticket Registry")
    print_info("Testing: backend/app/services/platform/hosting_panel/ticket_registry.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_hosting_panel_registry.py", test_names)
    return run_command(cmd, "Hosting panel ticket registry tests", verbose=verbose)


def services_hosting_panel_access_tickets(verbose: bool = False, test_names: list = None) -> bool:
    """Test the signed tickets inside panel_access (H-61, L2): scopes, refusal codes, replay, the limiter counting only what proves nothing, the lines, the startup check."""
    print_section("Services: Hosting Panel Access with Tickets")
    print_info("Testing: backend/app/services/platform/hosting_panel/access.py (L2), backend/app/services/platform/config_audit.py (check_hosting_panel)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_hosting_panel_access_tickets.py", test_names)
    return run_command(cmd, "Hosting panel access ticket tests", verbose=verbose)


def services_hosting_panel_vectors(verbose: bool = False, test_names: list = None) -> bool:
    """Test the hosting panel's ticket test vectors in their fixture (H-61, L2): the key, the ticket and every verdict, checked against the code."""
    print_section("Services: Hosting Panel Ticket Test Vectors")
    print_info("Testing: backend/test_scripts/fixtures/hosting_panel/ticket_vectors.json against backend/app/services/platform/hosting_panel/tickets.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_hosting_panel_vectors.py", test_names)
    return run_command(cmd, "Hosting panel ticket vector tests", verbose=verbose)


def services_panel_metrics(verbose: bool = False, test_names: list = None) -> bool:
    """Test the figures the hosting panel reads of an instance (CL-M1): the schema, each measure, the job-log windows, the files, the checks, the privacy."""
    print_section("Services: Hosting Panel Metrics")
    print_info("Testing: backend/app/services/platform/hosting_panel/metrics.py and PanelMetricsResponse (backend/app/schemas/hosting_panel.py)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_panel_metrics_service.py", test_names)
    return run_command(cmd, "Hosting panel metrics service tests", verbose=verbose)


def services_pdf_fonts(verbose: bool = False, test_names: list = None) -> bool:
    """Test the PDF viewer's CJK fonts served by the instance (H-55): the hash list, the cache, a wrong hash thrown away, the route."""
    print_section("Services: PDF Fonts")
    print_info("Testing: backend/app/services/files/pdf_fonts.py, backend/app/api/v1/pdf_fonts.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_pdf_fonts.py", test_names)
    return run_command(cmd, "PDF font tests", verbose=verbose)


def services_icon_fetch(verbose: bool = False, test_names: list = None) -> bool:
    """Test the guard and the downloader of the icons the instance serves (PV-I1): refused addresses, pinned connection, limits, types."""
    print_section("Services: Icon Fetch")
    print_info("Testing: backend/app/services/icons/guard.py, fetch.py, image_type.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_icon_fetch.py", test_names)
    return run_command(cmd, "Icon guard and downloader tests", verbose=verbose)


def services_icon_signing(verbose: bool = False, test_names: list = None) -> bool:
    """Test the signed address of an icon the instance serves (PV-I2): what is signed, the round trip, forged tokens, the key."""
    print_section("Services: Icon Signing")
    print_info("Testing: backend/app/services/icons/signing.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_icon_signing.py", test_names)
    return run_command(cmd, "Icon signing tests", verbose=verbose)


def services_icon_cache(verbose: bool = False, test_names: list = None) -> bool:
    """Test the icons the instance keeps and serves (PV-I2): the cache on disk, one fetch per address, renewals, the route and its fallback (D15)."""
    print_section("Services: Icon Cache")
    print_info("Testing: backend/app/services/icons/cache.py, service.py, backend/app/api/v1/icons.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_icon_cache.py", test_names)
    return run_command(cmd, "Icon cache, service and route tests", verbose=verbose)


def services_icons_not_stored(verbose: bool = False, test_names: list = None) -> bool:
    """Test that no served address of an icon is ever stored (PV-I3): brokers, assets, user settings and the welcome, sent back as shown."""
    print_section("Services: Icons Not Stored")
    print_info("Testing: assets/crud_patch.py (_prepare_patch_payloads), broker_service.py, assets/crud.py, settings_service.py, onboarding_service.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_icons_not_stored.py", test_names)
    return run_command(cmd, "Icons not stored tests", verbose=verbose)


def services_client_address(verbose: bool = False, test_names: list = None) -> bool:
    """Test the client address behind a trusted proxy: LIBREFOLIO_CLIENT_IP_HEADER, client_address and client_rate_key (P17); no function only for the tests (N58)."""
    print_section("Services: Client Address")
    print_info("Testing: backend/app/config/__init__.py (LIBREFOLIO_CLIENT_IP_HEADER), backend/app/services/platform/client_address.py (client_address, client_rate_key)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_client_address.py", test_names)
    return run_command(cmd, "Client address tests", verbose=verbose)


def services_plugin_settings_contract(verbose: bool = False, test_names: list = None) -> bool:
    """Test what a plugin declares to have settings, the values a field accepts, and what the core binds."""
    print_section("Services: Plugin Settings Contract")
    print_info("Testing: backend/app/services/plugin_settings/fields.py, contract.py, provider_registry.register")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_settings_contract.py", test_names)
    return run_command(cmd, "Plugin settings contract tests", verbose=verbose)


def services_enricher_contracts(verbose: bool = False, test_names: list = None) -> bool:
    """Test the enricher contract: what the registry refuses at registration, every discovered enricher, the test enricher."""
    print_section("Services: Enricher Contracts")
    print_info("Testing: backend/app/services/enrichers/base.py, enrichers/registry.py, enricher_providers/mockenrich/plugin.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_contracts.py", test_names)
    return run_command(cmd, "Enricher contract tests", verbose=verbose)


def services_enricher_recognize(verbose: bool = False, test_names: list = None) -> bool:
    """Test «recognize» in cascade over the enrichers (project 68, lot B4)."""
    print_section("Services: Enricher Recognize")
    print_info("Testing: backend/app/services/enrichers/recognize.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_recognize.py", test_names)
    return run_command(cmd, "Enricher recognize tests", verbose=verbose)


def services_enricher_search_across(verbose: bool = False, test_names: list = None) -> bool:
    """Test «Cerca online»: one text searched across several enrichers (ENR-3)."""
    print_section("Services: Enricher Search Across")
    print_info("Testing: backend/app/services/enrichers/search.py, api/v1/assets/enrichers.py (search_across_enrichers, search_enricher), enricher_providers/mockenrich/plugin.py (search)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_search_across.py", test_names)
    return run_command(cmd, "Enricher search across tests", verbose=verbose)


def services_identifier_shape(verbose: bool = False, test_names: list = None) -> bool:
    """Test the ISIN and LEI shape checks (ENR-3, R12)."""
    print_section("Services: Identifier Shape")
    print_info("Testing: backend/app/utils/asset/identifier_shape.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_identifier_shape.py", test_names)
    return run_command(cmd, "Identifier shape tests", verbose=verbose)


def services_enricher_justetf(verbose: bool = False, test_names: list = None) -> bool:
    """Test the justETF enricher: declarations, mapping to stored forms, not found, recognize, read, search (plan 68, lot C1)."""
    print_section("Services: Enricher justETF")
    print_info("Testing: backend/app/services/enricher_providers/justetf/plugin.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_justetf.py", test_names)
    return run_command(cmd, "Enricher justETF tests", verbose=verbose)


def services_enricher_borsa_italiana(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Borsa Italiana enricher: declarations, bond and stock sheets to stored forms, language, not found, recognize, read, search (plan 68, lot C2)."""
    print_section("Services: Enricher Borsa Italiana")
    print_info("Testing: backend/app/services/enricher_providers/borsa_italiana/plugin.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_borsa_italiana.py", test_names)
    return run_command(cmd, "Enricher Borsa Italiana tests", verbose=verbose)


def services_enricher_esma(verbose: bool = False, test_names: list = None) -> bool:
    """Test the ESMA enricher: declarations, the CFI code and the register's fields to stored forms, not found, recognize, read (plan 68, lot C4b)."""
    print_section("Services: Enricher ESMA")
    print_info("Testing: backend/app/services/enricher_providers/esma/plugin.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_esma.py", test_names)
    return run_command(cmd, "Enricher ESMA tests", verbose=verbose)


def services_enricher_coingecko(verbose: bool = False, test_names: list = None) -> bool:
    """Test the CoinGecko enricher: declarations, recognize, read (description, website, genesis day, market cap, categories), search, the pace, no key, the cascade seed (lane 82, lot CG-B)."""
    print_section("Services: Enricher CoinGecko")
    print_info("Testing: backend/app/services/enricher_providers/coingecko/plugin.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_coingecko.py", test_names)
    return run_command(cmd, "Enricher CoinGecko tests", verbose=verbose)


def services_enricher_yahoo(verbose: bool = False, test_names: list = None) -> bool:
    """Test the Yahoo Finance enricher: declarations, info and fund data to stored forms, not found, recognize, read (plan 68, lot C3)."""
    print_section("Services: Enricher Yahoo Finance")
    print_info("Testing: backend/app/services/enricher_providers/yahoo_finance/plugin.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_yahoo.py", test_names)
    return run_command(cmd, "Enricher Yahoo Finance tests", verbose=verbose)


def services_enricher_refresh(verbose: bool = False, test_names: list = None) -> bool:
    """Test reading the profile from the enrichers: catalogue filter, read cache, merge, ask and refresh (project 68, lot B5a)."""
    print_section("Services: Enricher Refresh")
    print_info("Testing: backend/app/services/enrichers/refresh.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_refresh.py", test_names)
    return run_command(cmd, "Enricher refresh tests", verbose=verbose)


def services_enricher_enabled(verbose: bool = False, test_names: list = None) -> bool:
    """Test the enrichers active on the instance: LIBREFOLIO_ENRICHERS_ENABLED and the required settings (project 68, lot B2)."""
    print_section("Services: Enricher Enabled")
    print_info("Testing: LIBREFOLIO_ENRICHERS_ENABLED, EnricherRegistry's gate, no clean-up, the read cache after the switch, NOT_CONFIGURED")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_enabled.py", test_names)
    return run_command(cmd, "Enricher enabled tests", verbose=verbose)


def services_enricher_bindings(verbose: bool = False, test_names: list = None) -> bool:
    """Test the enricher bindings of an asset: config and state, the installed enrichers, their default order (project 68, lot B3)."""
    print_section("Services: Enricher Bindings")
    print_info("Testing: backend/app/services/enrichers/bindings.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_bindings.py", test_names)
    return run_command(cmd, "Enricher bindings tests", verbose=verbose)


def services_enricher_pages(verbose: bool = False, test_names: list = None) -> bool:
    """Test the source's page of each enricher of an asset (lane 82, lot ENR-LINK)."""
    print_section("Services: Enricher Pages")
    print_info("Testing: backend/app/services/enrichers/pages.py (page_urls)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_enricher_pages.py", test_names)
    return run_command(cmd, "Enricher pages tests", verbose=verbose)


def services_plugin_settings_crypto(verbose: bool = False, test_names: list = None) -> bool:
    """Test the encryption of the secret plugin settings and the re-encryption a restore needs."""
    print_section("Services: Plugin Settings Encryption")
    print_info("Testing: backend/app/services/plugin_settings/crypto.py (AES-256-GCM, AAD, key id, rekey, key status)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_settings_crypto.py", test_names)
    return run_command(cmd, "Plugin settings encryption tests", verbose=verbose)


def services_plugin_settings_runtime(verbose: bool = False, test_names: list = None) -> bool:
    """Test the resolution of plugin settings and their delivery at the asset and FX call boundaries."""
    print_section("Services: Plugin Settings Resolution and Delivery")
    print_info("Testing: plugin_settings/resolver.py, runtime.py, assets/core.py (call_provider), fx/runtime.py (call_fx_provider)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_settings_runtime.py", test_names)
    return run_command(cmd, "Plugin settings runtime tests", verbose=verbose)


def services_plugin_settings_service(verbose: bool = False, test_names: list = None) -> bool:
    """Test the plugin settings catalogue and the all-or-nothing writes on a private database."""
    print_section("Services: Plugin Settings Service")
    print_info("Testing: backend/app/services/plugin_settings/service.py (read_catalogue, write_settings)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_settings_service.py", test_names)
    return run_command(cmd, "Plugin settings service tests", verbose=verbose)


def services_secret_masking(verbose: bool = False, test_names: list = None) -> bool:
    """Test the masking of the secrets a plugin call carries, in its errors and its log lines."""
    print_section("Services: Secret Masking")
    print_info("Testing: backend/app/utils/runtime/secret_masking.py and its wiring in logging_config.configure_logging")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_secret_masking.py", test_names)
    return run_command(cmd, "Secret masking tests", verbose=verbose)


def services_plugin_settings_groups(verbose: bool = False, test_names: list = None) -> bool:
    """Test the shared settings groups: declaration, binding without own fields, missing, masking, fingerprint, gate."""
    print_section("Services: Plugin Settings Groups")
    print_info("Testing: register_group, validate_plugin_groups, BoundSettings.group, configure_instance, call_provider")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_settings_groups.py", test_names)
    return run_command(cmd, "Plugin settings groups tests", verbose=verbose)


def services_plugin_readiness(verbose: bool = False, test_names: list = None) -> bool:
    """Test the readiness check of the plugins: the rule of the call boundary, the managed profile, the provider lists."""
    print_section("Services: Plugin Readiness")
    print_info("Testing: plugin_settings/readiness.py, FAProviderInfo / FXProviderInfo, GET /assets/provider, GET /fx/providers")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_readiness.py", test_names)
    return run_command(cmd, "Plugin readiness tests", verbose=verbose)


def services_not_configured_writes(verbose: bool = False, test_names: list = None) -> bool:
    """Test the writes that would put an unconfigured plugin to use: an asset assignment, an FX route (project 76, N2)."""
    print_section("Services: Not Configured Writes")
    print_info("Testing: POST /assets/provider and POST /fx/providers/routes refuse a new unconfigured provider (422 NOT_CONFIGURED)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_not_configured_writes.py", test_names)
    return run_command(cmd, "Not configured writes tests", verbose=verbose)


def services_plugin_settings_guards(verbose: bool = False, test_names: list = None) -> bool:
    """Test the plugin settings guards: variables documented, derived names unique, AI Export never reads them."""
    print_section("Services: Plugin Settings Guards")
    print_info("Testing: registered declarations against .env.example, derived variable names, imports of services/ai_export/")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_plugin_settings_guards.py", test_names)
    return run_command(cmd, "Plugin settings guard tests", verbose=verbose)


def services_platform_readiness(verbose: bool = False, test_names: list = None) -> bool:
    """Test the readiness checks: database and migration codes (behind, ahead), the database revision, the head read once, no other detail in the response."""
    print_section("Services: Instance Readiness")
    print_info("Testing: backend/app/services/platform/readiness.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_platform_readiness.py", test_names)
    return run_command(cmd, "Instance readiness tests", verbose=verbose)


def services_await_restore_mode(verbose: bool = False, test_names: list = None) -> bool:
    """Test the «awaiting restore» mode's switch and startup (H-62, §6): awaiting_restore(), the startup check, Step.skip_when, the six skipped steps."""
    print_section("Services: Awaiting Restore Mode")
    print_info("Testing: config/platform.awaiting_restore(), config_audit on LIBREFOLIO_AWAIT_RESTORE, lifecycle.Step.skip_when, app_lifespan.STARTUP_STEPS")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_await_restore_mode.py", test_names)
    return run_command(cmd, "Awaiting restore mode tests", verbose=verbose)


def services_restore_guard(verbose: bool = False, test_names: list = None) -> bool:
    """Test the probe of an unreadable restore state and the startup it stops serving data (B-33, H)."""
    print_section("Services: Restore Guard")
    print_info("Testing: services/platform/restore_guard.py (probe_restore_state, restore_interrupted), app_lifespan.STARTUP_STEPS restore-state and the eight skipped steps")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_restore_guard.py", test_names)
    return run_command(cmd, "Restore guard tests", verbose=verbose)


def services_instance_key_check(verbose: bool = False, test_names: list = None) -> bool:
    """Test the instance key check: the check value, the state (file, then stored secrets), the start's four paths, the step (H5-7, H)."""
    print_section("Services: Instance Key Check")
    print_info("Testing: backend/app/services/platform/instance_key_check.py (key_check_value, instance_key_state, check_instance_key_at_start, check_instance_key), instance_key_accept, the step instance-key-check")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_instance_key_check.py", test_names)
    return run_command(cmd, "Instance key check tests", verbose=verbose)


def services_restore_owner_guard(verbose: bool = False, test_names: list = None) -> bool:
    """Test the guard's owner part: a restored instance serves no data until the owner has an account (H5-3, H)."""
    print_section("Services: Restore Owner Guard")
    print_info("Testing: restore_guard probe_owner_assignment, refresh_restore_state, restore_interrupted_reason, app_lifespan restore-owner step and the five steps skipped while the owner has no account, two-worker healing")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_restore_owner_guard.py", test_names)
    return run_command(cmd, "Restore owner guard tests", verbose=verbose)


def services_app_lifecycle(verbose: bool = False, test_names: list = None) -> bool:
    """Test the app's startup and shutdown steps and their runner, the middleware stack and the static site's routes."""
    print_section("Services: App Lifecycle")
    print_info("Testing: backend/app/services/platform/lifecycle.py, app_lifespan.py, middleware.py, static_site.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_app_lifecycle.py", test_names)
    return run_command(cmd, "App lifecycle tests", verbose=verbose)


def services_static_unknown_addresses(verbose: bool = False, test_names: list = None) -> bool:
    """Test what the backend answers for an address it does not know under api/ and /mkdocs/: a redirect to the app for a browser navigation, a JSON 404 for the rest (FB-23)."""
    print_section("Services: Unknown Addresses")
    print_info("Testing: backend/app/services/platform/static_site.py (frontend_catchall, mkdocs_static)")
    print_info("Tests: navigation (Sec-Fetch-Mode navigate, or Accept text/html without Sec-Fetch-Mode) -> 302 /; everything else -> JSON 404; what exists is unchanged")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_static_unknown_addresses.py", test_names)
    return run_command(cmd, "Unknown addresses tests", verbose=verbose)


def services_static_cache_policy(verbose: bool = False, test_names: list = None) -> bool:
    """Test the cache policy of the web app's files: hashed chunks immutable, the rest of /_app and the HTML revalidated (F28)."""
    print_section("Services: Static Cache Policy")
    print_info("Testing: backend/app/services/platform/static_site.py (the /_app mount, the HTML documents)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_static_cache_policy.py", test_names)
    return run_command(cmd, "Static cache policy tests", verbose=verbose)


def services_security_headers(verbose: bool = False, test_names: list = None) -> bool:
    """Test the security headers every response carries: nosniff, Referrer-Policy and Permissions-Policy, never overwritten (F15, D5)."""
    print_section("Services: Security Headers")
    print_info("Testing: backend/app/services/platform/security_headers.py (SecurityHeadersMiddleware), middleware.py (MIDDLEWARE_STACK), the app of backend/app/main.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_security_headers.py", test_names)
    return run_command(cmd, "Security headers tests", verbose=verbose)


def services_managed_headers(verbose: bool = False, test_names: list = None) -> bool:
    """Test the headers of the managed profile: frame protection and the report-only CSP, read when the middleware is built (D5)."""
    print_section("Services: Managed Profile Headers")
    print_info("Testing: backend/app/services/platform/security_headers.py (SecurityHeadersMiddleware with LIBREFOLIO_FRAME_PROTECTION and LIBREFOLIO_CSP_REPORT_ONLY), on fresh apps with the stack's entries and the static site")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_managed_headers.py", test_names)
    return run_command(cmd, "Managed profile headers tests", verbose=verbose)


def services_backup_archive(verbose: bool = False, test_names: list = None) -> bool:
    """Test the instance backup archive: layout, consistent database copy, manifest, build and check."""
    print_section("Services: Instance Backup Archive")
    print_info("Testing: backend/app/services/platform/instance_backup/paths.py, snapshot.py, manifest.py, archive.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_archive.py", test_names)
    return run_command(cmd, "Instance backup archive tests", verbose=verbose)


def services_backup_jobs(verbose: bool = False, test_names: list = None) -> bool:
    """Test the instance backup jobs: background and foreground runs, one at a time, state on disk, retention."""
    print_section("Services: Instance Backup Jobs")
    print_info("Testing: backend/app/services/platform/instance_backup/jobs.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_jobs.py", test_names)
    return run_command(cmd, "Instance backup jobs tests", verbose=verbose)


def services_switch_reads(verbose: bool = False, test_names: list = None) -> bool:
    """DF-7: one rule for an on/off switch (``utils/switch.py``), read the same by every environment variable and setting."""
    print_section("Services: Switch Reads (DF-7)")
    print_info("Testing: backend/app/utils/switch.py and its readers in config/ (accounts, __init__, plugins), global_settings_service, scheduler/settings")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_switch_reads.py", test_names)
    return run_command(cmd, "Switch reads tests", verbose=verbose)


def services_backup_state_durable(verbose: bool = False, test_names: list = None) -> bool:
    """H-5: the state of a backup job and of a restore check written durably (file fsync, rename, folder fsync)."""
    print_section("Services: Instance Backup State Durable (H-5)")
    print_info("Testing: backend/app/services/platform/instance_backup/jobs.py, restore_jobs.py (_write_state), paths.py (fsync_dir)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_state_durable.py", test_names)
    return run_command(cmd, "Instance backup state durable tests", verbose=verbose)


def services_backup_staging(verbose: bool = False, test_names: list = None) -> bool:
    """Test the check of a backup archive for a restore, on a copy: refusals, upgrade of the copy, report, one at a time."""
    print_section("Services: Instance Backup Staging")
    print_info("Testing: backend/app/services/platform/instance_backup/staging.py, paths.py (the restore's folders)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_staging.py", test_names)
    return run_command(cmd, "Instance backup staging tests", verbose=verbose)


def services_restore_non_iso_warning(verbose: bool = False, test_names: list = None) -> bool:
    """E-19b1: the restore check's warning non_iso_currencies: the report's schema, its builder, the check of a copy, the CLI's texts."""
    print_section("Services: Restore Non-ISO Currency Warning (E-19b1)")
    print_info("Testing: schemas/backup.py (RestoreStageReport.warnings), instance_backup/staging.py (_report, stage_archive on archives), scripts/backup_cli.py (_STAGE_WARNINGS)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_restore_non_iso_warning.py", test_names)
    return run_command(cmd, "Restore non-ISO currency warning tests", verbose=verbose)


def services_backup_apply(verbose: bool = False, test_names: list = None) -> bool:
    """Test a checked restore confirmed, applied at the next start, committed or rolled back; the restart."""
    print_section("Services: Instance Backup Restore")
    print_info("Testing: backend/app/services/platform/instance_backup/apply.py, restart.py, paths.py (the restore's state and folders), app_lifespan.py (the two steps)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_apply.py", test_names)
    return run_command(cmd, "Instance backup restore tests", verbose=verbose)


def services_backup_outcome(verbose: bool = False, test_names: list = None) -> bool:
    """Test the outcome of a restore read with a one-time ticket, without a session (lot B5c)."""
    print_section("Services: Instance Backup Restore Outcome")
    print_info("Testing: backend/app/services/platform/instance_backup/outcome.py, paths.py (the ticket's file), schemas/backup.py (RestoreOutcome)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_outcome.py", test_names)
    return run_command(cmd, "Instance backup restore outcome tests", verbose=verbose)


def services_backup_totals(verbose: bool = False, test_names: list = None) -> bool:
    """Test the ledger's control totals of a backup: read read-only from a database file, compared at a restore's check."""
    print_section("Services: Instance Backup Ledger Totals")
    print_info("Testing: backend/app/services/platform/instance_backup/totals.py (ledger_totals_of, compare_totals)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_totals.py", test_names)
    return run_command(cmd, "Instance backup ledger totals tests", verbose=verbose)


def services_backup_envelope(verbose: bool = False, test_names: list = None) -> bool:
    """Test the envelope of a secure backup (.lfbk): scrypt and AES-256-GCM in chunks, its header, every tampering."""
    print_section("Services: Secure Backup Envelope")
    print_info("Testing: backend/app/services/platform/instance_backup/envelope.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_envelope.py", test_names)
    return run_command(cmd, "Secure backup envelope tests", verbose=verbose)


def services_backup_sealed(verbose: bool = False, test_names: list = None) -> bool:
    """Test the sealed nightly backup (.tar of manifest, password.age, backup.lfbk; lot L3) against the common vectors."""
    print_section("Services: Sealed Backup")
    print_info("Testing: backend/app/services/platform/instance_backup/sealed.py, envelope.py (unlock_header), fixtures/backup_l3/")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_sealed.py", test_names)
    return run_command(cmd, "Sealed backup tests", verbose=verbose)


def services_backup_owner(verbose: bool = False, test_names: list = None) -> bool:
    """Test the owner's account after a restore in the managed profile (lot B5-1): the step after the commit."""
    print_section("Services: Restore Owner")
    print_info("Testing: backend/app/services/platform/instance_backup/owner.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_owner.py", test_names)
    return run_command(cmd, "Restore owner tests", verbose=verbose)


def services_backup_owner_real(verbose: bool = False, test_names: list = None) -> bool:
    """Test the owner's account after a restore with workstream A's real function (lot B5-1e): only the mail is played."""
    print_section("Services: Restore Owner, the real call")
    print_info("Testing: backend/app/services/platform/instance_backup/owner.py with backend/app/services/accounts/instance_owner.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_owner_real.py", test_names)
    return run_command(cmd, "Restore owner (real) tests", verbose=verbose)


def services_backup_owner_kept(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a restore from the hosting panel on a managed instance keeps the owner's password and sessions (lot B5-1l)."""
    print_section("Services: Restore Owner kept")
    print_info("Testing: instance_backup/staging.py (_owner_marks, StagingReport.owner_marks), apply.py (keeps_owner, OWNER_OUTCOME_KEPT, confirm_restore, finish_pending_restore, _close_the_way_in), owner.assign_restored_owner")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_owner_kept.py", test_names)
    return run_command(cmd, "Restore owner kept tests", verbose=verbose)


def services_backup_owner_password(verbose: bool = False, test_names: list = None) -> bool:
    """Test the owner of a restored managed instance chosen with their password (lot 161-H1): it stays valid."""
    print_section("Services: Restore Owner chosen with their password")
    print_info("Testing: instance_backup/apply.py (OwnerPassword, confirm_restore, _proof_stands, _close_owner_account, record_owner_by_hand, reset_owner_assignment), stage_peek.account_hash, staging.py (OwnerCandidate.has_password)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_owner_password.py", test_names)
    return run_command(cmd, "Restore owner password tests", verbose=verbose)


def services_backup_users_limit(verbose: bool = False, test_names: list = None) -> bool:
    """Test a backup with more active accounts than LIBREFOLIO_MAX_USERS: the check only warns, the confirmation never refuses (lot B5-1k2)."""
    print_section("Backup users limit: the report warns, the confirmation never refuses")
    print_info("Testing: instance_backup/staging.py (users_active, users_limit, users_over_limit, the warning users_over_limit), apply.py (confirm_restore accepts, the state gains nothing)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_users_limit.py", test_names)
    return run_command(cmd, "Backup users limit tests", verbose=verbose)


def services_backup_secure_rules(verbose: bool = False, test_names: list = None) -> bool:
    """Test the rules of a secure backup: its password (the accounts' rules, at least 12 characters) and the key it carries."""
    print_section("Services: Secure Backup Rules")
    print_info("Testing: backend/app/services/platform/instance_backup/secure.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_secure_rules.py", test_names)
    return run_command(cmd, "Secure backup rules tests", verbose=verbose)


def services_backup_secure(verbose: bool = False, test_names: list = None) -> bool:
    """Test a secure backup through the services: the job that encrypts it with the key, the check of an envelope, the secrets re-encrypted."""
    print_section("Services: Secure Backup")
    print_info("Testing: backend/app/services/platform/instance_backup/jobs.py, archive.py, staging.py, restore_jobs.py (lot B4)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_secure.py", test_names)
    return run_command(cmd, "Secure backup tests", verbose=verbose)


def services_backup_leftovers(verbose: bool = False, test_names: list = None) -> bool:
    """Test the startup cleanup of what killed runs left in clear (lot B4b, B-23, decision N66)."""
    print_section("Services: Backup Leftovers")
    print_info("Testing: backend/app/services/platform/instance_backup/leftovers.py, restore_jobs.py, jobs.py (lot B4b)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_leftovers.py", test_names)
    return run_command(cmd, "Backup leftovers tests", verbose=verbose)


def services_backup_retention(verbose: bool = False, test_names: list = None) -> bool:
    """Test the kept backups and their clean-up: the names, list_kept, plan_cleanup, apply_cleanup (lot FB-24)."""
    print_section("Services: Backup Retention")
    print_info("Testing: backend/app/services/platform/instance_backup/paths.py (kept_folder_name, is_kept_name, kept_dir), retention.py (list_kept, plan_cleanup, apply_cleanup)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_retention.py", test_names)
    return run_command(cmd, "Backup retention tests", verbose=verbose)


def services_backup_cleanup_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test the settings of the clean-up of the kept backups and read_policy (lot FB-24)."""
    print_section("Services: Backup Cleanup Settings")
    print_info("Testing: schemas/settings.py (backup_cleanup_max_mb, backup_cleanup_max_days), global_settings_service.py, settings_service.py, retention.py (read_policy)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_cleanup_settings.py", test_names)
    return run_command(cmd, "Backup cleanup settings tests", verbose=verbose)


def services_storage_usage(verbose: bool = False, test_names: list = None) -> bool:
    """Test what the data directory weighs: folder_bytes, measure_storage, read_limit (lot FB-29)."""
    print_section("Services: the storage usage")
    print_info("Testing: backend/app/services/platform/storage_usage.py (folder_bytes, measure_storage, read_limit)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_storage_usage.py", test_names)
    return run_command(cmd, "Storage usage tests", verbose=verbose)


def services_admin_notices(verbose: bool = False, test_names: list = None) -> bool:
    """Test the administrator's notices beside the security checks (lot CF-7d)."""
    print_section("Services: the administrator's notices")
    print_info("Testing: backend/app/services/platform/admin_notices.py and the notices of GET /security/checks")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_admin_notices.py", test_names)
    return run_command(cmd, "Admin notices tests", verbose=verbose)


def services_storage_limit(verbose: bool = False, test_names: list = None) -> bool:
    """Test the space limit applied: judge, the problems over a data directory, the estimate of a backup, the manual backup (lot C8)."""
    print_section("Services: the storage limit applied")
    print_info("Testing: backend/app/services/platform/storage_limit.py (judge, problem_for_added, problem_for_total, backup_estimate_bytes, storage_limit_detail), api/v1/backup/job_views.py (the manual backup)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_storage_limit.py", test_names)
    return run_command(cmd, "Storage limit tests", verbose=verbose)


def services_work_dir(verbose: bool = False, test_names: list = None) -> bool:
    """Test the work and cache folders outside the data directory, and SQLite's temporary folder inside it (lot CLD-3b)."""
    print_section("Services: the work folder and the cache folder")
    print_info("Testing: backend/app/config/work_dir.py (ensure_work_dir, ensure_cache_dir, their subfolders, prepare_sqlite_tmp_dir), Dockerfile (no VOLUME)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_work_dir.py", test_names)
    return run_command(cmd, "Work folder tests", verbose=verbose)


def services_launcher(verbose: bool = False, test_names: list = None) -> bool:
    """Test the launcher that starts the server again in place for a restore (lot CLD-3c)."""
    print_section("Services: the launcher of the server")
    print_info("Testing: backend/app/launcher.py (SIGUSR1, SIGTERM, SIGINT, a failed start), instance_backup/restart.py (request_restart)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_launcher.py", test_names)
    return run_command(cmd, "Launcher tests", verbose=verbose)


def services_backup_restart_request(verbose: bool = False, test_names: list = None) -> bool:
    """Test the restart a restore confirmed on the command line asks of the running server."""
    print_section("Services: the restart the command line asks for")
    print_info("Testing: backend/app/services/platform/instance_backup/restart_request.py, apply.py (serving_now, restart_refusal), the lifespan's step, the idle monitor's check")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_restart_request.py", test_names)
    return run_command(cmd, "Restart request tests", verbose=verbose)


def services_backup_replace(verbose: bool = False, test_names: list = None) -> bool:
    """Test a restore applied in place behind a safety backup (lot CLD-3c)."""
    print_section("Services: a restore applied in place")
    print_info("Testing: backend/app/services/platform/instance_backup/replace.py, apply.py (mode replace), retention.py, leftovers.py (sweep_work_folder)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_replace.py", test_names)
    return run_command(cmd, "Backup replace tests", verbose=verbose)


def services_backup_space_needed(verbose: bool = False, test_names: list = None) -> bool:
    """Test the room the jobs stopped for want of space still need, per disk (lot CLD-3d)."""
    print_section("Services: the room the stopped jobs need")
    print_info("Testing: backend/app/services/platform/instance_backup/space_needed.py, jobs.py, restore_jobs.py (no_space)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_space_needed.py", test_names)
    return run_command(cmd, "Backup space needed tests", verbose=verbose)


def services_backup_restore_room(verbose: bool = False, test_names: list = None) -> bool:
    """Test which kept backups may go for the safety backup of a restore, and who decides."""
    print_section("Services: the room of a restore's safety backup")
    print_info("Testing: backend/app/services/platform/instance_backup/restore_room.py, apply.py (confirm_restore, _swap), retention.py (policy_of_data_dir), backup_reminder.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_restore_room.py", test_names)
    return run_command(cmd, "Restore room tests", verbose=verbose)


def services_backup_last_backup(verbose: bool = False, test_names: list = None) -> bool:
    """Test the date of the last sound backup, kept after the backup is gone."""
    print_section("Services: the date of the last backup")
    print_info("Testing: backend/app/services/platform/instance_backup/last_backup.py, jobs.py (_run), the startup step last-backup")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_last_backup.py", test_names)
    return run_command(cmd, "Last backup date tests", verbose=verbose)


def services_backup_earlier_restore(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a restore an earlier version left half way stops the start before anything is touched."""
    print_section("Services: a restore an earlier version left half way")
    print_info("Testing: backend/app/services/platform/instance_backup/earlier_restore.py, launcher.py (exit status 78), apply.py (apply_pending_restore, recover_unreadable_restore)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_earlier_restore.py", test_names)
    return run_command(cmd, "Earlier version's restore tests", verbose=verbose)


def services_backup_confirmation_expiry(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a confirmed restore is valid for 24 hours."""
    print_section("Services: a confirmed restore is valid for 24 hours")
    print_info("Testing: backend/app/services/platform/instance_backup/apply.py (CONFIRMATION_LIFETIME, stage_expired)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_confirmation_expiry.py", test_names)
    return run_command(cmd, "Restore confirmation expiry tests", verbose=verbose)


def services_restore_waiting(verbose: bool = False, test_names: list = None) -> bool:
    """Test the checks of a restore that wait for a decision (lot C9-6)."""
    print_section("Services: the restore checks waiting for a decision")
    print_info("Testing: backend/app/services/platform/instance_backup/restore_jobs.py (waiting_checks)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_restore_waiting.py", test_names)
    return run_command(cmd, "Restore waiting checks tests", verbose=verbose)


def services_restore_stage_peek(verbose: bool = False, test_names: list = None) -> bool:
    """Test what the opened copy of a check tells, and a kept backup taken as a restore's archive (lot C9-8, 9, 10)."""
    print_section("Services: the opened copy of a restore check")
    print_info("Testing: instance_backup/stage_peek.py (verify_admin_password, admin_avatar), restore_jobs.upload_from_kept")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_restore_stage_peek.py", test_names)
    return run_command(cmd, "Restore stage peek tests", verbose=verbose)


def services_storage_limit_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test the limit of the storage bar: the variable, the setting and the lock (lot FB-29)."""
    print_section("Services: the storage limit settings")
    print_info("Testing: config/backup.py (storage_limit_override_mb), schemas/settings.py (storage_limit_mb), global_settings_service.py, settings_service.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_storage_limit_settings.py", test_names)
    return run_command(cmd, "Storage limit settings tests", verbose=verbose)


def services_scheduler_backup_cleanup(verbose: bool = False, test_names: list = None) -> bool:
    """Test the hourly clean-up of the kept backups in the scheduler's run (lot FB-24)."""
    print_section("Services: Scheduler Backup Cleanup")
    print_info("Testing: backend/app/services/platform/scheduler/scheduler.py (run_due_jobs), with the fakes of test_scheduler_catchup.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_backup_cleanup.py", test_names)
    return run_command(cmd, "Scheduler backup cleanup tests", verbose=verbose)


def services_backup_checks(verbose: bool = False, test_names: list = None) -> bool:
    """Test the backup's configuration checks: the hosting panel's token and the restore's upload limit (lot B-9)."""
    print_section("Services: Backup Configuration Checks")
    print_info("Testing: backend/app/services/platform/instance_backup/checks.py, config_audit.py (BACKUP_CONFIG_CHECKS)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_backup_checks.py", test_names)
    return run_command(cmd, "Backup configuration checks tests", verbose=verbose)


def services_series_export_csv(verbose: bool = False, test_names: list = None) -> bool:
    """Test the CSV of the series exports against formula injection (lot B-39): a cell a spreadsheet would read as a formula is escaped."""
    print_section("Services: Series Export CSV")
    print_info("Testing: backend/app/services/platform/series_export.py (stream_rows_as_csv, stream_rows_as_json)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_series_export_csv.py", test_names)
    return run_command(cmd, "Series export CSV tests", verbose=verbose)


def services_my_data_transactions(verbose: bool = False, test_names: list = None) -> bool:
    """Test the transactions.csv of «Download my data» (lot PV-X1): written, imported back by the generic CSV and saved, it gives the same transactions."""
    print_section("Services: My Data, Transactions")
    print_info("Testing: backend/app/services/my_data/transactions_csv.py, and the generic CSV plugin's leading apostrophe")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_my_data_transactions.py", test_names)
    return run_command(cmd, "My data transactions tests", verbose=verbose)


def services_my_data_export(verbose: bool = False, test_names: list = None) -> bool:
    """Test the ZIP of «Download my data» (lot PV-X1): its files, whose data, no secret, names, the stream, the README, the limit."""
    print_section("Services: My Data, ZIP")
    print_info("Testing: backend/app/services/my_data/, MyDataResponse (api/v1/my_data.py)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_my_data_export.py", test_names)
    return run_command(cmd, "My data export tests", verbose=verbose)


def services_logging_errors(verbose: bool = False, test_names: list = None) -> bool:
    """Test the error helpers and the log of a failure: one traceback per exception, the «reported» mark, uvicorn's duplicate dropped (H-60)."""
    print_section("Services: Errors in the Log")
    print_info("Testing: backend/app/utils/runtime/errors.py (causes, root, shown error, reason code, reported mark) and backend/app/logging_config.py (LibreFolioBoundLogger, add_log_level, the uvicorn.error filter)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_logging_errors.py", test_names)
    return run_command(cmd, "Errors in the log tests", verbose=verbose)


def services_logging_access_filter(verbose: bool = False, test_names: list = None) -> bool:
    """Test the credential mask of uvicorn's request lines: the rule, the filter on any record, uvicorn's HTTP and WebSocket records, configure_logging installing it once on each logger and closing the handlers it removes."""
    print_section("Services: Credentials in uvicorn's Request Lines")
    print_info("Testing: backend/app/logging_config.py (mask_query_credentials, _QueryCredentialFilter, configure_logging)")
    print_info("Tests: the rule (decoded names, nested URL, encoded-value limit), every string arg masked in place, the message without args, format strings never rewritten, uvicorn's h11/httptools access and WebSocket handshake lines with negative controls, one filter per logger after two calls")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_logging_access_filter.py", test_names)
    return run_command(cmd, "Access log credential tests", verbose=verbose)


def services_donation_popup(verbose: bool = False, test_names: list = None) -> bool:
    """Test donation-popup trigger decision logic (should_show_donation_popup, record_login_and_maybe_show_popup)."""
    print_section("Services: Donation Popup")
    print_info("Testing: backend/app/services/accounts/donation_popup_service.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_donation_popup_service.py", test_names)
    return run_command(cmd, "Donation popup service tests", verbose=verbose)


def services_donation_managed(verbose: bool = False, test_names: list = None) -> bool:
    """Test F05 (A9): no donation popup on a managed instance, the counters still kept."""
    print_section("Services: Donation Popup on a Managed Instance (A9)")
    print_info("Testing: donation_popup_service.is_donation_popup_disabled/record_login_and_maybe_show_popup under LIBREFOLIO_PROFILE")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_donation_managed_profile.py", test_names)
    return run_command(cmd, "Donation popup on a managed instance tests", verbose=verbose)


def services_legal_links(verbose: bool = False, test_names: list = None) -> bool:
    """Test F09 (A9): LIBREFOLIO_TOS_URL and LIBREFOLIO_PRIVACY_URL, read and published."""
    print_section("Services: Legal Links (A9)")
    print_info("Testing: config/platform.py tos_url/privacy_url, services/platform/instance_links.py terms_link/privacy_link")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_legal_links.py", test_names)
    return run_command(cmd, "Legal links tests", verbose=verbose)


def services_date_sentinel(verbose: bool = False, test_names: list = None) -> bool:
    """Test date sentinel resolution (min/max/passthrough, broker filter)."""
    print_section("Services: Date Sentinel Resolution")
    print_info("Testing: backend/app/services/platform/date_sentinel.py (resolve_date_sentinels)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_date_sentinel.py", test_names)
    return run_command(cmd, "Date sentinel tests", verbose=verbose)


def services_file_preview(verbose: bool = False, test_names: list = None) -> bool:
    """Test file preview service helpers (CSV/Excel/text detection)."""
    print_section("Services: File Preview Helpers")
    print_info("Testing: backend/app/services/files/file_preview.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_file_preview.py", test_names)
    return run_command(cmd, "File preview tests", verbose=verbose)


def services_fx_sync(verbose: bool = False, test_names: list = None) -> bool:
    """Test FX pair-sync orchestration branches in services/fx/sync.py."""
    print_section("Services: FX Sync Orchestration")
    print_info("Testing: backend/app/services/fx/sync.py")
    print_info("Tests: _is_date_within_sync_range (N83: no 1900-01-01 floor), sync_pairs_bulk._process_route/._compute_multi_step")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_sync_service.py", test_names)
    return run_command(cmd, "FX sync service tests", verbose=verbose)


def services_fx_sync_single_flight(verbose: bool = False, test_names: list = None) -> bool:
    """Test the one-sync-per-FX-pair guard: the registry, the 409 of POST /fx/currencies/sync, the weekly job (81 U35)."""
    print_section("Services: FX Sync, one per pair at a time")
    print_info("Testing: backend/app/services/fx/sync_claims.py, POST /fx/currencies/sync (in process, no server)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_fx_sync_single_flight.py", test_names)
    return run_command(cmd, "FX sync single-flight tests", verbose=verbose)


def services_provider_registry_misc(verbose: bool = False, test_names: list = None) -> bool:
    """Test provider registry helper branches not covered by contract tests."""
    print_section("Services: Provider Registry Helpers")
    print_info("Testing: backend/app/services/platform/provider_registry.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_provider_registry_misc.py", test_names)
    return run_command(cmd, "Provider registry helper tests", verbose=verbose)


def services_scheduler_joblog_misc(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler job log read/rotate helpers."""
    print_section("Services: Scheduler Job Log Helpers")
    print_info("Testing: backend/app/services/platform/scheduler/joblog.py")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_joblog_misc.py", test_names)
    return run_command(cmd, "Scheduler job log tests", verbose=verbose)


def services_scheduler_jobs(verbose: bool = False, test_names: list = None) -> bool:
    """Test the two scheduler job bodies end to end, with the bulk calls doubled."""
    print_section("Services: Scheduler Job Bodies")
    print_info("Testing: backend/app/services/platform/scheduler/jobs.py")
    print_info("Tests: _classify_job_status, run_current_price_refresh, run_history_sync")
    print_info("get_current_prices_bulk / bulk_refresh_prices / sync_pairs_bulk doubled — no provider calls, no price writes")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_jobs.py", test_names)
    return run_command(cmd, "Scheduler job body tests", verbose=verbose)


def services_scheduler_last_fx_dates(verbose: bool = False, test_names: list = None) -> bool:
    """Test the X-R45 revert on the history sync's lookup: the real _last_fx_dates answers the latest stored rate's date, whatever its value (lane DB)."""
    print_section("Services: Scheduler Last FX Dates (X-R45 reverted)")
    print_info("Testing: backend/app/services/platform/scheduler/jobs.py (_last_fx_dates, _history_sync_start) on the lane database")
    print_info("Tests: 1.5 on D1 and a legacy 0 / inf / 1E+14 on D2 → D2 for both slugs, the sync starting the day after D2 (not fetched again); a legacy rate alone → its date, D2; guard: a usable latest rate (2, 1E-10, 99999999999999) → D2")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_last_fx_dates.py", test_names)
    return run_command(cmd, "Scheduler last FX dates tests", verbose=verbose)


def services_scheduler_joblog_builders(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler job log entry builders and the append/rotate/read round trip."""
    print_section("Services: Scheduler Job Log Builders")
    print_info("Testing: backend/app/services/platform/scheduler/joblog.py")
    print_info("Tests: append/rotate/read round trip, build_current_price_entry, build_history_sync_entry, StrEnum guard")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_joblog_builders.py", test_names)
    return run_command(cmd, "Scheduler job log builder tests", verbose=verbose)


def services_scheduler_settings_misc(verbose: bool = False, test_names: list = None) -> bool:
    """Test scheduler settings local-time-to-UTC conversion."""
    print_section("Services: Scheduler Settings TZ Conversion")
    print_info("Testing: backend/app/services/platform/scheduler/settings.py (_local_times_to_utc)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_scheduler_settings_misc.py", test_names)
    return run_command(cmd, "Scheduler settings TZ conversion tests", verbose=verbose)


def services_ai_export(verbose: bool = False, test_names: list = None) -> bool:
    """Run the complete component-based AI Export service test set."""
    print_section("Services: AI Export")
    print_info("Testing the component runtime, datasets, analyses, temporal policy, and serialization")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *AI_EXPORT_SERVICE_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "AI Export service tests", verbose=verbose)


def services_ai_export_pure(verbose: bool = False, test_names: list = None) -> bool:
    """Run the pure AI Export calculation contracts (no DB, no server, no network)."""
    print_section("Services: AI Export Pure Contracts")
    print_info("Testing payload invariants, temporal aggregators, observed FX math, and shared technical helpers")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *AI_EXPORT_PURE_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "AI Export pure contract tests", verbose=verbose)


def services_ai_export_period_bounds(verbose: bool = False, test_names: list = None) -> bool:
    """Run the AI Export period bound (R13-SEC7-1): the period a snapshot hands its components (no DB, no network)."""
    print_section("Services: AI Export Period Bounds (R13-SEC7-1)")
    print_info("Testing: backend/app/services/ai_export/runtime_service.py (prepare_request, build_snapshot)")
    print_info("Tests: period end clamped to tomorrow, start to 100 years before it, extreme periods bounded fast")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_ai_export_period_bounds.py", test_names)
    return run_command(cmd, "AI Export period bound tests", verbose=verbose)


def services_ai_export_one_at_a_time(verbose: bool = False, test_names: list = None) -> bool:
    """Run the AI Export queue (EX-P5): one export at a time per process (own temporary database, no network)."""
    print_section("Services: AI Export One at a Time (EX-P5)")
    print_info("Testing: backend/app/services/ai_export/turns.py, runtime_service.py (build_snapshot), api/v1/ai_export.py")
    print_info("Tests: order, failure, cancel, a page that closes while waiting or building, no database connection while waiting, the two 90 s limits, 499 and 504")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_ai_export_one_at_a_time.py", test_names)
    return run_command(cmd, "AI Export queue tests", verbose=verbose)


def services_ai_export_processes(verbose: bool = False, test_names: list = None) -> bool:
    """Run the AI Export's processes (EX-P7c): the indicators of many assets shared out (own temporary database, no network)."""
    print_section("Services: AI Export Processes (EX-P7c)")
    print_info("Testing: technical_shared/series_processes.py, assets/asset_series_job.py, config/platform.py (LIBREFOLIO_AI_EXPORT_PROCESSES)")
    print_info("Tests: same bytes with 1, 2, 3 and 4 processes; how many for so many assets; the database free meanwhile; a closed page, a time limit, a failure and a killed chief")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_ai_export_processes.py", test_names)
    return run_command(cmd, "AI Export process tests", verbose=verbose)


def services_ai_export_build_ahead(verbose: bool = False, test_names: list = None) -> bool:
    """Run the sections the AI Export builds while its processes compute (EX-P7c): no DB, no process, no network."""
    print_section("Services: AI Export Sections Built Ahead (EX-P7c)")
    print_info("Testing: backend/app/services/ai_export/build_ahead.py, dependencies.py (built)")
    print_info("Tests: the answer, the error and the diagnostics of an export built in one row, whatever fails; what is built meanwhile; the series ended with the export")
    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_ai_export_build_ahead.py", test_names)
    return run_command(cmd, "AI Export sections built ahead tests", verbose=verbose)


def services_provider_errors(verbose: bool = False, test_names: list = None) -> bool:
    """Run the provider error-path contracts (no DB, no server, no network)."""
    print_section("Services: Provider Error Paths")
    print_info("Testing what happens when a price provider misbehaves: empty response, HTML instead of JSON,")
    print_info("missing field, unexpected date format, timeout, unknown ticker")
    cmd = [*pipenv_prefix(), "python", "-m", "pytest", *PROVIDER_ERROR_TEST_PATHS, "-v"]
    if test_names:
        cmd.extend(["-k", " or ".join(test_names)])
    return run_command(cmd, "Provider error-path tests", verbose=verbose)


def services_borsa_italiana_search(verbose: bool = False, test_names: list = None) -> bool:
    """Test Borsa Italiana provider search (single-fetch, IT+EN variants, ISIN hit)."""
    print_section("Services: Borsa Italiana Search")
    print_info("Testing: backend/app/services/asset_source_providers/borsa_italiana/plugin.py (search)")
    print_info("External engine mocked — no live Borsa Italiana calls")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_borsa_italiana_search.py", test_names)
    return run_command(cmd, "Borsa Italiana search tests", verbose=verbose)


def services_borsa_italiana_funds(verbose: bool = False, test_names: list = None) -> bool:
    """Test Borsa Italiana mutual-fund NAV path + resolve_url capability."""
    print_section("Services: Borsa Italiana Funds")
    print_info("Testing: fund detail-page NAV via provider_params.codice_fondo")
    print_info("Scraping library mocked — no live Borsa Italiana calls")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_borsa_italiana_funds.py", test_names)
    return run_command(cmd, "Borsa Italiana funds tests", verbose=verbose)


def services_web_link_finder(verbose: bool = False, test_names: list = None) -> bool:
    """Test web_link_finder unit behaviour + search orchestration augmentation."""
    print_section("Services: Web Link Finder")
    print_info("Testing: backend/app/services/assets/web_link_finder.py")
    print_info("External engine mocked — no live ddgs/network call")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_web_link_finder.py", test_names)
    return run_command(cmd, "Web link finder tests", verbose=verbose)


def _services_setup() -> bool:
    """Start this category from a clean, empty database."""
    print_info("\n⚙️  Creating clean test database for services tests...")
    if not db_create(verbose=False):
        print_error("Failed to create clean test database")
        print_warning("Services tests may fail due to dirty database state")
        return False
    print_success("Clean test database created\n")
    return True


def services_tools_registry(verbose: bool = False, test_names: list = None) -> bool:
    """Test private Tool registry publication and read-only catalog projection."""
    print_section("Services: Tool Registry")
    print_info("Testing: private typed plugins, transactional discovery and catalog policies")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_tools_registry.py", test_names)
    return run_command(cmd, "Tool registry tests", verbose=verbose)


def services_tools_lifecycle(verbose: bool = False, test_names: list = None) -> bool:
    """Test owned Tool worker lifecycles in a separately authorized resource slot."""
    print_section("Services: Tool Lifecycle")
    print_info("Testing: real POSIX spawn, pipes, quotas, cancellation and descendant teardown")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_tools_executor.py", test_names)
    return run_command(cmd, "Tool lifecycle tests", verbose=verbose)


def services_tools_process_one(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a Tool worker ended with its helpers gives its place back on a server that runs in a container."""
    print_section("Services: Tool Clean-up in a Container")
    print_info("Testing: the clean-up of backend/app/services/tools/process_tree.py when the server is process 1, or another process is")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_tools_process_one.py", test_names)
    return run_command(cmd, "Tool clean-up in a container tests", verbose=verbose)


def services_tools_worker_startup(verbose: bool = False, test_names: list = None) -> bool:
    """Test what a Tool worker loads and builds before it answers: no database module, its own Tool only, no snapshot."""
    print_section("Services: Tool Worker Start-up")
    print_info("Testing: tools/worker.py (_execute) and tools/registry.py (load_definition), each job in a fresh interpreter")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_tools_worker_startup.py", test_names)
    return run_command(cmd, "Tool worker start-up tests", verbose=verbose)


def services_tool_settings_contract(verbose: bool = False, test_names: list = None) -> bool:
    """Test the settings of the Tool family: rules, quarantine, tool-code keys, worker binding, refusal of an unconfigured Tool."""
    print_section("Services: Tool Settings Contract")
    print_info("Testing: plugin_settings/fields.py (FAMILY_RULES['tool']), tools/base.py, registry.py, worker.py (settings), executor.py (settings), api/v1/tools.py (compute_tools)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_tool_settings_contract.py", test_names)
    return run_command(cmd, "Tool settings contract tests", verbose=verbose)


def services_tool_settings_runtime(verbose: bool = False, test_names: list = None) -> bool:
    """Test the values of a Tool on a private database: configure_instance, bound_settings_for_batch, the catalogue and the writes."""
    print_section("Services: Tool Settings Resolution and Catalogue")
    print_info("Testing: plugin_settings/runtime.py (plugin_code), tools/settings.py (bound_settings_for_batch), plugin_settings/service.py (family tool)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_tool_settings_runtime.py", test_names)
    return run_command(cmd, "Tool settings runtime tests", verbose=verbose)


def services_tool_settings_lifecycle(verbose: bool = False, test_names: list = None) -> bool:
    """Test a Tool's settings through the real executor and the real spawn worker."""
    print_section("Services: Tool Settings Lifecycle")
    print_info("Testing: real POSIX spawn workers receive the values the parent resolved (ToolWorkerJob.settings), per tool code and per caller")

    cmd = _build_pytest_cmd("backend/test_scripts/test_services/test_tool_settings_lifecycle.py", test_names)
    return run_command(cmd, "Tool settings lifecycle tests", verbose=verbose)


def services_all(verbose: bool = False) -> bool:
    """Run all backend service tests."""
    if _common.nothing_left_to_run("services"):
        return _common.consolidated_verdict("services")
    print_header("LibreFolio Backend Services Tests")
    print_info("Testing business logic and service layer")
    print_info("No backend server required")

    _common.run_category_setup("services")

    return _run_test_suite(
        suite_name="Backend Services Tests",
        tests=_get_category_tests_for_all("services", verbose),
        verbose=verbose,
        header_msg=None,
        summary_title="Backend Services Test Summary",
        success_msg="All backend services tests passed! 🎉",
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all service test entries."""
    cat = make_category(
        help_text="Backend service logic tests (conversions, calculations, CRUD)",
        description="""
Backend Service Tests

Tests for business logic and service layer:
  • FX conversion (direct, inverse, roundtrip, forward-fill)
  • Asset source (provider assignment, synthetic yield)
  • Provider registry (lookup, priority, fallback)
  • Transaction service (CRUD, balance, links)
  • Broker service (CRUD, summaries)

Note: No backend server required.
""",
        setup=_services_setup,
        setup_exclusive=True,
        # Earned: all 85 units ran concurrently across 4 workers on the empty
        # database this category's setup builds — 2m42 → 1m16, zero reds. They
        # never talk to a server; each opens its own session and creates the rows
        # it then reads back.
        #
        # That last sentence is the load-bearing claim, and it is a claim about
        # every unit, so any unit that breaks it must opt out with
        # `exclusive_because`. Three did, and only 8 workers exposed them: an
        # autouse fixture that truncates a whole shared table is not "its own
        # rows", and a unit that reads rows it seeded once per *module* loses
        # them to a neighbour that truncates once per *test*.
        default_isolation="write-scoped",
    )
    add_test(
        cat,
        "fx-conversion",
        services_fx_conversion,
        name="FX Conversion",
        desc="Currency conversion algorithms",
        prereq="Database created",
        exclusive_because="its assertions are about the oldest and newest EUR/USD row in the whole fx_rates table (backward fill, missing-rate boundary), and the service under test queries that table without a source filter, so a neighbour inserting any EUR/USD rate moves the boundary this unit measures",
    )
    add_test(
        cat,
        "release-check",
        services_release_check,
        name="Release Check (PV-U1)",
        desc="The update check the server makes: the update_check_enabled switch (off and locked in the managed profile), the GitHub lookup (fixed address, nothing about the instance, only stable releases, kept one hour, nothing in test mode), GET /system/latest-release and the 404 of both update routes when managed",
        # PURE: a private SQLite file per test, a mock transport in place of GitHub, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "fx-rate-steps",
        services_fx_rate_steps,
        name="FX Rate Steps (P3)",
        desc="unit_rate_steps: at/rate_day_at == convert_bulk(Currency(1)) bit for bit (as_tuple) and its rate date on every window day, direct and inverse; steps = each window's first day with its anchor + usable rows inside; unusable rates skipped; disjoint, overlapping, touching windows; 501 and 1 035 pairs in ⌈n/500⌉ statements; ValueError on a one-currency pair or a backward window",
        # PURE: one private in-memory SQLite per test (create_all), disposed at teardown; no service replaced.
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-core",
        services_pac_planner_core,
        name="PAC/Rebalancer Exact Core",
        desc="Canonical rational arithmetic, posting, fee, FX and tax primitives plus strict v2 normalization, exact model mapping, typed issue precedence and the engine's data boundary (no database, no planner source)",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-evaluator",
        services_pac_planner_evaluator,
        name="PAC/Rebalancer Exact Evaluator",
        desc="Exact policy views, Broker-qualified decisions, ledger replay, constraints, objectives and deterministic conflicts",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-oracle",
        services_pac_planner_oracle,
        name="PAC/Rebalancer Exhaustive Oracle",
        desc="Test-only referee: exhaustive candidate enumeration, domain-size estimation and cap, lexicographic best-candidate selection and checkpoint cancellation",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-policies",
        services_pac_planner_policies,
        name="PAC/Rebalancer Policy Compiler",
        desc="Scenario facts, hard constraint boundaries, objective cascade and scope guard over a compiled SCIP MIP",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-solver",
        services_pac_planner_solver,
        name="PAC/Rebalancer Lexicographic Solver",
        desc="Lexicographic SCIP cascade adapter: exhaustive-oracle agreement, stage scoping, evidence shape, honest limits and the first-stage infeasible verdict",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-sales",
        services_pac_planner_sales,
        name="Rebalancer Sales",
        desc="«Invest and sell»: proceeds, fees, inventory and cash rule of the SCIP model against the exact replay, the hand-computed cases T2 and T7, exhaustive-oracle agreement, the sale rows and steps of the published plan",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-taxes",
        services_pac_planner_taxes,
        name="Rebalancer Taxes",
        desc="Foreign withholding, offset by scope and basket, carried losses, the cells that pay: the replay on the hand-computed cases T3 and T7 to T10, the SCIP model against it and against the exhaustive oracle, the tax rows and the note on currencies of the published plan, where a declared tax is set aside and the finishing pass of a plan stopped on its limit",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-properties",
        services_pac_planner_properties,
        name="Rebalancer Score Properties",
        desc="Plans that end in the same place rank by the money they lose, over every plan of a small scenario; a needless conversion only adds its loss",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-proof",
        services_pac_planner_proof,
        name="PAC/Rebalancer Proof Semantics",
        desc="Sealed solver-status witnesses: optimal only when every stage closed, infeasible only at the first stage, limits and anomalies never proven",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-wire-numbers",
        services_pac_planner_wire_numbers,
        name="PAC/Rebalancer Wire Numbers",
        desc="Lossless exact-to-wire projection, canonical spelling, non-authoritative display and fail-closed envelope limits",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-soundness",
        services_pac_planner_soundness,
        name="Rebalancer Distance Soundness",
        desc="Every square of the Rebalancer's distance holds one variable; the G5 seed whose cuts excluded better plans no longer bounds the score above a valid plan",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-second-proof",
        services_pac_planner_second_proof,
        name="PAC Second Proof",
        desc="The PAC's «Target first» never calls a plan proven while a better one exists: the known false seeds, plans made worse on purpose, the time that ends first, a search that pauses",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-wasted-fee",
        services_pac_planner_wasted_fee,
        name="Planner Wasted Fee",
        desc="Paying a cost never brings a plan nearer its target: the smallest cases seen, every plan of small cases of both Tools, the model against the exact replay, the cash with no road",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-other-cash",
        services_pac_planner_other_cash,
        name="Planner Other Cash",
        desc="«All the cash» as a target of both Tools: the PAC's base, the checks before the calculation, the row, the preview, every plan of small cases, the limits in two currencies",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-idle-cash",
        services_pac_planner_idle_cash,
        name="Planner Idle Cash",
        desc="A PAC's cash that reaches no target buys nothing: the limits it alone could honour, the roads and the deposits, a fee, every plan of small cases against the replay and both models; a Rebalancer all in cash",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-limit-margin",
        services_pac_planner_limit_margin,
        name="Planner Limit Margin",
        desc="A plan exactly on a limit wins at any amount: an ETF on two Brokers, a cash and an idle cash above 10 000 €, two currencies, every plan of small cases of both Tools",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-refused-plan",
        services_pac_planner_refused_plan,
        name="Planner Refused Plan",
        desc="A search that ends on a plan the exact replay refuses runs once more with a finer tolerance: large deposits, both Tools, the wide model, a pause, no time left",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-kept-cent",
        services_pac_planner_kept_cent,
        name="Planner Kept Cent",
        desc="A plan the money pays to the cent is found and proven: purchases, exchanges, fees and sales of both Tools, one cent short, the wide model at the end of the time",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-wide-question",
        services_pac_planner_wide_question,
        name="Planner Wide Question",
        desc="The question to the wide model before a plan is called proven: when it is asked, a better plan, a refusal, an error, the time, the rounds, a process killed",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-sequence",
        services_pac_planner_sequence,
        name="PAC/Rebalancer Step Counter",
        desc="The plan's steps numbered in an order the balances can follow; the invariant replayed on the engine's own plans (G5, a PAC deposit and exchange)",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-seeds",
        services_pac_planner_seeds,
        name="Rebalancer Seeded Runs",
        desc="Three runs with their own seeds, in processes (forked) or in process; a run that fails or overruns is a run with no result; the lowest plan, proven only when two runs closed on it",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-cash-rule",
        services_pac_planner_cash_rule,
        name="Rebalancer Cash Rule",
        desc="One signed balance per cash cell: a cell that receives sends nothing, converted money never travels, the transfers derived from the balances; the PAC unchanged",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-cents-outside",
        services_pac_planner_cents_outside,
        name="Rebalancer Cents Outside the Solver",
        desc="The Rebalancer's money continuous in the model, each posting less its reserve: no rounding variable, SCIP's value equal to the replay's view, the published values unchanged, G5 closing with no anomaly",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-report",
        services_pac_planner_report,
        name="PAC/Rebalancer Wire Projection",
        desc="Asset, action, ledger and exposure rows, exact exposure closure, tie-filtered solver evidence and proof projection",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-service",
        services_pac_planner_service,
        name="PAC/Rebalancer Plan Orchestration",
        desc="plan_pac_allocation and plan_rebalancing end to end: ready states, failure availabilities, solver-status proofs, no domain enumeration, test-only oracle and SCIP import isolation",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-preview",
        services_pac_planner_preview,
        name="PAC/Rebalancer Scenario Preview",
        desc="preview_pac_allocation and preview_rebalancing: the plan's total (R or F), the Rebalancer's items today on F, the λ of the fidelity levels, exact, without SCIP; no table «maximum acceptable cost» (the page draws it)",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-reference",
        services_pac_planner_reference,
        name="PAC Reference Values",
        desc="The plans the PAC published before the planner became general, frozen in a file (written once by diagnostics/pac_reference_recorder.py), and the rules R1-R7 that hold later plans to them: no worse objective vector, no more conversions, no new pair, differences only in a file of accepted ones; every corpus case replanned in the Tool's engine window",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-slip",
        services_pac_planner_slip,
        name="PAC on the Common Engine",
        desc="SLIP of project 67: REB's probes of SLIP-0 §3 planned with three seeded searches — stranded cash outside the reference R, a route cap, a chain of three Brokers, a priority that is only a tie-break, the common result form and the score recounted from the rows",
        isolation="pure",
    )
    add_test(
        cat,
        "pac-planner-pac-cash",
        services_pac_planner_pac_cash,
        name="PAC Cash as a Target",
        desc="PN-CASSA of release 1.5: a Broker's cash with a weight in the PAC — the weights of Assets and cash make 100 %, the two refused cases (cash with no road, a cash no money reaches), the base R with the money of a weighted cash, its result row, the exposures on the invested value, the preview",
        isolation="pure",
    )
    add_test(cat, "asset-source", services_asset_source, name="Asset Source", desc="Provider assignment, synthetic yield")
    add_test(cat, "asset-source-refresh", services_asset_source_refresh, name="Asset Source Refresh", desc="Bulk refresh orchestration smoke test")
    add_test(
        cat,
        "range-ceiling",
        services_range_ceiling,
        name="Date Range Ceiling",
        desc="X-R55 (N75): date_range_limits (100-year span, ceiling today+1 by the server calendar, floor); price queries end at the ceiling (series, signal input, events), an item past it empty in its place; the builder walks from the first price; FX conversions clamped to [floor, ceiling], warm-up included, a conversion past it empty with its signals on an empty series; the sync walk bounded to the span, never asking the provider less; 0001-01-01 … 9999-12-31 guards under a wall clock and in-loop fuses. Z-25 (N77): 1 000 items per price/FX request, refused before any read; 1 M item-days (R13-SEC9-2), counted as the span the price fill emits (warm-up and comparison series included) and as the daily + signal items a conversion builds, all counted before any is built; X-R65 (N83): latest_stored_date (the ceiling, read at the call; no floor since N83's revision), DateOutOfRangeError and the 422 date_out_of_range detail; POST /assets/prices and POST /fx/currencies/rate refuse a date after it before any statement or write. Z-30: a full-history price item loads from the earlier of 1900-01-01 and the start of its finite warm-up; a row stored before 1900 only seeds that fill, and the count follows",
        # PURE: no lane DB, no server, no network. The price queries run on a private SQLite file under tmp_path built
        # with create_all (or on a stand-in session that reads nothing); the FX handler is called directly with
        # convert_bulk replaced by an in-process converter; the sync step runs with an in-process provider double and
        # stand-ins for the two core caches, all by monkeypatch.
        # X-R65's handlers run the same way: the price route on a stand-in session that reads nothing, the rate route with upsert_rates_bulk replaced by an in-process writer.
        isolation="pure",
    )
    add_test(
        cat,
        "price-query-sampling",
        services_price_query_sampling,
        name="Price Query Sampling",
        desc="Z-29a (N90, revised 19/10), Z-29a-f (an item without prices only gives its step: no row read past its plan, nothing counted) and Z-29s (with signals: read, computed and counted day by day, then prices and bounds as without signals and each signal series reduced by its output's aggregation_profile): FAPriceQueryItem.key and sample_like (1 … 64 of A-Z a-z 0-9 _ . : -), max_points (1 … 10 000), resolution (daily, weekly, monthly), at most one of the three, none with annotations or events; FAPriceQueryResult.resolution always, sample_bounds (FAPriceSampleBounds: first, last) on weekly and monthly answers only; price_sampling's buckets (ISO week, calendar month), counts, step, sampled dates (the last day of each bucket, the first day only when it closes its own) and SampleReferenceError; per item on its own fill after the X-R55 ceiling, daily as without the fields, else each point and bound the daily answer's, converted per point; sample_like: the card's step from the later first day, a card with nothing to fill lending its max_points or resolution; wrong references (unknown or duplicate key, chained, range mismatch) refused before any statement, the route's 422 sample_reference; the day budget counts points + 2 bounds, before the bucket rows are read; no daily fill built, at most buckets + 2 rows read; one read per asset, one bucket statement per range and step; request order kept; the case table shared with the chart (compactDensityCases.json)",
        # PURE: no lane DB, no server, no network. The price queries run on a private SQLite file under tmp_path built
        # with create_all, its assets on ids of their own; the X-R55 ceiling and the day budget replaced by monkeypatch in
        # price_query; the FX rates of the conversion case are rows of that file; the route is called as a function on a
        # session of that file; statements and ORM loads are counted by listeners the tests register and remove; the
        # case table is a file of the repository, read only.
        isolation="pure",
    )
    add_test(
        cat,
        "price-query-observations",
        services_price_query_observations,
        name="Price Query Observations",
        desc="X-Q1/Q2/S1: get_prices_bulk reads a series by observation and converts once for each stretch of unchanged price row and rate row; the public points and conversion errors equal the 14bb7d59e pipeline's (18 cases, 7 with signals); convert_bulk handed the stretches, not the days; ObservedPrices (first_point_date, observation_dates, point_on) for the risk",
        # PURE: a private SQLite file under tmp_path built with create_all; the market holiday table replaced by monkeypatch; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "price-asset-series",
        services_price_asset_series,
        name="Price Asset Series",
        desc="EX-P7b: read_price_rows reads the rows and seeds of any number of assets in two statements; compute_asset_series, on pickled task and answer, gives the series and signals of the road of before (ten shapes of price rows), in a worker thread, loading no cache, source plugin or database engine; items of both roads answer in order in one request",
        # PURE: a private SQLite file under tmp_path built with create_all; the market holiday table replaced by monkeypatch; one subprocess that imports modules only; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "price-point-fx-rate-parity",
        services_price_point_fx_rate_parity,
        name="Price Point FX Rate Parity",
        desc="MF-A13 (financial math's view): get_prices_bulk's converted point is original_* x the day's unit rate; direct pair (EUR->USD) bit-identical to the pre-MF-A13 pass, inverse pair (USD, GBP->EUR) the last of 28 digits at most and a value quantized to 1e-12, 1e-6, cents changes only across a rounding tie; original_* x AskedDayRates built from unit_rate_steps (the engine's rate map) is the point's close, open, high, low to the digit, both orientations; fx_rate = unit_rate_steps(...).at(day), None on native, zero-close and rate-less points",
        # PURE: the corpus of test_price_query_observations.py on a private SQLite file under tmp_path built with create_all; the market holiday table replaced by monkeypatch; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "fx-stretch-conversion",
        services_fx_stretch_conversion,
        name="FX Stretch Conversion",
        desc="X-Q3: convert_by_stretch answers item for item what convert_bulk answers (direct, inverse, identity, no rate, gap, amount exponent) and hands convert one conversion per (amount, pair, rate row); convert_currency_bulk answers what it answered with every day converted, signals and samples included",
        # PURE: a private SQLite file under tmp_path built with create_all; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "ai-export-performance-steps",
        services_ai_export_performance_steps,
        name="AI Export Performance Steps",
        desc="MF-P4b: build_performance_bucket_rows and _average_nav read the portfolio history as steps (date, through) and answer what they answered with one point a day: every bucket field (extremes and the day each is reached, previous close day, flow, P&L, returns) on five bucket plans and seven histories (covering, late start, early end, one step, one day, empty), a NAV tie between steps apart, and the average NAV weighted by the step's length with the count in days",
        # PURE: the history is built in the test; no database, no server, no network.
        isolation="pure",
    )
    add_test(cat, "provider-registry", services_provider_registry, name="Provider Registry", desc="Registration, lookup, priority, fallback")
    add_test(cat, "quantlib-runtime", services_quantlib_runtime, name="QuantLib Runtime", desc="Pinned version, required APIs and seeded path reproducibility")
    add_test(cat, "risk-simulation", services_risk_simulation, name="Risk Simulation", desc="Serializable contracts, sampling, moments, chunking and cache")
    add_test(
        cat,
        "risk-asset-set",
        services_risk_asset_set,
        name="Risk Asset Set",
        desc="Five per-asset analytics for a weightless selection: one preparation per request whatever the number of codes, a set-level aggregate that the payload cannot express rather than one it declines to fill, and a required items list so an empty result and an absent key cannot read the same",
    )
    add_test(cat, "risk-optimization", services_risk_optimization, name="Risk Optimization", desc="Riskfolio objectives, estimators, constraints, frontier and cache")
    add_test(cat, "risk-workers", services_risk_workers, name="Risk Workers", desc="Spawn lifecycle, queue bounds, timeout, recycle and cancellation")
    add_test(cat, "risk-oracle", services_risk_oracle, name="Risk Metrics Oracle", desc="riskfolio/NumPy/SciPy reference pins, name traps, undefined windows and matrix consistency", isolation="pure")
    add_test(cat, "risk-rolling-windows", services_risk_rolling_windows, name="Risk Rolling Windows", desc="Windows counted in calendar days against the scalar metrics on each slice: positions, ratios, comparisons, flat stretches, young series and the same period prepared alone", isolation="pure")
    add_test(
        cat,
        "risk-trajectory",
        services_risk_trajectory,
        name="Risk Trajectory",
        desc="Instants, windows and absences of the tracks, the four layers against today's analytics, the portfolio's own series on real books, one price reading per window and the day budget; the returns by calendar year over the whole life, beside benchmarks; on a private database",
    )
    add_test(
        cat,
        "risk-sliced-portfolio",
        services_risk_sliced_portfolio,
        name="Risk Of A Slice Of The Portfolio",
        desc="TJ-P2a: on a portfolio scope with asset_ids the historical KPI, VaR, drawdown and comparison read the slice's own TWRR series, assets sold since included, and name as not held only what was never held in the range; weights, correlation, optimisation and current_composition stay on today's holdings; a day without a value stops only the readers of the series; another user's asset is only ever «not held»",
        # PURE: the real services on a private SQLite file per test under tmp_path, the optimiser's worker ended by its test; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "risk-quote-days",
        services_risk_quote_days,
        name="Risk Quote Days",
        desc="The quote days of the assets sold since, read together: the days the series preparation gives each one alone (closed-day repeats, rates that start late, unusable rates, mixed currencies), the facts of a window read from the same rows, and a history that costs the same statements however many assets were sold",
        # PURE: a private SQLite file per test under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "risk-zero-price",
        services_risk_zero_price,
        name="Risk Of An Asset With A Price Of Zero",
        desc="A held asset with a price of zero: every analytic answers and says it left the asset out, the portfolio is still measured on its quote days, a track or a comparison with a benchmark loses only the windows that hold the zero, and the risk signals are unavailable beside the prices",
        # PURE: a private SQLite file per test under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(cat, "risk-all", services_risk_all, name="Risk Analysis", desc="Complete canonical-series, analytic, QuantLib, Riskfolio and worker suite, plus data-quality thresholds, translatable warnings, per-window eligibility/replay coverage and exclusion reasons")
    add_test(cat, "series-preparation", services_series_preparation, name="Canonical Series", desc="Converted valuations, joint calendar, returns, annualization and FX fingerprint")
    add_test(cat, "union-calendar", services_union_calendar, name="Union Calendar", desc="Series on the days somebody quotes, each asset from its first price, reference days and exact parity with the joint calendar on full histories", isolation="pure")
    add_test(cat, "signal-registry", services_signal_registry, name="Signal Registry", desc="SignalPlugin contract, strict discovery and duplicate rejection")
    add_test(cat, "signal-runtime", services_signal_runtime, name="Signal Runtime", desc="Composite-stack fail-fast and startup integration")
    add_test(cat, "signal-contracts", services_signal_contracts, name="Signal Contracts", desc="Auto-discovered test-only line, band/composite, warm-up, failure and event fixtures")
    add_test(cat, "signal-service", services_signal_service, name="Signal Service", desc="Planning, dedup, availability, one-thread batch, output validation and slicing")
    add_test(cat, "signal-annotations", services_signal_annotations, name="Signal Annotations", desc="Line crossover, threshold crossing, observed-only, dedup and sampling")
    add_test(
        cat,
        "signal-aggregation",
        services_signal_aggregation,
        name="Signal Aggregation",
        desc="Z-29r: the per-bucket rule of the signals' aggregation_profile in one home, services/signals/aggregation.py: Selector, the read-only profile and envelope selector maps, select_point / scalar_representative / band_envelope picking as the chart (timeSeriesAggregation.ts; ties to the earliest, any input order, any element type through keyword-only accessors, the element itself) and as the shared aggregation_profiles.v1.json; AI Export's temporal aggregators going through it (aggregation.select_point and the two maps, read at the call), their outputs unchanged; Z-29s: sample_signal_series reduces one series as the compact chart does (a run at a time between null points, a gap marker, the later run where two meet in a bucket, bars whole, bands by envelope, the element itself re-dated), on the shared signal_sampling_cases.v1.json",
        # PURE: no lane DB, no server, no network. Pure functions over points built in memory; AI Export's aggregators
        # called directly on hand-built plans; the module attributes the tests replace (select_point, the two maps) put
        # back by monkeypatch; the shared fixture read from the repository.
        isolation="pure",
    )
    add_test(cat, "signal-plugins-core", services_signal_plugins_core, name="Core Signal Plugins", desc="EMA, RSI, MACD and Bollinger TA-Lib delegation and numerical regression")
    add_test(cat, "signal-plugins-close-only", services_signal_plugins_close_only, name="Close-only Signal Plugins", desc="SMA, ROC, StochRSI, KAMA and PPO delegation, warm-up and Asset/FX parity")
    add_test(cat, "signal-plugins-ohlc", services_signal_plugins_ohlc, name="OHLC Signal Plugins", desc="ATR, ADX, NATR, Aroon, Donchian and CCI strict input and numerical regression")
    add_test(cat, "signal-plugins-volume", services_signal_plugins_volume, name="Volume Signal Plugins", desc="OBV rebasing and MFI zero/missing volume, levels and TA-Lib delegation")
    add_test(cat, "signal-plugin-matrix", services_signal_plugin_matrix, name="Full Signal Plugin Matrix", desc="Uniform 24-plugin domains, fields, gaps, boundaries and isolation gate")
    add_test(cat, "asset-signals", services_asset_signals, name="Asset Signals", desc="Extended bulk load, FX-before-compute, signal-only response and isolation")
    # Write-scoped (the category default): unique-name assets deleted with their prices; FX rows only on AMD/BDT, AMD/SZL,
    # AMD/LSL, BBD/BZD (MVR/SCR never seeded), pairs no other test uses, dated 1980-1987, wiped before and after.
    add_test(cat, "period-changes", services_period_changes, name="Period Changes", desc="MF-P2: 1D … 5Y asset and FX changes from stored data, equal to the Assets/FX pages' numbers; order, weekend 1D = 0, gaps")
    add_test(cat, "provider-contracts", services_provider_contracts, name="Provider Contracts", desc="ABC compliance for ALL registered providers")
    add_test(
        cat,
        "provider-policy",
        services_provider_policy,
        name="Provider Policy",
        desc="F21, where the asset providers stand in the search: LIBREFOLIO_ASSET_PROVIDERS_PREMIUM/ORDER read stripped, lowercased, in order, once each; effective tier and priority (declared, else the variables'; unknown codes dropped and warned once per process); search order premium first, then priority, ties and repeated codes as given (D-X3); search_rank; tier/search_priority checked at class definition; the non-streaming search answers provider by provider in that order",
        # PURE: no lane DB, no server, no network. Both variables are set with monkeypatch in this process; the registry
        # provider_policy sees and core.configured_provider are replaced by stand-ins; each search runs a query of its own.
        isolation="pure",
    )
    add_test(
        cat,
        "providers-enabled",
        services_providers_enabled,
        name="Providers Enabled",
        desc="X1: LIBREFOLIO_ASSET_PROVIDERS_ENABLED / LIBREFOLIO_FX_PROVIDERS_ENABLED read at every call; registry hook (_switched_off, case-insensitive, MANUAL always on, unknown codes warned once); a switched-off provider out of the lists, assignments, routes, search and plugin settings; its existing assignment, refresh and FX route answer as an unknown code; groups served only with a reader on",
        # PURE: no lane DB, no server, no network. Both variables through monkeypatch in this process; a private SQLite file
        # under tmp_path behind every get_async_engine touched; extra plugins put in the registries' storage with
        # monkeypatch.setitem, or in throwaway subclasses of the real registries; the mocks answer every provider call.
        isolation="pure",
    )
    add_test(
        cat,
        "call-counter",
        services_call_counter,
        name="Plugin Call Counter",
        desc="U1: plugin_call_counters, one row per (family, plugin_code), five UTC calendar windows (minute, hour, day, ISO week, month); count_and_check counts +1 in one atomic upsert, resets the windows that changed, never lowers a start, refuses without counting when a limit is full (CallLimitReached names the full window ending last, resets_at, retry_after; limit 0 refused before the statement), returns None with one warning when the database fails; read_counts reads stale windows as 0 and never writes; two processes on one file lose no update and admit exactly the limit; U2: the counter's own busy_timeout (COUNTER_BUSY_TIMEOUT_MS 2000, the connection's value restored), the failure warning at most once a minute per pair",
        # PURE: no lane DB, no server, no network. Every database is a private SQLite file under tmp_path built by
        # create_all, behind call_counter.get_async_engine (patched); the session's engines are tripwires. The two child
        # processes run a script under tmp_path on that private file only, with the lane's TMPDIR.
        isolation="pure",
    )
    add_test(
        cat,
        "call-limits-assets",
        services_call_limits_assets,
        name="Asset Call Limits",
        desc="U2: AssetSourceProvider.calls_external_service (True; scheduled_investment and mockprov False); SettingsGroup.shares_credits (two refused); core.call_owner (the credit-sharing group, else the plugin; call_limit_<window> fields, 0 kept); call_provider counts +1 before the call (failed, timed out or refused too), never a bare double, NOT_CONFIGURED, a pause or a local plugin; a full window never calls the provider, pauses it with the counter's wait and raises AssetCallLimitError (RATE_LIMITED, details reason/window/limit); a failing counter lets the call go; one group row for the plugins of a credit-sharing group",
        # PURE: no lane DB, no server, no network. The counter (and the plugin settings' reads) on a private SQLite file
        # under tmp_path built by create_all; call_counter._utc frozen; a private Cooldowns on a fake clock; test plugins
        # put in the asset registry's storage with monkeypatch.setitem and test groups released at teardown.
        isolation="pure",
    )
    add_test(
        cat,
        "call-limits-fx",
        services_call_limits_fx,
        name="FX Call Limits",
        desc="U3: FXRateProvider.calls_external_service (True; MANUAL, MOCKFX, MOCKFX_FAIL False); call_counter.call_owner(provider, family), core.call_owner equal to it; call_fx_provider counts +1 before the call (failed or refused too), never a bare double, NOT_CONFIGURED, a source pause, a limit pause or a local plugin; a full window never calls the provider, pauses it exactly until the window ends on its own key (never the 429 streak) and raises FXCallLimitError (RATE_LIMITED, details reason/window/limit); a changed fingerprint lifts the limit pause, never a source pause; a count without a verdict frees both trials; a failing counter lets the call go; one group row for the FX plugins of a credit-sharing group; the catalog counts its list and answers a full limit like a refusal",
        # PURE: no lane DB, no server, no network. The counter (and the plugin settings' reads) on a private SQLite file
        # under tmp_path built by create_all; call_counter._utc on a test clock; a private Cooldowns on a fake clock; test
        # FX plugins put in the FX registry's storage with monkeypatch.setitem, test groups released at teardown, and the
        # catalog cache entries and last known lists of the test's own codes deleted at its end.
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-call-limits",
        services_enricher_call_limits,
        name="Enricher Call Limits",
        desc="K1: read_bindings counts +1 per binding sent to a real read of a plugin with calls_external_service (never a cached, not-configured or unknown one, never a plugin with the flag False or absent), in request order, before read; a full window (or limit 0) keeps that binding and the following ones from read: RATE_LIMITED with the counter's retry_after and a message naming the call limit, window and limit, never cached; one group row for an enricher and an asset plugin of a credit-sharing group; a failing counter lets the bindings be read",
        # PURE: no lane DB, no server, no network. The counter and the plugin settings' reads on a private SQLite file
        # under tmp_path built by create_all; call_counter._utc on a test clock; test enrichers (and one asset plugin)
        # put in the registries' storage with monkeypatch.setitem, test groups released at teardown, a private Cooldowns,
        # the enricher_read cache cleared around each test.
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-shared-calls",
        services_enricher_shared_calls,
        name="Enricher Shared Calls",
        desc="Lane 82 CG-C: count_shared_call counts a recognize (cascade), a search (search_enrichers), the {code}/search and {code}/test routes on the credit-sharing group's row, one each and before the plugin runs (a search across two enrichers counts two); a full ceiling or a limit of 0 refuses before the plugin runs (cascade error, search rate_limited with the wait rounded up, routes 429 RATE_LIMITED with Retry-After); an enricher without a group, with a group that shares nothing, or with calls_external_service False counts nothing; a failing counter lets the call go; an identifier-only enricher asked with a non-identifier text counts nothing; the price provider's calls on the group are seen by the enricher's refusal",
        # PURE: private SQLite under tmp_path behind the counter and the settings reads, a test clock, lab enrichers in the
        # registry's storage, a test group released at teardown; no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "call-limit-settings",
        services_call_limit_settings,
        name="Call Limit Settings",
        desc="U4: the five core call_limit_<window> fields (optional system integers, min 0) handed out at registration to a plugin that calls out and reads no credit-sharing group, and to a credit-sharing group; their variables claimed, a valid one the boundary's limit, an invalid one NOT_CONFIGURED; the limits in the fingerprint; readiness.plugin_may_be_unconfigured (group, required field or a set variable) and READY without the database; the catalogue's call_usage on the owning entry only (five windows, one now, counts read once, a database error → none and one warning, managed hides a locked limit); the test-only counting provider mockcount",
        # PURE: no lane DB, no server, no network. A private SQLite file under tmp_path built by create_all behind the
        # runtime, readiness and call_counter engines; call_counter._utc frozen; a private Cooldowns; throwaway registries
        # of the base for the registration rules; the real asset and FX registries read after discovery, test plugins put
        # in their storage with monkeypatch.setitem; u4 groups and claims released at teardown.
        isolation="pure",
    )
    add_test(
        cat,
        "coingecko-prices",
        services_coingecko_prices,
        name="CoinGecko Prices",
        desc="P2: /simple/price with precision=full, the value read as a decimal from the text, the UTC day of last_updated_at, unknown id NOT_FOUND, missing currency NO_DATA; in bulk one request for every item, each under its key, a 429 refuses the whole call; the history from market_chart/range (interval daily): the 00:00 UTC point of D is the close of D-1, a point not at midnight and a day outside the range dropped; the Demo plan's year moves an earlier start; the refresh interval from its setting",
        # PURE: the real coingecko-sdk on an httpx.MockTransport (the P0 recordings), a test's «today»; no database, no
        # server.
        isolation="pure",
    )
    add_test(
        cat,
        "provider-attribution",
        services_provider_attribution,
        name="Provider Attribution",
        desc="P4: FAProviderAttribution is a short text and an https link, anything else refused; the base provider has none, CoinGecko's is Powered by CoinGecko linked to its site; every registered provider has none or a valid one; FAProviderInfo carries it, none by default",
        # PURE: the schemas and the registered plugins' constants; no database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "coingecko-search",
        services_coingecko_search,
        name="CoinGecko Search",
        desc="P3: the id travels as COINGECKO_ID, reaching the plugin as OTHER (the reverse map unchanged); search asks /search, coins only by market cap rank (no rank last, in order), rows OTHER, Name (SYMBOL), CRYPTO, the preferred currency as currency and vs_currency, a blank query asks nothing; metadata from /coins/{id} with the P0 flags: name, CRYPTO, logo, the symbol as ticker (left out when too long), coingecko:<id> among the other identifiers; the page; search on, NOT_CONFIGURED without a key; the real path: COINGECKO_ID saved and kept, OTHER received, prices stored, a service search counted on the group",
        # PURE: the real coingecko-sdk on an httpx.MockTransport (the P0 recordings); private SQLite files behind the
        # settings, the counter and the session; no shared database, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "search-result-icon",
        services_search_result_icon,
        name="Search Result Icon",
        desc="S3: a search result's optional icon_url, from the plugin's dict, in the plain and the streamed search: http(s) and local paths kept, any other scheme, a blank or a non-string dropped quietly, every result kept",
        # PURE: the providers are in-process doubles handed out by AssetProviderRegistry (as quote-base-suggestion's),
        # pauses on a private fake clock; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "refresh-history-starts",
        services_refresh_history_starts,
        name="Refresh History Starts",
        desc="P2b: a source that gives no price before a day says so (FAHistoricalData.history_starts); the refresh copies it into FARefreshResult only when the range asked started earlier (a min start counts), with the status the prices decide; a range inside the window, or a provider that says none, gives none; CoinGecko says it on the Demo plan (today - 364), never on Pro",
        # PURE: a private SQLite file behind the session, mockprov wrapped to say a first day, CoinGecko on an
        # httpx.MockTransport; no shared database, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "coingecko-provider",
        services_coingecko_provider,
        name="CoinGecko Provider",
        desc="P1: the shared group coingecko (API key secret and required with its missing phrase, plan demo/pro, credits shared, its variables claimed, the five call limits); the provider (calls out, reads the group, refresh interval and preferred currency, no limit of its own); the 45 vs currencies against the recorded list; vs_currency required; the SDK client (no retry, timeout, the plan's root); a 429 leaves at once with Retry-After; the recorded errors 10012/10005/10011 and the others translated; the key in no text; no key, no request",
        # PURE: the real coingecko-sdk on an httpx.MockTransport, so no socket opens; recorded bodies of the P0 trial; no
        # database, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "field-missing-phrase",
        services_field_missing_phrase,
        name="Field Missing Phrase",
        desc="N3a2: PluginSettingField.missing_key (the field named in a sentence, with its article, for the «to configure» window): optional, None by default, a declaration with it validates; the catalogue's field read carries it, None when undeclared",
        # PURE: no database, no server, no network; the declaration and the read model only.
        isolation="pure",
    )
    add_test(cat, "synthetic-yield", services_synthetic_yield, name="Synthetic Yield", desc="SCHEDULED_YIELD asset valuation; the accrual golden: every number of the accrual walk pinned (regen: LIBREFOLIO_TEST_REGEN_SI_ACCRUAL_GOLDEN=1)")
    add_test(cat, "synthetic-yield-integration", services_synthetic_yield_integration, name="Synthetic Yield Integration", desc="E2E scenarios (P2P, bond, mixed)")
    add_test(cat, "scheduled-investment-cost-bounds", services_scheduled_investment_cost_bounds, name="Scheduled Investment Cost Bounds", desc="R13-SEC7-2 (N73): late interest in closed form per date, bounded day counts, cache cap, horizon")
    # Pure: no lane DB, no server, no network; each test deletes its own process-local _CACHE entry before and after.
    add_test(cat, "scheduled-investment-min-start", services_scheduled_investment_min_start, name="Scheduled Investment Min Start", desc='MF-SI1: history from "min" = from the earliest value or manual event, as the explicit-start call', isolation="pure")
    # Pure: the plugin's date_type is swapped in-process for one with-block; each test deletes its own _CACHE entry.
    add_test(cat, "scheduled-investment-late-alignment", services_scheduled_investment_late_alignment, name="Scheduled Investment Late Alignment", desc="COMPOUND late interest: current value = history close = settlement = closed form, by str", isolation="pure")
    add_test(cat, "transaction", services_transaction, name="Transaction Service", desc="CRUD, balance validation, link resolution")
    add_test(
        cat,
        "transaction-cost-basis-rule",
        services_transaction_cost_basis_rule,
        name="Transaction Cost Basis Rule",
        desc="Which rows need a cost basis, read from TX_TYPE_METADATA; creates refused without one; updates held to it only when they change type, quantity or cost; notes/tags edits of rows stored without a cost commit",
    )
    add_test(
        cat,
        "balance-validator-cash-rule",
        services_balance_validator_cash_rule,
        name="Balance Validator Cash Rule",
        desc="W6-12: a broker without the overdraft flag refuses a negative opening cash on from_date even with no transaction from then on (the overdraft flag, a zero opening and a later healing deposit leave it alone); the error's code, day, currency, balance, params and batch index; same-day end-of-day and several currencies; cash vs asset (lowest day, tie to cash, flag combinations); ledgerUnreadable, unknown broker, both flags; a differential of a few hundred seeded random ledgers against a frozen copy of the old walk, but for that one rule",
        # PURE: one private in-memory SQLite per test (create_all), disposed at teardown; no lane DB, server or network.
        isolation="pure",
    )
    add_test(
        cat,
        "broker-update-bulk-refusal",
        services_broker_update_bulk_refusal,
        name="Broker update_bulk Refusal",
        desc="Checkpoint 6: a refused overdraft/shorting turn-off in BrokerService.update_bulk leaves the broker exactly as it was (every field of the item, flag included), in the session before any commit and after the caller commits a partial success; valid turn-off, rename-only, unknown id, access denied, duplicate name keep their results; PV-I3: a create's and an update's result carries the saved icon and the portal's, a refused one neither",
        # PURE: one private in-memory SQLite per test (create_all), disposed at teardown; no lane DB, server or network.
        isolation="pure",
    )
    add_test(
        cat,
        "linked-adjustment-pair",
        services_linked_adjustment_pair,
        name="Linked Adjustment Pair",
        desc="Two ADJUSTMENTs under one link_uuid are refused on the first create (pairAdjustmentNotAllowed, commit and validate); a TRANSFER pair, the Bulk promote, unlinked ADJUSTMENTs and a stored pair are not touched; the message exists in EN/IT/FR/ES",
    )
    add_test(
        cat,
        "linked-cash-pair",
        services_linked_cash_pair,
        name="Linked Cash Pair",
        desc="W6-7: a CASH_TRANSFER pair in two currencies or with amounts that are not opposite, and an FX_CONVERSION in one currency, are refused on the first create (pairCurrencyMismatch, pairAmountMismatch, pairCurrencySame; commit and validate); coherent and stored pairs are not touched; the rule follows TX_TYPE_METADATA; the messages exist in EN/IT/FR/ES",
    )
    add_test(
        cat,
        "transaction-clear-notes",
        services_transaction_clear_notes,
        name="Transaction Clear Notes",
        desc="FM-14: an update sending description or tags empty (null, [], an empty text, spaces only) clears them, stored as NULL; a field left out stays; one row of a linked pair emptied alone is refused (pairDescriptionMismatch, pairTagsMismatch), both rows together go",
    )
    add_test(
        cat,
        "transaction-charges",
        services_transaction_charges,
        name="Transaction Charges",
        desc="Project 66 R2: a FEE or TAX linked to its parent (BUY, SELL, DIVIDEND, INTEREST, DEPOSIT, WITHDRAWAL): the type lists of the table, each refusal in order (chargeNotACharge, chargeRowIsPaired, chargeParentNotFound, chargeParentTypeNotAllowed, chargeBrokerMismatch, chargeAssetMissing, chargeAssetMismatch), date and currency free, chargesBlockParentType, the reader through idx_transactions_parent; the messages exist in EN/IT/FR/ES",
    )
    add_test(
        cat,
        "transaction-charge-links",
        services_transaction_charge_links,
        name="Transaction Charge Links",
        desc="Project 66 R3: the batch links a charge to the parent it names (parent_ref of a create, parent_transaction_id of a saved row) on the final state, on commit and validate: chargeRefDuplicate, chargeParentRefNotFound, chargeParentTwice, chargeParentIdInvalid, a parent missing, not visible or deleted by the batch is not found, the rules of R2 with parentRef; the messages exist in EN/IT/FR/ES",
    )
    add_test(
        cat,
        "transaction-charge-edits",
        services_transaction_charge_edits,
        name="Transaction Charge Edits",
        desc="Project 66 R4/R5: a parent deleted while it keeps charges is refused (chargesDeleteIncomplete), with its charges deleted or unlinked in the batch it goes; updates link (parent_transaction_id, parent_ref), unlink (0) and relink; a saved row that keeps charges must stay a parent, not a leg of a pair (chargesBlockParentType); a broker with linked rows is deleted; the message exists in EN/IT/FR/ES",
    )
    add_test(
        cat,
        "generic-csv-cost-todo",
        services_generic_csv_cost_todo,
        name="Generic CSV Cost Todo",
        desc="W6-5: the generic CSV asks for the inherited cost only where it is missing: an incoming ADJUSTMENT with a cost of 0 is not asked again, one without a cost is, an outgoing one and other types never are",
    )
    add_test(
        cat,
        "generic-csv-columns",
        services_generic_csv_columns,
        name="Generic CSV Columns",
        desc="PV-X0: the generic CSV reads FX_CONVERSION pairs by a link column (uuid5, orphans removed with a notice, positions kept), refuses TRANSFER and CASH_TRANSFER rows with a notice, reads tags, cost_basis / cost_basis_currency / cost_basis_mode and the direct asset_isin / asset_symbol / asset_name columns; the six generic_* notices exist in EN/IT/FR/ES and match the plugin's message",
        # PURE: CSV files under tmp_path parsed in process, the catalogues read from the source files; no lane DB, server or network.
        isolation="pure",
    )
    add_test(
        cat,
        "transfer-pair-order",
        services_transfer_pair_order,
        name="Transfer Pair Order",
        desc="W5-3: a linked TRANSFER / CASH_TRANSFER arriving before it departs is saved as sent (create and date edit) and the batch carries a non-blocking pairArrivalBeforeDeparture warning; none for equal or normal dates, FX_CONVERSION, ADJUSTMENT, unlinked rows or an untouched stored pair; the message exists in EN/IT/FR/ES",
    )
    add_test(
        cat,
        "transaction-decimal-places",
        services_transaction_decimal_places,
        name="Transaction Decimal Places",
        desc="C-97a: quantities keep 10 decimals; over a limit (quantity 10, cash and cost basis 6, 15 significant digits) refused at /validate and /commit on its row, never rounded; balances summed exactly; held set; BRIM parse does not refuse (D2)",
    )
    add_test(
        cat,
        "memory-limits",
        services_memory_limits,
        name="Memory Limits",
        desc="platform/memory_limits.py on made-up /proc and cgroup folders: MemAvailable, cgroup v2 and v1, the tightest of every ancestor, the files the kernel can drop taken off, never below zero, unknown when a file cannot be read; the memory a set of processes holds, by share",
        isolation="pure",
    )
    add_test(
        cat,
        "memory-cleanup",
        services_memory_cleanup,
        name="Memory Cleanup",
        desc="platform/memory_cleanup.py: the last startup step, never skipped, sets the thresholds and what the start leaves apart; nothing abandoned is kept; called twice it changes nothing more; a ring abandoned later is still cleaned, young or old",
        # PURE: the collector of the pytest process, put back as it was after each test.
        isolation="pure",
    )
    add_test(
        cat,
        "owned-workers",
        services_owned_workers,
        name="Owned Workers",
        desc="SpawnWorkerPool(owns_workers=True): the worker stays between jobs, in a process group of its own; a job cancelled, twice too or while the worker starts with an 8 MB request, returns within a second and leaves no process; timeout, crash and the handler's error; the shutdown ends the job at work, and one in line or about to start its worker starts none, for the plain pools too; a group that cannot be ended keeps its place; a server killed takes the worker with it, idle or at work",
        # PURE: every process is started by the test, one worker at a time; no lane port, no DB.
        isolation="pure",
    )
    add_test(
        cat,
        "calculation-pool",
        services_calculation_pool,
        name="Calculation Pool",
        desc="platform/calculation_pool.py and calculation_chief.py with small tasks: who works by CPUs, caller and memory; the answers' order, more than 255 tasks; a helper or the chief killed, an error with its class; a cancelled call, the shutdown, the idle time; two calls at once share one chief in line; the ceiling half way; nothing but numbers in the log. A uvicorn server stopped or killed with a calculation at work leaves no process",
        # PURE: every process is started by the test (four at most); its own servers on a Unix socket in a short folder
        # under /tmp, their data and logs in tmp_path; no lane port, no DB. Whatever is left is killed by its identity.
        isolation="pure",
    )
    add_test(cat, "broker", services_broker, name="Broker Service", desc="CRUD, initial deposits, summaries")
    add_test(cat, "user-profile", services_user_profile, name="User Profile", desc="Username/email update, validation")
    add_test(
        cat,
        "account-tokens",
        services_account_tokens,
        name="Account Tokens",
        desc="issue/inspect/consume/revoke: hash only, one purpose, expiry at expires_at, single use under concurrency, the caller commits, no plaintext in logs; the pages of token_path are the API client's LINK_PAGES (A7b)",
        # PURE: every database is a private file under tmp_path built with create_all; no session on the lane DB, no
        # server. The concurrency test races two connections on that private file only.
        isolation="pure",
    )
    add_test(
        cat,
        "login-throttle",
        services_login_throttle,
        name="Login Throttle",
        desc="F15 (A8a): 10 failed sign-ins per identifier (A–Z folded) from one address and 50 per address (IPv6 by /64) in 15 minutes, no address one count of its own; a refusal is not counted, an attempt counts before its password is checked and only a wrong one keeps it, a success forgets its own pair only, the longer wait wins; LIBREFOLIO_LOGIN_LIMIT=off records and refuses nothing",
        # PURE: module limiters replaced by fresh ones on an injected clock; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "attempt-store",
        services_attempt_store,
        name="Attempt Store",
        desc="attempt_limits.sqlite3: the time asleep or off counts, a restart in the middle of a wait keeps it, a date set back refuses for one window at most (on refusals alone, in the file too), one count over spawned processes that create the file together, one_decision leaves no room between a look and a count, a link/folder/read-only folder in its place counts in memory with one warning and a new try after 60 s, a damaged file is replaced, no name/email/address in the file, eviction of the lightest keys, the same answers as the limiter in memory; the app's sign-in and email limiters on it",
        # PURE: a data directory of its own in tmp_path per test, its own spawned processes; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "accounts-checks",
        services_accounts_checks,
        name="Accounts Configuration Checks",
        desc="LIBREFOLIO_LOGIN_LIMIT (A8a): unset/on/off, any other value a ValueError; accounts.login_limit ok/warning/error in CONFIG_CHECKS; the startup audit stops on an invalid value before logging anything; CL-1: the audit stops on an unusable LIBREFOLIO_MAX_USERS (0, a word, a negative number, a decimal) naming it; CL-10: and on a LIBREFOLIO_DEFAULT_LANGUAGE that is not en/it/fr/es",
        # PURE: environment through monkeypatch, the audit's logger recorded; three fresh interpreters check the import
        # order, as email-checks does. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "default-language-variable",
        services_default_language_variable,
        name="Default Language Variable",
        desc="CL-10: LIBREFOLIO_DEFAULT_LANGUAGE is the instance default language while the default_language row was never saved by an administrator (missing, or updated_by_user_id NULL); once saved, even as en, the row wins; get_setting_value, get_global_setting / get_all_global_settings, instance_language, account_language and get_or_create_user_settings follow; no other setting moves",
        # PURE: a private SQLite file under tmp_path with the ORM schema and the seeded global settings; the variable through
        # monkeypatch. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "default-currency-timezone-variables",
        services_default_currency_timezone_variables,
        name="Default Currency and Timezone Variables",
        desc="CL-13: LIBREFOLIO_DEFAULT_CURRENCY (default_currency) and LIBREFOLIO_DEFAULT_TIMEZONE (scheduler_timezone) follow the CL-10 rule: the variable is the value while the row is missing or never saved by an administrator; once saved, even as the default, the row wins; per key; readers validate like the setting and name the variable; get_setting_value, the settings page readers, the scheduler and a new account's currency follow",
        # PURE: a private SQLite file under tmp_path with the ORM schema and the seeded global settings; the variables through
        # monkeypatch. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "registration",
        services_registration,
        name="Registration",
        desc="registration_mode in the registry, LIBREFOLIO_REGISTRATION/MAX_USERS/PUBLIC_URL/BILLING_URL accessors, CL-10 LIBREFOLIO_DEFAULT_LANGUAGE (default_language(): unset/blank none, en/it/fr/es any case stripped lower-case, else a ValueError naming it; .env.example), effective mode, usage, invitations, register_user rule, limit under a race, bcrypt off the loop",
        # PURE: every database is a private file under tmp_path built with create_all; no session on the lane DB, no
        # server. The variables are set with monkeypatch in this process, and the once-per-process error log is checked
        # in this process too (the report cache cleared around each test); the race holds two connections to that
        # private file only.
        isolation="pure",
    )
    add_test(
        cat,
        "account-links",
        services_account_links,
        name="Account Links",
        desc="UA3: link_state reads revoked, used, expired, open in that order (a retired link reads revoked, expired at expires_at); list_links lists every link newest first with its account, issuer and user names; revoke_link revokes open invitations, reset and verification links once, answers not_found for what is not open and not_revocable for an open setup link or email change, flushes without committing",
        # PURE: every database is a private file under tmp_path built with create_all; no session on the lane DB, no
        # server; every moment passed as now.
        isolation="pure",
    )
    add_test(
        cat,
        "admin-bootstrap",
        services_admin_bootstrap,
        name="Initial Administrator (F02)",
        desc="LIBREFOLIO_ADMIN_* read and refused by code, the startup bootstrap (created, ignored, pending, rearmed, expired, two workers), the link logged once and emailed, complete_admin_setup, the waiting administrator in user_usage, user setup-link, admin_setup_status for a hosting panel (H-61: none, pending with its expiry, done wins, expired)",
        # PURE: every database is a private file under tmp_path built with create_all; variables set with monkeypatch; the
        # email faked in this process; the race holds two connections to that private file only. No lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "email-case",
        services_email_case,
        name="Email Addresses Regardless of Case (P18)",
        desc="email_fold and same_email fold A–Z only, the unique index on lower(email), lookups in any case, case variants refused on create and register, a case-only change of one's own address keeps sessions and verification, F02, the non-ASCII limit",
        # PURE: every database is a private file under tmp_path built with create_all; variables removed with monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "username-rules",
        services_username_rules,
        name="Username Rules (A-21a)",
        desc="No @ in a new username (user create, LIBREFOLIO_ADMIN_USERNAME), spaces, accents and punctuation still taken, legacy names left as they are; no address equal to another account's username, A–Z case aside (register_user, user set-email, user create)",
        # PURE: every database is a private file under tmp_path built with create_all; the command line runs in this
        # process on that file, get_async_engine a tripwire; variables removed with monkeypatch. No lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "owner-email-change",
        services_owner_email_change,
        name="Instance Owner Email Change (A5-1b)",
        desc="users.is_instance_owner and the protection rule (the click not made: the owner stays protected; a stranger holding the new address is not), the startup sync owner-sync (pending administrator untouched, heal, same address, conflict blocked, live link not resent, new link emailed to the NEW address, no link in the log and the reason when the email did not go, expired and changed-again links, two workers), owner_change_status, build_email_change_confirmation in four languages, the step after admin-bootstrap",
        # PURE: every database is a private file under tmp_path built with create_all; profile and variables set with
        # monkeypatch; the email faked in this process (outbox); no lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "email-change",
        services_email_change,
        name="Profile Email Change (project 71)",
        desc="A change of address asked from Profile waits for a link the account issued for itself (created_by_user_id): a password change (route), a password reset (link or command line) and a deactivation (administrator, user limit, command line) revoke it, an activation does not, and the host's link of the same account stays valid; email_refusal and move_email extracted from update_profile; email_change.py: a request issues one 24-hour link and changes nothing, confirmation to the new address and notice to the old, a refused send leaves nothing waiting, limits (5 an hour per account, resend after 60 s, 3 an hour per new mailbox, the instance budget) refuse before any write, a taken address refused, resend revokes the old link only after its email, cancel; the click: a dead link says why to anyone, a live one needs the account's session (D10) and without it nothing is written, the address moves verified and the sessions end, of two clicks one wins, a condition failed at the click revokes the link; link_flow, pending_ids, verification_mode; the owner flow untouched; no address or token in the log",
        # PURE: every database is a private file under tmp_path built with create_all; the change-password route is called
        # in this process on that file; profile and variables set with monkeypatch. No lane DB, no server, no email.
        isolation="pure",
    )
    add_test(
        cat,
        "owner-assignment",
        services_owner_assignment,
        name="Owner Assignment after a Restore (A5-2)",
        desc="assign_owner_and_send_reset: nothing in a restored database is trusted, so every call gives the full treatment: the account the owner chose gets the address of LIBREFOLIO_ADMIN_EMAIL, becomes an active administrator and the one instance owner (the flag of the others cleared), its password becomes an unusable bcrypt hash, its links to a sign-in provider are deleted, its sessions end, its password_reset rows are deleted (planted consumed/revoked/expired/live/future-dated ones included) and its other live tokens revoked, one new reset link is emailed; if the email cannot go the outcome is link_only and a warning says why (OD-C6: the link is in no log line, never in the result or its repr); NOT_MANAGED / OWNER_EMAIL_NOT_SET / USER_NOT_FOUND / EMAIL_TAKEN change nothing; a second call kills the first link; two calls at once leave one live link; A5-4: `user reassign-owner <username>` runs the same treatment from the command line (managed only; ✅ and one link emailed, or link_only with the link neither logged nor printed and user owner-link named; refusals for not managed / no variable / unknown user / address taken change nothing; registered in both parsers and the dispatch) and a new address in update_profile also revokes the account's live email_change links; create_owner_and_send_reset: LIBREFOLIO_ADMIN_USERNAME or the same with a number, a password nobody knows (never NO_PASSWORD, so a forgotten password sends a new link), one link, a session_version above every other, nothing left of an earlier account with the same id, its refusals change nothing, two at once give one account",
        # PURE: every database is a private file under tmp_path built with create_all; profile and variables set with
        # monkeypatch; the email faked in this process (outbox); no lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "owner-link",
        services_owner_link,
        name="Instance Owner Link (OD-C6)",
        desc="The confirmation link of the owner's new address and the password link of a restore: in no log line and no repr, whether the email goes or not, the words of an SMTP server that quotes the link masked; account_tokens.sent_at written only after the email went; resend_owner_link: not_managed / no_owner / no_pending_link, then the checks that leave the old link as it was (instance_blocked, email_off, no_public_url, rate_limited), then the old link revoked and a new one of 7 days emailed, smtp_refused / recipient_refused / rate_limited while sending meaning both lost; an error before the commit revokes nothing; an ordinary forgotten-password link, a blocked change and a link for an earlier address do not count; owner_link_status: purpose, sent, expires_at, expired, None exactly when nothing can be sent again; owner_email_confirmed: which used link makes it true, one of «forgot password» emailed to the owner included, one printed or made by an administrator never; every place that writes users.email, and that it ends the live password links",
        # PURE: every database is a private file under tmp_path built with create_all; profile and variables set with
        # monkeypatch; the email faked in this process (outbox); no lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "user-limit",
        services_user_limit,
        name="Over the User Limit (A5-7)",
        desc="The state «over the limit» is read from the accounts, never stored: active > LIBREFOLIO_MAX_USERS strictly (no limit, active = limit, and a limit that cannot be read never trigger it; inactive accounts do not count; live invitations and accounts waiting for their verification take places), the list for the choice (the managed owner protected, else the administrator who chooses; the brokers an account owns alone), the resolution (5 accounts and a limit of 3: the others are deactivated with their sessions ended, nothing deleted, the kept ones unchanged; UNKNOWN_USER / TOO_MANY_KEPT / PROTECTED_MISSING / NO_ADMIN_KEPT / NOT_OVER_LIMIT change nothing; live invitations revoked only as far as the kept accounts need their places; one commit; the log without names)",
        # PURE: every database is a private file under tmp_path built with create_all; variables set with monkeypatch;
        # no lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "user-limit-api",
        services_user_limit_api,
        name="Over the User Limit, API (A5-7)",
        desc="refuse_when_over_limit on the app in process and a private database: 423 user_limit_exceeded for a signed-in ordinary user on every route but the allowed list (login, logout, me, the public configuration, the probes, links, the own account's deletion, the panel's routes, the restore outcome); the administrator also reaches the choice and the full backup; the 401 of any caller without a session; an instance not over the limit, or with a limit that cannot be read, changes no answer; the order of the guards (block, restore interrupted, then this one); the two lists pinned against the block's list; GET /users/over-limit and POST /users/over-limit/resolve with exact keys, their refusals (409 NOT_OVER_LIMIT; 422 UNKNOWN_USER, TOO_MANY_KEPT, PROTECTED_MISSING) and the example of 5 accounts and a limit of 3",
        # PURE: the app of the server in process, its session dependency overridden with a private file under tmp_path;
        # no lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "account-protection",
        services_account_protection,
        name="Account Protection (A5-1)",
        desc="The paying administrator of a managed instance (LIBREFOLIO_ADMIN_EMAIL, any A-Z case) is protected, no one in another profile or with an unusable variable, the reader never raises; the command line and the deleting service stay above it",
        # PURE: users built in memory, the command line on a private file under tmp_path, get_settings() read from the
        # environment with monkeypatch. No lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "username-lookup",
        services_username_lookup,
        name="Username Lookup (A-21a)",
        desc="get_user_by_username_or_email: an address first, then the exact legacy name; without an @ a username only, exact, never an address; both orders of the rows",
        # PURE: every database is a private file under tmp_path built with create_all; get_async_engine a tripwire.
        isolation="pure",
    )
    add_test(
        cat,
        "whats-new",
        services_whats_new,
        name="What's New (C-54)",
        desc="release_of: the base release X.Y.Z of a version (tag, git describe, pre-release, X.Y), None for a hash, dev, unknown; current_release reads backend.app.config.get_version at each call; LIBREFOLIO_DISABLE_WHATS_NEW; pending_for by release, as numbers (NULL or unreadable: since None; older; newer; unknown running release; switched off); create_user writes the running release (NULL when unknown); mark_seen commits it, nobody else's, idempotent",
        # PURE: every database is a private file under tmp_path built with create_all; the running version patched with
        # monkeypatch in this process, get_async_engine a tripwire, variables removed. No lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "password-policy",
        services_password_policy,
        name="Password Policy",
        desc="the five rules of a new password in one place: published in order (GET /system/instance), failed_rules in the policy's order, Unicode classes Lu/Ll/Nd and symbols, length in code points; lists made from them (rules=, rules_with_minimum_length: a minimum raised, never lowered, the rules read at each call), as a secure backup's password takes them",
        # PURE: a module of plain functions; no database, no server, no environment variable.
        isolation="pure",
    )
    add_test(
        cat,
        "email-config",
        services_email_config,
        name="E-mail Configuration",
        desc="LIBREFOLIO_SMTP_* accessors read at call time: blank is unset, three TLS modes with their default ports, port, hourly limit and sign-up emails per address (LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS, 20) in ASCII digits, one mailbox for From and Reply-To (no CR/LF, no second address), the password through env_secret, EmailConfigError naming the variable and never the password",
        # PURE: no lane DB, no server; every LIBREFOLIO_SMTP_* is removed then set with monkeypatch, password files in tmp_path.
        isolation="pure",
    )
    add_test(
        cat,
        "email-messages",
        services_email_messages,
        name="E-mail Messages",
        desc="EMAIL_LANGUAGES = default_language choices, email_language, keyword-only builders, http(s) links only, user values escaped in the HTML and absent from subjects, Babel durations, one more sentence for admin invites, catalogue guard (same keys and placeholders in en/it/fr/es, valid templates), compose_message headers, plain then HTML, exactly one recipient; every value shown on one line (control characters and line separators as spaces, bidirectional controls removed)",
        # PURE: no lane DB, no server, no environment read (inherited SMTP variables removed with monkeypatch); reads the committed templates only.
        isolation="pure",
    )
    add_test(
        cat,
        "email-delivery",
        services_email_delivery,
        name="E-mail Delivery",
        desc="Fake SMTP server self-checks; deliver: plain, AUTH, AUTH_FAILED, TLS_FAILED without fallback, CONNECTION_FAILED, TIMEOUT, refusals, non-221 QUIT is success; email_config_state never raises, one problem and variable per fault, logged once per process without the password; hourly budget on a fake clock; send_email off the event loop; no password, link or body in the logs; a blocked instance (LIBREFOLIO_BLOCKED, or unreadable) sends nothing, before any other check; sending_blocked",
        # PURE: no lane DB, no server; env set with monkeypatch; the fake SMTP server listens on an ephemeral 127.0.0.1 port.
        isolation="pure",
    )
    add_test(
        cat,
        "email-checks",
        services_email_checks,
        name="E-mail Configuration Checks",
        desc="email.smtp: off, ok, or error with problem and variable; email.smtp_encryption: ok unless plain text to a non-local host (warning); email.links: ok when email is not usable or links are ready, info without LIBREFOLIO_PUBLIC_URL, warning when it is not http(s) or no link can start from it; EMAIL_CONFIG_CHECKS (three); no password anywhere, no host, user or sender in a detail; config_audit.CONFIG_CHECKS ends with them, run_config_checks carries their results, either module imports first in a fresh interpreter; the startup audit logs an error, warnings, an info, nothing when off, never the password",
        # PURE: no lane DB, no server; every LIBREFOLIO_SMTP_* is removed then set with monkeypatch, password files in tmp_path; the
        # startup audit runs in test mode with its data directory in tmp_path, and so do the fresh interpreters of the import order.
        isolation="pure",
    )
    add_test(
        cat,
        "email-flows",
        services_email_flows,
        name="E-mail Flows",
        desc="account_language: the account's own language when it names one of the four (an unknown one counts as unset, like an empty one), else default_language, else English, the language column alone, never creating a user_settings row; supported_email_language; send_test_email: one message to the account's own address in its language, EmailUnavailableError and no connection when e-mail is off or unusable, EmailRecipientError (a ValueError) for an address that is not one address, the configuration and its password file read off the event loop; send_link_email: email, then links, then the token, then the recipient, an inactive account's reset link refused, exactly the PUBLIC_URL link, the token never logged; admit_forgotten_password: open as shipped (no hold since lot E4), per address keyed by H's client_rate_key, its one home (IPv6 by its /64, a mapped IPv4 as the IPv4, none without one), per identifier, the budget peeked; forgotten_password_work: per-account limits, an administrator's live link, per mailbox, the configuration read again before the link is made, a link made meanwhile rolled back, the new link revoked whatever stops the email, never raises, an unexpected error logged as its type alone; a blocked instance is refused first by every flow and makes no link; email_changed_work (UA2): the notice to the old address then the confirmation to the new one, each without the other address or the username, by_host variants, one refused never stops the other (warning with recipient), 3 changes/h per account, 3 emails/h per recipient mailbox (aliases folded), a held mailbox gets nothing while the other still does",
        # PURE: every database is a private file under tmp_path built with create_all; no session on the lane DB, no
        # server; LIBREFOLIO_SMTP_* removed then set with monkeypatch; the fake SMTP server listens on an ephemeral 127.0.0.1 port.
        isolation="pure",
    )
    add_test(
        cat,
        "email-verification",
        services_email_verification,
        name="E-mail Verification",
        desc="verification_required (the global setting, off by default); links_can_go/ensure_verification_can_be_enabled (not blocked, email usable, links ready; read off the event loop); hold_for_verification: never the first account nor with the option off, EMAIL_VERIFICATION_UNAVAILABLE when no link can go, else inactive + a hold without address, 24 h, flushed not committed, its text never out; awaiting_verification: inactive + an unspent verification token; registration_email_work: a new link with the address replaces the hold, exactly build_verification in the account's language from LIBREFOLIO_PUBLIC_URL, nothing for an account that no longer waits or when no email can go, any failure after the commit leaves the token without its address (the account waits, nothing counted), never twice in 5 minutes, never raises; confirm_email: live links only, a token without address refused as revoked but left live, another address revoked, the account active and verified, its other tokens revoked, a link spent meanwhile consumed; resend_verification: per address (H's client_rate_key) before the password, the password as the login checks it, NOT_NEEDED/ACCOUNT_DISABLED before the configuration, per account on emailed links (5 min, 3/h), USER_LIMIT_REACHED for an expired link on a full instance (counted again inside the write), the budget, a link emailed meanwhile rolled back; per recipient mailbox (case-folded, across accounts) 3 an hour, a failed email not counted; an account that stopped waiting meanwhile gets no new link; a wrong password logged without what was typed; no token, password, identifier or address in the logs",
        # PURE: every database is a private file under tmp_path built with create_all, the option set in that file only; no
        # session on the lane DB, no server; LIBREFOLIO_SMTP_*, PUBLIC_URL, BLOCKED and MAX_USERS removed then set with
        # monkeypatch; the limiters are private on a fake clock; the fake SMTP server listens on an ephemeral 127.0.0.1 port.
        isolation="pure",
    )
    add_test(
        cat,
        "email-verification-hooks",
        services_email_verification_hooks,
        name="E-mail Verification Hooks",
        desc="user_usage counts an inactive account with a live verification link once (not expired, revoked or consumed; an active account once); register_user holds the account and the limit counts it, or rolls everything back on EMAIL_VERIFICATION_UNAVAILABLE (the invitation live); update_user_status revokes the verification links on a change of is_active, and on a deactivation of an account already inactive that waits (a regular inactive account unchanged), set_user_active either way (deactivating ends the wait); registration_email_verdict: 20 an hour per client address by default, or LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS read at every call (a bad value: the default), the instance's budget spent also holds, the wait is the longest of the counters that hold; holds_place/place_holders: inactive with a live link, now deciding; _refuse_what_cannot_turn_on: only require_email_verification off → on without an email with a link",
        # PURE: every database is a private file under tmp_path built with create_all; no session on the lane DB, no
        # server, no SMTP conversation; the email variables removed then set with monkeypatch; the loopback only resolves.
        isolation="pure",
    )
    add_test(
        cat,
        "email-links",
        services_email_links,
        name="E-mail Links",
        desc="links_state: LIBREFOLIO_PUBLIC_URL missing, invalid (not http(s), or no host, a space, a ? or #, a bad port, credentials, a bracket the parser cannot read; never echoed) or ready (spaces and one trailing slash removed, path prefix kept), read at each call, never raises; LinksState.instance = host with port; require_links; email_link = base + /reset-password or /invite + the token urlencoded in the fragment, nothing from a request; email_instance_config: available, and links only with email usable and links ready",
        # PURE: no lane DB, no server, no network; LIBREFOLIO_SMTP_* and LIBREFOLIO_PUBLIC_URL removed then set with monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "provider-cooldown",
        services_provider_cooldown,
        name="Provider Cooldown",
        desc="config.sleep_wake: LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS (ASCII digits, 0–86400, 0 = off, default 60) and _MAX_SECONDS (1–86400, default 3600) read at each call, blank is unset, SleepWakeConfigError with variable and code, a max below an enabled base refused; provider_cooldown: PROVIDER_COOLDOWNS read at call time, keys (domain, provider, scope), wait_before_call/record_refusal/record_success/record_no_verdict over check/refused/succeeded/released with base and max read at each refusal and retry_after passed on; the answers of calls in flight while a pause runs change nothing (five 429s at once count one refusal, a late success does not lift the pause); base 0 records and skips nothing; an invalid configuration never raises, works on 60/3600 and is logged once per (variable, code) per process",
        # PURE: no DB, no server; environment changed only through monkeypatch, process-local; the module instance
        # replaced by monkeypatch. The once-per-process log is read in a fresh interpreter of its own (sys.executable,
        # run in tmp_path, with a copy of this environment): no DB, no server there either.
        isolation="pure",
    )
    add_test(
        cat,
        "rate-limit-errors",
        services_rate_limit_errors,
        name="Rate-Limit Errors",
        desc="AssetRateLimitedError (an AssetSourceError, RATE_LIMITED) and FXRateLimitedError (an FXServiceError); a 429 of httpx or requests is a refusal with its Retry-After in seconds or as an HTTP date, None when absent or unreadable, any other status none; «status 429», «status code 429», «HTTP 429» or «HTTP Error 429» (a colon allowed) or the reason phrase «Too Many Requests» in a message is one, the texts of urllib, requests and httpx included, «4290» and «4291» never; raise_if_rate_limited raises from the error and passes a refusal through as it is; cooldown_scope None by default, the URL's host for the CSS scraper, None or a text for every provider; longest_refusal and raise_longest_refusal",
        # PURE: no DB, no server, no network; responses built in memory, the HTTP-date clock replaced in the cooldown
        # module only, with monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "rate-limit-boundaries",
        services_rate_limit_boundaries,
        name="Rate-Limit Boundaries",
        desc="call_provider and call_fx_provider with mockprov and MockFX: a refusal pauses for max(base, Retry-After) and leaves with that wait; while paused no operation reaches the plugin; after it one trial goes, a concurrent caller is refused, the answer ends the pause, another error or a cancellation frees the trial; pauses off call the plugin every time and keep its Retry-After; two CSS hosts pause apart, the plugin's scope applies when the caller has none, a broken or textless cooldown_scope means the whole provider (logged); test doubles bypass; a foreign or secret-bearing refusal leaves as a fresh, masked domain RATE_LIMITED error",
        # PURE: no DB, no server, no network (the CSS sites are an httpx.MockTransport). Each test replaces
        # PROVIDER_COOLDOWNS with a private Cooldowns on a fake clock and sets the pause variables and MockFX's class
        # attributes with monkeypatch: no pause outlives a test or reaches another unit of the same process.
        isolation="pure",
    )
    add_test(
        cat,
        "rate-limit-http-providers",
        services_rate_limit_http_providers,
        name="Rate-Limit HTTP Providers",
        desc="CSS scraper 429 → AssetRateLimitedError with Retry-After and the host as scope, other statuses HTTP_ERROR; ECB, FED, BOE and SNB 429 → FXRateLimitedError with Retry-After, other statuses unchanged; FED and BOE refuse the whole call with the longest Retry-After, ECB stops at the first refused currency and still skips other failures, SNB's currency map and data requests; an ECB 429 through call_fx_provider pauses ECB and the next call asks nothing",
        # PURE: no DB, no server, no network: each plugin module's httpx answers through an httpx.MockTransport,
        # replaced with monkeypatch; SNB's class-level currency map and the pause instance are put back after each test.
        isolation="pure",
    )
    add_test(
        cat,
        "rate-limit-results",
        services_rate_limit_results,
        name="Rate-Limit Results",
        desc="error_code RATE_LIMITED and retry_after on: the live current price (last known price kept, or the error item; no call while paused), the refresh result (FAILED with nothing stored, PARTIAL or OK with what came stored), the FX sync pair (FAILED or PARTIAL through a refused provider, the shortest wait; a fallback-served pair and a plain failure untouched; INFO, no traceback), each probe operation (on the result and in error_details), the search (providers_with_errors, INFO not a traceback, a cached query still answered) and its SSE provider_error event; U2: a full call limit through the same paths (last known price, scheduler deferred, refresh FAILED, search provider with errors, probe RATE_LIMITED), one count per bulk chunk, and the guard that no caller holds a write transaction while a provider is called; U3: a full FX call limit through the sync (the next route serves the pair, a lone route ends like a refusal, one count per provider) and the history job (deferred)",
        # PURE: every database is a private file under tmp_path built with create_all and put in place of the process's
        # engine (db.session.async_engine) with monkeypatch; no session on the lane DB, no server. Pauses, MockFX's mode,
        # the registries' hand-outs and the plugin settings variables are monkeypatched per test; identifiers, queries
        # and FX date ranges are unique, so the process's provider caches answer for no other test.
        isolation="pure",
    )
    add_test(
        cat,
        "shutdown-budget",
        services_shutdown_budget,
        name="Shutdown Budget",
        desc="config.sleep_wake: LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS (0 = no limit, ASCII digits 2–600, default 8) read at call time, the drain max(1, budget*3//8), uvicorn_drain_env (a value set by hand wins, never raises); entrypoint.sh exports UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN under sh and dash; the runner's and Playwright's plain grace >= budget + 2 s; shutdown_budget: shutdown_budget_seconds never raises and logs once per process, ShutdownWatchdog arms once (re-entrant, one daemon thread) and fires once (ERROR log of step, threads and children, terminate_children(0.5), coverage saved only if measuring, flush, exit 75 even after a failing step), install_shutdown_watchdog only under uvicorn's Server.handle_exit on SIGTERM (a subclass's too; SIGINT wrapped only when uvicorn's; budget 0, another thread or any other SIGTERM handler, pytest's main thread included: nothing), the wrappers arm, call uvicorn's handler with (signum, frame), then only queue on_signal on the event loop (with a budget of 0 too, without a watchdog; a closed loop is no error), shutdown_deadline (an armed watchdog's less 0.75 s; otherwise clock + budget - drain at each call, never arming), the child-processes step terminates nothing without a watchdog, terminate_child_processes (terminate, timeout, kill, recursive, keep)",
        # PURE: no DB, no server, no lane port; environment only through monkeypatch; SIGTERM/SIGINT handlers saved and
        # restored around each test, never delivered (the wrappers are called directly); os._exit and the default
        # terminate_children replaced by recorders. Its subprocesses are `sh entrypoint.sh` runs and short-lived python
        # children of its own (fresh interpreters in tmp_path included), all reaped.
        isolation="pure",
    )
    add_test(
        cat,
        "shutdown-process",
        services_shutdown_process,
        name="Shutdown Budget in a Server Process",
        desc="A fixture app with the real lifecycle and shutdown_budget under the uvicorn CLI, LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS=2 and UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN=1: SIGTERM cancels a request in flight after the drain, cuts a shutdown step that never ends, kills a child that ignores SIGTERM, each within 6 s; SIGINT with a blocked non-daemon thread ends by the watchdog (status 75, 'Shutdown budget exhausted'), and so do a stop and a restart in place under the launcher with a step that holds the event loop; budget 0 runs a 4 s step to its end (status -SIGTERM, no watchdog); nothing pending exits within 3 s; app_lifespan: shutdown-watchdog first, child-processes last, shutdown_deadline from shutdown_budget; with the Tools on their real wiring, a budget of 8 s and of 0: a stream open at SIGTERM or SIGINT, or at two SIGTERM, ends whole with its result line last (the plan shown last, else service_unavailable) and a plain compute answers that error, whether the calculation is paused, inside a native call or has child processes; nothing cut by the drain, no traceback, no process left; two SIGINT exit with status 0",
        # PURE: its own server processes on a Unix socket of their own (in a short directory under /tmp: an AF_UNIX path
        # holds 104 bytes on macOS), data and logs in tmp_path; no lane port, no DB. Every process it starts — each server,
        # in a session of its own, with its process group — is killed if still running and reaped; the Tool workers of its
        # servers lead sessions of their own, so they are recorded by identity and killed one by one. About 70 s.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-restart-request",
        services_backup_restart_request,
        name="Backup Restart Request",
        desc="instance_backup/restart_request.py: taken once and answered before the restart; refused for a restore of the panel or the app, another one, an expired one, one left waiting, a copy not seen, another data directory, a blocked instance; older than a minute, not one of ours or a link → removed, nothing restarts. apply.serving_now asks under the restore's lock; the lifespan's step; no suspension while a request waits",
        # Data directories under tmp_path; restart.request_restart records instead of signalling: no lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "sleep-wake-activity",
        services_sleep_wake_activity,
        name="Sleep and Wake Activity",
        desc="request_kind: the probes (system/health, ready, test-lane-health) and system/wake-sync under API_V1_PREFIX, trailing slashes ignored, then exact and case-sensitive, anything else user; Activity on an injected clock (time.time by default): request(presence) in flight for its whole body, an exception or a cancellation included, presence stamped at start and at end, return listeners at or below the silence called with it in registration order on the calling thread before the body (one that raises logged and skipped, a name registered again replaced, remove_return_listener: never called again, an unknown name a no-op, a blank one refused), presence=False only in flight, idle_seconds from started_at or the last user request and never below 0; busy(reason) nestable across threads, a blank reason refused; busy checks read at every call, true or raising = busy, a raising one warned once per streak; busy_reasons without duplicates; thread safety; current_activity read at call time; ActivityMiddleware: other scopes untouched, probes uncounted, wake-sync in flight without presence, any other path (a 404 included) presence and in flight through the last chunk of a stream and its background tasks, errors and cancellations propagate, current_activity read per request without activity=; activity the outermost entry of MIDDLEWARE_STACK",
        # PURE: no DB, no server, no lane port, no network; every Activity is the test's own, on a fake clock, and the
        # process's ACTIVITY is replaced only through monkeypatch; the FastAPI apps are built in the test and served in
        # this process by httpx.ASGITransport (no socket); its threads are daemon threads joined within a deadline.
        isolation="pure",
    )
    add_test(
        cat,
        "sleep-wake-suspend",
        services_sleep_wake_suspend,
        name="Sleep and Wake Suspend",
        desc="config.sleep_wake: LIBREFOLIO_IDLE_SUSPEND_MODE (unset/blank none; none or fly in any case, spaces around; else IDLE_SUSPEND_MODE_INVALID) and LIBREFOLIO_IDLE_SUSPEND_MINUTES (unset/blank 5; ASCII digits 1-1440; else IDLE_SUSPEND_MINUTES_INVALID), read at every call; FlySuspender: transport_factory (the one given, else httpx.AsyncHTTPTransport(uds=/.fly/api)), FLY_APP_NAME/FLY_MACHINE_ID read at each call (environ or os.environ), one POST http://flaps/v1/apps/<app>/machines/<id>/suspend without body or Authorization, the timeout on every phase, 2xx None, else SuspendError http_<status>, an httpx.HTTPError permission_denied on a real Unix socket this user may not open and connection otherwise, a variable missing or blank not_on_fly before any request; IdleMonitor.check: waiting while the backoff runs (nothing touched), busy_reasons off the loop thread and any reason busy, active under minutes*60, else suspend (INFO Idle suspend requested), a failure backoff 30 doubling to 600 (bounds read at the call), one WARNING Idle suspend failed per reason in a streak, with its detail, a success starts a new streak, any other exception reason error, never raising; exactly N*60 s suspends, N*60-1 does not; run: a check at once, sleep(IDLE_CHECK_SECONDS) after busy/active/waiting, at least RESUME_GRACE_SECONDS after suspended/failed, the stop (during a wait, during a check, before the start), a check that raises logged and the loop goes on; request_check: ends a wait early, from any thread, requests during a check make one check, but a check requested before a suspension (timer armed or fired, 0 s or still armed) never cuts the resume grace short after suspended or failed while one made after it still does (SWS-047); start_idle_monitor returns None (none mode, an invalid one logged once: nothing; fly: FlySuspender(), busy checks tools and backup on current_activity(), a task, Idle monitor started; invalid minutes logged once, 5 used), globals read at the call, stop_idle_monitor returns the task, request_idle_check forwards from any thread, a fresh interpreter has none; never suspended while busy; wake.py calls request_idle_check(2.0) in the run's task after Wake-up run finished; app_lifespan: idle-monitor right after scheduler at startup, first at shutdown, late-bound, the startup step completes while the monitor runs",
        # PURE: no DB, no server, no lane port, no network. The Fly Machines API is an httpx.MockTransport, the socket's
        # transport class replaced on httpx by a recorder, but for one real Unix socket in tmp_path; every Activity is the test's own on a fake clock, the process's
        # ACTIVITY replaced through monkeypatch; the monitor runs on fake clocks with an injected sleep, its collaborators
        # replaced on its module; the wake-up is served in this process by httpx.ASGITransport with run_due_jobs replaced.
        # One fresh interpreter of its own, run to its end; checks held at a gate are released before each test ends.
        isolation="pure",
    )
    add_test(
        cat,
        "session-version",
        services_session_version,
        name="Session Version",
        desc="sv claim: SessionClaims round trip, no sv = version 0, untrusted tokens are None, get_current_user refuses another version, end_sessions, +1 by reset/deactivate/demote only, refusals change nothing; A-27: reset_password and a real address change revoke the live reset links, nothing else",
        # PURE: every database is a private file under tmp_path built with create_all; no session on the lane DB, no
        # server. The JWT secret and hash_password are replaced with monkeypatch, in this process only.
        isolation="pure",
    )
    add_test(
        cat,
        "password-login-policy",
        services_password_login_policy,
        name="Password Sign-in Policy (OD-1)",
        desc="An account without a password (marker !oidc) costs one bcrypt check and answers as any other; password_login_state: the variable wins, no provider = on, a saved off stays off but in the managed profile (admins); a closed password is a wrong one at the sign-in and in the resend, PASSWORD_LOGIN_CLOSED for change, reset and registration without spending link or invitation; the setting hidden without a provider, PASSWORD_LOGIN_NO_ADMIN / NOT_PROVEN / OFF_MANAGED, GET /settings/global/password-login; the link of an owner's account created after a restore signs in with a saved off",
        # PURE: a private database under tmp_path and the app in process, its session dependency overridden; no lane DB,
        # no server. Every variable is set with monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "config-oidc",
        services_config_oidc,
        name="Sign-in Provider Configuration (OD-1)",
        desc="LIBREFOLIO_OIDC_*: the issuer kept character by character, https but in a test lane, defaults, openid always asked for, secret from its file and never in a message; LIBREFOLIO_PASSWORD_LOGIN; the start stops on what cannot be used, on off without a provider and in the managed profile, and warns about likely slips",
        isolation="pure",
    )
    add_test(
        cat,
        "oidc-client",
        services_oidc_client,
        name="Sign-in Provider Client (OD-2)",
        desc="Discovery (exact issuer, https, no redirect, 5 s, 512 KB, kept 30 s and a failure 5 s), PKCE S256, state and nonce, the code exchanged with the client's own way, the ID token's signature, algorithm, iss, aud, azp, times, nonce and sub, keys re-read once, userinfo of the same person only, groups, email_verified; no claim in an error",
        # PURE: an httpx.MockTransport, no database, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "oidc-identity",
        services_oidc_identity,
        name="Sign-in Provider Identity (OD-2)",
        desc="Group, linked account, new account under registration mode, invitation, limit and first administrator, address taken (verified: told first; not verified: only to who may register), email verification, username, address that follows the provider, two first sign-ins at once, the round's cookie, the page to land on",
        # PURE: a private database under tmp_path; no lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "oidc-login",
        services_oidc_login,
        name="Sign-in through a Provider (OD-2)",
        desc="Whole rounds on the app in process with the fake provider: session cookie and landing page, one code per refusal in /?auth_error=, a return used once and by its own browser, the limit per address, the invitation by POST, OIDC_WRONG_ADDRESS, the public configuration, no fake provider outside a test lane; a blocked or over-limit instance lets a linked and active account in and nobody else, writes nothing for a round begun before",
        # PURE: a private database under tmp_path and the app in process, its session dependency overridden; the fake
        # provider answers through httpx.ASGITransport. Every variable is set with monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "oidc-link",
        services_oidc_link,
        name="Link to a Sign-in Provider (OD-3)",
        desc="Whole rounds with the fake provider: link with the current password (a closed one too), the session that began is the one that ends, one person one account, unlink never the last way in, synchronise the address and nothing else, an administrator's link that replaces every link and is spent only when it works, no forgot-password link for a password that cannot be used but an email that says the way in, the mailbox an address leaves is told, what Profile and the Users tab read, where a round ends",
        # PURE: as oidc-login, a private database under tmp_path and the app in process; no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "session-limits",
        services_session_limits,
        name="Session Limits (OD-S)",
        desc="A session from the sign-in provider lasts 24 hours at most, whatever the instance's duration; one from a password lasts until its token ends, even once the password is closed to its account, a cookie without a mark included; a change of password or of address keeps the origin of the sign-in, and the expiry too unless a password opened the session and still opens the account; GET /auth/me says the origin",
        # PURE: as oidc-login, a private database under tmp_path and the app in process; no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "address-probe",
        services_address_probe,
        name="Address Probe",
        desc="issue_probe_nonce/verify_probe_nonce: base64url(rand16 ‖ expiry_be8 ‖ HMAC-SHA256(derive_key('accounts.address-probe.v1'))), 120 s while expiry >= now, every altered, malformed, oversized, non-canonical or foreign nonce refused, hmac.compare_digest, never raises",
        # PURE: no lane DB, no server, no network; the instance key is set with monkeypatch and the data directory points
        # to tmp_path, where the generated keys of the «another instance» case live.
        isolation="pure",
    )
    add_test(
        cat,
        "account-deletion-preview",
        services_account_deletion_preview,
        name="Account Deletion Preview",
        desc="preview_user_deletion = what delete_user deletes (sole owner, two owners, owner over editor and viewer, editor/viewer only, inactive co-owner, mixed, no broker), transaction counts, transfers_unpaired both directions, writes nothing; delete_account: report files once after the commit, off the loop, not when nothing is deleted, nothing on failure; account_protection None",
        # PURE: every database is a private file under tmp_path, copied from one taken to head by the real migrations in a
        # child process (the schema production has, with the ON DELETE CASCADE that delete_user relies on); no session
        # on the lane DB, no server. The BRIM report directory is moved under tmp_path and the report cleanup replaced with
        # monkeypatch, in this process only.
        isolation="pure",
    )
    add_test(cat, "edge-cases", services_edge_cases, name="Transaction Edge Cases", desc="Decimal precision, currency validation, date edge cases")
    add_test(
        cat,
        "global-settings",
        services_global_settings,
        name="Global Settings",
        desc="Type conversion, DB reads, TTL getters",
        exclusive_because="an autouse fixture truncates global_settings before every test; that table holds registration_mode, which conftest seeds once per process, so a concurrent unit loses it mid-run and fails far from the cause",
    )
    add_test(
        cat,
        "fx-core",
        services_fx_core,
        name="FX Core Helpers",
        desc="normalize_rate, upsert/delete bulk, changes",
        exclusive_because="an autouse fixture truncates fx_rates before every test, so any concurrent unit reading rates loses them mid-test",
    )
    add_test(
        cat,
        "fx-catalog",
        services_fx_catalog,
        name="FX Provider Currency Catalog",
        desc="Supported currencies cached 24 h and handed out as copies, last known list on failure or timeout, 5-minute retry delay, one fetch per provider and event loop, listed in the cache panel",
        # PURE: fake providers only, no session and no server. The one shared surface is this process's
        # fx_provider_currencies cache and last known lists, which an autouse fixture empties before and after each test.
        isolation="pure",
    )
    add_test(cat, "static-uploads", services_static_uploads, name="Static Uploads", desc="File save/list/get/delete, security")
    add_test(
        cat,
        "upload-files",
        services_upload_files,
        name="Upload Files",
        desc="UP-1: an upload goes to the disk in blocks under a provisional name (a failure leaves nothing, a clean-up at startup spares a file being written, a backup never holds it), the type told from the first block, 400/413/507 through real multipart requests, the memory of a 50 MB upload",
        isolation="pure",
    )
    add_test(
        cat,
        "brim-detection",
        services_brim_detection,
        name="BRIM Detection",
        desc="The exact list of plugins that accept each sample report, the first rows of a file against its whole read, Excel files with a wrong declared size or an empty first sheet, the memory of recognising a large report",
        isolation="pure",
    )
    add_test(cat, "brim-parse-error", services_brim_parse_error, name="BRIM Parse Error", desc="Exception class tests")
    add_test(
        cat,
        "brim-parse-pool",
        services_brim_parse_pool,
        name="BRIM Parse Pool",
        desc="Process-pool off-loading, pickle round-trip, thread fallback; W-B53: workers born from a forkserver preloaded with the BRIM module, its plugins and the discovery (brim_parse_preload, whose import never raises), started early by prewarm() (never raises, the pool stays lazy), importing the pool stays light",
    )
    add_test(cat, "brim-parse-race", services_brim_parse_race, name="BRIM Parse Race", desc="Parse survives the uploaded→parsed rename; genuine read errors still fail; re-detection; the broker metadata lock (refuses a symlink, created 0o600)")
    add_test(
        cat,
        "brim-parse-settings",
        services_brim_parse_settings,
        name="BRIM Parse Settings",
        desc="Plugin settings on the BRIM parse: no field = called as before, fields = BoundSettings resolved in the parent and bound in the child, secrets masked in errors and logs, the endpoint passes the user",
        isolation="pure",
    )
    add_test(
        cat,
        "brim-parse-failure-detail",
        services_brim_parse_failure_detail,
        name="BRIM Parse Failure Detail",
        desc="W5-5 (C-70b): a failed BRIM parse answers 400 with a parse_failed object (plugin, English message, coded reason) the wizard translates; the guard's refusal carries the plugin's BRIMRefusal; an unknown plugin keeps a string, 404 unchanged",
        isolation="pure",
    )
    add_test(
        cat,
        "brim-parse-error-codes",
        services_brim_parse_error_codes,
        name="BRIM Parse Error Codes",
        desc="W5-6 (E-21): every BRIMParseError raised by a BRIM plugin carries details code/context (static ast scan), is not swallowed by a broad except, and has its importWizard.parseRefusal text with agreeing placeholders in en/it/fr/es; generic CSV and DEGIRO raise the expected codes",
        isolation="pure",
    )
    add_test(
        cat,
        "brim-field-contract",
        services_brim_field_contract,
        name="BRIM Field Contract",
        desc="A field in a BRIM plugin (CP12): declaration, default = the behaviour before the field, the importing user's value, and the stale-parse rule (settings_changed_since)",
        isolation="pure",
    )
    add_test(
        cat,
        "brim-file-settings",
        services_brim_file_settings,
        name="BRIM File Settings",
        desc="W5-8 (CP12): parse_file_offloaded(bound=) reaches the real pool worker, save_parse_result stores parsed_settings_fingerprint (never served), apply_settings_staleness marks a PARSED file stale when the looking user's values moved",
    )
    add_test(cat, "settings", services_settings, name="Settings Service", desc="User settings CRUD, get_effective_base_currency")
    add_test(cat, "current-price-bootstrap", services_current_price_bootstrap, name="Current Price Bootstrap", desc="OHLC widening helper (F.2/F.3)")
    add_test(cat, "scheduled-investment-param-change", services_scheduled_investment_param_change, name="Scheduled Investment Param Change", desc="Symmetric wipe on provider_params change")
    add_test(cat, "brim-provider-base", services_brim_provider_base, name="BRIM Provider Base", desc="Abstract base defaults + text-encoding fallback")
    add_test(cat, "brim-report-sets", services_brim_report_sets, name="BRIM Report Sets", desc="Report-set schemas, contract defaults, combined-file storage")
    add_test(cat, "brim-gap-fix", services_brim_gap_fix, name="BRIM Gap-fix", desc="Gap-fix: bank truth points vs LibreFolio state, proposals and verifications")
    add_test(
        cat,
        "brim-pair-rates",
        services_brim_pair_rates,
        name="BRIM Pair Rates",
        desc="DF-8h-8: the implied rate of each linked From/To pair of a parse (pair_rates_of), From the paying leg, 15 significant digits",
        # PURE: built TXCreateItem only; no database, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "brim-report-set-core",
        services_brim_report_set_core,
        name="BRIM Report-set Core",
        desc="Shared report-set core: text/number helpers, xlsx/csv readers and header scan, rule M (RoleMerge), one-to-one pairing, timeline and zones",
        # PURE: synthetic rows and files under tmp_path; no database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "gap-fix-currency-guard",
        services_gap_fix_currency_guard,
        name="Gap-fix Currency Guard",
        desc="E-19a: the gap-fix refuses (409 ledger_unreadable) a broker whose cash up to the checkpoint holds non-ISO codes, naming them",
        # PURE: a private in-memory SQLite per test, as test_brim_gap_fix.py does; never the lane's database.
        isolation="pure",
    )
    add_test(cat, "brim-create-transaction", services_brim_create_transaction, name="BRIM Create Transaction", desc="_create_transaction: its issues' field and params (utils.pydantic_errors)")
    add_test(
        cat,
        "brim-linked-charges",
        services_brim_linked_charges,
        name="BRIM Linked Charges",
        desc="Project 66 P1a: _create_linked_charge (valid link, free charge, ValueError, issue), _ensure_ref, structure check on fake plugins, reimport adds nothing",
        # PURE: fake plugins in memory; the reimport tests open a private in-memory SQLite each and dispose it.
        isolation="pure",
    )
    add_test(
        cat,
        "financial-math",
        services_financial_math,
        name="Financial Math",
        desc="Average cost, native cash and its first negative day, returns and periods, the ledger control totals, the tax on sales: movements, conversions through the FX service, diagnostics; boundaries of the whole layer, the day-count primitives' one home, the annual coupon from the period coupon (COUPONS_PER_YEAR, annual_coupon_rate), the daily returns of the whole scope or of a slice of assets (perimeter_returns), the TWRR and the MWRR across days of unknown value",
        # PURE: each module's only I/O is convert_bulk, which every test replaces on its
        # module with a double; the session handed to it is None or a sentinel, or, for the
        # ledger control totals, the perimeter returns and the books with days of unknown value, one on a private SQLite file under tmp_path that no other
        # test reads. The layer guard only parses source files.
        isolation="pure",
    )
    add_test(cat, "roi-fifo-utils", services_roi_fifo_engine, name="ROI/FIFO/Portfolio Utils", desc="TWRR/MWRR/SimpleROI series, FIFO lots (FifoLotEngine), WAC multi-broker, price marks")
    add_test(
        cat,
        "lifo-lot-engine",
        services_lifo_lot_engine,
        name="Lot Engine LIFO",
        desc="Project 69 L1: the lot engine's matching_method (default FIFO); LIFO takes the most recent lot first (opening date, then id) for sales, outgoing adjustments, short covers and transfer departures; within a day inflows before outflows in both methods (D4, D4b); D10 with every broker and with one; the same lots and the same total realized at a closed position in both methods",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: run_fifo_lot_engine and read_transfers_at_scope_boundary on hand-written rows; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "fifo-same-day-transfer",
        services_fifo_same_day_transfer,
        name="Lot Engine same-day transfer",
        desc="LIFO-1 (K8 of 1.5): a departure its broker cannot serve at the start of its day waits whole for the day's inflows, then follows the method (FIFO, LIFO); its same-day arrival runs after it; units still missing are today's FIFO_SOURCE_QUANTITY_MISSING with the true quantity; no wait on a broker with shorting or on a split day",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all" skips this action.
        in_all=False,
        # PURE: run_fifo_lot_engine and the lots analysis' event rows on hand-written rows; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "lot-event-states",
        services_lot_event_states,
        name="Lot event states",
        desc="L4 (K8 of 1.5): each row of a lot's event history carries the lot's units and unit cost before and after it, in the replay's order (a split before a same-day sale), the whole transaction's state on each of its rows, before None on the opening row, before = after on a transfer, the cost at the lot's opening rate",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all" skips this action.
        in_all=False,
        # PURE: run_fifo_lot_engine and the lots analysis' event rows on hand-written rows; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "orphan-transfer-numbers",
        services_orphan_transfer_numbers,
        name="Orphan Transfer Numbers",
        desc="Lots and Dashboard once a broker deletion leaves the other half of a TRANSFER: the orphan against an ADJUSTMENT-in control",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
    )
    add_test(
        cat,
        "split-adjustment-ledger",
        services_split_adjustment_ledger,
        name="Split Adjustment Ledger",
        desc="W5-2b: a SPLIT event with its linked incoming ADJUSTMENT row read by Lots (FIFO lots, average-cost lines) and the Dashboard: a row at cost 0 reads as a row without cost (20 shares, cost 1000, average 50), a row rounded off the ratio makes FIFO and the average cost differ by the rounding, a split after a sale, a row not linked, two brokers on one event, two splits on one day",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # Write-scoped (the category default): a user, brokers and an asset under a unique marker, every reading by their ids, the session rolled back.
    )
    add_test(
        cat,
        "dust-threshold",
        services_dust_threshold,
        name="Daily State Dust Threshold",
        desc="MF6-2: a residual at or below QUANTITY_DUST_THRESHOLD is not held by the daily state — no market value, cost, NAV, allocation, broker contribution, frame or snapshot entry, and no MISSING day when unpriced; 0.000011 is still held",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: DailyStateBuilder over mock transactions; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-coupon-calendar",
        services_portfolio_coupon_calendar,
        name="Portfolio Coupon Calendar",
        desc="PF-C5: the report's coupon_calendar section: payment days (state, expected «per te», collected, days from «a»), owner share, held stretches, dollar bond at the rate of each day and a missing rate, quote base other than 100, loyalty bonus at maturity, redemption apart, the two totals, linked events, the report cache (income after «a», profile voices, links, the day after), one engine run",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: a private SQLite file under tmp_path per test; no lane database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "classification-from-profile",
        services_classification_from_profile,
        name="Classification From Profile",
        desc="Project 68 D2: PortfolioCalculationEngine._load_asset_classifications reads the geography and sector steps of the asset profile (carried back to date_from, Decimal weights, a NULL row as None, an asset without rows None: classification_params are no longer read); calculate gives each day's by_geography and by_sector from them, a change on a quiet day opening a segment",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: a private SQLite file under tmp_path built with create_all, disposed at teardown; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "external-cash-leg-pools",
        services_external_cash_leg_pools,
        name="External Cash Leg Pools",
        desc="B3 / MF-J3: a CASH_TRANSFER / FX_CONVERSION leg whose pair is outside the perimeter, or lost, moves K/R as a DEPOSIT (in) or a WITHDRAWAL (out): pools, withdrawn returns, cash breakdown and BUY funding against the twin ledger; capital baseline, NAV and linked-internal pairs unchanged; get_history with broker_ids",
        # Both files sit in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that they run once there.
        in_all=False,
        # PURE: DailyStateBuilder over mock transactions, and PortfolioService on a private SQLite file under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "transfer-cost-estimate",
        services_transfer_cost_estimate,
        name="Transfer Cost Estimate",
        desc="W-B94 road (b): an asset with no quote and no BUY/SELL, received by an orphan or linked-external TRANSFER at a cost of 50 USD, report EUR: LAST_TRADE_PRICE at 50 USD converted at each day's rate (450, 400, 350), transaction-implied, the closing position's price 50 USD from the transfer day; the leg's in-kind capital equals its value on its day (P&L 0); an asset quoted before a weekend transfer keeps the carried quote; through get_summary, such an asset with a provider is listed under TRANSACTION_IMPLIED only after the 14-day grace counted from its arrival (an asset with a BUY keeps the BUY's date)",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: DailyStateBuilder over mock transactions, and PortfolioService on a private SQLite file under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-price-anchor",
        services_portfolio_price_anchor,
        name="Portfolio Price Anchor",
        desc="L10: the portfolio engine loads each asset's prices from its anchor, the last close on or before the day before its first movement (in the scope or on the outside leg of a transfer), a row without a close skipped; daily states, end state, the marks from that day and the whole report equal, bit for bit, to the old whole-history load on a period, the full history and a period ending on a first buy; a quote currency used only before the first movement leaves the load and reaches nothing; the price API still answers from the first stored price; an asset not yet held makes no day of the P&L, its candle included (bought on a Wednesday or a Monday, the Sunday anchor too): a quiet Saturday carries Friday's candle; a price turns stale on the same day, and a turn before the asset is held makes no day dirty",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: PortfolioCalculationEngine and PortfolioService on private SQLite files under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "fifo-income-after-close",
        services_fifo_income_after_close,
        name="FIFO Income After Close",
        desc="A DIVIDEND or INTEREST paid when its broker held no lot the day before goes to the lots it held at the end of the last day it held any (ASSET_INCOME_LAST_HOLDINGS), by quantity and by the method (FIFO, LIFO), in both reward views, units in transit counting for the broker they left, when the payment is at most 90 days after that day; at 91 days orphan with ASSET_INCOME_NO_ELIGIBLE_LOTS. The charges linked to it and a free TAX of its day or the day after follow it. Unchanged: lots held the day before, a broker that never held the asset, a lot opened and closed within one day, a free FEE or TAX with no income, a REWARD (its own lot)",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: run_fifo_lot_engine on hand-written inputs; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "fifo-reward-linked-charge",
        services_fifo_reward_linked_charge,
        name="FIFO Reward Linked Charge",
        desc="IP-7b: a FEE or TAX linked to a REWARD goes where the reward's income goes (LINKED_INCOME): in the OWN_LOT view on the lots held the day before by the income's weights, else on the lot the reward opened, also for a reward of unknown value; in the MERGED view on the lots that took its units, by the units each took, else on the reward's own lot; a trade of the same day or the charge's own day never take it; orphan with an orphan income; waits for a reward after the end; a reward of another broker keeps the ladder. IP-7c: a TAX linked to nothing on a reward's day (or the day after) is taxed income (SAME_DAY_INCOME, PREVIOUS_DAY_INCOME): the same lots, the same numbers in both views, several rewards by their units, orphan with an orphan income; a day with no income, a FEE, another broker's reward and a dividend's day keep the ladder",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: run_fifo_lot_engine on hand-written inputs; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "engine-shared-run",
        services_engine_shared_run,
        name="Engine Shared Run",
        desc="FB-14: the Portfolio page's report (every section), the positions series of the same window, the standalone Performance table and BUY funding split make one engine build, also with the report and the series concurrent (single-flight); the old per-caller flags made two; EX-P2: other periods up to the same day build nothing more, also with a full cache, and give the numbers they give alone in any order; every output (report full and summary+history only, series, contribution, funding; mid-history window and none) equals the old flags' field by field",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: PortfolioService on a private SQLite file under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "ownership-share-option",
        services_ownership_share_option,
        name="Ownership Share Option",
        desc="MF6-3 (D4): PortfolioReportQuery / PositionsSeriesQuery.apply_ownership_share=False counts every broker whole — equal to the default for an owner at 100 %, an editor, a viewer; equal to the editor's report and series for an owner at 30 %, at 0 %, and at 30 %/60 % of two brokers linked by a TRANSFER and a CASH_TRANSFER (no share mismatch); by default the owner's money stays share × the whole and its ratios the whole's; default, False, default with the caches kept give three right answers and one engine build per flag; the risk scope of one broker has the same weights and TWRR returns at 30 % and whole; PortfolioRiskScope.apply_ownership_share=False gives the editor's scope value, asset values and hypothetical stress amounts to an owner at 30 %, and a composition to an owner at 0 % (whose default holds no asset)",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: PortfolioService on a private SQLite file under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-twrr-new-money",
        services_portfolio_twrr_new_money,
        name="Portfolio TWRR And New Money",
        desc="TJ-P0b: on a day with a net inflow the return is split at the purchase, its gain from the price paid to the close less its linked FEE and TAX (same-day sale, split, FX conversion, ownership share); idle deposits, withdrawals, transfers and a first day from zero keep the old rule; the risk page reads the series on the quote days of what was held that day, cash days on those of what was held in the period, with one replay per request; a TWRR at or below -100 % makes only its readers undefined_metric",
        # PURE: the real services on a private SQLite file per test under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-short-rows",
        services_portfolio_short_rows,
        name="Positions Sold Short In Rows And Pies",
        desc="A position sold short has a row below zero whose percentages are over the size of what its sale brought in; every slice, group and matrix cell counts owned units only, the shorts apart in short_positions and as one last history component, and the shares divide by the slices plus the shorts; base, outside and excluded always add up to the net worth under every filter; an asset owned at one broker and short at another is two rows, or one net row over both bases; the chart ends on the Performance row, bought back, crossed past zero, closed by a reward, opened or closed by a transfer; a value nobody knows is None, never 0; the asset list says a short is held; every AI Export builds with a short open",
        # PURE: the real services on a private SQLite file per test under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-twrr-zero-start",
        services_portfolio_twrr_zero_start,
        name="Portfolio TWRR From Zero And Free Costs",
        desc="TJ-P0b: a day that starts from exactly 0 and brings money in returns V1 / (V1 - G) - 1, the first day of the history and an emptied account filled again, whatever day the period is asked from; a FEE or TAX without a link and the slip of a conversion with both legs that day join G; the card, the line's first point and the risk page agree; the risk baseline is the day before when an asset held on the opening day is quoted, else the opening day, whose cost goes into the first observation",
        # PURE: the real services on a private SQLite file per test under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "closed-by",
        services_closed_by,
        name="Closed By",
        desc="MF-CB: a Performance row closed by period end says how — closed_by SELL, TRANSFER or ADJUSTMENT, the type of the move of its last close (holding_window.closing_move, a split's never), and with a TRANSFER closed_to_broker_id, the paired leg's broker when the user has access to it (also outside broker_ids), never another user's nor an orphan's; 6 transferred then 4 sold says SELL, the reverse TRANSFER; same-day exits, the later id; an open row and an income-only row (None, None); a row sold before the period and listed by a dividend in it says SELL; get_report carries the fields; every figure equals HEAD bb6085662's",
        # The file sits in test_financial/, which roi-fifo-utils runs whole: the derived "all"
        # skips this action so that the file runs once there.
        in_all=False,
        # PURE: PortfolioService on a private SQLite file under tmp_path; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "lone-transfer-legs",
        services_lone_transfer_legs,
        name="Lone Transfer Legs",
        desc="Decision 47: the lone giving TRANSFER legs a broker deletion left before 1.3, handed over at their own broker's Auto cost — a missing conversion leaves the leg, dry run, second run, the startup step after post-migration-fixes, the offline script's lines and exit code",
        # The category default (write-scoped), although every database is a private file under tmp_path built by the
        # real migrations: the startup wrapper's cases make such a file's engine the configured one, and a wrapper that
        # reached the lane's engine all the same would open a session there — through a double that writes nothing.
    )
    add_test(
        cat,
        "auto-cost-unreadable-pool",
        services_auto_cost_unreadable_pool,
        name="Auto Cost over an Unreadable Pool",
        desc="W-B69: _auto_cost raises UnreadablePoolError(count) over a pool with a row whose quantity, amount or stored cost basis reads None; rows outside the pool and a readable pool as guards; a broker deletion over such a pool fails whole",
        # Write-scoped: every test works in its own session on the lane's database, under a unique marker, rolled back.
    )
    add_test(
        cat,
        "probe-rate-limit",
        services_probe_rate_limit,
        name="Probe Rate Limit",
        desc="POST /assets/provider/probe: probe_limiter() read at each probe, one SlidingWindowLimiter per value in PROBES_BY_LIMIT (counts kept when the value comes back; a new LIBREFOLIO_PROBE_RATE_LIMIT applies at the next probe), 30 per 60 s by default; the first hits per user reach AssetSourceManager.probe_provider_config with the request, its operations and the user id; past the limit 429 PROBE_RATE_LIMITED with an int retry_after >= 1 (the wait rounded up) equal to Retry-After and a message, the manager not called and the refusal not counted; another user is not limited; past the window the user probes again. LIBREFOLIO_PROBE_RATE_LIMIT: probe_rate_limit() reads it at each call, unset/blank 30, stripped ASCII whole number 0..10000, anything else a ValueError naming the variable and the value; probe_limiter() is n per 60 s, None for 0 with one warning, 30 with one error for an unusable value (never off by mistake); with the limit off 40 probes of one user all reach the manager; the route applies the configured limit (2: the third is 429; unusable: 30); ./dev.py server --test hands the server LIBREFOLIO_PROBE_RATE_LIMIT=0, a start without --test does not",
        # PURE: no DB, no server, no network. The route coroutine is called directly; probe_limiter() returns a private
        # SlidingWindowLimiter on a fake clock (or PROBES_BY_LIMIT starts empty per test) and the manager's probe is a
        # recording stub, all with monkeypatch, so the lane's real limiters are never consumed. The lane switch runs dev.cmd_server in-process with every launch
        # stubbed (test_dev_designer_lab_banner.start_server): nothing starts.
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-rate-limit",
        services_enricher_rate_limit,
        name="Enricher Rate Limit",
        desc="Plan 68 C0: POST /assets/enrichers/recognize, POST /assets/enrichers/{code}/test, GET /assets/enrichers/{code}/search and POST /assets/profile/ask take the probe's per-user limit: one hit per call on probe_limiter() before anything else (recognize: one for all the enrichers it asks, checked before the stream starts); past it 429 PROBE_RATE_LIMITED with an int retry_after >= 1 (the wait rounded up) equal to Retry-After and a message, no registry, enricher or session reached, the refusal not counted (429 before an unknown enricher's 404); another user is not limited; past the window the user calls again; probes and enricher calls share one count (one limiter built by probe_limiter() for both); probe_limiter() None or LIBREFOLIO_PROBE_RATE_LIMIT=0 limits none; POST /assets/profile/refresh is not limited",
        # PURE: no DB, no server, no network. The route coroutines are called directly; probe_limiter() returns a private
        # SlidingWindowLimiter on a fake clock (or PROBES_BY_LIMIT starts empty per test), and the registry, the plugins,
        # the cascade, the profile reads, the manager's probe and the session are recording stubs, all with monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-search-refusal",
        services_enricher_search_refusal,
        name="Enricher Search Refusal",
        desc="ENR-3b: GET /assets/enrichers/{code}/search turns an enricher's EnricherRateLimited (any RateLimitedError) into 429 with detail.error_code RATE_LIMITED, an int detail.retry_after = the Retry-After header = ceil(wait) >= 1 (60 when the source named none); another failure of the plugin is re-raised, not a 429; an answer and an empty list are returned as they are",
        # PURE: no DB, no server, no network. The route coroutine is called directly with the enricher lookup and the probe
        # limit replaced by stubs (monkeypatch): the shared backend serves only mockenrich, whose search is a mock rule.
        isolation="pure",
    )
    add_test(
        cat,
        "quote-base-suggestion",
        services_quote_base_suggestion,
        name="Quote Base Suggestion",
        desc="Z-32 (d): FAQuoteBaseSuggestion (quantity a whole number ≥ 1, required; quote_currency as the provider reports it, GBp kept; strict), quote_base_suggestion on FAProviderSearchResultItem and ProbeMetadataResult (null when absent, in the OpenAPI document: quantity required, minimum 1); the search carries a plugin's suggestion (dict or model, also from the query cache) and drops an invalid one with a warning, the result, its neighbours and the provider kept; AssetSourceProvider.suggest_quote_base answers None with no I/O; the probe asks it once fetch_asset_metadata answered (a patch or None), never in parallel, through core.call_provider with 5 s and the metadata's arguments, never after a failed metadata (exception, refusal, timeout), never without the metadata operation, never of a provider keeping the base class's hook or of a double without one, never into patch_data, its own failures None with the metadata's outcome unchanged; Yahoo: a GBp search result and suggest_quote_base → 100 GBp, GBP/USD/none → nothing; mockprov: MINOR_UNIT_QUERY lf-minor-unit → MOCK_MINOR_UNIT, a GBp STOCK with 100 GBp, suggest_quote_base for it only, the other searches unchanged",
        # PURE: no lane DB, no server, no network. The providers are in-process doubles without settings handed out by
        # AssetProviderRegistry.get_provider_instance (monkeypatch), so configured_provider reads no row; the pauses go
        # to a private Cooldowns on a fake clock; core.call_provider is wrapped to record the calls; the Yahoo plugin's
        # yf module is a fake; mockprov is called directly; the OpenAPI document is an app of the test around the real
        # provider_router (backend.app.main is not imported). Codes, queries and symbols are unique per test, so the
        # process's search and currency caches answer for no other test.
        isolation="pure",
    )
    add_test(
        cat,
        "bulk-reads-chunked",
        services_bulk_reads_chunked,
        name="Bulk Reads Chunked (MF-SEC9a, X-R45 reverted, X-R45b)",
        desc="search_asset_candidates_bulk over 100 (first size past HEAD's 91) and 300 isin+symbol+name and 150 name-only triples (1 100 / 3 300 / 1 200 OR terms) == search_asset_candidates per triple, 50/90-triple guards; _load_wac_fx_rows with 500, 501 and 1 510 keys exact; barriers: one OR of 1 500 refused, a nested OR's terms counted; MF-SEC9g: the candidate classification's LIKE matching runs off the event loop's thread and the loop answers a coroutine mid-classification (100 generic names × 300 funds); ≤ 1 LIKE compile per needle and ≤ 1 identifier_other dump per stored asset (counted, not timed); 300 extractions over 1 011 assets == search_asset_candidates (wildcard bond names, codes stored in either case, duplicate holders); exact ISIN/ticker hits in display-name order; X-R45 reverted: _load_latest_planner_fx_rows answers the latest stored row (a legacy 0, inf or 1E+14 on D2 over 2.5 on D1, as of D2 and later, and alone), _load_wac_fx_rows reads the exact key's stored row whatever its rate; X-R45b: build_planner_fx_quotes skips a latest saved rate of 0 or inf for the pair's previous valid one (finite, > 0), with one warning allocation.saved_fx_skipped about the used row's quote (params pair, skipped_date = the most recent skipped, used_date): 0 or inf on D2 over 2.5 on D1 (as of D2 and later) and a run of two on D2 and D3 (0 then inf, inf then 0; as of D3 and later) quoted from D1, never from the valid ERN/SZL and BBD/STN rates planted between; no valid rate before (inf alone, 0 then inf; guards: 0 alone, inf then 0) → the latest row's quote with no rate and allocation.saved_fx_invalid, no warning; guard: 1E+14 on D2, over 2.5 and alone, quoted as read back, no issue; allocation.saved_fx_skipped in PortfolioPlannerSourceIssueCode, not in PlannerIssueCode; guards: the latest usable rate wins (4, 1E-10, 99999999999999), a usable WAC rate on its exact date, convert_bulk (backward-fill anchor and window) and _first_rate_days_inside read 1E-10, 1.5, 99999999999999 and skip 0, 1E-11, -1.5, inf, 1E+14, 1E+19",
        # PURE: one private in-memory SQLite per test (create_all), disposed at teardown; no service replaced.
        isolation="pure",
    )
    add_test(
        cat,
        "bulk-writes-chunked",
        services_bulk_writes_chunked,
        name="Bulk Writes Chunked (MF-SEC9a)",
        desc="chunks(); upsert_rates_bulk / delete_rates_bulk / bulk_delete_prices at 500, 501 and ~1 500 OR terms with exact values and counts; fx/sync._stored_rates and change detection over 1 035 pairs; FX DELETE of 1 500 separate days 200; POST/DELETE /fx/currencies/rate and DELETE /assets/prices (ranges over every asset) > 10 000 → 422 bulk_too_many_items before any write, 10 000 pass; 500s and per-item errors never echo the SQL; barrier: one OR of 1 500 refused; delete_rates_bulk matches by bisection (≤ 4⌈log₂(D+1)⌉ counted comparisons per deletion, 2 000 × 2 000) and equals a brute-force scan on random requests (overlaps, end < start, missing pair, single days); MF-SEC9e bulk_delete_prices: a row in two ranges counted once, an asset in two items answers its total over both in each result, per-asset counts sum to total_deleted; empty request → empty response, DELETE /assets/prices 200; 2 000 ranges send ≤ ⌈intervals/500⌉+2 SELECTs and DELETEs (engine statement count, not 1 per range); brute-force reference on random overlapping requests; guards: inclusive bounds, end=start, adjacent and disjoint random ranges; guard: POST /assets/prices answers a service ValueError (the digits refusal) 400 with its own message",
        # PURE: one private in-memory SQLite per test (create_all), disposed at teardown; services, the FX provider lookup
        # and route loggers replaced by monkeypatch; the cap/failure cases hand the routes stand-in sessions.
        isolation="pure",
    )
    add_test(
        cat,
        "bulk-current-values",
        services_bulk_current_values,
        name="Bulk Current Values (project 76, C1+C2+C3+C3b+C4)",
        desc="The bulk current-price read of asset providers: C1 FACurrentValueRequest, supports_bulk_current / bulk_current_max_items / get_current_values_bulk with their class-definition guards, mockprov's bulk answer; C2 get_current_prices_bulk reading a bulk provider's group in one call (aligned expiry, group stamp, single-flight, rate limit, failure fallback, chunks); C3 the history refresh reads today's value through the same bulk group before the history (one call, shared with the live read, none for a past range, aligned expiry, refused read fails the refresh, unstorable value noted); C3b the midnight rule (the current quote never replaces a stored or fetched history point of a day before today, it only adds a missing one: yesterday's true close survives, a missing yesterday gets the quote, a resume keeps a close only the DB has); C4 a provider's minimum refresh interval of current values (current_min_refresh_seconds, core.current_cache_ttl and its fallbacks, the TTL of every cache writer and of the group stamp, the plan's call count of 2 per fake hour, a bulk provider refused once then served after the pause)",
        # PURE: schema and class-definition checks, mockprov called directly, and the service on a private SQLite file
        # swapped for the process engine, a private cache, pauses and group clock; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "reward-values",
        services_reward_values,
        name="Reward Values on Receipt (79 STK-4b)",
        desc="POST /assets/prices/reward-values and its reader: the close of that very day (never the day before or after) ÷ the quote base, rounded to the cost-basis column, in the price row's own currency; NO_PRICE_THAT_DAY for a gap or an unusable close, NO_HISTORY for an asset with no stored price or no such asset; request order, a repeated item answered twice; 1 001 items 422 bulk_too_many_items, 1 000 pass",
        # PURE: the reader on a private in-memory SQLite (create_all), the route through a fresh in-process app
        # (httpx.ASGITransport) whose session is that database; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "current-prices-bulk",
        services_current_prices_bulk,
        name="Current Prices Bulk (R13-SEC9)",
        desc="POST /prices/current: one fetch and one write-back per distinct id, the 2-min cache re-read after the provider slot, 1 000 ids, range_start (any day up to tomorrow, no floor: X5-6) and target_currency bounded by their parameters, the range change once per distinct id and in the target currency, the quotes standing when it fails; POST /prices/query and /current 500s never echo their error; MF-SEC9c: the DB fallbacks read after the live quotes, one grouped read (an unreadable latest close looked up alone), never two statements in flight on the session",
        # PURE: the service on a private in-memory SQLite (create_all), the provider a double behind core.configured_provider,
        # a private current-value cache, the route called directly or through a fresh in-process app (httpx.ASGITransport),
        # its service and live_range_changes replaced by recorders, all by monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "current-price-fetched-at",
        services_current_price_fetched_at,
        name="Current Price fetched_at (MF-FA)",
        desc="MF-FA: on the F.3 path close is written only when it differs numerically and fetched_at stamped only when open, high, low or close changes, so an unchanged quote leaves the price fingerprint (COUNT + MAX(fetched_at)) of the engine and of the report's L2 key alone; F.2 still creates and stamps; a db:last_known fallback on today's row writes nothing",
        # PURE: the service on a private SQLite file under tmp_path (create_all), a fresh session per poll; the live quote
        # is price_query._live_quote_item replaced by a double, the service's today and utcnow frozen, all by monkeypatch.
        isolation="pure",
    )
    add_test(
        cat,
        "data-mark",
        services_data_mark,
        name="Data Changed Mark (CLD-14)",
        desc="data_changed.json moves at the outermost commit of a counted change (ORM flush or session.execute statement) and at every start of a process that creates the app's async engine; not for a login, the startup steps of a later start of a managed instance, a backup create or pending command, the weekly profile read, a price refresh, a rollback or a statement that matches nothing; every table and column classified",
        # PURE: every database is a SQLite file of the test under tmp_path (create_all), the configured data directory
        # another folder of tmp_path, the providers the in-process mocks: no lane database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "fx-pairs-per-query",
        services_fx_pairs_per_query,
        name="FX Pairs per Query (R13-SEC9-2)",
        desc="convert_bulk and _first_rate_days_inside with 1 000 / 1 035 distinct pairs: every conversion answered, no OperationalError; barrier: one OR of that many is refused by SQLite",
        # PURE: one private in-memory SQLite per test (create_all), disposed at teardown.
        isolation="pure",
    )
    add_test(
        cat,
        "portfolio-allocation-source",
        services_portfolio_allocation_source,
        name="Portfolio Allocation Source",
        desc="Read-only exact planner facts, authorization boundaries, provenance and saved evidence",
        isolation="pure",
    )
    add_test(
        cat,
        "lots-analysis-pure",
        services_lots_analysis_pure,
        name="Lots Analysis Pure Builders",
        desc="SHORT lots, estimated_mode, price gaps, ADJUSTMENT cost basis, transfer scope, FX resolver, reference price and days at cost",
        # PURE: no database, server or network. The builders under test are sync methods that take all
        # of their inputs as arguments, so the service is built with db=None; the async cases stub
        # unit_rate_steps, and the reference-price and at-cost cases drive get_lots_analysis on loader
        # doubles and a session double, all in EUR, so no rate is asked and nothing reaches a database.
        # Kept out of the DB-backed lots units on purpose: folding it in would declass it to the
        # category default (write-scoped).
        isolation="pure",
    )
    add_test(
        cat,
        "asset-source-guards",
        services_asset_source_guards,
        name="Asset Source Guards",
        desc="bulk_upsert_prices OHLC policy (X-R78: a manual price whose only real bound lies on the wrong side of the close is refused ohlc_inconsistent, a provider's or the scheduler's keeps widening), X-R70: the refresh neither counts nor announces a candle the upsert refuses, X-R29: count_stored_prices (stored and manual rows of a range), close-only widening, identifier filters, event FX conversion; X-R65 (N83): a manual price after tomorrow refuses the whole upsert before any statement (DateOutOfRangeError: items per asset, count), a provider's is dropped, named and logged; one before 1900 is stored, the others stored; X-R71: a manual currency mismatch refuses the whole upsert after one SELECT of the assets' currencies, nothing written (PriceCurrencyMismatchError, no ValueError: items per asset at fault with expected, found first seen, ten dates at most; count every date; the 422 detail keeps ten items), the dates checked first, a provider's mismatch still a ValueError",
        # WRITE_GLOBAL: Asset, PriceHistory and AssetEvent carry no user_id, so the
        # assets this unit creates (one for the module, a second for one X-R65 test, twelve for one X-R71 test)
        # and every price/event row written against them are visible to all
        # concurrent tests. Rows are uniquely named and dropped in teardown, but the
        # tables themselves are shared surfaces.
        isolation="write-global",
    )
    add_test(
        cat,
        "asset-event-store",
        services_asset_event_store,
        name="Asset Event Store",
        desc="Manual events: type normalisation, all-or-nothing upsert with located errors, create mode, event_ids, delete scoped by asset, a SPLIT retype refused while a linked incoming adjustment has no cost (P-10)",
        # WRITE_GLOBAL: Asset and AssetEvent carry no user_id (nor do the AssetProviderAssignment,
        # Broker and Transaction written beside them), so the two assets this unit creates and
        # every event and transaction written against them are visible to all concurrent tests.
        # Rows are uniquely named and dropped in teardown, but the tables are shared surfaces.
        isolation="write-global",
    )
    add_test(
        cat,
        "asset-type-rules",
        services_asset_type_rules,
        name="Asset Type Rules",
        desc="Lane 65 B1: asset_type_family (every AssetType member has a family; ETF_* -> ETF, CROWDFUND_* -> CROWDFUND, any other its own), family_changed, classify_type_change (ETF -> ETF_STOCK ok; CROWDFUND_REAL_ESTATE -> ETF_STOCK and STOCK -> BOND warn; ETF -> INDEX warns without transactions and is blocked with them, with no warning on top; an INDEX already holding transactions is left alone), only INDEX forbids transactions; lane 80 B1b: asset_type_content is the frontend's PRIMARY_TYPE_MAP (parsed from assetTypes.ts), ETF_MONETARY, ETF and Unknown hold themselves",
        # PURE: functions over the enum, no session, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-profile-catalogue",
        services_asset_profile_catalogue,
        name="Asset Profile Catalogue",
        desc="Project 68 A1: CATALOGUE holds exactly the 37 voices of plan 3.6 in order (shape, sign, unit, groups, key figure, charted, volatile, choices, map keys; numeric shapes signed, choices only on choice voices, map keys only on maps, charted implies key figure); get_voice refuses an unknown key; normalize_value gives the stored form of every shape (number, percentage, amount, date, text, choice, country, currency, map, table), refuses floats, bools, NaN, huge exponents, wrong signs, loose dates, non-ISO codes, bad maps and overlapping coupon rows with ProfileValueError naming the voice; the form is deterministic (key order, rounding, thirds tie) and idempotent, also after a JSON round trip",
        # PURE: functions over the catalogue and in-memory values; no database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-profile-store",
        services_asset_profile_store,
        name="Asset Profile Store",
        desc="Project 68 A3: profile_today is the date in scheduler_timezone (UTC when not set or not a zone); current_rows is each voice's last row in (read_on, id) order; write_values writes only when the stored form differs from now whoever wrote either (spelling, map key order and rounding, a row with non-canonical JSON text: the same value), force_source writes the source's row unless now is that value from that source, None is a NULL row only over a value, writes of one call apply in order, one refused value or unknown voice raises ProfileValueError and writes nothing, read_on never before now's, user_id only on user rows, source_date stored, two connections writing the same new value make one row (write lock before the comparison); read_steps: one step per stretch, carry_back per voice, min per asset among the voices asked, nothing for no rows or a first row after end, one day without end, the last row of a day holds it, same value and source merge, keys None all voices, an unknown key refused, value_at and points_between on the steps; forget_updates: now and steps follow, all or nothing (ProfileUpdatesNotFound, ProfileUpdatesNewer), the count; recent_changes newest first 20 a page with total and the value before, the panel hides a volatile voice's source rows but those by hand and the first after one",
        # PURE: every database is a private SQLite file under tmp_path built with create_all (two engines on it for the
        # lock case); no session on the lane DB, no server; every day and moment passed in.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-coupon-calendar",
        services_asset_coupon_calendar,
        name="Asset Coupon Calendar",
        desc="PF-C2: coupon_calendars answers a list in the order asked (a calendar, the voices missing for a profile without maturity, Asset not found), reads the profile once for the whole list (the same number of statements for 1 bond and for 3), counts the rule the profile holds today (a rule changed by hand changes the next calendar, a read stores nothing, a fixed rate read after a past coupon still applies), a floating coupon takes its amount from the coupon_period_rate history inside its period (else a date only), reference decides the next payment and the days while today decides what is past, known_since per asset starts the coupons without an interest start date, a step-up schedule gives each coupon its step, a corrupt stored value is absent (amounts_missing, no exception)",
        # PURE: every database is a private SQLite file under tmp_path built with create_all; no session on the lane DB,
        # no server; every day passed in.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-profile-freshness",
        services_asset_profile_freshness,
        name="Asset Profile Freshness",
        desc="Project 68 D1d: a volatile voice's «now» is stale when its last confirmation is more than 30 days old (31 stale, 30 and 29 not); the confirmation is the confirmed moment of the source that wrote now, in the scheduler's zone, never before the row's read_on; by hand, a source without the voice, another source, an old state: the row's read_on; the now row is the last; TER and maps never answer; reaching_today only on a last step reaching today",
        # PURE: every database is a private SQLite file under tmp_path built with create_all; every day passed in.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-profile-from",
        services_asset_profile_from,
        name="Asset Profile From",
        desc="Project 68 B5b: a profile value {from: code} (optionally seen) on patch_assets_bulk / create_assets_bulk takes that enricher's value of the asset's binding after the item: from the enricher_read cache when it holds the voice (no call), else read now (fills the cache; a cached read of other voices does not answer); the row in the source's name (user_id NULL, the read's source_date), forced over the same value from another source, none when now is that value from that source; the binding the same item sets is used, a code it removes refused; profileValueInvalid on profile.<voice>, whole batch refused, dry run the same: code not bound, enricher not installed, no value for the voice, not found, error, raise, keys other than from/seen; seen in stored form: profileSourceChanged warning {voice, seen, now} only when different, the value read now saved; dry run same warning, nothing written; POST: from with the item's enrichers, a refused one fails its item",
        # PURE: every database is a private SQLite file under tmp_path built with create_all; the synthetic enrichers are
        # registered in the process's own EnricherRegistry (removed at teardown with their claims) and the process-wide
        # enricher_read cache is cleared around each test; no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-profile-merge",
        services_asset_profile_merge,
        name="Asset Profile Merge",
        desc="Project 68 A5: merge_assets moves to the target every voice the source holds now with a non-empty value and the target has no row of, whole, by changing only asset_id (same row ids, read_on, source, user_id, source_date, created_at, NULL rows of its history included), seen by current_rows and read_steps of the target; a voice both hold keeps the target's rows only, a voice empty now on the source is not moved, a voice the target emptied on purpose stays the target's and empty (no mixing of histories); the source's asset_enrichers row deleted, the target's unchanged (or still none); dry_run moves and deletes nothing; no profile or enrichers row points at the source afterwards; delete_assets_bulk deletes the asset's profile rows and enrichers row and leaves another asset's (guard: ON DELETE CASCADE)",
        # PURE: every database is a private SQLite file under tmp_path built with create_all; no session on the lane DB,
        # no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-profile-since",
        services_asset_profile_since,
        name="Asset Profile Since",
        desc="Project PF PF-M1: profile_since (voice -> the day a value written by hand is true from) on patch_assets_bulk / create_assets_bulk: the row born on that day, in the user's name, inside the history (read_steps), and now does not move; the value already in force that day writes nothing and the item succeeds; today or no day is a value as before; profileSinceInvalid on profile_since.<voice> with params {voice, reason: future | no_value | from_source} refuses the whole batch, the dry run included, and nothing is written (the valid item before it either); the future is the scheduler's calendar (the boundary both sides); POST: a refused item fails and creates no asset",
        # PURE: every database is a private SQLite file under tmp_path built with create_all; the scheduler's today is read
        # from the same function the code uses; no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "asset-digit-limits",
        services_asset_digit_limits,
        name="Asset Digit Limits",
        desc="C-97a: a manual price whose open/high/low/close exceeds 12 decimals or 15 significant digits refused (ValueError naming the asset, the maximum and the dates) before anything of the call is written, for every asset and every chunk; the 'clear' marker (N92), trailing zeros and values at the limits accepted; a provider price truncated (12 decimals, 15 significant digits, ROUND_DOWN) and stored; a manual event beyond 6 decimals or 15 significant digits refused with EVENT_TOO_MANY_DIGITS (HTTP 400), nothing written; what fits read back exactly and in today's form",
        # WRITE-SCOPED, the category default, as asset-source: every row is this unit's own -- two assets
        # created under a unique name, and only their prices and events, written, read and wiped by asset id.
        # Nothing here counts or reads a row it did not write.
    )
    add_test(
        cat,
        "current-price-storable",
        services_current_price_storable,
        name="Current Price Storable",
        desc="X-R40 + W-B62: a current quote no price column keeps (storable_price None: 1E+50000000, 1E+60, 1E-13, a float inf) never served nor cached -- the item falls back to the latest stored close that reads a number (db:last_known) or to an error, the next call asks the provider again -- and its refusal logged once per (asset, provider, value), never at every poll; a valid quote served and cached as the database keeps it (65432.1234567890999 -> 65432.123456789), one that already fits served in its own form; a refresh leaves out of changed_points a date no column keeps, and neither caches nor stores nor announces an unstorable current value, while it caches a valid one as stored; the database fallback passes over a close that reads None and never raises; N92: a provider's day with a close not above 0 or a negative open, high, low or volume discarded before the upsert, named in the result (PARTIAL; FAILED when every day is) and logged, a zero open or volume kept; a current value not above 0 refused as an unstorable one, named as written",
        # WRITE-SCOPED, the category default, as asset-digit-limits: every row is this unit's own -- two assets
        # created under a unique name, and only their prices, events and provider assignment, written, read and
        # wiped by asset id. The provider codes are unique per test, so the current-value cache entries and the
        # log-once keys are the test's own; the cache's set is patched for one test only (monkeypatch).
        # Nothing here counts or reads a row it did not write.
    )
    add_test(
        cat,
        "test-only-providers",
        services_test_only_providers,
        name="Test-Only Providers",
        desc="X-R44: outside test mode (LIBREFOLIO_TEST_MODE off, simulated in process) a plugin flagged test_only — mockprov, MOCKFX, MOCKFX_FAIL — is found by no registry lookup or list, configured by no runtime, and an assignment or probe naming it is refused as an unknown provider; in test mode, for real providers (yfinance, justetf, ECB) and for a family without the flag (signals) nothing changes. X-R44c: only an asset or an FX plugin may be flagged test_only (the BRIM, signal, risk and tool registries have doors that do not withhold one), read over every registry the application defines, and the check proven to report a flagged class elsewhere",
        # PURE: nothing is written; production is simulated with monkeypatch inside a block, and the settings step
        # (configure_instance) is replaced by a recorder, so no database, server or network is touched. The X-R44c guard
        # loads every plugin family in process (heavier than the rest, as other services suites do).
    )
    add_test(
        cat,
        "market-data-wipe-keeps-splits",
        services_market_data_wipe_keeps_splits,
        name="Market Data Wipe Keeps Splits",
        desc="N68 (X5-3, policy A): the currency PATCH (the market-data wipe route is gone) deletes the prices and every NON-SPLIT event (manual and provider), set asset_event_id to NULL on the transactions linked to those, and keep every SPLIT event, manual or provider, with the transactions linked to it (a costless incoming ADJUSTMENT stays linked and costless); never a refusal for it (X-R48's MARKET_DATA_SPLIT_ADJUSTMENTS_WITHOUT_COST and the token CURRENCY_CHANGE_BLOCKED_BY_MARKET_DATA are gone). Answer and summary keys: prices, events_manual, events_provider (non-split), splits_kept, linked_tx, oldest, newest, dry_run",
        # WRITE-SCOPED, the category default: every row is this unit's own (assets, brokers, users and accesses under a
        # unique marker), wiped by asset and broker id; the route runs in process on an app of the call's own.
    )
    add_test(
        cat,
        "routes-generic-500",
        services_routes_generic_500,
        name="Routes Generic 500",
        desc="X-R74 (R13-SEC9-3's rule): every failure path of the asset and FX routes that answered 500 with the error's text (26 sites in assets/providers, crud, events, market_data and fx/providers, currencies) answers a fixed message naming no error, the error logged with its exception; the authored 400/404/409/502 refusals unchanged",
        # PURE: the route functions are called in process, their services replaced through monkeypatch and their sessions
        # by doubles that raise; nothing reaches the database, the lane server or the network.
    )
    add_test(
        cat,
        "provider-wipe-split-guard",
        services_provider_wipe_split_guard,
        name="Provider Wipe Split Guard",
        desc="X-R49: POST /assets/provider refused before any write of the request with PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST (409) when an item would wipe the events a parametric provider generated (new params of the plan, or leaving it for another provider) while a SPLIT among them has linked incoming ADJUSTMENTs without a purchase cost; details name the item (asset_id, item_index) and each such SPLIT with the caller's visible transaction_ids and hidden_transactions_count (none named without a caller), the message the totals only; the items before the refused one are not written either. With a cost (0 included), a manual SPLIT, the same params, an online provider's params change or a new assignment the save is as before",
        # WRITE-SCOPED, the category default: four assets, three assignments, two users and two brokers under a unique
        # marker; each test restores the assignments by id and wipes by asset and broker id.
    )
    add_test(
        cat,
        "provider-removal-link-guard",
        services_provider_removal_link_guard,
        name="Provider Removal Link Guard",
        desc="X-R69 (was X-R62): DELETE /assets/provider unlinks (asset_event_id NULL) every transaction linked to an event the removed assignment generated, whoever owns the broker, then deletes the assignment with its events (CASCADE); prices and manual events (and their links) are kept. The one refusal left is X-R49's: PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST (409) while a generated SPLIT has linked incoming ADJUSTMENTs without a purchase cost; details name the asset (asset_id, item_index: its first position) and each such SPLIT with the caller's visible transaction_ids and hidden_transactions_count (none named without a caller), the message gives no id; the assets before the blocked one are not removed either. A link made between the unlinking and the delete is rolled back and answered PROVIDER_REMOVAL_CONFLICT (409, empty params, no SQL text). No linked transaction, a manual event, an asset without an assignment or an empty request: as before",
        # WRITE-SCOPED, the category default: three inactive assets (no lane scheduler refreshes them), two users and two
        # brokers under a unique marker, dated 1984; each test writes its own assignments and wipes by asset and broker id.
    )
    add_test(
        cat,
        "provider-change-impact",
        services_provider_change_impact,
        name="Provider Change Impact",
        desc="X-R69 / C-65a: POST /assets/provider/impact (AssetSourceManager.provider_change_impact), the dry run of «cambia» and «togli», writes nothing. Per assignment item: reason none | params_changed | provider_changed exactly when the save would wipe (a parametric provider with other params, or leaving one), with prices_deleted (all the asset's), events_deleted (the stored assignment's, manual events excluded), transactions_unlinked (visible or hidden, counted, never named) and blocking_splits (costless-adjustment SPLITs as the caller may see them); none and zeros for a market -> market change, the same code and params or an asset without an assignment. Per removal: provider_removed (else none), prices_deleted 0, the rest as above. Results in order (assignments, then removals). Parity: the numbers equal what the real save or removal then deletes and unlinks, and a blocking SPLIT is the refusal it answers. Route: 200, 401 without a user, 422 for junk (unknown keys included), a missing list defaults to empty",
        # WRITE-SCOPED, the category default: three inactive assets (no lane scheduler refreshes them), two users and two
        # brokers under a unique marker, dated 1983; each test writes its own assignments and wipes by asset and broker id.
    )
    add_test(
        cat,
        "event-split-ratio",
        services_event_split_ratio,
        name="Event Split Ratio",
        desc="X-R47: a manual SPLIT whose ratio is not valid (0, -2, -0.000001) refused with EVENT_INVALID_SPLIT_RATIO before anything of the request is written -- new (upsert or create), upserted on the key of a stored SPLIT, edited by id, or turned into a SPLIT by an edit -- its details naming the item and every offending event (event_index, date, type), HTTP 400 with each ratio as sent; a provider's SPLIT with an invalid ratio dropped by _upsert_asset_events (a stored SPLIT on its key kept), the other events written, one warning naming it and the asset; valid ratios (2, 0.5, 1.5, 0.000001) accepted manual in every way or from a provider, other event types of 0 and a SPLIT edited into a DIVIDEND of 0 accepted. R13-SEC7: given the caller (current_user_id, which POST /assets/events passes), the P-10 refusal EVENT_SPLIT_ADJUSTMENTS_WITHOUT_COST lists only the costless adjustments on a broker the caller holds an access to and counts the others in hidden_transactions_count, the message unchanged, nothing written; X-R47b: without a caller it names none and counts them all (fail closed). The split predicate financial_math.splits.is_split_event_type (rule d of the layer boundaries): the member and text reading SPLIT in any case, blanks around ignored, are a split; anything else, None and non-text included, is not, and it never raises",
        # WRITE-SCOPED, the category default, as asset-digit-limits: every row is this unit's own -- two assets
        # created under a unique name, the first assigned to a provider code of the unit's own that no provider has,
        # two users and two brokers under the same marker with one access each, and only the events of those assets
        # and the transactions on those brokers, written, read and wiped by asset and broker id; the log capture is the
        # test's own (structlog's testing capture, proved live by a barrier event); the route runs in process on an app
        # of the call's own, get_current_user overridden there and never on the shared app. Nothing here counts or
        # reads a row it did not write.
    )
    add_test(cat, "portfolio-engine", services_portfolio_engine_vnext, name="Portfolio Engine vNext", desc="Inline WAC, last_buy_price, 3-pool, position states, accumulators, one replay from the first movement")
    add_test(cat, "asset-sync-counts", services_asset_sync_counts, name="Asset Sync Counts", desc="Asset sync count tracking")
    add_test(cat, "brim-versioning", services_brim_versioning, name="BRIM Versioning", desc="Provider version detection and compatibility")
    add_test(
        cat,
        "scheduler-state",
        services_scheduler_state,
        name="Scheduler State",
        desc="Load/save/atomic write, corrupt/partial JSON recovery; the fields of lot Z7b (last_items_deferred, retry_at, consecutive_failures, next_attempt_at) saved, defaulted in an older file, a newer file's unknown keys ignored",
    )
    add_test(cat, "scheduler-settings", services_scheduler_settings, name="Scheduler Settings", desc="_parse_times, _parse_days pure functions")
    add_test(cat, "scheduler-due", services_scheduler_due, name="Scheduler Due-Check", desc="due_current_price + due_history_sync edge cases; a missed slot of a configured day in the last 7 days is due once a run exists (D-Z3-1)")
    add_test(cat, "scheduler-leader", services_scheduler_leader, name="Scheduler Leader Election", desc="Mock psutil, multi-worker, Docker PID1, --reload, exception safe")
    add_test(
        cat,
        "scheduler-run-lock",
        services_scheduler_run_lock,
        name="Scheduler Lock Across Processes",
        desc="Z-11 (N71), run_lock.py: scheduler_run_lock(path) waits while another process holds the lock (each attempt LOCK_EX | LOCK_NB in a thread, POLL_SECONDS apart) and runs the block once it lets go or is SIGKILLed; a cancelled wait goes through, never runs the block, and leaves no descriptor nor lock, an attempt in flight that took it included; released on an exception (another process takes it at once); the file created 0o600 with its folder and never deleted; a symbolic link refused at once with OSError, nothing behind it created or locked; open/flock/close never on the event loop's thread; LOCK_FILE_NAME .scheduler.lock, POLL_SECONDS 0.2, cross_process_lock_available() with fcntl (false with fcntl None or not importable), run_lock_path() the data directory's, read at the call; Z-26 (N79): LOCK_WAIT_SECONDS 600.0, SchedulerRunLockTimeout (a TimeoutError), scheduler_run_lock(path=None, *, deadline=None): with a deadline, after an attempt refused at or past it SchedulerRunLockTimeout (no attempt in flight, its descriptor closed, the block never run, the holder untouched), else the next attempt min(POLL_SECONDS, time left) later; an attempt in flight across the deadline awaited, none after it; a free lock taken even with the deadline past",
        # PURE: no DB, no server, no lane port, no network. Every lock file lives under the test's tmp_path, and an autouse
        # fixture points the data directory (LIBREFOLIO_TEST_DATA_DIR) there too, for the test and its children: no
        # .scheduler.lock reaches the lane's. The other processes are real child interpreters the test starts (a holder of the
        # lock, a one-shot probe), coordinated by files under tmp_path against deadlines of their own; each holder gives up
        # by itself, and every child is killed and reaped in a finally.
        isolation="pure",
    )
    add_test(
        cat,
        "scheduler-multiprocess",
        services_scheduler_multiprocess,
        name="Scheduler Across Two Processes",
        desc="Z-11 (N71): two real processes call run_due_jobs('wake') at once on one data directory, both jobs due and am_i_leader answering yes: each job runs once across the two, in the process that took the lock first (both ok), the other finds both not_due; neither reports not_leader, neither asks am_i_leader; the state file holds each last_run_at written once, the second process loaded it inside the lock; the lock file is the data directory's .scheduler.lock",
        # PURE: no DB, no server, no lane port, no network. The two processes are child interpreters the test starts, their
        # LIBREFOLIO_DATA_DIR a folder of tmp_path (test mode off, no switch nor coverage variable inherited): the state file
        # and the lock file are real, both under tmp_path. Settings, jobs and the leader are patched in each child's memory;
        # both are killed and reaped in a finally.
        isolation="pure",
    )
    add_test(cat, "scheduler-loop", services_scheduler_loop, name="Scheduler Loop Integration", desc="due_* + state roundtrip, no real loop")
    add_test(
        cat,
        "scheduler-catchup",
        services_scheduler_catchup,
        name="Scheduler Catch-up and Lock",
        desc="run_due_jobs: an unknown reason refused before anything; busy 'scheduler' from start to end (settle and lock wait included, also on an exception or a cancellation); return/wake settle the clock before the due checks and before the lock; one asyncio.Lock per event loop (no overlap, the second run loads what the first saved, two loops in a row); under the lock disabled, blocked, setting off, in order, without loading the state; with fcntl the lock across processes (Z-11, N71) entered after the setting, the leader never asked, the state and the clock read inside it, a lock that cannot be taken raising before the state loads; without fcntl the leader instead (not_leader); the lock or am_i_leader, load_state and save_state off the loop; one now for both due checks; jobs in order, each saved, outcomes copied from JobState; a job or a save raising is an error outcome by class name only, logged, the next job runs; report status ok/partial/error; blocked runs nothing, then the missed slot is caught up (D-Z3-4, D-Z3-1). scheduler_loop: disabled registers nothing; listener scheduler-catch-up at 60 s; startup after the first delay or a nudge; tick or return; a nudge from any thread; two nudges, one run; a failing run logged; shutdown ends it and removes the listener; Z-26 (N79): LOCK_WAIT_SECONDS and SchedulerRunLockTimeout imported by name from run_lock; one deadline, time_module.monotonic() + LOCK_WAIT_SECONDS fixed after the settle, bounds the wait for the asyncio.Lock then scheduler_run_lock(deadline=…); either wait reaching it gives up: not_leader with no job, the state neither loaded nor saved, one WARNING (reason, lock process|data_dir, waited_s, limit_s), the span ended, a catch-up's PRICE_REFRESH finished, the lock free for the next run; the run holding the locks untouched, its jobs never bounded; without fcntl only the process's lock",
        # PURE: no DB, no server, no lane port, no network. Every collaborator of run_due_jobs (switches, leader, settings, state
        # store, jobs, due functions, utc_now, settle_clock) is a fake set with monkeypatch; the process's ACTIVITY is replaced
        # only through monkeypatch by an Activity on a fake clock. The loop runs as a task of the test's own event loop, against
        # a recorder in place of run_due_jobs, and is stopped and awaited within a deadline; its worker threads are asyncio's.
        # The Z-26 cases also replace PRICE_REFRESH by a counting tracker and, in one case, scheduler.time_module by a fake
        # monotonic clock, through monkeypatch only; two cases wait out a LOCK_WAIT_SECONDS lowered to 1 s or less on the
        # real clock.
        isolation="pure",
    )
    add_test(
        cat,
        "scheduler-backoff",
        services_scheduler_backoff,
        name="Scheduler Retry and Backoff",
        desc="Lot Z7b. Due rules first: next_attempt_at ahead holds a job back (even past its retry_at or an overdue round), else retry_at reached makes it due before its regular round (a history sync deferred at 23:00 retries at 23:0x), else today's rule; unreadable timestamps absent. run_due_jobs: a job that raises keeps its previous JobState (last_run_at too) with consecutive_failures+1, next_attempt_at now+backoff, error by class name, saved and logged; a save that raises after the job records it on the job's fresh JobState; backoff 60 s doubling, capped at 1 h for history and at the price frequency for the price; each job its own; a run that ends resets. JobOutcome items_deferred and retry_at: copied, next attempt of a failure, pending time of a job not due, whatever the reason",
        # PURE: no DB, no server, no lane port, no network. The due functions are called as they are; for run_due_jobs every
        # other collaborator (switches, leader, settings, state store, jobs, utc_now, settle_clock) is a fake set with
        # monkeypatch, the state store in memory, and the process's ACTIVITY is replaced only through monkeypatch by an
        # Activity on a fake clock. Nothing sleeps: every moment is a fake wall clock's.
        isolation="pure",
    )
    add_test(
        cat,
        "scheduler-price-refresh",
        services_scheduler_price_refresh,
        name="Scheduler Price Refresh",
        desc="Lot Z5, «Aggiornamento prezzi…» (N-Z5-1…5). PriceRefreshTracker on an injected clock: idle (all None, not refreshed, no header); announce(reason) idle → starting with reason and since, first reason and since kept while pending; tick or unknown reasons refused for announce and run_started, nothing counted; run_started counts overlapping runs, run_finished ends the catch-up with the last one (no-op without a counted run): last_finished_at and last_refreshed (a job with items_ok > 0) only if a job finished while pending, else kept; a cancelled job (None) ran, not refreshed; a job while idle invisible; running with the current job (a tick's job at once on an announced return), starting without; header_value; reset forgets the count and the job. run_due_jobs: catch-up reasons run_started before the settle and run_finished in a finally (raise, cancel), a tick never; job_started/job_finished around each job. scheduler_loop: startup announced, X-LibreFolio-Price-Refresh registered on current_activity(), the return listener announces on the request's thread, removed and reset at the end; the answers through ActivityMiddleware say starting, running, then nothing",
        # PURE: no DB, no server, no lane port, no network. Every collaborator of run_due_jobs past PRICE_REFRESH (switches,
        # leader, settings, state store, due functions, jobs, settle_clock) is a fake set with monkeypatch; the process's
        # PRICE_REFRESH is reset before and after each test, and its ACTIVITY replaced only through monkeypatch by an
        # Activity on a fake clock. The loop runs as a task of the test's own event loop and is stopped and awaited within
        # a deadline; the FastAPI app of the header case is served in this process by httpx.ASGITransport (no socket).
        isolation="pure",
    )
    add_test(
        cat,
        "scheduler-profile-read",
        services_scheduler_profile_read,
        name="Scheduler Profile Read",
        desc="Project 68 B6: run_profile_read reads the active assets with a non-empty enricher config only; a regular round starts a round (round_started_at), refresh_assets(hold_deferred=True), counts assets ok / err / deferred (a RATE_LIMITED read), retry_at now + the shortest pause, or 15 minutes when no refused read gave one (B6c); the retry round (retry_at come) reads only what was not read since the round's start (plugin not called, cached values still merged), hold_deferred=False, never sets retry_at again, keeps round_started_at; a regular round after it reads everything; one log entry per run that validates as SchedulerLogEntry; the consultant's two cases (held in round one, written from the first in round two; refused again, written from the second); refresh_assets(hold_deferred) holds only the voices the refused enricher declares for the asset's type whose winner comes after it",
        # PURE: every database is a private SQLite file under tmp_path built with create_all, reached by the job through
        # jobs.get_async_engine / refresh.get_async_engine replaced for the test (a barrier checks the entry names only the
        # file's assets); the job log is under tmp_path; synthetic enrichers registered in the process's own
        # EnricherRegistry (removed at teardown) and the process-wide enricher_read cache cleared around each test; no
        # server, no network, no sleep.
        isolation="pure",
    )
    add_test(
        cat,
        "scheduler-jobs",
        services_scheduler_jobs,
        name="Scheduler Job Bodies",
        desc="_classify_job_status, run_current_price_refresh, run_history_sync (bulk calls doubled); lot Z7b: RATE_LIMITED items deferred whatever their status or value, retry_at at the shortest pause, a run that ends resets the failure backoff, deferred marks and counters in the job log",
        # READ, not write-global: the three bulk entry points that rewrite prices for
        # every active asset and every FX route are replaced by doubles, so only the
        # two SELECTs reach the shared DB. The job log is redirected to a per-test
        # sandbox dir, and jobs.py mutates the SchedulerState object it is handed
        # without ever calling save_state(), so nothing global is written.
        isolation="read",
    )
    add_test(
        cat,
        "scheduler-last-fx-dates",
        services_scheduler_last_fx_dates,
        name="Scheduler Last FX Dates (X-R45 reverted)",
        desc="jobs._last_fx_dates, the real one on the lane database, after the X-R45 revert: a usable rate on D1 and a legacy 0, inf or 1E+14 on D2 answer D2 for both slugs of the pair, and the history sync (horizon a week) starts the day after D2, so D2 is not fetched again; a pair whose only rate is a legacy one answers that rate's date; guard: a usable latest rate (2, 1E-10, 99999999999999) answers D2",
        # WRITE_SCOPED: each test writes rows of its own pair XQD/XQE (used by no other test, checked free before writing)
        # with raw SQL in its own session and never commits: the session rolls them back, no other connection sees them.
        isolation="write-scoped",
    )
    add_test(cat, "config-misc", services_config_misc, name="Config Helpers", desc="get_data_dir test-mode/env-override branches, LIBREFOLIO_PROFILE validation")
    add_test(cat, "config-package", services_config_package, name="Config Package", desc="Env vars read only in backend/app/config/, section accessors keep their semantics", isolation="pure")
    add_test(cat, "config-secrets", services_config_secrets, name="Config Secrets", desc="NAME / NAME_FILE secrets: precedence, file rules and errors, secrets set twice", isolation="pure")
    add_test(cat, "config-instance-key", services_config_instance_key, name="Instance Key", desc="HKDF-SHA256 (RFC 5869), key sources, first-use generation 0700/0600, never replaced, race between processes", isolation="pure")
    add_test(cat, "config-audit", services_config_audit, name="Configuration Checks", desc="Startup configuration checks: states, no secret in results, startup stops on a broken configured secret", isolation="pure")
    add_test(
        cat,
        "stored-currencies",
        services_stored_currencies,
        name="Stored Currencies",
        desc="E-19a: stored currency codes that are not ISO 4217 codes in 14 places, read-only; the startup warning and the CLI listing",
        # PURE: each test builds its own SQLite file under tmp_path (and one subprocess reads it); never the lane's database.
        isolation="pure",
    )
    add_test(
        cat,
        "plugin-secrets-check",
        services_plugin_secrets_check,
        name="Plugin Secrets Check",
        desc="H-15: platform.plugin_secrets ok without unreadable system secret, else error with detail {count: system} only, the user count nowhere; at startup ok logs nothing, not ok logged at its severity, an exception of the status one warning naming its class, never raising; on a private DB without stored secret nothing logged and no key file generated",
        # The status is a stub on an engine never opened, or the real one on a private SQLite file under tmp_path put in
        # place of get_async_engine; the data directory in tmp_path, the key variables removed by monkeypatch. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(cat, "config-env-example", services_config_env_example, name=".env.example Guard", desc="Every variable read is documented in .env.example; uncommented lines unchanged", isolation="pure")
    add_test(cat, "config-brim", services_config_brim, name="Config BRIM", desc="LIBREFOLIO_BRIM_PREWARM (N56): unset or blank follows the test mode; 1/true/yes/on, 0/false/no/off in any case, stripped; else a BrimConfigError naming it; read at each call", isolation="pure")
    add_test(
        cat,
        "profile-defaults",
        services_profile_defaults,
        name="Profile Defaults",
        desc="D5/F27: PROFILE_DEFAULTS has one entry per profile LIBREFOLIO_PROFILE accepts; selfhosted lists nothing, managed lists RISK_SIMULATION_IDLE_TIMEOUT_SECONDS and RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS at 60.0, LIBREFOLIO_FRAME_PROTECTION and LIBREFOLIO_CSP_REPORT_ONLY True (two booleans; frame protection is on in the code too) and an empty LIBREFOLIO_FRAME_ANCESTORS; managed gives its value to every field nobody set, a value set in the environment or in .env wins (600 the code default, 0, false) and the other fields keep theirs; selfhosted, unset or explicit, keeps the code default of every field any profile lists (parametrised over the union of the tables); every entry a Settings field with a code default and a value valid in strict mode; MANAGED and ' Managed ' read as managed; H-17: ENVIRONMENT_PROFILE_DEFAULTS has one entry per profile, selfhosted empty, managed equal to the decided table with exact types (LIBREFOLIO_BACKUP_MAX_UPLOAD_MB 500), no Settings field among its keys, every key read by a section module and documented in .env.example; profile_default() gives the fallback itself under selfhosted and the table's value under managed, the profile read at each call; H-27: an entry not of the very type of the reader's literal fallback raises ProfileDefaultError (a TypeError naming the variable, the profile, both types and the table), None for the upload limit stops backup_max_upload_mb(), and the sources' profile_default(NAME, literal) calls are checked against every profile's entries; H-37 (E, R13-SEC7): under any profile but selfhosted a variable the profile does not list raises ProfileDefaultError instead of the self-hosted fallback (fail closed), the upload limit's managed entry removed stops its reader while selfhosted keeps 0, every call's variable is listed by every profile but selfhosted (guard and self-test), and an entry equal to its reader's own default is fine",
        # Settings built from the environment alone (_env_file=None), the variables set and removed by monkeypatch; the
        # .env case writes its own file under tmp_path and turns test mode off for that call. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "request-float-inputs",
        services_request_float_inputs,
        name="Request Float Inputs",
        desc="H-32: every float a request can carry (body, nested model, query, path, header, cookie) refuses inf, -inf, NaN and 1E+400 in its schema; barriers on the number of routes walked",
        # The app is imported, never served: its routes are walked with iter_route_contexts and each float judged with a
        # TypeAdapter. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "response-validation",
        services_response_validation,
        name="Response Validation",
        desc="H-33: a response that breaks its response_model is logged with its route, endpoint, error types and locations, never its content, and answered 500 as every platform 5xx (H-60: JSON with request_id and error_type)",
        # Fresh FastAPI apps in process, and the real app's handler table; logs captured with structlog. No DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "server-errors",
        services_server_errors,
        name="Request Id and Server Errors",
        desc="H-60: X-Request-Id on every answer and request_id in every line of the request; 4xx as FastAPI; a 5xx with request_id and error_type, its cause logged once (error with traceback, warning without a cause, nothing when the route logged it); the unhandled 500 as JSON, logged once and re-raised; H-33's 500 as JSON; no request secret in an answer or a line; client_log_level follows LOG_LEVEL; H-60r: requests failing on one shared exception (a shared build, one object raised twice) each leave their id in the log, the traceback once, the later ones a short warning pointing to the first",
        # PURE: fresh FastAPI apps in process; the real app for its handler table, its stack and D4, its session on an
        # in-memory SQLite built with create_all; the activity record monkeypatched per request. No lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "hosting-panel-access",
        services_hosting_panel_access,
        name="Hosting Panel Access",
        desc="H-61 L1: LIBREFOLIO_PANEL_STATUS_TOKEN read as the backup and wake tokens are; panel_access(scope) for backup, wake and status: off 404 without a line, unusable 503 with the scope's code, Bearer only, constant-time compare, missing or different 401 with the scope's code, a token never opens another scope; 20 refused credentials per address in 10 minutes across scopes then 429 panel_too_many_attempts with Retry-After, none behind an untrusted proxy; one line per call, never a secret, a header, the query or the address",
        # PURE: fresh FastAPI apps in process, tokens through monkeypatch, the limiter replaced by one on a fake clock. No DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "hosting-panel-tickets",
        services_hosting_panel_tickets,
        name="Hosting Panel Tickets",
        desc="H-61 L2: LIBREFOLIO_PANEL_PUBLIC_KEYS (kid:key, 1 to 4 entries, no _FILE, the entry named by position, never a key), LIBREFOLIO_PANEL_CLOCK_SKEW_SECONDS (0 to 300, default 60), the audience as the canonical origin of LIBREFOLIO_PUBLIC_URL; verify_ticket per scope: unverifiable (alg none, HS256 with the public key, typ, signature, over 2048 bytes) without a code, unknown kid, expired, not yet valid at the tolerance edges, lifetime 300/301, wrong or missing audience, wrong scope, jti rule, missing claims, the first defect wins",
        # PURE: keys from fixed seeds, tickets signed with PyJWT, now fixed in 2033, variables through monkeypatch. No DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "hosting-panel-registry",
        services_hosting_panel_registry,
        name="Hosting Panel Ticket Registry",
        desc="H-61 L2: DATA_DIR/panel_tickets.sqlite3, a jti accepted once in one process, after a module reload and in a new process; threads and spawned processes released together, exactly one accepted; pruning at the tolerance edges; an unusable file raises, is left as it was, and gives the scope's 503 through panel_access; created on first use with mode 0600, outside every archived entry, in the data directory of the moment",
        # PURE: a data directory of its own under tmp_path per test, fixed clocks, barriers; spawned processes on the same file. No lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "hosting-panel-access-tickets",
        services_hosting_panel_access_tickets,
        name="Hosting Panel Access with Tickets",
        desc="H-61 L2 in panel_access: the keys alone turn a scope on, token and keys together (beta), two keys, the canonical audience; each signed refusal its panel_ticket_* code with a Bearer challenge, never counted, Retry-After 5 when not yet valid; unverifiable tickets the scope's 401, counted; replay; registry out of reach 503; 20 refusals that prove nothing close the address, signed refusals never do; no ticket or Authorization in any answer or line; check_hosting_panel error, ok and the managed coexisting warning",
        # PURE: fresh FastAPI apps in process, keys from fixed seeds, the registry under tmp_path, the limiter on a fake clock. No lane DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "hosting-panel-vectors",
        services_hosting_panel_vectors,
        name="Hosting Panel Ticket Test Vectors",
        desc="H-61 L2: the ticket vectors fixture (backend/test_scripts/fixtures/hosting_panel/ticket_vectors.json): the seed derives the public key and LIBREFOLIO_PANEL_PUBLIC_KEYS, the ticket is the header and payload signed by it (byte for byte), each verdict row is what verify_ticket answers through the real readers, and the rows cover both tolerance edges, the wrong scope and the wrong audience",
        # PURE: reads one fixture file from the repository; variables through monkeypatch; no clock, DB or server.
        isolation="pure",
    )
    add_test(
        cat,
        "panel-metrics-service",
        services_panel_metrics,
        name="Hosting Panel Metrics Service",
        desc="CL-M1 (security): collect_panel_metrics and PanelMetricsResponse (17 required keys, extra forbidden, config_warnings items = check_id + severity): the figures of an instance the test made (counts of brokers, transactions, assets; the sorted distinct providers; the database file with its wal, uploads recursive with no link followed, the disk of the data directory, in MiB to a tenth; backups_mb: the kept backups without backups/.jobs; data_bytes: the exact bytes the storage limit compares, null with no database; the job log: last ok of current_price / history_sync by ts and never partial or error, the errors of the price jobs and the failed jobs of any kind over 24 h with the 23h59 / 24h01 edges, offsets of the ts, a damaged log, an empty one = None, 0, 0); the Security tab's checks that are not ok in its order, never their detail; each of the nine measures raising alone nulls its keys only and is logged once with its traceback; a failed flush or an OperationalError does not poison the session for the next measure; no name, email, path or secret in the JSON; a metrics call is not user activity",
        # PURE: a data directory of its own under tmp_path (job log, database file, uploads), an in-memory database the test owns entirely, shutil.disk_usage stood in for. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "pdf-fonts",
        services_pdf_fonts,
        name="PDF Fonts",
        desc="H-55: the CJK fonts of the PDF viewer served by the instance: the list of 26 files with their sha256 (pdf_font_hashes.json), only exact names of it; fetched once from the fixed source, checked before writing, renamed atomically into the cache folder outside the data directory (CLD-3b: <cache>/pdf-fonts, 0700), one fetch per file under concurrency, the copies of DATA_DIR/cache/pdf-fonts an earlier version kept removed once (bytes freed logged, nothing through a link), a wrong size fetched again; a wrong hash thrown away and logged (502 pdf_font_mismatch), the source unreachable (503 pdf_font_unavailable); the route needs a session, answers font/otf private immutable, runs off the event loop, and stays out of the OpenAPI schema",
        # PURE: a data directory of its own under tmp_path, the network replaced by a fake fetch, fresh apps in process.
        isolation="pure",
    )
    add_test(
        cat,
        "icon-fetch",
        services_icon_fetch,
        name="Icon Fetch",
        desc="PV-I1 (security, SSRF): the guard and the downloader of the icons: only https on port 443 without user info, every address of the name public (one refused family per row, IPv4 and IPv6, IPv4 inside IPv6, the clouds' metadata), numeric hosts refused; the connection goes to the address checked, resolved once, with the real name in Host and in the certificate check (real TLS on loopback); redirects by hand, at most 3, each checked again; 512 KB counted while decompressing, 5 seconds in all on a fake clock, 4 at a time; the type read from the bytes, SVG without DOCTYPE or entities; no proxy of the environment; the log holds the reason and the site's name, never the address",
        # PURE: fake resolver, fake sites in memory, one TLS site of the test itself on 127.0.0.1 at a free port. No lane DB, no server, no outside network.
        isolation="pure",
    )
    add_test(
        cat,
        "icon-signing",
        services_icon_signing,
        name="Icon Signing",
        desc="PV-I2: /api/v1/icons/<address>.<signature>: data:, a path of the instance and an address already served pass unchanged, everything else signed (//site/x, a backslash, a control character too); altered, cut, foreign or garbage tokens refused; the way back, absolute form included; the key read once per data directory; an unusable instance key: a random one, one log line",
        # PURE: a data directory of its own under tmp_path, for the instance key. No server, no DB, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "icon-cache",
        services_icon_cache,
        name="Icon Cache",
        desc="PV-I2: two files per icon, atomic, unreadable or altered ones no copy; 7 days, 24 h, 10 min; 20 MB, least used out; an unusable folder: 10 min without network; one fetch per address, renewals in the background, two at a time, never work in progress; the route behind the real middleware: headers, SVG policy, 401, 404, the 302 of D15; the test mode's icons",
        # PURE: data directory and cache folder of its own under tmp_path, a fake fetcher, fresh apps in process, a clock moved by hand.
        isolation="pure",
    )
    add_test(
        cat,
        "icons-not-stored",
        services_icons_not_stored,
        name="Icons Not Stored",
        desc="PV-I3 (Privacy): a broker created and updated, an asset created and patched, the user's settings and the welcome, sent with served addresses: no cell of the database and no file of the data directory holds one, each row holds the original; null still clears an asset's icon",
        # PURE: a data directory and an SQLite file of its own under tmp_path. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "client-address",
        services_client_address,
        name="Client Address",
        desc="P17: LIBREFOLIO_CLIENT_IP_HEADER a str, '' in the code, stripped, empty or blank unset, a header token kept as written (case kept), anything else (space, colon, slash, comma, tab or line break inside, quotes, '=', non-ASCII letter or digit) refused naming the variable, X-Forwarded-For and Forwarded in any case refused naming FORWARDED_ALLOW_IPS too, listed by no profile and '' under every one, managed included; client_address(connection), Request and WebSocket alike: unset the peer exactly as it is (None without a client) and no header read; set, the name matched whatever its case, one line of one IP address normalised (IPv4-mapped as its IPv4, IPv6 compressed, lower case), absent the peer without a warning, malformed (two lines even valid, a list, a port, brackets, a zone, a leading zero, empty or blank, text, a space inside, a network) the peer and one warning per process, word for word, with header (lower case), lines and length only, the value and the address inside it in no log record; the name read once per process, the warning once too (a test starts both over as a new process: the cache of _configured_header cleared, _warned emptied, N58); client_rate_key (IPv4 as is, IPv4-mapped as its IPv4, IPv6 by its /64, a zone ignored, a name as written, no key for None or ''); neither reset_client_address_cache nor mask_client_address in the module (H-22)",
        # PURE: Settings built from the environment alone (_env_file=None), or read through get_settings() in test mode with
        # a data directory under tmp_path, every variable set and removed by monkeypatch; connections are Starlette Request
        # and WebSocket objects on raw scopes; the module's logger is replaced by a recorder, and its cache is reset before
        # and after each test. No DB, no server, no network.
        isolation="pure",
    )
    # Plugin settings (CP10). PURE, all six: no lane DB and no server. The databases are private files under tmp_path
    # built with create_all, the call boundaries read their rows through a private engine put in place of
    # get_async_engine, the instance key is a test key set with monkeypatch (the data directory pointed into tmp_path,
    # so no key file is ever read or made in the lane), and the real plugin registries are only read.
    add_test(cat, "plugin-settings-contract", services_plugin_settings_contract, name="Plugin Settings Contract", desc="Declarations per family, refusal at registration, values per type, refusals without the value, derived variable names, BoundSettings and the test doubles", isolation="pure")
    # Enrichers (plan 68, B1). PURE: the registry is read and synthetic classes registered in process, removed at each
    # teardown with their environment claims; test mode is set with monkeypatch. No DB, no server, no network.
    add_test(
        cat,
        "enricher-contracts",
        services_enricher_contracts,
        name="Enricher Contracts",
        desc="Declarations refused at registration (a degree for every AssetType and no other key, degrees int >= 0 or None, voices catalogue keys of covered types only, terms, identifier types, code), every discovered enricher keeps them, mockenrich recognize/read/page_url/no search/test only",
        isolation="pure",
    )
    # PURE: every database is a private SQLite file under tmp_path built with create_all; the synthetic enrichers are
    # registered in the process's own EnricherRegistry and removed at teardown with their claims; no server, no network.
    add_test(
        cat,
        "enricher-bindings",
        services_enricher_bindings,
        name="Enricher Bindings",
        desc="Project 68 B3: save_config keeps the order given (row and stored text), {} clears, never touches state (a removed enricher keeps its state entry); update_state sets its codes, never touches config, a read finishing after the user's save keeps the user's config (and the reverse); load_enrichers leaves out assets without a row; installed_enrichers by code; default_order by degree, price provider, found order, code; enrichers_catalogue declarations and a default order for every AssetType",
        isolation="pure",
    )
    # PURE: synthetic enrichers registered in the process's own EnricherRegistry (removed at teardown with their claims)
    # and passed through plugins=; mockenrich read in test mode set with monkeypatch. No DB, no server, no network.
    add_test(
        cat,
        "enricher-recognize",
        services_enricher_recognize,
        name="Enricher Recognize",
        desc="Project 68 B4: recognize_cascade asks the enrichers covering the type with the first known identifier they accept (request order first); a strong identifier found and not known is learned before the round it starts (once, even from two sources); a different strong one is a conflict that adds and starts nothing; a ticker only reported; found never asked again, not found asked again with a learned identifier; a raising plugin is an error, the others answer; answers in order of arrival (threading.Event holds) and default_order keeps it; mockenrich ISIN → LEI learned",
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-search-across",
        services_enricher_search_across,
        name="Enricher Search Across",
        desc="ENR-3: search_one per status (search ok; R12 recognize found/not found only for a text shaped as an accepted ISIN/LEI, else identifier_only with no call; RateLimitedError -> rate_limited with refusal_wait, ceil >= 1 or 60; other failure -> error SOURCE_ERROR, cause logged once with the enricher code, message not in the outcome); asked_codes (dedupe, default order of the type, every served); search_enrichers (off, not_covering, not_configured first and without a call, one failing source never stops the others, answers as they finish, aclose() cancels the tasks in flight); GET /assets/enrichers/search called as a coroutine (422 short text / 17 codes / bad code before the probe, one probe, one enricher_results per code with exactly the event keys then done); per-enricher search 400 without a search and results with market; mockenrich search contract",
        # PURE: configured_enricher and the logger of search.py replaced by stubs, lab enrichers never registered, route functions
        # called as coroutines with the probe limit replaced by a counter. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "identifier-shape",
        services_identifier_shape,
        name="Identifier Shape",
        desc="ENR-3 R12: isin_shaped (ISO 6166 Luhn) and lei_shaped (ISO 17442 MOD 97-10) accept real identifiers in any case with spaces around, refuse a wrong check digit, length or charset; IDENTIFIER_SHAPES names ISIN and LEI",
        isolation="pure",
    )
    # PURE: the plugin module's get_etf_overview and load_overview replaced by fakes (recorded overviews in
    # fixtures/justetf/, a tiny DataFrame); a call the test did not offer fails it. No DB, no server, no network.
    add_test(
        cat,
        "enricher-justetf",
        services_enricher_justetf,
        name="Enricher justETF",
        desc="Plan 68 C1: JustETFEnricher declarations (justetf, PRICE_SOURCE, ISIN, ETF family + COMMODITY at 10, 13 voices (legal_form only where an ETC or ETN can sit), not test-only, pause_seconds > 0); recorded overviews (SWDA, VWCE, bond, hedged, gold ETC) mapped to stored forms through the real catalogue (TER and weights as fractions, fund size millions EUR, replication/distribution/legal-form codes, domicile ISO3, English dates, «Other» kept, sectors helper first then the justETF table, holdings date on countries and sectors); synthetic sheets for every replication text, unknown texts absent and logged, ETC/ETN etc_etn, ETF absent, TER 0; empty «ETF Screener» sheet not found; recognize (non-ISIN no call, 429 raises); read per binding (error isolated, 429 RATE_LIMITED for the rest without a call); search over load_overview",
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-esma",
        services_enricher_esma,
        name="Enricher ESMA",
        desc="Plan 68 C4b: EsmaEnricher on esma-registers (FIRDS by ISIN): declarations (esma, OPEN, ISIN, degree 30 for STOCK, BOND, FUND, COMMODITY and the ETF family, None for the rest; no params, no search, no page); the CFI code to legal_form (ES share, DB bond, EY etc_etn, no UCITS guess for C), a bond's coupon_type (F/V/Z), issuer_type (T sovereign, C supranational), maturity and the coupon rate only for a fixed rate (BTP Italia's period coupon never), a fund's distribution policy (G/I); the LEI for every instrument and as recognize's identifier; recorded answers (Enel, BTP 2072, BTP Italia, a corporate bond, SWDA, an ETC, a fund the register lacks) replayed through the library's real reduction; not found; a refusal RATE_LIMITED with its retry_after and for the rest without a call; one module-level pace",
        # PURE: the plugin's find_instrument is the library's real one on a fake transport that fails the test on any
        # ISIN not offered; no database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-coingecko",
        services_enricher_coingecko,
        name="Enricher CoinGecko",
        desc="Lane 82 CG-B: CoinGeckoEnricher on CoinGecko's SDK (shared door services/coingecko/sdk.py) over a fake transport: declarations (coingecko, SELF_HOSTED, COINGECKO_ID, group coingecko, CRYPTO only at 10, five voices, search on); recognize (found with name and page, a 404 not found, a non-id or another type asks nothing, a 429 with retry_after, another 5xx a source error, the key in no text); read (one request per coin with market_data=true, plain-text description, first http(s) website, ISO genesis day, market cap in the currency of the binding with its UTC day, all the categories as one text, malformed or absent voices left out, a 429 refuses the rest with one request, another failure isolated, stored forms); search (rank order, Name (SYMBOL), bad ids dropped, cap 20, 429 EnricherRateLimited); one pace before every request; no key NOT_CONFIGURED and no request; the plan picks the root; default_order(CRYPTO) and the price assignment as a cascade seed (the declared vs_currency kept, an undeclared parameter dropped)",
        # PURE: the real SDK on an httpx.MockTransport over recorded bodies; no database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-borsa-italiana",
        services_enricher_borsa_italiana,
        name="Enricher Borsa Italiana",
        desc="Plan 68 C2: BorsaItalianaEnricher declarations (borsa_italiana, PRICE_SOURCE, ISIN, BOND at 10 and STOCK at 20, CRYPTO and every other type uncovered, 20 bond voices (no inception date; outstanding amount in the denomination currency, absent when two differ), sector and legal form for a stock, params language/mic/platform, no import from the price plugin); recorded sheets (BTP Valore, ordinary BTP, BTP Italia, BTP 2072, Austria 2117, EuroTLX corporate; ENEL, ASML, Apple; an ETF) rebuilt with the library's types and mapped to stored forms through the real catalogue (percents as fractions, the missing annual coupon from financial_math, frequency/structure/day count/issuer type tables in EN and IT, Plain Vanilla silent, sovereign issuer country and geography, yields/duration/accrued dated by the reference price date); EN/IT invariance of the MOT bonds; not found; recognize (non-ISIN no call, the library's 403 refusal raised as a rate limit); read per binding (error isolated, refusal RATE_LIMITED for the rest without a call, one Sessione per read); search through cerca; page URL",
        # PURE: the plugin's library calls (ottieni_scheda, cerca, Sessione) are fakes on the plugin module that fail the
        # test on any call not offered; no database, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "enricher-yahoo",
        services_enricher_yahoo,
        name="Enricher Yahoo Finance",
        desc="Plan 68 C3: YahooFinanceEnricher declarations (yfinance, PRICE_SOURCE, TICKER only, STOCK at 10, ETF family and FUND at 20, CRYPTO/COMMODITY/BOND uncovered, share and fund voices, no search, not test-only, pause_seconds > 0, yfinance imported as yf, nothing from the price plugin); recorded info and funds_data (Enel, Apple, ASML, SWDA, VWCE, bond ETF, hedged ETF, gold ETC, Anima fund) mapped by quoteType to stored forms through the real catalogue (share: sector at 100 % when the helper knows it, industry, issuer country ISO3, market cap only in an upper-case ISO currency, business summary; fund: netExpenseRatio percent as a fraction, family, inception epoch as a UTC date, sector weightings through helper then table with unknown keys folded into Other, funds_data only for a fund and only when sector is asked, its failure keeping the info voices); TER and inception cross-checked with justETF's recordings; not found (empty info, no quoteType, Invalid ISIN, nameless EQUITY row); recognize (non-TICKER no call, name, page, no identifiers, refusal raises); read per binding (error SOURCE_ERROR isolated, YFRateLimitError RATE_LIMITED for the rest without a call)",
        # PURE: the plugin's yf is a fake module on the plugin that fails the test on any symbol or attribute not
        # offered, and yfinance's own entry points fail too; no database, no server, no network.
        isolation="pure",
    )
    # PURE: every database is a private SQLite file under tmp_path built with create_all; the synthetic enrichers are
    # registered in the process's own EnricherRegistry (removed at teardown with their claims) and the process-wide
    # enricher_read cache is cleared around each test; no server, no network.
    add_test(
        cat,
        "enricher-refresh",
        services_enricher_refresh,
        name="Enricher Refresh",
        desc="Project 68 B5a: read_bindings one read call per enricher with its bindings in order, enrichers at once (outcomes in order of arrival), as yielded, unanswered bindings (fewer items, index out of range or twice, raise mid-way) once as error, RATE_LIMITED with retry_after; values in stored form, refused/unknown/None voices dropped and logged; read cache 1800 s keyed on the whole binding (params), ok and not_found kept, error and RATE_LIMITED never, a partial read never answers more, use_cache=False; merge_voices first of the order per voice with its source_date, others, enricher down, not in order ignored; ask_profile config order, cache, keys; refresh_assets source rows and state, different from now, failure isolation, missing asset error, no bindings, not installed skipped, deferred, read_since, config read again when writing (removed, reordered), inactive read; A3 one wrong voice logged, the others written",
        isolation="pure",
    )
    # PURE: no lane DB, no server, no network. The variables through monkeypatch in this process; a private SQLite file
    # under tmp_path behind every get_async_engine touched (settings, readiness, refresh); the synthetic enrichers are
    # MockEnricher subclasses registered in the process's own EnricherRegistry (removed at teardown with their claims);
    # the enricher_read cache is cleared around each test; justetf's library calls are stubs that record and raise.
    add_test(
        cat,
        "enricher-enabled",
        services_enricher_enabled,
        name="Enricher Enabled",
        desc="Project 68 B2: LIBREFOLIO_ENRICHERS_ENABLED read at every call (enrichers_enabled, X1's parser); EnricherRegistry's gate: an enricher not listed is not found, listed, installed, in the catalogue or any default order, never asked by the cascade; unknown code warned once; no clean-up: a turned-off binding, its state and rows stay, the refresh skips it, the job item stays ok, a PATCH keeps it; the read cache never answers a turned-off or uninstalled enricher (NO_ANSWER), source_value says not installed; a required setting left empty: refresh skips, ask/source_value NOT_CONFIGURED without a call (warm cache too), the API cascade does not ask it, test/search routes 422 NOT_CONFIGURED (api/plugin_errors.py) with the missing keys readiness may tell; voices hand over; one skip log line per refresh; a turned-off one 404 like an unknown code; configured, it is used",
        isolation="pure",
    )
    # PURE: synthetic MockEnricher subclasses without settings fields (no database read) registered in the process's own
    # EnricherRegistry under unique pg_* codes and removed at teardown; test mode and the allow-list through monkeypatch.
    # No DB, no server, no network.
    add_test(
        cat,
        "enricher-pages",
        services_enricher_pages,
        name="Enricher Pages",
        desc="Lane 82 ENR-LINK: page_urls answers every owner (empty config {}), a code only when served (installed, test-only in test mode, allow-list) and its page_url gives a non-empty URL; the binding is identifier_type, identifier and the free keys as params; one plugin per code per call; a page_url that raises gives no key, logged, the others answer; a URL showing a plugin secret is withheld",
        isolation="pure",
    )
    add_test(cat, "plugin-settings-crypto", services_plugin_settings_crypto, name="Plugin Settings Encryption", desc="AES-256-GCM blob and AAD, key id, subkeys, count and rekey on a sqlite3 copy (savepoint, idempotent, unreadable rows kept), key status (unusable key: totals)", isolation="pure")
    add_test(cat, "plugin-settings-runtime", services_plugin_settings_runtime, name="Plugin Settings Resolution", desc="env > _FILE > row > default, invalid variable unconfigures, unusable key, fingerprints, configure_instance, NOT_CONFIGURED and masking at both boundaries", isolation="pure")
    add_test(
        cat,
        "plugin-settings-service",
        services_plugin_settings_service,
        name="Plugin Settings Service",
        desc="Catalogue and all-or-nothing writes on a private DB: scopes, LOCKED_BY_ENV, managed profile, item rules, log without values, key unavailable, MOCKFX writes, G2: shared groups as catalogue entries (used_by, configured through a group) and admin-only writes",
        isolation="pure",
    )
    add_test(cat, "secret-masking", services_secret_masking, name="Secret Masking", desc="mask_text with the URL forms, mask_exception through chains and groups, structlog processor and logging filter, the context variable across threads and tasks, the wiring in configure_logging", isolation="pure")
    # Shared settings groups (project 76, G1). PURE: private SQLite under tmp_path through a private engine, a test instance
    # key, every variable through monkeypatch; each test registers its own g1_ groups and releases them at teardown.
    add_test(
        cat,
        "plugin-settings-groups",
        services_plugin_settings_groups,
        name="Plugin Settings Groups",
        desc="register_group refusals and variable claims, validate_plugin_groups, binding with no own field (env > row > default), missing as group.key, masking, fingerprint, unbound, pickle, NOT_CONFIGURED, gate",
        isolation="pure",
    )
    # Plugin readiness (project 76, N1). PURE: private SQLite under tmp_path through a private engine, a test instance key, every
    # variable through monkeypatch; the two provider lists are called in process, no server, no network.
    add_test(
        cat,
        "plugin-readiness",
        services_plugin_readiness,
        name="Plugin Readiness",
        desc="One readiness check per plugin = the call boundary's rule (rows, variables, unreadable secret, groups, user fields), managed profile hides locked fields, one DB session, provider schemas and the asset and FX lists; N2b: reason, variables, settings_unavailable",
        isolation="pure",
    )
    # Not configured writes (project 76, N2). PURE: private SQLite under tmp_path handed to the routes and to the readiness check,
    # a test instance key, every variable through monkeypatch; the two write routes are called in process, no server, no
    # network. The real asset and FX registries receive this module's provider classes through monkeypatch (in-process only).
    add_test(
        cat,
        "not-configured-writes",
        services_not_configured_writes,
        name="Not Configured Writes",
        desc="POST /assets/provider and POST /fx/providers/routes: a provider newly put to use and not configured refuses the whole request (422 NOT_CONFIGURED, first in request order, nothing written, replace kept), re-save and a provider already on the pair pass, one readiness call per request, managed profile; N2b: 503 when the settings cannot be read, reason and variables in the 422",
        isolation="pure",
    )
    add_test(
        cat,
        "plugin-settings-guards",
        services_plugin_settings_guards,
        name="Plugin Settings Guards",
        desc="Shipped system-field variables in .env.example, derived names unique, no alias read by the app itself, services/ai_export/ never imports the plugin settings; U4c: the «Call limits» block lists exactly the owners of the limits, the five windows and real examples",
        isolation="pure",
    )
    add_test(
        cat,
        "platform-readiness",
        services_platform_readiness,
        name="Instance Readiness",
        desc="Database and migration checks: ready, behind, ahead, unknown, unreachable; database_revision; head read once, failure not kept; no error text, path or head in the response; H5-8 app_version (get_git_version(), required, last) in every answer, awaiting restore included",
        isolation="pure",
    )
    add_test(cat, "app-lifecycle", services_app_lifecycle, name="App Lifecycle", desc="Step runner (order, awaits, deadline cuts, a failure never skips the shutdown, step in progress); app steps in relative order, late-bound; middleware outermost first; SPA catch-all last", isolation="pure")
    add_test(
        cat,
        "await-restore-mode",
        services_await_restore_mode,
        name="Awaiting Restore Mode",
        desc="H-62 (L3 §6): LIBREFOLIO_AWAIT_RESTORE read at each call with the values of LIBREFOLIO_BLOCKED, a typo stops the start; Step.skip_when skips a step at its turn; exactly admin-bootstrap, scheduler, provider-prewarm, market-holidays, brim-parse-pool, stored-currencies skipped in the mode",
        isolation="pure",
    )
    add_test(
        cat,
        "restore-guard",
        services_restore_guard,
        name="Restore Guard",
        desc="B-33 (H, 22/10): probe_restore_state asks apply.restore_state_problem (the given or the instance's data directory), keeps the answer, logs one error line with the reason and never the state's content; restore_interrupted() False in a process that never probed; restore-state right after pending-restore, never stops the start; while interrupted post-migration-fixes, lone-transfer-legs and the six steps of the mode call nothing, the kept steps carry no skip",
        # PURE: B's hook replaced by monkeypatch (or a state file under tmp_path), the steps run alone with their calls
        # recorded, one child interpreter that only imports the module. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "instance-key-check",
        services_instance_key_check,
        name="Instance Key Check",
        desc="H5-7 (H, D6): a wrong instance key is told, not served around: key_check_value (64 lowercase hex, HMAC under a purpose key, never the key), instance_key_state (an unusable key or none is ok and creates nothing; the check file decides, malformed or unreadable is ok with one warning per process; no file: R1, mismatch only when every stored secret, system and user, is under another key; recomputed at every call, never raises), check_instance_key_at_start (accept writes and warns at every start; no file and mismatch is one error and nothing written; otherwise exclusive 0600 in 0700, one winner among workers; a file mismatch is one error and never rewritten; never raises; no key or value in a log), instance_key_accept (the values of awaiting_restore, an invalid value stops the start), the step instance-key-check right after plugin-secrets-check, check_instance_key for the Security tab",
        # PURE: a private SQLite file with the real tables, the data directory and the key in tmp_path/environment by monkeypatch;
        # the once-per-process warning in child interpreters. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "restore-owner-guard",
        services_restore_owner_guard,
        name="Restore Owner Guard",
        desc="H5-3 (H): after a restore from the app the instance serves no data until the owner has an account (B's assign_restored_owner), on B-33's mechanism: restore_guard keeps _owner_problem, probe_owner_assignment (one error line with the value only), restore_interrupted() = _interrupted or an owner problem (pure), restore_interrupted_reason() (restore_state wins over owner_assignment), refresh_restore_state re-asks a pending answer in a thread every OWNER_RECHECK_SECONDS and never a code or None, never raises; the step restore-owner right after restore-commit awaits assign_restored_owner then probes; the five serving steps after it skip while an owner problem is set; two workers: the one stuck in pending heals once the other records the outcome in a real restore.json",
        # PURE: B's hook replaced by monkeypatch, the guard's clock patched; the two-worker case uses a restore.json and a
        # migrated database copy under tmp_path (the fixtures of test_backup_owner.py) and a fake of A's function. No lane
        # DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "static-unknown-addresses",
        services_static_unknown_addresses,
        name="Static Unknown Addresses",
        desc="FB-23: a missing address under api/ (an unknown route, the API documentation when off) or a missing /mkdocs/ file: a browser navigation (Sec-Fetch-Mode navigate, or Accept with text/html and no Sec-Fetch-Mode) gets 302 Location /, any other request a JSON 404 {detail: Not Found}; the SPA fallback, the documentation, a real API route and the API pages when on are unchanged; a missing /_app chunk stays a plain 404",
        # A fresh FastAPI() holding a real route, install_api_docs and the static site of a fake build and a fake documentation
        # under tmp_path (FRONTEND_BUILD_DIR and SITE_DIR swapped in by monkeypatch), called through httpx's in-process ASGI
        # transport. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "static-cache-policy",
        services_static_cache_policy,
        name="Static Cache Policy",
        desc="F28: a file under /_app/immutable/ (named after its content) is sent with Cache-Control: public, max-age=31536000, immutable, and so is the 304 of its revalidation; any other file under /_app (env.js, version.json, immutable.json named like the folder) has one Cache-Control with no-cache and neither immutable nor max-age=31536000, its 304 too; the HTML documents (/, /index.html, the SPA fallback) keep no-cache, must-revalidate; with the build folder itself and behind a symlink; 84-D: the documentation's shared menu /mkdocs/javascripts/nav/nav.<lang>.<hash>.js is immutable, any other documentation file (enhancer, unhashed or misplaced names) never, its pages keep no-cache, must-revalidate",
        # A fresh FastAPI() holding the static site of a fake build under tmp_path (FRONTEND_BUILD_DIR swapped in by
        # monkeypatch), called through httpx's in-process ASGI transport. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "security-headers",
        services_security_headers,
        name="Security Headers",
        desc="F15 (D5, always): MIDDLEWARE_STACK holds one security_headers entry, SecurityHeadersMiddleware, outside gzip (relative order), and the app carries it outside GZip; every response has X-Content-Type-Options: nosniff, Referrer-Policy: strict-origin-when-cross-origin and Permissions-Policy (camera, microphone, geolocation, payment, usb off) exactly once (JSON, HTML, streamed, the router's 404, a CORS preflight, a gzip-compressed body, a start without headers); a route's Referrer-Policy: no-referrer or own Permissions-Policy is kept and its nosniff not repeated; lifespan and websocket scopes pass untouched; on the app, the health route, the SPA catch-all and the 500 of an exception (still re-raised to the server) carry both",
        # Raw ASGI calls on fresh apps holding the stack's own entries and on the global app (its lifespan never runs);
        # the health route's session dependency, the catch-all's build and frontend_available swapped by monkeypatch.
        # No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "managed-headers",
        services_managed_headers,
        name="Managed Profile Headers",
        desc="F15 (D5, managed): with frame protection on (the default of every profile) every response carries X-Frame-Options: SAMEORIGIN and Content-Security-Policy: frame-ancestors 'self' once each, with LIBREFOLIO_FRAME_ANCESTORS the listed origins follow 'self' and X-Frame-Options is not sent, and with the protection off neither; with the report-only policy on (managed, or LIBREFOLIO_CSP_REPORT_ONLY=true) Content-Security-Policy-Report-Only is on the web app's HTML only (/, a client-side route, also gzipped, /200.html), never on /mkdocs, the API's JSON or HTML (Swagger UI, the HTML 404 of an unknown API path), /_app JavaScript, a text file, a CORS preflight or a 500; its default-src 'self', object-src 'none', base-uri 'self', frame-ancestors 'self', script-src exactly 'self' 'wasm-unsafe-eval' 'report-sample' and the hashes of the build's inline scripts (H-52: spa_inline_script_hashes() on index.html, 200.html and offline.html, every script without src, newlines normalized, deduplicated and sorted, read once when the middleware is built, the build never read with the policy off), each directive once, no report-uri nor report-to; a route's own X-Frame-Options, CSP or report-only CSP kept alone and the others added; the settings read when the middleware is built, never per request; nosniff, Referrer-Policy and Permissions-Policy still on every response",
        # Fresh FastAPI() apps holding the stack's security_headers, gzip and cors, a few routes and the static site of a
        # fake build and documentation under tmp_path (FRONTEND_BUILD_DIR and SITE_DIR swapped by monkeypatch); test mode,
        # a data directory under tmp_path and the profile variables set by monkeypatch before an app is built; raw ASGI
        # calls. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-archive",
        services_backup_archive,
        name="Instance Backup Archive",
        desc="Layout and job ids, private folders never written through a link; VACUUM INTO copy as of one instant beside a WAL writer it never blocks, in rollback mode with nothing beside it; read-only description (integrity, foreign keys, rows, revision); manifest round trip, unknown fields ignored, UTC dates, database first, no entry twice, entry paths, every from_bytes code; an archive of the database and custom-uploads, broker_reports, scenario_catalog only (no logs, secrets, scheduler state, backups, -wal/-shm or post-migration files), the -wal's rows included, links, FIFOs and non-UTF-8 names left out and never followed, 0600, written as .part then renamed, space checked first; a file that fails before its entry starts left out with no descriptor left open, one that fails after it (read or write) stops the build (PartialEntryError); check_archive: missing, mismatched, unexpected and duplicated entries, archive_unreadable, manifest codes, reads bounded by the declared size",
        # PURE: every data directory, database and archive is built under tmp_path; the concurrent WAL writer is a
        # thread of this process on its own file. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-jobs",
        services_backup_jobs,
        name="Instance Backup Jobs",
        desc="start_backup to done in the background, job_archive, delete_job; run_backup in the calling thread; busy for both while the run lock is held; a running state with a free lock read as backup_interrupted and written down; a failed build (backup_failed) and no space (backup_no_space) end with the work files removed and the lock free, the final state on disk before the lock is released; one-hour retention of finished, dead and unreadable jobs, never links or other entries, a running job holding the lock kept; job ids never paths; state round trip, unknown keys ignored, 50 left-out entries kept; the process-local lock without fcntl; a full disk or quota during the build (ENOSPC, EDQUOT, SQLITE_FULL, through causes and contexts) ends as backup_no_space, a live database SQLite says is damaged (SQLITE_CORRUPT, SQLITE_NOTADB, and nothing else) as backup_database_damaged, any other failure as backup_failed; backup_in_progress (the run lock or the restore checks' lock held by anyone, read only, without fcntl the process's locks); FB-24: a backup that ends done moves to backups/<kept name> before the lock is released (same job id, run_backup answers that folder), the three readers find a job in .jobs/ or in backups/ (by the 8 digits and the state's job id, one retry if the move lands meanwhile), a kept job never expires, a failed one or keep=False stays in .jobs/ and expires after an hour, a move that fails is logged and leaves the job valid, apply_cleanup runs after each kept backup and its errors change nothing",
        # PURE: data directories under tmp_path, every call given its data_dir (jobs.get_data_dir is a guard that fails
        # the test); every background run ends, joined, inside its test. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "switch-reads",
        services_switch_reads,
        name="Switch Reads (DF-7)",
        desc="DF-7: switch_on is on for 1, true, on, yes in any case, spaces around ignored, off for anything else; the donation popup, What's new, test mode and link finder variables, a bool global setting and the scheduler's switch all read by it, the link finder still on when unset",
        # PURE: environment variables through monkeypatch, the scheduler's reader and session replaced by fakes. No lane
        # DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-state-durable",
        services_backup_state_durable,
        name="Instance Backup State Durable (H-5)",
        desc="H-5: jobs._write_state (a backup run) and restore_jobs._write_state (a restore check) fsync the partial file before os.replace puts it in place, then fsync the folder, the state on disk the one written and no .part left; paths.fsync_dir fsyncs the folder, closes what it opened, and swallows a refusal of the file system or a missing folder",
        # PURE: every folder under tmp_path; os.fsync and os.replace spied by monkeypatch and called through. No lane DB,
        # no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-staging",
        services_backup_staging,
        name="Instance Backup Staging",
        desc="restore --dry-run's check, on a copy in .restore/stage/<id>/: a backup at the head restored as it is (database and files byte for byte, 0700/0600, report.json read back equal, 24 h expiry), an older one upgraded for real by alembic in its own process (migrations after its revision, oldest first, as the migration files describe them; the copy at the head, its data converted; rows before/after); the active administrators named, none a blocker (no_administrator); every StagingError code (not a backup, unreadable or damaged zip, manifest codes, too many entries, duplicates even by case or Unicode form or as the folder of another, unexpected, folder/link/encrypted/bzip2/lzma entries, size or SHA-256 mismatch, missing entry, no space before or while writing, write failure, damaged database, manifest mismatch, revision missing, unknown (never downgraded) or unreadable head, upgrade failed, post-migration fix failed), each leaving no stage, the lock free, no path in its message, a refusal from the directory before any byte written; one check at a time (StagingBusyError, a caller's lock kept for it to release, the check's own released); .restore links refused, stages never written over, a linked stage unlinked, nothing removed while .restore or its stage folder is a link or a file; progress phases; warnings rows_changed, foreign_key_violations(_added); the live data directory (WAL database, files, secrets) byte-identical; B-28: a database holding a trigger, a view or a virtual table refused as database_foreign_objects (a schema SQLite refuses to read, database_damaged) before anything else opens the copy, its schema read by its SQL, read only, the warning without names; this LibreFolio's own schema only tables and indexes; trusted_schema=OFF first on every connection B opens on the copy; B-35 (m): stage_archive(max_unpacked=) checks an archive at or under the cap on its declared total, refuses one above it unpacked_too_large before the free space and before a byte is written (no data/, progress never past checking), a secure archive decrypted first, None unchanged; B-37 (l): the post-migration fixes' connection to the copy recorded too, trusted_schema=OFF first like every other; B-43 (n): a function the reader lacks in an index, a generated column or a CHECK ends the check with database_damaged (the CHECK past the read-only description, which finds it intact), never a raw sqlite3 error, the copy removed and the live data untouched, one warning with the error's class and sqlite_errorname, its name in no message nor log line; a CHECK on abs() checked as usual; B-43 part 1 (n): an index or a generated column calling regexp or floor, which the server's connections register (deterministic, never innocuous) with trusted_schema off, refused database_damaged where the copy's schema is first read with stand-ins, before describe_database opens the copy, the same one warning, no line naming the function; this LibreFolio's own lower(email) index read with the stand-ins, its backup checked as usual; B-49 (o): text that is not UTF-8 refused database_damaged before the upgrade, before anything writes in the copy (a TEXT column, a DATE column, a table LibreFolio does not have, a character split over two rows, rowids at both ends of int64, a VIRTUAL or STORED generated column table_info hides), one warning with the number of tables and no text, byte, name nor path; its read only mode=ro, trusted_schema=OFF first, by storage class; valid text beyond ASCII and the same bytes as a BLOB checked as usual; B5-1g (r): owner_conflicts names pending_administrator (the owner's address set, an inactive account with an admin_setup link none of whose admin_setup links was used, and no account holding the address, A-Z case aside), not when another account or the pending one itself holds it, the link was used, the account is active, the links are of another purpose, or the address is not set; sorted and unique with the other codes; B5-1j (q): a candidate says whether the copy marks it as the instance's owner (is_instance_owner, False for a copy without the column and for a report written before), the candidate set unchanged",
        # PURE: every data directory, database and archive under tmp_path; two alembic processes make the module's
        # databases and two more are the product's upgrade of a copy, all on tmp_path files, with a production data
        # directory of the test configured (which must stay absent). No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "restore-non-iso-warning",
        services_restore_non_iso_warning,
        name="Restore Non-ISO Currency Warning",
        desc="E-19b1: the restore check warns non_iso_currencies when the upgraded copy holds stored currency codes an edit would refuse (978, eur, EURO), last and once, never a blocker, written to report.json; none for a clean copy or one the upgrade corrected; the report's Literal, staging._report's flag, the CLI's text naming db currencies, the Literal and _STAGE_WARNINGS equal",
        # PURE: archives, data directories and databases under tmp_path, the module's databases made by two alembic
        # processes on tmp_path files (as backup-staging); no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-apply",
        services_backup_apply,
        name="Instance Backup Restore",
        desc="The restore of a checked copy (lot B3): paths (.restore/restore.json, apply.lock, previous/, failed/, SWAPPED_FOLDERS, stage_data_dir); the errors and their codes, frozen models; boots (server_pid and the creation time, a reused pid another boot); read_restore and protected_stage (an ordinary start creates nothing; links, files, unreadable states never followed); confirm_restore (refusals in order: .restore not a folder, copy missing, blockers, expired at expires_at, head moved, already active; pending written atomically 0600, leftovers removed); cancel_restore; apply_pending_restore: the four folders in every live/staged layout with their modes, the journal before the first rename, the same boot, another live one, a dead or reused one (first_start_failed), killed after any rename of the swap or of the undo, a rename failing (swap_failed; RestoreApplyError, finished at the next start), waiting (another data directory, a backup running), stage_missing, a live link or file, two workers of one server making one swap; finish_pending_restore (committed, every account at max(R, A + 1, B + 1), leftovers removed, idempotent; rolled back cleaned; anything else untouched); the sessions in-process (the clock ahead or behind, a restore on a restore, then a password change + 1); the startup steps in place and off the loop; restart (SIGTERM to the server through send_signal); B2 then B3 with real archives at the head and at an older revision; after the security review (§10): the boot read once per process, fail closed with restore_in_use, the serving lock (shared from data-directories, exclusive while the folders move, server_running), the strict state; P7 (§11): no restore applied while LIBREFOLIO_BLOCKED (instance_blocked, after other_data_directory and before server_running and backup_running; an unreadable value counts as blocked), the undo and the commit unchanged; B5c (n): the outcome ticket dropped by a confirmation and by a cancel, kept by their refusals, the swap, the commit and a rollback, read again until it expires (N53), prepare_restart issuing it under the restore's lock and writing nothing without a pending restore; B-32 (o): a state the file system cannot read (its opening failing EACCES or EIO, its mode 000, a .restore/ without search) makes read_restore, cancel_restore, prepare_restart and confirm_restore raise restore_state_unreadable (its reason the strerror, no path; the state, the copy and the ticket byte for byte, no ticket, the state never written over), while the startup steps and protected_stage keep None with an error logged; a state that is a folder reads as none; B5-1d: the swap records token_watermark (the largest account_tokens id of the swapped database, 0 without table or tokens, None when unreadable) and the commit revokes only the live tokens with id <= watermark (a link the same start issues after the swap, such as admin-bootstrap's /setup link on a restore without accounts, survives whatever its created_at says; no watermark revokes every live token); B5-1g (u): the commit clears is_instance_owner of every account and sets it only on the chosen account when it was assigned (no owner named, an address another account holds, an address no longer set, an account the database lacks: nobody flagged), a database without the column commits as before; the commit's read-write connection runs trusted_schema=OFF first; B5-1h (u): so does the read-only connection of _largest_session_version on the previous/ database (before its SELECT; the value pinned: the largest session_version, 0 for a missing file or a folder); a pending administrator in the copy makes the confirmation owner_conflict, whatever the choice; B5-1j (v): apply.pick_owner(candidates, owner_email) -> OwnerPick(user_id, username, how) (frozen): the account holding the owner's address (A-Z fold only, any role) is holds_address, else the ONE marked active administrator is marked, else none (nobody marked, two or more marked, a marked disabled or ordinary account; never the first by id); a managed cli/panel confirmation with LIBREFOLIO_ADMIN_EMAIL set records the pick in owner_user_id, records owner_outcome none (and a warning without name or address) when nobody can be picked, is restore_stage_outdated for a report checked with another address and owner_conflict (advice: make a new backup) for owner conflicts, still owner_choice_not_applicable when a caller names one, and changes nothing self-hosted or without the address; the commit closes the picked account whatever the channel (unusable bcrypt hash, the owner's address, active administrator, the only flag, every session version the restore's, owner pending for the guard and the startup step) and with nobody picked clears every flag and touches no password",
        # PURE: every data directory, database and archive under tmp_path, with a production data directory of the test
        # configured (which must stay absent); two alembic processes make the module's databases, two spawn children
        # play two workers on a tmp_path instance; send_signal and os.kill replaced: no signal. No lane DB, no server,
        # no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-replace",
        services_backup_replace,
        name="Instance Backup Restore In Place",
        desc="Lot CLD-3c: a confirmed restore applied in place: a safety backup of the data of now (origin pre-restore, checked entry by entry, named in the journal before the first removal), then each folder removed and the restored one put in its place with the mode of the one it replaces (renamed, or copied through .restore/incoming/ from another file system); killed after any folder, or the first start dying, the next start puts the data of before back from the safety backup (rolled_back, safety_backup_restored), a way back killed halfway is made again, a changed safety backup stops the start (RestoreApplyError); no space for it → waits (no_space), a link or a foreign file → rolled back before anything moved; nothing to protect (an empty data directory, or awaiting its restore without accounts) → no safety backup, the way back leaves the folders empty; the commit and a settled rollback remove it, the clean-up of kept backups never does while the restore runs; the boot's generation (a restart in place is another boot); the work folder's sweep keeps the confirmed copy and forgets the others with their check",
        # PURE: every data directory, work folder, database and archive under tmp_path, with a production data directory
        # of the test configured (which must stay absent); alembic processes make the module's databases. No lane DB,
        # no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-space-needed",
        services_backup_space_needed,
        name="Instance Backup Space Needed",
        desc="Lot CLD-3d: the room the jobs stopped for want of space still need, per disk (panel/status space_needed): the largest need of each disk, never the sum; recomputed against the free space of now (a disk grown needs less, then none); the work folder on the volume's file system counts as the volume; a need not measured is at least the reserve; a check's need lives with its check, a restore's while it waits no_space; an unreadable file reads none; a backup records its disk's need after its work files are gone and clears the disks it used (not kept: never the volume's); a check's no_space gives missing_bytes",
        # PURE: every data directory and work folder under tmp_path, the free space of the disks set by the test. No
        # lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-earlier-restore",
        services_backup_earlier_restore,
        name="Instance Backup Earlier Version's Restore",
        desc="A restore LibreFolio 1.3 or 1.4 left half way (its state applying, applied or rolling_back; an unreadable state with data in .restore/previous/, or with a previous/ that cannot be listed) stops the start before anything of the data directory is touched: the launcher answers 78 and never runs the server, with one process or several, the startup step stops too, backup pending --recover previous refuses; a restore those versions only confirmed is applied, and leftovers of an ended one stop nothing",
        # PURE: every data directory under tmp_path; child processes only run the launcher, which stops before it opens a
        # port. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-restore-room",
        services_backup_restore_room,
        name="Instance Backup Restore Room",
        desc="L10, the room of a restore's safety backup: the forecast on the kept backups (room: nothing named; the clean-up's rules enough: nothing asked; else a yes for exactly the backups needed, those with a damaged database first, then the oldest, rules off included; not even all enough), never a safety backup; the check's report names them instead of the blocker storage_limit, but for the instance's own limit and a hosting panel's restore; the yes saved with its time, refused for what is not a kept backup or from the panel, and when the disk filled up since the list and another would have to go; the start removes on the archive's real weight, the restored data's growth counted, only as many as needed and only when enough, never one made after the yes nor the backup the restore started from; on one disk for the work folder and the data the archive is tried first, then the backups go by the estimate and it is tried once more; not enough: rolled back allowed_backups_not_enough with a yes, waiting no_space without, nothing removed and the data as before; an approved one already gone, a kept one with a damaged state (left out, never removed, and the start goes on), a start killed after the removal, one that cannot be removed (named in stuck_backups, and nothing removed when without it the others are not enough), a full work folder; the reminder on at once when no sound backup is left, until the next one",
        # PURE: every data directory, work folder, database and archive under tmp_path; alembic processes make the
        # databases; the disks are replaced in the module. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-last-backup",
        services_backup_last_backup,
        name="Instance Backup Last Date",
        desc="When the last sound backup was completed (backups/last-backup.json): recorded for the app, the hosting panel and the command line (--output too, whose job is deleted at once), never for a failed or interrupted run, a restore's safety backup or a damaged one (database_integrity); it survives the job's deletion and expiry, the clean-up of the kept backups and the start's sweep; not in the archive, and a restore on the same machine does not take it back; the first start without a file writes now as the start of the count, the later ones leave it; a missing or unreadable file is unknown, left by the start and written again by the next sound backup; a failed write is logged and changes nothing in the backup nor in the start",
        # PURE: every data directory, work folder, database and archive under tmp_path; alembic processes make the
        # databases of the restore's case. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-confirmation-expiry",
        services_backup_confirmation_expiry,
        name="Instance Backup Confirmation Expiry",
        desc="A confirmed restore is valid 24 hours: applied until the last second; from then on a start replaces nothing and writes rolled_back, stage_expired, finished 24 hours after the confirmation, once, before the block of the hosting provider and whatever the restore waited for; read between the starts it is the same state, nothing written, with one event for the administrators' notice; a new confirmation accepted, a cancel and a restart find nothing waiting, no room asked for it any more; a restore a start took is read and undone as before, however old; its copy and the safety backups protected one hour more",
        # PURE: every data directory, database and archive under tmp_path; alembic processes make the module's databases.
        # No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-outcome",
        services_backup_outcome,
        name="Instance Backup Restore Outcome",
        desc="The outcome of a restart's restore read with a one-time ticket, without a session (lot B5c): .restore/outcome-ticket.json (OUTCOME_TICKET_FILE, outcome_ticket_path), OUTCOME_TICKET_TTL one hour, OutcomeTicket frozen with its five fields only, RestoreOutcome state/reason/waiting and, when there is something to say, the room (L10), never which backups; issue_ticket: 43 URL-safe characters, a new one at each call, its file holding its SHA-256 and never the ticket, the stage, issued_at, expires_at an hour later, 0600, written beside then renamed, a link in its place replaced and never written through, .restore a link or a file BackupPathError, a stage id only, a second ticket replacing the first; read_outcome: the outcome of the restore of its stage (applying, applied, rolling_back in_progress; reason and waiting as recorded) until expires_at excluded, None alike for every other case (no, empty or malformed ticket, no file, a file unreadable or not a ticket, an extra key, a folder, a link never followed, another ticket compared in constant time, expired and its file removed, no restore, another stage), a wrong ticket never removing it, an expired one removed only by its own ticket; N53, one restore one ticket: every outcome, committed and rolled_back included, read again with the same answer and its file kept until expires_at; drop_ticket removes it, does nothing without one, never raises (logged), never through a link; neither a ticket nor its hash ever logged (structlog and stdlib); data_dir and now default to the configured data directory and the clock; B-41: the state may be a reader, called once and only for the ticket that opens, never for any other; B-42: a broken ticket file logged as an error once while the same failure lasts, again after it is written, removed or read, or fails otherwise, per data directory",
        # PURE: every data directory under tmp_path, with a production data directory of the test configured (which must
        # stay absent) but in the one case that configures the test's own instance; the restore's state is a model built
        # in the test. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-envelope",
        services_backup_envelope,
        name="Secure Backup Envelope",
        desc="The .lfbk envelope (lot B4, decisions 38 and P12): its constants; round trips at the chunk edges; the 52-byte header at its offsets; known answers built with cryptography's Scrypt and AESGCM; bounds refused before any derivation (envelope_unsupported), too short or not ours (envelope_damaged); wrong_password, also for changed key parameters; every tampering of the chunks (a byte, a tag, truncations, an appended, swapped, dropped or repeated chunk) envelope_damaged with nothing left; NFC, not NFKC; no overwrite, 0600, .part only while writing, progress; the key never in its repr; constant memory",
        # PURE: files under tmp_path only. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-sealed",
        services_backup_sealed,
        name="Sealed Backup",
        desc="The sealed nightly backup (lot L3, contract §3 and §9): every case of fixtures/backup_l3/vectors.json through read_sealed, open_password, check_password, extract_envelope and the envelope's decryption with its expected outcome; write_sealed rebuilding the good .tar byte for byte (0600, no .part, no overwrite); build_manifest's bytes; new_password; seal_password binary age and open_password (sealed_no_identity, sealed_password_invalid); read_sealed refusals (PAX, GNU, directory, link, members, small members over 4096, not LFBK v1, truncated; manifest UTF-8 JSON object, duplicate, unknown or missing keys, types, format, version, recipients, size and hash, password_member); read_identities and identity_file_text; is_sealed; the cloud derivation rows; interop with the age binary when installed (skipped visibly otherwise); envelope.unlock_header",
        # PURE: committed vectors read only, files under tmp_path; the optional age binary run on tmp_path files. No DB,
        # no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-owner",
        services_backup_owner,
        name="Restore Owner",
        desc="The owner's account after a restore in the managed profile (lot B5-1): owner_choice_required() reads the profile; assign_restored_owner() calls A's instance_owner.assign_owner_and_send_reset(session, user_id) once, with nothing else (looked up through owner._assign_owner(), faked here with A's signature) for a committed restore confirmed via admin with an owner chosen and no outcome yet, on an AsyncSession of the data directory's database; records sent, link_only or error:<CODE> and never a link (the state has no owner_reset_path: a stray reset_path on A's result is read by nothing, and a stale key in an old state file is dropped); an unexpected failure or A not merged (ImportError) leaves the owner pending, nothing raised, and the next start calls A again and records what it answers; anything else left alone byte for byte; record_owner_outcome(data_dir, stage_id, outcome); reset_owner_assignment clears the outcome only; no email, username or link in the log; B5-1g: a database that is locked for a moment (OperationalError, wrapped or bare) is waited for, A called again up to _ATTEMPTS times (3 or more) with the pause _RETRY_PAUSE_SECONDS, the outcome recorded when a try gets through; a lock that never frees ends after exactly _ATTEMPTS calls with nothing recorded (the next start tries again); any other failure and A's own refusal never retried; the session handed to A waits at least 5000 ms for a lock; B5-1j (g): the filters on confirmed_via are gone: assign_restored_owner, owner_pending, owner_assignment_problem and reset_owner_assignment hold for a restore confirmed via cli or panel as for the app's, and leave alone a restore where nobody was picked (owner_outcome none, no owner)",
        # PURE: every data directory under tmp_path, a migrated copy of the staging tests' database (alembic in a process
        # of its own), this process in test mode on that folder; A's function a fake. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-owner-real",
        services_backup_owner_real,
        name="Restore Owner, real call",
        desc="The owner's account after a restore with A's real instance_owner.assign_owner_and_send_reset (lot B5-1e), nothing played but the mail (instance_owner.send_email an outbox, the SMTP transport a tripwire): a real backup at the migration head confirmed from the app in the managed profile, applied and committed, then owner.assign_restored_owner. The chosen account gets the owner's address, administrator, active, is_instance_owner (no other account marked), its password opens nothing; ONE live password-reset link (a planted one dated in the future is gone), one email to the owner, outcome sent; the token is in no restore.json, read_restore, backup pending (with and without --json) or log line; email failing or SMTP off gives link_only with the link nowhere and one warning naming user owner-link; another account holding the address gives error:EMAIL_TAKEN, owner_assignment_problem EMAIL_TAKEN, the database unchanged, and after the administrator frees it backup pending --recover owner (nobody serving) assigns the owner; a crash between the call and the record makes the next start call A again (old link dead, one live link, a second email, outcome recorded); A receives the chosen id only, on a fresh session (no since, no now); user reassign-owner (request 161) closes what the restore still waited for (a refusal, the next start, nobody picked): the state records the account named and its outcome, the next start serves and calls A no more; a refusal, a settled restore or the owner's lock held change nothing; a state that cannot be written exits 1 and a second run finishes; never written as root; the chosen account gone from the database: backup pending --recover owner takes the one that holds the owner's address, never the one the backup marks, and records it with owner_changed; the choice stays while the chosen account is there; an address that is an old username is email_taken at every run; no start picks; the username is said only at a terminal and the log names no account; --recover new_owner: offered alone in choices and only when nobody can be taken, the same rule as the transaction in every scene; one administrator who owns the instance, the other accounts untouched; the question at a terminal, --yes without one; no start creates an account; refused when somebody takes the address meanwhile, when the lock is held or when the database refuses; killed after the commit, --recover owner finds the account; a state that cannot be written; a second restore confirmed over one whose owner still has no account (refused, not given, nobody picked, deleted later) carries it: cancelled, undone for any reason or out of time, the line of backup pending --json, the hosting panel's two routes and the restore guard are the first's again; closed after every write the process may die at; while it waits only cancel, reassign-owner refused; a second cancel is not valid (exit 4), one that comes second at the same moment is already done (exit 3); one that succeeds forgets the first; ten undone in a row do not grow the state; the app, its notice, the ticket and the terminal read that it was undone; an owner given while it is confirmed is recorded in the state carried; without an owner owed, rolled_back stays",
        # PURE: the data directory under tmp_path, the restore real, a migrated copy of the staging tests' database (alembic in
        # a process of its own); only the mail is fake. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-owner-kept",
        services_backup_owner_kept,
        name="Restore Owner, kept",
        desc="Lot B5-1l: a restore confirmed by the hosting panel on a managed instance (LIBREFOLIO_ADMIN_EMAIL set) keeps the owner's password and sessions when the backup marks exactly ONE account as its instance's owner (StagingReport.owner_marks, counted over every account by staging._owner_marks; absent column or report written before: 0) and that account is an ACTIVE administrator holding the owner's address (apply.keeps_owner(candidates, owner_marks, owner_email), same_email: A-Z only; the truth table). confirm_restore records owner_user_id and owner_outcome kept (apply.OWNER_OUTCOME_KEPT) for the panel only; each missing condition falls back to B5-1j's pick (outcome None or none) and the command line, the app (owner chosen) and the same copy never keep; self-hosted, no address, owner_conflict and restore_stage_outdated as before. The commit (finish_pending_restore, _close_the_way_in(kept_owner_user_id=)) on a real restored database leaves the owner's hashed_password, session_version, address, role and is_instance_owner as the backup held them, ends every other session, clears the other flags, revokes the one-time links (the owner's too), logs one warning (stage and account only, no address); when the account no longer fits at the commit (not an administrator, disabled, another address, a second marked account, address unset) B5-1j applies and the outcome goes back to None; the command line and the app revoke the owner anyway. assign_restored_owner does nothing for kept and the guard lets the data go; the whole round (confirm, apply, commit, startup step): the owner's old password and cookie stand, another account's old cookie is refused",
        tests="StagingReport.owner_marks, keeps_owner truth table → confirm kept / fallback / cli / admin → commit keeps the owner, re-check fails → startup step → real round",
        # PURE: every data directory under tmp_path, real databases at the head made once by alembic in a process of their
        # own (the staging tests' fixtures), real bcrypt hashes at cost 4; A's function a fake. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-owner-password",
        services_backup_owner_password,
        name="Restore Owner, their password",
        desc="Lot 161-H1: a restore confirmed from the app of a managed instance by the instance's owner now, with the password of the account chosen, keeps that password. confirm_restore(owner_password=OwnerPassword): the right one records owner_password_proved in restore.json, a yes and nothing of the password or its hash, there or in the log; wrong, an account without a password, whoever is not the owner now, too many attempts: each its own refusal, nothing written; every other refusal comes first and counts no attempt; a password where no owner is chosen is refused. The commit keeps the hash, gives the account the owner's address and mark, deletes its provider links, ends every session and one-time link; a proof that no longer stands (no password, another holder of the address, address unset, account gone) closes the account as before; so does a state without the key. backup pending --recover and user reassign-owner drop the proof. The report's candidates say has_password",
        tests="Confirm: right / wrong / no password / not the owner / refused for another reason → commit keeps the password or closes it → commands drop the proof → has_password in the report",
        # PURE: every data directory under tmp_path, real databases at the head made once by alembic in a process of their
        # own (the staging tests' fixtures), real bcrypt hashes at cost 4. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-users-limit",
        services_backup_users_limit,
        name="Backup Users Limit",
        desc="Lot B5-1k2, a backup with more active accounts than LIBREFOLIO_MAX_USERS: the check only warns. The report carries users_active (the copy's active accounts, plus the inactive holder of LIBREFOLIO_ADMIN_EMAIL on a managed instance, which the restore activates; always computed), users_limit (None when unset, blank or invalid: an invalid value never fires the warning) and users_over_limit (max(0, active - limit)), and the warning users_over_limit before credentials_from_backup, which stays last; no warning when not over, at the limit or without a limit; report.json gains those three numbers and nothing that names an account; a report written before reads the defaults. The confirmation never refuses: the example (5 active accounts, limit 3) is accepted through the app, the command line and the hosting panel, self-hosted and managed with an owner, with the state's fields unchanged, and a limit that changed after the check is not restore_stage_outdated",
        tests="Report users_* + warning order → limits, holder, report.json → confirm accepted on every channel, state unchanged, moved limit",
        # PURE: every data directory and database under tmp_path (the staging tests' migrated database, the apply tests' instance);
        # no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-secure-rules",
        services_backup_secure_rules,
        name="Secure Backup Rules",
        desc="The rules of a secure backup (lot B4, P12, decision 39): the password's, the accounts' rules with at least 12 characters and up to 1024, following a longer minimum of the accounts; the instance key a backup may carry, the generated one only, as its text, never a configured one, never an unusable one, never created",
        # PURE: data directories under tmp_path seen through monkeypatched LIBREFOLIO_* variables. No DB, no server, no
        # network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-secure",
        services_backup_secure,
        name="Secure Backup",
        desc="A secure backup through the services (lot B4): run_backup with a password writes an .lfbk (encrypting phase; no clear zip, part or password left; the envelope's size and hash), the generated instance key inside (never a configured, missing or unusable one: instance_key_unusable), its failures (backup_no_space, backup_failed); the check of an envelope (decrypting first, the same report as its zip's, no archive.zip or secrets/ left), password_required and envelope_damaged, start_check keeping the upload on a missing or wrong password; the key entry's rules; the plugin secrets re-encrypted with this instance's key, or counted unreadable; B-18 (i): stage_archive(instance_key=) re-encrypting a clear archive's secrets from the old key given, none from a wrong 32-character key (no error), instance_key_invalid for a key under 32 characters before the lock or any folder (neither the key nor its length in the message or the log), a secure archive's own key winning over the one given",
        # PURE: data directories, databases and archives under tmp_path. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-leftovers",
        services_backup_leftovers,
        name="Backup Leftovers",
        desc="The startup cleanup of what runs killed outright left in clear (lot B4b, B-23, decision N66): a check its server left running ended (restore_interrupted, copy and upload removed); a decrypted archive.zip left in a copy removed while no check runs, never a link, the rest of the copy kept; the inspect folders .decrypt-* older than an hour removed, younger ones, links and files kept; a backup that died with its process ended (backup_interrupted) with its work files removed, also by get_job; nothing touched under a held lock; expired jobs removed; a part that fails logged while the others still run, never raised; quiet on a clean data directory; the step backup-leftovers; FB-24: the sweep also applies the clean-up of the kept backups and says how many in backups_cleaned, a clean-up that raises stops nothing",
        # PURE: data directories under tmp_path seen through monkeypatched LIBREFOLIO_* variables. No lane DB, no server,
        # no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-retention",
        services_backup_retention,
        name="Backup Retention",
        desc="FB-24 (contract B6r-fb24-backend-interface §1, §3): kept_folder_name (UTC date, origin, 8 digits of the job id), is_kept_name (the whole name, every origin) and kept_dir (ValueError otherwise); list_kept: the kept backups of backups/ most recent first with their folder and archive size, never what is in .jobs/, the .decrypt-* folders, loose command-line archives, files or links with a kept name, unreadable (a field of a wrong type included), failed or running states, a job id the name does not end with, a missing or linked archive, backups/ a link or a folder that cannot be entered; it never raises; plan_cleanup: age (older than the days, exactly the days stays), then space (strictly over the MiB, the oldest until it fits), never the most recent nor the most recent sound one, one backup never removed, 0 and 0 nothing, whatever the order; apply_cleanup: rmtree of the planned kept folders only, the job ids answered as a tuple, never raising (policy, listing or one rmtree failing), the policy of the settings when none is given, nothing else touched, one INFO line per removal (job_id, reason, size_bytes, origin) without a file name or a path",
        # PURE: every data directory is under tmp_path, every call is given its data_dir, its policy and its now; the archives
        # are sparse files. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-cleanup-settings",
        services_backup_cleanup_settings,
        name="Backup Cleanup Settings",
        desc="FB-24 (contract §4): backup_cleanup_max_mb and backup_cleanup_max_days, global int settings defaulting to 0 (off), 0..1048576 and 0..3650, seeded with no author; the value in force while no administrator wrote the row is 0 on selfhosted and 250 MB / 30 days on managed, as an int, in get_setting_value, get_global_setting, get_all_global_settings and effective_stored_value; an administrator's row wins; managed refuses max_mb 0 (GlobalSettingValueError, nothing written) and accepts max_days 0; selfhosted accepts 0; read_policy reads the two values as a CleanupPolicy of ints, unusable values, a missing table or an engine that fails mean off, never raised",
        # PURE: a private SQLite file under tmp_path with the ORM schema and the seeded global settings; the profile through
        # monkeypatch; read_policy reads it through a synchronous engine put in place of the process's. No lane DB, no server,
        # no network.
        isolation="pure",
    )
    add_test(
        cat,
        "storage-usage",
        services_storage_usage,
        name="Storage Usage",
        desc="FB-29 (contract B6r-fb29-interface §3): folder_bytes sums the files of a tree (lstat), a link counts for itself and is never followed (file, folder, dangling, the folder asked being a link), a missing folder 0, an entry that vanishes or a folder that cannot be read 0 while the rest counts; measure_storage: a frozen StorageUsage whose five parts (sqlite/, custom-uploads/, broker_reports/, backups/ whole, the rest) add up to data_bytes, the volume from shutil.disk_usage(data_dir) or three None when it raises, a missing data directory zero, limit_mb and limit_locked handed through; read_limit: LIBREFOLIO_STORAGE_LIMIT_MB set and valid decides without the database ((value, True), 0 is (None, True)), invalid or blank ignored and the row read unlocked, otherwise the row through the synchronous engine, 0, garbage, no row, no table or a failing engine mean (None, False), never raised",
        # PURE: data directories under tmp_path, shutil.disk_usage replaced; read_limit reads a private SQLite file under tmp_path
        # through a synchronous engine put in place of the process's. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "admin-notices",
        services_admin_notices,
        name="Admin Notices",
        desc="CF-7d: a scheduler job with three failures in a row or more is one notice per job (two are not), none with the scheduler off; the space is a notice above 90 % of the limit, the data directory not measured without a limit; a rolled back restore is a notice; a source that fails leaves the others; GET /security/checks answers them beside the checks",
        # PURE: the state of every source replaced in the module; no lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "storage-limit",
        services_storage_limit,
        name="Storage Limit",
        desc="Lot C8: judge (no limit or 0 never refuses, the limit inclusive, required_mb rounded up and at least 1, disk_missing_bytes the growth less the free space and never negative), problem_for_added and problem_for_total over a data directory (no or unreadable limit never a problem, the space used now in the problem, a total not summed with it), backup_estimate_bytes (the database, the uploads, the reports and the risk scenarios, and a margin that keeps it above a real archive of many small, long-named or incompressible files), storage_limit_detail (the 507 body), and the backup started by hand (fits: starts; past the limit: the clean-up first, then it starts if it made room; still past: 507 and nothing starts; panel and cli never asked)",
        # PURE: data directories under tmp_path, read_limit and shutil.disk_usage replaced; jobs.start_backup and the clean-up
        # replaced by recorders. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "restore-waiting",
        services_restore_waiting,
        name="Restore Waiting Checks",
        desc="Lot C9-6: waiting_checks lists the checks started from the app that wait for a decision, the newest first: a running one (no expiry, no verdict) and an ended one with a valid report (its expires_at, whether it is restorable); never a failed, expired, hosting-panel or unreadable one, nor the copy a confirmed restore waits to apply; a data directory with no checks lists none",
        # PURE: states written under tmp_path as restore_jobs writes them, reports read through a replaced read_report, the
        # lock of the checks held for the running one. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "restore-stage-peek",
        services_restore_stage_peek,
        name="Restore Stage Peek",
        desc="Lot C9-8/9/10: verify_admin_password matches only the password of an active administrator of the backup (another, a plain user, an inactive or unknown one refused as not found), with the reason when it will let nobody in (OD-R: no_password; password_login_off from this instance's variable, profile and provider and the copy's setting), a check without its copy is gone, the copy's database opened immutable with nothing written beside it; admin_avatar serves the copy's upload its avatar URL names, never a picture elsewhere nor a link; upload_from_kept links a kept backup into the uploads (no byte copied, the kept backup untouched), refuses an unknown or a sealed one",
        # PURE: a copy and a kept backup built under tmp_path; retention.list_kept replaced. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "storage-limit-settings",
        services_storage_limit_settings,
        name="Storage Limit Settings",
        desc="FB-29 (contract §1, §2): storage_limit_override_mb (unset or blank None, a whole number of ASCII digits an int with 0 included, anything else BackupConfigError STORAGE_LIMIT_MB_INVALID naming the variable and never quoting the value); storage_limit_mb, a global int defaulting to 0, 0..10485760, in the registry as STORAGE_LIMIT_MB and seeded with no author; the variable set and valid is always the value in force (an int, over a row an administrator saved too, 0 included) in effective_stored_value, get_setting_value, get_global_setting and get_all_global_settings; unset, blank or invalid it pins nothing and the row speaks; a save with the variable set is GlobalSettingLockedError naming the key and the variable, nothing written, the other setting of the same save neither; without it the save works",
        # PURE: a private SQLite file under tmp_path with the ORM schema and the seeded global settings (the fixtures of
        # test_backup_cleanup_settings.py); the variable and the profile through monkeypatch. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "work-dir",
        services_work_dir,
        name="Work Folder",
        desc="Lot CLD-3b: the work folder (LIBREFOLIO_WORK_DIR, else librefolio-<uid> in the temporary folder) and the cache folder (LIBREFOLIO_CACHE_DIR, else librefolio-cache-<uid>), one folder per instance from the data directory's real path; base and instance created 0700; a link, a folder of another user, one with a bit for group or others (0755, 0750), one inside the data directory or holding it, a relative variable: WorkDirError naming the folder and the variable; subfolders private too; SQLITE_TMPDIR set to .sqlite-tmp of the data directory, 0700 and emptied, an operator's own value kept; the Dockerfile declares no VOLUME",
        # PURE: every folder under tmp_path, the variables and os.geteuid through monkeypatch. No DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "launcher",
        services_launcher,
        name="Launcher",
        desc="Lot CLD-3c: python -m backend.app.launcher runs uvicorn in its process; real signals on a real uvicorn in a child process: SIGUSR1 starts it again in place (same pid, LIBREFOLIO_BOOT_GENERATION one higher, LIBREFOLIO_LAUNCHER_PID exported), SIGTERM and SIGINT end it (143, 130) and never start it again, a stop right after a restart wins, a failed start (exit 3) is never started again; request_restart sends SIGUSR1 to the launcher only, SIGTERM otherwise",
        # PURE: each child uvicorn binds its own free port on 127.0.0.1 and serves a tiny app of tmp_path; no DB, no shared server.
        isolation="pure",
    )
    add_test(
        cat,
        "scheduler-backup-cleanup",
        services_scheduler_backup_cleanup,
        name="Scheduler Backup Cleanup",
        desc="FB-24 (contract §6, decision D3): run_due_jobs applies retention.apply_cleanup on a worker thread inside the busy span, for any reason, at most once an hour by the wall clock, so the hours asleep count and a clock set back does not hold it (the first run at once); any error is logged and swallowed; it is no third job: JOB_NAMES, the RunReport fields and the outcomes are unchanged",
        # PURE: the fakes of test_scheduler_catchup.py (World, Activity, its clock) set with monkeypatch; apply_cleanup is a
        # recorder. No DB, no server, no lane port, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-totals",
        services_backup_totals,
        name="Instance Backup Ledger Totals",
        desc="Lot B-13 (contract §7). ledger_totals_of: J's JSON of a real database's ledger, equal to J's control_totals of the same rows read with sqlite3, no line for an empty ledger; read as immutable (bytes, mtime, nothing created beside it, in rollback-journal mode, in WAL mode, with an empty -wal and its -shm); a -wal still holding frames never read past (None, PendingWriteAheadLog); the path a name, never a URI (spaces, accents, #, ?, &, %41); never raises (missing, folder, not a database, empty, truncated, no ledger table, a decimal trap, a running event loop): None and one error with the exception's type only. compare_totals: the decision order (absent; other_version before reading; absent for amounts that are not plain text and lines not lists of objects, refused by J's from_json (one rule, J's home since J-27; never expanding 1E+999999999), and for the rest from_json refuses, a version that is not an int included; unreadable; then the lines as maps, canonical text, zero lines dropped: same without a difference, reordered or zero lines included, changed with one line at least); differences cash first, by broker, currency or asset, canonical text, None for an absent line, the first 20 kept and all counted, none for another status; frozen; the documents given unchanged",
        # PURE: one alembic process makes the module's database on a tmp_path file; every file read is a copy under
        # tmp_path, with a production data directory of the test configured (which must stay absent). No lane DB, no
        # server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "backup-checks",
        services_backup_checks,
        name="Backup Configuration Checks",
        desc="Lot B-9 (instance_backup/checks.py, in the platform's CONFIG_CHECKS). check_panel_token, backup.panel_token: unset or blank ok .off (a default start logs nothing new), usable (32 characters included) ok, 31 characters tooShort {minimum: 32}, a space, a tab or a letter outside ASCII notVisibleAscii, a _FILE missing, blank or not UTF-8 unreadable with the reader's error as reason, the variable winning over its broken file. check_upload_limit, backup.upload_limit: 0 or unset self-hosted unlimited, a number or the managed 500 limited {limit_mb}, letters, negative or decimal invalid, H's managed entry of another type or removed profileTable (H-27, H-37), self-hosted reading no entry, the variable winning over a wrong table. Never raises on each documented error of its reader; no token in any result, record or event of the startup audit (canary); BACKUP_CONFIG_CHECKS in order, in CONFIG_CHECKS together before the email checks; either module imported first in a fresh interpreter; the startup audit logs an unusable configuration as one ERROR and goes on, a default start logs nothing about them; the nine messages in the four backup catalogues with their placeholders; B-35 (h): backup_max_restore_mb() (its variable, ratio 8, no profile-table entry; an explicit value wins, 0 included; unset none self-hosted, else 8 × the upload limit, failing closed with it; BACKUP_MAX_RESTORE_MB_INVALID naming the variable, never the value) and check_restore_limit (limited, unlimited, invalid with the variable it names, profileTable; never raises), BACKUP_CONFIG_CHECKS now three, the restore limit's records in the startup audit, its four messages",
        # PURE: variables through monkeypatch, secret files under tmp_path. No lane DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "series-export-csv",
        services_series_export_csv,
        name="Series Export CSV",
        desc="Lot B-39, CSV formula injection in the series exports (series_export.stream_rows_as_csv): a cell whose text starts with =, +, -, @, a tab or a CR, behind any apostrophes ('*[=+-@\\t\\r]), written with one leading apostrophe ('=x becomes ''=x, so the round trip is exact; a CR alone too; a value that is no str written as one; in a row of the events' schema, only that cell); a plain number never escaped in any type (Decimal -1.5, text -1.5, +2, -1E+2, -0, int -3); dates, UTC datetimes, None, other text ('hello included), the header rows of the three schemas and the ; delimiter unchanged; the JSON export unchanged; every cell read back with csv.reader",
        # PURE: the two stream functions called directly. No database, no server, no network, no file.
        isolation="pure",
    )
    add_test(
        cat,
        "my-data-transactions",
        services_my_data_transactions,
        name="My Data Transactions",
        desc="PV-X1, «Download my data»: the transactions.csv of a broker, written from saved rows, parsed by the generic CSV and saved again gives the same transactions (every type, linked charges by ref/parent_ref, FX pairs by link, transfers as single rows, costs with a zero kept and a missing one empty, tags, assets by ISIN, symbol or name); numbers never in exponent form; a formula-like text gets one leading apostrophe and the plugin takes exactly one away",
    )
    add_test(
        cat,
        "my-data-export",
        services_my_data_export,
        name="My Data Export",
        desc="PV-X1, «Download my data», the ZIP on a private SQLite and data folder: every file at its place, the reports and uploads byte by byte; nothing of a broker the user cannot see, no report of one they do not own, no file of someone else, an administrator included; a plugin secret only «set» or not (text, ciphertext, key id, password hash and session counter looked for in every opened entry); hostile and twin names; the README before any read, no silence over 10 s on a fake clock, MISSING.txt, an error leaves no valid ZIP, files closed when the browser leaves, force_zip64 everywhere; the README in four languages with links to pages that exist; the golden prices, events and rates the frontend's import editors read; one download at a time and one every five minutes, the place given back however it ends",
    )
    add_test(
        cat,
        "logging-errors",
        services_logging_errors,
        name="Errors in the Log",
        desc="H-60: the error helpers (visible causes, root, shown error, reason code, linked errors, the reported mark); logger.exception writes one JSON line at ERROR with its traceback once; a warning or more with an exception, or while one is handled, marks it; uvicorn.error drops its own record of a reported exception; H-60r: the mark per request (is_reported_for, chain_reported_for), the traceback flag on the chain a traceback shows (mark_traceback_reported), the first reporting request; a line marks the request it carries (its keyword, the bound context, structlog's contextvars); log_names_no_account() drops the account fields of every line inside it",
        # PURE: helpers on exceptions built in the test; configure_logging with file logging off, structlog and every
        # logger put back after each test; one fresh interpreter for the import-time bootstrap. No DB, no server.
        isolation="pure",
    )
    add_test(
        cat,
        "logging-access-filter",
        services_logging_access_filter,
        name="Credentials in uvicorn's Request Lines",
        desc="mask_query_credentials: an exact code, or a name holding token/secret/password/passwd/api_key/apikey/api-key/signature/ticket, judged percent-decoded, masked in any case (a ticker kept); a URL nested unencoded read too; other parameters, the path, the fragment and an encoded value kept. The filter masks every string arg where it stands and a message without args, never a format string with args; mappings and non-string args untouched. uvicorn's h11/httptools access line and WebSocket handshake line (--ws auto) masked, each with a negative control; configure_logging twice leaves one filter on uvicorn.access and on uvicorn.error; H-9: configure_logging closes every handler it takes off the root, a second call's log file included",
        # PURE: uvicorn's protocol objects get one request or handshake in memory through a fake transport, no socket
        # and no server; records go to private loggers or to the real uvicorn loggers inside a block that puts every
        # logger and structlog's configuration back (configure_logging with file logging off, except section (e), whose
        # log files go under tmp_path). No DB, no network, no file written outside tmp_path.
        isolation="pure",
    )
    add_test(cat, "donation-popup", services_donation_popup, name="Donation Popup", desc="Trigger decision logic (50-login/7-day/60-day rules), hidden env var, counter updates")
    # PURE: in-memory users, never persisted; the profile and the hidden variable set with monkeypatch. No DB, no server.
    add_test(cat, "donation-managed", services_donation_managed, name="Donation Popup on a Managed Instance (A9)", desc="Managed: never shown, whatever the hidden variable, the counters still grow; self-hosted: unchanged", isolation="pure")
    # PURE: the variables set with monkeypatch, the once-per-process log cache emptied around each case. No DB, no server.
    add_test(cat, "legal-links", services_legal_links, name="Legal Links (A9)", desc="LIBREFOLIO_TOS_URL/PRIVACY_URL by the rule of env_url, published never raising, an invalid one logged once without its secret", isolation="pure")
    add_test(cat, "date-sentinel", services_date_sentinel, name="Date Sentinel", desc="resolve_date_sentinels min/max/passthrough, broker filter")
    add_test(cat, "file-preview", services_file_preview, name="File Preview", desc="CSV/Excel/text preview detection helpers")
    add_test(
        cat,
        "fx-sync-service",
        services_fx_sync,
        name="FX Sync Orchestration",
        desc="_is_date_within_sync_range (N83: an old rate is kept too, no 1900-01-01 floor; D2: no rate after the sync's end, weekend kept), _process_route/_compute_multi_step",
        exclusive_because="an autouse fixture truncates fx_rates and fx_conversion_routes before every test, so any concurrent unit reading rates or routes loses them mid-test",
    )
    add_test(
        cat,
        "fx-sync-single-flight",
        services_fx_sync_single_flight,
        name="FX Sync, One Per Pair (81 U35)",
        desc="The registry of the pairs being synced (alphabetical keys, atomic claim, released on any end), POST /fx/currencies/sync refusing a second sync of a pair with 409 fx_sync_in_progress (pair and started_at) and never starting it, two different pairs syncing at once, USD-EUR and EUR-USD one pair, a request over several pairs refused whole claiming none, a refused date range and a failed sync holding nothing; the weekly job's claim_free_pairs. The route is mounted on a private app served in process; sync_pairs_bulk is a double behind a gate the test opens",
        # PURE: no lane database, no server, no network; the registry is cleared around every test.
        isolation="pure",
    )
    add_test(cat, "provider-registry-misc", services_provider_registry_misc, name="Provider Registry Helpers", desc="auto_discover, register, get_provider_instance, BRIM plugin detection")
    add_test(cat, "scheduler-joblog-misc", services_scheduler_joblog_misc, name="Scheduler Job Log Helpers", desc="read_entries, _rotate_if_needed")
    add_test(cat, "scheduler-joblog-builders", services_scheduler_joblog_builders, name="Scheduler Job Log Builders", desc="append/rotate/read round trip, entry builders, SyncStatus StrEnum guard")
    add_test(cat, "scheduler-settings-misc", services_scheduler_settings_misc, name="Scheduler Settings TZ Conversion", desc="_local_times_to_utc")
    add_test(cat, "ai-export", services_ai_export, name="AI Export", desc="Component runtime, datasets, analyses, financial/technical builders, and temporal policy")
    add_test(
        cat,
        "ai-export-pure",
        services_ai_export_pure,
        name="AI Export Pure Contracts",
        desc="Payload/aggregate invariants, observed FX math, shared technical helpers",
        isolation="pure",
    )
    add_test(
        cat,
        "ai-export-period-bounds",
        services_ai_export_period_bounds,
        name="AI Export Period Bounds",
        desc="R13-SEC7-1: the period a snapshot hands its components ends at tomorrow at the latest and spans 100 years at most (mocked session, test-owned registry)",
        isolation="pure",
    )
    add_test(
        cat,
        "ai-export-one-at-a-time",
        services_ai_export_one_at_a_time,
        name="AI Export One at a Time",
        desc="EX-P5: one export at a time per process, first come first served; a failed, cancelled or stuck export lets the next one start, a waiting one holds no database connection, and either stops when its page closes (own temporary database)",
        isolation="pure",
    )
    add_test(
        cat,
        "ai-export-processes",
        services_ai_export_processes,
        name="AI Export Processes",
        desc="EX-P7c: the indicators of five assets or more shared out among processes, with the bytes of the server alone; how many, LIBREFOLIO_AI_EXPORT_PROCESSES, the database free meanwhile, and an export that stops ends its processes (own temporary database)",
        isolation="pure",
    )
    add_test(
        cat,
        "ai-export-build-ahead",
        services_ai_export_build_ahead,
        name="AI Export Sections Built Ahead",
        desc="EX-P7c: while other processes compute the held assets' indicators the server builds the other sections; the same sections, error and diagnostics as an export built in one row, for every mix of required, optional and failing sections",
        isolation="pure",
    )
    add_test(
        cat,
        "provider-errors",
        services_provider_errors,
        name="Provider Error Paths",
        desc="justETF, Borsa Italiana, Yahoo Finance, SNB, BOE, FED and ECB when the source misbehaves or refuses for too many requests (every client doubled); a value that is no number skips its line only (X-R50, X-R52); FED and BOE read each currency from its series, in the direction the bank quotes it, NORGES divides each series by its unit, NBU keeps every day under its exchangedate, BOC reads one Valet group for every currency, BDI refuses a series not quoted per 1 EUR, BCB checks each row's code and symbol (lane 75)",
        isolation="pure",
    )
    add_test(
        cat,
        "yahoo-finance-bulk",
        services_yahoo_finance_bulk,
        name="Yahoo Finance Bulk Current Values (project 76, C5)",
        desc="Yahoo's current values in one v7 quote request: same value, currency and exchange-zone date as the single read on the recorded response, one request for all symbols, an unreturned symbol answers nothing, previous-close fallback and NO_DATA, a 429 raised once and never retried, ISIN resolved to its symbol, wrong identifier type refused per item, capability flags",
        # PURE: the recorded v7 response served by a replaced YfData.get_raw_json and a fake yf; no DB, no server, no network.
        isolation="pure",
    )
    add_test(
        cat,
        "yahoo-search-crypto-eur",
        services_yahoo_search_crypto_eur,
        name="Yahoo Search, a Crypto's Euro Ticker (project 76, Y1)",
        desc="Y1: a crypto's -EUR twin right after its -USD row when Yahoo quotes it in EUR, every twin asked in one v7 request; nothing asked without a crypto, with the twin listed, or without the v7 helper; a twin not returned or not in EUR adds no row; the extra request failing (an error or a 429) leaves the search as it was",
        # PURE: a fake yf (Search, Ticker) and a replaced YfData.get_raw_json; no DB, no server, no network.
        isolation="pure",
    )
    add_test(cat, "borsa-italiana-search", services_borsa_italiana_search, name="Borsa Italiana Search", desc="Single-fetch search, IT+EN variants, ISIN direct hit (engine mocked)")
    add_test(cat, "borsa-italiana-funds", services_borsa_italiana_funds, name="Borsa Italiana Funds", desc="Mutual-fund NAV via codice_fondo detail page + resolve_url (scraper mocked)")
    add_test(cat, "web-link-finder", services_web_link_finder, name="Web Link Finder", desc="find_candidate_urls + search orchestration augmentation (ddgs mocked)")
    add_test(
        cat,
        "tools-registry",
        services_tools_registry,
        name="Tool Registry",
        desc="Typed plugins, transactional discovery, quarantine and read-only catalog",
        isolation="pure",
    )
    add_test(
        cat,
        "tools-worker-startup",
        services_tools_worker_startup,
        name="Tool Worker Start-up",
        desc="PN-AVVIO: every shipped Tool, a preview and a plan each in a fresh interpreter through the worker's _execute: it answers, no sqlalchemy, sqlmodel, aiosqlite or backend.app.db module is loaded, only its own Tool is built, once, and no snapshot is published; a Tool loaded alone is the published one, byte for byte",
        # PURE: short-lived interpreters on the shipped registry; no DB, no server, no network, no process group signalled.
        isolation="pure",
    )
    add_test(
        cat,
        "tools-lifecycle",
        services_tools_lifecycle,
        name="Tool Lifecycle",
        desc="Owned spawn workers, quotas, ready/ACK, cancellation, the signal of a server that stops (every open item answers), PID identity and full-tree cleanup",
        exclusive_because=("owns native POSIX process groups and exercises forceful teardown and executor quarantine; requires an explicitly leased lifecycle run rather than concurrent shared-backend manual review"),
    )
    add_test(
        cat,
        "tools-process-one",
        services_tools_process_one,
        name="Tool Clean-up in a Container",
        desc="A worker ended before its helpers, on a server that is process 1 or runs under one that collects nobody: the clean-up ends at once and the place comes back; two Rebalancer plans interrupted, by the user and by a crash, lose no place and a third is answered; a process still running in the group is never taken for an ended one",
        # PURE: every process is started by the test; an interpreter of its own takes the duties of process 1; no lane port, no DB.
        isolation="pure",
    )
    add_test(
        cat,
        "tool-settings-contract",
        services_tool_settings_contract,
        name="Tool Settings Contract",
        desc="CP12 X5-4b: FAMILY_RULES['tool'] (personal ok, secret refused), ToolPlugin inherits the settings mixin, the registry validates the declaration when it builds the definition (invalid_settings quarantine, siblings untouched, claims per tool code, test_only withheld outside test mode), the default is the old behaviour, ToolWorkerJob.settings pickles and the worker binds it, an unconfigured Tool is service_unavailable without a worker, compute_tools resolves bound_settings_for_batch for the caller",
        isolation="pure",
    )
    add_test(
        cat,
        "tool-settings-runtime",
        services_tool_settings_runtime,
        name="Tool Settings Resolution",
        desc="CP12 X5-4b on a private DB: configure_instance(plugin_code), bound_settings_for a tool code, bound_settings_for_batch (instance and user values, per tool code, no read for a Tool without fields), the catalogue lists Tools by tool code, writes with family=tool (scopes, bounds, env lock, all or nothing)",
        isolation="pure",
    )
    add_test(
        cat,
        "tool-settings-lifecycle",
        services_tool_settings_lifecycle,
        name="Tool Settings Lifecycle",
        desc="CP12 X5-4b with real spawn workers: the plugin sees the value the parent delivered, the defaults when none, the values of its own tool code, never another caller's; an unconfigured Tool starts no worker while its sibling runs",
        exclusive_because=("starts real multiprocessing spawn workers that own native POSIX process sessions and the executor's process-wide pool, like tools-lifecycle; run it in the same leased resource slot, never beside other process-owning units"),
    )
    add_test(cat, "all", services_all, test_names=False, name="All Services Tests", desc="Run all service tests")
    registry["services"] = cat
