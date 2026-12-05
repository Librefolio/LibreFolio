<!--
  The small «?» next to a field's `<label for>` (rule R3), or a sign with no words of its own (R4): its explanation
  opens in a tooltip on hover, tap or focus. The name is «About {label}» (`common.aboutLabel`); the explanation is the
  description (`describedBy`), never the name (67 BTN-1). A text that explains itself is an `ExplainLabel` (R1).
  With `math`, the tooltip typesets the inline LaTeX ($…$) and keeps the line breaks; consecutive lines that start with
  «• » become a bulleted list. `spoken` then gives the same explanation in words for the description.
-->
<script lang="ts">
    import {CircleHelp} from 'lucide-svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {describedBy} from '$lib/components/ui/feedback/describedBy';
    import {t} from '$lib/i18n';
    import {HELP_BUTTON} from '../ui';
    import {tipHtml} from './tipHtml';

    interface Props {
        label: string;
        help: string;
        math?: boolean;
        spoken?: string;
        testid?: string;
    }

    let {label, help, math = false, spoken, testid}: Props = $props();

    const html = $derived(math ? tipHtml(help) : '');
</script>

<Tooltip text={help} {html} {math} position="top" maxWidth="320px" interactiveChild>
    <button type="button" aria-label={$t('common.aboutLabel', {values: {label}})} class={HELP_BUTTON} data-testid={testid} use:describedBy={spoken ?? help}><CircleHelp size={13} aria-hidden="true" /></button>
</Tooltip>
