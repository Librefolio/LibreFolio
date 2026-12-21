/**
 * How the duplicates step shows its groups: the two panels by overlap tier, a group's title, its colour and its label, and
 * the marquee of the cut-off cells. The groups and the choices on them live in duplicatesState.svelte.ts.
 *
 * Collisions with the database are deliberately not listed in the step. They carry no decision — the re-check recomputes
 * them after the corrections and they land straight in the review table as pre-deselected rows with a ⚠ status. Showing a
 * second, read-only copy of them would only add noise to a step whose whole job is arbitrating overlaps *between the files
 * being imported*.
 */
import {attachOverflowMarqueeToDescendants} from '$lib/actions/scrollOnOverflow';
import {type DuplicateGroup, type DuplicateTier, type MergedTx} from '$lib/features/transactions/import/importTypes';

/**
 * Duplicate groups split by overlap tier, partial first; a tier with no group has no panel.
 *
 * `probable` (partial overlap) is the only tier that really needs a human: the rows only partly match, so the automatic
 * keeper may be the wrong one. `sure` (total overlap) is mechanical — keep one copy — and is folded away behind its own
 * panel so it stops competing for attention.
 */
export function duplicateTierPanels(groups: readonly DuplicateGroup[]): Array<{tier: DuplicateTier; groups: DuplicateGroup[]}> {
    return (['probable', 'sure'] as const).map((tier) => ({tier: tier as DuplicateTier, groups: groups.filter((g) => g.tier === tier)})).filter((p) => p.groups.length > 0);
}

/** A group's title: the first member's description, else its asset's name. */
export function duplicateGroupTitle(group: DuplicateGroup, rows: readonly MergedTx[], assetName: (assetId: number | null) => string): string {
    const first = rows.find((mt) => mt.index === group.memberIndices[0]);
    if (!first) return group.key;
    const description = String(first.tx.description ?? '').trim();
    if (description) return description;
    return assetName(typeof first.tx.asset_id === 'number' ? first.tx.asset_id : null);
}

/**
 * Badge colour by overlap tier — semantics are *safety*, not severity:
 *  - `sure`     = total overlap → green: keeping one copy is the safe, obvious call.
 *  - `probable` = partial overlap → orange: the rows only partly match, so the
 *                 automatic choice may be wrong and deserves a look.
 */
export function duplicateTierBadgeClass(tier: DuplicateTier): string {
    return tier === 'sure' ? 'bg-lf-success-soft text-lf-success-on-soft ring-lf-success-line' : 'bg-lf-warning-soft text-lf-warning-on-soft ring-lf-warning-line';
}

/** The i18n key of the overlap-similarity label of a group header (total or partial). */
export function similarityLabelKey(tier: DuplicateTier): string {
    return tier === 'sure' ? 'importWizard.resolver.similarityTotal' : 'importWizard.resolver.similarityPartial';
}

/**
 * Svelte action: attach the auto-scrolling marquee to overflowing text cells (file name,
 * description) rendered as raw HTML inside a member DataTable — mirrors the asset-name
 * marquee used across the main tables. The container's MutationObserver re-attaches on
 * every DataTable re-render (sort, resolver recompute).
 */
export function marqueeDescendants(node: HTMLElement) {
    const dispose = attachOverflowMarqueeToDescendants(node);
    return {destroy: dispose};
}
