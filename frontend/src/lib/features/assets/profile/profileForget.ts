/**
 * profileForget.ts — «Dimentica» and «Correggi» of changes of the asset profile with their notices (plan 68, E6a/E6b;
 * PF-M2), one way for the «Ultime variazioni» panel and the «Storia del dato» window. «Dimentica»: the rows go (a success
 * toast with the count), the server refuses them (`newer`, `not_found`: a warning, the host reads again), or the call
 * fails (an error). «Correggi» says the same of its one row, and keeps the window open when what was typed is refused.
 * Each outcome is also a structured event (`asset.profile.changes.*`), the half the tests read.
 */
import {notify} from '$lib/stores/app/notify.svelte';
import {correctProfileRow, forgetProfileRows} from './profileStore';

type Translate = (key: string, values?: Record<string, string | number>) => string;

/** Forget the rows `ids` of one asset, sending back `asOf` of the read that showed them; tell the user how it went. */
export async function forgetChanges(assetId: number, ids: number[], asOf: string, translate: Translate): Promise<void> {
    try {
        const outcome = await forgetProfileRows(assetId, ids, asOf);
        if (outcome.kind === 'forgotten') {
            notify({name: 'asset.profile.changes.forgotten', detail: {asset_id: assetId, deleted: outcome.deleted}, toast: {variant: 'success', message: translate('assets.profile.changes.forgotten', {count: outcome.deleted})}});
        } else {
            notify({name: 'asset.profile.changes.refused', detail: {asset_id: assetId, reason: outcome.kind, update_ids: outcome.updateIds}, toast: {variant: 'warning', message: translate(outcome.kind === 'newer' ? 'assets.profile.changes.newer' : 'assets.profile.changes.notFound')}});
        }
    } catch {
        notify({name: 'asset.profile.changes.forgetFailed', detail: {asset_id: assetId}, toast: {variant: 'error', message: translate('assets.profile.changes.forgetFailed')}});
    }
}

/** Correct the row `id` of one asset, sending back `asOf` of the read that showed it; tell the user how it went. True when
 *  the window is done with the row (corrected, or gone or newer meanwhile: the host reads again). */
export async function correctChange(assetId: number, id: number, fields: {value?: unknown; since?: string}, asOf: string, translate: Translate): Promise<boolean> {
    try {
        const outcome = await correctProfileRow(assetId, id, fields, asOf);
        if (outcome.kind === 'corrected') {
            notify({name: 'asset.profile.changes.corrected', detail: {asset_id: assetId, update_id: id, row_id: outcome.rowId}, toast: {variant: 'success', message: translate('assets.profile.correct.saved')}});
            return true;
        }
        const typed = outcome.kind === 'since_invalid' || outcome.kind === 'value_invalid';
        const messages = {newer: 'assets.profile.changes.newer', not_found: 'assets.profile.changes.notFound', since_invalid: 'assets.profile.correct.sinceInvalid', value_invalid: 'assets.profile.correct.valueInvalid'};
        notify({name: 'asset.profile.changes.correctRefused', detail: {asset_id: assetId, update_id: id, reason: outcome.kind}, toast: {variant: 'warning', message: translate(messages[outcome.kind])}});
        return !typed;
    } catch {
        notify({name: 'asset.profile.changes.correctFailed', detail: {asset_id: assetId, update_id: id}, toast: {variant: 'error', message: translate('assets.profile.correct.failed')}});
        return false;
    }
}
