<!--
  ProfileChangesTable — the one table of the changes of the asset profile (plan 68, E6a; round 38): the «Ultime
  variazioni» panel shows the latest changes of every voice, the «Storia del dato» window every row of one voice. The
  table never reads: its host owns the read, the page and the `as_of` «Dimentica» sends back.

  - Columns: «Vero dal» (the day of the row), «Dato» (`showVoice`, the panel only), «Prima» and «Dopo» (`profileChanges`,
    the kind on `data-kind`, the note under «Dopo»; 87, A3), «Chi» (the author of a value written by hand, or the
    source with its icon). The two values share what is left, never under a readable width: a text takes more.
  - «Dimentica» of one row (its menu) and of the rows chosen asks first: the change leaves the history and does not come
    back. On confirm, `onforget(ids)`. The rows chosen are the table's selection panel (77 SEL-D): the bar at the top,
    «Dimentica» with the number of rows it takes, the dock when the top leaves the view.
  - «Correggi» of one row (its menu, PF-M2), where the host gives `oncorrect`: the window of one voice.
  - The server pages them, at the size each answer says (`pageSize`): the pager is the table's balloon (`DataTablePagination` on the server's total, under the
    actions in the dock), its range on `profile-changes-pager` (`data-from`, `data-to`, `data-total`); it asks the host
    for another page (`onpage`). Drawn only when the changes fill more than one page.
  - A distribution lists in «Prima» and «Dopo» only its entries that moved (87 B3, `profileChanges.mapEntry`). A host
    that shows one change (`chosenId`, `onchoose`: the lane and the chart of «Storia del dato») tints its row, and a click
    on a row, or Enter on it (PF-D24), picks another. With
    `mapSteps` («Ultime variazioni»), a change of a distribution has «Mostra il grafico», and its chart opens under the row.

  Pattern: Svelte 5 Runes, DataTable, colour roles only.
-->
<script lang="ts">
    import {MediaQuery} from 'svelte/reactivity';
    import {Pencil, Trash2} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {currentLanguage} from '$lib/stores/app/language';
    import {ensureCountriesLoaded, getCountryInfo} from '$lib/stores/reference/countryStore';
    import {ensureSectorsLoaded} from '$lib/stores/reference/sectorStore';
    import {type BulkAction, type ColumnDef, ConfirmModal, DataTable, type RowAction} from '$lib/components/table';
    import type {CellContext} from '$lib/components/table/types';
    import DataTablePagination from '$lib/components/table/DataTablePagination.svelte';
    import ProfileChangeBefore from './ProfileChangeBefore.svelte';
    import ProfileChangeWhat from './ProfileChangeWhat.svelte';
    import ProfileChangeWho from './ProfileChangeWho.svelte';
    import ProfileMapChart from './ProfileMapChart.svelte';
    import {mapHasChart} from './profileMapDiff';
    import ProfileVoiceLabel from './ProfileVoiceLabel.svelte';
    import {changeParts, text, type ProfileChange} from './profileChanges';
    import {mapEntryLine} from './profileMapEntry';
    import {profileSourceName, type ProfileSource} from './profileSources';
    import type {ProfileStep, ProfileVoice} from './profileStore';
    import {formatProfileDay, formatProfileValue, profileAlignText, profileValueCopy, type ProfileFormatContext} from './profileTabState';

    /** The columns beside the two values, in pixels: the day, the voice, who wrote it, and the checkbox with the actions (their
     *  header is a word, longer in some languages). */
    const WHEN_WIDTH = 105;
    const VOICE_WIDTH = 165;
    const WHO_WIDTH = 160;
    const FRAME_WIDTH = 144;
    /** The least width of «Prima» and «Dopo»: a figure or a short text, and a long text (a description). */
    const VALUE_LEAST = 160;
    const TEXT_LEAST = 280;
    /** A text this long on either side reads as a strip under the figure's least width. */
    const LONG_TEXT = 120;

    interface Props {
        rows: ProfileChange[];
        /** The catalogue's voices, by key. */
        voices: Record<string, ProfileVoice>;
        /** How many changes there are in all, and the page shown (0 first). */
        total: number;
        page: number;
        /** The server's page size, as the answer says it (CF-2); 0 before the first read. */
        pageSize: number;
        /** The enrichers' declared names and icons, by code. */
        sources?: Record<string, ProfileSource>;
        /** The «Dato» column: the panel shows it, the window of one voice does not. */
        showVoice?: boolean;
        /** A read of the host is under way. */
        busy?: boolean;
        /** The table's own preferences (column widths): one key per host. */
        storageKey: string;
        onforget: (ids: number[]) => Promise<void>;
        /** «Correggi» on a row (PF-M2); without it the menu has no such entry. */
        oncorrect?: (row: ProfileChange) => void;
        onpage: (page: number) => void;
        /** The row the host shows (87 B3, PF-T3), tinted; a click or Enter on a row hands it to `onchoose`. */
        chosenId?: number | null;
        onchoose?: (row: ProfileChange) => void;
        /** «Mostra il grafico» under a change of a distribution (87 B3, «Ultime variazioni»): the reader of its steps,
         *  for the chart's «Area». Without it, no chart under the rows. */
        mapSteps?: (key: string) => Promise<ProfileStep[]>;
    }

    let {rows, voices, total, page, pageSize, sources = {}, showVoice = false, busy = false, storageKey, onforget, oncorrect, onpage, chosenId = null, onchoose, mapSteps}: Props = $props();

    /** The changes whose chart is open under their row. */
    let charts = $state<Record<number, boolean>>({});
    /** A change of a distribution with something to compare: its chart can open under the row. */
    function charted(row: ProfileChange): boolean {
        return !!mapSteps && voices[row.key]?.shape === 'map' && mapHasChart(row.has_previous ? row.previous : null, row.value);
    }

    /** Bumped when the countries' names and the sectors' emoji arrive: a map's lines name them. */
    let countriesVersion = $state(0);
    $effect(() => {
        void Promise.allSettled([ensureCountriesLoaded($currentLanguage), ensureSectorsLoaded()]).then(() => (countriesVersion += 1));
    });

    const context: ProfileFormatContext = $derived.by(() => {
        void countriesVersion;
        const translate = $t;
        return {translate: (key: string) => translate(key), locale: uiLocale(), countryName: (iso3: string) => getCountryInfo(iso3).name};
    });

    function sourceName(code: string): string {
        return profileSourceName(code, (key) => $t(key), sources);
    }

    /** «Prima», «Dopo» and the note, the values as a table writes them (DF-8h-2): compact, lined up with `alignTo`. */
    function parts(change: ProfileChange, alignTo?: number) {
        const format: ProfileFormatContext = {...context, mode: 'table', alignTo};
        return changeParts(change, voices[change.key], {
            translate: (key, values) => $t(key, {values}),
            format: (voice, value) => formatProfileValue(voice, value, format),
            day: (iso) => formatProfileDay(iso, format.locale),
            source: sourceName,
            mapEntry: (voice, key, percent) => mapEntryLine(voice, key, percent, format.translate, format.locale),
        });
    }

    function author(change: ProfileChange): string {
        // The note says «before the profile»; the «Chi» cell says who: the system (81 U26a).
        if (change.source === 'legacy') return $t('assets.profile.changes.who.system');
        if (change.source !== 'user') return sourceName(change.source);
        return text(change.user_name) ?? $t('assets.profile.changes.who.deletedUser');
    }

    /** The table's own width decides (0 before it is drawn); until then, a phone (below 640 px) is one column: the values
     *  over the day, the voice and who wrote it (the mock's shot 14). */
    let width = $state(0);
    const phoneQuery = new MediaQuery('(max-width: 639px)');
    let phone = $derived(phoneQuery.current);
    const least = $derived(rows.some((row) => voices[row.key]?.shape === 'text' && [row.value, row.previous].some((side) => typeof side === 'string' && side.length > LONG_TEXT)) ? TEXT_LEAST : VALUE_LEAST);
    /** What is left for each of the two values: they share it, so every column stays in sight («Chi» included).
     *  `tableLayout="auto"`: a fixed table would ignore the least widths. */
    const valueWidth = $derived(Math.floor((width - FRAME_WIDTH - WHEN_WIDTH - WHO_WIDTH - (showVoice ? VOICE_WIDTH : 0)) / 2));
    const compact = $derived(width > 0 ? valueWidth < least : phone);

    /** DF-8h-2: the whole value of one side of a change, when the table shows it compact; null otherwise. */
    function sideCopy(row: ProfileChange, side: 'before' | 'after'): string | null {
        const voice = voices[row.key];
        if (!voice || (side === 'before' && !row.has_previous)) return null;
        return profileValueCopy(voice, side === 'before' ? row.previous : row.value, context);
    }

    /** DF-8h-4b: the decimal text one side of a change lines up in its column (a number or an amount). */
    function sideAlign(row: ProfileChange, side: 'before' | 'after'): string | null {
        const voice = voices[row.key];
        if (!voice || (side === 'before' && !row.has_previous)) return null;
        return profileAlignText(voice, side === 'before' ? row.previous : row.value);
    }

    function whatCell(row: ProfileChange, ctx?: CellContext) {
        const detail = compact
            ? {when: formatProfileDay(row.read_on, context.locale), voice: showVoice ? $t(`assets.profile.voices.${row.key}`) : undefined, voiceKey: row.key, source: row.source, name: author(row), avatarUrl: text(row.user_avatar_url), icon: sources[row.source]?.icon ?? null}
            : null;
        const chart = charted(row) ? {open: !!charts[row.id], toggle: () => (charts = {...charts, [row.id]: !charts[row.id]})} : null;
        return {type: 'custom' as const, component: ProfileChangeWhat, props: {...parts(row, ctx?.fractionDigits), changeId: row.id, compact: detail, chart, beforeCopy: sideCopy(row, 'before'), afterCopy: sideCopy(row, 'after')}};
    }

    const columns: ColumnDef<ProfileChange>[] = $derived.by(() => {
        if (compact) return [{id: 'what', header: () => $t('assets.profile.changes.columns.what'), type: 'text', sortable: false, filterable: false, minWidth: 220, cell: whatCell}];
        const value = {minWidth: Math.max(valueWidth, least)};
        const list: ColumnDef<ProfileChange>[] = [{id: 'when', header: () => $t('assets.profile.changes.columns.when'), type: 'text', sortable: false, filterable: false, width: WHEN_WIDTH, minWidth: WHEN_WIDTH, cell: (row) => formatProfileDay(row.read_on, context.locale)}];
        if (showVoice) {
            list.push({
                id: 'voice',
                header: () => $t('assets.profile.changes.columns.voice'),
                type: 'text',
                sortable: false,
                filterable: false,
                width: VOICE_WIDTH,
                minWidth: VOICE_WIDTH,
                cell: (row) => ({type: 'custom', component: ProfileVoiceLabel, props: {voiceKey: row.key, label: $t(`assets.profile.voices.${row.key}`)}}),
            });
        }
        list.push(
            {
                id: 'before',
                header: () => $t('assets.profile.changes.columns.before'),
                type: 'text',
                sortable: false,
                filterable: false,
                ...value,
                alignDecimals: (row) => sideAlign(row, 'before'),
                cell: (row, ctx) => ({type: 'custom', component: ProfileChangeBefore, props: {before: parts(row, ctx?.fractionDigits).before, changeId: row.id, copyText: sideCopy(row, 'before')}}),
            },
            {id: 'after', header: () => $t('assets.profile.changes.columns.after'), type: 'text', sortable: false, filterable: false, ...value, alignDecimals: (row) => sideAlign(row, 'after'), cell: whatCell},
        );
        list.push({
            id: 'who',
            header: () => $t('assets.profile.changes.columns.who'),
            type: 'text',
            sortable: false,
            filterable: false,
            width: WHO_WIDTH,
            minWidth: WHO_WIDTH,
            cell: (row) => ({type: 'custom', component: ProfileChangeWho, props: {changeId: row.id, source: row.source, name: author(row), avatarUrl: text(row.user_avatar_url), icon: sources[row.source]?.icon ?? null}}),
        });
        return list;
    });

    /** The ids the confirmation is asking about; null when it is closed. */
    let asking = $state<number[] | null>(null);
    let forgetting = $state(false);
    /** Bumped after a forget: the table is drawn again, its selection empty. */
    let drawn = $state(0);

    const rowActions: RowAction<ProfileChange>[] = $derived([
        ...(oncorrect
            ? [
                  {
                      id: 'correct',
                      icon: Pencil,
                      label: () => $t('assets.profile.changes.correct'),
                      testid: (row: ProfileChange) => `profile-change-correct-${row.id}`,
                      onClick: (row: ProfileChange) => oncorrect(row),
                  },
              ]
            : []),
        {
            id: 'forget',
            icon: Trash2,
            label: () => $t('assets.profile.changes.forget'),
            variant: 'danger',
            testid: (row: ProfileChange) => `profile-change-forget-${row.id}`,
            onClick: (row: ProfileChange) => {
                asking = [row.id];
            },
        },
    ]);
    /** The selection panel's action: «Dimentica» on the rows chosen, with their number (77 SEL-D). */
    const bulkActions: BulkAction<ProfileChange>[] = [
        {
            id: 'forget',
            icon: Trash2,
            variant: 'danger',
            label: () => $t('assets.profile.changes.forget'),
            onClick: (chosen) => {
                asking = chosen.map((row) => row.id);
            },
        },
    ];

    // Another page: the rows chosen on this one are dropped, so «Dimentica» never reaches rows no longer shown
    let shownPage = -1;
    $effect(() => {
        const current = page;
        if (shownPage !== -1 && current !== shownPage) drawn += 1;
        shownPage = current;
    });

    async function confirm(): Promise<void> {
        const ids = asking ?? [];
        asking = null;
        if (!ids.length) return;
        forgetting = true;
        try {
            await onforget(ids);
        } finally {
            forgetting = false;
            drawn += 1;
        }
    }

    /** The server's page of changes, as each answer says it (CF-2); nothing read yet: the rows themselves.
     *  One page has no pager: the balloon floats, and on a phone it would only cover the rows and the head. */
    const size = $derived(pageSize || rows.length || 1);
    const from = $derived(total === 0 ? 0 : page * size + 1);
    const to = $derived(Math.min(total, page * size + rows.length));
    const last = $derived(Math.max(0, Math.ceil(total / size) - 1));
</script>

<div bind:clientWidth={width} class="flex flex-col gap-2 text-lf-primary" data-testid="profile-changes-table" data-layout={compact ? 'compact' : 'columns'} data-chosen={chosenId ?? ''} data-busy={busy || forgetting ? 'true' : 'false'} aria-busy={busy || forgetting}>
    {#snippet pager(docked: boolean)}
        <!-- The table's balloon on the server's pages; its range on stable handles. -->
        <div class="contents" data-testid="profile-changes-pager" data-from={from} data-to={to} data-total={total} data-page={page}>
            <DataTablePagination pageIndex={page} pageSize={size} totalItems={total} pageSizeOptions={[size]} {docked} onPageChange={(next) => !busy && onpage(next)} onPageSizeChange={() => {}} />
        </div>
    {/snippet}
    {#snippet chartUnder(row: ProfileChange)}
        <div class="px-2 py-3">
            <ProfileMapChart voice={voices[row.key]} previous={row.has_previous ? row.previous : null} value={row.value} day={row.read_on} steps={() => (mapSteps ? mapSteps(row.key) : Promise.resolve([]))} testId="profile-map-chart-{row.id}" />
        </div>
    {/snippet}
    {#key drawn}
        <DataTable
            data={rows}
            {columns}
            getRowId={(row) => String(row.id)}
            {storageKey}
            tableLayout="auto"
            selectionMode="multi"
            {rowActions}
            {bulkActions}
            selectionPanel={true}
            onRowClick={onchoose}
            focusableRows={!!onchoose}
            rowDetail={mapSteps ? {open: (row) => charted(row) && !!charts[row.id], content: chartUnder} : undefined}
            getRowClass={(row) => (row.id === chosenId ? 'profile-change-chosen' : '')}
            pager={total > size ? pager : undefined}
            enableSorting={false}
            enableColumnFilters={false}
            enableColumnVisibility={false}
            enablePagination={false}
            isLoading={busy}
            emptyMessage={$t('assets.profile.changes.empty')}
        />
    {/key}
</div>

<ConfirmModal
    open={asking !== null}
    title={$t('assets.profile.changes.confirmTitle')}
    message={$t('assets.profile.changes.confirmMessage', {values: {count: asking?.length ?? 0}})}
    confirmText={$t('assets.profile.changes.forgetSelected', {values: {count: asking?.length ?? 0}})}
    danger
    testId="profile-changes-confirm"
    onConfirm={confirm}
    onCancel={() => (asking = null)}
/>

<style>
    /* The row the chart shows (87 B3): the table's own row tint, so the fixed cells take it too; a row chosen for
       «Dimentica» or highlighted keeps its own. */
    :global(tr.profile-change-chosen:not(.selected):not(.highlighted)) {
        --dt-row-tint: var(--lf-selected) !important;
    }

    /* On that tint the muted text falls under 4.5:1 (design system, rule 5): a muted caption turns secondary, as the
       table does in its own tinted rows. */
    :global(tr.profile-change-chosen .text-lf-muted) {
        color: var(--lf-text-secondary);
    }
</style>
