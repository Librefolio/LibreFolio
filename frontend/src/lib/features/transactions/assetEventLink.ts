/**
 * A linked event belongs to an asset: the one rule for every draft whose asset is written (the form, the Bulk's group).
 * Leaving an asset, for another one or for none, drops the link; the same asset and a first asset keep it.
 */
export function eventAfterAssetChange<T>(event: T, from: number | null | undefined, to: number | null | undefined): T | null {
    return from != null && from !== to ? null : event;
}
