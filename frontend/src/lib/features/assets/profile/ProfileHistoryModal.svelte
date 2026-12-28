<!--
  ProfileHistoryModal — «Storia del dato» of one voice of the asset profile (plan 68, E6b; round 38, the mock's shots
  13 and 14). It opens from a key figure card's clock or a detail row of the «Profilo» tab.

  - On top, the lane of the voice from its first day (`start: 'min'`, PF-T3, `historyLane` on `TimelineLanesChart`): a
    band per value, its text inside, and a mark on the day each is true from. The page's period (`period`) is a band
    with its mark on the last day (PF-D41). The axis is the whole history, whatever the period.
  - Under it, for a voice whose value is a number, the big chart: a point per step, in its source's colour; under it the
    legend of the sources (under the lane for the other voices).
  - **One choice** for the lane and the table: a click on a row (or Enter on it) puts the cursor on its day, a click on
    a mark tints its row. A distribution's chart shows the same change, read from the steps when its row is on another
    page.
  - Under it, the same table as «Ultime variazioni» (`ProfileChangesTable`), with every row of this voice
    (`changes: {key}`), twenty a page, without the «Dato» column, and the same «Dimentica».
  - For a distribution (the countries, the sectors) with several entries, the chart of one change instead
    (`ProfileMapChart`, 87 B3): «Barre», what the change did, or «Area», the whole history. It shows the newest change of
    the page at first, then the one picked.
  - «Dimentica» sends back the `as_of` of the changes read, tells the page (`onchanged`: the tab reads again) and reads
    the window again. «Correggi» (PF-M2) opens `ProfileCorrectModal` on a row and does the same. To write a new value,
    the footer points at «Modifica i dati».

  It publishes `data-voice`, `data-status` (`loading`, `ready`, `failed`) and `data-busy`.

  Pattern: Svelte 5 Runes, ModalBase, colour roles only.
-->
<script lang="ts">
    import TimelineLanesChart from '$lib/components/charts/TimelineLanesChart.svelte';
    import {_ as t} from '$lib/i18n';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {Button, CloseButton} from '$lib/components/ui/button';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {ensureCountriesLoaded, getCountryInfo} from '$lib/stores/reference/countryStore';
    import {currentLanguage} from '$lib/stores/app/language';
    import {todayIso} from '$lib/utils/dateOnly';
    import ProfileChangesTable from './ProfileChangesTable.svelte';
    import ProfileCorrectModal from './ProfileCorrectModal.svelte';
    import type {CorrectionFields} from './profileCorrection';
    import ProfileHistoryChart from './ProfileHistoryChart.svelte';
    import ProfileMapChart from './ProfileMapChart.svelte';
    import {mapHasChart} from './profileMapDiff';
    import ProfileVoiceLabel from './ProfileVoiceLabel.svelte';
    import type {ProfileChange} from './profileChanges';
    import {correctChange, forgetChanges} from './profileForget';
    import {historyAxis, historyCharted, historyLane, historyPeriod, historyPoints} from './profileHistory';
    import {loadProfileSources, profileSourceName, type ProfileSource} from './profileSources';
    import {loadProfileCatalogue, profileVoice, readAssetProfile, type ProfileStep, type ProfileVoice} from './profileStore';
    import {formatProfileDay, formatProfileValue, type PagePeriod} from './profileTabState';

    interface Props {
        open?: boolean;
        assetId: number;
        assetName: string;
        /** The voice whose history the window shows; null: closed. */
        voiceKey: string | null;
        /** The page's period: the lane's band and its mark on the last day (PF-D41). */
        period?: PagePeriod;
        /** Bumped by the page when the profile changed elsewhere: an open window reads again. */
        refreshKey?: number;
        /** «Dimentica» changed the profile: the page reads its tab again. */
        onchanged?: () => void;
        onclose?: () => void;
        zIndex?: number;
    }

    let {open = $bindable(false), assetId, assetName, voiceKey, period, refreshKey = 0, onchanged, onclose, zIndex = 60}: Props = $props();

    type Status = 'loading' | 'ready' | 'failed';
    let status = $state<Status>('loading');
    let voices = $state<Record<string, ProfileVoice>>({});
    /** The steps read, with the voice they are of: another voice never draws them while its own are on the way. */
    let read = $state<{key: string; steps: ProfileStep[]}>({key: '', steps: []});
    /** What was picked, by a row or by a mark of the lane: its day, and the row that wrote it. Null: nothing yet. */
    let picked = $state<{id: number | null; day: string} | null>(null);
    /** The row «Correggi» is open on; null while it is closed. */
    let correcting = $state<ProfileChange | null>(null);
    let rows = $state<ProfileChange[]>([]);
    let total = $state(0);
    let pageSize = $state(0);
    let page = $state(0);
    /** The `as_of` of the changes read: «Dimentica» sends it back. */
    let asOf = $state('');
    let sources = $state<Record<string, ProfileSource>>({});
    /** Bumped to read again (after a forget). */
    let again = $state(0);
    let latest = 0;
    /** Bumped when the countries' names arrive: a lane of a country writes them then. */
    let countriesVersion = $state(0);

    const voice = $derived(voiceKey ? voices[voiceKey] : undefined);
    /** The voice's steps from its first day: the lane, the line chart of a number, the «Area» of a distribution (87 B3). */
    const steps = $derived(read.key === voiceKey ? read.steps : []);
    /** A text's two values need more room than a figure's (87, A3); the catalogue is in memory before the window opens. */
    const width = $derived(['text', 'map'].includes(((voiceKey ? profileVoice(voiceKey) : undefined) ?? voice)?.shape ?? '') ? '6xl' : '4xl');
    const charted = $derived(voice ? historyCharted(voice) : false);
    const points = $derived(voice && charted ? historyPoints(voice, steps) : []);
    const mapSteps = $derived(voice?.shape === 'map' ? steps : []);
    /** The row picked, when this page holds it: by its id, else by the day it is true from. */
    const pickedRow = $derived(picked ? (rows.find((row) => row.id === picked?.id) ?? rows.find((row) => row.read_on === picked?.day) ?? null) : null);
    /** A distribution picked on the lane whose row is on another page: its change, read from the steps. */
    const pickedStep = $derived.by(() => {
        if (!picked || pickedRow) return null;
        const index = steps.findIndex((step) => step.date === picked?.day);
        const step = steps[index];
        if (!step) return null;
        const before = steps[index - 1];
        return {id: step.update_id, value: step.value, previous: before?.value ?? null, has_previous: !!before, read_on: step.date};
    });
    /** The change the chart of a distribution shows: the one picked, else the newest of the page. */
    const chosen = $derived(voice?.shape === 'map' ? (pickedRow ?? pickedStep ?? rows[0] ?? null) : null);
    /** The chart of a distribution: only for a change with several entries on a side (a share's country has none). */
    const mapChart = $derived(chosen && mapHasChart(chosen.has_previous ? chosen.previous : null, chosen.value) ? chosen : null);

    const cursor = $derived(picked?.day ?? mapChart?.read_on);
    const axis = $derived(historyAxis(steps, period, todayIso()));
    const lanes = $derived.by(() => {
        // Read again when the countries' names arrive
        void countriesVersion;
        if (!voice) return [];
        return [
            historyLane(voice, steps, axis.end, cursor, {
                label: $t(`assets.profile.voices.${voice.key}`),
                whoLabel: $t('assets.profile.timeline.who'),
                whenLabel: $t('assets.profile.changes.columns.when'),
                day: (iso) => formatProfileDay(iso, uiLocale()),
                who: sourceName,
                value: formatValue,
            }),
        ];
    });

    $effect(() => {
        if (!open) return;
        void ensureCountriesLoaded($currentLanguage).then(() => (countriesVersion += 1));
    });

    // A new voice opens on its first page, with «Correggi» closed
    $effect(() => {
        void voiceKey;
        void open;
        page = 0;
        picked = null;
        correcting = null;
    });

    $effect(() => {
        if (!open || !voiceKey) return;
        const id = assetId;
        const key = voiceKey;
        const asked = page;
        void refreshKey;
        void again;
        const mine = ++latest;
        status = 'loading';
        void loadProfileSources().then((known) => (sources = known));
        Promise.all([loadProfileCatalogue(), readAssetProfile(id, {start: 'min', end: todayIso()}, {keys: [key]}), readAssetProfile(id, {start: todayIso()}, {keys: [], changes: {key, page: asked}})]).then(
            ([catalogue, history, changes]) => {
                if (mine !== latest) return;
                voices = Object.fromEntries(catalogue.map((entry) => [entry.key, entry]));
                read = {key, steps: history.kind === 'found' ? (history.voices[key] ?? []) : []};
                const page_ = changes.kind === 'found' ? changes.changes : null;
                if (page_ && page_.items.length === 0 && asked > 0) {
                    page = asked - 1;
                    return;
                }
                rows = page_?.items ?? [];
                total = page_?.total ?? 0;
                pageSize = page_?.page_size ?? 0;
                asOf = changes.asOf;
                status = 'ready';
            },
            () => {
                if (mine === latest) status = 'failed';
            },
        );
    });

    function sourceName(code: string): string {
        if (code === 'user') return $t('assets.profile.history.byHand');
        return profileSourceName(code, (key) => $t(key), sources);
    }

    /** The sources shown, once each, in the order they come: the legend of the line chart, else of the lane. */
    const legend = $derived.by(() => {
        const shown = points.length ? points.filter((point) => point.marked && point.value !== null).map((point) => point.source) : steps.map((step) => step.source);
        return [...new Set(shown)].map((source) => ({source, name: sourceName(source), dot: source === 'user' ? 'bg-lf-info' : source === 'legacy' ? 'bg-current' : 'bg-lf-series-nav'}));
    });

    /** A stored value as the profile writes it: an amount with its currency, a percentage as a percentage. */
    function formatValue(stored: unknown): string {
        if (!voice) return String(stored ?? '');
        return formatProfileValue(voice, stored, {translate: (key) => $t(key), locale: uiLocale(), countryName: (iso3) => getCountryInfo(iso3).name});
    }

    async function forget(ids: number[]): Promise<void> {
        await forgetChanges(assetId, ids, asOf, (key, values) => $t(key, {values}));
        picked = null;
        onchanged?.();
        again += 1;
    }

    async function correct(fields: CorrectionFields): Promise<void> {
        const row = correcting;
        if (!row) return;
        const done = await correctChange(assetId, row.id, fields, asOf, (key, values) => $t(key, {values}));
        if (!done) return;
        correcting = null;
        picked = null;
        onchanged?.();
        again += 1;
    }

    /** A click on a mark of the lane: its day, and the row that wrote the version. */
    function pickDay(day: string): void {
        picked = {day, id: steps.find((step) => step.date === day)?.update_id ?? null};
    }

    function turnPage(next: number): void {
        picked = null;
        page = next;
    }

    function close(): void {
        open = false;
        onclose?.();
    }
</script>

{#snippet sourcesLegend()}
    <div class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-lf-muted" data-testid="profile-history-legend">
        {#each legend as entry (entry.source)}
            <span class="inline-flex items-center gap-1" data-source={entry.source}>
                <span class="inline-block h-2 w-2 rounded-full {entry.dot}" aria-hidden="true"></span>
                {entry.name}
            </span>
        {/each}
        {#if points.length && voice?.shape === 'percentage'}<span>{$t('assets.profile.history.valuesInPercent')}</span>{/if}
    </div>
{/snippet}

<ModalBase {open} maxWidth={width} onRequestClose={close} {zIndex} testId="profile-history-modal" labelledBy="profile-history-title">
    <div class="flex max-h-[90vh] flex-col text-lf-primary" data-testid="profile-history" data-voice={voiceKey ?? ''} data-status={status} data-busy={status === 'loading' ? 'true' : 'false'} aria-busy={status === 'loading'}>
        <header class="flex items-center justify-between gap-3 border-b border-lf-subtle px-4 py-4 sm:px-6">
            <h2 id="profile-history-title" class="min-w-0 truncate text-lg font-semibold text-lf-primary">
                {#if voiceKey}<ProfileVoiceLabel {voiceKey} label={$t(`assets.profile.voices.${voiceKey}`)} size={16} class="align-middle" />{/if}
                <span class="text-sm font-normal text-lf-muted">· {assetName}</span>
            </h2>
            <CloseButton onclick={close} data-testid="profile-history-x" />
        </header>

        <div class="flex-1 space-y-4 overflow-y-auto px-4 py-4 sm:px-6">
            {#if status === 'failed'}
                <p class="text-sm text-lf-warning-on-soft" role="status" data-testid="profile-history-failed">{$t('assets.profile.history.loadFailed')}</p>
            {:else}
                {#if voice && steps.length}
                    <section class="rounded-xl border border-lf-subtle bg-lf-card p-3" data-testid="profile-history-lane">
                        <TimelineLanesChart {lanes} start={axis.start} end={axis.end} today={todayIso()} period={historyPeriod(axis, period)} {cursor} oncursor={pickDay} nameWidth={150} testId="profile-history-timeline" />
                        {#if !points.length}{@render sourcesLegend()}{/if}
                    </section>
                {/if}
                {#if points.length}
                    <section class="rounded-xl border border-lf-subtle bg-lf-card p-3">
                        <ProfileHistoryChart {points} {formatValue} formatDay={(iso) => formatProfileDay(iso, uiLocale())} {sourceName} />
                        {@render sourcesLegend()}
                    </section>
                {/if}
                {#if mapChart && voice}
                    {@const shown = mapChart}
                    {#key shown.id}
                        <ProfileMapChart {voice} previous={shown.has_previous ? shown.previous : null} value={shown.value} day={shown.read_on} steps={() => Promise.resolve(mapSteps)} />
                    {/key}
                    <p class="text-xs text-lf-muted" data-testid="profile-history-pick-hint">{$t('assets.profile.history.map.pickHint')}</p>
                {/if}
                <ProfileChangesTable
                    {rows}
                    {voices}
                    {total}
                    {page}
                    {pageSize}
                    {sources}
                    busy={status === 'loading'}
                    storageKey="profileHistoryModal"
                    onforget={forget}
                    oncorrect={voice ? (row) => (correcting = row) : undefined}
                    onpage={turnPage}
                    chosenId={mapChart?.id ?? pickedRow?.id ?? null}
                    onchoose={(row) => (picked = {id: row.id, day: row.read_on})}
                />
            {/if}
        </div>

        <footer class="flex flex-wrap items-center justify-between gap-2 border-t border-lf-subtle bg-lf-panel px-4 py-3 sm:px-6">
            <span class="text-xs text-lf-muted">{$t('assets.profile.history.writeHint', {values: {action: $t('assets.profile.tab.editData')}})}</span>
            <Button label={$t('common.close')} class="ml-auto" data-testid="profile-history-close" onclick={close} />
        </footer>
    </div>
</ModalBase>

{#if correcting && voice}
    <ProfileCorrectModal {voice} row={correcting} {assetName} sourceName={sourceName(correcting.source)} zIndex={zIndex + 10} onsave={correct} onclose={() => (correcting = null)} />
{/if}
