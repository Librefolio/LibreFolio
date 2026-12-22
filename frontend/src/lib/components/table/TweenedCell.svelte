<!--
  TweenedCell — a figure of a table that moves to its new value (86 ANIM step 2, the developer's decision of 01/12/2026;
  the risk/return table's measured figures too, D-24 of 25/11/2026).

  - It starts at its value: a table that is drawn, sorted or paged never counts up from zero.
  - A new value of the same figure moves from the old one to it (0.7 s). A new `jumpKey` — another currency, another
    figure — jumps: a figure never travels from a value that was not its own.
  - The table decides whether its figures may move: `DataTable` lets them with 50 rows in view at most
    (`setTableMotion`); beyond, or with «reduce motion», they jump. Outside a table they move.
  - `format` draws the number; a new format (the privacy toggle, the language) is drawn at once, with no movement.
  - While it moves, «Copy» takes the figure it is moving to (COPY-TW), never the frame on screen: `data-copy-text`
    carries `format(value)`, masked where the formatter masks.
  - `currency`, for an amount: the number in `.currency-amount`, then the currency of `formatCurrencyCodeHtml` (symbol,
    flag, code), the markup of `CurrencyAmount` — so the rules that hide a repeated flag or code (`COMPACT_MONEY`) apply.

  The rows of `DataTable` are keyed by their id and the cells by their column, so the cell stays with its figure when the
  rows are sorted, filtered or paged, or a column is hidden or moved.

  Usage, as a `custom` cell: `{type: 'custom', component: TweenedCell, props: {value, format, jumpKey, class}}`.
-->
<script module lang="ts">
    import {setContext} from 'svelte';

    /** Context key of the getter that says whether the figures of a table may move now. */
    export const TABLE_MOTION_CONTEXT = Symbol('librefolio.tableMotion');

    /** The most rows in view whose figures move: about 400 animations at once (86 ANIM, decision of 01/12/2026). */
    export const TABLE_MOTION_MAX_ROWS = 50;

    /** Call during a table's init: the TweenedCells below it move only while `allowed()` is true. */
    export function setTableMotion(allowed: () => boolean): void {
        setContext(TABLE_MOTION_CONTEXT, allowed);
    }
</script>

<script lang="ts">
    import {getContext, untrack} from 'svelte';
    import {cubicOut} from 'svelte/easing';
    import {tweened} from 'svelte/motion';
    import {prefersReducedMotion} from '$lib/utils/reducedMotion';
    import {formatCurrencyCodeHtml} from '$lib/utils/currency/currencyFormat';

    interface Props {
        value: number;
        /** Draws the number: the tweened value in, the text out (masked where the formatter masks). */
        format: (value: number) => string;
        /** Another key is another figure (a currency changed): the cell jumps to it instead of moving. */
        jumpKey?: string;
        /** An amount's currency: drawn after the number as `CurrencyAmount` draws it. `format` then draws the number alone. */
        currency?: string;
        /**
         * The whole value, for «Copy cell» and «Copy row» (DF-8h-0): `format` rounds the figure, so what is on screen
         * never has every digit. On the number's span; null or absent leaves the copy to what `format` draws — the
         * caller gives null while privacy masks the figure (`compactAmountCopyText`).
         */
        copyText?: string | null;
        class?: string;
        testId?: string;
        /** `data-*` of the number's span, for the caller's own contract (the risk table's `data-measured`). */
        attributes?: Record<`data-${string}`, string>;
    }

    let {value, format, jumpKey = '', currency, copyText = null, class: className = '', testId, attributes}: Props = $props();

    const DURATION = 700;
    const tableAllows = getContext<(() => boolean) | undefined>(TABLE_MOTION_CONTEXT);
    const shown = tweened(
        untrack(() => value),
        {easing: cubicOut},
    );
    let lastKey = untrack(() => jumpKey);

    $effect(() => {
        const sameFigure = jumpKey === lastKey;
        lastKey = jumpKey;
        const moves = sameFigure && (tableAllows?.() ?? true) && !prefersReducedMotion();
        void shown.set(value, {duration: moves ? DURATION : 0});
    });

    // Two steps, so the end value is formatted once per movement and not at every frame.
    const moving = $derived($shown !== value);
    const copied = $derived(copyText ?? (moving ? format(value) : undefined));
</script>

<span {...attributes} class={className} data-testid={testId} data-copy-text={currency ? undefined : copied}
    >{#if currency}<span class="currency-amount" data-copy-text={copied}>{format($shown)}</span> {@html formatCurrencyCodeHtml(currency)}{:else}{format($shown)}{/if}</span
>
