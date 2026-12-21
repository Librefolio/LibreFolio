<!--
    ProgressBar — the one progress bar: a native <progress> on the colour roles.

    With no `value` it is indeterminate and moves as `indeterminate` says: `slide`, a segment that runs along the track (still when
    motion is reduced), or `pulse`, a still segment that fades. The caller gives the height in `class`; the colour is `tone`.
    A caller that draws one figure and announces another (a wait drawn in milliseconds, told in seconds) passes `aria-value*`.
-->
<script lang="ts">
    import type {HTMLProgressAttributes} from 'svelte/elements';

    interface Props extends Omit<HTMLProgressAttributes, 'value' | 'max' | 'class'> {
        /** The accessible name. */
        label: string;
        value?: number | null;
        max?: number;
        indeterminate?: 'slide' | 'pulse';
        tone?: 'checked' | 'ai';
        /** Height and place, never a colour. */
        class?: string;
    }

    let {label, value = null, max = 100, indeterminate = 'slide', tone = 'checked', class: className = 'h-2', ...rest}: Props = $props();

    const measured = $derived(value !== null);

    // Written by hand: a `value` set by the template stays on the element when it goes away, and a `<progress>` that still has
    // the attribute is not indeterminate.
    function drawValue(element: HTMLProgressElement): void {
        if (value === null) element.removeAttribute('value');
        else element.value = value;
    }
</script>

<progress class="block w-full overflow-hidden rounded-full bg-lf-neutral {className}" {max} aria-label={label} aria-valuemin={0} aria-valuemax={measured ? max : undefined} aria-valuenow={value ?? undefined} data-tone={tone} data-indeterminate={indeterminate} {...rest} {@attach drawValue}></progress>

<style>
    progress {
        appearance: none;
        border: 0;
        --progress-fill: var(--lf-checked);
    }
    progress[data-tone='ai'] {
        --progress-fill: var(--lf-ai);
    }

    /* The two engines name the parts differently, and one unknown selector drops its whole rule: never group them. */
    progress::-webkit-progress-bar {
        background: transparent;
    }
    progress::-webkit-progress-value {
        background: var(--progress-fill);
        border-radius: 9999px;
        transition: inline-size 300ms cubic-bezier(0.4, 0, 0.2, 1);
    }
    progress::-moz-progress-bar {
        background: var(--progress-fill);
        border-radius: 9999px;
    }

    /* Without a value: a segment. `!important` beats the width Chromium writes on the fill itself. */
    progress:indeterminate::-webkit-progress-value {
        transition: none;
    }
    progress[data-indeterminate='slide']:indeterminate::-webkit-progress-value {
        inline-size: 40% !important;
    }
    progress[data-indeterminate='slide']:indeterminate::-moz-progress-bar {
        width: 40%;
    }
    progress[data-indeterminate='pulse']:indeterminate::-webkit-progress-value {
        inline-size: calc(100% / 3) !important;
        animation: progress-pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
    }
    progress[data-indeterminate='pulse']:indeterminate::-moz-progress-bar {
        width: calc(100% / 3);
        animation: progress-pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
    }

    @media (prefers-reduced-motion: no-preference) {
        progress[data-indeterminate='slide']:indeterminate::-webkit-progress-value {
            animation: progress-slide 1.4s ease-in-out infinite;
        }
        progress[data-indeterminate='slide']:indeterminate::-moz-progress-bar {
            animation: progress-slide 1.4s ease-in-out infinite;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        progress::-webkit-progress-value {
            transition: none;
        }
    }

    @keyframes progress-slide {
        from {
            transform: translateX(-100%);
        }
        to {
            transform: translateX(250%);
        }
    }
    @keyframes progress-pulse {
        50% {
            opacity: 0.5;
        }
    }
</style>
