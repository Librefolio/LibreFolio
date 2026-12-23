/**
 * eventValueBasis.ts — the two numbers the value of a new event is made of, asked to the backend (PF-E1).
 *
 * `POST /transactions/event-value-basis`: for a broker, an asset and a day, the quantity held at the broker at the START of the
 * day (PF-D50) and the asset's quote base. The transaction form asks it as soon as broker, asset and day are chosen and the
 * type is a dividend or an interest, so that the data is there when «+ Nuovo evento» opens; `eventValue.ts` divides.
 */
import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';

export interface EventValueBasis {
    /** The quantity held at the start of the day, as the exact decimal text the server sends. */
    heldQuantity: string;
    quoteBaseQuantity: number;
}

/** The basis of one (broker, asset, day), or `null` when the server answers nothing for it (a broker the caller cannot see) or fails: the proposal then stays empty. */
export async function loadEventValueBasis(brokerId: number, assetId: number, date: string): Promise<EventValueBasis | null> {
    try {
        const answer = (await zodiosApi.event_value_basis_api_v1_transactions_event_value_basis_post([{broker_id: brokerId, asset_id: assetId, date}])) as Array<{
            held_quantity: string | number;
            quote_base_quantity: number;
        }>;
        const item = answer[0];
        return item ? {heldQuantity: String(item.held_quantity), quoteBaseQuantity: item.quote_base_quantity} : null;
    } catch (error) {
        logLocalError('[event-value-basis] not read, the proposed value stays empty', error, 'warn');
        return null;
    }
}
