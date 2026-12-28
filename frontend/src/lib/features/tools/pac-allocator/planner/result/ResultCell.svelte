<script lang="ts" module>
    import type {DraftAsset, DraftBroker} from '../draft.svelte';
    import type {CurrencyDigits} from '../format';
    import type {PlannerExactMoney, PlannerExactNumber, PlannerExactPrice, PlannerNumberAvailability, PlannerObjectiveUnit, PlannerAnyOrderRow} from '../types';

    /**
     * R9.8: one cell of the result tables. The table picks the column, this component draws it,
     * so every amount is formatted inside a template and follows the privacy switch.
     */
    export type ResultCellContent =
        | {type: 'broker'; brokerId: string; label: string; broker: DraftBroker | null; currency?: string | null; testid?: string}
        | {type: 'contribution'; label: string; currency: string | null}
        | {type: 'otherCash'; label: string; testid?: string}
        | {type: 'asset'; assetId: string; label: string; asset: DraftAsset | null; sequence?: number; orderId?: string; testid?: string; attrs?: Record<string, string>}
        | {type: 'weight'; value: PlannerExactNumber | PlannerNumberAvailability}
        | {type: 'bars'; target: PlannerExactNumber; final: PlannerExactNumber | PlannerNumberAvailability; scale: number}
        | {type: 'money'; amount: string | null; currency: string; digits: CurrencyDigits; signed?: boolean; testid?: string}
        | {type: 'exactMoney'; money: PlannerExactMoney; digits: CurrencyDigits; signed?: boolean; /** A gain or a loss: its sign colours it. */ tone?: boolean; testid?: string}
        | {type: 'price'; price: PlannerExactPrice; digits: CurrencyDigits}
        | {type: 'instruction'; order: PlannerAnyOrderRow; digits: CurrencyDigits; autoConversion?: boolean; offset?: boolean}
        | {type: 'label'; text: string; sequence?: number; /** A name that explains itself (R1): its sentence, and the test id of that trigger. */ help?: string; helpTestid?: string; testid?: string; attrs?: Record<string, string>}
        | {type: 'solver'; value: string | null; unit: PlannerObjectiveUnit; digits?: CurrencyDigits; testid?: string};
</script>

<script lang="ts">
    import MoneyText from '../shared/MoneyText.svelte';
    import {t} from '$lib/i18n';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import {Coins, PiggyBank} from 'lucide-svelte';
    import AssetNameCell from '../shared/AssetNameCell.svelte';
    import CurrencyCode from '../shared/CurrencyCode.svelte';
    import MarqueeName from '$lib/components/ui/display/MarqueeName.svelte';
    import PlannerBrokerIcon from '../shared/PlannerBrokerIcon.svelte';
    import {exactMoneyCopyText, formatExactMoneyPlain, formatExactPercent, formatPlannerMoneyPlain, solverNumberCopyText} from '../format';
    import {BADGE, ICON_BUBBLE, STEP_NUMBER} from '../ui';
    import {signTone} from '$lib/theme/toneClasses';
    import {exactSign, UNAVAILABLE_FALLBACKS, weightWidth} from './model';
    import {instructionText, priceText, solverText} from './text';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        cell: ResultCellContent;
    }

    let {cell}: Props = $props();

    const KEY = 'tools.pacAllocator.planner.result';
    const TRACK = 'block h-2 w-full overflow-hidden rounded-full bg-lf-panel';
</script>

{#if cell.type === 'broker'}
    <span class="flex min-w-0 items-center gap-2" data-testid={cell.testid} data-broker={cell.brokerId} data-currency={cell.currency ?? undefined}>
        <PlannerBrokerIcon broker={cell.broker} size={24} />
        <MarqueeName text={cell.label} />
        {#if cell.currency}<CurrencyCode code={cell.currency} />{/if}
    </span>
{:else if cell.type === 'contribution'}
    <span class="flex min-w-0 items-center gap-2">
        <span class={ICON_BUBBLE} style="width: 24px; height: 24px;"><PiggyBank class="h-3.5 w-3.5" aria-hidden="true" /></span>
        <MarqueeName text={cell.label} />
        {#if cell.currency}<CurrencyCode code={cell.currency} />{/if}
    </span>
{:else if cell.type === 'otherCash'}
    <span class="flex min-w-0 items-center gap-2" data-testid={cell.testid} data-kind="other_cash">
        <span class={ICON_BUBBLE} style="width: 24px; height: 24px;"><Coins class="h-3.5 w-3.5" aria-hidden="true" /></span>
        <MarqueeName text={cell.label} />
    </span>
{:else if cell.type === 'asset'}
    <span class="flex min-w-0 items-center gap-2" data-testid={cell.testid} data-asset={cell.assetId} data-order={cell.orderId} {...cell.attrs ?? {}}>
        {#if cell.sequence != null}<span class={STEP_NUMBER}>{cell.sequence}</span>{/if}
        <AssetNameCell label={cell.label} iconUrl={cell.asset?.iconUrl ?? null} assetType={cell.asset?.assetClass ? cell.asset.assetClass.toUpperCase() : null} />
    </span>
{:else if cell.type === 'weight'}
    {@const value = cell.value}
    <span class="tabular-nums">
        {#if value.kind === 'unavailable'}
            {@const reason = $t(`${KEY}.unavailable.${value.reason}`, {default: UNAVAILABLE_FALLBACKS[value.reason]})}
            <span title={reason}>—</span>
            <span class="sr-only">{reason}</span>
        {:else if value.kind === 'available'}
            {formatExactPercent(value.value)}
        {:else}
            {formatExactPercent(value)}
        {/if}
    </span>
{:else if cell.type === 'bars'}
    <span class="flex w-full min-w-24 flex-col gap-1" aria-hidden="true">
        <span class={TRACK}><span class="block h-full rounded-full bg-lf-secondary" style="width: {weightWidth(cell.target, cell.scale)}"></span></span>
        <!-- colour: closest role, to review: the «after the plan» bar fill was the brand green as a data colour; bg-lf-checked, alt bg-lf-action (as the AssetTable legend) -->
        <span class={TRACK}><span class="block h-full rounded-full bg-lf-checked" style="width: {weightWidth(cell.final, cell.scale)}"></span></span>
    </span>
{:else if cell.type === 'money'}
    <span class="tabular-nums" data-testid={cell.testid}><MoneyText text={formatPlannerMoneyPlain(cell.amount, cell.currency, {digits: cell.digits, signed: cell.signed})} currency={cell.currency} /></span>
{:else if cell.type === 'exactMoney'}
    <span class="tabular-nums {cell.tone ? signTone(exactSign(cell.money.value) ?? 0, 'portfolio') : ''}" data-testid={cell.testid} data-copy-text={exactMoneyCopyText(cell.money, {digits: cell.digits, signed: cell.signed}) ?? undefined}
        ><MoneyText text={formatExactMoneyPlain(cell.money, {digits: cell.digits, signed: cell.signed})} currency={cell.money.currency} /></span
    >
{:else if cell.type === 'price'}
    <span class="tabular-nums"><MoneyText text={priceText(cell.price, $t, cell.digits)} currency={cell.price.currency} /></span>
{:else if cell.type === 'instruction'}
    {@const instruction = cell.order.instruction}
    <!-- The sentence wraps where the column is narrow: the table's cells clip a line, and an order must be read whole. -->
    <span class="flex flex-wrap items-center gap-1.5 break-normal whitespace-normal">
        <span class="font-medium text-lf-primary" data-testid={testId('plan-instruction', profile)}><MoneyText text={instructionText(cell.order, $t, cell.digits)} currency={instruction.kind === 'whole_quantity' ? '' : instruction.amount.currency} /></span>
        {#if cell.autoConversion}<span class={BADGE.info} data-testid={testId('plan-order-auto-conversion', profile)}>{$t(`${KEY}.plan.autoConversion`, {default: 'Automatic conversion'})}</span>{/if}
        {#if cell.offset}<span class={BADGE.info} data-testid={testId('plan-order-offset', profile)}>{$t('tools.portfolioRebalancer.planner.result.plan.offset')}</span>{/if}
    </span>
{:else if cell.type === 'label'}
    <span class="flex min-w-0 items-center gap-2" data-testid={cell.testid} {...cell.attrs ?? {}}>
        {#if cell.sequence != null}<span class={STEP_NUMBER}>{cell.sequence}</span>{/if}
        {#if cell.help}<ExplainLabel text={cell.text} help={cell.help} truncate testId={cell.helpTestid} />{:else}<MarqueeName text={cell.text} />{/if}
    </span>
{:else}
    <span class="tabular-nums" data-testid={cell.testid} data-copy-text={solverNumberCopyText(cell.value, cell.unit, cell.digits) ?? undefined}>{solverText(cell.value, cell.unit, $t, cell.digits)}</span>
{/if}
