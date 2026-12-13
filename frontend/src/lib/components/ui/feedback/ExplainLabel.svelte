<!--
  ExplainLabel — a text that explains (85 BTN-9, rule R1; consultant C20–C22).

  The label itself is the trigger, in place of an ⓘ beside it: a dotted line under the text (the sign of `KpiMetricBar`),
  never in a table head. It is a button that only explains (`pressable` with `explainOnly`):
  - a resting mouse opens the explanation, a click pins it, a second click closes it;
  - a tap opens and closes it at the release, never at `touchstart`; a finger that moves more than 10 px opens nothing;
  - Enter and Space open and close it; Escape closes it; one Tab stop, the one the ⓘ had;
  - a long press does the secondary action, when there is one: the guide (`guideHref`), which also ends the bubble
    with «Guide ↗» and opens with Shift+Enter.

  Screen reader: the name is the text (or `name`, for a symbol), the explanation is the description.
  The bubble opens with the name as its first line only when the name is not all in view (C21): a symbol always, a
  truncated text when it is cut (measured at opening), a text in view never.
-->
<script lang="ts">
    import '$lib/components/ui/button/button.css';
    import {pressable, type TipPosition} from '$lib/components/ui/button/pressable.svelte';
    import {_} from '$lib/i18n';

    interface Props {
        /** The visible text; the accessible name too, unless `name` is given. */
        text: string;
        /** The explanation: the bubble's text and the description for a screen reader. */
        help: string;
        /** Inline `$…$` LaTeX in `help`. */
        math?: boolean;
        /** The accessible name when the visible text is a symbol or a figure («12↓»): the word, «Downloaded: 12» (C21).
         *  The bubble then always opens with it as its first line. */
        name?: string;
        /** One line, cut with an ellipsis (`block truncate`): for a label in a narrow cell or a legend. Without it the text
         *  wraps, and the dotted line follows every line. */
        truncate?: boolean;
        /** A guide page: «Guide ↗» at the end of the bubble; the long press and Shift+Enter open it. */
        guideHref?: string;
        tipPosition?: TipPosition;
        /** Extra classes on the button (size, weight, colour of the text). */
        class?: string;
        testId?: string;
    }

    let {text, help, math = false, name = '', truncate = false, guideHref = '', tipPosition = 'top', class: className = '', testId = ''}: Props = $props();

    /** The name is in view: a text not cut. A symbol never is (its word is `name`). */
    function wordVisible(element: HTMLElement): boolean {
        if (name) return false;
        if (!truncate) return true;
        const shown = element.querySelector<HTMLElement>('[data-explain-text]');
        return !shown || shown.scrollWidth <= shown.clientWidth + 1;
    }

    function openGuide() {
        window.open(guideHref, '_blank', 'noopener,noreferrer');
    }
</script>

<button
    type="button"
    class="lf-btn lf-btn-dense relative max-w-full min-w-0 cursor-help rounded-sm text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lf-focus {truncate ? 'block' : 'inline'} {className}"
    aria-label={name || undefined}
    data-testid={testId || undefined}
    use:pressable={{
        label: name || text,
        help,
        math,
        explainOnly: true,
        wordVisible,
        tipPosition,
        guide: guideHref ? {href: guideHref, label: $_('common.guide')} : undefined,
        onlongpress: guideHref ? openGuide : undefined,
    }}
>
    <span class="border-b border-dotted border-lf-input {truncate ? 'block truncate min-w-0' : ''}" data-explain-text>{text}</span>
</button>
