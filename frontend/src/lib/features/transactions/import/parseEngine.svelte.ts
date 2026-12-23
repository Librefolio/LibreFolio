/**
 * Step 3 of the import wizard: one row per file, or per report set, parsed in parallel, with the outcome of the whole
 * analysis. What a new or repeated parse does to the review is the wizard's.
 */
import {zodiosApi} from '$lib/api';
import {noticeCounts} from '$lib/features/transactions/import/importNotices';
import {setRequest, type ParseUnit, type ReportSetGroup} from '$lib/features/transactions/import/importReportSets';
import type {MergedTx, AssetResolution} from '$lib/features/transactions/import/importTypes';
import {resolveParseFailureMessage} from '$lib/features/transactions/import/parseFailure';
import {mapWithConcurrency} from '$lib/features/transactions/import/requestConcurrency';
import {importPluginCatalogue} from '$lib/stores/reference/pluginCatalogues';
import type {BrimFile, BrimParseResponse, BrimPlugin, BrimSetCombineResponse} from '$lib/types';
import {brimPluginName} from '$lib/utils/brim/pluginText';
import type {FileSelection, ParsedFileResult} from './wizardTypes';
import type {BrokerInfo} from '$lib/stores/reference/brokerStore';

export interface ParseEngineDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    brokers: () => BrokerInfo[];
    brokerName: (brokerId: number) => string;
    brokerFilesMap: () => Map<number, BrimFile[]>;
    selectedFiles: () => FileSelection[];
    parseUnits: () => ParseUnit[];
    setRowLabel: (set: ReportSetGroup, fileCount: number) => string;
    mergedTransactions: () => MergedTx[];
    assetResolutions: () => AssetResolution[];
    /** A parse that is not the cached one starts the review again. */
    clearReview: () => void;
    syncDuplicateFilePriority: () => void;
    mergeAllTransactions: () => void;
}

export function createParseEngine({t, brokers, brokerName, brokerFilesMap, selectedFiles, parseUnits, setRowLabel, mergedTransactions, assetResolutions, clearReview, syncDuplicateFilePriority, mergeAllTransactions}: ParseEngineDeps) {
    let parseResults = $state<ParsedFileResult[]>([]);
    let abortParsing = $state(false);
    let lastParseHash = $state<string | null>(null);
    let showParseDetail = $state(false);
    let parseDetailResult = $state<ParsedFileResult | null>(null);
    let showAggregateDetail = $state(false);

    // Parse progress deriveds
    let parseCompletedCount = $derived(parseResults.filter((r) => r.status === 'done' || r.status === 'error').length);
    let parseTotalCount = $derived(parseResults.length);
    let parseDone = $derived(parseTotalCount > 0 && parseResults.every((r) => r.status === 'done' || r.status === 'error'));
    let parseHasSuccess = $derived(parseResults.some((r) => r.status === 'done'));
    let parseHasErrors = $derived(parseResults.some((r) => r.status === 'error'));
    let parseFailures = $derived(parseResults.filter((r) => r.status === 'error'));
    let parseParsing = $derived(parseResults.some((r) => r.status === 'parsing'));
    let step3CanContinue = $derived(parseDone && parseHasSuccess);
    let usingCachedResults = $state(false);

    // The outcome of the parse, in one machine-readable word. The visible status is a
    // localized sentence, so without this the only thing an observer can see is that
    // Continue stays disabled — which is equally true while a parse is still running and
    // after one has failed. Those two need telling apart: the first is worth waiting for,
    // the second never resolves.
    let parseState = $derived(parseTotalCount === 0 ? 'idle' : !parseDone ? 'parsing' : parseHasSuccess ? (parseHasErrors ? 'partial' : 'ok') : 'error');

    // Aggregate stats from done results
    let parseAggregateStats = $derived(() => {
        const doneResults = parseResults.filter((r) => r.status === 'done' && r.response);
        const doneFileCount = doneResults.length;
        // B-51: a plugin's note (`info`) is not a warning — the tile counts the two apart.
        const {warnings: totalWarnings, notes: totalNotes} = noticeCounts(doneResults.flatMap((r) => r.response!.warnings ?? []));
        const totalIssues = doneResults.reduce((sum, r) => sum + ((r.response!.validation_issues as unknown[] | undefined)?.length ?? 0), 0);
        const fieldTodos = doneResults.flatMap((r) => (r.response!.field_todos as {severity: string}[] | undefined) ?? []);
        const totalTodos = fieldTodos.length;
        const todoBlockers = fieldTodos.filter((todo) => todo.severity === 'blocker').length;
        const duplicates = doneResults.reduce((sum, r) => {
            const dup = r.response!.duplicates;
            if (!dup || Array.isArray(dup)) return sum;
            return sum + (dup.tx_likely_duplicates?.length ?? 0);
        }, 0);
        // W1+W3: once the merge has run, transaction/asset counts come from the
        // *consolidated* state — identity-grouped assets (a security parsed from
        // two files is ONE entry) and the current selection (duplicate resolution
        // and before-opening gates subtract their rows). The summary describes
        // what will be imported, not what was read. While parsing is still
        // running (the merge happens only at the end) fall back to the raw
        // per-file numbers so the tiles fill in progressively.
        if (mergedTransactions().length > 0) {
            const totalTx = mergedTransactions().filter((row) => row.selected).length;
            const uniqueAssets = assetResolutions().length;
            const unresolvedCount = assetResolutions().filter((r) => r.resolvedAssetId == null).length;
            return {totalTx, doneFileCount, uniqueAssets, unresolvedCount, totalWarnings, totalNotes, totalIssues, totalTodos, todoBlockers, likelyDuplicates: duplicates};
        }
        const totalTx = doneResults.reduce((sum, r) => sum + (r.response!.transactions?.length ?? 0), 0);
        const allMappings = doneResults.flatMap((r) => r.response!.asset_mappings ?? []);
        const uniqueAssetIds = new Set(allMappings.map((m) => m.fake_asset_id));
        const unresolvedCount = allMappings.filter((m) => m.selected_asset_id == null).length;
        return {totalTx, doneFileCount, uniqueAssets: uniqueAssetIds.size, unresolvedCount, totalWarnings, totalNotes, totalIssues, totalTodos, todoBlockers, likelyDuplicates: duplicates};
    });

    function computeParseHash(): string {
        const sorted = [...selectedFiles()].sort((a, b) => a.fileId.localeCompare(b.fileId)).map((f) => `${f.fileId}:${f.pluginCode}`);
        return sorted.join('|');
    }

    /** The import plugins the session holds, none before they are read. */
    function heldImportPlugins(): BrimPlugin[] {
        return (importPluginCatalogue.peek() as BrimPlugin[] | undefined) ?? [];
    }

    function getPluginName(pluginCode: string): string {
        const plugin = heldImportPlugins().find((p) => p.code === pluginCode);
        return brimPluginName({code: pluginCode, name: plugin?.name}, t);
    }

    function initParseResults() {
        const newHash = computeParseHash();

        // Cache hit: same files+plugins as last parse, all terminal → skip
        if (lastParseHash === newHash && parseResults.length > 0 && parseDone) {
            usingCachedResults = true;
            return;
        }

        usingCachedResults = false;
        clearReview();

        // Build fresh ParsedFileResult[]: one per single file, one per report set (its files are analysed together)
        const results: ParsedFileResult[] = [];
        for (const unit of parseUnits()) {
            const brokerId = unit.kind === 'file' ? unit.file.brokerId : unit.set.brokerId;
            const pluginCode = unit.kind === 'file' ? unit.file.pluginCode : unit.set.pluginCode;
            const broker = brokers().find((b) => b.id === brokerId);
            const base = {
                brokerId,
                brokerName: brokerName(brokerId),
                brokerIconUrl: broker?.icon_url ?? null,
                brokerPortalIconUrl: broker?.portal_icon_url ?? null,
                pluginUsed: pluginCode,
                pluginName: getPluginName(pluginCode),
                status: 'pending' as const,
                response: null,
            };
            if (unit.kind === 'file') {
                results.push({...base, fileId: unit.file.fileId, fileName: unit.file.fileName});
                continue;
            }
            results.push({
                ...base,
                // Keyed by the set until the combine answers, then by its combined file.
                fileId: unit.set.key,
                fileName: setRowLabel(unit.set, unit.members.length),
                set: {
                    key: unit.set.key,
                    batchId: unit.set.batchId,
                    excludeFileIds: setRequest(unit.set, brokerFilesMap().get(unit.set.brokerId) ?? []).exclude_file_ids,
                    uploadedAt: unit.set.uploadedAt,
                    memberIds: unit.members.map((member) => member.fileId),
                    memberNames: unit.members.map((member) => member.fileName),
                    combinedFileId: null,
                    summary: null,
                    reused: false,
                },
            });
        }
        parseResults = results;
        syncDuplicateFilePriority();
        lastParseHash = newHash;
    }

    /**
     * Parse one row of the analysis in place. A report set is combined first (or its identical
     * combined file reused), and the combined file is what gets parsed: the set stays one row (§4.4).
     */
    async function parseResultInPlace(result: ParsedFileResult) {
        try {
            if (result.set) {
                const combined = (await zodiosApi.combine_report_set_api_v1_brokers_import_sets_combine_post({broker_id: result.brokerId, plugin_code: result.pluginUsed, batch_id: result.set.batchId, exclude_file_ids: result.set.excludeFileIds})) as BrimSetCombineResponse;
                result.fileId = combined.combined.file_id;
                result.set = {...result.set, combinedFileId: combined.combined.file_id, summary: (combined.summary ?? null) as Record<string, unknown> | null, reused: combined.reused ?? false};
            }
            const res = await zodiosApi.parse_file_api_v1_brokers_import_files__file_id__parse_post({plugin_code: result.pluginUsed, broker_id: result.brokerId}, {params: {file_id: result.fileId}});
            result.response = res as BrimParseResponse;
            result.status = 'done';
        } catch (e) {
            result.status = 'error';
            result.errorMessage = resolveParseFailureMessage(e, t);
        }
    }

    // Parses run in parallel too. The server off-loads each parse to its own process, so the
    // concurrency is real and not just queued behind one event loop (brim_parse_pool.py).
    // `parseResults` is mutated in place by reference, so order is untouched; the abort flag
    // stops new parses without pretending to unsend the ones already in flight.
    async function doParseAll() {
        abortParsing = false;
        const pending = parseResults.filter((f) => f.status === 'pending');

        await mapWithConcurrency(
            pending,
            async (file) => {
                file.status = 'parsing';
                parseResults = [...parseResults];

                await parseResultInPlace(file);
                parseResults = [...parseResults];
            },
            {shouldStop: () => abortParsing},
        );

        if (!abortParsing && parseHasSuccess) mergeAllTransactions();
    }

    function handleReparse() {
        usingCachedResults = false;
        parseResults = parseResults.map((r) => ({...r, status: 'pending' as const, response: null, errorMessage: undefined}));
        lastParseHash = computeParseHash();
        doParseAll();
    }

    function openParseDetail(result: ParsedFileResult) {
        parseDetailResult = result;
        showParseDetail = true;
    }

    function closeParseDetail() {
        showParseDetail = false;
        parseDetailResult = null;
    }

    async function reparseSingleFile(result: ParsedFileResult) {
        result.status = 'pending';
        result.response = null;
        result.errorMessage = undefined;
        parseResults = [...parseResults];

        // Parse just this one file
        result.status = 'parsing';
        parseResults = [...parseResults];
        await parseResultInPlace(result);
        parseResults = [...parseResults];
        mergeAllTransactions();
    }

    /** Stops new parses; the ones in flight finish. */
    function abort() {
        abortParsing = true;
    }

    function reset() {
        parseResults = [];
        abortParsing = false;
        lastParseHash = null;
        usingCachedResults = false;
        showParseDetail = false;
        parseDetailResult = null;
        showAggregateDetail = false;
    }

    return {
        get parseResults() {
            return parseResults;
        },
        get usingCachedResults() {
            return usingCachedResults;
        },
        get showParseDetail() {
            return showParseDetail;
        },
        get parseDetailResult() {
            return parseDetailResult;
        },
        get parseCompletedCount() {
            return parseCompletedCount;
        },
        get parseTotalCount() {
            return parseTotalCount;
        },
        get parseDone() {
            return parseDone;
        },
        get parseHasSuccess() {
            return parseHasSuccess;
        },
        get parseHasErrors() {
            return parseHasErrors;
        },
        get parseFailures() {
            return parseFailures;
        },
        get parseParsing() {
            return parseParsing;
        },
        get step3CanContinue() {
            return step3CanContinue;
        },
        get parseState() {
            return parseState;
        },
        get parseAggregateStats() {
            return parseAggregateStats;
        },
        get showAggregateDetail() {
            return showAggregateDetail;
        },
        set showAggregateDetail(value: boolean) {
            showAggregateDetail = value;
        },
        initParseResults,
        doParseAll,
        handleReparse,
        openParseDetail,
        closeParseDetail,
        reparseSingleFile,
        heldImportPlugins,
        abort,
        reset,
    };
}
