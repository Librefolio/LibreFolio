"""Frontend broker E2E tests: broker list/CRUD + broker detail page."""

import subprocess

from . import _common
from ._common import PROJECT_ROOT, Colors, _get_category_tests_for_all, _run_test_suite, print_error, print_header, print_section, print_success
from ._coverage import vitest_env
from ._frontend_common import _ensure_db_populated, _ensure_frontend_build, _ensure_test_users, _run_playwright, reset_setup_scope


def front_broker_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Broker unit tests (Vitest) — brokerHelpers (getBrokerIconUrl fallback chain),
    brokerIconChain (the reactive icon chain, jsdom), BrokerIcon (which <img> it draws and the URL an
    <img> event belongs to, jsdom), BrokerForm's icon preview (a saved icon through the instance, a typed
    portal asked to its own site, PV-I4, jsdom), assetPanelUrl (broker panel deep-link parsing),
    tabUrl (tab query-param sync, shared with dashboard), LotCustodyModal (the opening value read
    from the backend's original_cost, not computed as quantity × price, jsdom), LotAnalysisFailedNotice
    (a FAILED lots analysis: one row per blocking issue with the broker's name, the date and a link to
    the transaction to fix, jsdom), UnifiedLotsTable's reward lots group (79 STK-2c: one closed row
    for a broker's reward lots, its selection and mixed state, sort and totals, jsdom)."""
    print_section("Frontend Broker Unit Tests (Vitest)")
    cmd = [
        "npx",
        "vitest",
        "run",
        "src/lib/utils/__tests__/brokerHelpers.test.ts",
        "src/lib/utils/broker/__tests__/brokerIconChain.test.ts",
        "src/lib/components/ui/display/BrokerIcon.test.ts",
        "src/lib/features/brokers/BrokerForm.icons.test.ts",
        "src/lib/features/portfolio-view/assetPanelUrl.test.ts",
        "src/lib/utils/url/__tests__/tabUrl.test.ts",
        "src/lib/features/brokers/lots/LotCustodyModal.test.ts",
        "src/lib/features/brokers/lots/LotCustodyModal.quoteBase.test.ts",
        "src/lib/features/brokers/lots/LotAnalysisFailedNotice.test.ts",
        "src/lib/features/brokers/lots/LotDataQualityBanner.test.ts",
        "src/lib/features/brokers/lots/LotDataQualityBanner.figures.test.ts",
        "src/lib/features/brokers/lots/LotsAnalysisPanel.rewardAllocation.test.ts",
        "src/lib/features/brokers/lots/UnifiedLotsTable.rewardGroup.test.ts",
        "src/lib/features/brokers/lots/UnifiedLotsTable.rewardEntries.test.ts",
        "src/lib/features/brokers/lots/UnifiedLotsTable.quoteBase.test.ts",
        "src/lib/features/brokers/lots/UnifiedLotsTable.alignDecimals.test.ts",
    ]
    print(f"\n{Colors.BLUE}Running: Broker Vitest unit tests{Colors.NC}")
    print(f"Command:\n└─▶ $ cd frontend && {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, cwd=PROJECT_ROOT / "frontend", text=True, env=vitest_env("front-broker"))
        if result.returncode == 0:
            print_success("Broker Vitest unit tests - PASSED")
            return True
        else:
            print_error(f"Broker Vitest unit tests - FAILED (exit code: {result.returncode})")
            return False
    except Exception as e:
        print_error(f"Vitest error: {e}")
        return False


def front_broker_list(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run broker list & CRUD E2E tests."""
    print_section("Frontend Broker List & CRUD Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/brokers.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_detail(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run broker detail page E2E tests."""
    print_section("Frontend Broker Detail Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/brokers-detail.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_tx_actions(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the broker page's Transactions tab edit surface (FB-17): selection bar, row actions, viewer guard."""
    print_section("Frontend Broker Transactions Actions Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-transactions-actions.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_tx_charges_delete(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Delete» on a parent with charges from the broker's Transactions tab asks first: the panel V1 before the Bulk (project 66, F7-d)."""
    print_section("Frontend Broker Transactions Charges Delete Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-tx-charges-delete.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_tx_link_charges(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Link the charges» from the broker's Transactions tab, as on the Transactions page (project 66, TL-5)."""
    print_section("Frontend Broker Transactions Link Charges Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-tx-link-charges.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_tx_unlink_charges(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Unlink the charges» from the broker's Transactions tab, as on the Transactions page (project 66, TL-9)."""
    print_section("Frontend Broker Transactions Unlink Charges Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-tx-unlink-charges.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_tx_view_edit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The edit pencil of a row opened read-only from the broker's Transactions tab, on a 375 px phone (project 66, TL-1b)."""
    print_section("Frontend Broker Transactions View Edit Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-tx-view-edit.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_tx_bar(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The commands of the broker's Transactions bar are as tall as «Columns», at 1280 and 375 px (project 66, TL-13a)."""
    print_section("Frontend Broker Transactions Bar Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-tx-bar.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_page_roles(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the broker page's per-role E2E: owner, editor and viewer (shared, share 0) see what their role allows."""
    print_section("Frontend Broker Page Roles Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-page-roles.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_page_banners(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the broker page's data-quality banner E2E: shown to every role, its sync buttons send one request, the report asks for this broker only."""
    print_section("Frontend Broker Page Banners Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-page-banners.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_transactions_period(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the broker page's Transactions tab period E2E: rows, request and the link to the Transactions page keep to the toolbar's period."""
    print_section("Frontend Broker Transactions Period Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-transactions-period.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_whole_amounts(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the broker page's whole-broker amounts E2E (MF6-3, D4): apply_ownership_share=false on the broker page only."""
    print_section("Frontend Broker Whole Amounts Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-whole-amounts.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_recovery(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run owned broker deletion notifications and failure recovery regressions."""
    print_section("Frontend Broker Recovery Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-recovery.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_create_feedback(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run fresh broker-modal feedback and confirmed creation on both layouts."""
    print_section("Frontend Broker Create Feedback Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("brokers/broker-create-feedback.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_broker_all(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, coverage: bool = False) -> bool:
    """Run all frontend broker tests (unit + E2E)."""
    if _common.nothing_left_to_run("front-broker"):
        return _common.consolidated_verdict("front-broker")
    reset_setup_scope()
    print_header("Frontend Broker Tests (Unit + Playwright)")
    return _run_test_suite(
        suite_name="All Broker Tests (Unit + E2E)",
        tests=_get_category_tests_for_all("front-broker", verbose, ui=ui, headed=headed, debug=debug, coverage=coverage),
        verbose=verbose,
        header_msg=None,
        summary_title="Broker Test Summary",
        success_msg="All Broker tests passed! 🎉",
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all frontend broker test entries."""
    from ._common import add_test, make_category

    cat = make_category(help_text="Frontend broker tests: unit (brokerHelpers) + E2E (list, CRUD, detail page)", description="""Frontend Broker Tests\n\nOptions: --ui, --headed, --debug""")
    add_test(
        cat,
        "broker-unit",
        front_broker_unit,
        test_names=False,
        name="Broker Unit Tests (Vitest)",
        desc="Unit tests: getBrokerIconUrl fallback chain, reactive broker icon chain (jsdom), BrokerIcon <img> events (jsdom), BrokerForm's icon preview (jsdom), assetPanelUrl deep-link parsing, tabUrl tab-state sync, LotCustodyModal's opening value read from the backend's original_cost, not computed as quantity × price (jsdom), LotAnalysisFailedNotice's rows for a FAILED lots analysis (jsdom), UnifiedLotsTable's reward lots group: closed by default, selection and mixed state, sort, totals (jsdom)",
        tests="vitest",
    )
    add_test(cat, "list", front_broker_list, name="Broker List & CRUD Tests", desc="Broker list page, create/edit/delete", prereq="Login working", tests="brokers/brokers.spec.ts")
    add_test(cat, "detail", front_broker_detail, name="Broker Detail Tests", desc="Detail page sections, edit/import modals", prereq="Login working, brokers exist", tests="brokers/brokers-detail.spec.ts")
    add_test(
        cat,
        "broker-tx-actions",
        front_broker_tx_actions,
        name="Broker Transactions Actions Tests",
        desc="Transactions tab on the broker page: selection bar (Edit/Clone/Delete) and row actions for who can edit, none for a viewer, no Split, rows the user cannot edit left out with a warning",
        tests="brokers/broker-transactions-actions.spec.ts",
    )
    add_test(
        cat,
        "broker-tx-charges-delete",
        front_broker_tx_charges_delete,
        name="Broker Transactions Charges Delete Tests",
        desc="Project 66 F7-d: on the broker's Transactions tab, «Delete» on a BUY with FEE+TAX (row menu or bar) opens the panel before the Bulk; Keep → the BUY goes, its charges stay unlinked; Delete all → all three go — read back by id",
        tests="brokers/broker-tx-charges-delete.spec.ts",
    )
    add_test(
        cat,
        "broker-tx-link-charges",
        front_broker_tx_link_charges,
        name="Broker Transactions Link Charges Tests",
        desc="Project 66 TL-5: on the broker's Transactions tab, a BUY and a free FEE ticked → «Link» → the panel → confirm: event tx.charges.linked and the FEE points at the BUY, read back by id; a BUY with an asset and a FEE without one → «Link» off with the reason noAsset",
        tests="brokers/broker-tx-link-charges.spec.ts",
    )
    add_test(
        cat,
        "broker-tx-unlink-charges",
        front_broker_tx_unlink_charges,
        name="Broker Transactions Unlink Charges Tests",
        desc="Project 66 TL-9: on the broker's Transactions tab, one linked charge ticked → «Unlink» → the panel → confirm: event tx.charges.unlinked, the tab reloads, the charge has no parent, read back by id; the transaction types are never asked for; on a phone a BUY and the TAX of another BUY → «Link» off (linked) and «Unlink» (1) together, no sideways scroll, «Unlink» tapped",
        tests="brokers/broker-tx-unlink-charges.spec.ts",
    )
    add_test(
        cat,
        "broker-tx-view-edit",
        front_broker_tx_view_edit,
        name="Broker Transactions View Edit Tests",
        desc="Project 66 TL-1b: at 375 px, a row of the broker's Transactions tab opened read-only (a FEE linked to a BUY, and the BUY) offers the edit pencil inside the screen; a tap opens that row in edit; the Dashboard's Transactions tab (hideActions) offers no pencil",
        tests="brokers/broker-tx-view-edit.spec.ts",
    )
    add_test(
        cat,
        "broker-tx-bar",
        front_broker_tx_bar,
        name="Broker Transactions Bar Tests",
        desc="Project 66 TL-13a: on the broker's Transactions tab, for the owner, every command of the bar (Uploaded reports, View in Transactions, Import, Add transaction) is as tall as Columns (±0.5 px) and inside the viewport, at 1280×800 and 375×812",
        tests="brokers/broker-tx-bar.spec.ts",
    )
    add_test(
        cat,
        "broker-page-roles",
        front_broker_page_roles,
        name="Broker Page Roles Tests",
        desc="Broker page per role (owner, editor, viewer shared with share 0): the shared broker opens and its overview loads, header edit/share buttons, Transactions bar (import and new transaction only for who can edit), Info sharing section",
        tests="brokers/broker-page-roles.spec.ts",
    )
    add_test(
        cat,
        "broker-page-banners",
        front_broker_page_banners,
        name="Broker Page Banners Tests",
        desc="Broker page data-quality banner for every role (owner, viewer shared with share 0): the MISSING_FX_RATES and STALE_PRICE sync buttons send one request, the page is busy while it runs, the report asks for this broker only",
        tests="brokers/broker-page-banners.spec.ts",
    )
    add_test(
        cat,
        "broker-transactions-period",
        front_broker_transactions_period,
        name="Broker Transactions Period Tests",
        desc="Broker page Transactions tab keeps to the toolbar's period: rows in and out of the period, the request carries broker_id and the dates, the link to the Transactions page carries the period",
        tests="brokers/broker-transactions-period.spec.ts",
    )
    add_test(
        cat,
        "broker-whole-amounts",
        front_broker_whole_amounts,
        name="Broker Whole Amounts Tests",
        desc="The broker page counts the broker whole (apply_ownership_share=false), the Dashboard keeps the owner share",
        prereq="Login working, e2e_test_user co-owner of the first mock broker",
        tests="brokers/broker-whole-amounts.spec.ts",
    )
    add_test(cat, "broker-recovery", front_broker_recovery, name="Broker Recovery Tests", desc="Owned empty/cascade deletion success, failure notifications and preserved recovery dialog", tests="brokers/broker-recovery.spec.ts")
    add_test(cat, "broker-create-feedback", front_broker_create_feedback, name="Broker Create Feedback Tests", desc="Real duplicate failure, close/discard/reopen reset and confirmed creation feedback on desktop/mobile", tests="brokers/broker-create-feedback.spec.ts")
    add_test(cat, "all", front_broker_all, test_names=False, name="All Broker Tests", desc="Run all broker tests (unit + E2E)")
    registry["front-broker"] = cat
