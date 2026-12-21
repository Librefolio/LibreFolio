/**
 * Step «assets» of the import wizard: how many distinct securities the files really name. It folds the per-file extracted
 * assets into one resolution per security and keeps what the user decided on the layout — the partition, the proposals
 * accepted as they stood, the code that leads each kind — so a re-merge replays it instead of asking again. The wizard
 * keeps the merged rows and runs the merge; `remerge` asks it to, after a decision here.
 */
import {clusterSignature, electPrimary, groupExtractedAssets, groupSignature, memberKey, orderedIdentifiers, representativeMap, representativeOf, type AssetGroup, type ExtractedAsset, type GroupOverride, type IdentifierKind, type PrimaryMap} from '$lib/features/assets/assetGrouping';
import {mergeCandidates, uniqueCandidateId} from '$lib/features/transactions/import/importMerge';
import {type MergedTx, type AssetResolution} from '$lib/features/transactions/import/importTypes';
import type {ParsedFileResult} from './wizardTypes';

export interface AssetGroupingStateDeps {
    parseResults: () => ParsedFileResult[];
    mergedTransactions: () => MergedTx[];
    assetResolutions: () => AssetResolution[];
    /** The one name a resolution answers to, everywhere it is shown. */
    resolutionLabel: (res: AssetResolution) => string;
    /** Rebuild the merged list: a decision taken here rewrites bindings, candidates and duplicate groups. */
    remerge: () => void;
}

export function createAssetGroupingState(deps: AssetGroupingStateDeps) {
    const {resolutionLabel, remerge} = deps;
    const parseResults = $derived(deps.parseResults());
    const mergedTransactions = $derived(deps.mergedTransactions());
    const assetResolutions = $derived(deps.assetResolutions());

    /*
     * Unification state.
     *
     * `assetGroupOverride` holds the user's partition once they have touched the layout. It is a
     * whole partition rather than a delta because the automatic grouping is recomputed from
     * scratch on every re-merge, and a delta against a partition that no longer exists cannot be
     * replayed. Members are addressed by content key, since fake ids are reallocated each time.
     */
    let assetGroups = $state<AssetGroup[]>([]);
    let assetGroupOverride = $state<GroupOverride>(null);
    /** Signatures of proposals the user accepted as they stood, without reshaping anything. */
    let assetGroupConfirmed = $state<Set<string>>(new Set());
    /**
     * Which code leads its kind, per group. Keyed by cluster signature so the choice outlives the
     * fake ids; the elected value is moved to the front of the group's list, which is how it
     * reaches the creation form and the search hints without any of them learning a new concept.
     */
    let assetGroupPrimary = $state<PrimaryMap>({});
    /**
     * Fold the per-file extracted assets into one resolution per security, rewriting the
     * transactions of the folded members onto the survivor.
     *
     * Rewriting `tx.asset_id` rather than keeping a parallel lookup is what makes the rest of the
     * wizard correct for free: the duplicate detector finally sees two files' rows as the same
     * instrument, the correction step's picker lists the security once, and the final import
     * needs no translation table.
     */
    function applyAssetGrouping(txArr: MergedTx[], assetMap: Map<number, AssetResolution>, fileIdOfFake: Map<number, string>) {
        const extracted: ExtractedAsset[] = [...assetMap.values()].map((res) => {
            const fileId = fileIdOfFake.get(res.fakeAssetId) ?? '';
            return {
                fakeAssetId: res.fakeAssetId,
                fileId,
                fileName: parseResults.find((r) => r.fileId === fileId)?.fileName ?? fileId,
                name: res.extractedName,
                isin: res.extractedIsin,
                symbol: res.extractedSymbol,
            };
        });

        const groups = groupExtractedAssets(extracted, assetGroupOverride, assetGroupConfirmed);
        assetGroups = groups;
        const survivorOf = representativeMap(groups);

        for (const group of groups) {
            const lead = representativeOf(group.members);
            const leadRes = assetMap.get(lead.fakeAssetId);
            if (!leadRes) continue;
            const primary = assetGroupPrimary[groupSignature(group)];
            const identifiers = orderedIdentifiers(group.members, primary);

            leadRes.groupIsins = identifiers.isins;
            leadRes.groupSymbols = identifiers.symbols;
            leadRes.groupNames = identifiers.names;
            leadRes.groupMembers = group.members;
            leadRes.groupState = group.state;
            leadRes.groupLinks = group.links;
            leadRes.groupPrimaryIsin = primary?.isin !== undefined;
            leadRes.groupPrimarySymbol = primary?.symbol !== undefined;

            for (const member of group.members) {
                if (member.fakeAssetId === lead.fakeAssetId) continue;
                const folded = assetMap.get(member.fakeAssetId);
                if (!folded) continue;
                // A member may have been the only one the backend could match: keep its
                // candidates and its binding rather than losing them with the entry.
                leadRes.candidates = mergeCandidates(leadRes.candidates, folded.candidates);
                leadRes.notices = [...leadRes.notices, ...folded.notices];
                assetMap.delete(member.fakeAssetId);
            }
            if (group.members.length > 1) leadRes.resolvedAssetId = uniqueCandidateId(leadRes.candidates);
        }

        // Rewriting the bindings through the map rather than per group is what keeps the two
        // representations from drifting: a row can only point at a fake id the map knows.
        for (const mt of txArr) {
            const current = (mt.tx as {asset_id?: number | null}).asset_id;
            if (typeof current !== 'number') continue;
            const survivor = survivorOf.get(current);
            if (survivor !== undefined && survivor !== current) (mt.tx as {asset_id?: number | null}).asset_id = survivor;
        }
    }

    /** Transactions per member, so the unification step can weigh each group. */
    let assetGroupTxCounts = $derived.by(() => {
        const counts: Record<number, number> = {};
        for (const mt of mergedTransactions) {
            const id = (mt.tx as {asset_id?: number | null}).asset_id;
            if (typeof id === 'number') counts[id] = (counts[id] ?? 0) + 1;
        }
        return counts;
    });

    /** Groups already bound to a real asset, so the step can offer the inspect pencil. */
    let assetGroupResolvedIds = $derived.by(() => {
        const ids: Record<number, number> = {};
        for (const res of assetResolutions) if (res.resolvedAssetId !== null) ids[res.fakeAssetId] = res.resolvedAssetId;
        return ids;
    });

    /**
     * The archive's name for each bound group, so the unification step shows the same label the
     * user will see everywhere else instead of whichever spelling one file happened to use.
     */
    let assetGroupResolvedNames = $derived.by(() => {
        const names: Record<number, string> = {};
        for (const res of assetResolutions) if (res.resolvedAssetId !== null) names[res.fakeAssetId] = resolutionLabel(res);
        return names;
    });

    /**
     * Store the user's partition and rebuild everything downstream from it.
     *
     * Re-merging is the right answer rather than patching the existing list in place: the fold
     * rewrites transaction bindings, candidate unions and duplicate groups, and reproducing that
     * by hand for one moved chip is how the two representations drift apart.
     */
    function applyGroupPartition(partition: string[][]) {
        assetGroupOverride = partition;
        remerge();
    }

    /** Accept a proposal as it stands — no reshaping, so the automatic partition still applies. */
    function confirmGroupProposal(signature: string) {
        assetGroupConfirmed = new Set([...assetGroupConfirmed, signature]);
        remerge();
    }

    function confirmAllGroupProposals() {
        const signatures = assetGroups.filter((group) => group.state === 'proposed').map((group) => clusterSignature(group.members.map(memberKey)));
        if (signatures.length === 0) return;
        assetGroupConfirmed = new Set([...assetGroupConfirmed, ...signatures]);
        remerge();
    }

    /** Promote one code to lead its kind for a group. */
    function electGroupPrimary(signature: string, kind: IdentifierKind, value: string) {
        assetGroupPrimary = electPrimary(assetGroupPrimary, signature, kind, value);
        remerge();
    }

    /**
     * Throw away every decision taken on this step and go back to what the engine proposes.
     *
     * The escape hatch matters because the partition is stored whole: once the user has touched
     * anything the engine stops shaping the layout, so a few wrong drags leave a mess that no
     * single undo can clear.
     */
    function resetGrouping() {
        assetGroupOverride = null;
        assetGroupConfirmed = new Set();
        assetGroupPrimary = {};
        remerge();
    }

    /** True once anything on the unification step has been decided by hand. */
    let assetGroupingTouched = $derived(assetGroupOverride !== null || assetGroupConfirmed.size > 0 || Object.keys(assetGroupPrimary).length > 0);

    /** Groups the engine is not confident enough to settle on its own. */
    let assetGroupOpenProposals = $derived(assetGroups.filter((g) => g.state === 'proposed').length);

    /**
     * The instruments the analysis already recognised. A flagged row's asset is nearly
     * always one of them — the file named it on another line — so offering the whole
     * database first would mean asking the user to find what the import already found.
     */
    let analysisAssets = $derived(
        assetResolutions.map((r) => ({
            id: r.fakeAssetId,
            label: resolutionLabel(r),
            // A unified entry shows every code it absorbed: two files, two ISINs, one instrument
            // — and the user must be able to recognise it as the one they just unified.
            detail: [...r.groupSymbols, ...r.groupIsins].join(' · ') || [r.extractedSymbol, r.extractedIsin].filter(Boolean).join(' · '),
            // Already bound to an archived asset: the picker must not list it twice.
            archiveId: r.resolvedAssetId,
        })),
    );

    /** A fresh parse: the groups go, the user's decisions stay — member keys are content-based, so they are replayed. */
    function clearGroups() {
        assetGroups = [];
    }

    /** A full reset of the wizard: only this drops the user's unification. */
    function reset() {
        assetGroups = [];
        assetGroupOverride = null;
        assetGroupConfirmed = new Set();
        assetGroupPrimary = {};
    }

    return {
        get analysisAssets() {
            return analysisAssets;
        },
        get groups() {
            return assetGroups;
        },
        get primaries() {
            return assetGroupPrimary;
        },
        get txCounts() {
            return assetGroupTxCounts;
        },
        get resolvedIds() {
            return assetGroupResolvedIds;
        },
        get resolvedNames() {
            return assetGroupResolvedNames;
        },
        get touched() {
            return assetGroupingTouched;
        },
        get openProposals() {
            return assetGroupOpenProposals;
        },
        applyAssetGrouping,
        applyGroupPartition,
        confirmGroupProposal,
        confirmAllGroupProposals,
        electGroupPrimary,
        resetGrouping,
        clearGroups,
        reset,
    };
}
