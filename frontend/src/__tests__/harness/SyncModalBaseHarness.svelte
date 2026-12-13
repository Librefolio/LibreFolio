<!--
  SyncModalBaseHarness — test-only host for SyncModalBase (Vitest + jsdom).

  SyncModalBase takes `sections: SyncSection[]`, and a section carries a
  `resultRow: Snippet<[SyncResult, boolean]>`. A snippet cannot be written in a
  `.ts` spec without `createRawSnippet`, whose `render()` returns a one-shot HTML
  string and needs a manual `setup()` effect to track updates — precisely the
  state changes (a row going failed → ok on retry) these tests exist to observe.
  A real `{#snippet}` is reactive by construction, so the harness is a Svelte
  file rather than a helper in the spec.

  It publishes the same handles as the three production specializations
  (`sync-result-row` + `data-row-id`/`data-status`, `sync-retry-row`), so a spec
  reads the base and its wrappers the same way. The extra `data-syncing` mirrors
  the second snippet argument, which is otherwise invisible from outside, and
  `data-message` carries the row's message — the sentence the base writes when it
  turns a rejected call into failed rows — so a spec can check its language
  without rendering the production row.

  `existingIds` is handed through untouched, absent when the spec leaves it out:
  which targets already hold stored data in the range is the wrappers' input to
  the base (C-66), and the base's overwrite warning is read from it.

  Lives under `src/__tests__/`, which `vitest.config.ts` excludes from coverage:
  the harness must never inflate the numbers it exists to improve.
-->
<script lang="ts">
    import SyncModalBase from '$lib/components/ui/modals/SyncModalBase.svelte';
    import type {SyncResult, SyncSection} from '$lib/utils/sync/syncHelpers';

    /** A section without its snippet — the harness supplies the only one it has. */
    interface HarnessSection {
        id: string;
        targetIds: string[];
        doSyncFn: (targetIds: string[]) => Promise<SyncResult[]>;
        /** Defaults to a non-translated marker so a spec never reads a catalogue. */
        title?: string;
        countLabel?: string;
        /** The targets that already hold stored data in the range (C-66). */
        existingIds?: string[];
        manualCount?: number;
    }

    interface Props {
        open?: boolean;
        specs: HarnessSection[];
        onsynced?: () => void;
        onclose?: () => void;
        dateStart?: string;
        dateEnd?: string;
        /** Why starting is off (the base's `startBlockedReason`, 81 U35). */
        startBlockedReason?: string | null;
        /** The work of the caller's own section under the sync (the base's `belowCount`, 87 B7); with it, a marker section is drawn. */
        belowCount?: number;
        /** Started with the sync (the base's `onstart`, 87 B7). */
        onstart?: () => void;
    }

    let {open = $bindable(true), specs, onsynced = () => {}, onclose = () => {}, dateStart = '2024-01-01', dateEnd = '2024-01-31', startBlockedReason = null, belowCount, onstart}: Props = $props();

    let base: SyncModalBase | undefined = $state(undefined);

    let sections: SyncSection[] = $derived(
        specs.map((s) => ({
            id: s.id,
            title: s.title ?? `title:${s.id}`,
            countLabel: s.countLabel ?? `unit:${s.id}`,
            targetIds: s.targetIds,
            ...(s.existingIds !== undefined ? {existingIds: s.existingIds} : {}),
            ...(s.manualCount !== undefined ? {manualCount: s.manualCount} : {}),
            doSyncFn: s.doSyncFn,
            resultRow: row,
        })),
    );
</script>

<SyncModalBase bind:open bind:this={base} {dateEnd} {dateStart} description="harness description" {onclose} {onsynced} {sections} {startBlockedReason} {belowCount} {onstart} below={belowCount !== undefined ? belowSection : undefined} testId="harness-sync-modal" title="harness title"></SyncModalBase>

{#snippet belowSection()}
    <div data-testid="harness-below"></div>
{/snippet}

{#snippet row(item: SyncResult, syncing: boolean)}
    <div data-changed={item.points_changed} data-fetched={item.points_fetched} data-message={item.message ?? ''} data-row-id={item.id} data-status={item.status} data-syncing={syncing ? 'true' : 'false'} data-testid="sync-result-row">
        <button data-testid="sync-retry-row" onclick={() => base?.handleRetrySingle(item.id)} type="button">retry</button>
    </div>
{/snippet}
