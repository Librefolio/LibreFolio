"""Frontend Portfolio tests: data quality, broker icons, and risk analysis."""

import subprocess

from . import _common
from ._common import Colors, _get_category_tests_for_all, _run_test_suite, print_error, print_section, print_success
from ._coverage import vitest_env
from ._frontend_common import _ensure_db_populated, _ensure_frontend_build, _ensure_test_users, _run_playwright, reset_setup_scope


def front_portfolio_banners(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run DataQualityBanner E2E tests (dashboard + asset detail + FX detail)."""
    print_section("Frontend Portfolio DataQualityBanner Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/data-quality-banners.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard_cache(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Dashboard page cache E2E tests (R2 / N, phase 1)."""
    print_section("Frontend Portfolio Dashboard Page Cache Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-cache.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_allocation_tab(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Allocazione» tab E2E tests (lane 80, #89): Dashboard and broker page, filters, dimensions, history, privacy."""
    print_section("Frontend Portfolio Allocazione Tab Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    # Both projects: the filter panel is a column on a wide screen and a popover on a phone, and the spec drives each.
    return _run_playwright("portfolio/allocation-tab.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_portfolio_page_busy(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the page busy E2E tests (Y11, decision 48): the Refresh button waits for its own page's big requests."""
    print_section("Frontend Portfolio Page Busy Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/page-busy.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_price_refresh(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Updating prices…» E2E (workstream Z, lots Z5, Z-13 and Z-14): the notice while a stubbed catch-up runs, then the open page asking for its report again, and a price page asking for its prices again."""
    print_section("Frontend Portfolio Price Refresh Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/price-refresh-reload.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_lazy_report_retry(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the lazy report retry E2E (backlog Y-24): a failed P&L candles or contribution request is asked again 2, 4 and 8 s after each failure, four times at most, on the page clock."""
    print_section("Frontend Portfolio Lazy Report Retry Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/lazy-report-retry.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_allocation_negative_cash(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the negative-cash allocation E2E tests (Y10, decision 49)."""
    print_section("Frontend Portfolio Negative Cash Allocation Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/allocation-negative-cash.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_default_currency(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the starting-currency E2E tests: pages open in the user's Default Currency, not the instance's."""
    print_section("Frontend Portfolio Default Currency Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/default-currency.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_stale_price_banner(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the STALE_PRICE dashboard banner E2E test (D8) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Stale Price Banner Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/stale-price-banner.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_data_quality_legacy(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the MISSING_COST_BASIS legacy-rows E2E test (release item 22) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Data Quality Legacy Rows Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/data-quality-legacy.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_data_quality_real(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the data-quality E2E tests on real data (items 21-23 of release 1.2) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Data Quality Real-Data Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/data-quality-real.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_foreign_cash_real(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the foreign-cash E2E test on real data (release 1.2, gap 2: FX on cash row, daily revaluation) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Foreign Cash Real-Data Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/foreign-cash-real.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_yield_on_cost_real(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Yield on Cost E2E tests on real data (release 1.2, gap 4: YOC per asset and broker in the holdings) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Yield on Cost Real-Data Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/yield-on-cost-real.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_short_position_real(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the short-position E2E tests on real data (release 1.5, SH-5) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Short Position Real-Data Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/short-position-real.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_broker_list_failed(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the unread Broker list E2E (BRK-2) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Broker List Failed Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/broker-list-failed.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_broker_filter_label(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the dashboard broker-filter label E2E test (K step 15, item b) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Broker Filter Label Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-broker-filter-label.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard_live_prices(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Dashboard live-prices E2E (FB-28) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Dashboard Live Prices Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-live-prices.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_broker_icons(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run dashboard broker icon fallback E2E tests."""
    print_section("Frontend Portfolio Broker Icon Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/broker-icons.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_instance_icons(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the E2E tests of the icons served by the instance."""
    print_section("Frontend Instance Icon Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/instance-icons.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard_grouping(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Globale / Broker» switch E2E tests of Dashboard › Positions (project 74)."""
    print_section("Frontend Portfolio Dashboard Grouping Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-grouping.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run dashboard chart + view-matrix E2E tests (PositionsPanel 2x2, AllocationPanel)."""
    print_section("Frontend Portfolio Dashboard Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard_tx_writer(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The Dashboard's Transactions tab writes as a broker's tab does: bar, checkboxes, pencil, Bulk, reports (project 66, TL-13b)."""
    print_section("Frontend Portfolio Dashboard Transactions Writer Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-tx-writer.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard_growth_long_history(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the growth chart's resolution badge on a 26-year served history (Y2 FB-6)."""
    print_section("Frontend Portfolio Dashboard Growth Long History Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-growth-long-history.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard_growth_operations(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the marks of the user's operations on the growth chart (CO-1)."""
    print_section("Frontend Portfolio Dashboard Growth Operations Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-growth-operations.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_dashboard_coupons(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Dashboard's coupon calendar card over an invented section served on the real report (PF-C6)."""
    print_section("Frontend Portfolio Dashboard Coupons Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/dashboard-coupons.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_chart_pixel_ratio(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the chart pixel-density E2E (DV) on the desktop project, the runner default: the Dashboard's charts follow a change of the screen's density in place, and a chart opened after it is born at the new one."""
    print_section("Frontend Portfolio Chart Pixel Density Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/chart-pixel-ratio.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_privacy_masking(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the privacy-masking E2E tests on desktop and mobile — the header toggle exists on both."""
    print_section("Frontend Portfolio Privacy Masking Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/privacy-masking.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_portfolio_store_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Portfolio store unit tests (Vitest).

    portfolioStore, portfolioMutation, lotsAnalysisStore, dashboardViewStore, and pageBusy (Y11): the
    «big» requests a page's Refresh button spins on, their per-token timeout and the reset on a route change.
    Also lazyReportRetry (Y-24): when a failed lazy section of the report — the P&L candles, the contribution —
    may be asked again: 2, 4 and 8 s after each failure, four requests at most per scope.
    """
    print(f"\n{Colors.BLUE}Running: Portfolio store Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/stores/portfolio/portfolioStore.test.ts",
            "src/lib/stores/portfolio/portfolioMutation.test.ts",
            "src/lib/stores/portfolio/portfolioMutation.currentPrices.test.ts",
            "src/lib/stores/portfolio/currentPriceChange.test.ts",
            "src/lib/features/brokers/lots/lotsAnalysisStore.test.ts",
            "src/lib/features/dashboard/dashboardViewStore.test.ts",
            "src/lib/stores/app/pageBusy.test.ts",
            "src/lib/features/portfolio-view/lazyReportRetry.svelte.test.ts",
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Portfolio store Vitest unit tests - PASSED")
        return True

    print_error(f"Portfolio store Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_risk_benchmark_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Risk benchmark store unit tests."""
    print(f"\n{Colors.BLUE}Running: Risk benchmark store Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        ["npx", "vitest", "run", "src/lib/features/risk/riskBenchmarkStore.test.ts"],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Risk benchmark store Vitest unit tests - PASSED")
        return True

    print_error(f"Risk benchmark store Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
    return False


def front_portfolio_risk_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Risk store unit tests."""
    print(f"\n{Colors.BLUE}Running: Risk store Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        ["npx", "vitest", "run", "src/lib/features/risk/riskStore.test.ts"],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Risk store Vitest unit tests - PASSED")
        return True

    print_error(f"Risk store Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_trajectory_layers_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run trajectory layers unit tests."""
    print(f"\n{Colors.BLUE}Running: Trajectory layers Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        ["npx", "vitest", "run", "src/lib/features/risk/trajectoryLayers.test.ts"],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Trajectory layers Vitest unit tests - PASSED")
        return True

    print_error(f"Trajectory layers Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_trajectory_store_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run trajectory store unit tests."""
    print(f"\n{Colors.BLUE}Running: Trajectory store Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        ["npx", "vitest", "run", "src/lib/features/risk/trajectoryStore.test.ts", "src/lib/features/risk/trajectoryStore.reactive.svelte.test.ts"],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Trajectory store Vitest unit tests - PASSED")
        return True

    print_error(f"Trajectory store Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_risk_request_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Risk request-builder unit tests."""
    print(f"\n{Colors.BLUE}Running: Risk request builder Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        ["npx", "vitest", "run", "src/lib/features/risk/simulationParameters.test.ts"],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Risk request builder Vitest unit tests - PASSED")
        return True

    print_error(f"Risk request builder Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_allocation_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run allocation chart colour-hierarchy unit tests (Vitest)."""
    print(f"\n{Colors.BLUE}Running: Allocation colour hierarchy Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/utils/__tests__/colors.test.ts",
            "src/lib/components/charts/__tests__/allocationHierarchy.test.ts",
            "src/lib/components/charts/__tests__/allocationRings.test.ts",
            "src/lib/components/charts/AllocationPieChart.test.ts",
            "src/lib/components/charts/assetPieIcons.test.ts",
            "src/__tests__/palettes.test.ts",
            "src/lib/features/dashboard/AllocationHistoryChart.test.ts",
            "src/lib/features/dashboard/AllocationHistoryChart.negativeCash.test.ts",
            "src/lib/features/dashboard/AllocationHistoryChart.steps.test.ts",
            "src/lib/features/dashboard/allocationHistorySteps.test.ts",
            "src/lib/features/dashboard/allocationHistoryData.test.ts",
            "src/lib/features/dashboard/AllocationPanel.negativeCash.test.ts",
            "src/lib/features/dashboard/AllocationPanel.noShares.test.ts",
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Allocation colour hierarchy Vitest unit tests - PASSED")
        return True

    print_error(f"Allocation colour hierarchy Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_chart_safety_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run chart tooltip escaping, chart flag-font and chart pixel-density unit tests, and the gate on the frontend's declared financial-math exceptions (Vitest)."""
    print(f"\n{Colors.BLUE}Running: Chart safety Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/components/charts/AllocationPieChart.tooltipEscape.test.ts",
            "src/lib/components/charts/CandlestickChart.tooltipEscape.test.ts",
            "src/lib/components/charts/PriceChartFull.tooltipEscape.test.ts",
            "src/lib/components/charts/priceChartTooltip.test.ts",
            "src/lib/components/charts/eventTooltipWiring.test.ts",
            "src/lib/features/risk/CorrelationHeatmap.tooltipEscape.test.ts",
            "src/lib/utils/core/escapeHtml.single.test.ts",
            "src/lib/components/charts/chartFlagFont.test.ts",
            "src/lib/components/charts/chartFont.load.test.ts",
            "src/lib/components/charts/chartPixelRatio.test.ts",
            "src/lib/components/charts/drawnText.test.ts",
            "src/lib/components/charts/legendColours.test.ts",
            "src/financialMathExceptions.gate.test.ts",
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Chart safety Vitest unit tests - PASSED")
        return True

    print_error(f"Chart safety Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_risk_levels_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the four-level risk UI pure-logic unit tests."""
    print(f"\n{Colors.BLUE}Running: Risk levels Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/features/risk/levels/levelHelpers.test.ts",
            "src/lib/features/risk/levels/levelMetadata.test.ts",
            "src/lib/features/risk/levels/l1/l1Helpers.test.ts",
            "src/lib/features/risk/levels/l3Helpers.test.ts",
            "src/lib/features/risk/levels/simulationProvenance.test.ts",
            "src/lib/features/risk/levels/l4/simulationModes.test.ts",
            "src/lib/features/risk/levels/l4/simulationHistory.test.ts",
            "src/lib/features/risk/levels/l4/scenarioHelpers.test.ts",
            "src/lib/features/risk/levels/partialNotice.test.ts",
            "src/lib/features/risk/levels/shareFormat.test.ts",
            "src/lib/features/risk/levels/benchmarkBars.test.ts",
            "src/lib/features/risk/levels/riskLevelNav.test.ts",
            "src/lib/features/risk/levels/benchmarkBarsRequests.svelte.test.ts",
            "src/lib/features/risk/riskReturnLevel.test.ts",
            "src/lib/features/risk/levels/l3Trajectory.test.ts",
            "src/lib/features/risk/levels/l3TrajectoryState.svelte.test.ts",
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Risk levels Vitest unit tests - PASSED")
        return True

    print_error(f"Risk levels Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_risk_levels_component(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the four-level risk UI component tests (Vitest + jsdom mount)."""
    print(f"\n{Colors.BLUE}Running: Risk levels component Vitest tests{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/features/risk/levels/l4/L4Replay.test.ts",
            "src/lib/features/risk/levels/l4/L4Simulation.test.ts",
            "src/lib/features/risk/levels/l4/L4Shock.test.ts",
            "src/lib/features/risk/levels/RiskPartialNotice.test.ts",
            "src/lib/features/risk/levels/RiskLevelSection.test.ts",
            "src/lib/features/risk/levels/L2Diversification.test.ts",
            "src/lib/features/risk/BenchmarkSelect.test.ts",
            "src/lib/features/risk/levels/L3RiskAdjusted.test.ts",
            "src/lib/features/risk/levels/L3Trajectory.component.test.ts",
            "src/lib/features/risk/RiskReturnLevelTrajectory.test.ts",
            "src/lib/features/risk/levels/L4WhatIf.test.ts",
            "src/lib/features/risk/levels/l4/TornadoChart.test.ts",
            "src/lib/features/risk/levels/RiskPanelHeader.test.ts",
            "src/lib/features/risk/levels/L3BenchmarkBars.svelte.test.ts",
            "src/lib/features/risk/levels/L3Benchmark.svelte.test.ts",
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Risk levels component Vitest tests - PASSED")
        return True

    print_error(f"Risk levels component Vitest tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_risk_controller_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Risk panel controller unit tests."""
    print(f"\n{Colors.BLUE}Running: Risk panel controller Vitest unit tests{Colors.NC}")
    result = subprocess.run(
        ["npx", "vitest", "run", "src/lib/features/risk/riskPanelController.test.ts"],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-portfolio"),
    )
    if result.returncode == 0:
        print_success("Risk panel controller Vitest unit tests - PASSED")
        return True

    print_error(f"Risk panel controller Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_portfolio_risk(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run portfolio-level Risk analysis E2E tests (Dashboard + Broker Detail)."""
    print_section("Frontend Risk Analysis Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/risk-analysis.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_risk_real(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Risk E2E tests on real data (release 1.2, gap 1: L1 and L4 from a real /risk/query) on the desktop project, the runner default."""
    print_section("Frontend Portfolio Risk Real-Data Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/risk-real.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_risk_lab(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset Global risk laboratory E2E tests."""
    print_section("Frontend Asset Global Risk Lab Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/risk-lab.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_risk_asset_detail(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """
    Run the Asset Detail risk net.

    Asset Detail is parked and must survive the risk redesign unchanged: these
    two tests are what proves it. A red here means the page moved — investigate
    the page, never the assertion.
    """
    print_section("Frontend Risk Asset Detail Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/risk-asset-detail.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_asset_picker_readable(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the asset picker readable-width E2E (85, testlist 03/12) on the desktop project; each test sets its own viewport."""
    print_section("Frontend Asset Picker Readable Width Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("portfolio/asset-picker-readable.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_portfolio_all(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run all Portfolio frontend tests."""
    if _common.nothing_left_to_run("front-portfolio"):
        return _common.consolidated_verdict("front-portfolio")
    reset_setup_scope()
    return _run_test_suite(
        suite_name="All Portfolio Frontend Tests",
        tests=_get_category_tests_for_all("front-portfolio", verbose, ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage),
        verbose=verbose,
        header_msg="All Portfolio Frontend Tests",
        summary_title="Portfolio Frontend Test Summary",
        success_msg="All Portfolio frontend tests passed! 🎉",
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all frontend portfolio test entries."""
    from ._common import add_test, make_category

    cat = make_category(help_text="Frontend Portfolio E2E tests (dashboard banners, broker icons, asset detail, FX detail)", description="""Frontend Portfolio Tests\n\nOptions: --ui, --headed, --debug""")
    add_test(cat, "banners", front_portfolio_banners, name="DataQualityBanner Tests", desc="Banner component: dashboard grouped, asset/FX flat mode", tests="portfolio/data-quality-banners.spec.ts")
    add_test(
        cat,
        "stale-price-banner",
        front_portfolio_stale_price_banner,
        name="Stale Price Banner Tests",
        desc="STALE_PRICE (D8): a provider-priced holding last quoted 10 days ago raises the dashboard warning, and its sync CTA posts one item per affected asset over the dashboard range, stays busy while the sync runs, then reloads the report; V-1: the lots panel already open asks its analysis again by itself once that sync has answered, without a reload — on disposable accounts, with the provider sync intercepted",
        tests="portfolio/stale-price-banner.spec.ts",
    )
    add_test(
        cat,
        "data-quality-legacy",
        front_portfolio_data_quality_legacy,
        name="Data Quality Legacy Rows Tests",
        desc="Item 22 (MISSING_COST_BASIS) with rows an older version left behind — a TRANSFER pair and an ADJUSTMENT adding quantity without cost basis, written into the lane's test DB by backend/test_scripts/test_db/legacy_cost_rows.py — reach the yellow dashboard banner with one link per affected asset, show — for P&L, P&L % and average cost on the units of unknown cost while the paid ones keep their figures, raise the same warning in the lots panel, and the asset link opens the asset page; the broker page shows the same dashes, and a cost of 0 per unit takes the adjustment off the banner — on a disposable account",
        tests="portfolio/data-quality-legacy.spec.ts",
    )
    add_test(
        cat,
        "data-quality-real",
        front_portfolio_data_quality_real,
        name="Data Quality Real-Data Tests",
        desc="Items 21-23 on disposable accounts with real data: a missing FX rate is a banner row with its pair and dates, a dash in the P&L, P&L % and average-cost cells and an issue in the lots panel, until MOCKFX «Sync rates» stores the rate and clears it everywhere (the lots panel already open refreshes by itself); a SPLIT whose incoming adjustment has no cost cannot be retyped (409, P-10), so nothing of unknown cost reaches the dashboard, the lots panel or the broker page, and with a cost of 0 the retype goes through; the unrealized change tooltip splits the period by currency into the asset and the exchange-rate effect",
        tests="portfolio/data-quality-real.spec.ts",
    )
    add_test(
        cat,
        "foreign-cash-real",
        front_portfolio_foreign_cash_real,
        name="Foreign Cash Real-Data Tests",
        desc="Release 1.2, gap 2, on a disposable account with real data: MANUAL EUR-X rates on two days (X reserved per project, NAD on desktop), X cash deposited before the window at one broker and EUR plus an interest at another; the report's other_effects carry one «FX on cash» row of exactly balance × change of the EUR value of 1 X for the X broker, after the unallocated income, none for the EUR broker and no residual (none either over a window where the rate did not move); two reports one day apart show the headline cash, net worth and gain/loss revalued on the day the rate moves, each the sum of the broker cards, with the native balances unchanged; on the Dashboard the net worth reads the revalued cash and Performance × table shows the FX on cash row, keyed by the page's own other_effects order, with the oracle's digits and sign",
        tests="portfolio/foreign-cash-real.spec.ts",
    )
    add_test(
        cat,
        "yield-on-cost-real",
        front_portfolio_yield_on_cost_real,
        name="Yield on Cost Real-Data Tests",
        desc="Release 1.2, gap 4, on disposable accounts with real data: one EUR manual asset bought at two brokers at different costs (WAC 100 and 125), each with its own dividend paid before the dashboard period but inside [T-364, T]; the summary report gives each (asset, broker) row its own available YOC, exactly the oracle (sum of income / quantity held the day before / later splits, over the WAC: 3.00% and 1.20%, where one value per asset would read 2.10%), with its window, first pair date, gross income per unit and no FX, and the Holdings table shows those digits, unsigned, in the YOC column shown by default, on the Dashboard and on the broker page; a position with a dividend but an acquisition without cost (P-10 closed the app's last path, so a legacy ADJUSTMENT-in without a cost written by legacy_cost_rows.py) is unavailable / missing_wac with its income counted, a dash with the info icon and no digit, until an explicit cost of 0 per unit makes it the oracle's 4.00%",
        tests="portfolio/yield-on-cost-real.spec.ts",
    )
    add_test(
        cat,
        "short-position-real",
        front_portfolio_short_position_real,
        name="Short Position Real-Data Tests",
        desc="Release 1.5, SH-5, read-only on the mock's one portfolio with an asset sold short (e2e_user_short), Dashboard and broker page: in Positions its row alone carries the SHORT badge, in the holdings and in the period's table; the line under the overview's pie and under the Allocation tab's chart names it and no other asset; in Risk the diversification question refuses with short_position_open and names it",
        tests="portfolio/short-position-real.spec.ts",
    )
    add_test(
        cat,
        "broker-list-failed",
        front_portfolio_broker_list_failed,
        name="Unread Broker List Tests",
        desc="BRK-2, the Broker list request answered 500 in the browser (nothing written): the Dashboard and the Brokers page show the notice in place of their contents with no «Add broker», Transactions keeps its rows under it and says they may be incomplete, the broker reports of Files show it at the top; «Retry» with the server back brings each page as usual",
        tests="portfolio/broker-list-failed.spec.ts",
    )
    add_test(
        cat,
        "broker-filter-label",
        front_portfolio_broker_filter_label,
        name="Broker Filter Label Tests",
        desc="Dashboard broker filter scoped to one long-named broker (on a disposable account that owns it and one plain broker, all deleted at the end — the shared E2E user is never touched): at the 320 px layout (viewport 320 + the scrollbar gutter measured at load, a 254 px bar on every host) the trigger and the visible part of its label stay inside the bar card and the page does not scroll sideways, the label staying the whole name in the DOM and in the accessible name; at 2560 px (oneRow, room to spare) the whole name is shown unclipped, on arrival and after a trip to the 320 px layout — each absence with its positive control",
        tests="portfolio/dashboard-broker-filter-label.spec.ts",
    )
    add_test(
        cat,
        "dashboard-live-prices",
        front_portfolio_dashboard_live_prices,
        name="Dashboard Live Prices Tests",
        desc="FB-28, on a page clock the test drives (price route answered in the browser, nothing written): a minute after the main report and every minute the Dashboard asks the held assets' current prices and then the summary alone (every other section off, same scope as the report), the net worth on screen is the summary the poll brought, a hidden tab polls nothing and a poll that fell due runs once on return, two minutes without input pause the polls and the next input resumes with one, a period that ended before today polls nothing, and a poll whose prices failed still asks the summary while the next one waits twice as long",
        tests="portfolio/dashboard-live-prices.spec.ts",
    )
    add_test(cat, "broker-icons", front_portfolio_broker_icons, name="Broker Icon Tests", desc="Dashboard positions broker fallback chain", tests="portfolio/broker-icons.spec.ts")
    add_test(
        cat,
        "instance-icons",
        front_portfolio_instance_icons,
        name="Instance Icon Tests",
        desc="A signed icon draws and its form shows the original address, an unreadable one gives way to the briefcase, and pages that only show things ask no other site for an image",
        tests="portfolio/instance-icons.spec.ts",
    )
    add_test(cat, "dashboard-cache", front_portfolio_dashboard_cache, name="Dashboard Page Cache", desc="Return to the Dashboard reuses cached data, shows it while refreshing, owned-broker scope, restored filters, Refresh", tests="portfolio/dashboard-cache.spec.ts")
    add_test(
        cat,
        "allocation-tab",
        front_portfolio_allocation_tab,
        name="Allocazione Tab Tests",
        desc="Lane 80 (#89), read-only on TEST_USER, both projects: the Dashboard tab asks POST /portfolio/allocation over exactly the owned brokers with the first-opening body (no filter, sector) and base + outside + excluded is the net worth; a class switched off narrows the body, shrinks the base tile, shows as a chip (narrow) or an off switch (wide), is stored under the Dashboard's key, survives a reload in the first request and «Rimuovi filtri» restores the first-opening body; an excludable bucket found in the answer is excluded and listed in the excluded box and the table, then switched back; Area, Asset and Sector ask with their dimension, the table shows the answer's slices, a slice with assets opens and closes its detail rows, History asks with include_history; the broker page asks for its own broker whole (apply_ownership_share false), keeps its filters under its own key and leaves the Dashboard's untouched; privacy masks the base amount and keeps the percentage; two presses (a double click, two taps) on a pie arc or a map country, aimed through the chart's own instance, open and flash its row, and with the mouse on a row the pie shows that slice's tooltip (desktop)",
        prereq="TEST_USER owns a broker holding two classes and an asset in an Unknown/Other bucket (populate_mock_data.py)",
        tests="portfolio/allocation-tab.spec.ts",
    )
    add_test(
        cat,
        "page-busy",
        front_portfolio_page_busy,
        name="Page Busy Tests",
        desc="Y11, decision 48 / P3: a page's Refresh button waits for the big requests of its own page, read only from data-busy and disabled, with each request held by page.route until the test lets it through. Dashboard: a period change (the 6M preset, no click on the button) and Refresh keep sync-button busy and disabled until their report is back. Files: Refresh and a tab change keep files-refresh-button busy until the list of the tab is back. A client-side route change leaves the old page's requests behind: with the Dashboard's report still held, the Files button waits for its own first load and is idle once that load is in. Broker detail (Interactive Brokers, by name): Refresh keeps broker-refresh busy until its overview report is back. Brokers list: Refresh keeps brokers-refresh busy until the list of brokers is back. Transactions: Refresh keeps tx-refresh-button busy until the list of transactions is back. P3 on the Dashboard and on the broker detail: the reload in background after a stubbed price catch-up never makes the button wait, from its send to its landing (every data-busy value recorded in the page), while a 6M period change in the same page does. N55 (pageBusy.join), on a view saved through the panel's own toggles: the Dashboard on P&L candles and a broker's positions tab on Performance — the candles and the contribution the background reload cascades into run alone, the button idle while they are held too, while those a 6M period change cascades into join its token and keep the button busy once the period's own report is back, until they land. Asset pages: an asset's Refresh and a period change wait for the chart, the reload after the page's own Sync never does (a period change is its control), and the Correlation tab's «Reload All» waits for its sections",
        tests="portfolio/page-busy.spec.ts",
    )
    add_test(
        cat,
        "price-refresh",
        front_portfolio_price_refresh,
        name="Price Refresh E2E",
        desc="Lots Z5, Z-13, Z-18 and Z-14, desktop: a stubbed catch-up (the status route answered in the browser, the header set on real answers) shows the instance notice while a job runs and hides it at idle; once a catch-up that updated something is over, the open Dashboard and a broker's page ask for their report again, once, with no navigation; none when no job was seen running or nothing was updated; through that reload in background neither the Dashboard's root nor a Refresh button says busy (data-busy recorded in the page), the Positions tab's contribution included, while a Refresh the user asks for does; back in-app after a catch-up that updated something, the asset detail asks again the prices of the range it had loaded and the FX detail its rates, while without a catch-up the session cache answers (Z-14); Y5-1 / Z-15: the views already open reload by themselves after a catch-up that updated something, in silence (no busy on the page root or a Refresh button, no skeleton, the figures stay): the Dashboard's risk panel and lots panel, the asset detail, the FX detail, the asset list and the FX list; and back in-app the price pages draw the stale points at once and ask again in background",
        tests="portfolio/price-refresh-reload.spec.ts",
    )
    add_test(
        cat,
        "lazy-report-retry",
        front_portfolio_lazy_report_retry,
        name="Lazy Report Retry Tests",
        desc="Backlog Y-24, desktop, on the page clock (page.clock: installed before the page opens, frozen once it has settled, moved only by runFor): a P&L candles or contribution request that POST /portfolio/report fails — answered 500 in the browser by its body, every other report let through — is not asked again while the clock stands still, then once 2, 4 and 8 s after each failure, not 1 ms before, four requests in all and none over a further minute; counted exactly by the stub and by an init script in the page (sent, and back one task after loadend), each absence read after the presence of the request before it. Dashboard: P&L → Candles, then a 6M period change asks them again, once, for the new period; a request that fails once is asked again 2 s later and its candles are drawn (the ECharts option), with no request more; Positions → Performance, then the Refresh button asks the contribution again, once. Broker detail (Interactive Brokers, by name; legacy mode): P&L → Candles, then its Refresh asks them again; Positions → Performance, then a 6M period change asks the contribution again; and, from a review of the first cure, P&L → Candles with the candles request held at the network: a 6M period change meanwhile, that request then failing, asks the new period's candles, once, and draws them; leaving Candles for Line and coming back meanwhile, its failure is not asked again at once nor 1 ms before 2 s, and exactly once at 2 s. Read-only: TEST_USER's seeded data",
        tests="portfolio/lazy-report-retry.spec.ts",
    )
    add_test(
        cat,
        "allocation-negative-cash",
        front_portfolio_allocation_negative_cash,
        name="Negative Cash Allocation",
        desc="Decision 49 on an intercepted report: the type and sector tabs state the overdraft under the pie, signed and in the display currency, masked under privacy with the sign kept; the pie draws no arc for the cash; without the interception no note",
        tests="portfolio/allocation-negative-cash.spec.ts",
    )
    add_test(
        cat,
        "dashboard-grouping",
        front_portfolio_dashboard_grouping,
        name="Dashboard Positions Grouping",
        desc="Project 74: the «Globale / Broker» switch of Dashboard › Positions — Broker by default, Globale one row per asset (Portfolio and Period), the chart asks the asset summed over its brokers (broker_id null), the choice survives a reload, no switch on a broker's page",
        prereq="TEST_USER holds an asset at two owned brokers (populate_mock_data.py)",
        tests="portfolio/dashboard-grouping.spec.ts",
    )
    add_test(cat, "dashboard", front_portfolio_dashboard, name="Dashboard Chart Tests", desc="PositionsPanel 2x2 view matrix (treemap + perf chart), toggle persistence, AllocationPanel now/history, loading state", tests="portfolio/dashboard.spec.ts")
    add_test(
        cat,
        "dashboard-tx-writer",
        front_portfolio_dashboard_tx_writer,
        name="Dashboard Transactions Writer Tests",
        desc="Project 66 TL-13b: the Dashboard's Transactions tab writes as a broker's tab does — the bar's five commands as tall as Columns at 1280 and 375 px, checkboxes on the user's rows, the view's pencil opening the Bulk in edit, «Add transaction» starting on the one broker of the filter (none with both), «Uploaded reports» with one section per broker; on the seeded book, a pair with its other leg in a view-only broker has no checkbox — on disposable accounts with two owned brokers",
        tests="portfolio/dashboard-tx-writer.spec.ts",
    )
    add_test(
        cat,
        "dashboard-growth-long-history",
        front_portfolio_dashboard_growth_long_history,
        name="Dashboard Growth Chart, 26-Year History",
        desc="A served one-step-a-day history of 26 years: the growth chart groups the days and its resolution badge says how (Y2 FB-6)",
        tests="portfolio/dashboard-growth-long-history.spec.ts",
    )
    add_test(
        cat,
        "dashboard-growth-operations",
        front_portfolio_dashboard_growth_operations,
        name="Dashboard Growth Chart, the User's Operations",
        desc="The marks of the operations on the growth chart (CO-1): a mouse and a finger (375 px) open a mark's list, off takes the marks and their request away, Income keeps the button off with its reason",
        tests="portfolio/dashboard-growth-operations.spec.ts",
    )
    add_test(
        cat,
        "dashboard-coupons",
        front_portfolio_dashboard_coupons,
        name="Dashboard Coupon Calendar Card",
        desc="PF-C6: the report's coupon_calendar section is served with an invented one (two bonds, a month with two coupons, a coupon not recorded, a date-only coupon, a bond without a calendar); the card opens on the bars, remembers the lanes form across a reload, a click or Enter on a table row opens the asset's profile tab, no card for a section with no bond or none, no horizontal overflow at 375 px, where no table cell but the asset's cuts its content and the table scrolls inside its card, and with «a» six months ago the card says so and «next» is the first coupon after it. Read-only: only the response is replaced",
        prereq="Login working; TEST_USER's seeded Dashboard loads (populate_mock_data.py)",
        tests="portfolio/dashboard-coupons.spec.ts",
    )
    add_test(
        cat,
        "chart-pixel-ratio",
        front_portfolio_chart_pixel_ratio,
        name="Chart Pixel Density Tests",
        desc="DV, desktop Chromium: the screen's density changed at runtime through the test's own CDP session (Emulation.setDeviceMetricsOverride, the same viewport and screen, deviceScaleFactor 2), no reload. The Dashboard's charts created through chartInitOptions (the growth chart, the allocation pie, the allocation history when drawn) go from 1x to 2x and back to 1x in place — every canvas's backing store over its CSS box, the same instance ids, the same canvas nodes — once the page has received the resolution media query's change: fired by Chromium (a probe of the test's own, read after two rendering updates, for up to 5 s), or else dispatched by the test on the app's own latest resolution query, recorded by an init script that wraps window.matchMedia (Chromium fired none under the override in the slot of 19/10: a density-change annotation, never a failure), the app arming its query again on the new density; the allocation pie of another dimension, opened after the change, is born at 2x. PriceChartFull and CandlestickChart, exempt from chartInitOptions until their batch, are not on the Dashboard. Read-only",
        prereq="Login working; TEST_USER's seeded Dashboard draws its growth chart and its allocation pie (populate_mock_data.py)",
        tests="portfolio/chart-pixel-ratio.spec.ts",
    )
    add_test(
        cat,
        "default-currency",
        front_portfolio_default_currency,
        name="Default Currency Tests",
        desc="Dashboard, broker list and detail, the assets risk panel and the FX AI Export start in the user's Default Currency, the instance's only as a fallback; a remembered dashboard pick still wins",
        tests="portfolio/default-currency.spec.ts",
    )
    add_test(
        cat,
        "privacy-masking",
        front_portfolio_privacy_masking,
        name="Privacy Masking Tests",
        desc="Header privacy toggle, in place both ways, desktop and mobile: dashboard KPIs, cash and positions, broker cards (R20), broker detail balances, positions and FIFO lots (partial lot ••• (NN%)), lot custody modal and transactions hide the number and keep currency and sign; held quantities hide in positions and lots, while unit prices, WAC, opening prices, percentages, counts, absent values and transaction quantities stay readable; a route mounted with privacy on is masked and the preference survives a reload",
        tests="portfolio/privacy-masking.spec.ts",
    )
    add_test(cat, "risk-unit", front_portfolio_risk_unit, test_names=False, name="Risk Store Unit Tests", desc="Request-key cache, account isolation, invalidation and capability checks", tests="src/lib/features/risk/riskStore.test.ts")
    add_test(
        cat,
        "trajectory-layers-unit",
        front_portfolio_trajectory_layers_unit,
        test_names=False,
        name="Trajectory Layers Unit Tests",
        desc="Layers offered by the catalog, what a write ages, and the join of the answers into one point per asset and day",
        tests="src/lib/features/risk/trajectoryLayers.test.ts",
    )
    add_test(
        cat,
        "trajectory-store-unit",
        front_portfolio_trajectory_store_unit,
        test_names=False,
        name="Trajectory Store Unit Tests",
        desc="Which layers each change asks again, old tracks kept while new ones travel, refusals, failures, shared requests, account isolation, and what a page redraws",
        tests="src/lib/features/risk/trajectoryStore.test.ts, src/lib/features/risk/trajectoryStore.reactive.svelte.test.ts",
    )
    add_test(
        cat,
        "risk-request-unit",
        front_portfolio_risk_request_unit,
        test_names=False,
        name="Risk Request Builder Unit Tests",
        desc="What the request actually carries: the simulation process is chosen by the caller rather than hard-coded, each mode carries its own seed field and forbids the other one, and the legacy aliases keep their documented geometric-Brownian default",
        tests="src/lib/features/risk/simulationParameters.test.ts",
    )
    add_test(cat, "risk-benchmark-unit", front_portfolio_risk_benchmark_unit, test_names=False, name="Risk Benchmark Store Unit Tests", desc="One benchmark shared by every scope: user scoping, reload survival, corrupt-value rejection", tests="src/lib/features/risk/riskBenchmarkStore.test.ts")
    add_test(
        cat, "risk-controller-unit", front_portfolio_risk_controller_unit, test_names=False, name="Risk Panel Controller Unit Tests", desc="Signature invalidation with in-flight preservation, generation guards, catalog error vs pending", tests="src/lib/features/risk/riskPanelController.test.ts"
    )
    add_test(
        cat,
        "risk-levels-component",
        front_portfolio_risk_levels_component,
        test_names=False,
        name="Risk Levels Component Tests",
        desc="L4 historical replay mounted in jsdom over a real panel controller: the composition total is withheld rather than degraded to a dash when the scope carries no aggregate return (and is still stated when a weighted replay came out flat at 0.0), and the audit sentence names the treatment the payload actually carries — the omitted-from-replay wording as soon as one exclusion was omitted, the carried-at-zero-return wording when every exclusion was a zero-return residual, when nothing was excluded, and when the payload carries no excluded list at all. Which of the two keys was selected is proved by resolving both from the shipped catalogue instead of pinning a translated sentence; the one partial notice above the levels, mounted in jsdom: nothing when there is nothing to disclose; the causes first, then the measurements they affected; its tone informative only when every cause states a holding with no price source, amber for anything else, a cause nobody stated included; its title naming that cause when the tone is informative and something came back partial, else the partial title, else the notes title when only warnings on whole results are left (the three keys guarded in the four catalogues); each measurement a chip named by its label, else its catalogue name, else its raw code, grouped under the question of the level that renders it, in page order, with the unplaced ones last and never dropped; each reason once with its arity, and never a key on screen; the uncovered card of L2, mounted alone: there with an ok or a partial contribution, and absent, with its residual line and its card grid, when the contribution is missing, unavailable or failed, never a zero standing in for an unknown; and the frame around one level, mounted alone: a measurement that did not come back whole is named in its health line by its label when it has one, else by its catalogue name found through the shared camelCase rule (historical_var as risk.analytics.historicalVar.name, never the raw code a key built without the rule falls back to); and the one benchmark picker every Risk surface mounts: it opens on the shared choice (a stored id it cannot confirm — a deleted asset or a list that did not load — reads as unknown and stays stored), publishes its resolution state (none, pending, set, unknown) with the resolved id and whether the page measures it, leaves out only what the page measures while keeping the current choice listed and flagged by risk.benchmark.measuredHere, lists benchmarks first, writes the shared store before value and onchange, and never lets a late check overwrite a choice made meanwhile; and the portfolio's L3 mounted alone over a payload: the table in place of the four cards, titled with the question and the perimeter it read, the portfolio's row first and marked as itself, a benchmark nobody holds added second, or the held one moved up second keeping its holding's cells with beta and correlation not applicable, each figure from its own part of the payload (the dot's pair, the drawn KPI's ratios, the comparison's beta and correlation), a ratio the payload does not carry a plain dash with no tooltip, the weight column always and beta and correlation only with a measured benchmark, the return's short title with the full name opening its tooltip and listed in the column menu, every figure column as wide as its title, one selection shared by a row and its dot, and the notes under the chart in reading order; the L4 tool selector (D377): nothing open on a first visit, each added tool in the fixed observed, assumed, modelled order and remembered per user in this browser, the close button dropping the tool with its answer, and a single supplied tool shown at once with no selector; the scenario table that replaces the bars (D376): one row per holding in the given order with its key on the asset cell, a column only where some row has a value, and the bars on one shared scale; and the risk panel header's data-quality banner (TC-23, Q-TC23-1), mounted over a stubbed add-pair dialog: an add_fx_pair chip opens the dialog on its own pair and the next chip on its own, the one button of an issue with no pair opens it empty, oncreated and onsynced each reload the answer once, an add chip never navigates while a navigate_fx chip still opens its pair's page; and the benchmark block and the yearly bars of L3 ask the comparison against the portfolio's own series, never against today's composition, and the moving risk/return view mounted over a stand-in state and chart: the time bar, the written date and weights, the absent rows and their notes",
        tests="src/lib/features/risk/levels/l4/L4Replay.test.ts, src/lib/features/risk/levels/l4/L4Simulation.test.ts, src/lib/features/risk/levels/RiskPartialNotice.test.ts, src/lib/features/risk/levels/RiskLevelSection.test.ts, src/lib/features/risk/levels/L2Diversification.test.ts, src/lib/features/risk/BenchmarkSelect.test.ts, src/lib/features/risk/levels/L3RiskAdjusted.test.ts, src/lib/features/risk/levels/L3Trajectory.component.test.ts, src/lib/features/risk/RiskReturnLevelTrajectory.test.ts, src/lib/features/risk/levels/L4WhatIf.test.ts, src/lib/features/risk/levels/l4/TornadoChart.test.ts, src/lib/features/risk/levels/RiskPanelHeader.test.ts, src/lib/features/risk/levels/L3BenchmarkBars.svelte.test.ts, src/lib/features/risk/levels/L3Benchmark.svelte.test.ts",
    )
    add_test(
        cat,
        "risk-levels-unit",
        front_portfolio_risk_levels_unit,
        test_names=False,
        name="Risk Levels Unit Tests",
        desc="Four-level pure logic: L1 scale of harm (CVaR leads, omission never zero-fill, required-recovery asymmetry), L1 tail readings (underwater curve pre-scaled to percent because the chart converts nothing, VaR cut located by half-open inequality and kept when it is exactly zero, worst-realization null honoured as a refusal rather than zero-filled), L2 weight-vs-contribution divergence ordering with negative contributions, L3 figure collection plus the perimeter choice (current composition preferred, historical fallback, perimeter read from the payload even when it contradicts the wave) and the risk/return points (portfolio sized as the whole, assets by un-renormalized weight, cash never plotted), L4 simulation modes with the seed each one carries, L4 drift uncertainty applied to the median and the band it is compared against, L4 simulation history period kept inside the common history and never after today (RSK-SIM1), L4 simulation provenance read from the payload instead of asserted in a translation string, L4 scenario presets and tornado ordering by signed damage, level provenance collapsed by agreement so a disagreement about the window splits instead of being represented by one analytic, and catalogue values degraded to the backend token rather than to a printed i18n key; backend warnings worded through their own i18n key and params (the catalogue sentence when it formats, the backend sentence otherwise — never the key, never raw ICU braces from a missing value, checked for every risk.warnings sentence with arguments read off en.json at test time, with plausible values and without them; a list the backend did not join reads like one it did, any other non-scalar value is left out rather than printed) and reasons deduplicated by the worded sentence, while the one-argument call keeps its verbatim output byte for byte; the one partial notice above L1–L3 (decision of 24/09): one entry per instance with the first one kept, so historical_kpi read by L1 and L3 is counted once and its warning once, only partial results named (per instance, the two VaR horizons told apart by their labels), warnings deduplicated by sentence with their arity, level health reduced to what did not come back at all, and analytic names keyed by the camelCase rule for every name the catalogue ships; and a share of the portfolio worded by its size, so a small one is never printed as zero: from 1% up the caller's own decimals, below it one decimal, below 0.1% two, «< 0.01%» (or «> -0.01%») where two would still read zero, joined by a no-break space, and only a true zero as zero; and the shared L3 table's pure rules: a figure column as wide as its title as DataTable draws it (upper-case, letter-spaced, with its padding and sort icon, rounded up) and no wider, one id per row and per dot (the portfolio and a benchmark nobody holds added as ref-portfolio and ref-<id>, a held benchmark keeping its holding's ids, a dot without a row selecting nothing), the portfolio then the benchmark opening the table with every other row in the page's order, and the notes under the chart in reading order, each only where it applies and never describing a line that is not drawn, and the moving risk/return view: its pure rows (one instant of the trajectory, absences and their words, the window presets and their limits) and its state (one question per choice, the young portfolio's fallback window once per period, a reload asked in silence)",
        tests="src/lib/features/risk/levels/levelHelpers.test.ts, src/lib/features/risk/levels/levelMetadata.test.ts, src/lib/features/risk/levels/l1/l1Helpers.test.ts, src/lib/features/risk/levels/l3Helpers.test.ts, src/lib/features/risk/levels/simulationProvenance.test.ts, src/lib/features/risk/levels/l4/simulationModes.test.ts, src/lib/features/risk/levels/l4/simulationHistory.test.ts, src/lib/features/risk/levels/l4/scenarioHelpers.test.ts, src/lib/features/risk/levels/partialNotice.test.ts, src/lib/features/risk/levels/shareFormat.test.ts, src/lib/features/risk/levels/benchmarkBars.test.ts, src/lib/features/risk/levels/benchmarkBarsRequests.svelte.test.ts, src/lib/features/risk/riskReturnLevel.test.ts, src/lib/features/risk/levels/l3Trajectory.test.ts, src/lib/features/risk/levels/l3TrajectoryState.svelte.test.ts",
    )
    add_test(
        cat,
        "store-unit",
        front_portfolio_store_unit,
        test_names=False,
        name="Portfolio Store Unit Tests",
        desc="portfolioStore + portfolioMutation + lotsAnalysisStore + dashboardViewStore vitest units, and pageBusy (Y11, decision 48): what a page's Refresh button spins on — busy while a token is pending, labels in begin order, end by token (idempotent; an unknown, expired or pre-reset token touches nothing), unique ids, each token dropped at its own timeoutMs (default PAGE_BUSY_TIMEOUT_MS, 120 000) with one console warning naming its label, no warning once ended or reset, track resolving with the work's value and ending on a rejection or a synchronous throw with the same error, and busy re-read by an effect on begin, end, timeout and reset; called from inside an effect (begin, track, end or reset), the store does not make that effect depend on it",
        tests="src/lib/stores/portfolio/portfolioStore.test.ts, src/lib/stores/portfolio/portfolioMutation.test.ts, src/lib/stores/portfolio/portfolioMutation.currentPrices.test.ts, src/lib/stores/portfolio/currentPriceChange.test.ts, src/lib/features/brokers/lots/lotsAnalysisStore.test.ts, src/lib/features/dashboard/dashboardViewStore.test.ts, src/lib/stores/app/pageBusy.test.ts",
    )
    add_test(
        cat,
        "allocation-unit",
        front_portfolio_allocation_unit,
        test_names=False,
        name="Allocation Colour Hierarchy Unit Tests",
        desc="Category colours of the allocation charts (DV, GR1–GR4): each type family and sector keeps its key's colour whatever its rank, in both themes, read through categoryColor; subtypes are OKLab shades of their family (familyShade: ranks 1–3 toward the near pole, 4–6 toward the far one); subtype grouping and ordering with the K2 resolver; two-ring type donut, rings aligned by construction and the fast path refreshing both series; the mounted pie (jsdom, ECharts recorded) draws type and sector slices in their key's colour, sector emoji from the sector store and never from the data, rebuilt whole on the chart-colour signal (C4), no option.color; the mounted history chart draws one area per family in its key's colour with no shade, sectors by key, countries by sequence with Unknown/Other grey and shade rounds past the fourteenth; the palette guard (distinct #rrggbb, slots = keys) over both category tables; hslToHex on colours worked out by hand (the measure tool lines); negative cash (Y10, decision 49): the history axis reaches the top of the positive stack and the bottom of the cash, every series stacks samesign, the tooltip keeps the negative Liquidity row out of «Remaining», the panel hands the pie only positive shares without emoji and shows a masked «Negative cash» note",
        tests="src/lib/components/charts/__tests__/allocationHierarchy.test.ts, src/lib/components/charts/__tests__/allocationRings.test.ts, src/lib/components/charts/AllocationPieChart.test.ts, src/__tests__/palettes.test.ts, src/lib/features/dashboard/AllocationHistoryChart.test.ts, src/lib/features/dashboard/AllocationHistoryChart.negativeCash.test.ts, src/lib/features/dashboard/AllocationHistoryChart.steps.test.ts, src/lib/features/dashboard/allocationHistorySteps.test.ts, src/lib/features/dashboard/AllocationPanel.negativeCash.test.ts, src/lib/features/dashboard/AllocationPanel.noShares.test.ts",
    )
    add_test(
        cat,
        "chart-safety-unit",
        front_portfolio_chart_safety_unit,
        test_names=False,
        name="Chart Safety Unit Tests",
        desc="Chart tooltips and chart text (Y9). K-15: every value a tooltip formatter takes from data or currency metadata is escaped — the allocation pie's caption and parent label, the candlestick header's currency and flag, the price chart rows' currencies and flags. C-34: the correlation heatmap writes asset names through the one shared escapeHtml, and the source tree holds no other HTML escaper (inlineMath's KaTeX variant aside). K-13: every echarts.init passes CHART_INIT_THEME, whose global font puts 'LF Flags' first, and real ECharts draws its text with that font, also after a notMerge setOption; the flag face is requested before the first paint, and a chart that painted before it arrived paints again once it is in. DV: every echarts.init passes chartInitOptions(<its element>) as third argument (PriceChartFull and CandlestickChart exempt until their batch, an exemption that cannot go stale); a chart is born at the screen's density of that moment, one matchMedia resolution query on the raw density, re-armed at each change, brings every live chart created through it to the new density in place, and the update in place runs on the real zrender, so an upgrade that moves its canvas painter's members fails by name. A text drawn by hand is painted in its fill and in the charts' font, and a legend's switched-off entry and page counter in the theme's colours, on the real ECharts. Y12a: the declared financial-math exceptions of the frontend: the four interactive measures (MeasureSignal, CompoundSignal, LinearSignal, SineSignal) carry @financial-math-exception in their leading JSDoc block, no other source does, and a power whose exponent holds 365 appears only in them",
        tests="src/lib/components/charts/AllocationPieChart.tooltipEscape.test.ts, src/lib/components/charts/CandlestickChart.tooltipEscape.test.ts, src/lib/components/charts/PriceChartFull.tooltipEscape.test.ts, src/lib/features/risk/CorrelationHeatmap.tooltipEscape.test.ts, src/lib/utils/core/escapeHtml.single.test.ts, src/lib/components/charts/chartFlagFont.test.ts, src/lib/components/charts/chartFont.load.test.ts, src/lib/components/charts/chartPixelRatio.test.ts, src/lib/components/charts/drawnText.test.ts, src/lib/components/charts/legendColours.test.ts, src/financialMathExceptions.gate.test.ts",
    )
    add_test(cat, "risk", front_portfolio_risk, name="Risk Analysis Tests", desc="Portfolio-level risk on Dashboard and Broker Detail", tests="portfolio/risk-analysis.spec.ts")
    add_test(
        cat,
        "risk-real",
        front_portfolio_risk_real,
        name="Risk Real-Data Tests",
        desc="Release 1.2, gap 1, on disposable accounts holding two seeded stocks (Apple, Microsoft) bought 200 days ago, with nothing routed: the Dashboard Risk tab's level 1 prints the engine's daily VaR (histogram cut) and its daily and monthly CVaR, bins and observations, with no error or empty state; level 4's historical replay, run for real, prints the engine's composition return and each holding's return and contribution; every risk answer the page received passes the generated Zod schemas",
        tests="portfolio/risk-real.spec.ts",
    )
    add_test(
        cat,
        "risk-lab",
        front_portfolio_risk_lab,
        name="Asset Global Risk Lab Tests",
        desc='Asset-set laboratory: the no-money rule asserted by stubbing money in, D19 opening selection by branch rather than by size, bulk actions against the eligible candidates with ineligible assets parked, the "+" picker\'s filter menus that keep their own option clickable, correlation pairs keyed by asset id and matrix ordering, the holdings command loading exactly what is held with no amount crossing, and the price-and-rate sync and the reload in the page toolbar',
        tests="portfolio/risk-lab.spec.ts",
    )
    add_test(
        cat,
        "risk-asset-detail",
        front_portfolio_risk_asset_detail,
        name="Risk Asset Detail Net",
        desc="Asset Detail's Risk tab: the two original nets (Overview preserved with Risk behind its own tab; typed scenarios, replay audit and the simulation view), plus the comparison picker's read-only section of the benchmarks the engine says cannot be measured over the page's period, with their reasons, and a stored benchmark that cannot be measured published as blocked with Compare disabled (D378)",
        tests="portfolio/risk-asset-detail.spec.ts",
    )
    add_test(
        cat,
        "asset-picker-readable",
        front_portfolio_asset_picker_readable,
        name="Asset Picker Readable Width Tests",
        desc="The asset picker's names stay readable under a narrow trigger (85, testlist 03/12): on an owned ~40-character EUR ETF, the Dashboard Risk benchmark dropdown at 1440 and 1920 is at least 32rem wide and the row's name, beside its type badge and currency, is not cut; at 375 the dropdown stays inside the screen; the Risk lab's + panel at 1440 and the transaction form's asset field (a picker inside a modal) keep the same name whole; eligibility is stubbed to admit every asset, nothing is chosen or saved",
        tests="portfolio/asset-picker-readable.spec.ts",
    )
    add_test(cat, "all", front_portfolio_all, test_names=False, name="All Portfolio Tests", desc="Run all Portfolio frontend tests")
    registry["front-portfolio"] = cat
