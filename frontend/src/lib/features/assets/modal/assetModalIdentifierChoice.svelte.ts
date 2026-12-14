/**
 * assetModalIdentifierChoice.svelte.ts — which code leads when a provider search returns one the form already holds.
 *
 * A provider search is a *source of information*, not an authority. When it returns an identifier of a type the form
 * already holds with a different value, overwriting it silently destroys a code the user got from a document he owns —
 * which is exactly how the CUM ISIN of an Italian retail BTP used to disappear. So the two values are put side by side,
 * with their provenance, and the user says which one leads.
 *
 * @module features/assets/modal/assetModalIdentifierChoice
 */

import {getAssetProviderName} from '$lib/utils/providerHelpers';
import {withElectedPrimary, type IdentifierRow} from '../assetIdentifiers';
import type {IdentifierChoice} from '../IdentifierPrimaryChooser.svelte';

export interface IdentifierChoiceDeps {
    /** The form fields this choice writes. */
    fields: {identifierRows: IdentifierRow[]; moreInfoExpanded: boolean};
    /** The codes an import pre-filled, upper case. */
    prefilledIdentifiers: () => Set<string>;
    editMode: () => boolean;
}

export function createIdentifierChoice(deps: IdentifierChoiceDeps) {
    const {fields} = deps;
    let identifierChoiceOpen = $state(false);
    let identifierChoiceType = $state<string | null>(null);
    let identifierChoiceOptions = $state<IdentifierChoice[]>([]);
    let identifierChoicePrimary = $state<string | null>(null);
    let identifierChoiceProvider = $state<string | null>(null);
    let identifierChoiceDiscardOpen = $state(false);

    /**
     * Two codes of the same type are on the table — ask which one leads.
     *
     * The one the user does *not* elect is not discarded: it lands among the alternate
     * identifiers, where it no longer quotes but still *recognises*, so any future import
     * quoting it finds this asset. That is the whole CUM/quoted mechanism for a BTP.
     */
    function askIdentifierPrimary(idType: string, incoming: string, current: string, providerCodeForResult?: string | null) {
        identifierChoiceType = idType;
        identifierChoiceProvider = providerCodeForResult ? getAssetProviderName(providerCodeForResult) : null;
        identifierChoiceOptions = [
            {value: incoming, origin: 'provider'},
            {value: current, origin: deps.prefilledIdentifiers().has(current.toUpperCase()) ? 'report' : deps.editMode() ? 'stored' : 'report'},
        ];
        // Default to the provider's value: it is the one a price provider can index.
        identifierChoicePrimary = incoming;
        identifierChoiceOpen = true;
    }

    /** Write the elected primary into its typed row and demote the rest to alternates. */
    function confirmIdentifierPrimary() {
        const idType = identifierChoiceType;
        const primary = identifierChoicePrimary;
        if (!idType || !primary) return;
        fields.identifierRows = withElectedPrimary(
            fields.identifierRows,
            idType,
            primary,
            identifierChoiceOptions.map((c) => c.value),
        );
        fields.moreInfoExpanded = true;
        closeIdentifierPrimary();
    }

    /**
     * Leaving without choosing is a real outcome, not a non-event: the provider's code is
     * dropped and the asset stays on the identifier it started with. Cheap to undo now,
     * invisible later — so it is stated before it happens, never after.
     */
    function requestCloseIdentifierPrimary() {
        identifierChoiceDiscardOpen = true;
    }

    function closeIdentifierPrimary() {
        identifierChoiceDiscardOpen = false;
        identifierChoiceOpen = false;
        identifierChoiceType = null;
        identifierChoiceOptions = [];
        identifierChoicePrimary = null;
        identifierChoiceProvider = null;
    }

    return {
        askIdentifierPrimary,
        confirmIdentifierPrimary,
        requestCloseIdentifierPrimary,
        closeIdentifierPrimary,
        get identifierChoiceOpen() {
            return identifierChoiceOpen;
        },
        get identifierChoiceType() {
            return identifierChoiceType;
        },
        get identifierChoiceOptions() {
            return identifierChoiceOptions;
        },
        get identifierChoicePrimary() {
            return identifierChoicePrimary;
        },
        set identifierChoicePrimary(value) {
            identifierChoicePrimary = value;
        },
        get identifierChoiceProvider() {
            return identifierChoiceProvider;
        },
        get identifierChoiceDiscardOpen() {
            return identifierChoiceDiscardOpen;
        },
        set identifierChoiceDiscardOpen(value) {
            identifierChoiceDiscardOpen = value;
        },
    };
}
