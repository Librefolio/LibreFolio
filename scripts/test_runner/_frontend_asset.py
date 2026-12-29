"""Frontend Asset E2E & unit tests: list, detail, modal, data editor, classification."""

import subprocess

from . import _common
from ._common import Colors, _get_category_tests_for_all, _run_test_suite, print_error, print_section, print_success
from ._coverage import vitest_env
from ._frontend_common import _ensure_db_populated, _ensure_frontend_build, _ensure_test_users, _run_playwright, reset_setup_scope


def front_asset_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset unit tests (Vitest) — price store, price/chart derived-state, local
    signal regression, chart aggregation, and worker-pool infra; the whole-range Δ read
    from the backend (X-R59: rangeChange, the period-changes fetchers' range_start, the
    asset detail page's summary Δ)."""
    cmd = [
        "npx",
        "vitest",
        "run",
        "src/lib/stores/__tests__/assetPriceStoreRegistry.test.ts",
        "src/lib/stores/__tests__/signalResultCache.test.ts",
        "src/lib/features/assets/assetPriceDerived.test.ts",
        "src/lib/utils/__tests__/periodChanges.test.ts",
        "src/lib/utils/__tests__/periodChanges.rangeChange.test.ts",
        "src/lib/utils/__tests__/rangeChange.test.ts",
        "src/lib/features/assets/detail/assetDetailRangeChange.test.ts",
        "src/lib/components/charts/__tests__/timeSeriesAggregation.test.ts",
        "src/lib/components/charts/__tests__/timeSeriesAggregationGolden.test.ts",
        "src/lib/components/charts/__tests__/lineChartHelpers.test.ts",
        "src/lib/components/charts/chartCoreHelpers.test.ts",
        "src/lib/features/signals/__tests__/backendRenderer.test.ts",
        "src/lib/features/signals/__tests__/catalogMapper.test.ts",
        "src/lib/features/signals/__tests__/localSignalRegression.test.ts",
        "src/lib/workers/__tests__/workerPool.test.ts",
        "src/lib/workers/__tests__/priceProcessingPool.test.ts",
        "src/lib/workers/__tests__/priceProcessing.worker.test.ts",
        "src/lib/features/signals/signalCatalogStore.test.ts",
        "src/lib/features/signals/pageSignalHelpers.test.ts",
        "src/lib/features/signals/loadSignalCatalog.test.ts",
        "src/lib/features/signals/signalCatalogueLoader.svelte.test.ts",
        "src/lib/features/signals/chartPageSettings.test.ts",
        "src/lib/features/signals/cardViews.test.ts",
        "src/lib/features/assets/list/assetListFilters.test.ts",
        "src/lib/features/assets/list/assetListSignals.test.ts",
        "src/lib/features/assets/list/assetListPrices.test.ts",
        "src/lib/features/assets/list/assetListActions.test.ts",
        "src/lib/features/assets/list/assetListPeriod.svelte.test.ts",
        "src/lib/features/assets/list/assetListLive.svelte.test.ts",
        "src/routes/(app)/assets/page.filters.test.ts",
        "src/routes/(app)/assets/[id]/page.assetSwitch.test.ts",
        "src/routes/(app)/assets/[id]/page.priceCurrency.test.ts",
        "src/routes/(app)/assets/[id]/page.currencyFlag.test.ts",
        "src/routes/(app)/assets/[id]/page.editorWiden.test.ts",
        "src/lib/features/signals/fxIssue.test.ts",
        "src/lib/features/assets/assetSimilarity.test.ts",
        "src/lib/features/assets/assetGrouping.test.ts",
        "src/lib/features/assets/identifierQuestions.test.ts",
        "src/lib/features/assets/detail/assetDetailChartLoad.test.ts",
        "src/lib/features/assets/detail/assetDetailChartRequest.test.ts",
        "src/lib/features/assets/detail/assetDetailOverlays.test.ts",
        "src/lib/features/assets/detail/assetDetailRollingReturn.test.ts",
        "src/lib/features/assets/detail/assetDetailSignalViews.test.ts",
        "src/lib/features/assets/detail/AssetDetailChartSection.test.ts",
        "src/lib/features/assets/detail/assetDetailSync.svelte.test.ts",
        "src/lib/features/detail-chart/DetailChartSection.test.ts",
        "src/lib/utils/__tests__/assetTypeTables.test.ts",
        "src/lib/features/dashboard/allocationTypeEmoji.test.ts",
        "src/lib/features/dashboard/growthLadderAxis.test.ts",
        "src/lib/features/dashboard/growthLadderBuckets.test.ts",
        "src/lib/features/dashboard/growthIncomeAxis.test.ts",
        "src/lib/features/dashboard/growthStepInputs.test.ts",
        "src/lib/features/dashboard/growthResolution.svelte.test.ts",
        "src/lib/features/dashboard/growthChartSeries.stepped.test.ts",
        "src/lib/features/dashboard/growthChartTooltip.stepped.test.ts",
        # The marks of the operations on the Growth chart (CO-1): where they stand, and what their list says.
        "src/lib/features/dashboard/growthOperationMarks.test.ts",
        "src/lib/features/dashboard/growthOperationTooltip.test.ts",
        "src/lib/components/charts/__tests__/timeSeriesAggregationEarlyYears.test.ts",
    ]
    print(f"\n{Colors.BLUE}Running: Asset Vitest unit tests{Colors.NC}")
    result = subprocess.run(cmd, cwd="frontend", capture_output=not verbose, env=vitest_env("front-asset"))
    if result.returncode == 0:
        print_success("Asset Vitest unit tests - PASSED")
        return True
    else:
        print_error(f"Asset Vitest unit tests - FAILED (exit code: {result.returncode})")
        if not verbose:
            print(result.stdout.decode() if result.stdout else "")
            print(result.stderr.decode() if result.stderr else "")
        return False


def front_growth_chart_memo(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the GrowthChart component tests (Vitest + jsdom).

    Mounts the real dashboard GrowthChart — only the ECharts module is swapped for a
    recorder, since jsdom has no canvas and pixels are not the subject — and replays the
    arrival order that broke it: the per-resolution memo is populated while a lazily
    fetched input is still absent, the input then lands, and the next render must not be
    answered from the entry cached without it (measured before the fix: 0 real candles of
    93). Parameterised over the whole class of late-arriving inputs, not just the one that
    was reported, so a seventh such prop is covered by adding a row rather than a file.

    The same file also pins the privacy masking of axis and tooltip amounts (with its
    privacy-off parity), the persisted mode/submode restore and its fallbacks, and the
    candle caption.
    """
    cmd = ["npx", "vitest", "run", "src/lib/features/dashboard/GrowthChart.test.ts"]
    print(f"\n{Colors.BLUE}Running: GrowthChart component tests{Colors.NC}")
    result = subprocess.run(cmd, cwd="frontend", capture_output=not verbose, env=vitest_env("front-asset"))
    if result.returncode == 0:
        print_success("GrowthChart component tests - PASSED")
        return True
    else:
        print_error(f"GrowthChart component tests - FAILED (exit code: {result.returncode})")
        if not verbose:
            print(result.stdout.decode() if result.stdout else "")
            print(result.stderr.decode() if result.stderr else "")
        return False


def front_asset_list(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset list page E2E tests."""
    print_section("Frontend Asset List Page Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-list.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_bulk_edit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the asset bulk edit E2E tests (lane 65, E1)."""
    print_section("Frontend Asset Bulk Edit Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-bulk-edit.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_card_sync_confirm(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the asset card Sync confirmation E2E tests (X-R61)."""
    print_section("Frontend Asset Card Sync Confirmation Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-card-sync-confirm.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_card_comparison_preview(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the sampled card's comparison preview E2E (Z-29d)."""
    print_section("Frontend Asset Card Comparison Preview Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-card-comparison-preview.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_detail(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset detail page E2E tests."""
    print_section("Frontend Asset Detail Page Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-detail.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_modal(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset modal E2E tests."""
    print_section("Frontend Asset Modal Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-modal.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_data_editor(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset data editor E2E tests."""
    print_section("Frontend Asset Data Editor Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-data-editor.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_classification(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset classification round-trip E2E tests."""
    print_section("Frontend Asset Classification Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-classification.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_merge(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset merge E2E tests (dry-run preview, confirm, identifier inheritance)."""
    print_section("Frontend Asset Merge Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-merge.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_currency_change(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset currency change E2E tests (N68: no longer blocked)."""
    print_section("Frontend Asset Currency Change Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-currency-change.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_event_delete(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Asset event delete E2E tests."""
    print_section("Frontend Asset Event Delete Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-event-delete.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_select_portal(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the SimpleSelect-above-the-DataTable-header E2E test (lot H6-1)."""
    print_section("Frontend Asset Select Portal Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-select-portal.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_event_editor_save(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Events tab save-order and row-currency E2E tests (release 1.3, W E1b)."""
    print_section("Frontend Asset Event Editor Save Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-event-editor-save.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_name_xss(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the stored-XSS E2E tests for asset names and icon URLs (K step 13, item 0)."""
    print_section("Frontend Asset Name XSS Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-name-xss.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_mobile_layout(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the phone-width asset layout E2E tests (K step 13, items 4 + 6a, 6b, 7)."""
    print_section("Frontend Asset Mobile Layout Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-mobile-layout.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_browse(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the asset detail prev/next browse E2E tests (K step 16, item 2)."""
    print_section("Frontend Asset Browse Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-browse.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_live_pause(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the live-price pause E2E tests (Z1, F26, Z7c, Z-3): list every 60 s, detail one request every 30 s, pause when hidden or idle, resume at once; back off on failures, wait out a provider pause; «today» is the user's calendar day, not the UTC one."""
    print_section("Frontend Asset Live Updates Pause Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-live-pause.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_detail_load_failure(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the asset detail load failure E2E tests: a server error on the prices of a new period or currency leaves no old chart."""
    print_section("Frontend Asset Detail Load Failure Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-detail-load-failure.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_provider_not_configured(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Search online» not-configured provider E2E (project 76, N3a), on both projects."""
    print_section("Frontend Asset Search — Provider Not Configured Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-provider-not-configured.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_asset_enrichers(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the asset enrichers E2E tests (plan 68, E8a): the enrichers' window from the asset window, saved with it."""
    print_section("Frontend Asset Enrichers Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-enrichers.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_profile_edit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the profile data E2E tests (plan 68, E8b2): the profile window from the asset window, saved with it."""
    print_section("Frontend Asset Profile Edit Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-profile-edit.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_row_menu(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the row menu E2E tests (plan 77, SEL-M): a disabled item says why, at the touch and from the keyboard."""
    print_section("Frontend Asset Row Menu Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-row-menu.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_profile_changes(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Ultime variazioni» E2E tests (plan 68, E6a): the panel of the Profilo tab and «Dimentica»."""
    print_section("Frontend Asset Profile Changes Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-profile-changes.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_profile_refresh(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Aggiorna» and «Configura» E2E tests of the Profilo tab (plan 68, E6c)."""
    print_section("Frontend Asset Profile Refresh Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-profile-refresh.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_profile_create(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the new asset's profile E2E tests (plan 68, E8b2): a whole ISIN, «Riconosci», the automatic «Chiedi», the creation."""
    print_section("Frontend Asset Profile Create Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-profile-create.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_profile_coupons(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Cedole» card E2E tests of a bond's profile (plan PF, PF-C4): the coupon calendar, its selection, the loyalty bonus by hand."""
    print_section("Frontend Asset Profile Coupons Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/asset-profile-coupons.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_asset_provider_attribution(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the provider attribution line E2E («Powered by CoinGecko», project 76, P4 and TL42), on both projects."""
    print_section("Frontend Asset — Provider Attribution Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("assets/provider-attribution.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_asset_all(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run all Asset tests (unit + E2E)."""
    if _common.nothing_left_to_run("front-asset"):
        return _common.consolidated_verdict("front-asset")
    reset_setup_scope()
    return _run_test_suite(
        suite_name="All Asset Tests (Unit + E2E)",
        tests=_get_category_tests_for_all("front-asset", verbose, ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage),
        verbose=verbose,
        header_msg="All Asset Tests (Unit + E2E)",
        summary_title="Asset Test Summary",
        success_msg="All Asset tests passed! 🎉",
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all frontend asset test entries."""
    from ._common import add_test, make_category

    cat = make_category(help_text="Frontend Asset E2E & unit tests (list, detail, modal, classification)", description="""Frontend Asset Tests\n\nOptions: --ui, --headed, --debug""")
    add_test(
        cat,
        "asset-unit",
        front_asset_unit,
        test_names=False,
        name="Asset Unit Tests (Vitest)",
        desc="Unit tests: price store, derived-state, the whole-range Δ read from the backend (X-R59), chart aggregation (incl. the pre-refactor golden corpus pinning the four groupPointsByBucket consumers), local signals, worker pool, asset identity engine, an explicit emoji for every asset type in the historical allocation chart, the GrowthChart ladder-axis planner (labels, month separators, sparse anchor) against an independent oracle, and the GrowthChart ladder's calendar periods (Monday weeks, months from the 1st, quarters, halves and years, fixed 3D and 2W blocks that never move), a period that is over and cut by the series marked partial and the one still running left whole, and the chart card of the two detail pages in the asset page's shape (DetailChartSection: its ids, the empty state and the lines under the chart, what reaches the chart, its guide anchors), and the asset detail page's chart load (assetDetailChartLoad: prices, events, signals, rolling return and compared FX pairs, on a server error, a late answer, a price catch-up and «All»), and the price in that page's header with its own currency and no change in another one (page.priceCurrency), and the currency flags of a page opened directly, once the currency list arrives (page.currencyFlag)",
        tests="vitest",
    )
    add_test(
        cat,
        "growth-chart-memo",
        front_growth_chart_memo,
        test_names=False,
        name="GrowthChart Component Tests (Vitest + jsdom)",
        desc="Mounts the real dashboard GrowthChart with ECharts swapped for a recorder. Arrival-order regression for the per-resolution aggregation memo: the component is mounted with a lazily fetched input absent, the memo is populated in that state, the input then lands, and the rebuilt series must carry real values instead of the cached gap sentinels. Parameterised over the whole late-arriving class — pnlCandles, brokerPnlHistory, incomeHistory, costHistory, depositHistory, acquisitionFunding. Also: privacy masking of axis and tooltip amounts (and privacy-off parity), one form for every signed tooltip amount with the locale's own sign (D23, D23b), the persisted mode/submode restore with its fallbacks, the candle caption, the grid's left inset, and the Candles/Income ladder x axis (S7): end-anchored buckets on a category axis, the planner's labels and separators, the short oldest bucket drawn translucent and explained in its tooltip (escaped), and the zoom window kept across rung changes and redraws, and the money axis ticks (S7b): exact, distinct labels (D18), the locale's minus (D23), the auto-scaled lower edge unlabelled while Income keeps ECharts' zero-based defaults (D25), and the Income purchase value (S8): both halves named as the book value in the full build and the partial update, one legend entry, the bold total over its two ↳ shares and their sum, new capital in the KPI blue (R11, D26), and the P&L line rebuilt whole when its set of brokers changes (one leaves, one is swapped, one joins), so it draws and lists exactly the brokers in scope, while new amounts for the same brokers stay a partial update (plan 47, C2)",
        tests="src/lib/features/dashboard/GrowthChart.test.ts",
    )
    add_test(
        cat,
        "asset-list",
        front_asset_list,
        name="Asset List Page",
        desc="List page navigation, cards/table, filters, the sync dialog's overwrite warning (C-66: sync all counts stored prices; the selection's sync over a past weekend filled backward does not warn, a control that stores a price does), the Δ columns from the backend (X-R53)",
        tests="assets/asset-list.spec.ts",
    )
    add_test(
        cat,
        "asset-bulk-edit",
        front_asset_bulk_edit,
        name="Asset Bulk Edit",
        desc="Lane 65: the pencil of the selection toolbar opens the bulk edit; a type and a benchmark flag chosen once are saved for three assets (one all-or-nothing PATCH, toast event, selection cleared, list reloaded); Index on an asset with transactions is a block that saves nothing, not even the free asset, until the blocked one is taken out and the rest is re-checked; at 375 px the fields and the summary (the card list) do not scroll sideways; closing keeps the selection and changes nothing",
        tests="assets/asset-bulk-edit.spec.ts",
    )
    add_test(
        cat,
        "asset-card-sync-confirm",
        front_asset_card_sync_confirm,
        name="Asset Card Sync Confirmation",
        desc="X-R61 + X-R29: the card's Sync counts the stored prices of its range (POST /assets/prices/stored-count) and asks before replacing them, in one sentence whoever wrote them; nothing stored or a count that fails: it starts at once",
        tests="assets/asset-card-sync-confirm.spec.ts",
    )
    add_test(
        cat,
        "asset-card-comparison-preview",
        front_asset_card_comparison_preview,
        name="Asset Card Comparison Preview",
        desc="Z-29d: on a sampled card, a comparison picked in the settings dialog is read on the card's buckets (sample_like) and drawn in the preview before Apply; cancelling leaves the card without it",
        tests="assets/asset-card-comparison-preview.spec.ts",
    )
    add_test(cat, "asset-detail", front_asset_detail, name="Asset Detail Page", desc="Detail chart, panels, sync, edit, page sync overwrite warning counting this asset (C-66)", tests="assets/asset-detail.spec.ts")
    add_test(
        cat,
        "detail-load-failure",
        front_asset_detail_load_failure,
        name="Asset Detail Load Failure",
        desc="A server error on the prices of another currency or period: no price and no line of the chart before, the page says so, the part already held of a wider period stays on screen under the same banner, and the chart comes back when the server answers; each test on an asset of its own",
        tests="assets/asset-detail-load-failure.spec.ts",
    )
    add_test(cat, "asset-merge", front_asset_merge, name="Asset Merge", desc="Merge duplicate assets: dry-run preview counts, confirm, ISIN inheritance", tests="assets/asset-merge.spec.ts")
    add_test(cat, "asset-modal", front_asset_modal, name="Asset Modal", desc="Create/edit modal, provider, distributions", tests="assets/asset-modal.spec.ts")
    add_test(cat, "asset-data-editor", front_asset_data_editor, name="Asset Data Editor", desc="Prices/Events tabs, CSV import", tests="assets/asset-data-editor.spec.ts")
    add_test(cat, "asset-classification", front_asset_classification, name="Asset Classification", desc="Distribution editors round-trip (geo, sector)", tests="assets/asset-classification.spec.ts")
    add_test(
        cat,
        "asset-profile-changes",
        front_asset_profile_changes,
        name="Asset Profile Changes",
        desc="Plan 68 E6a: «Ultime variazioni» of the Profilo tab, folded and closed; the changes by hand with their author; «Dimentica» after a confirmation puts «now» back to the value before; on a phone no page selector for one page, and the figures' labels and the enrichers' names are read in full",
        tests="assets/asset-profile-changes.spec.ts",
    )
    add_test(
        cat,
        "asset-profile-refresh",
        front_asset_profile_refresh,
        name="Asset Profile Refresh",
        desc="Plan 68 E6c: «Aggiorna» of the Profilo tab reads the asset's enrichers again (never the prices) and says the last read; without enrichers, «Configura» opens the asset window with the enrichers window on top",
        tests="assets/asset-profile-refresh.spec.ts",
    )
    add_test(cat, "asset-profile-edit", front_asset_profile_edit, name="Asset Profile Edit", desc="Plan 68 E8b2: the «Dati del profilo» row of the asset window opens the profile window; a value kept there waits, is counted and is saved with the asset", tests="assets/asset-profile-edit.spec.ts")
    add_test(
        cat,
        "asset-row-menu",
        front_asset_row_menu,
        name="Asset Row Menu",
        desc="Plan 77 SEL-M: in the Assets table the row menu's disabled «Sync» (an inactive Asset with a provider, mocked list) is reachable and says why: from the keyboard (focus on the first item, arrows to the disabled one, its reason on focus, Escape back to ⋮) and at the touch on a phone (a tap opens the reason, the menu stays open, the reason covers no item)",
        tests="assets/asset-row-menu.spec.ts",
    )
    add_test(
        cat,
        "asset-profile-create",
        front_asset_profile_create,
        name="Asset Profile Create",
        desc="Plan 68 E8b2: a whole ISIN in a new asset starts «Riconosci», the automatic «Chiedi» fills the profile from the enricher, and the creation writes it in the source name",
        tests="assets/asset-profile-create.spec.ts",
    )
    add_test(
        cat,
        "asset-profile-coupons",
        front_asset_profile_coupons,
        name="Asset Profile Coupons",
        desc="Plan PF PF-C4: the «Cedole» card of a bond's profile: rows, «next» pill, one selection for table and chart, loyalty bonus written by hand, missing frequency opens «Modifica i dati», zero coupon, no table cell cut on a phone and the table scrolls inside its card",
        tests="assets/asset-profile-coupons.spec.ts",
    )
    add_test(cat, "asset-enrichers", front_asset_enrichers, name="Asset Enrichers", desc="Plan 68 E8a: the «Arricchitori» button of the asset window opens the enrichers' window; mockenrich added there is saved with the asset (the lane serves only mockenrich)", tests="assets/asset-enrichers.spec.ts")
    add_test(cat, "asset-currency-change", front_asset_currency_change, name="Asset Currency Change", desc="N68: changing the currency asks the dry run, cancel changes nothing, confirm is one PATCH that keeps the split and its adjustment", tests="assets/asset-currency-change.spec.ts")
    add_test(cat, "asset-event-delete", front_asset_event_delete, name="Asset Event Delete", desc="Delete asset events flow", tests="assets/asset-event-delete.spec.ts")
    add_test(
        cat,
        "asset-event-editor-save",
        front_asset_event_editor_save,
        name="Asset Event Editor Save",
        desc="Release 1.3 (W E1b), each test on an asset of its own: one save deletes an event and retypes another onto its key — deletions go first and both are kept (I-10); a CSV line in another currency is sent with its own code and refused, nothing of the save kept (I-11c, decision 22); a refused save is an error toast and keeps nothing (guard)",
        tests="assets/asset-event-editor-save.spec.ts",
    )
    add_test(
        cat,
        "asset-select-portal",
        front_asset_select_portal,
        name="Asset Select Portal",
        desc="H6-1: the list of the Type select in the Events editor opens over the DataTable's sticky header and is painted above it: the topmost element at the centre of every option is inside the list, and a click on an option under the header chooses it",
        tests="assets/asset-select-portal.spec.ts",
    )
    add_test(cat, "asset-name-xss", front_asset_name_xss, name="Asset Name XSS", desc="A stored asset name and icon URL carrying markup stay text in the table and card views of /assets, and run nothing (K step 13, item 0)", tests="assets/asset-name-xss.spec.ts")
    add_test(
        cat,
        "asset-mobile-layout",
        front_asset_mobile_layout,
        name="Asset Mobile Layout",
        desc="Phone width (390/360 px, 1280 control): AssetModal footer reachable in create and edit (items 4 + 6a), Sync plain while the provider assignment loads and full-cell when blocked (6b), detail tabs never empty (7) — K step 13",
        tests="assets/asset-mobile-layout.spec.ts",
    )
    add_test(
        cat,
        "asset-browse",
        front_asset_browse,
        name="Asset Browse",
        desc="Asset detail ‹ n/N › prev/next: follows the list left behind (searched grid in DOM order, table sorted by name), the default order on a direct entry, one Back to the list (header and browser), disabled at the edges, the query kept; at 390/360 px the nav fits and the page does not scroll sideways — K step 16, item 2; header rows at 768 (badges under the name) and 1280 (one row) — project 71 block 1",
        tests="assets/asset-browse.spec.ts",
    )
    add_test(
        cat,
        "live-pause",
        front_asset_live_pause,
        name="Asset Live Updates Pause",
        desc="Live prices pause when the tab is hidden or after 2 minutes without input and resume at once; list every 60 s, detail one request every 30 s, none on a past range (Z1, F26); on a failing endpoint the detail's requests come 60, 120, 240, 480, 600 and 600 s apart, and an answer with every asset RATE_LIMITED holds the list's next request until its retry_after, counted from the answer (Z7c); «today» is the user's calendar day (Z-3): at 21:00 in New York (01:00 UTC the next day) a range ending today polls on both pages and the detail's summary shows the quote, at 00:30 in Rome (22:30 UTC the day before) a range that ended yesterday polls on neither",
        tests="assets/asset-live-pause.spec.ts",
    )
    add_test(
        cat,
        "asset-provider-not-configured",
        front_asset_provider_not_configured,
        name="Asset Search Provider Not Configured",
        desc="Project 76 N3a/N3b, desktop and mobile: a provider the list says is not configured (justETF, patched in the page's own route; the search stream simulated) gets a switched-off chip, kept in its place and never named in a search; a touch opens the common window — a member sees the read-only settings link and no Configure, an administrator's Configure opens the plugin's settings (closed, nothing saved), the managed profile has no button and closes on Escape; in the provider select its option is switched off and choosing it opens the window without changing the selection, unless it is the provider saved on the asset (own asset, cleaned up), whose Configure carries the warning",
        tests="assets/asset-provider-not-configured.spec.ts",
    )
    add_test(
        cat,
        "provider-attribution",
        front_asset_provider_attribution,
        name="Asset Provider Attribution",
        desc="Project 76 P4 and TL42, desktop and mobile: a price provider's attribution line («Powered by CoinGecko») lives on its own card only — no attribution link on the Assets list, the Dashboard positions or an asset's detail even when the page's own read of the provider list gives yfinance a synthetic attribution; on Settings › Plugins (administrator) CoinGecko's asset card carries its real line (linked in a new tab, at least 10 px), justETF's card and CoinGecko's settings group none",
        tests="assets/provider-attribution.spec.ts",
    )
    add_test(cat, "all", front_asset_all, test_names=False, name="All Asset Tests", desc="Run all Asset tests (unit + E2E)")
    registry["front-asset"] = cat
