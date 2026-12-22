"""Frontend Transaction E2E tests."""

import subprocess

from . import _common
from ._backend_db import db_populate
from ._common import PROJECT_ROOT, Colors, _get_category_tests_for_all, _run_test_suite, add_test, make_category, print_error, print_section, print_success
from ._coverage import vitest_env
from ._frontend_common import _ensure_db_populated, _ensure_frontend_build, _ensure_test_users, _run_playwright, reset_setup_scope


def front_tx_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction unit tests (Vitest), including URL/filter state."""
    print_section("Frontend TX Unit Tests (Vitest)")
    cmd = [
        "npx",
        "vitest",
        "run",
        "src/lib/features/transactions/txPayloadHelpers.test.ts",
        "src/lib/features/transactions/txCommitApi.test.ts",
        "src/lib/features/transactions/useValidateScheduler.svelte.test.ts",
        "src/lib/features/transactions/bulk/promoteHelpers.test.ts",
        "src/lib/features/transactions/import/splitRowCharges.test.ts",
        "src/lib/features/transactions/import/fixRowLifecycle.test.ts",
        "src/lib/features/transactions/import/duplicateRecheckPayload.test.ts",
        "src/lib/features/transactions/bulk/bulkDisplay.test.ts",
        "src/lib/features/transactions/bulk/bulkColumns.test.ts",
        "src/lib/features/transactions/bulk/bulkColumns.costBasis.test.ts",
        "src/lib/features/transactions/import/reviewColumns.test.ts",
        "src/lib/features/transactions/import/importReportSets.test.ts",
        "src/lib/features/transactions/import/importPairs.test.ts",
        "src/lib/features/transactions/import/importChargeNames.test.ts",
        "src/lib/features/transactions/bulk/promoteSuggest.test.ts",
        "src/lib/features/transactions/bulk/costCellState.test.ts",
        "src/lib/features/transactions/import/defaultPluginCheck.test.ts",
        "src/lib/features/transactions/import/parseFailure.test.ts",
        "src/lib/utils/brim/pluginText.test.ts",
        "src/lib/utils/brim/pluginKind.test.ts",
        "src/lib/features/transactions/import/ImportBrokerMismatchModal.test.ts",
        "src/lib/features/transactions/bulk/PromoteAllModal.test.ts",
        "src/lib/features/transactions/bulk/PromoteMergeModal.test.ts",
        "src/lib/features/transactions/import/gapFixModel.test.ts",
        "src/lib/features/transactions/import/GapFixStep.test.ts",
        "src/lib/features/transactions/import/ReportSetCard.test.ts",
        "src/lib/features/transactions/import/ParseDetailModal.test.ts",
        "src/lib/features/transactions/import/BrimNoticeList.test.ts",
        "src/lib/features/transactions/import/BrimEvidenceTable.labels.test.ts",
        "src/lib/features/transactions/import/BrimNoticeList.beta.test.ts",
        "src/lib/features/transactions/import/BrimNoticeList.amounts.test.ts",
        "src/lib/features/transactions/import/importNotices.test.ts",
        "src/lib/features/transactions/import/NoticeCounts.test.ts",
        "src/lib/features/transactions/import/AnalyzeStep.test.ts",
        "src/lib/features/transactions/import/UploadStep.test.ts",
        "src/lib/features/transactions/bulk/bulkTodos.test.ts",
        "src/lib/features/transactions/bulk/bulkTodos.rewardFill.test.ts",
        "src/lib/features/transactions/bulk/bulkCharges.test.ts",
        "src/lib/features/transactions/bulk/bulkChargeLinks.test.ts",
        "src/lib/features/transactions/bulk/bulkChargeDrafts.test.ts",
        "src/lib/features/transactions/bulk/bulkChargeDelete.test.ts",
        "src/lib/features/transactions/bulk/bulkChargeClone.test.ts",
        "src/lib/features/transactions/bulk/bulkPayloads.test.ts",
        "src/lib/features/transactions/bulk/bulkRowActions.test.ts",
        "src/lib/features/transactions/bulk/bulkPairs.test.ts",
        "src/lib/features/transactions/bulk/bulkFormBridge.test.ts",
        "src/lib/features/transactions/bulk/splitTypes.test.ts",
        "src/lib/features/transactions/bulk/selectionGuards.test.ts",
        "src/lib/features/transactions/bulk/PossibleSplitRow.test.ts",
        "src/lib/features/transactions/bulk/TxBulkBanners.possibleSplit.test.ts",
        "src/lib/features/transactions/import/ReviewStep.possibleSplit.test.ts",
        "src/lib/features/transactions/bulk/TxBulkBanners.preFloor.test.ts",
        "src/lib/features/transactions/bulk/TxBulkBanners.rewardFill.test.ts",
        "src/lib/features/transactions/bulk/TxBulkBanners.fxRate.test.ts",
        "src/lib/features/transactions/import/ReviewStep.preFloor.test.ts",
        "src/lib/features/transactions/import/ReviewStep.represented.test.ts",
        "src/lib/features/transactions/import/ReviewStep.resolveCard.test.ts",
        "src/lib/features/transactions/import/WizardFooter.importHint.test.ts",
        "src/lib/features/transactions/import/compactNumbers.test.ts",
        "src/lib/features/transactions/import/ImportPairCashCell.test.ts",
        "src/lib/features/transactions/transactionTypeStore.test.ts",
        "src/lib/features/transactions/filterState.test.ts",
        "src/lib/features/transactions/clearNoteAndTags.test.ts",
    ]
    print(f"\n{Colors.BLUE}Running: TX Vitest unit tests{Colors.NC}")
    print(f"Command:\n└─▶ $ cd frontend && {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, cwd=PROJECT_ROOT / "frontend", text=True, env=vitest_env("front-transaction"))
        if result.returncode == 0:
            print_success("TX Vitest unit tests - PASSED")
            return True
        else:
            print_error(f"TX Vitest unit tests - FAILED (exit code: {result.returncode})")
            return False
    except Exception as e:
        print_error(f"Vitest error: {e}")
        return False


def front_transactions_modals(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction E2E tests."""
    print_section("Frontend Transaction Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/transactions-modals.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_transactions_table(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TransactionsTable (main read-view) E2E tests."""
    print_section("Frontend TransactionsTable Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/transactions-table.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_broker_access(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Broker Access E2E tests (Bug 1,3,10,13 + enum filters)."""
    print_section("Frontend TX Broker Access Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-broker-access.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_paired_edit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Paired Edit E2E tests (Bug 2,6,7,14)."""
    print_section("Frontend TX Paired Edit Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-paired-edit.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_tooltips(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Tooltip E2E tests (Bug 8 + Enhancement)."""
    print_section("Frontend TX Tooltip Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-tooltips.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_delete(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Delete E2E tests (DeleteModal, BulkDelete, PickerModal guard)."""
    print_section("Frontend TX Delete Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-delete.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_picker_pagination(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run PickerModal Pagination E2E tests (pagination, reset, tooltip, validation banners)."""
    print_section("Frontend TX Picker Pagination Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-picker-pagination.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_clone(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Clone E2E tests (standalone, paired, qty=0, commit, viewer guard)."""
    print_section("Frontend TX Clone Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-clone.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_operations(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Bulk Operations E2E tests (mixed commit, reset, picker guard, validation)."""
    print_section("Frontend TX Bulk Operations Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-operations.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_edit_save_gate(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the issue #58 E2E tests (a type or asset edit keeps Apply and Save-all enabled)."""
    print_section("Frontend TX Edit Save Gate Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-edit-save-gate.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_clear_note(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Clear Note E2E tests (1.5, FM-14)."""
    print_section("Frontend TX Clear Note Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-clear-note.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_split_promote(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Transaction Split & Promote E2E tests (split, promote, merge modal, guards)."""
    print_section("Frontend TX Split & Promote Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-split-promote.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_charges_view(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Linked charges in the transaction form, read-only (project 66, F2)."""
    print_section("Frontend TX Linked Charges View Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-charges-view.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_form_phone_width(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The transaction form fits a 375 px phone sideways (testlist 3.9)."""
    print_section("Frontend TX Form Phone Width Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-form-phone-width.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_form_mobile(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The transaction form on an Android phone (lane 66, TL-1d): view values and fit, date field, charge row."""
    print_section("Frontend TX Form Mobile Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-form-mobile.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_charges_table(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Linked charges folded under their parent in the transactions table (project 66, F5)."""
    print_section("Frontend TX Linked Charges Table Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-charges-table.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_charges_link_delete(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Link charges from the table's selection bar, delete a parent with charges (project 66, F6)."""
    print_section("Frontend TX Charges Link and Delete Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-charges-link-delete.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_charges_unlink(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Unlink the charges» from the Transactions page's selection bar, saved after a confirmation (project 66, TL-9)."""
    print_section("Frontend TX Charges Unlink Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-charges-unlink.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_charges_write(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Write a parent's linked charges from the form the Bulk hosts: create, note, unlink, delete (project 66, F7-b)."""
    print_section("Frontend TX Charges Write Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-charges-write.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_charges_grid(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The Bulk groups a parent's linked charges under it: chip, indented rows, entry read, paging (project 66, F7-c1)."""
    print_section("Frontend TX Bulk Charges Grid Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-charges-grid.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_charges_delete(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Delete» on a parent with charges inside the Bulk asks first: the panel V1, Keep / Delete all / Cancel (project 66, F7-c2)."""
    print_section("Frontend TX Bulk Charges Delete Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-charges-delete.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_charges_link(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Link» a parent and its charges inside the Bulk (U3), and «Open» a parent from its charge's form (project 66, F7-d)."""
    print_section("Frontend TX Bulk Charges Link Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-charges-link.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_charges_unlink(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """A checkbox on the charges under their parent and «Scollega» on the Bulk's selection bar (project 66, TL-4)."""
    print_section("Frontend TX Bulk Charges Unlink Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-charges-unlink.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_clone_charges(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Clona» carries the linked-charges structure: a parent's charges copied under its copy, a charge's copy linked to the same parent (project 66, TL-3)."""
    print_section("Frontend TX Clone Charges Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-clone-charges.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_charges_picker(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Link an existing charge…» of a parent's form inside the Bulk sees the Bulk's rows (project 66, TL-2)."""
    print_section("Frontend TX Bulk Charges Picker Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-charges-picker.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_group_sync(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """An all-new group (a new parent and its new linked charges) keeps broker and asset in step inside the Bulk (project 66, TL-3b)."""
    print_section("Frontend TX Bulk Group Sync Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-group-sync.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_charges_context(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """A saved charge unlinked in the Bulk shows its saved parent: a context row, or «perde N» on the parent's row (project 66, TL-14)."""
    print_section("Frontend TX Bulk Charges Context Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-charges-context.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_role_break(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """A change of type that takes a new row of the Bulk out of its role asks first: Cancel, Unlink, Delete (project 66, TL-15)."""
    print_section("Frontend TX Bulk Role Break Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-role-break.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_new_group_nav(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """In the Bulk, moving between a new parent and its charges, and unlinking them, from both forms (project 66, TL-11)."""
    print_section("Frontend TX Bulk New Group Navigation Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-new-group-nav.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_view_open_edit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The view's pencil on a row reached with «Open» opens that row in the Bulk, also when the page's list lacks it (project 66, TL-1c)."""
    print_section("Frontend TX View Open Edit Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-view-open-edit.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_promote_charges(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """No pair-promote for a leg that still has linked charges; «scollega» then merge, saved in one batch (project 66, C21)."""
    print_section("Frontend TX Bulk Promote Charges Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-promote-charges.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_promote_charges_off(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """«Link as pair» on the Transactions page, off with its reason when a leg has linked charges (project 66, C22)."""
    print_section("Frontend TX Promote Charges Off Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-promote-charges-off.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_charge_links(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """The linked charges a plugin names (ref / parent_ref) through the import wizard to the Bulk and the save (project 66, P1b)."""
    print_section("Frontend TX Import Charge Links Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-charge-links.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_crud_full(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Full CRUD lifecycle E2E tests for transactions."""
    print_section("Frontend TX CRUD Full Lifecycle Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-crud-full.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_commit_all_types(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run commit-to-API E2E tests for every transaction type (standalone + paired + edit + delete)."""
    print_section("Frontend TX Commit All Types Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-commit-all-types.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_suggest_ux(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run BulkModal Suggest UX E2E tests (split badge, type preview, undo, suggest banner, ActionModal rows)."""
    print_section("Frontend TX Bulk Suggest UX Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-suggest-ux.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_promote_exec(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run BulkModal promote-execution + restore-and-edit E2E tests (D2 coverage)."""
    print_section("Frontend TX Bulk Promote Execution Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-promote-exec.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_promote_split(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run BulkModal merged-pair sign + «Split pair» before the save E2E tests (J-67: F3 split of a mixed merge, F1 the paying leg shown, F2 its cash sign, G create+create guard)."""
    print_section("Frontend TX Bulk Promote Split Tests")
    if not _ensure_frontend_build():
        return False
    # Every test registers its own account and writes only there: no seeded row is read.
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-promote-split.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_promote_cost_basis(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run BulkModal promote → receiver without cost basis E2E tests (new/saved receiver, Merge all)."""
    print_section("Frontend TX Bulk Promote Cost Basis Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-promote-cost-basis.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_fx_implied_rate(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run FX Implied Rate & Spread E2E tests (banner suffix, FormModal marker, semantic ordering)."""
    print_section("Frontend TX FX Implied Rate Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-fx-implied-rate.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_wac(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX WAC Preview E2E tests."""
    print_section("Frontend TX WAC Preview Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-wac.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_wac_bulk(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX WAC BulkModal Cell Rendering E2E tests (Bug 9, 10, 11 + link_uuid fix)."""
    print_section("Frontend TX WAC BulkModal Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-wac-bulk.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_wac_formmodal(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX WAC FormModal Payload E2E tests (FM1-FM9: cost_basis_mode propagation)."""
    print_section("Frontend TX WAC FormModal Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-wac-formmodal.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_wac_fx(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX WAC FX Sync E2E tests (sync modal, qualifying table cross-FX, tooltip)."""
    print_section("Frontend TX WAC FX Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-wac-fx.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_wac_mode(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX WAC Mode Toggle E2E tests (auto/manual, blur, placeholder)."""
    print_section("Frontend TX WAC Mode Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-wac-mode.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_wac_unit_toggle(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX Cost Basis Total/Per-unit toggle E2E tests."""
    print_section("Frontend TX WAC Unit Toggle Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-wac-unit-toggle.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_transfer_auto_cost(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX Transfer Auto Cost E2E tests (CHANGELOG 1.2: a transfer in Auto takes the sender's average cost)."""
    print_section("Frontend TX Transfer Auto Cost Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-transfer-auto-cost.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_auto_cost_refusal(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX Auto Cost Refusal E2E tests (J-57: an Auto cost with nothing to average is refused, a cost by hand — 0 included — saves, the editor leads to the refused row)."""
    print_section("Frontend TX Auto Cost Refusal Tests")
    if not _ensure_frontend_build():
        return False
    # Every test registers its own account and uploads its own synthetic report: no seeded row is read.
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-auto-cost-refusal.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_event_picker(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX Event Picker E2E tests (card-style dropdown, delta, slider, visibility)."""
    print_section("Frontend TX Event Picker Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-event-picker.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_event_reconciliation(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX Event Reconciliation E2E tests (N68: re-link the transactions that lost their event)."""
    print_section("Frontend TX Event Reconciliation Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-event-reconciliation.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_event_create_exists(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run «+ New event» never-overwrites E2E tests (release 1.3, decision 20; I-10 S4)."""
    print_section("Frontend TX «+ New event» Exists Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-event-create-exists.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_brim_import(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run BRIM Import Wizard E2E tests (wizard flow, parse, resolve, import to BulkModal)."""
    print_section("Frontend TX BRIM Import Wizard Tests")
    if not _ensure_frontend_build():
        return False
    # Populate DB with broker report files (--with-reports flag)
    if not db_populate(verbose=verbose, force=True, with_reports=True):
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-brim-import.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_ca_contract(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the plugin -> frontend contract E2E tests (CA fixture as the message)."""
    print_section("Frontend TX Import Plugin Contract Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-ca-contract.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_asset_identity(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the asset identity E2E tests (unification step, dual-ISIN bonds)."""
    print_section("Frontend TX Import Asset Identity Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-asset-identity.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_resolution(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Import Wizard Resolution E2E tests (resolve section, identifier prompt, create asset)."""
    print_section("Frontend TX Import Resolution Tests")
    if not _ensure_frontend_build():
        return False
    # Populate DB with broker report files (--with-reports flag for generic_simple.csv)
    if not db_populate(verbose=verbose, force=True, with_reports=True):
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-resolution.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_upload(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Import Wizard upload-step E2E tests (client-side validation, broker assign, discard guard)."""
    print_section("Frontend TX Import Upload Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-upload.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_report_set(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Import Wizard report-set E2E tests (Danske Bank sets through steps 1-4; each test owns its broker and uploads).

    Desktop and mobile: a test tagged @mobile runs on the mobile project only, every other test on desktop only.
    """
    print_section("Frontend TX Import Report Set Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-report-set.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_tx_import_degiro(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Import Wizard DEGIRO E2E tests (Account Statement in English; currency conversions as linked pairs in review and editor)."""
    print_section("Frontend TX Import DEGIRO Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-degiro.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_broker_mismatch(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Import Wizard broker-mismatch E2E tests (a file its broker's default import plugin cannot read: Move, no question, Remove)."""
    print_section("Frontend TX Import Broker Mismatch Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-broker-mismatch.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_scalable_transfers(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Import Wizard + bulk editor Scalable transfer E2E tests (new + new and new + saved internal transfers merged into Cash Transfers)."""
    print_section("Frontend TX Import Scalable Transfers Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-scalable-transfers.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_report_set_guide(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the import guide's gap-fix step on desktop and mobile (report sets C3, R9; a disposable account per test)."""
    print_section("Frontend TX Import Report Set Guide Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-report-set-guide.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_tx_import_asset_inspector(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Group E inspector metadata persistence and nested-dialog E2E regressions."""
    print_section("Frontend TX Import Asset Inspector Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-asset-inspector.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_fx_completeness(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run paired FX readiness, local staging and real commit regressions."""
    print_section("Frontend TX FX Completeness Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-fx-completeness.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_matching(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run independent BRIM matching contract checks."""
    print_section("Frontend TX Import Matching Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-matching.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_duplicate_precedence(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run cross-file duplicate keeper vs DB/editor collision regressions."""
    print_section("Frontend TX Import Duplicate Precedence Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-duplicate-precedence.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_diagnostics(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run balance contributor and chronological workspace regressions."""
    print_section("Frontend TX Bulk Diagnostics Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-diagnostics.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_import_handoff(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the bulk editor after an import hand-over (F1: one validation per import, todo banners that lead to their rows)."""
    print_section("Frontend TX Bulk Import Handoff Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-import-handoff.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_possible_split(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Bulk editor's possible-split banner (W-B87): Revolut STOCK SPLIT -> banner -> create or link the SPLIT event."""
    print_section("Frontend TX Bulk Possible Split Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-possible-split.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_file_selection(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run owned-file pagination, selection and uploaded-broker folding regressions."""
    print_section("Frontend TX Import File Selection Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-file-selection.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_import_flow(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Import Wizard analyze-step + navigation + review-controls E2E tests."""
    print_section("Frontend TX Import Flow Tests")
    if not _ensure_frontend_build():
        return False
    # Parses the seeded generic_simple.csv report → needs --with-reports.
    if not db_populate(verbose=verbose, force=True, with_reports=True):
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-import-flow.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_broker_icon_hydration(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the at-most-one broker detail request per cache generation checks (C3)."""
    print_section("Frontend TX Broker Icon Hydration Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-broker-icon-hydration.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_reward_form(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run TX REWARD form E2E tests (79 STK-2a: value on receipt prefilled from the price history, no Auto, a typed value saved)."""
    print_section("Frontend TX Reward Form Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-reward-form.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_reward_fill(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the bulk «fill from price history» E2E test (79 STK-4b: imported REWARDs valued at the close of their day)."""
    print_section("Frontend TX Reward Fill Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-reward-fill.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_bulk_row_order(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the BulkModal same-date creation-order E2E test (C4: E-order)."""
    print_section("Frontend TX Bulk Row Order Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-bulk-row-order.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_selection_after_bulk(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Transactions page selection-after-operation E2E tests (K step 12a)."""
    print_section("Frontend TX Selection After Bulk Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-selection-after-bulk.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_tx_split_refusal(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the refused Split pair / Promote pair E2E tests (W-B39)."""
    print_section("Frontend TX Split Refusal Tests")
    if not _ensure_frontend_build():
        return False
    # The split test's pair is a TRANSFER of the seeded ETH-USD asset (fixtures/owned-pair.ts).
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("transactions/tx-split-refusal.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_transaction_all(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run all Transaction E2E tests."""
    if _common.nothing_left_to_run("front-transaction"):
        return _common.consolidated_verdict("front-transaction")
    reset_setup_scope()
    return _run_test_suite(
        suite_name="All Transaction Tests (E2E)",
        tests=_get_category_tests_for_all("front-transaction", verbose, ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage),
        verbose=verbose,
        header_msg="All Transaction Tests (E2E)",
        summary_title="Transaction Test Summary",
        success_msg="All Transaction tests passed! 🎉",
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all frontend transaction test entries."""
    cat = make_category(help_text="Frontend Transaction E2E tests (bulk modal, form, paired, type swap, table read-view, broker access, tooltips)", description="""Frontend Transaction Tests\n\nOptions: --ui, --headed, --debug""")
    add_test(cat, "transactions-modals", front_transactions_modals, name="Transaction Modal Tests", desc="BulkModal, FormModal, paired rows, type swap, i18n, CRUD", tests="transactions/transactions-modals.spec.ts")
    add_test(cat, "transactions-table", front_transactions_table, name="TransactionsTable Tests", desc="Main read-view table: pairs, ghost rows, GoTo, actions, selection", tests="transactions/transactions-table.spec.ts")
    add_test(cat, "tx-broker-access", front_tx_broker_access, name="TX Broker Access Tests", desc="Broker dropdown filtering, hidden broker lock, edit button visibility, enum filters", tests="transactions/tx-broker-access.spec.ts")
    add_test(cat, "tx-paired-edit", front_tx_paired_edit, name="TX Paired Edit Tests", desc="Clone INTEREST qty=0, paired edit payload, flat mode adjacency", tests="transactions/tx-paired-edit.spec.ts")
    add_test(cat, "tx-tooltips", front_tx_tooltips, name="TX Tooltip Tests", desc="Linked pair 🔗: its name, and its help naming the partner broker with the role in words; a hidden broker says no access", tests="transactions/tx-tooltips.spec.ts")
    add_test(cat, "tx-delete", front_tx_delete, name="TX Delete Tests", desc="Single-row delete through the bulk workspace (T4): pre-marked rows, pair auto-include + collapse, split hint, committed:false inline error, PickerModal guard", tests="transactions/tx-delete.spec.ts")
    add_test(cat, "tx-picker-pagination", front_tx_picker_pagination, name="TX Picker Pagination Tests", desc="PickerModal pagination, reset on reopen, tooltip richness, validation banners", tests="transactions/tx-picker-pagination.spec.ts")
    add_test(cat, "tx-clone", front_tx_clone, name="TX Clone Tests", desc="Clone standalone, paired, qty=0, commit pair, viewer guard", tests="transactions/tx-clone.spec.ts")
    add_test(cat, "tx-bulk-operations", front_tx_bulk_operations, name="TX Bulk Operations Tests", desc="Mixed commit, reset, picker guard, pair validation, mark delete", tests="transactions/tx-bulk-operations.spec.ts")
    add_test(cat, "tx-edit-save-gate", front_tx_edit_save_gate, name="TX Edit Save Gate Tests", desc="Issue #58: changing the type or the asset of a stored row keeps Apply and Save-all enabled, and the discard question agrees", tests="transactions/tx-edit-save-gate.spec.ts")
    add_test(cat, "tx-clear-note", front_tx_clear_note, name="TX Clear Note Tests", desc="FM-14: the note and the tags of a saved transaction emptied in the Form, saved, stay empty when it is opened again; on a disposable account", tests="transactions/tx-clear-note.spec.ts")
    add_test(cat, "tx-split-promote", front_tx_split_promote, name="TX Split & Promote Tests", desc="Split paired, promote standalone, merge modal, guards, non-regression", tests="transactions/tx-split-promote.spec.ts")
    add_test(cat, "tx-charges-view", front_tx_charges_view, name="TX Linked Charges View Tests", desc="Project 66 F2: a BUY with a FEE and a TAX linked, opened read-only: the section lists the two charges with their notes and the total charged", tests="transactions/tx-charges-view.spec.ts")
    add_test(
        cat,
        "tx-form-phone-width",
        front_tx_form_phone_width,
        name="TX Form Phone Width Tests",
        desc="Testlist 3.9, at 375 px on a disposable account: a BUY and an asset TRANSFER pair of IWDA (long display name) opened in view mode then edit mode — tx-form-body and tx-form-modal-root do not scroll sideways, the view-mode pencil sits inside the screen",
        tests="transactions/tx-form-phone-width.spec.ts",
    )
    add_test(
        cat,
        "tx-form-mobile",
        front_tx_form_mobile,
        name="TX Form Mobile Tests",
        desc="Lane 66 TL-1d, on a disposable account: the view of a BUY of a long-named asset at 412/375 px fits sideways and shows the saved quantity and the amount's magnitude with no check fired; the date field shows the whole date at 320-640 px in the New and Edit forms; a new FEE's trash, and a saved FEE's Open/Unlink/trash in the Bulk edit form, sit on the charge's title line; guard at 1280 px",
        tests="transactions/tx-form-mobile.spec.ts",
    )
    add_test(cat, "tx-charges-table", front_tx_charges_table, name="TX Linked Charges Table Tests", desc="Project 66 F5: charges folded under the BUY, kept under a broker filter, on their own under types=FEE, flat under a sort", tests="transactions/tx-charges-table.spec.ts")
    add_test(cat, "tx-charges-link-delete", front_tx_charges_link_delete, name="TX Charges Link and Delete Tests", desc="Project 66 F6: link BUY+FEE+TAX from the bar, otherBroker off, delete with all/keep, no panel if all selected", tests="transactions/tx-charges-link-delete.spec.ts")
    add_test(
        cat,
        "tx-charges-unlink",
        front_tx_charges_unlink,
        name="TX Charges Unlink Tests",
        desc="Project 66 TL-9: on the Transactions page, a BUY and its TAX ticked → «Unlink» (count 1) → the panel; cancel saves nothing; confirm → event tx.charges.unlinked and the TAX has no parent, read back by id; a BUY and a free FEE → no «Unlink»; on a phone a BUY and the TAX of another BUY → «Link» off (linked) and «Unlink» (1) together, no sideways scroll, «Unlink» tapped",
        tests="transactions/tx-charges-unlink.spec.ts",
    )
    add_test(
        cat,
        "tx-charges-write",
        front_tx_charges_write,
        name="TX Charges Write Tests",
        desc="Project 66 F7-b: in the form the Bulk hosts, a new BUY with a FEE and a TAX saved linked; on a saved BUY the FEE note changed, the TAX unlinked, the FEE deleted — read back by id",
        tests="transactions/tx-charges-write.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-charges-grid",
        front_tx_bulk_charges_grid,
        name="TX Bulk Charges Grid Tests",
        desc="Project 66 F7-c1: in the Bulk a saved BUY's FEE and TAX are read on entry and grouped under it (chip with the count, closed; open when brought with the parent), indented rows without checkbox, double-click opens the charge's Form, an open group never split by a page, an unlinked TAX a top-level row «unlink»",
        tests="transactions/tx-bulk-charges-grid.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-charges-delete",
        front_tx_bulk_charges_delete,
        name="TX Bulk Charges Delete Tests",
        desc="Project 66 F7-c2: in the Bulk, «Delete» on a saved BUY with FEE+TAX opens the panel before marking; Cancel changes nothing; Keep → the BUY goes, its charges stay unlinked; Delete all → all three go; on a phone by tap — read back by id",
        tests="transactions/tx-bulk-charges-delete.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-charges-link",
        front_tx_bulk_charges_link,
        name="TX Bulk Charges Link Tests",
        desc="Project 66 F7-d: in the Bulk, «Link» a new BUY + new FEE and a saved BUY + saved free FEE (also by tap on a phone), saved and read back by id; «Open» from a FEE's form to its parent absent from the Bulk adds the parent",
        tests="transactions/tx-bulk-charges-link.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-charges-unlink",
        front_tx_bulk_charges_unlink,
        name="TX Bulk Charges Unlink Tests",
        desc="Project 66 TL-4: in the Bulk, a charge under its parent ticked → «Scollega» (saved, read back by id); P-19 «Delete selected» keeps a «del» charge «del»; select-all with an open and a closed group; long press on a phone; «Reset selected» after «Scollega»",
        tests="transactions/tx-bulk-charges-unlink.spec.ts",
    )
    add_test(
        cat,
        "tx-clone-charges",
        front_tx_clone_charges,
        name="TX Clone Charges Tests",
        desc="Project 66 TL-3: «Clona» on a BUY with FEE+TAX copies them under the BUY copy on their own dates (page, selection, Bulk «Clona riga»); TL-10: a FEE cloned alone (page or Bulk «Clona riga», under any parent) is a free copy, nothing said; a failed charges read copies the BUY alone with a warning; «del»/«scollega» charges are not copied; trash on the BUY copy takes its untouched charge copies; a free FEE copy given another asset asks nothing and is saved free; TL-3b: the BUY copy given another asset takes its charge copies along (all-new group), saved with each copy on its own date — read back from the server",
        tests="transactions/tx-clone-charges.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-charges-picker",
        front_tx_bulk_charges_picker,
        name="TX Bulk Charges Picker Tests",
        desc="Project 66 TL-2: in the Bulk, «Link an existing charge…» of a parent's form offers the Bulk's rows — a new FEE row (by its row reference) to a new BUY row or to a BUY still in its first form, picked → under the BUY, saved linked; a saved FEE «del» here is not offered, one unlinked here is and saves with its new parent; a saved free FEE outside the Bulk is offered, one also in the Bulk once — read back by id",
        tests="transactions/tx-bulk-charges-picker.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-group-sync",
        front_tx_bulk_group_sync,
        name="TX Bulk Group Sync Tests",
        desc="Project 66 TL-3b: in the Bulk, an all-new group (a BUY copy from «Clona» and its charge copies) keeps broker and asset in step — the asset changed in a charge copy's Form moves the parent and the sibling (help line shown), a FEE born in the parent's Form keeps the asset of its own Form and moves the group; a new BUY with a saved FEE linked under it (no help line): its asset changed in a reopened Form (TL-12) asks first, naming the FEE — «Cancel» keeps everything, «Confirm» leaves the FEE free on its asset and «Save all» passes; the same with the FEE picked in the same opening, beside a new FEE that follows — read back from the server",
        tests="transactions/tx-bulk-group-sync.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-charges-context",
        front_tx_bulk_charges_context,
        name="TX Bulk Charges Context Tests",
        desc="Project 66 TL-14 (D-12): a saved FEE unlinked in the Bulk from its saved BUY — the BUY absent: a grey context row of the BUY above the FEE («perde 1», never an operation), the FEE «era sotto #BUY»; the BUY in the Bulk: no context row, «perde 1» on its own row; «Save all» frees the FEE and leaves the BUY counting its TAX — read back from the server",
        tests="transactions/tx-bulk-charges-context.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-role-break",
        front_tx_bulk_role_break,
        name="TX Bulk Role Break Tests",
        desc="Project 66 TL-15: a change of type that takes a new row of the Bulk out of its role opens one window (tx-form-role-break) — a new FEE under a new BUY turned into a DEPOSIT, «Delete the buy» → saved as a free DEPOSIT with no asset and no BUY; a new BUY turned into a TAX on another day, «Unlink» → both free, the FEE on the BUY's old broker, asset and day; at 375 px the three buttons fit with no sideways scroll — read back by id",
        tests="transactions/tx-bulk-role-break.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-new-group-nav",
        front_tx_bulk_new_group_nav,
        name="TX Bulk New Group Navigation Tests",
        desc="Project 66 TL-11: in the Bulk, a new BUY and the FEE born in its form — the FEE's form shows the BUY by its row label, «Open» there (the FEE highlighted) and back, «Unlink» from either form → a row of its own, saved with no parent on the BUY's broker, asset and date; a saved free FEE linked under a new BUY, unlinked in its form → nothing sent about its parent, still free — read back by id",
        tests="transactions/tx-bulk-new-group-nav.spec.ts",
    )
    add_test(
        cat,
        "tx-view-open-edit",
        front_tx_view_open_edit,
        name="TX View Open Edit Tests",
        desc="Project 66 TL-1c, Transactions page: a second FEE saved after the page loaded, reached with «Open» from its BUY's view (fetched by id, not in the page's list) — the view's pencil opens that FEE in edit in the Bulk, not an empty Bulk; guard: a BUY of the list reached with «Open» from its FEE opens in edit",
        tests="transactions/tx-view-open-edit.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-promote-charges",
        front_tx_bulk_promote_charges,
        name="TX Bulk Promote Charges Tests",
        desc="Project 66 C21, on a disposable account with two brokers: a saved DEPOSIT with a linked FEE and the saved WITHDRAWAL that cancels it — the Bulk offers no merge while the FEE is linked; «scollega» in the DEPOSIT's Form brings the banner's offer back (the search asked again); merged and saved in one batch (unlink + promote): the server holds the CASH_TRANSFER pair and the FEE with no parent",
        tests="transactions/tx-bulk-promote-charges.spec.ts",
    )
    add_test(
        cat,
        "tx-promote-charges-off",
        front_tx_promote_charges_off,
        name="TX Promote Charges Off Tests",
        desc="Project 66 C22, on a disposable account with two brokers: a saved DEPOSIT with a linked FEE and the saved WITHDRAWAL that cancels it — on the Transactions page «Link as pair» is off (aria-disabled, data-disabled-reason hasCharges), a click opens its reason naming the DEPOSIT and no dialog; without a charge it is on and opens the confirmation",
        tests="transactions/tx-promote-charges-off.spec.ts",
    )
    add_test(
        cat,
        "tx-import-charge-links",
        front_tx_import_charge_links,
        name="TX Import Charge Links Tests",
        desc="Project 66 P1b: a generic CSV BUY + FEE named by ref / parent_ref (added on the wire) imported through the wizard: the FEE arrives under the BUY and is saved linked; with the BUY or the FEE already saved (a duplicate, unticked) the other is saved alone, nothing refused — read back by broker",
        tests="transactions/tx-import-charge-links.spec.ts",
    )
    add_test(cat, "tx-crud-full", front_tx_crud_full, name="TX CRUD Full Lifecycle Tests", desc="Full CRUD lifecycle: standalone, paired, split, promote, bulk, suggest, cash sign", tests="transactions/tx-crud-full.spec.ts")
    add_test(cat, "tx-commit-all-types", front_tx_commit_all_types, name="TX Commit All Types Tests", desc="End-to-end commit for every TX type: standalone + paired create, edit, delete", tests="transactions/tx-commit-all-types.spec.ts")
    add_test(cat, "tx-bulk-suggest-ux", front_tx_bulk_suggest_ux, name="TX Bulk Suggest UX Tests", desc="Split badge, type preview, undo split, suggest banner, ActionModal AFTER rows", tests="transactions/tx-bulk-suggest-ux.spec.ts")
    add_test(cat, "tx-bulk-promote-exec", front_tx_bulk_promote_exec, name="TX Bulk Promote Execution Tests", desc="Promote execution: edit+edit/create+create/mixed, merge modal confirm/cancel, banner link, restore-and-edit", tests="transactions/tx-bulk-promote-exec.spec.ts")
    add_test(
        cat,
        "tx-bulk-promote-split",
        front_tx_bulk_promote_split,
        name="TX Bulk Promote Split Tests",
        desc="J-67, each test on a disposable account with two brokers of its own: the editor holds a withdrawal's cash as its magnitude, and a merge with a saved row (mixed, edit+edit) changes the type without moving the sign — F3 (red) a saved DEPOSIT on B + a new WITHDRAWAL on A merged by the banner, then «Split pair» before the save: the grid gives each leg its type back, the commit sends one WITHDRAWAL create on A, no update, no promote, and the account holds it (soft; the grid, the request, the answer and the rows read back in every message, annotation «J-67 F3 verdict»: REFUSED / WRONG DATA SAVED / RIGHT); F1 (red) a saved WITHDRAWAL + a new DEPOSIT merged → the pair is shown as the withdrawal («From:»); F2 (red) its cash cell reads −X / +X; G (guard) two new rows merged (shown as the withdrawal, −X / +X), split (WITHDRAWAL / DEPOSIT again), saved as two creates and no promote",
        tests="transactions/tx-bulk-promote-split.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-promote-cost-basis",
        front_tx_bulk_promote_cost_basis,
        name="TX Bulk Promote Cost Basis Tests",
        desc="48c3f52a9 in the bulk editor, owned asset and brokers: a promoted TRANSFER receiver without a cost basis refuses the whole batch with costBasisRequired — PC1 new receiver (Manual, empty) + saved sender via the selection toolbar → create issue; PC3 «Merge all» with a valid cash pair → the one create issue; each checks the commit answer against the sent request, that nothing was written, and that the refused-save issue jumps to the pair's row only; PC4 the banner offers a new +5 only the saved −5 it cancels, never the saved −3 beside it (nothing saved). Lot 42 (D2, a row linked to an asset event is never promoted): PC2 a saved SPLIT-linked receiver beside a new sender → no banner, no selection promote; PC2b the linked receiver outside the editor → the 💡 offers only its unlinked twin; PC2c the linked receiver inside → the editor sends its asset_event_id and the 💡 offers it nothing",
        tests="transactions/tx-bulk-promote-cost-basis.spec.ts",
    )
    add_test(cat, "tx-fx-implied-rate", front_tx_fx_implied_rate, name="TX FX Implied Rate Tests", desc="FX implied rate in banner suffix + FormModal marker + semantic ordering", tests="transactions/tx-fx-implied-rate.spec.ts")
    add_test(cat, "tx-wac", front_tx_wac, name="TX WAC Preview Tests", desc="WAC preview toggle, auto/manual, recalculate, qualifying TXs, missing FX", tests="transactions/tx-wac.spec.ts")
    add_test(cat, "tx-wac-bulk", front_tx_wac_bulk, name="TX WAC BulkModal Tests", desc="BulkModal WAC cell rendering: auto value, manual propagation, DB rows, clone link_uuid", tests="transactions/tx-wac-bulk.spec.ts")
    add_test(cat, "tx-wac-formmodal", front_tx_wac_formmodal, name="TX WAC FormModal Tests", desc="FormModal WAC payload: cost_basis_mode propagation, auto/manual toggle, partner rows", tests="transactions/tx-wac-formmodal.spec.ts")
    add_test(cat, "tx-wac-fx", front_tx_wac_fx, name="TX WAC FX Tests", desc="WAC FX sync modal, qualifying table cross-currency arrow, tooltip format, stale banner", tests="transactions/tx-wac-fx.spec.ts")
    add_test(cat, "tx-wac-mode", front_tx_wac_mode, name="TX WAC Mode Tests", desc="WAC auto/manual toggle, blur-without-change stays auto, placeholder with validate hint", tests="transactions/tx-wac-mode.spec.ts")
    add_test(cat, "tx-wac-unit-toggle", front_tx_wac_unit_toggle, name="TX WAC Unit Toggle Tests", desc="Cost basis Total/Per-unit display toggle, round-trip conversion, commit payload stays per-unit, localStorage persistence", tests="transactions/tx-wac-unit-toggle.spec.ts")
    add_test(
        cat,
        "tx-transfer-auto-cost",
        front_tx_transfer_auto_cost,
        name="TX Transfer Auto Cost Tests",
        desc="CHANGELOG 1.2, each test on a disposable account with its own brokers and manual asset (A buys 10 @ 100 + 10 @ 200, average 150, quoted 180): a TRANSFER A → B entered in the editor's form with the cost basis left in Auto — the form and the editor cell propose 150, the commit sends the receiving side in Auto and the server answers it averaged A at 150, the saved receiving row costs 150, the Dashboard report and Positions table (average-cost column shown through the column menu) give B 150 per unit; T1 the whole position (B 20 @ 150, gain 600 not 3600, nothing left on A), T2 a partial one (B 8 @ 150, A keeps 12 @ 150)",
        tests="transactions/tx-transfer-auto-cost.spec.ts",
    )
    add_test(
        cat,
        "tx-auto-cost-refusal",
        front_tx_auto_cost_refusal,
        name="TX Auto Cost Refusal Tests",
        desc="J-57 complete, each test on a disposable account with its own broker and asset: E1 (red: data-code) the editor's form refuses an Auto ADJUSTMENT +5 on a broker that never held the asset — autoCostEmptyPool on the wire and as tx-form-issue[data-code], Save all refused and nothing written — then Manual 0 saves it at cost 0 (API); on a synthetic CoinTracking export (a crypto Deposit is an ADJUSTMENT +q, no cost, no todo) uploaded over the API and walked through the wizard: E2 (red) after the hand-over the Receive is refused autoCostEmptyPool, the issue names its row and the grid is on it, highlighted, without a click, then Manual 0 saves the whole import at cost 0 (API); E2-⚡ (red) from page 1, Validate now and a refused Save page the grid to the OLDEST of two refused Receives, a background validation does not; E3 (control) the cascade — two Auto Receives both refused, Manual 0 on the earlier lets the later pass in Auto, both saved at 0; E4 (red) a blocking cost_basis_override todo injected into the parse — the row's form opens in Manual, empty, Apply empty keeps the todo and holds Save, 0 answers it",
        tests="transactions/tx-auto-cost-refusal.spec.ts",
    )
    add_test(cat, "tx-event-picker", front_tx_event_picker, name="TX Event Picker Tests", desc="Event picker card-style dropdown, delta, slider range, type visibility", tests="transactions/tx-event-picker.spec.ts")
    add_test(
        cat,
        "tx-event-reconciliation",
        front_tx_event_reconciliation,
        name="TX Event Reconciliation Tests",
        desc="N68, each test on a disposable account with its own broker, asset and events: the Transactions page's reconcile button opens the modal, which lists the unlinked event-type transactions with the server's verdict (unique / none / several) and offers the link on the unique rows only; linking one sends the commit, removes the row and reloads the page (API read-back), link all links every unique row with ONE commit and leaves none/several, the empty state, closing links nothing; FB-19: the table's event column (code, emoji, translated name), the asset and broker column filters (link all acts on the rows left), link selected, and the creation of the missing events (one row or the selection: suggested value, ONE create request, rows become unique; a refusal keeps the dialog and creates nothing)",
        tests="transactions/tx-event-reconciliation.spec.ts",
    )
    add_test(
        cat,
        "tx-event-create-exists",
        front_tx_event_create_exists,
        name="TX «+ New event» Exists Tests",
        desc="Release 1.3, decision 20 (W E1b), each test on an asset of its own: «+ New event» is sent in create mode; on a date and type the asset already holds (manual, or provider through a scheduled_investment assignment) the modal shows the events there and writes nothing — «Use this» links one, «Edit this» (manual only) prefills it with its own decimals and saves it by id, a provider event has only a note and «Use this», «Cancel» returns to the typed values; the picker holds the id the response names (I-10 S4, two same-key events); a refused save reads as a sentence, never [object Object] nor a raw code",
        tests="transactions/tx-event-create-exists.spec.ts",
    )
    add_test(cat, "tx-brim-import", front_tx_brim_import, name="TX BRIM Import Wizard Tests", desc="Import Wizard flow: open, select file, parse, resolve assets, import to BulkModal", tests="transactions/tx-brim-import.spec.ts")
    add_test(cat, "tx-ca-contract", front_tx_ca_contract, name="TX Import Plugin Contract Tests", desc="plugin->frontend channels: notices, evidence, field todos, split hints, asset notices", tests="transactions/tx-import-ca-contract.spec.ts")
    add_test(cat, "tx-asset-identity", front_tx_asset_identity, name="TX Import Asset Identity Tests", desc="Unification step: certain/proposed/lone states, merge, split, rename, primary ISIN election", tests="transactions/tx-import-asset-identity.spec.ts")
    add_test(cat, "tx-import-resolution", front_tx_import_resolution, name="TX Import Resolution Tests", desc="Advanced resolve flow: resolve section, asset picker, identifier prompt, create asset, full E2E", tests="transactions/tx-import-resolution.spec.ts")
    add_test(cat, "tx-import-upload", front_tx_import_upload, name="TX Import Upload Tests", desc="Upload step: extension/size validation, error banner, broker assign, drop-zone collapse, discard guard", tests="transactions/tx-import-upload.spec.ts")
    add_test(
        cat,
        "tx-import-report-set",
        front_tx_import_report_set,
        name="TX Import Report Set Tests",
        desc="Report sets (C2): step-1 missing-export warning, step-2 set card (complete, incomplete, upload missing, exclude), the set as one analysis row with its pairing detail, review hiding the rows before H0; (C3) the gap-fix step after Import (R5 opening deposit selected by default, a new request on Back + Import, gap_fix rows in the editor; R6 none selected; R7 a single generic CSV never asks it) and the FilesTable set badges in the broker's import files (R8); on mobile (tests tagged @mobile), the set card's header and timeline fit a phone",
        tests="transactions/tx-import-report-set.spec.ts",
    )
    add_test(
        cat,
        "tx-import-report-set-guide",
        front_tx_import_report_set_guide,
        name="TX Import Report Set Guide Tests",
        desc="Report sets (C3, R9) on desktop and mobile: the import guide's step on the gap-fix (import.gapFix, between review and bulk) anchored on the step's Continue, with a disposable account whose earlier import-guide steps are completed over the API",
        tests="transactions/tx-import-report-set-guide.spec.ts",
    )
    add_test(
        cat,
        "tx-import-degiro",
        front_tx_import_degiro,
        name="TX Import DEGIRO Tests",
        desc="DEGIRO Account Statement in English: currency conversions as one row per linked pair in review (From/To, implied rate, one tick for both legs), handed to the editor as pairs that validate",
        tests="transactions/tx-import-degiro.spec.ts",
    )
    add_test(
        cat,
        "tx-import-broker-mismatch",
        front_tx_import_broker_mismatch,
        name="TX Import Broker Mismatch Tests",
        desc="Step 1 upload vs the broker's default import plugin (Scalable Capital): M1 on a disposable account, the overnight account's file on the broker account (broker_scalable) raises the mismatch modal with the plugin-check reason and one target, the overnight account (its generic-CSV broker dropped by the fallback rule), Continue disabled while it is open; Move re-uploads the file there in the same batch, deletes the old copy and step 2 lists it under the target; M2 on its own default broker no question and no plugin check; M3 Remove deletes the file, Continue is released and the wizard stays on step 1",
        tests="transactions/tx-import-broker-mismatch.spec.ts",
    )
    add_test(
        cat,
        "tx-import-scalable-transfers",
        front_tx_import_scalable_transfers,
        name="TX Import Scalable Transfers Tests",
        desc="Scalable Capital internal transfers (plan 37 step 11), each test on a disposable account with its two brokers (broker_scalable, broker_scalable_deposit): S1 both exports in one wizard run, new rows asked to promote-suggest under negative ids, the banner proposes exactly the two transfers (identified by the merge dialog's joined text), one merged and saved as a linked CASH_TRANSFER pair; S2 the broker account's cash rows saved over the API first, the overnight export imported, the 💡 (toolbar and row menu of the new transfer legs only) offers the saved sides, one added, the new + saved pair merged and saved as a linked CASH_TRANSFER through the mixed promote",
        tests="transactions/tx-import-scalable-transfers.spec.ts",
    )
    add_test(
        cat,
        "tx-import-asset-inspector",
        front_tx_import_asset_inspector,
        name="TX Import Asset Inspector Tests",
        desc="Group E: real metadata PATCH/GET/reopen, inactive assets, offline Ask Provider, currency wipe and comparison overlay hit-testing",
        tests="transactions/tx-import-asset-inspector.spec.ts",
    )
    add_test(cat, "tx-fx-completeness", front_tx_fx_completeness, name="TX FX Completeness Tests", desc="Broker-before-type readiness, precise local FX drafts, independent leg dates, funded commit and insufficient-funds rejection", tests="transactions/tx-fx-completeness.spec.ts")
    add_test(cat, "tx-import-matching", front_tx_import_matching, name="TX Import Matching Tests", desc="Independent primary/alternate identifier, inactive-asset, ambiguity and catalog refresh contract checks", tests="transactions/tx-import-matching.spec.ts")
    add_test(
        cat,
        "tx-import-duplicate-precedence",
        front_tx_import_duplicate_precedence,
        name="TX Import Duplicate Precedence Tests",
        desc="Cross-file duplicate keeper vs DB/editor collisions, badge compare target, resolver choices across the final recheck",
        tests="transactions/tx-import-duplicate-precedence.spec.ts",
    )
    add_test(cat, "tx-bulk-diagnostics", front_tx_bulk_diagnostics, name="TX Bulk Diagnostics Tests", desc="Complete balance-group rows, chronological display-only sorting, and stable payload identity", tests="transactions/tx-bulk-diagnostics.spec.ts")
    add_test(
        cat,
        "tx-bulk-import-handoff",
        front_tx_bulk_import_handoff,
        name="TX Bulk Import Handoff Tests",
        desc="F1 (D5) every import hand-over runs ONE validation, above the 50-row threshold too, an edit above it none, the next import one more; (D4) every entry of the todo banners (blockers and warnings) is a tx-bulk-todo-goto that pages the grid to its row and highlights it; owned broker, synthetic cash-only CSVs, nothing saved",
        tests="transactions/tx-bulk-import-handoff.spec.ts",
    )
    add_test(
        cat,
        "tx-bulk-possible-split",
        front_tx_bulk_possible_split,
        name="TX Bulk Possible Split Tests",
        desc="W-B87: a real Revolut STOCK SPLIT imported through the wizard (review note, ticker resolved to an owned asset) reaches the editor's tx-bulk-possible-split banner; SC1 create the SPLIT event from the mini modal (ratio) and link it, SC2 link a SPLIT created through the API; owned asset/broker/file, nothing saved",
        tests="transactions/tx-bulk-possible-split.spec.ts",
    )
    add_test(cat, "tx-import-file-selection", front_tx_import_file_selection, name="TX Import File Selection Tests", desc="Owned broker files: five-row pagination, cross-page selection and upload-only panel expansion", tests="transactions/tx-import-file-selection.spec.ts")
    add_test(cat, "tx-import-flow", front_tx_import_flow, name="TX Import Flow Tests", desc="Analyze step (detail modal, view-all, re-parse), step navigation, review selection toolbar + discard guard", tests="transactions/tx-import-flow.spec.ts")
    add_test(
        cat,
        "tx-broker-icon-hydration",
        front_tx_broker_icon_hydration,
        name="TX Broker Icon Hydration Tests",
        desc="C3: a broker icon never asks GET /brokers/{id} (an owned broker without icon fields, and one with a portal_url): it waits for the broker list, asked once, across a Refresh round trip; a by-id GET sent by hand is the witnesses' control",
        tests="transactions/tx-broker-icon-hydration.spec.ts",
    )
    add_test(cat, "tx-reward-form", front_tx_reward_form, name="TX Reward Form Tests", desc="79 STK-2a: REWARD through the FormModal, its value on receipt prefilled from the price history, no Auto toggle, a typed value saved", tests="transactions/tx-reward-form.spec.ts")
    add_test(
        cat,
        "tx-reward-fill",
        front_tx_reward_fill,
        name="TX Reward Fill Tests",
        desc="79 STK-4b: a generic CSV of two REWARDs imported into the bulk editor, «fill from price history»: the day with a close filled (Manual, the close, its currency), the gap day left open though the day before has a close; banner data-pending / result counts and the tx.bulk.rewards.filled event; nothing saved",
        tests="transactions/tx-reward-fill.spec.ts",
    )
    add_test(cat, "tx-bulk-row-order", front_tx_bulk_row_order, name="TX Bulk Row Order Tests", desc="C4 E-order: five new same-date rows keep their creation order in the BulkModal grid, read by owned description; editor discarded, nothing saved", tests="transactions/tx-bulk-row-order.spec.ts")
    add_test(
        cat,
        "tx-selection-after-bulk",
        front_tx_selection_after_bulk,
        name="TX Selection After Bulk Tests",
        desc="Step 12a: after an executed edit, clone, delete, add, link or unlink the toolbar and the table checkboxes are empty and one click selects one row; after a cancelled editor, link or unlink both are unchanged",
        tests="transactions/tx-selection-after-bulk.spec.ts",
    )
    add_test(
        cat,
        "tx-split-refusal",
        front_tx_split_refusal,
        name="TX Split Refusal Tests",
        desc="W-B39, each test on a disposable account with brokers of its own, the page's commit answered through page.route by a refusal the generated client's response schema accepts: S1 a linked TRANSFER pair split from its row menu and refused with wacFxUnavailable on the split → an error toast naming the pair (USD, no {placeholder}), the confirmation still open and usable, the pair still linked after Cancel; P1 a WITHDRAWAL and a DEPOSIT linked from the selection toolbar's plain confirm and refused with accessDenied on the receiving broker → an error toast naming that broker, the confirmation still open, both rows still standalone after Cancel; W6-6 M1/M2 Link as pair opens the merge dialog only when description or tags differ: rows differing only in date go to the plain confirm (no empty merge dialog), rows with different descriptions open the merge dialog",
        tests="transactions/tx-split-refusal.spec.ts",
    )
    add_test(
        cat,
        "tx-unit",
        front_tx_unit,
        test_names=False,
        name="TX Unit Tests (Vitest)",
        desc="Pure unit tests: txPayloadHelpers + txCommitApi + promoteHelpers + splitRowCharges + fixRowLifecycle + duplicateRecheckPayload + importReportSets + gapFixModel + GapFixStep (jsdom) + BrimNoticeList's report-issue link and figures (jsdom) + the notice counts of step 3 (importNotices, NoticeCounts, AnalyzeStep; jsdom)",
        tests="vitest",
    )
    add_test(cat, "all", front_transaction_all, test_names=False, name="All Transaction Tests", desc="Run all Transaction E2E tests")
    registry["front-transaction"] = cat
