<!--
  What each Broker can buy: one zone per operative Broker, with one card per Asset in the user's
  order. Clicking an Asset allows or excludes it on that Broker (green = the plan may propose buying
  it there); an allowed Asset shows its limits, each explained by its own «?». A field shows only
  when it can change the plan: the priority chooses between Brokers, so it needs the Asset allowed
  on more than one (or a value already set, which would otherwise act unseen). The limits carry no
  currency of their own: the card and the row already name the order currency.
  An allowed Asset priced in a currency the Broker has no order mode in has no limits to set: its
  card says what is missing and offers the two ways out, adding that mode (the Broker editor opens
  with the block already in place, written only on «Apply») or excluding the Asset on that Broker.

  The Rebalancer (F3b of project 67): a card has two switches, «Buy» and «Sell», «Sell» only where the scenario has a
  position to sell (on by default), with the sale's minimum and maximum. Both strategies show them; under «Invest only»
  a line says «Sell» counts with «Invest and sell». Margin and priority belong to the route, for both sides. A Broker's
  «Allow all» and «Exclude all» act on both sides too.
-->
<script lang="ts">
    import {CheckCheck, Plus, Square} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import AssetIcon from '$lib/features/assets/AssetIcon.svelte';
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import Switch from '$lib/components/ui/input/Switch.svelte';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {exposureCategoryLabel} from '../categoryLabels.svelte';
    import {canonicalInput, decimalSign} from '$lib/utils/core/exactDecimal';
    import type {DraftAsset, DraftMode, DraftRoute, PlannerDraft} from '../draft.svelte';
    import {cldrCurrencyStep} from '../format';
    import {modeFeeText, modeIncrementText, modeKindText, modeUnitText} from '../modeText';
    import {CARD, HINT, HINT_ON_TINT, HOLD, INPUT, INPUT_ADORNMENT, LABEL_ROW, NOTICE, TOGGLE_CARD, TOGGLE_OFF, TOGGLE_ON} from '../ui';
    import CurrencyCode from '../shared/CurrencyCode.svelte';
    import HelpTip from '../shared/HelpTip.svelte';
    import PlannerBrokerIcon from '../shared/PlannerBrokerIcon.svelte';
    import BrokerEditor from './BrokerEditor.svelte';
    import {getPlannerProfile, testId} from '../profile';
    import {isCurrencyCode} from '$lib/utils/currency/currencyCode';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        draft: PlannerDraft;
    }

    let {draft}: Props = $props();

    const ids = $props.id();

    /** The Broker editor opened from a route, with the block for the missing currency already added. */
    let editing = $state<{brokerKey: string; currency: string; asset: string} | null>(null);

    function title(asset: DraftAsset | undefined): string {
        if (!asset) return '';
        return [asset.ticker, asset.name].filter((part) => part.trim() !== '').join(' ');
    }

    function typeText(asset: DraftAsset | undefined): string {
        return asset ? exposureCategoryLabel($t, 'asset_type', asset.assetClass) : '';
    }

    /** The price currency a route needs an order mode in, when the Broker has none in it; '' otherwise. */
    function missingCurrency(asset: DraftAsset | undefined, mode: DraftMode | null): string {
        const currency = asset?.price?.currency ?? '';
        return !mode && isCurrencyCode(currency) ? currency : '';
    }

    function unitStep(mode: DraftMode | null): string {
        if (!mode) return '1';
        return mode.kind === 'whole_quantity' ? '1' : cldrCurrencyStep(mode.currency);
    }

    /** The unit inside a limit field: «units» for a quantity mode; none for an amount, whose currency heads the row. */
    function limitUnit(mode: DraftMode | null): string {
        return mode?.kind === 'whole_quantity' ? modeUnitText($t, mode) : '';
    }

    /** The same three facts as the Broker card: order type, increment, purchase fee. */
    function modeLine(mode: DraftMode): string {
        return $t('tools.pacAllocator.planner.route.modeLine', {
            default: '{kind} · Increment: {step} · Purchase fee: {fee}',
            values: {kind: modeKindText($t, mode.kind), step: modeIncrementText($t, mode), fee: modeFeeText($t, mode)},
        });
    }

    /** The plan can use this route: a buy, or a sale it may make. */
    function traded(route: DraftRoute): boolean {
        return route.enabled || draft.sellsOn(route.assetKey, route.brokerKey);
    }

    /** Whether writing both sides of a route would change it: the buy, or the sale of a position. */
    function wouldChange(route: DraftRoute, enabled: boolean): boolean {
        if (route.enabled !== enabled) return true;
        return draft.sellablePosition(route.assetKey, route.brokerKey) !== undefined && draft.sellChosen(route.assetKey, route.brokerKey) !== enabled;
    }

    /** Both sides of a route at once; a sale only where there is a position to sell. */
    function setRoute(route: DraftRoute, enabled: boolean): void {
        route.enabled = enabled;
        const sellable = draft.sellablePosition(route.assetKey, route.brokerKey) !== undefined;
        if (sellable && draft.sellChosen(route.assetKey, route.brokerKey) !== enabled) draft.setSale(route.assetKey, route.brokerKey, {enabled});
    }

    /** «Exclude on this Broker»: neither side. */
    function exclude(route: DraftRoute): void {
        setRoute(route, false);
    }

    /** «Allow all» and «Exclude all» of a Broker (PN, pnf-a): both sides of each of its routes. */
    function setAll(routes: readonly DraftRoute[], enabled: boolean): void {
        for (const route of routes) setRoute(route, enabled);
    }

    /** How many operative Brokers may trade each Asset: the priority only chooses among them. */
    const allowedBrokers = $derived.by(() => {
        const counts = new Map<string, number>();
        for (const route of Object.values(draft.data.routes)) {
            if (traded(route)) counts.set(route.assetKey, (counts.get(route.assetKey) ?? 0) + 1);
        }
        return counts;
    });

    /** Shown with a choice between Brokers, or while it holds a value other than 0 (never an unseen preference). */
    function priorityShown(route: DraftRoute): boolean {
        if ((allowedBrokers.get(route.assetKey) ?? 0) > 1) return true;
        const canonical = canonicalInput(route.priority);
        return canonical === null || decimalSign(canonical) !== 0;
    }
</script>

<div class="space-y-4" data-testid={testId('routing', profile)}>
    {#if draft.orderedAssets.length === 0}
        <p class={NOTICE.info} data-testid={testId('routing-empty', profile)}>{$t('tools.pacAllocator.planner.problems.noAssets', {default: 'Add at least one Asset.'})}</p>
    {:else if draft.operativeBrokers.length === 0}
        <p class={NOTICE.info} data-testid={testId('routing-no-broker', profile)}>{$t('tools.pacAllocator.planner.problems.noOperativeBroker', {default: 'Add at least one Broker on which orders can be proposed.'})}</p>
    {:else}
        {#each draft.operativeBrokers as broker (broker.key)}
            {@const routes = draft.routesOfBroker(broker.key)}
            {@const allowed = routes.filter(traded).length}
            <section class="{CARD} space-y-3" data-testid={testId('routing-broker', profile)} data-broker-key={broker.key}>
                <div class="flex min-w-0 items-start gap-2.5">
                    <PlannerBrokerIcon {broker} size={28} />
                    <div class="min-w-0 flex-1 space-y-0.5">
                        <h4 class="min-w-0 font-semibold text-lf-primary" data-testid={testId('routing-title', profile)}>
                            <span use:scrollOnOverflow class={overflowScrollTextClass} title={broker.name}>{broker.name || '—'}</span>
                        </h4>
                        {#if broker.modes.length === 0}
                            <p class="text-xs text-lf-danger" data-testid={testId('routing-broker-no-mode', profile)}>
                                {$t('tools.pacAllocator.planner.problems.brokerNoMode', {default: 'The Broker has no order mode.'})}
                            </p>
                        {:else}
                            {#each broker.modes as mode (mode.key)}
                                <p class="flex flex-wrap items-center gap-x-1.5 {HINT}" data-testid={testId('routing-broker-mode', profile)} data-currency={mode.currency}>
                                    <CurrencyCode code={mode.currency} />
                                    <span>{modeLine(mode)}</span>
                                </p>
                            {/each}
                        {/if}
                    </div>
                </div>

                <div class="flex flex-wrap items-center gap-2" data-testid={testId('routing-bulk', profile)}>
                    <Button size="sm" compact label={$t('tools.pacAllocator.planner.routing.allowAll', {default: 'Allow all'})} icon={CheckCheck} disabled={!routes.some((route) => wouldChange(route, true))} data-testid={testId('routing-all', profile)} onclick={() => setAll(routes, true)} />
                    <Button size="sm" compact label={$t('tools.pacAllocator.planner.routing.excludeAll', {default: 'Exclude all'})} icon={Square} disabled={!routes.some((route) => wouldChange(route, false))} data-testid={testId('routing-none', profile)} onclick={() => setAll(routes, false)} />
                    <span class="ml-auto {HINT}" data-testid={testId('routing-count', profile)} data-allowed={allowed} data-total={routes.length}>
                        {$t('tools.pacAllocator.planner.routing.allowedCount', {default: '{allowed} of {total} allowed', values: {allowed, total: routes.length}})}
                    </span>
                </div>

                <ul class="space-y-2">
                    {#each routes as route (route.wireId)}
                        {@const asset = draft.asset(route.assetKey)}
                        {@const mode = draft.modeFor(route.assetKey, route.brokerKey)}
                        {@const missing = missingCurrency(asset, mode)}
                        {@const sellable = draft.sellablePosition(route.assetKey, route.brokerKey) !== undefined}
                        {@const selling = draft.sellChosen(route.assetKey, route.brokerKey)}
                        <li
                            class="{TOGGLE_CARD} {route.enabled || selling ? TOGGLE_ON : TOGGLE_OFF}"
                            data-testid={testId('route', profile)}
                            data-asset-key={route.assetKey}
                            data-broker-key={route.brokerKey}
                            data-enabled={route.enabled ? 'true' : 'false'}
                            data-sell={sellable ? (selling ? 'true' : 'false') : undefined}
                            data-ready={mode ? 'true' : 'false'}
                        >
                            {#snippet identity()}
                                <AssetIcon iconUrl={asset?.iconUrl} assetType={asset?.assetClass.toUpperCase()} altText="" size="sm" />
                                <span class="min-w-0 flex-1">
                                    <span class="block min-w-0 font-medium text-lf-primary" data-testid={testId('route-title', profile)}>
                                        <span use:scrollOnOverflow class={overflowScrollTextClass} title={title(asset)}>{title(asset) || '—'}</span>
                                    </span>
                                    {#if typeText(asset) !== ''}<span class="block {route.enabled || selling ? HINT_ON_TINT : HINT}">{typeText(asset)}</span>{/if}
                                </span>
                                {#if mode}<span class="shrink-0 text-xs text-lf-secondary" data-testid={testId('route-currency', profile)}><CurrencyCode code={mode.currency} /></span>{/if}
                            {/snippet}
                            {#if profile.positions}
                                <div class="flex flex-wrap items-center gap-x-4 gap-y-2 p-2">
                                    <div class="flex min-w-[min(100%,14rem)] flex-1 items-center gap-2">{@render identity()}</div>
                                    <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-lf-secondary">
                                        <Switch checked={route.enabled} size="sm" labelledby="{ids}-{route.wireId}-buy" testId={testId('route-enabled', profile)} onchange={(next) => (route.enabled = next)} />
                                        <span id="{ids}-{route.wireId}-buy">{$t('tools.portfolioRebalancer.planner.routing.buy', {default: 'Buy'})}</span>
                                    </label>
                                    {#if sellable}
                                        <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-lf-secondary">
                                            <Switch checked={selling} size="sm" labelledby="{ids}-{route.wireId}-sell" testId={testId('route-sell', profile)} onchange={(next) => draft.setSale(route.assetKey, route.brokerKey, {enabled: next})} />
                                            <span id="{ids}-{route.wireId}-sell">{$t('tools.portfolioRebalancer.planner.routing.sell', {default: 'Sell'})}</span>
                                        </label>
                                    {/if}
                                </div>
                            {:else}
                                <button
                                    type="button"
                                    role="switch"
                                    class="flex w-full cursor-pointer items-center gap-2 p-2 text-left focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-lf-focus"
                                    aria-checked={route.enabled}
                                    data-testid={testId('route-enabled', profile)}
                                    onclick={() => (route.enabled = !route.enabled)}
                                >
                                    {@render identity()}
                                </button>
                            {/if}

                            {#if (route.enabled || draft.sellsOn(route.assetKey, route.brokerKey)) && !mode}
                                {#if missing !== ''}
                                    <div class="mx-2 mb-2 space-y-2 rounded-md border border-lf-warning-line bg-lf-warning-soft p-2.5 text-sm text-lf-warning-on-soft sm:ml-10" data-testid={testId('route-mode-missing', profile)} data-currency={missing}>
                                        <div class="flex flex-wrap items-center gap-x-1">
                                            <span
                                                ><ExplainLabel
                                                    text={$t('tools.pacAllocator.planner.route.modeMissing', {default: '{broker} has no order mode in {currency} yet', values: {broker: broker.name || '—', currency: missing}})}
                                                    help={$t('tools.pacAllocator.planner.route.modeMissingHelp', {
                                                        default:
                                                            'The order mode says how {broker} takes an order in {currency}: by units or by amount, with which increment and which fees. The plan needs it to size the purchase of this Asset, which is priced in {currency}. It is not the conversion: if you pay with another currency, the plan adds the conversion as you set it on the Broker. Add the mode, or exclude the Asset on this Broker.',
                                                        values: {broker: broker.name || '—', currency: missing},
                                                    })}
                                                    testId={testId('route-mode-missing-help', profile)}
                                                /></span
                                            >
                                        </div>
                                        <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
                                            <Button
                                                label={$t('tools.pacAllocator.planner.route.addMode', {default: 'Add {currency} mode', values: {currency: missing}})}
                                                icon={Plus}
                                                data-testid={testId('route-add-mode', profile)}
                                                onclick={() => (editing = {brokerKey: broker.key, currency: missing, asset: title(asset)})}
                                            />
                                            <Button variant="link" label={$t('tools.pacAllocator.planner.route.excludeHere', {default: 'Exclude on {broker}', values: {broker: broker.name || '—'}})} data-testid={testId('route-exclude', profile)} onclick={() => exclude(route)} />
                                        </div>
                                    </div>
                                {/if}
                            {:else if mode && (route.enabled || selling)}
                                {@const unit = limitUnit(mode)}
                                <div class="grid gap-3 px-2 pb-2 sm:grid-cols-2 sm:pl-10 lg:grid-cols-3" data-testid={testId('route-fields', profile)}>
                                    {#if route.enabled}
                                        <div>
                                            <div class={LABEL_ROW}>
                                                <label for="{ids}-{route.wireId}-min-active">{$t('tools.pacAllocator.planner.route.minimumIfActive', {default: 'Minimum purchase'})}</label>
                                                <HelpTip
                                                    label={$t('tools.pacAllocator.planner.route.minimumIfActive', {default: 'Minimum purchase'})}
                                                    help={$t('tools.pacAllocator.planner.route.minimumHelp', {
                                                        default:
                                                            'Applies only if the plan buys on this route: it then buys at least this much. Empty = the Broker increment is enough. Useful when a small purchase would make the fee weigh too much. To oblige a purchase, set a minimum on the Asset’s target.',
                                                    })}
                                                />
                                            </div>
                                            <div class="relative">
                                                <ExactDecimalInput
                                                    {...HOLD}
                                                    id="{ids}-{route.wireId}-min-active"
                                                    bind:value={route.minimumIfActive}
                                                    step={unitStep(mode)}
                                                    placeholder={$t('tools.pacAllocator.planner.route.minimumNone', {default: 'no minimum'})}
                                                    className="{INPUT} {unit === '' ? '' : 'pr-20'}"
                                                    testid={testId('route-minimum-if-active', profile)}
                                                />
                                                {#if unit !== ''}<span class={INPUT_ADORNMENT} aria-hidden="true">{unit}</span>{/if}
                                            </div>
                                        </div>
                                        <div>
                                            <div class={LABEL_ROW}>
                                                <label for="{ids}-{route.wireId}-cap">{$t('tools.pacAllocator.planner.route.cap', {default: 'Maximum purchase'})}</label>
                                                <HelpTip
                                                    label={$t('tools.pacAllocator.planner.route.cap', {default: 'Maximum purchase'})}
                                                    help={$t('tools.pacAllocator.planner.route.capHelp', {
                                                        default: 'The most the plan may buy of this Asset on this Broker. Empty = no limit of its own: the plan never buys more than the cash that can reach this Broker. Fill it to stop purchases here beyond a given size.',
                                                    })}
                                                />
                                            </div>
                                            <div class="relative">
                                                <ExactDecimalInput
                                                    {...HOLD}
                                                    id="{ids}-{route.wireId}-cap"
                                                    bind:value={route.cap}
                                                    step={unitStep(mode)}
                                                    maxIntegerDigits={15}
                                                    placeholder={$t('tools.pacAllocator.planner.route.capNone', {default: 'no limit'})}
                                                    className="{INPUT} {unit === '' ? '' : 'pr-20'}"
                                                    testid={testId('route-cap', profile)}
                                                />
                                                {#if unit !== ''}<span class={INPUT_ADORNMENT} aria-hidden="true">{unit}</span>{/if}
                                            </div>
                                        </div>
                                    {/if}
                                    <div>
                                        <div class={LABEL_ROW}>
                                            <label for="{ids}-{route.wireId}-margin">{$t('tools.pacAllocator.planner.route.margin', {default: 'Price margin'})}</label>
                                            <HelpTip
                                                label={$t('tools.pacAllocator.planner.route.margin', {default: 'Price margin'})}
                                                help={profile.text === 'rebalancer'
                                                    ? $t('tools.portfolioRebalancer.planner.route.marginHelp', {
                                                          default:
                                                              'Each purchase is counted at price × (1 + margin) and each sale at price × (1 − margin), to cover a price that moves before the order. Example: 0.5% on 100 → 100.50 to buy, 99.50 to sell. The difference is a reserve: it does not count as invested.',
                                                      })
                                                    : $t('tools.pacAllocator.planner.route.marginHelp', {
                                                          default: 'Each purchase is counted at price × (1 + margin), to cover a price that rises before the order. Example: 0.5% on 100 → 100.50. The difference is a reserve for the rise: it does not count as invested.',
                                                      })}
                                            />
                                        </div>
                                        <div class="relative">
                                            <ExactDecimalInput {...HOLD} id="{ids}-{route.wireId}-margin" bind:value={route.marginPercent} step="0.01" max="100" className="{INPUT} pr-8" testid={testId('route-margin', profile)} />
                                            <span class={INPUT_ADORNMENT} aria-hidden="true">%</span>
                                        </div>
                                    </div>
                                    {#if priorityShown(route)}
                                        <div data-testid={testId('route-priority-field', profile)}>
                                            <div class={LABEL_ROW}>
                                                <label for="{ids}-{route.wireId}-priority">{$t('tools.pacAllocator.planner.route.priority', {default: 'Priority'})}</label>
                                                <HelpTip
                                                    label={$t('tools.pacAllocator.planner.route.priority', {default: 'Priority'})}
                                                    help={$t('tools.pacAllocator.planner.route.priorityHelp', {
                                                        default: 'It counts only between plans with the same score and the same number of operations: among them, the lowest number wins. 0 = preferred. If respecting it would worsen the score, the plan does not change.',
                                                    })}
                                                />
                                            </div>
                                            <ExactDecimalInput {...HOLD} id="{ids}-{route.wireId}-priority" bind:value={route.priority} step="1" maxFractionDigits={0} className={INPUT} testid={testId('route-priority', profile)} />
                                        </div>
                                    {/if}
                                    {#if selling}
                                        {@const sale = draft.sale(route.assetKey, route.brokerKey)}
                                        {#each [{side: 'minimum', label: $t( 'tools.portfolioRebalancer.planner.routing.minimumSale', {default: 'Minimum sale'}, ), placeholder: $t( 'tools.pacAllocator.planner.route.minimumNone', {default: 'no minimum'}, ), value: sale.minimum}, {side: 'maximum', label: $t( 'tools.portfolioRebalancer.planner.routing.maximumSale', {default: 'Maximum sale'}, ), placeholder: $t( 'tools.pacAllocator.planner.route.capNone', {default: 'no limit'}, ), value: sale.maximum}] as field (field.side)}
                                            <div>
                                                <div class={LABEL_ROW}>
                                                    <label for="{ids}-{route.wireId}-{field.side}-sale">{field.label}</label>
                                                    <HelpTip label={field.label} help={$t('tools.portfolioRebalancer.planner.routing.saleLimitHelp', {default: 'It applies only if the plan sells on this route. Empty = no limit of its own.'})} />
                                                </div>
                                                <div class="relative">
                                                    <ExactDecimalInput
                                                        {...HOLD}
                                                        id="{ids}-{route.wireId}-{field.side}-sale"
                                                        value={field.value}
                                                        step={unitStep(mode)}
                                                        maxIntegerDigits={15}
                                                        placeholder={field.placeholder}
                                                        className="{INPUT} {unit === '' ? '' : 'pr-20'}"
                                                        testid={testId(`route-${field.side}-sale`, profile)}
                                                        onchange={(value) => draft.setSale(route.assetKey, route.brokerKey, field.side === 'minimum' ? {minimum: value} : {maximum: value})}
                                                    />
                                                    {#if unit !== ''}<span class={INPUT_ADORNMENT} aria-hidden="true">{unit}</span>{/if}
                                                </div>
                                            </div>
                                        {/each}
                                    {/if}
                                </div>
                            {/if}
                        </li>
                    {/each}
                </ul>
            </section>
        {/each}
        {#if profile.positions && !draft.selling}
            <p class={HINT} data-testid={testId('routing-sell-note', profile)}>{$t('tools.portfolioRebalancer.planner.routing.sellNote', {default: '“Sell” counts only with the “Invest and sell” strategy.'})}</p>
        {/if}
    {/if}

    {#each draft.fundingOnlyBrokers as broker (broker.key)}
        <p class="flex items-center gap-2 text-sm text-lf-muted" data-testid={testId('routing-funding-only', profile)}>
            <PlannerBrokerIcon {broker} size={20} />
            {$t('tools.pacAllocator.planner.routing.fundingOnly', {default: '{name}: nothing is bought from this account', values: {name: broker.name || '—'}})}
        </p>
    {/each}
</div>

{#if editing}
    <BrokerEditor {draft} brokerKey={editing.brokerKey} addCurrency={editing.currency} addFor={editing.asset} onclose={() => (editing = null)} />
{/if}
