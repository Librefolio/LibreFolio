/**
 * The Broker scope of an explicit copy (N18): the Portfolio API reads only
 * Brokers the user owns and refuses any other with a 403. Brokers with a
 * lower role are listed as not selectable, never dropped in silence.
 *
 * A list that could not be read is not an empty scope (BRK-1): `loadCopyScope` throws, and each caller says so.
 */
import {areBrokersLoaded, ensureBrokersLoaded, getAccessibleBrokers} from '$lib/stores/reference/brokerStore';

export interface ScopeBroker {
    id: number;
    name: string;
    role: string | null;
    /** Ownership share as a fraction (`"0.5"`); `null` = never set (100% for an OWNER). */
    share: string | null;
    active: boolean;
    selectable: boolean;
    /** Icon fields for `BrokerIcon`; display only. */
    iconUrl: string | null;
    portalIconUrl: string | null;
    pluginCode: string | null;
}

export async function loadCopyScope(): Promise<ScopeBroker[]> {
    await ensureBrokersLoaded();
    // It resolves also when its request fails: without this, an unread list would read as «you own no Broker».
    if (!areBrokersLoaded()) throw new Error('The Broker list could not be read');
    return getAccessibleBrokers()
        .map((broker) => ({
            id: broker.id,
            name: broker.name,
            role: broker.user_role ?? null,
            share: broker.user_share_percentage ?? null,
            active: broker.is_active !== false,
            selectable: broker.user_role === 'OWNER',
            iconUrl: broker.icon_url ?? null,
            portalIconUrl: broker.portal_icon_url ?? null,
            pluginCode: broker.default_import_plugin ?? null,
        }))
        .sort((a, b) => Number(b.selectable) - Number(a.selectable) || a.name.localeCompare(b.name));
}

export function selectableIds(scope: readonly ScopeBroker[]): number[] {
    return scope.filter((broker) => broker.selectable).map((broker) => broker.id);
}
