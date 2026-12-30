/**
 * The laboratory leaves out of its questions the assets that cannot be measured in the period: they have too few prices, or
 * no rate into the currency. What it asks then is about another set, on a calendar of its own: the figures of the whole
 * set are close, and not the same. So the recorder, which visits one period and multiplies its questions, asks them for
 * both sets.
 */

/** @typedef {{method: string, url: string, body: unknown}} Request */

/**
 * The same question without the assets in `unfit`; null when it leaves none out, or leaves none.
 * @param {Request} request
 * @param {ReadonlySet<number>} unfit
 * @returns {Request | null}
 */
export function fitQuestion({method, url, body}, unfit) {
    const {scope} = /** @type {{scope?: {kind?: string, asset_ids: number[]}}} */ (body ?? {});
    if (scope?.kind !== 'asset_set') return null;
    const asset_ids = scope.asset_ids.filter((id) => !unfit.has(id));
    if (asset_ids.length === 0 || asset_ids.length === scope.asset_ids.length) return null;
    return {method, url, body: {.../** @type {object} */ (body), scope: {...scope, asset_ids}}};
}
