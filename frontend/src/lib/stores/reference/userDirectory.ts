/**
 * userDirectory.ts — who the users are (`GET /users/search` with an empty text), read once per session to name the
 * uploaders of the files (rule E1). Asked again after «Aggiorna», after an account is deleted, after the user's own
 * profile or avatar changes, and once for an id it does not know (somebody who registered since).
 */
import {zodiosApi} from '$lib/api';
import {registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';

import {createReferenceCatalogue} from './referenceCatalogue';

const directory = createReferenceCatalogue('userDirectory', () => zodiosApi.search_users_endpoint_api_v1_users_search_get({queries: {q: ''}}));

/** The ids already asked about again this session: a deleted account's file must not ask at every visit. */
const retried = new Set<number>();

/** The extra read under way for an id the directory did not know, shared by every caller that misses one. */
let rereading: ReturnType<typeof directory.load> | null = null;

/** The directory; when some of `requiredIds` (0, the system, apart) is missing from it, asked once more. */
export async function loadUserDirectory(requiredIds: readonly number[] = []): ReturnType<typeof directory.load> {
    const response = await directory.load();
    const known = new Set((response.items ?? []).map((user) => user.id));
    const missing = requiredIds.filter((id) => id !== 0 && !known.has(id));
    const untried = missing.filter((id) => !retried.has(id));
    if (untried.length === 0) return missing.length > 0 && rereading ? rereading : response;
    for (const id of untried) retried.add(id);
    const extra = directory.refresh();
    rereading = extra;
    const done = () => {
        if (rereading === extra) rereading = null;
    };
    void extra.then(done, done);
    return extra;
}

export function invalidateUserDirectory(): void {
    directory.invalidate();
}

registerClientSessionReset('userDirectory', () => {
    retried.clear();
    rereading = null;
});
registerPortfolioMutationListener('userDirectory', (signal) => {
    if (signal.kind === 'mutation' && signal.method === 'DELETE' && /^\/api\/v1\/users\/\d+$/.test(signal.path)) directory.invalidate();
});
