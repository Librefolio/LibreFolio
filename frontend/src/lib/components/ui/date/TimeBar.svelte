<!--
  TimeBar: moves whatever the page shows through a list of dates. ▶/⏸, a slider, ticks, the date under the head, a jump
  to the last date. It knows nothing about what the dates measure.

  - `position` is an index into `dates`, fractional between two of them: a chart slides its points with it. Fully right is
    the exact last index. Left unset, the head is on the last date.
  - ▶ crosses the whole list in about 16 seconds, whatever its length; a hand on the bar stops it.
  - With the system's «reduce motion» the head only takes whole instants: what it moves jumps instead of sliding.
  - `marks` are events drawn on their date, each with its help (the system Tooltip).
  - `moving` is true while ▶ runs or a hand holds the slider: a page may hold its order still until time stops.

  A position is a place on screen, not a figure computed from the data: the whole bar is interaction in real time.
-->
<script lang="ts">
    import {onDestroy, untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Pause, Play, SkipForward} from 'lucide-svelte';
    import {Button} from '$lib/components/ui/button';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {todayIso} from '$lib/utils/dateOnly';
    import {prefersReducedMotion} from '$lib/utils/reducedMotion';
    import {clampPosition, playPosition, positionOfDate, stepPosition, timeMonthLabel, timeTicks, TIME_BAR_PLAY_MS, type TimeBarMark} from './timeBarPosition';

    interface Props {
        /** The instants, `YYYY-MM-DD`, ascending. */
        dates: readonly string[];
        position?: number;
        onchange?: (position: number) => void;
        marks?: readonly TimeBarMark[];
        testId?: string;
        /** Time is moving: ▶ runs, or a hand holds the slider. Read it, do not write it. */
        moving?: boolean;
    }

    let {dates, position = $bindable(), onchange, marks = [], testId = 'time-bar', moving = $bindable()}: Props = $props();

    let count = $derived(dates.length);
    let current = $derived(clampPosition(position, count));
    let day = $derived(dates[Math.round(current)] ?? '');
    let atEnd = $derived(current >= count - 1);
    /** The list ends today: its last date is «today», otherwise only the last one. */
    let endsToday = $derived(dates[count - 1] === todayIso());
    let endLabel = $derived(endsToday ? $t('common.today') : $t('common.lastDate'));
    let dateText = $derived(day ? formatDay(day, uiLocale()) : '');
    let ticks = $derived(timeTicks(dates));
    let placedMarks = $derived(
        marks.flatMap((mark) => {
            const at = positionOfDate(dates, mark.date);
            return at === null ? [] : [{...mark, left: percentAt(at)}];
        }),
    );

    function percentAt(index: number): string {
        return `${count > 1 ? (index / (count - 1)) * 100 : 0}%`;
    }

    /** Where the head is drawn: any position, or a whole instant when the system asks for less motion. */
    function drawn(at: number): number {
        return prefersReducedMotion() ? Math.round(at) : at;
    }

    function move(next: number): void {
        const clamped = clampPosition(next, count);
        if (clamped === current) return;
        position = clamped;
        onchange?.(clamped);
    }

    // ▶ keeps its own head: with whole instants on screen, the small steps of each frame would otherwise be lost.
    let playing = $state(false);
    /** A pointer holds the slider. */
    let held = $state(false);
    let frame = 0;
    let lastFrameAt: number | null = null;
    let playHead = 0;

    function stop(): void {
        playing = false;
        cancelAnimationFrame(frame);
    }

    function tick(now: number): void {
        if (!playing) return;
        // Somebody else moved the head (the page set `position`): go on from there.
        if (current !== drawn(playHead)) playHead = current;
        const elapsed = lastFrameAt === null ? 0 : now - lastFrameAt;
        lastFrameAt = now;
        playHead = playPosition(playHead, elapsed, count, TIME_BAR_PLAY_MS);
        move(drawn(playHead));
        if (playHead >= count - 1) {
            stop();
            return;
        }
        frame = requestAnimationFrame(tick);
    }

    function togglePlay(): void {
        if (playing) {
            stop();
            return;
        }
        if (atEnd) move(0);
        playHead = current;
        lastFrameAt = null;
        playing = true;
        frame = requestAnimationFrame(tick);
    }

    function hand(next: number): void {
        stop();
        move(next);
    }

    const KEYS: Record<string, (at: number) => number> = {
        ArrowLeft: (at) => stepPosition(at, -1, count),
        ArrowDown: (at) => stepPosition(at, -1, count),
        ArrowRight: (at) => stepPosition(at, 1, count),
        ArrowUp: (at) => stepPosition(at, 1, count),
        Home: () => 0,
        End: () => count - 1,
    };

    function onKeydown(event: KeyboardEvent): void {
        const target = KEYS[event.key];
        if (!target) return;
        // The native step of a slider with `step="any"` is a hair: an arrow moves one instant.
        event.preventDefault();
        hand(target(current));
    }

    // Another list of dates under a running ▶ would make it run over instants it did not start on.
    let listKey = $derived(`${count}|${dates[0]}|${dates[count - 1]}`);
    $effect(() => {
        void listKey;
        untrack(stop);
    });

    onDestroy(stop);

    $effect(() => {
        moving = playing || held;
    });

    function release(): void {
        held = false;
    }
</script>

{#if count > 0}
    <div class="@container text-lf-primary" data-testid={testId} data-position={current} data-date={day} data-playing={playing} data-moving={playing || held}>
        <div class="flex flex-wrap items-start gap-x-2.5 gap-y-1">
            <Button display="icon" icon={playing ? Pause : Play} label={playing ? $t('common.pause') : $t('common.play')} disabled={count < 2} data-testid="{testId}-play" onclick={togglePlay} />

            <!-- Narrow: the slider takes the whole line under ▶, the date and the jump. -->
            <div class="order-3 w-full min-w-0 @md:order-none @md:w-auto @md:flex-1">
                <div class="relative">
                    <div class="pointer-events-none absolute inset-x-2 top-0 z-10 h-0">
                        {#each placedMarks as mark (mark.id)}
                            <span class="pointer-events-auto absolute -top-2 -translate-x-1/2" style:left={mark.left} data-testid="{testId}-mark-{mark.id}">
                                <Tooltip text={mark.text} label={mark.label}>
                                    <span class="block p-1" aria-hidden="true"><span class="block h-2 w-2 rotate-45 rounded-[1px] bg-lf-warning"></span></span>
                                </Tooltip>
                            </span>
                        {/each}
                    </div>
                    <input
                        type="range"
                        class="h-6 w-full cursor-pointer accent-lf-checked focus-visible:outline-lf-focus disabled:cursor-default"
                        min="0"
                        max={count - 1}
                        step={prefersReducedMotion() ? 1 : 'any'}
                        value={current}
                        disabled={count < 2}
                        aria-label={$t('common.date')}
                        aria-valuetext={dateText}
                        data-testid="{testId}-slider"
                        oninput={(event) => hand(drawn(Number(event.currentTarget.value)))}
                        onpointerdown={() => (held = true)}
                        onpointerup={release}
                        onpointercancel={release}
                        onlostpointercapture={release}
                        onchange={release}
                        onkeydown={onKeydown}
                    />
                </div>
                <div class="relative mx-2 h-4 text-xs text-lf-muted" aria-hidden="true">
                    {#each ticks as tick (tick.date)}
                        <span class="absolute -translate-x-1/2 whitespace-nowrap {tick.narrow ? '' : '@max-md:hidden'}" style:left={percentAt(tick.index)} data-testid="{testId}-tick" data-narrow={tick.narrow}>{timeMonthLabel(tick.date, uiLocale())}</span>
                    {/each}
                </div>
            </div>

            <div class="flex flex-1 items-center justify-between gap-2 @md:min-w-28 @md:flex-none @md:flex-col @md:items-end @md:gap-1">
                <span class="text-sm font-semibold tabular-nums" data-testid="{testId}-date">{atEnd && endsToday ? `${$t('common.today')} · ${dateText}` : dateText}</span>
                <Button size="xs" icon={SkipForward} label={endLabel} disabled={atEnd} data-testid="{testId}-today" onclick={() => hand(count - 1)} />
            </div>
        </div>
    </div>
{/if}
