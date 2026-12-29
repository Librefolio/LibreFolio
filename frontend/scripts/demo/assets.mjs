/**
 * The assets the demo shows: those with a price. One without any is an example for the tests, and its page would be empty. It is
 * taken out of the lists of assets before a page reads them, so nothing is asked about it: its currency leaves the menus with it.
 */

/** @type {Record<string, (answer: any, isShown: (id: number) => boolean) => any>} The answers that list every asset of the instance. */
const LISTS = {
    '/api/v1/assets/query': (answer, isShown) => (Array.isArray(answer) ? answer.filter(({id}) => isShown(id)) : answer),
    '/api/v1/portfolio/allocation-source': (answer, isShown) => (Array.isArray(answer?.assets) ? {...answer, assets: answer.assets.filter((/** @type {{source_asset_id: number}} */ one) => isShown(one.source_asset_id))} : answer),
};

/**
 * The assets to leave out; an error for one that «Demo» has or had, which is a fault of the test data.
 * @param {{id: number, display_name: string}[]} assets
 * @param {{priced: Iterable<number>, moved: Iterable<number | null>}} known `priced`: those with a price; `moved`: those of «Demo»'s transactions.
 * @returns {Set<number>}
 */
export function hiddenAssets(assets, {priced, moved}) {
    const [withPrice, own] = [new Set(priced), new Set(moved)];
    const without = assets.filter(({id}) => !withPrice.has(id));
    const faults = without.filter(({id}) => own.has(id)).map(({display_name}) => display_name);
    if (faults.length > 0) throw new Error(`«Demo» has or had ${faults.join(', ')}, and there are no prices: check backend/test_scripts/test_db/demo_year.py`);
    return new Set(without.map(({id}) => id));
}

/**
 * An answer of the backend without those assets; the same one when it lists none.
 * @param {string} path
 * @param {any} answer
 * @param {ReadonlySet<number>} hidden
 */
export const withoutAssets = (path, answer, hidden) => (hidden.size > 0 && Object.hasOwn(LISTS, path) ? LISTS[path](answer, (id) => !hidden.has(id)) : answer);
