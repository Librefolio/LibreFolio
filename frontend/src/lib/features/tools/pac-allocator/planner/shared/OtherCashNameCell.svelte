<!--
  The name cell of «All the cash» in the targets table (release 1.5, PN-CASSA-G): a coins icon, the name and, under it,
  that it takes any Broker and currency. In the PAC the ⓘ says which money its target counts.
-->
<script lang="ts">
    import {Coins} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import MarqueeName from '$lib/components/ui/display/MarqueeName.svelte';
    import {getPlannerProfile, testId} from '../profile';
    import {HINT, ICON_BUBBLE} from '../ui';
    import HelpTip from './HelpTip.svelte';
    import NowLine, {type NowLineContent} from './NowLine.svelte';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        label: string;
        help?: string | null;
        /** «Now» under the name, in the targets table while its column is hidden (G5-1 of project 67). */
        now?: NowLineContent | null;
    }

    let {label, help = null, now = null}: Props = $props();
</script>

<span class="flex min-w-0 items-center gap-2" data-testid={testId('target-other-cash', profile)}>
    <span class={ICON_BUBBLE} style="width: 24px; height: 24px;"><Coins size={13} aria-hidden="true" /></span>
    <span class="flex min-w-0 flex-col">
        <span class="flex min-w-0 items-center gap-1">
            <MarqueeName text={label} />
            {#if help}<HelpTip {label} {help} testid={testId('target-other-cash-help', profile)} />{/if}
        </span>
        <span class="{HINT} whitespace-normal">{$t('tools.portfolioRebalancer.planner.targets.otherCashAny')}</span>
        {#if now}<NowLine {now} />{/if}
    </span>
</span>
