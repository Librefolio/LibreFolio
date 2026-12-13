/**
 * Gallery, Transactions — the data of the linked-charges and relink-events shots (user guide: `transactions/linked-charges/*`,
 * `transactions/relink-events`).
 *
 * ## Why this exists
 *
 * The shots need rows no other shot may see: a Buy with its Fee and Tax would change the dashboard figures and the `list`
 * shot of the seeded users (which shows the seed's own linked charges, `MOCK_LINKED_CHARGES` in populate_mock_data.py, and
 * none of these). So each test works on a disposable gallery account (`registerGalleryAccount`) and a broker of
 * its own named with the gallery's mark (`createGalleryBroker`, hidden from every other session by `hideGalleryTempData`);
 * the seeders here only write on that broker. The amounts are round and invented, as the guide's examples are: a Buy of
 * 10 units for 1,000 USD, a Fee of 2 USD, a Tax of 1 USD, funded by a Deposit of 2,000 USD.
 *
 * `fixtures/linked-charges.ts` seeds the same shape for the specs, but it opens its own account and uses 100/5/2: these
 * are its gallery counterparts on a broker the caller already has. Every premise is read back by id, never inferred.
 *
 * The relink world is the one `transactions/tx-event-reconciliation.spec.ts` builds — an asset of the account's own, its
 * events, and transactions committed unlinked: two with one event that day, one with none, one with several. Assets have
 * no owner, so the asset is deleted by {@link deleteRelinkData} before the account goes ({@link relinkAssetName}: the shot
 * shows it). It is the one gallery asset created during a run: while the test lasts, an Assets list shot of another session
 * could list it.
 */
import {expect, type Page} from './playwright';
import {daysAgoIso} from './dates';
import {commitCreates, jsonFrom, seededAssetId} from './owned-pair';
import {COMMIT_PATH, readByIds, type CommitBody} from './linked-charges';
import {seedEvents} from '../assets/asset-events-owned';

const API = '/api/v1';

/** The seeded asset the charges shots trade: read by its ticker, never assumed. */
const CHARGES_TICKER = 'MSFT';
/**
 * The name of the relink shot's own asset: shown in the dialog, so neutral, and fixed per account. Asset names are unique and
 * the desktop and phone runs of the test work at once, so it carries the account's token (`registerGalleryAccount`: fixed per
 * test and project), as the gallery's brokers do.
 */
export function relinkAssetName(token: string): string {
    return `Northwind Industries \u00B7 ${token}`;
}

/** A funded broker with a Buy and its Fee and Tax linked to it. */
export type GalleryLinkedBuy = {assetId: number; depositId: number; buyId: number; feeId: number; taxId: number};
/** A funded broker with a Buy and a Fee on the same asset and day, not linked. */
export type GalleryBuyAndFreeFee = {assetId: number; depositId: number; buyId: number; feeId: number};
/** The relink world: the asset, and the transaction ids by the verdict the server gives them. */
export type RelinkWorld = {assetId: number; unique: number[]; none: number; several: number};

/** Fund `brokerId` with the Deposit of 2,000 USD, ten days ago. */
async function fund(page: Page, brokerId: number): Promise<number> {
    const [depositId] = await commitCreates(page, [{broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(10), cash: {code: 'USD', amount: '2000'}, description: 'Funding from the bank'}], 'fund the gallery broker');
    return depositId;
}

/** A Buy of 10 units for 1,000 USD five days ago, with a Fee of 2 USD and a Tax of 1 USD committed linked to it (`ref` / `parent_ref`). */
export async function seedGalleryLinkedBuy(page: Page, brokerId: number): Promise<GalleryLinkedBuy> {
    const assetId = await seededAssetId(page, CHARGES_TICKER);
    const depositId = await fund(page, brokerId);
    const date = daysAgoIso(5);
    const charge = {broker_id: brokerId, asset_id: assetId, date, quantity: '0', parent_ref: 'p'};
    const body = await jsonFrom<CommitBody>(
        await page.request.post(COMMIT_PATH, {
            data: {
                creates: [
                    {ref: 'p', broker_id: brokerId, asset_id: assetId, type: 'BUY', date, quantity: '10', cash: {code: 'USD', amount: '-1000'}},
                    {...charge, type: 'FEE', cash: {code: 'USD', amount: '-2'}, description: 'Commission'},
                    {...charge, type: 'TAX', cash: {code: 'USD', amount: '-1'}, description: 'Stamp duty'},
                ],
            },
        }),
        'commit the Buy with its linked charges',
    );
    expect(body.committed, `rolled back: ${JSON.stringify(body.issues ?? [])}`).toBe(true);
    const idAt = (index: number): number => {
        const id = body.results?.find((item) => item.operation === 'create' && item.index === index)?.ids?.[0];
        if (typeof id !== 'number') throw new Error(`no id for create #${index}: ${JSON.stringify(body.results)}`);
        return id;
    };
    const [buyId, feeId, taxId] = [idAt(0), idAt(1), idAt(2)];

    // The premise, read back rather than inferred: both charges point at the Buy, which counts two.
    const back = await readByIds(page, [buyId, feeId, taxId]);
    expect([back.get(feeId)?.parent_transaction_id ?? null, back.get(taxId)?.parent_transaction_id ?? null], 'premise: the Fee and the Tax are linked to the Buy').toEqual([buyId, buyId]);
    expect(back.get(buyId)?.charges_count, 'premise: the Buy counts two charges').toBe(2);
    return {assetId, depositId, buyId, feeId, taxId};
}

/** A Buy of 10 units for 1,000 USD and a Fee of 2 USD on the same asset and day, committed apart: the Fee linked to nothing. */
export async function seedGalleryBuyAndFreeFee(page: Page, brokerId: number): Promise<GalleryBuyAndFreeFee> {
    const assetId = await seededAssetId(page, CHARGES_TICKER);
    const depositId = await fund(page, brokerId);
    const date = daysAgoIso(5);
    const [buyId, feeId] = await commitCreates(
        page,
        [
            {broker_id: brokerId, asset_id: assetId, type: 'BUY', date, quantity: '10', cash: {code: 'USD', amount: '-1000'}},
            {broker_id: brokerId, asset_id: assetId, type: 'FEE', date, quantity: '0', cash: {code: 'USD', amount: '-2'}, description: 'Commission'},
        ],
        'commit a Buy and a Fee linked to nothing',
    );

    // The premise, read back rather than inferred: the Fee has no parent, the Buy no charge.
    const back = await readByIds(page, [buyId, feeId]);
    expect(back.get(feeId)?.parent_transaction_id ?? null, 'premise: the Fee is linked to nothing').toBeNull();
    expect(back.get(buyId)?.charges_count ?? 0, 'premise: the Buy counts no charge').toBe(0);
    return {assetId, depositId, buyId, feeId};
}

/**
 * The relink world on `brokerId`: the account's own USD asset, recorded in `assetIds` the moment it exists, its events, and
 * four transactions committed unlinked —
 *   - two DIVIDENDs, 20 and 18 days ago, each with one DIVIDEND event that day («one event»);
 *   - a DIVIDEND 15 days ago, with no event («without an event»);
 *   - an ADJUSTMENT 10 days ago, with a SPLIT and a PRICE_ADJUSTMENT that day, the two types it corresponds to («several»).
 */
export async function seedRelinkWorld(page: Page, brokerId: number, token: string, assetIds: number[]): Promise<RelinkWorld> {
    const name = relinkAssetName(token);
    const response = await page.request.post(`${API}/assets`, {data: [{display_name: name, currency: 'USD', asset_type: 'STOCK'}]});
    const created = (await jsonFrom<{results: Array<{asset_id: number | null; display_name: string; success: boolean; message?: string}>}>(response, 'create the relink asset')).results.find((item) => item.display_name === name);
    if (typeof created?.asset_id === 'number') assetIds.push(created.asset_id);
    if (!created?.success || typeof created.asset_id !== 'number') throw new Error(`The relink asset "${name}" was not created (a run interrupted before its cleanup leaves it behind: delete it): ${created?.message ?? 'missing result'}`);
    const assetId = created.asset_id;

    const [dayA, dayB, dayNone, daySeveral] = [daysAgoIso(20), daysAgoIso(18), daysAgoIso(15), daysAgoIso(10)];
    await seedEvents(page, assetId, [
        {date: dayA, type: 'DIVIDEND', amount: '0.50', notes: 'Quarterly dividend'},
        {date: dayB, type: 'DIVIDEND', amount: '0.60', notes: 'Special dividend'},
        {date: daySeveral, type: 'SPLIT', amount: '2', notes: '2:1 split'},
        {date: daySeveral, type: 'PRICE_ADJUSTMENT', amount: '1.5', notes: 'Price adjustment'},
    ]);
    const dividend = (date: string, amount: string) => ({broker_id: brokerId, asset_id: assetId, type: 'DIVIDEND', date, cash: {code: 'USD', amount}});
    const ids = await commitCreates(page, [dividend(dayA, '50'), dividend(dayB, '60'), dividend(dayNone, '40'), {broker_id: brokerId, asset_id: assetId, type: 'ADJUSTMENT', date: daySeveral, quantity: '5', cost_basis_override: {code: 'USD', amount: '100'}}], 'commit the unlinked transactions');

    // The premise, read back rather than inferred: every transaction exists and none is linked to an event yet.
    const rows = await jsonFrom<Array<{id: number; asset_event_id: number | null}>>(await page.request.get(`${API}/transactions?${ids.map((id) => `ids=${id}`).join('&')}`), 'read the relink transactions');
    expect(
        // A row the read does not return is `missing`; the API leaves out an `asset_event_id` that is null.
        ids.map((id) => {
            const row = rows.find((candidate) => candidate.id === id);
            return row ? (row.asset_event_id ?? null) : 'missing';
        }),
        'premise: the seeded transactions start unlinked',
    ).toEqual(ids.map(() => null));
    return {assetId, unique: [ids[0], ids[1]], none: ids[2], several: ids[3]};
}

/**
 * Delete the relink data while the account still exists, signed in on `page`: its brokers first — `force` takes their
 * transactions — then the assets with their events. The ids are emptied as they go, so the account's own cleanup
 * (`cleanupGalleryAccount`) finds no broker left to delete. The page must already have left the app.
 */
export async function deleteRelinkData(page: Page, brokerIds: number[], assetIds: number[]): Promise<void> {
    for (const id of [...brokerIds]) {
        const result = await jsonFrom<{results: Array<{id: number; success: boolean}>}>(await page.request.delete(`${API}/brokers?ids=${id}&force=true`), `delete the relink broker ${id}`);
        expect(result.results.find((item) => item.id === id)?.success, `relink broker ${id} deleted`).toBe(true);
        brokerIds.splice(brokerIds.indexOf(id), 1);
    }
    for (const id of [...assetIds]) {
        const result = await jsonFrom<{results: Array<{asset_id: number; success: boolean; message?: string}>}>(await page.request.delete(`${API}/assets?asset_ids=${id}`), `delete the relink asset ${id}`);
        const mine = result.results.find((item) => item.asset_id === id);
        expect(mine?.success, `relink asset ${id} and its events deleted: ${mine?.message ?? 'missing result'}`).toBe(true);
        assetIds.splice(assetIds.indexOf(id), 1);
    }
}
