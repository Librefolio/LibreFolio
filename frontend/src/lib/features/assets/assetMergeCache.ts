/**
 * assetMergeCache.ts — what the browser forgets after a merge (87 B6). The source asset is gone; the survivor changed
 * identity and received the source's profile voices (the server moves them, `move_voices`). Both leave the shared
 * asset cache, and both lose their remembered profile reads, so the survivor's «Profilo» tab reads again.
 */
import {invalidateAfterMutation} from '$lib/stores/reference/assetStore';
import {invalidateAssetProfile} from './profile/profileStore';

export function forgetMergedAssets(sourceId: number, survivorId: number): void {
    for (const id of [sourceId, survivorId]) {
        invalidateAfterMutation(id);
        invalidateAssetProfile(id);
    }
}
