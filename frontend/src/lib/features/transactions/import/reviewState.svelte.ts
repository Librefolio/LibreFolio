/**
 * Step «review» of the import wizard: which merged rows it shows and which one hand-over takes, the reasons a row is left
 * out (before the broker opened, before the start of its history, an asset still unresolved, a duplicate), the counts the
 * step and the footer print, the table's columns and the ticks. The wizard keeps the merged rows themselves — the merge,
 * the corrections, the resolver and the alignment with the bank work on them too — so they come in as a getter and a
 * setter; this module keeps what belongs to the review alone.
 *
 * Call during component initialisation: it registers the two effects that untick a row the review can never import.
 */
import {getBrokerInfo} from '$lib/stores/reference/brokerStore';
import type {ColumnDef} from '$lib/components/table/types';
import type DataTable from '$lib/components/table/DataTable.svelte';
import type {FxMarketLookup} from '$lib/features/fx/fxMarketLookup';
import type {ImportTodo} from '$lib/features/transactions/txPayloadHelpers';
import {isFakeAssetId} from '$lib/features/transactions/import/isFakeAssetId';
import {type MergedTx, type AssetResolution} from '$lib/features/transactions/import/importTypes';
import {duplicateStatusIsSelectedWarning, isResolvedAwayDuplicate} from '$lib/features/transactions/import/importDedup';
import {
    brokerIdForTx,
    beforeOpeningInfo,
    isBeforeHistory as isBeforeHistoryPure,
    isBeforeOpening as isBeforeOpeningPure,
    isRepresentedNoAccount,
    isRowAssetResolved as isRowAssetResolvedPure,
    representedOperationCount,
    shouldAutoSelectOnRecheck,
} from '$lib/features/transactions/import/importRowState';
import {completePairsOnly, freshLinkFor, linkedPairs, setPairSelected} from '$lib/features/transactions/import/importPairs';
import {completeNeutralLegs, neutralLegPartners, selectWithNeutralLegs} from '$lib/features/transactions/import/importNeutralLegs';
import {chargeParents, chargesUnderParents, completeChargeNames} from '$lib/features/transactions/import/importChargeNames';
import {generateUUID} from '$lib/utils/core/uuid';
import type {TransactionCreateItem} from '$lib/types';
import type {createBrokerEditing} from './brokerEditing.svelte';
import {buildReviewColumns} from './reviewColumns';
import type {BrokerOpeningIssue, ParsedFileResult} from './wizardTypes';

export interface ReviewStateDeps {
    t: Parameters<typeof buildReviewColumns>[0];
    mergedTransactions: () => MergedTx[];
    setMergedTransactions: (rows: MergedTx[]) => void;
    parseResults: () => ParsedFileResult[];
    assetResolutions: () => AssetResolution[];
    brokers: () => ReturnType<typeof createBrokerEditing>['brokers'];
    /** What else is running: Import waits for it. */
    candidatesRefreshing: () => boolean;
    candidatesError: () => string | null;
    duplicateRecheckRunning: () => boolean;
    importPreparing: () => boolean;
    /** What the table's cells ask the wizard for. */
    fxRates: FxMarketLookup;
    getAssetDisplayName: (assetId: number | null | undefined) => string;
    openBadgeCompare: (mt: MergedTx) => void;
    openBrokerOpeningEditById: (brokerId: number) => Promise<void>;
}

export function createReviewState(deps: ReviewStateDeps) {
    const {t, setMergedTransactions, fxRates, getAssetDisplayName, openBadgeCompare, openBrokerOpeningEditById} = deps;
    const mergedTransactions = $derived(deps.mergedTransactions());
    const parseResults = $derived(deps.parseResults());
    const assetResolutions = $derived(deps.assetResolutions());
    const brokers = $derived(deps.brokers());
    const candidatesRefreshing = $derived(deps.candidatesRefreshing());
    const candidatesError = $derived(deps.candidatesError());
    const duplicateRecheckRunning = $derived(deps.duplicateRecheckRunning());
    const importPreparing = $derived(deps.importPreparing());

    let step4ShowResolveSection = $state(true);
    let step4TableRef = $state<DataTable<MergedTx> | undefined>(undefined);

    function getBrokerIdForTx(mt: MergedTx): number | null {
        return brokerIdForTx(mt, parseResults);
    }

    function getBeforeOpeningInfo(mt: MergedTx): {brokerId: number; openedAt: string} | null {
        return beforeOpeningInfo(mt, parseResults, brokers);
    }

    function isBeforeOpening(mt: MergedTx): boolean {
        return isBeforeOpeningPure(mt, parseResults, brokers);
    }

    let beforeOpeningIndices = $derived.by(() => new Set(mergedTransactions.filter(isBeforeOpening).map((t) => t.index)));

    $effect(() => {
        if (!mergedTransactions.some((t) => t.selected && beforeOpeningIndices.has(t.index))) return;
        setMergedTransactions(mergedTransactions.map((t) => (beforeOpeningIndices.has(t.index) ? {...t, selected: false} : t)));
    });

    /** A report set's rows before H0: already represented in LibreFolio, hidden in the review and never imported. */
    function isBeforeHistory(mt: MergedTx): boolean {
        return isBeforeHistoryPure(mt, parseResults);
    }

    let beforeHistoryIndices = $derived.by(() => new Set(mergedTransactions.filter(isBeforeHistory).map((t) => t.index)));
    let showBeforeHistory = $state(false);

    $effect(() => {
        if (!mergedTransactions.some((t) => t.selected && beforeHistoryIndices.has(t.index))) return;
        setMergedTransactions(mergedTransactions.map((t) => (beforeHistoryIndices.has(t.index) ? {...t, selected: false} : t)));
    });

    /** True unless the row's asset is an unresolved fake mapping (no bound real asset yet). */
    function isRowAssetResolved(t: MergedTx): boolean {
        return isRowAssetResolvedPure(t, assetResolutions);
    }

    // Step 4 deriveds
    // A linked pair (a currency conversion's two legs) is one table row, its paying leg's; the counts stay in transactions.
    let pairs = $derived(linkedPairs(mergedTransactions));
    // IP-4: a row made without its account export and its neutral cash leg are two table rows with one selection.
    let neutralPartners = $derived(neutralLegPartners(mergedTransactions, parseResults));
    /** The rows the parse lists as made without an account export on a day already imported with it (a subset of the before-history rows). */
    let representedNoAccountIndices = $derived(new Set(mergedTransactions.filter((t) => isRepresentedNoAccount(t, parseResults)).map((t) => t.index)));
    let step4RepresentedNoAccountCount = $derived(representedOperationCount(mergedTransactions, parseResults));
    let mergedByIndex = $derived(new Map(mergedTransactions.map((t) => [t.index, t])));
    let step4LegRows = $derived(mergedTransactions.filter((t) => !isResolvedAwayDuplicate(t) && (showBeforeHistory || !beforeHistoryIndices.has(t.index))));
    // 66 TL-18: each linked charge right under its parent, on every row of the step whatever is ticked, so a row never
    // jumps under the user's finger. A pair's hidden leg is first set right after the row that shows it and dropped
    // after the ordering, so a charge of that leg lands under the pair's row.
    let step4Rows = $derived(chargesUnderParents(hiddenLegsAfterPartners(step4LegRows)).filter((t) => !pairs.hidden.has(t.index)));
    /** The rows one hand-over takes (`buildFinalTxList`): ticked, not before opening or history, pairs whole. */
    let handOverRows = $derived(
        completeNeutralLegs(
            completePairsOnly(
                mergedTransactions.filter((t) => t.selected && !beforeOpeningIndices.has(t.index) && !beforeHistoryIndices.has(t.index)),
                pairs,
            ),
            neutralPartners,
        ),
    );
    /**
     * 66 TL-18: the links the review draws, charge index → its parent's table row. Computed on the hand-over's rows with
     * the hand-over's rule, so the table shows what the editor will receive (D10); a parent that is a pair's hidden leg
     * answers through its shown partner.
     */
    let reviewChargeParents = $derived.by(() => {
        const shown = new Map<number, number>();
        for (const [charge, parent] of chargeParents(handOverRows)) shown.set(charge, pairs.hidden.has(parent) ? (pairs.partnerOf.get(parent) ?? parent) : parent);
        return shown;
    });
    /** Whether the step holds a linked charge, ticked or not: the type column's minimum, steady under the ticks. */
    let step4HasCharges = $derived(chargeParents(step4LegRows).size > 0);
    let reviewChargeCounts = $derived.by(() => {
        const counts = new Map<number, number>();
        for (const parent of reviewChargeParents.values()) counts.set(parent, (counts.get(parent) ?? 0) + 1);
        return counts;
    });
    let step4SelectedCount = $derived(
        completeNeutralLegs(
            completePairsOnly(
                mergedTransactions.filter((t) => t.selected && !beforeOpeningIndices.has(t.index)),
                pairs,
            ),
            neutralPartners,
        ).length,
    );
    let step4TotalCount = $derived(step4LegRows.filter((t) => !beforeOpeningIndices.has(t.index) && !beforeHistoryIndices.has(t.index)).length);

    /** `rows` with each pair's hidden leg moved right after its shown partner (a leg whose partner is absent is kept in place). */
    function hiddenLegsAfterPartners(rows: readonly MergedTx[]): MergedTx[] {
        const present = new Set(rows.map((t) => t.index));
        const legOf = new Map<number, MergedTx>();
        for (const t of rows) {
            const partner = pairs.partnerOf.get(t.index);
            if (pairs.hidden.has(t.index) && partner !== undefined && present.has(partner)) legOf.set(partner, t);
        }
        if (legOf.size === 0) return [...rows];
        const out: MergedTx[] = [];
        for (const t of rows) {
            const partner = pairs.partnerOf.get(t.index);
            if (pairs.hidden.has(t.index) && partner !== undefined && present.has(partner)) continue;
            out.push(t);
            const leg = legOf.get(t.index);
            if (leg) out.push(leg);
        }
        return out;
    }

    /** The other leg of a pair's row, shown as its "To"; undefined for a row that is no pair. */
    function pairPartner(mt: MergedTx): MergedTx | undefined {
        const partner = pairs.partnerOf.get(mt.index);
        return partner === undefined ? undefined : mergedByIndex.get(partner);
    }
    function neutralPartner(mt: MergedTx): MergedTx | undefined {
        const partner = neutralPartners.get(mt.index);
        return partner === undefined ? undefined : mergedByIndex.get(partner);
    }
    let step4UnresolvedCount = $derived(assetResolutions.filter((r) => r.resolvedAssetId === null).length);
    let step4MissingAssetCount = $derived(assetResolutions.filter((r) => r.resolvedAssetId === null && r.candidates.length === 0).length);
    let step4HasUnresolvedSelected = $derived(mergedTransactions.some((t) => t.selected && !beforeOpeningIndices.has(t.index) && !isRowAssetResolved(t)));
    let step4CanImport = $derived(step4SelectedCount > 0 && !step4HasUnresolvedSelected && !candidatesRefreshing && !candidatesError && !duplicateRecheckRunning && !importPreparing);
    let step4SelectedDuplicateCount = $derived(mergedTransactions.filter((t) => t.selected && !beforeOpeningIndices.has(t.index) && duplicateStatusIsSelectedWarning(t.duplicateStatus)).length);
    let step4BeforeOpeningCount = $derived(beforeOpeningIndices.size);
    /** Every candidate row is dated before its broker's opening (a new broker, an older file): the reason «Import» is off. */
    let step4AllBeforeOpening = $derived(step4BeforeOpeningCount > 0 && step4TotalCount === 0);
    let step4BeforeHistoryCount = $derived(beforeHistoryIndices.size);
    /** Every candidate row is before the start of its broker's history (already represented) and none is before the opening. */
    let step4AllBeforeHistory = $derived(step4BeforeHistoryCount > 0 && step4TotalCount === 0 && step4BeforeOpeningCount === 0);
    // Reasons a visible step-4 row is pre-deselected (for the explanatory banner)
    let step4DeselectPendingDup = $derived(step4LegRows.filter((t) => !t.selected && !beforeOpeningIndices.has(t.index) && !beforeHistoryIndices.has(t.index) && t.duplicateStatus === 'pending_duplicate').length);
    let step4DeselectDbDup = $derived(step4LegRows.filter((t) => !t.selected && !beforeOpeningIndices.has(t.index) && !beforeHistoryIndices.has(t.index) && t.duplicateStatus === 'likely').length);
    let step4HasDeselectReasons = $derived(step4BeforeOpeningCount > 0 || step4DeselectPendingDup > 0 || step4DeselectDbDup > 0);

    /** Brokers whose opening date is later than one or more of their (before-opening) transactions. */
    let brokerOpeningIssues = $derived.by<BrokerOpeningIssue[]>(() => {
        const byBroker = new Map<number, {openedAt: string; minTxDate: string; count: number}>();
        for (const t of mergedTransactions) {
            if (!beforeOpeningIndices.has(t.index)) continue;
            const info = getBeforeOpeningInfo(t);
            if (!info) continue;
            const d = t.tx.date ? String(t.tx.date).slice(0, 10) : '';
            const cur = byBroker.get(info.brokerId);
            if (!cur) {
                byBroker.set(info.brokerId, {openedAt: String(info.openedAt).slice(0, 10), minTxDate: d, count: 1});
            } else {
                cur.count += 1;
                if (d && (cur.minTxDate === '' || d < cur.minTxDate)) cur.minTxDate = d;
            }
        }
        return [...byBroker.entries()].map(([brokerId, v]) => ({
            brokerId,
            broker: getBrokerInfo(brokerId) ?? brokers.find((b) => b.id === brokerId) ?? {id: brokerId, name: `#${brokerId}`},
            openedAt: v.openedAt,
            minTxDate: v.minTxDate,
            count: v.count,
        }));
    });

    function buildFinalTxList(): Array<{tx: TransactionCreateItem; todos: ImportTodo[]}> {
        // Whole pairs only, each under a fresh link_uuid: a plugin's ids repeat in every upload of one statement.
        const freshLinks = new Map<string, string>();
        // 66 P1b: the linked charges' names too, renewed for this hand-over, a name whose other end is not chosen dropped.
        // The review draws its links on these same rows (66 TL-18).
        return completeChargeNames(handOverRows, generateUUID).map((t) => {
            const tx = {...t.tx} as any;
            const link = freshLinkFor(t, freshLinks, generateUUID);
            if (link) tx.link_uuid = link;
            const assetId = typeof tx.asset_id === 'number' ? tx.asset_id : null;
            if (assetId !== null && isFakeAssetId(assetId)) {
                const res = assetResolutions.find((r) => r.fakeAssetId === assetId);
                if (res?.resolvedAssetId) tx.asset_id = res.resolvedAssetId;
            }
            return {tx: tx as TransactionCreateItem, todos: t.todos};
        });
    }

    function confidenceBadgeClass(conf: string): string {
        if (conf === 'exact') return 'bg-lf-success-soft text-lf-success-on-soft';
        if (conf === 'high') return 'bg-lf-info-soft text-lf-info-on-soft';
        if (conf === 'medium') return 'bg-lf-warning-soft text-lf-warning-on-soft';
        return 'bg-lf-panel text-lf-secondary';
    }

    async function openBrokerOpeningEdit(mt: MergedTx) {
        const brokerId = getBrokerIdForTx(mt);
        if (brokerId === null) return;
        await openBrokerOpeningEditById(brokerId);
    }

    /**
     * Re-select rows that are now importable: not before-opening, asset resolved,
     * not already selected, and their duplicate verdict allows it (W7).
     *
     * Pure pass over current state — no broker refetch. Called both by
     * `recheckOpenings` (broker-opening path) and by the asset-resolution
     * points below: a row that was gated on before-opening AND had an
     * unresolved asset stays deselected if the user fixes the broker first and
     * assigns the asset afterwards, because `recheckOpenings` already ran while
     * the row was still unresolved. Resolution must re-run the same pass.
     */
    function reselectImportableRows() {
        setMergedTransactions(mergedTransactions.map((t) => (shouldAutoSelectOnRecheck(t, parseResults, brokers, assetResolutions) ? {...t, selected: true} : t)));
    }

    let step4Columns = $derived.by<ColumnDef<MergedTx>[]>(() =>
        buildReviewColumns(t, {
            fxRates,
            get assetResolutions() {
                return assetResolutions;
            },
            get beforeHistoryIndices() {
                return beforeHistoryIndices;
            },
            get representedNoAccountIndices() {
                return representedNoAccountIndices;
            },
            get beforeOpeningIndices() {
                return beforeOpeningIndices;
            },
            get brokers() {
                return brokers;
            },
            get mergedByIndex() {
                return mergedByIndex;
            },
            get mergedTransactions() {
                return mergedTransactions;
            },
            get pairs() {
                return pairs;
            },
            get parseResults() {
                return parseResults;
            },
            get reviewChargeCounts() {
                return reviewChargeCounts;
            },
            get reviewChargeParents() {
                return reviewChargeParents;
            },
            get step4HasCharges() {
                return step4HasCharges;
            },
            setRowSelected: (index, selected) => {
                setMergedTransactions(selectWithNeutralLegs(setPairSelected(mergedTransactions, index, selected, pairs), index, selected, neutralPartners));
            },
            getAssetDisplayName,
            getBrokerIdForTx,
            openBadgeCompare,
            openBrokerOpeningEdit,
            pairPartner,
            neutralPartner,
        }),
    );

    function step4SelectAll() {
        // Do not re-select in-batch duplicates that were resolved away (non-keeper group members):
        // selecting them would surface hidden duplicates. Keepers and non-group rows are selected.
        setMergedTransactions(mergedTransactions.map((t) => ({...t, selected: !beforeOpeningIndices.has(t.index) && !beforeHistoryIndices.has(t.index) && !(t.dupGroupKey != null && t.isDupKeeper === false)})));
    }
    function step4DeselectAll() {
        setMergedTransactions(mergedTransactions.map((t) => ({...t, selected: false})));
    }
    /**
     * Select every selectable row on the current DataTable page (respecting active filters,
     * sort, and pagination) without touching selections on other pages. Skips before-opening
     * rows and resolved-away in-batch duplicate members, mirroring step4SelectAll's selectability.
     */
    function step4SelectVisible() {
        const ids = new Set(step4TableRef?.getPageRowIds() ?? []);
        if (ids.size === 0) return;
        // A pair's row stands for both legs: its hidden leg is selected with it.
        for (const id of [...ids]) {
            const partner = pairs.partnerOf.get(Number(id)) ?? neutralPartners.get(Number(id));
            if (partner !== undefined) ids.add(String(partner));
        }
        const next = mergedTransactions.map((t) => {
            if (!ids.has(String(t.index))) return t;
            if (beforeOpeningIndices.has(t.index) || beforeHistoryIndices.has(t.index)) return t;
            if (t.dupGroupKey != null && t.isDupKeeper === false) return t;
            return {...t, selected: true};
        });
        setMergedTransactions(next);
    }

    /** A full reset of the wizard: the two folds go back to how the step opens. */
    function reset() {
        showBeforeHistory = false;
        step4ShowResolveSection = true;
    }

    return {
        get beforeOpeningIndices() {
            return beforeOpeningIndices;
        },
        get brokerOpeningIssues() {
            return brokerOpeningIssues;
        },
        get step4AllBeforeHistory() {
            return step4AllBeforeHistory;
        },
        get step4AllBeforeOpening() {
            return step4AllBeforeOpening;
        },
        get step4BeforeHistoryCount() {
            return step4BeforeHistoryCount;
        },
        get step4BeforeOpeningCount() {
            return step4BeforeOpeningCount;
        },
        get step4CanImport() {
            return step4CanImport;
        },
        get step4Columns() {
            return step4Columns;
        },
        get step4DeselectDbDup() {
            return step4DeselectDbDup;
        },
        get step4DeselectPendingDup() {
            return step4DeselectPendingDup;
        },
        get step4HasDeselectReasons() {
            return step4HasDeselectReasons;
        },
        get step4HasUnresolvedSelected() {
            return step4HasUnresolvedSelected;
        },
        get step4MissingAssetCount() {
            return step4MissingAssetCount;
        },
        get step4RepresentedNoAccountCount() {
            return step4RepresentedNoAccountCount;
        },
        get step4Rows() {
            return step4Rows;
        },
        get step4SelectedCount() {
            return step4SelectedCount;
        },
        get step4SelectedDuplicateCount() {
            return step4SelectedDuplicateCount;
        },
        get step4TotalCount() {
            return step4TotalCount;
        },
        get step4UnresolvedCount() {
            return step4UnresolvedCount;
        },
        get showBeforeHistory() {
            return showBeforeHistory;
        },
        set showBeforeHistory(value: boolean) {
            showBeforeHistory = value;
        },
        get step4ShowResolveSection() {
            return step4ShowResolveSection;
        },
        set step4ShowResolveSection(value: boolean) {
            step4ShowResolveSection = value;
        },
        get step4TableRef() {
            return step4TableRef;
        },
        set step4TableRef(value: DataTable<MergedTx> | undefined) {
            step4TableRef = value;
        },
        getBrokerIdForTx,
        isBeforeHistory,
        reselectImportableRows,
        buildFinalTxList,
        confidenceBadgeClass,
        step4SelectAll,
        step4DeselectAll,
        step4SelectVisible,
        reset,
    };
}
