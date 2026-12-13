/**
 * The name of the source a bond's duration was read from (RN-25), as the rates box says it.
 *
 * The duration is a voice of the asset's profile, so its source is an enricher (`borsa_italiana`), the user's own
 * value (`user`) or the copy of the old classification (`legacy`) — never a price provider: the asset-provider cache of
 * `providerHelpers` does not know them. An enricher is named as it declares itself (`GET /assets/enrichers`, the
 * session's catalogue); `user` and `legacy` take the Profile's own words; any other code stands as it is.
 */
import {enricherCatalogue} from '$lib/stores/reference/pluginCatalogues';

/** Moves when the enrichers' names are in, or turn old: a component that names a source reads it to redraw. */
export const enricherNamesVersion = enricherCatalogue.version;

/** Have the enrichers' names (the session's catalogue); a failed read leaves the codes standing in, and is asked again. */
export async function ensureEnricherNames(): Promise<void> {
    try {
        await enricherCatalogue.load();
    } catch {
        // The API client already logs the failure (H-60); the source then shows its code.
    }
}

/** The source's name: the Profile's words for `user` and `legacy`, an enricher's declared name, else the code. */
export function durationSourceName(code: string, translate: (key: string) => string): string {
    if (code === 'user') return translate('assets.profile.edit.sourceUser');
    if (code === 'legacy') return translate('assets.profile.edit.sourceLegacy');
    return enricherCatalogue.peek()?.enrichers.find((enricher) => enricher.code === code)?.name ?? code;
}
