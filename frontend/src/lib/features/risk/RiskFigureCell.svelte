<!--
  RiskFigureCell — a measured figure of the risk/return table that moves to its new value (D-24, developer, 25/11/2026).

  The figure starts at its value: a table that is drawn, sorted or paged never counts up from zero. It moves only when
  the answer to a new question changes the figure **of the same row** — a new risk-free rate — from the old value to the
  new one, as the Dashboard's figures do after «Aggiorna». The table reuses its cells by position, rows and columns, so
  a cell that is handed another figure (a sort, a page, a hidden or moved column) jumps to it instead of travelling from
  the previous one. Its own tween, not `TweenedValue`, for that key. With `prefers-reduced-motion` the figure jumps too.
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {cubicOut} from 'svelte/easing';
    import {tweened} from 'svelte/motion';

    import {prefersReducedMotion} from '$lib/utils/reducedMotion';

    interface Props {
        value: number;
        format: (value: number) => string;
        /** The row and the column of the figure: another one (a sort, a page, a hidden or moved column) is a jump, never a movement. */
        figureKey: string;
        testId: string;
        class?: string;
    }

    let {value, format, figureKey, testId, class: className = ''}: Props = $props();

    const DURATION = 700;
    const shown = tweened(
        untrack(() => value),
        {easing: cubicOut},
    );
    let lastFigure = untrack(() => figureKey);

    $effect(() => {
        const sameFigure = figureKey === lastFigure;
        lastFigure = figureKey;
        void shown.set(value, {duration: sameFigure && !prefersReducedMotion() ? DURATION : 0});
    });
</script>

<span class={className} data-testid={testId} data-measured="true">{format($shown)}</span>
