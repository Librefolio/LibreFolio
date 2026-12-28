/**
 * Whether the Broker list arrived (BRK-2).
 *
 * `ensureBrokersLoaded()` resolves also when its request fails, so a screen that only awaits it draws an empty list, as
 * for a user with no Broker. A screen that needs the list reads it through here: `failed` shows `BrokerListNotice`, and
 * `ready` gates «Create new», which must not be offered to a user whose Brokers were never read.
 *
 * A read that succeeds anywhere else clears the failure; a list marked old after it arrived is not a failure.
 */
import {fromStore} from 'svelte/store';
import {areBrokersLoaded, brokerStoreVersion, ensureBrokersLoaded} from '$lib/stores/reference/brokerStore';

export function createBrokerListRead() {
    let outcome = $state<'pending' | 'read' | 'failed'>('pending');
    const version = fromStore(brokerStoreVersion);

    function status(): 'pending' | 'read' | 'failed' {
        if (outcome !== 'failed') return outcome;
        void version.current;
        return areBrokersLoaded() ? 'read' : 'failed';
    }

    return {
        /** The last read ended without the list. */
        get failed() {
            return status() === 'failed';
        },
        /** The list has arrived. */
        get ready() {
            return status() === 'read';
        },
        /** Reads the list, or asks again after a failure; true when it arrived. */
        async read(): Promise<boolean> {
            await ensureBrokersLoaded();
            const arrived = areBrokersLoaded();
            outcome = arrived ? 'read' : 'failed';
            return arrived;
        },
    };
}
