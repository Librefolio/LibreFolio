<!--
  R10.9: where the backend time of one item went, as one stacked bar beside the shared «Backend
  timings» box. The segments are the leaf phases of `ToolItemMetrics`, in the order they run;
  `execution_ms` contains startup and the worker phases, so it is not a segment. What the total holds
  beyond the leaves is «not attributed». A phase the backend did not observe (`null`) is left out,
  never drawn as 0. Durations only: no amount is shown here.
  R11.9: pointing at a segment highlights its legend entry, and the other way round (pointer
  events, so a press on a touch screen does it too; focus inside an entry, its explaining label, counts as well).
  The legend already says everything in text: the highlight only links the two. The bar and its
  linked legend are the shared `LinkedStackedBar`, which the Files page's space bar uses too.
-->
<script lang="ts">
    import {ChartBarStacked} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import type {ToolItemMetrics} from '$lib/features/tools/contracts';
    import {HINT} from '../ui';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import LinkedStackedBar from '$lib/components/ui/display/LinkedStackedBar.svelte';
    import {getPlannerProfile, domId, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        metrics: ToolItemMetrics;
    }

    let {metrics}: Props = $props();

    const KEY = 'tools.pacAllocator.planner.result.timing';

    /* colour: closest role, to review: the phases are a categorical series, one hue each (sky, violet, emerald, amber, rose, teal): left as palette classes
       until the categorical roles come; they are no states (a rose «Output validation» is not a danger). Only the neutral slate «Queue wait» moved to bg-lf-muted. */
    const LEAVES = [
        {key: 'queue_wait_ms', label: 'tools.metrics.queueWait', fallback: 'Queue wait', colour: 'bg-lf-muted'},
        {key: 'startup_ms', label: 'tools.metrics.startup', fallback: 'Worker startup', colour: 'bg-sky-500 dark:bg-sky-400'},
        {key: 'input_validation_ms', label: 'tools.metrics.inputValidation', fallback: 'Input validation', colour: 'bg-violet-500 dark:bg-violet-400'},
        {key: 'compute_ms', label: 'tools.metrics.compute', fallback: 'Compute', colour: 'bg-emerald-500 dark:bg-emerald-400'},
        {key: 'serialization_ms', label: 'tools.metrics.serialization', fallback: 'Output serialization', colour: 'bg-amber-500 dark:bg-amber-400'},
        {key: 'output_validation_ms', label: 'tools.metrics.outputValidation', fallback: 'Output validation', colour: 'bg-rose-500 dark:bg-rose-400'},
        {key: 'cleanup_ms', label: 'tools.metrics.cleanup', fallback: 'Cleanup', colour: 'bg-teal-500 dark:bg-teal-400'},
    ] as const satisfies readonly {key: keyof ToolItemMetrics; label: string; fallback: string; colour: string}[];

    interface Segment {
        id: string;
        label: string;
        ms: number;
        /** Fraction of the bar: of the total, or of the phase sum when the phases exceed it. */
        share: number;
        colour: string;
        help: string | null;
    }

    function measured(value: unknown): value is number {
        return typeof value === 'number' && Number.isFinite(value) && value > 0;
    }

    const total = $derived(measured(metrics.total_ms) ? metrics.total_ms : null);

    const segments = $derived.by((): Segment[] => {
        if (total === null) return [];
        const leaves = LEAVES.flatMap((leaf) => {
            const ms = metrics[leaf.key];
            return measured(ms) ? [{id: leaf.key, label: $t(leaf.label, {default: leaf.fallback}), ms, colour: leaf.colour, help: null}] : [];
        });
        const sum = leaves.reduce((acc, leaf) => acc + leaf.ms, 0);
        const rest = Math.max(0, total - sum);
        const all =
            rest > 0
                ? [
                      ...leaves,
                      {
                          id: 'unattributed',
                          label: $t(`${KEY}.unattributed`, {default: 'Not attributed'}),
                          ms: rest,
                          colour: 'bg-lf-neutral',
                          help: $t(`${KEY}.unattributedHelp`, {default: 'Time inside the total that no phase measures: loading the tool, preparing it, handing over the result.'}),
                      },
                  ]
                : leaves;
        // Integer milliseconds measured separately can add up to a little more than the total.
        const scale = Math.max(total, sum);
        return all.map((segment) => ({...segment, share: segment.ms / scale}));
    });

    const formats = $derived({
        ms: new Intl.NumberFormat(uiLocale(), {maximumFractionDigits: 0}),
        share: new Intl.NumberFormat(uiLocale(), {style: 'percent', maximumFractionDigits: 1}),
    });

    const TEST_IDS = {
        bar: testId('timing-bar', profile),
        segment: () => testId('timing-segment', profile),
        legend: testId('timing-legend', profile),
        item: () => testId('timing-item', profile),
    };

    /** The shared bar's segments: the share of the bar and the fill, with the phase's own fields kept. */
    const barSegments = $derived(segments.map((segment) => ({...segment, percent: segment.share * 100, fill: segment.colour})));

    function duration(ms: number): string {
        return $t('tools.metrics.milliseconds', {default: '{value} ms', values: {value: formats.ms.format(ms)}});
    }
</script>

{#if total !== null && segments.length > 0}
    <section class="min-w-0 rounded-xl border border-lf-subtle bg-lf-card p-4 text-lf-primary" aria-labelledby={domId('timing-title', profile)} data-testid={testId('timing', profile)}>
        <h4 id={domId('timing-title', profile)} class="flex items-center gap-2 text-sm font-semibold">
            <ChartBarStacked size={16} aria-hidden="true" class="shrink-0" />
            {$t(`${KEY}.title`, {default: 'Where the time went'})}
        </h4>
        <p class="mt-2 {HINT}">
            {$t(`${KEY}.hint`, {
                default: 'One colour per phase, in the order they run, over the item total ({total}). Phases not measured, or under 1 ms, are left out.',
                values: {total: duration(total)},
            })}
        </p>
        <!-- The separators are the bar's `divide-*`, in the card's colour: a segment carries only its fill, a legacy phase
             colour or the unattributed role, so no segment mixes the two (G3). -->
        <LinkedStackedBar
            segments={barSegments}
            barClass="mt-3 flex h-4 w-full divide-x divide-lf-card overflow-hidden rounded-full bg-lf-panel"
            legendClass="mt-3 grid grid-cols-1 gap-x-3 gap-y-1 sm:grid-cols-2 lg:grid-cols-3"
            itemClass="min-w-0 rounded-md px-1.5 py-1 text-xs"
            dotClass="h-2.5 w-2.5 rounded-sm"
            activeItemClass="bg-lf-panel"
            minSegmentPx={3}
            testIds={TEST_IDS}
        >
            {#snippet row(segment)}
                <span class="flex min-w-0 flex-1 items-center gap-1 text-lf-secondary">
                    <span class="min-w-0 break-words"
                        >{#if segment.help}<ExplainLabel text={segment.label} help={segment.help} testId={testId('timing-help', profile)} />{:else}{segment.label}{/if}</span
                    >
                </span>
                <span class="shrink-0 tabular-nums text-lf-primary">{duration(segment.ms)} · {formats.share.format(segment.share)}</span>
            {/snippet}
        </LinkedStackedBar>
    </section>
{/if}
