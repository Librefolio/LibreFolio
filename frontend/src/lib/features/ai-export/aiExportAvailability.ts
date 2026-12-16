// EX-S1 L10b: a choice that reads brokers is off, with its reason, for a user who owns none.
import type {AiExportCompatibleSelection} from './catalog/shared';

/** Why a choice is off: the reason code of the backend's refusal (422 `selection_not_applicable`), and its sentence. */
export const AI_EXPORT_NO_OWNED_BROKERS = 'no_owned_brokers';
export const AI_EXPORT_NO_OWNED_BROKERS_KEY = 'aiExport.noOwnedBrokers';
export type AiExportUnavailableReason = typeof AI_EXPORT_NO_OWNED_BROKERS;

/**
 * Whether the user owns a broker; `undefined` while it is not known (the brokers did not load). Nothing is turned off
 * then: the backend's refusal stays the safety net.
 */
export type AiExportOwnsBroker = boolean | undefined;

/**
 * The reason a choice is off, or `undefined` when it is on. The rule is the catalog's (`reads_brokers`, computed by the
 * backend); the fact is the user's, read apart from the catalog, which the page keeps for the whole session.
 */
export function aiExportUnavailableReason(selection: AiExportCompatibleSelection, ownsBroker: AiExportOwnsBroker): AiExportUnavailableReason | undefined {
    return selection.entry.reads_brokers && ownsBroker === false ? AI_EXPORT_NO_OWNED_BROKERS : undefined;
}

/** The first choice that is on, in the order given. */
export function firstAvailableAiExportSelection(selections: readonly AiExportCompatibleSelection[], ownsBroker: AiExportOwnsBroker): AiExportCompatibleSelection | undefined {
    return selections.find((selection) => aiExportUnavailableReason(selection, ownsBroker) === undefined);
}
