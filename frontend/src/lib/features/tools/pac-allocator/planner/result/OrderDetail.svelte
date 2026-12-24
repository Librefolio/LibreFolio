<script lang="ts">
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import OriginBadge from '../shared/OriginBadge.svelte';
    import PlannerDialog from '../shared/PlannerDialog.svelte';
    import {formatExactFxRate, formatExactMoneyPlain, formatExactPricePlain, formatPlannerMoneyPlain, formatPlannerTimestamp, type CurrencyDigits} from '../format';
    import type {PlannerAnyOrderRow, PlannerConversion, PlannerExactPrice} from '../types';
    import {NOTICE} from '../ui';
    import {signTone} from '$lib/theme/toneClasses';

    import {conversionsFor, exactSign, gainName, TAX_OFFSET_CURRENCIES_KEY, type PlannerProvenanceRow, type PlanLookup, type ResultNames} from './model';
    import {economicQuantityText, instructionStepText, instructionText, priceText, ratePercentText, routeCapText, routeMinimumText} from './text';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();
    const PLANNER_KEY = 'tools.pacAllocator.planner';

    interface Props {
        /** A purchase, or a sale of the Rebalancer (PN-F4b of release 1.5): each has its own figures below the prices. */
        order: PlannerAnyOrderRow | null;
        conversions: readonly PlannerConversion[];
        names: ResultNames;
        lookup: PlanLookup;
        digits: CurrencyDigits;
        onclose: () => void;
    }

    let {order, conversions, names, lookup, digits, onclose}: Props = $props();

    const KEY = 'tools.pacAllocator.planner.result.detail';
    const R = 'tools.portfolioRebalancer.planner.result';
    let showProvenance = $state(false);

    const buy = $derived(order && order.kind !== 'sell' ? order : null);
    const sale = $derived(order && order.kind === 'sell' ? order : null);
    const gain = $derived(sale ? (exactSign(sale.realized_gain.value) ?? 0) : 0);
    const route = $derived(order ? lookup.route(order.route_id) : null);
    const quote = $derived(order ? lookup.quote(order.asset_id) : null);
    const quoteOrigin = $derived(quote ? lookup.provenance(quote.provenance_id) : null);
    /** R4.9: the conversions crediting the cash this order pays from; they may pay for other orders too. */
    const related = $derived(buy ? conversionsFor(conversions, buy) : []);
    const provenance = $derived(order ? order.provenance_ids.map((id) => lookup.provenance(id)).filter((row): row is PlannerProvenanceRow => row !== null) : []);
    const assetLabel = $derived(order ? [names.ticker(order.asset_id), names.asset(order.asset_id)].filter((part) => part).join(' ') : '');
    const title = $derived(
        order ? $t(`${KEY}.title`, {default: 'Order {sequence} · {asset} · {broker} · {currency}', values: {sequence: order.sequence, asset: assetLabel, broker: names.broker(order.broker_id), currency: order.kind === 'sell' ? order.gross_credit.currency : order.cash_debit.currency}}) : '',
    );

    /** The price an order is charged at, with the margin its route sets: below the quote for a sale. */
    const pricedText = (price: PlannerExactPrice) => (route ? $t(`${KEY}.chargeWithMargin`, {default: '{price} · margin {margin}', values: {price: formatExactPricePlain(price, digits), margin: ratePercentText(route.execution_margin_rate)}}) : formatExactPricePlain(price, digits));
    const money = (value: {amount: string; currency: string}) => formatPlannerMoneyPlain(value.amount, value.currency, {digits});

    function provenanceLabel(row: PlannerProvenanceRow): string {
        if (row.kind === 'manual') return row.label;
        return row.source_label ?? $t(`${PLANNER_KEY}.result.domains.${row.domain}`, {default: row.domain});
    }

    function provenanceWhen(row: PlannerProvenanceRow): string {
        return formatPlannerTimestamp(row.kind === 'manual' ? row.entered_at : row.captured_at);
    }

    $effect(() => {
        if (!order) showProvenance = false;
    });
</script>

<PlannerDialog open={order !== null} {title} testid={testId('order-detail', profile)} {onclose} maxWidth="3xl">
    {#if order}
        <dl class="grid grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-[auto_1fr_auto_1fr]" data-testid={testId('order-detail-facts', profile)} data-kind={sale ? 'sell' : 'buy'}>
            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.instruction`, {default: 'Instruction'})}</dt>
            <dd data-testid={testId('order-detail-instruction', profile)}>{[instructionText(order, $t, digits), instructionStepText(order, $t, digits)].join(' · ')}</dd>
            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.economicQuantity`, {default: 'Economic quantity'})}</dt>
            <dd>
                {economicQuantityText(order.economic_quantity, $t)}
            </dd>

            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.sourcePrice`, {default: 'Source price'})}</dt>
            <dd class="flex flex-wrap items-center gap-2 tabular-nums sm:col-span-3">
                <span>{priceText(order.source_price, $t, digits)}</span>
                {#if quoteOrigin}
                    <OriginBadge origin={quoteOrigin.kind === 'manual' ? 'manual' : 'copied'} />
                {/if}
            </dd>

            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.midPrice`, {default: 'Mid price'})}</dt>
            <dd class="tabular-nums">{formatExactPricePlain(order.mid_price, digits)}</dd>
            {#if order.kind === 'sell'}
                <dt class="font-medium text-lf-secondary">{$t(`${R}.detail.sellPrice`)}</dt>
                <dd class="tabular-nums">{pricedText(order.sell_price)}</dd>
            {:else}
                <dt class="font-medium text-lf-secondary">{$t(`${KEY}.chargePrice`, {default: 'Charge price'})}</dt>
                <dd class="tabular-nums">{pricedText(order.charge_price)}</dd>
            {/if}

            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.midValue`, {default: 'Mid value'})}</dt>
            <dd class="tabular-nums">{formatExactMoneyPlain(order.mid_value, {digits})}</dd>
            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.marginCost`, {default: 'Margin cost'})}</dt>
            <dd class="tabular-nums">{formatExactMoneyPlain(order.execution_margin_cost, {digits})}</dd>

            {#if sale}
                <!-- Facts, not a sum: the cost and the gain are in the valuation currency, the rest in the order's. -->
                <dt class="font-medium text-lf-secondary">{$t(`${R}.detail.grossCredit`)}</dt>
                <dd class="tabular-nums" data-testid={testId('order-detail-gross', profile)}>{money(sale.gross_credit)}</dd>
                <dt class="font-medium text-lf-secondary">{$t(`${KEY}.fee`, {default: 'Fee'})}</dt>
                <dd class="tabular-nums" data-testid={testId('order-detail-sale-fee', profile)}>{money(sale.fee)}</dd>
                <dt class="font-medium text-lf-secondary">{$t(`${R}.detail.costBasis`)}</dt>
                <dd class="tabular-nums" data-testid={testId('order-detail-cost-basis', profile)}>{formatExactMoneyPlain(sale.cost_basis, {digits})}</dd>
                <dt class="font-medium text-lf-secondary"><ExplainLabel text={$t(`${R}.plan.gain`)} help={$t(`${R}.plan.gainHelp`)} /></dt>
                <dd class="tabular-nums {signTone(gain, 'headline')}" data-testid={testId('order-detail-gain', profile)} data-gain={gainName(sale.realized_gain)}>{formatExactMoneyPlain(sale.realized_gain, {digits, signed: true})}</dd>
                <dt class="font-medium text-lf-secondary">{$t(`${R}.kpi.foreignWithholding`)}</dt>
                <dd class="tabular-nums" data-testid={testId('order-detail-withholding', profile)}>{money(sale.foreign_withholding_tax)}</dd>
                <dt class="font-medium text-lf-secondary">{$t(`${R}.plan.tax`)}</dt>
                <dd class="tabular-nums" data-testid={testId('order-detail-tax', profile)} data-handling={sale.tax_handling}>
                    {sale.tax_handling === 'withheld' ? $t(`${R}.detail.taxWithheld`, {values: {amount: money(sale.tax)}}) : $t(`${R}.detail.taxReserved`, {values: {amount: money(sale.tax)}})}
                </dd>
                <dt class="font-medium text-lf-secondary">{$t(`${R}.detail.netCredit`)}</dt>
                <dd class="tabular-nums" data-testid={testId('order-detail-net', profile)}>{money(sale.net_credit)}</dd>
                <dt class="font-medium text-lf-secondary">{$t(`${R}.detail.reason`)}</dt>
                <dd data-testid={testId('order-detail-reason', profile)} data-reason={sale.reason}>{sale.reason === 'loss_offset' ? $t(`${R}.detail.reasonOffset`) : $t(`${R}.detail.reasonRebalancing`)}</dd>
            {:else if buy}
                <dt class="font-medium text-lf-secondary">{$t(`${KEY}.cashDebit`, {default: 'Cash debit'})}</dt>
                <dd class="tabular-nums">{money(buy.cash_debit)}</dd>
                <dt class="font-medium text-lf-secondary">{$t(`${KEY}.fee`, {default: 'Fee'})}</dt>
                <dd class="tabular-nums">{money(buy.fee)}</dd>
            {/if}

            {#each related as action (action.conversion_id)}
                <dt class="font-medium text-lf-secondary">{$t(`${KEY}.conversion`, {default: 'Conversion'})}</dt>
                <dd data-testid={testId('order-detail-conversion', profile)} data-mode={action.mode}>
                    {#if action.sequence !== null}
                        {$t(`${KEY}.conversionAction`, {
                            default: 'action {sequence} · {source} → {destination} · 1 {source} = {rate} {destination} effective',
                            values: {sequence: action.sequence, source: action.effective_rate.source_currency, destination: action.effective_rate.destination_currency, rate: formatExactFxRate(action.effective_rate.value)},
                        })}
                    {:else}
                        {$t(`${KEY}.conversionAuto`, {
                            default: 'by the Broker when you buy · {source} → {destination} · 1 {source} = {rate} {destination} effective',
                            values: {source: action.effective_rate.source_currency, destination: action.effective_rate.destination_currency, rate: formatExactFxRate(action.effective_rate.value)},
                        })}
                    {/if}
                </dd>
                <dt class="font-medium text-lf-secondary">{$t(`${KEY}.spreadLossConversion`, {default: 'Spread loss (whole conversion)'})}</dt>
                <dd class="tabular-nums">{formatExactMoneyPlain(action.spread_loss, {digits})}</dd>
            {/each}

            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.route`, {default: 'Route'})}</dt>
            <dd data-testid={testId('order-detail-route', profile)}>
                {#if !route}
                    —
                {:else if route.cap.kind === 'none'}
                    {$t(`${KEY}.routeFactsNoCap`, {default: 'priority {priority} · no cap', values: {priority: route.priority}})}
                {:else}
                    {$t(`${KEY}.routeFacts`, {default: 'priority {priority} · cap {cap}', values: {priority: route.priority, cap: routeCapText(route.cap, $t, digits)}})}
                {/if}
            </dd>
            <dt class="font-medium text-lf-secondary">{$t(`${KEY}.minimums`, {default: 'Minimums'})}</dt>
            <dd data-testid={testId('order-detail-minimums', profile)}>
                {#if !route}
                    —
                {:else if route.minimum_if_active.kind === 'none'}
                    {$t(`${PLANNER_KEY}.result.text.none`, {default: 'none'})}
                {:else}
                    {$t(`${KEY}.minimumFacts`, {
                        default: 'if active {ifActive}',
                        values: {ifActive: routeMinimumText(route.minimum_if_active, $t, digits)},
                    })}
                {/if}
            </dd>
        </dl>
        {#if sale?.explanation_keys.includes(TAX_OFFSET_CURRENCIES_KEY)}
            <p class={NOTICE.info} data-testid={testId('order-detail-currencies-note', profile)}>{$t(`${R}.plan.taxCurrenciesNote`)}</p>
        {/if}

        <div class="space-y-2 border-t border-lf-subtle pt-3">
            <Button
                variant="link"
                label={showProvenance ? $t(`${KEY}.hideProvenance`, {default: 'Hide provenance'}) : $t(`${KEY}.showProvenance`, {default: 'Show provenance ({count})', values: {count: provenance.length}})}
                expanded={showProvenance}
                data-testid={testId('order-detail-provenance-toggle', profile)}
                onclick={() => (showProvenance = !showProvenance)}
            />
            {#if showProvenance}
                <ul class="space-y-1" data-testid={testId('order-detail-provenance', profile)}>
                    {#each provenance as row (row.provenance_id)}
                        <li class="flex flex-wrap items-center gap-2" data-provenance={row.provenance_id}>
                            <OriginBadge origin={row.kind === 'manual' ? 'manual' : 'copied'} when={provenanceWhen(row)} />
                            <span>{provenanceLabel(row)}</span>
                        </li>
                    {/each}
                </ul>
            {/if}
        </div>
    {/if}
    {#snippet footer()}
        <Button label={$t('common.close', {default: 'Close'})} data-testid={testId('order-detail-done', profile)} onclick={onclose} />
    {/snippet}
</PlannerDialog>
