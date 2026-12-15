/**
 * The "Align with the bank" step of the report sets: the gap-fix view of the last import preparation, the corrections the
 * user keeps, and the call that builds them. The wizard keeps the rows, the brokers and the hand-over; this module keeps the
 * view and its selection.
 */
import {zodiosApi} from '$lib/api';
import {representativeMap, type AssetGroup} from '$lib/features/assets/assetGrouping';
import {buildGapFixRequests, buildGapFixView, gapFixSelectedCount, resolveTruthAssetId, selectedGapFixCreates, type GapFixOutcome, type GapFixView, type TruthSource} from '$lib/features/transactions/import/gapFixModel';
import type {AssetResolution} from '$lib/features/transactions/import/importTypes';
import {resolveGapFixFailureMessage} from '$lib/features/transactions/import/parseFailure';
import type {TransactionCreateItem} from '$lib/types';
import type {ImportTodo} from '$lib/features/transactions/txPayloadHelpers';
import {getBrokerInfo} from '$lib/stores/reference/brokerStore';
import {translateOr} from '$lib/utils/core/translateOr';

export interface GapFixFlowDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    brokers: () => ReadonlyArray<{id: number; name?: string | null}>;
    /** The per-file remap of the last merge: the truth positions go through it. */
    mergeFakeRemapByFile: () => Map<string, Map<number, number>>;
    assetGroups: () => AssetGroup[];
    assetResolutions: () => AssetResolution[];
    pendingCreateTransactions: () => TransactionCreateItem[];
    pendingDeleteTxIds: () => number[];
    buildFinalTxList: () => Array<{tx: TransactionCreateItem; todos: ImportTodo[]}>;
    handOffToEditor: (creates: Array<{tx: TransactionCreateItem; todos: ImportTodo[]}>) => void;
    importPreparing: () => boolean;
}

export function createGapFixFlow({t, brokers, mergeFakeRemapByFile, assetGroups, assetResolutions, pendingCreateTransactions, pendingDeleteTxIds, buildFinalTxList, handOffToEditor, importPreparing}: GapFixFlowDeps) {
    /** "Align with the bank" (report sets): the view of the last gap-fix, and the corrections the user keeps. */
    let gapFixView = $state<GapFixView | null>(null);
    let gapFixSelected = $state<ReadonlySet<string>>(new Set());
    let gapFixSelectedTotal = $derived(gapFixView ? gapFixSelectedCount(gapFixView, gapFixSelected) : 0);

    function clearGapFix() {
        gapFixView = null;
        gapFixSelected = new Set();
    }

    function localizeGapFixTodo(reasonCode: string, message: string): string {
        return translateOr(t, `importWizard.reportSet.gapFix.todo.${reasonCode}`, message);
    }

    function gapFixBrokerName(brokerId: number): string {
        return brokers().find((b) => b.id === brokerId)?.name ?? getBrokerInfo(brokerId)?.name ?? `#${brokerId}`;
    }

    /**
     * One `POST /gap-fix` per broker and plugin with truth points, one after the other. The truth
     * positions go through the asset each plugin fake became in this wizard; the selection is the
     * final list, and the editor's unsaved rows and deletions count as they will. A failed request
     * becomes its group's error: the user can still go on without its corrections.
     */
    async function computeGapFixView(sources: TruthSource[], finalList: Array<{tx: TransactionCreateItem; todos: ImportTodo[]}>): Promise<GapFixView> {
        const context = {fakeRemapByFile: mergeFakeRemapByFile(), survivorOf: representativeMap(assetGroups()), resolutions: assetResolutions()};
        const requests = buildGapFixRequests(
            sources,
            finalList.map((item) => item.tx),
            pendingCreateTransactions(),
            pendingDeleteTxIds(),
            (fileId, assetId) => resolveTruthAssetId(fileId, assetId, context),
        );
        const outcomes: GapFixOutcome[] = [];
        for (const request of requests) {
            try {
                const response = await zodiosApi.gap_fix_api_v1_brokers_import_gap_fix_post(request as unknown as Parameters<typeof zodiosApi.gap_fix_api_v1_brokers_import_gap_fix_post>[0]);
                outcomes.push({brokerId: request.broker_id, pluginCode: request.plugin_code, response});
            } catch (error) {
                outcomes.push({brokerId: request.broker_id, pluginCode: request.plugin_code, error: resolveGapFixFailureMessage(error, t, t('importWizard.reportSet.gapFix.error'))});
            }
        }
        return buildGapFixView(outcomes, localizeGapFixTodo);
    }

    function toggleGapFixProposal(key: string) {
        const next = new Set(gapFixSelected);
        if (next.has(key)) next.delete(key);
        else next.add(key);
        gapFixSelected = next;
    }

    /** The gap-fix step's select all / select visible / deselect all, in one update. */
    function setGapFixProposals(keys: string[], selected: boolean) {
        const next = new Set(gapFixSelected);
        for (const key of keys) {
            if (selected) next.add(key);
            else next.delete(key);
        }
        gapFixSelected = next;
    }

    /** The review's rows and the corrections the user kept, with their todos (design §4.7). */
    function handleGapFixContinue() {
        if (!gapFixView || importPreparing()) return;
        const corrections = selectedGapFixCreates(gapFixView, gapFixSelected).map(({tx, todos}) => ({tx: tx as unknown as TransactionCreateItem, todos}));
        handOffToEditor([...buildFinalTxList(), ...corrections]);
    }

    return {
        get gapFixView() {
            return gapFixView;
        },
        set gapFixView(value: GapFixView | null) {
            gapFixView = value;
        },
        get gapFixSelected() {
            return gapFixSelected;
        },
        set gapFixSelected(value: ReadonlySet<string>) {
            gapFixSelected = value;
        },
        get gapFixSelectedTotal() {
            return gapFixSelectedTotal;
        },
        clearGapFix,
        gapFixBrokerName,
        computeGapFixView,
        toggleGapFixProposal,
        setGapFixProposals,
        handleGapFixContinue,
    };
}
