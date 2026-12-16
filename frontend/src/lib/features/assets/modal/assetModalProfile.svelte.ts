/**
 * assetModalProfile.svelte.ts — the asset window's enrichers and profile (plan 68, E8a and E8b2).
 *
 * The two live together because each reads the other: the line under the header says what «Riconosci» found and what the
 * automatic «Chiedi» is doing with it, and the profile's fills follow the list of enrichers. `AssetModal` creates this
 * once, where the block used to be, so its effects keep their order among the window's own.
 *
 * @module features/assets/modal/assetModalProfile
 */

import {untrack} from 'svelte';
import {zodiosApi} from '$lib/api';
import {createEnricherRecognitionState} from '../enrichers/enricherRecognition.svelte';
import {entersAlone, recognitionLine, type EnricherBinding, type EnricherInfo, type EnricherReadState, type EnrichersBanner} from '../enrichers/enrichersEditState';
import {loadProfileCatalogue, readAssetProfile, type ProfileVoice} from '../profile/profileStore';
import {createProfileAutoAsk} from '../profile/profileAutoAsk.svelte';
import {autoAskRequest, currentFromRead, descriptionShown, mergeAutoFills, profileBlocksSave, profileRowSummary, withoutFillsOutside} from '../profile/assetProfileDraft';
import type {AskAnswer, CurrentVoice, PendingChanges, PendingVoice} from '../profile/profileEditState';
import {todayIso} from '$lib/utils/dateOnly';
import {enricherCatalogue as installedEnrichers} from '$lib/stores/reference/pluginCatalogues';
import type {IdentifierRow} from '../assetIdentifiers';

/** What the block reads of the asset being edited. */
interface AssetData {
    id?: number;
    enrichers?: {config: Record<string, EnricherBinding>; state?: Record<string, EnricherReadState>} | null;
}

/** What the window holds and this block reads: getters, so each is read where it changes. */
export interface AssetModalProfileDeps {
    open: () => boolean;
    editMode: () => boolean;
    tourPreview: () => boolean;
    editData: () => AssetData | null;
    assetType: () => string;
    identifierRows: () => IdentifierRow[];
    hasProvider: () => boolean;
    providerCode: () => string;
    providerIdentifier: () => string;
    providerIdentifierType: () => string;
    providerParams: () => Record<string, unknown> | null;
    /** The page's `$t`, read at each use so a language change is seen. */
    translate: () => (key: string, options?: {values: Record<string, string | number>}) => string;
}

export function createAssetModalProfile(deps: AssetModalProfileDeps) {
    const open = $derived(deps.open());
    const editMode = $derived(deps.editMode());
    const tourPreview = $derived(deps.tourPreview());
    const editData = $derived(deps.editData());
    const assetType = $derived(deps.assetType());
    const identifierRows = $derived(deps.identifierRows());
    const hasProvider = $derived(deps.hasProvider());
    const providerCode = $derived(deps.providerCode());
    const providerIdentifier = $derived(deps.providerIdentifier());
    const providerIdentifierType = $derived(deps.providerIdentifierType());
    const providerParams = $derived(deps.providerParams());
    const translate = $derived(deps.translate());

    // =========================================================================
    // Enrichers (plan 68, E8a)
    // =========================================================================

    /** The asset's enrichers: code → binding, the order is the priority. */
    let enrichersConfig = $state<Record<string, EnricherBinding>>({});
    /** The list the window opened with: an edit sends `enrichers` only when it differs. */
    let initialEnrichers: Record<string, EnricherBinding> = {};
    let enrichersReadState = $state<Record<string, EnricherReadState>>({});
    /** The user applied a list of their own: «Riconosci» no longer changes it. Always true in edit mode. */
    let enrichersChosen = $state(false);
    let enrichersModalOpen = $state(false);
    let enricherCatalogue = $state<EnricherInfo[]>([]);
    let profileTopics = $state<ProfileVoice[]>([]);
    const recognition = createEnricherRecognitionState();

    function resetEnrichers(data: AssetData['enrichers'] | null, edit: boolean) {
        recognition.cancel();
        enrichersConfig = {...(data?.config ?? {})};
        initialEnrichers = {...enrichersConfig};
        enrichersReadState = {...(data?.state ?? {})};
        enrichersChosen = edit;
        enrichersModalOpen = false;
    }

    /** The identifiers of the form, type → value, as «Riconosci» and the enrichers' window read them. */
    let formIdentifiers = $derived(Object.fromEntries(identifierRows.filter((row) => row.type !== 'OTHER' && row.value.trim() !== '').map((row) => [row.type, row.value.trim()])));

    /** The enrichers that cover the asset's type, and the identifier types they accept between them. */
    let coveringEnrichers = $derived(enricherCatalogue.filter((info) => info.default_priority?.[assetType as keyof typeof info.default_priority] != null));
    let coveringTypes = $derived([...new Set(coveringEnrichers.flatMap((info) => info.accepted_identifier_types))]);

    /** The price assignment as «Riconosci»'s seed (ENR-2): the enricher of the same code is asked first with it, its
     *  parameters too (Borsa Italiana's `codice_fondo`), and its symbol is the ticker a found one may enter by. */
    let priceSeed = $derived(hasProvider && providerCode && providerIdentifier.trim() ? {code: providerCode, identifier_type: providerIdentifierType, identifier: providerIdentifier.trim(), params: {...(providerParams ?? {})}} : null);

    /** What «Riconosci» asks with: at creation a whole ISIN is needed; for an asset that exists any identifier a covering
     *  enricher accepts, the price assignment's too (ENR-1, R1; ENR-2). */
    let recognitionInput = $derived({assetType, identifiers: formIdentifiers, priceProviderCode: hasProvider ? providerCode : null, seed: priceSeed, ...(editMode ? {acceptedTypes: coveringTypes} : {})});

    // At creation «Riconosci» starts by itself with a whole ISIN (PROF, rounds 18 and 21); never in the tour's preview.
    // A question already asked is not asked again (enricherRecognition).
    $effect(() => {
        if (!open || editMode || tourPreview) return;
        const input = recognitionInput;
        untrack(() => {
            if (recognition.start(input)) loadEnricherCatalogues();
        });
    });

    // For an asset that exists it starts when its enrichers' window opens, once the catalogue says what the enrichers
    // accept (ENR-1, R1): the same question once per opening of the asset window, not at every opening of the window.
    // At creation the window's first opening asks too, when nothing was asked yet (ENR-2, E2-1: a symbol picked from
    // Yahoo's search, no ISIN): opening it is a deliberate gesture, a key typed is not
    $effect(() => {
        if (!open || tourPreview || !enrichersModalOpen || !coveringEnrichers.length) return;
        const input = {...recognitionInput, acceptedTypes: coveringTypes};
        const edit = editMode;
        untrack(() => {
            if (edit || recognition.status === 'idle') recognition.start(input);
        });
    });

    // What «Riconosci» proposes is the list until the user applies one of their own
    $effect(() => {
        const proposal = recognition.proposal;
        if (editMode || untrack(() => enrichersChosen)) return;
        untrack(() => (enrichersConfig = proposal));
    });

    /**
     * The catalogues the enrichers' window and the line under the header need: read once, when «Riconosci» starts or the
     * window opens, never just because the asset window opened.
     */
    let enricherCataloguesAsked = false;
    function loadEnricherCatalogues() {
        if (enricherCataloguesAsked) return;
        enricherCataloguesAsked = true;
        void installedEnrichers.load().then(
            (catalogue) => (enricherCatalogue = ((catalogue as {enrichers?: EnricherInfo[]} | undefined)?.enrichers ?? []) as EnricherInfo[]),
            () => (enricherCataloguesAsked = false),
        );
        void loadProfileCatalogue().then(
            (voices) => (profileTopics = voices ?? []),
            () => (profileTopics = []),
        );
    }

    function openEnrichers() {
        loadEnricherCatalogues();
        enrichersModalOpen = true;
    }

    /** The covering enrichers «Riconosci» asks: configured, accepting an identifier the form holds (the cascade never
     *  answers for the others). */
    let askableEnrichers = $derived(coveringEnrichers.filter((info) => info.configured !== false && info.accepted_identifier_types.some((type) => type in formIdentifiers || type === priceSeed?.identifier_type)).map((info) => info.code));

    /** The codes «Riconosci» is still asking: the askable ones not answered yet. */
    let enrichersSearching = $derived(recognition.status === 'running' ? askableEnrichers.filter((code) => !recognition.recognitions[code]) : []);

    /** The line of «Riconosci» on top of the enrichers' window (ENR-1), once the catalogue is known: in edit mode always
     *  (it says when there is nothing to recognise with), at creation once «Riconosci» has started (the asset window's
     *  own line says the rest). */
    let enrichersLine = $derived(
        coveringEnrichers.length && (editMode || recognition.status !== 'idle')
            ? recognitionLine(
                  recognition.status,
                  recognition.recognitions,
                  coveringEnrichers.map((info) => info.code),
                  recognition.canRecognize(recognitionInput),
                  askableEnrichers,
              )
            : null,
    );

    /** The line under the header: what «Riconosci» found. Only at creation, once it has run. */
    let enrichersBanner = $derived.by((): EnrichersBanner | null => {
        if (editMode) return null;
        if (recognition.status === 'running') return {state: 'running', text: translate('assets.modal.enrichersSearching'), reading: 'none', readingText: null};
        if (recognition.status === 'refused') return {state: 'refused', text: translate('assets.modal.enrichersRefused'), reading: 'none', readingText: null};
        if (recognition.status === 'error') return {state: 'error', text: translate('assets.modal.enrichersError'), reading: 'none', readingText: null};
        if (recognition.status !== 'done') return null;
        const codes = Object.keys(enrichersConfig);
        // Found by a ticker alone: not in the list by itself (ENR-1, R2), named so the user checks and adds them
        const byTicker = Object.values(recognition.recognitions)
            .filter((answer) => answer.status === 'found' && !(answer.code in enrichersConfig) && !entersAlone(answer, recognition.trustedTickers))
            .map((answer) => enricherCatalogue.find((info) => info.code === answer.code)?.name ?? answer.name ?? answer.code);
        const tickerText = byTicker.length ? ` ${translate('assets.modal.enrichersTickerOnly', {values: {names: byTicker.join(', ')}})}` : '';
        if (!codes.length) return {state: 'none', text: translate('assets.modal.enrichersNone') + tickerText, reading: 'none', readingText: null};
        const names = codes.map((code) => enricherCatalogue.find((info) => info.code === code)?.name ?? recognition.recognitions[code]?.name ?? code).join(', ');
        // What the automatic «Chiedi» is doing with them (E9b2, the mock's «I loro dati si stanno leggendo adesso»)
        const reading = autoAsk.status === 'running' ? 'running' : autoAsk.status === 'refused' ? 'waiting' : 'none';
        const readingText = reading === 'running' ? translate('assets.modal.enrichersReading') : reading === 'waiting' ? translate('assets.modal.enrichersReadingWaiting') : null;
        return {state: 'found', text: translate('assets.modal.enrichersFound', {values: {count: codes.length, names}}) + tickerText, reading, readingText};
    });

    // =========================================================================
    // Profile (plan 68, E8b2): the «Dati del profilo» row and window, the automatic «Chiedi»
    // =========================================================================

    /** The changes the profile window kept, and the automatic fills: they leave with the save (`profilePatch`). */
    let profilePending = $state<PendingChanges>({});
    /** The automatic fills now in place: a later answer replaces those the user did not touch. */
    let profileAuto = $state<Record<string, PendingVoice>>({});
    /** «Adesso» of an asset that exists: its profile of today, read when the asset window opens in edit mode. */
    let profileCurrent = $state<Record<string, CurrentVoice>>({});
    let profileVoices = $state<ProfileVoice[]>([]);
    let profileModalOpen = $state(false);
    let profileCurrentAsked = false;
    const autoAsk = createProfileAutoAsk(
        (request) => zodiosApi.ask_profile_api_v1_assets_profile_ask_post(request as never) as Promise<AskAnswer>,
        (answer) => {
            const merged = mergeAutoFills(profilePending, profileAuto, answer, profileCurrent);
            profilePending = merged.pending;
            profileAuto = merged.auto;
            loadProfileVoices();
        },
    );

    /** The profile's catalogue: read when something of the profile is shown, never just because the window opened. */
    function loadProfileVoices() {
        void loadProfileCatalogue().then(
            (voices) => (profileVoices = voices ?? []),
            () => undefined,
        );
    }

    function resetProfile() {
        autoAsk.cancel();
        profilePending = {};
        profileAuto = {};
        profileCurrent = {};
        profileModalOpen = false;
        profileCurrentAsked = false;
    }

    /** «Adesso» of the asset being edited: its profile of today, once per opening (the description field shows it). */
    function loadProfileCurrent() {
        const id = editMode ? editData?.id : undefined;
        if (!id || profileCurrentAsked) return;
        profileCurrentAsked = true;
        void readAssetProfile(id, {start: todayIso()}).then(
            (read) => {
                if (read.kind === 'found' && editData?.id === id) profileCurrent = currentFromRead(read.voices);
            },
            () => (profileCurrentAsked = false),
        );
    }

    function openProfile() {
        loadProfileVoices();
        loadProfileCurrent();
        profileModalOpen = true;
    }

    // At creation, once the enrichers are settled («Riconosci» done, or a list the user applied), the automatic «Chiedi»
    // fills the empty voices (PROF §14.8); never on the proposal still growing, never in edit mode or in the preview
    $effect(() => {
        if (!open) return;
        const request = autoAskRequest({editMode, tourPreview, assetType, enrichers: enrichersConfig, settled: recognition.status === 'done' || enrichersChosen});
        if (request) untrack(() => autoAsk.start($state.snapshot(request) as typeof request));
    });

    // A fill whose source left the list goes: the creation would refuse the whole asset
    $effect(() => {
        const config = enrichersConfig;
        untrack(() => {
            const kept = withoutFillsOutside(profilePending, config);
            if (Object.keys(kept).length === Object.keys(profilePending).length) return;
            profilePending = kept;
            profileAuto = Object.fromEntries(Object.entries(profileAuto).filter(([key]) => key in kept));
        });
    });

    let profileSummary = $derived(profileRowSummary(profilePending, profileVoices));
    /** The description field: a view of the profile's description, the one waiting else «Adesso»'s (E9). */
    let descriptionValue = $derived(descriptionShown(profilePending, profileCurrent));
    /** A value the profile window would refuse blocks the save. */
    let profileBlocked = $derived(profileBlocksSave(profilePending, profileVoices));
    let enricherNames = $derived(Object.fromEntries(enricherCatalogue.map((info) => [info.code, info.name])));

    return {
        recognition,
        autoAsk,
        resetEnrichers,
        openEnrichers,
        resetProfile,
        loadProfileCurrent,
        openProfile,
        get enrichersConfig() {
            return enrichersConfig;
        },
        set enrichersConfig(value) {
            enrichersConfig = value;
        },
        get initialEnrichers() {
            return initialEnrichers;
        },
        get enrichersReadState() {
            return enrichersReadState;
        },
        get enrichersChosen() {
            return enrichersChosen;
        },
        set enrichersChosen(value) {
            enrichersChosen = value;
        },
        get enrichersModalOpen() {
            return enrichersModalOpen;
        },
        set enrichersModalOpen(value) {
            enrichersModalOpen = value;
        },
        get enricherCatalogue() {
            return enricherCatalogue;
        },
        get profileTopics() {
            return profileTopics;
        },
        get formIdentifiers() {
            return formIdentifiers;
        },
        get priceSeed() {
            return priceSeed;
        },
        get enrichersSearching() {
            return enrichersSearching;
        },
        get enrichersLine() {
            return enrichersLine;
        },
        get enrichersBanner() {
            return enrichersBanner;
        },
        get profilePending() {
            return profilePending;
        },
        set profilePending(value) {
            profilePending = value;
        },
        get profileAuto() {
            return profileAuto;
        },
        get profileCurrent() {
            return profileCurrent;
        },
        get profileVoices() {
            return profileVoices;
        },
        get profileModalOpen() {
            return profileModalOpen;
        },
        set profileModalOpen(value) {
            profileModalOpen = value;
        },
        get profileSummary() {
            return profileSummary;
        },
        get descriptionValue() {
            return descriptionValue;
        },
        get profileBlocked() {
            return profileBlocked;
        },
        get enricherNames() {
            return enricherNames;
        },
    };
}
