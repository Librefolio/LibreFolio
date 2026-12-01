<!--
  TweenedValue — Smoothly animates between numeric values.

  Renders a formatted number that tweens from old → new value using
  svelte/motion's tweened store. Never disappears or "pops" — the number
  smoothly transitions between states.

  Props:
  - value: The target numeric value
  - format: Formatter function (value → display string). Default: 2 decimal places, in the interface locale.
  - duration: Animation duration in ms (default: 900); 0 with `prefers-reduced-motion`, where the value jumps
  - loading: When true, shows a skeleton pulse instead of the value
  - class: Additional CSS classes for the value element

  Usage:
    <TweenedValue value={navAmount} format={(v) => formatMoney('EUR', v)} />
    <TweenedValue value={percentValue} format={(v) => formatPercent(v)} duration={800} />

  A value counts up from 0 when it first appears. A page that already knows its figures — served
  from the cache, or kept from an earlier load — calls `setTweenHydration(isHydrated)` during its
  init: every TweenedValue below it that mounts while `isHydrated()` is true starts at its value,
  and still tweens from old to new on later changes (page cache, phase 1).

  Pattern: Svelte 5 Runes, no popup effect.
-->
<script module lang="ts">
    import {setContext} from 'svelte';

    /** Context key of the hydration getter set by `setTweenHydration`. */
    export const TWEEN_HYDRATION_CONTEXT = Symbol('librefolio.tweenHydration');

    /** Call during a component's init: the TweenedValues below it start at their value while `isHydrated()` is true. */
    export function setTweenHydration(isHydrated: () => boolean): void {
        setContext(TWEEN_HYDRATION_CONTEXT, isHydrated);
    }
</script>

<script lang="ts">
    import {getContext, untrack} from 'svelte';
    import {tweened} from 'svelte/motion';
    import {cubicOut} from 'svelte/easing';
    import {formatFixed} from '$lib/utils/core/formatFixed';
    import {prefersReducedMotion} from '$lib/utils/reducedMotion';

    interface Props {
        /** Target numeric value to animate to */
        value: number;
        /** Format function: converts tweened number to display string */
        format?: (value: number) => string;
        /** Animation duration in milliseconds */
        duration?: number;
        /** Show skeleton placeholder instead of value */
        loading?: boolean;
        /** Additional CSS classes */
        class?: string;
    }

    let {value, format = (v: number) => formatFixed(v, 2), duration = 900, loading = false, class: className = ''}: Props = $props();

    const isHydrated = getContext<(() => boolean) | undefined>(TWEEN_HYDRATION_CONTEXT);
    const displayValue = tweened(isHydrated?.() === true ? untrack(() => value) : 0, {duration: 900, easing: cubicOut});

    $effect(() => {
        displayValue.set(value, {duration: prefersReducedMotion() ? 0 : duration});
    });
</script>

{#if loading}
    <span class="inline-block h-6 w-20 bg-lf-neutral rounded animate-pulse align-middle"></span>
{:else}
    <span class={className}>{format($displayValue)}</span>
{/if}
