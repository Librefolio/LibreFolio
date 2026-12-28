<!--
  RiskQuestionBadges — a question's main figures in the menu of the Risk tab (release 1.5, TJ-F8b). Two are always there; the
  third shows only where the three stand on one line, decided on the widths measured in this row. The one that does not fit
  stays laid out, out of sight and out of the accessible name, so it is measured again when the row or a figure changes.
  Not controls: the tap is the row's.
-->
<script lang="ts">
    import {badgesInRow, type QuestionBadge} from './riskLevelNav';

    interface Props {
        badges: QuestionBadge[];
        testId: string;
    }

    let {badges, testId}: Props = $props();

    let rowRef = $state<HTMLElement | null>(null);
    let count = $state(2);

    $effect(() => {
        const row = rowRef;
        if (!row) return;
        void badges.length;
        const pills = [...row.children] as HTMLElement[];
        const measure = (): void => {
            const gap = Number.parseFloat(getComputedStyle(row).columnGap) || 0;
            count = badgesInRow(
                pills.map((pill) => pill.getBoundingClientRect().width),
                gap,
                row.getBoundingClientRect().width,
            );
        };
        measure();
        const resized = new ResizeObserver(measure);
        for (const element of [row, ...pills]) resized.observe(element);
        return () => resized.disconnect();
    });
</script>

<span bind:this={rowRef} class="relative flex gap-1.5 {count > 2 ? 'flex-nowrap' : 'flex-wrap'}" data-testid={testId} data-badges={Math.min(count, badges.length)}>
    {#each badges as badge, index (badge.id)}
        {@const shown = index < 2 || index < count}
        <span
            class="inline-flex shrink-0 items-baseline gap-1 rounded-full px-2 py-0.5 text-xs whitespace-nowrap {badge.tone} {shown ? '' : 'invisible absolute top-0 left-0'}"
            aria-hidden={shown ? undefined : 'true'}
            data-testid="risk-level-nav-badge-{badge.id}"
            data-shown={shown}
            data-measured={badge.measured}
        >
            {badge.label}
            <span class="font-bold tabular-nums" data-testid="risk-level-nav-badge-{badge.id}-value">{badge.text}</span>
        </span>
    {/each}
</span>
