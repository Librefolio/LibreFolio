/**
 * The brokers as the import wizard sees them: the list and its loads, the creation of one from step 1, and the opening
 * date that keeps rows out of an import. What a changed opening date does to the rows is the wizard's.
 */
import {zodiosApi} from '$lib/api';
import {ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';
import {getBrokerInfo, getEditableBrokers, refreshAllBrokers, type BrokerInfo} from '$lib/stores/reference/brokerStore';
import {createBrokerListRead} from '$lib/features/brokers/brokerListRead.svelte';
import type {BrimPlugin} from '$lib/types';
import {trySave} from '$lib/utils/trySave';
import type {BrokerOpeningIssue} from './wizardTypes';

interface BrokerModalInitialData {
    name?: string;
    description?: string | null;
    portal_url?: string | null;
    portal_icon_url?: string | null;
    icon_url?: string | null;
    default_import_plugin?: string | null;
    allow_cash_overdraft?: boolean;
    allow_asset_shorting?: boolean;
    is_active?: boolean;
    opened_at?: string | null;
}

export interface BrokerEditingDeps {
    t: (key: string) => string;
    ensureImportPlugins: () => Promise<BrimPlugin[]>;
    onGlobalBrokerChange: (brokerId: number | null) => void;
    onFileBrokerChange: (rowId: string, brokerId: number | null) => void;
    onOpeningsRefreshed: () => void;
}

export function createBrokerEditing({t, ensureImportPlugins, onGlobalBrokerChange, onFileBrokerChange, onOpeningsRefreshed}: BrokerEditingDeps) {
    let brokers = $state<BrokerInfo[]>([]);
    let brokersLoading = $state(false);
    let createBrokerOpen = $state(false);
    /** Tracks which context opened the create-broker modal: 'global' or a pendingFile id */
    let createBrokerContext = $state<'global' | string | null>(null);
    let editBrokerOpen = $state(false);
    let editBrokerId = $state<number | null>(null);
    let editBrokerInitialData = $state<BrokerModalInitialData>({});
    let recheckingOpenings = $state(false);
    let autoFixingBrokerId = $state<number | null>(null);
    /** BRK-2: whether the list arrived; until it does, no picker of the wizard offers a new Broker. */
    const brokerList = createBrokerListRead();

    /**
     * Broker-list loads in flight; `brokersLoading` is the signal the template reads.
     * A plain variable, never `$state`: the open effect starts a load, and a reactive counter
     * read and written there would make the effect depend on it (see `importPluginsRequest`).
     */
    let brokerLoadsInFlight = 0;

    /**
     * Runs one load of the broker list. Step 1 stays busy, and its Next disabled, until every load
     * in flight has finished: the open load and the refresh after a broker created from Step 1 can
     * overlap, and Step 2 opens the panels of the brokers known when Next is pressed.
     */
    async function trackBrokerLoad(load: () => Promise<void>): Promise<void> {
        brokerLoadsInFlight += 1;
        brokersLoading = true;
        try {
            await load();
        } finally {
            brokerLoadsInFlight -= 1;
            brokersLoading = brokerLoadsInFlight > 0;
        }
    }

    function loadBrokers(): Promise<void> {
        return trackBrokerLoad(async () => {
            // allSettled: a failed list must neither release Next while the others are still in
            // flight nor lock it once they have landed. Each loader logs its own failure.
            await Promise.allSettled([brokerList.read(), ensureTypesLoaded(), ensureImportPlugins()]);
            brokers = getEditableBrokers();
        });
    }

    async function openBrokerOpeningEditById(brokerId: number) {
        let broker = getBrokerInfo(brokerId) ?? brokers.find((b) => b.id === brokerId) ?? null;
        if (!broker) {
            await refreshAllBrokers();
            brokers = getEditableBrokers();
            broker = getBrokerInfo(brokerId) ?? brokers.find((b) => b.id === brokerId) ?? null;
        }
        if (!broker) return;

        editBrokerId = brokerId;
        editBrokerInitialData = {
            name: broker.name,
            description: broker.description ?? null,
            portal_url: broker.portal_url ?? null,
            portal_icon_url: broker.portal_icon_url ?? null,
            icon_url: broker.icon_url ?? null,
            default_import_plugin: broker.default_import_plugin ?? null,
            allow_cash_overdraft: broker.allow_cash_overdraft,
            allow_asset_shorting: broker.allow_asset_shorting,
            is_active: broker.is_active,
            opened_at: broker.opened_at ?? null,
        };
        editBrokerOpen = true;
    }

    async function refreshEditableBrokers() {
        await refreshAllBrokers();
        brokers = getEditableBrokers();
    }

    /**
     * Re-evaluate the opening-date gate after a broker's opening date was edited.
     * Refreshes the broker list (so `beforeOpeningIndices` recomputes) and re-selects rows
     * that just became importable (no longer before-opening and not a likely duplicate).
     */
    async function recheckOpenings() {
        recheckingOpenings = true;
        try {
            await refreshEditableBrokers();
            onOpeningsRefreshed();
        } finally {
            recheckingOpenings = false;
        }
    }

    /**
     * Auto-fix a broker's opening-date gate: set `opened_at` to the broker's
     * earliest transaction date, then recheck so its rows become importable.
     */
    async function autoFixBrokerOpening(issue: BrokerOpeningIssue) {
        if (!issue.minTxDate || autoFixingBrokerId !== null) return;
        autoFixingBrokerId = issue.brokerId;
        try {
            const result = await trySave(() => zodiosApi.update_broker_api_v1_brokers__broker_id__patch({opened_at: issue.minTxDate}, {params: {broker_id: issue.brokerId}}), {fallback: t('importWizard.autoFixFailed')});
            if (result.status === 'success') await recheckOpenings();
        } finally {
            autoFixingBrokerId = null;
        }
    }

    function closeCreateBroker() {
        createBrokerOpen = false;
        createBrokerContext = null;
    }

    function handleBrokerCreated(brokerId: number) {
        if (createBrokerContext === 'global') {
            onGlobalBrokerChange(brokerId);
        } else if (createBrokerContext) {
            onFileBrokerChange(createBrokerContext, brokerId);
        }
        // Force full refetch so user_role is included (mergeBrokers alone lacks role data).
        void trackBrokerLoad(async () => {
            await refreshAllBrokers();
            brokers = getEditableBrokers();
        });
        closeCreateBroker();
    }

    function closeEditBroker() {
        editBrokerOpen = false;
        editBrokerId = null;
        editBrokerInitialData = {};
    }

    return {
        get brokers() {
            return brokers;
        },
        get brokersLoading() {
            return brokersLoading;
        },
        get brokersUnread() {
            return brokerList.failed;
        },
        get canCreateBroker() {
            return brokerList.ready;
        },
        get createBrokerOpen() {
            return createBrokerOpen;
        },
        set createBrokerOpen(value: boolean) {
            createBrokerOpen = value;
        },
        get createBrokerContext() {
            return createBrokerContext;
        },
        set createBrokerContext(value: 'global' | string | null) {
            createBrokerContext = value;
        },
        get editBrokerOpen() {
            return editBrokerOpen;
        },
        get editBrokerId() {
            return editBrokerId;
        },
        get editBrokerInitialData() {
            return editBrokerInitialData;
        },
        get recheckingOpenings() {
            return recheckingOpenings;
        },
        get autoFixingBrokerId() {
            return autoFixingBrokerId;
        },
        loadBrokers,
        openBrokerOpeningEditById,
        autoFixBrokerOpening,
        recheckOpenings,
        handleBrokerCreated,
        closeCreateBroker,
        closeEditBroker,
        reset: closeEditBroker,
    };
}
