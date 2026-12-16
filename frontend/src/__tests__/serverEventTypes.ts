/**
 * The event types as `GET /transactions/types` describes them: the one table that says which transaction type can link which
 * event (`compatible_tx_types`, in the server's order). A component test serves it to the type store, as the app's first load
 * would, so that the «new event» window and the reconciliation window offer what the server says.
 *
 * A copy of `EVENT_TYPE_METADATA` (`backend/app/schemas/transactions/type_metadata.py`) for a unit run, parsed with the
 * generated client's schema so a change of shape fails here. The backend test `test_tx_contract_fields.py` pins how the
 * server reads its own table; when a row of the table changes, change it here too.
 */
import {z} from 'zod';
import {schemas} from '$lib/api/generated';

export const SERVER_EVENT_TYPES = z.array(schemas.EventTypeMetadata).parse([
    {code: 'DIVIDEND', name: 'Dividend', emoji: '💰', compatible_tx_types: ['DIVIDEND']},
    {code: 'INTEREST', name: 'Interest', emoji: '📈', compatible_tx_types: ['INTEREST']},
    {code: 'SPLIT', name: 'Split', emoji: '✂️', compatible_tx_types: ['ADJUSTMENT']},
    {code: 'PRICE_ADJUSTMENT', name: 'Price Adjustment', emoji: '📊', compatible_tx_types: ['ADJUSTMENT']},
    {code: 'MATURITY_SETTLEMENT', name: 'Maturity Settlement', emoji: '🏁', compatible_tx_types: ['INTEREST']},
]);

/** The answer of the types call with this table and no transaction type: all the event helpers read. */
export const SERVER_TYPES_ANSWER = {transaction_types: [], event_types: SERVER_EVENT_TYPES};
