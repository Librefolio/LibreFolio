/**
 * profileVisit.svelte.ts — the asset page forgets its asset's profile reads when it enters that asset (87 B6).
 *
 * The profile memory (`profileStore.ts`) lives as long as the browser tab and never expires: it is how the «Profilo»
 * tab, its changes panel and the history window share one read. A profile written while the user was elsewhere — the
 * weekly read, the read the server starts after a save of the enrichers, a merge, another browser tab — would stay
 * hidden behind a read remembered earlier. So the page forgets its asset's reads when it opens on it and when it moves
 * to another asset; switching tabs inside the page keeps them.
 *
 * Call it once, in the page's initialisation: `$effect.pre` runs before the effects of the children, so the tab reads
 * after the memory is forgotten.
 */
import {untrack} from 'svelte';
import {invalidateAssetProfile} from './profileStore';

export function forgetProfileOnVisit(assetId: () => number): void {
    $effect.pre(() => {
        const id = assetId();
        untrack(() => invalidateAssetProfile(id));
    });
}
