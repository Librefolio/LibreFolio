<script lang="ts">
    import RiskCardGrid from '$lib/components/ui/display/RiskCardGrid.svelte';
    import RiskMetricCard from '$lib/components/ui/display/RiskMetricCard.svelte';
    import {_ as t} from '$lib/i18n';
    import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {formatDay, formatDayRange} from '$lib/utils/core/formatAxisDate';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';

    import {amountOnValue, formatCurrencyAmount} from '../riskAnalysisHelpers';
    import {buildCurrentDrawdown, buildHurtRows} from './levelHelpers';
    import {buildReturnHistogram, buildTailMeasures, buildUnderwater, gainPercent, lossAmount, lossPercent} from './l1/l1Helpers';
    import ReturnHistogram from './l1/ReturnHistogram.svelte';
    import UnderwaterChart from './l1/UnderwaterChart.svelte';

    /**
     * L1 — "how much can it hurt?"
     *
     * The old panel's defect was never that it showed a VaR. It was that it put a
     * one-day loss next to a multi-year drawdown without ever declaring the
     * change of scale, so the reader summed them in their head. The cure is a
     * single section with one explicit, increasing scale.
     *
     * Nothing in here is estimated: every figure is something the sample did.
     *
     * WHY CARDS AND NOT THE OLD LIST. The list pushed label and number to
     * opposite edges of the page, so three figures occupied a full-width band
     * with a void down the middle and the eye had to travel to pair them. The
     * grid packs each pair into one object, and - the part the list could not do
     * at all - gives every figure somewhere to put its second row.
     *
     * WHY THE ACQUIRED MEASURES ARE SECOND ROWS AND NEVER NEW CARDS.
     * `worst_realization`, `drawdown_at_risk` and `conditional_drawdown_at_risk`
     * are not three more risks: they are refinements of two that are already
     * here. The worst day *actually seen* only means something beside the worst
     * day the tail predicts; a drawdown-at-risk only means something beside the
     * drawdown that happened. Promoting them to cards of their own would restate
     * the very defect this section exists to cure - an undeclared change of scale.
     *
     * The fourth, `ulcer_index`, is a row of the worst fall's card, beside the
     * drawdown at risk (D4, developer's decision of 07/11/2026). Until then it was
     * the caption of the underwater chart, on the argument (18/09) that alone it is
     * a dimensionless number nobody can read and the curve above it is the shape it
     * measures. The developer asked for it in a card, where the other measures of
     * how deep and how long a fall was already are: it is one of them, and a figure
     * under a chart was a figure nobody looked for. Its name and the manual's ⓘ say
     * what it is.
     *
     * Pattern: Svelte 5 Runes, Tailwind CSS 4.
     */
    interface Props {
        historicalResults: RiskAnalyticResult[];
        /**
         * Scope value, used to put money next to every percentage.
         *
         * Optional, and when absent the money line simply does not appear. No
         * risk analytic carries an amount, so a figure here would have to be
         * invented, and an invented euro reads exactly like a measured one.
         */
        scopeValue?: number | null;
        currency: string;
        loading?: boolean;
    }

    let {historicalResults, scopeValue = null, currency, loading = false}: Props = $props();

    let rows = $derived(buildHurtRows(historicalResults));
    let current = $derived(buildCurrentDrawdown(historicalResults));
    let tails = $derived(buildTailMeasures(historicalResults));
    let underwater = $derived(buildUnderwater(historicalResults));
    let histogram = $derived(buildReturnHistogram(historicalResults));
    let showMoney = $derived(typeof scopeValue === 'number' && Number.isFinite(scopeValue) && scopeValue > 0);

    // `lossPercent` and `gainPercent` live in `l1Helpers` (D380): a figure keeps the precision
    // of the shares, writes U+2212 — the minus this panel's E2E net asserts — and never prints
    // a sign before a zero.

    /** The money a loss fraction costs at the current scope value; a zero loss carries no minus. */
    function lossMoney(fraction: number): string {
        const amount = showMoney ? amountOnValue(fraction, scopeValue) : null;
        return amount === null ? '' : lossAmount(amount, (value) => formatCurrencyAmount(value, currency));
    }

    /**
     * A fall's money said as what it is (RN-11, C8): today's value times the fall, not what was lost when it
     * happened — a 20 % fall from 100 000 to 80 000 lost 20 000, and the card reads 80 000 × 20 % = 16 000.
     * For the worst and the current fall only: a bad day or month on today's value needs no such word.
     */
    function sameFallToday(money: string): string {
        return money === '' ? '' : $t('risk.levels.l1.sameFallToday', {values: {amount: money}});
    }

    /** A loss card's money: the worst fall's says it is the same fall on today's value (C8). */
    function rowCaption(row: {id: string; loss: number}): string {
        return caption(row.id === 'worst' ? sameFallToday(lossMoney(row.loss)) : lossMoney(row.loss));
    }

    /**
     * The card caption, never an empty string.
     *
     * `RiskMetricCard` renders the caption behind an `{#if}`, so an empty string
     * removes the element and the card loses a line of height the moment money
     * becomes available. A non-breaking space keeps the line reserved and
     * invisible. This is the caller's half of the card's no-shift guarantee: the
     * card can only promise not to resize the value line.
     */
    function caption(text: string): string {
        return text === '' ? '\u00A0' : text;
    }

    /**
     * The card's subtitle, what the parentheses of the title used to say (F8): which part of the distribution, and the measure's name.
     * The worst fall's is built from two catalogue names — «lived through» and the glossary's own «maximum drawdown» — so the measure
     * keeps one name (D8; since RN-17 c the legacy KPI card that named it a second time is gone).
     */
    function subtitle(id: 'day' | 'month' | 'worst'): string {
        return id === 'worst' ? `${$t('risk.levels.l1.technical.lived')} · ${$t('risk.levels.l1.technical.worst')}` : $t(`risk.levels.l1.technical.${id}`);
    }

    /** The confidence the backend actually used, never the 95% one might assume. */
    let confidenceLabel = $derived(tails.drawdownConfidence === null ? '\u2014' : formatPercent(tails.drawdownConfidence, {scale: 100, signed: false, digits: 0}));

    /**
     * Documentation is per card, never one generic link for the section.
     *
     * These are MkDocs directory URLs, and every one was verified to exist as a
     * page and to be reachable from the nav. The three they replace pointed at
     * `user/analysis/risk.md#...`, where no such page exists: `check-links` never
     * saw them because the old markup passed `path={expression}` and the gate
     * only reads literals.
     */
    const DOCS = 'financial-theory/technical-analysis/risk-metrics';
    const DOC_PATHS: Record<string, string> = {
        day: `${DOCS}/conditional-value-at-risk/`,
        month: `${DOCS}/conditional-value-at-risk/`,
        worst: `${DOCS}/max-drawdown/`,
    };
    /**
     * The tail measures' pages, each under a `docsPath` key because that is the form `check-links`
     * reads. Handed to the `measure` snippet as bare arguments, as they used to be, the gate
     * never saw them: a renamed page would have broken the link with nothing turning red.
     */
    const TAIL_DOCS = {
        worstRealization: {docsPath: `${DOCS}/worst-realization/`},
        drawdownAtRisk: {docsPath: `${DOCS}/drawdown-at-risk/`},
        conditionalDrawdownAtRisk: {docsPath: `${DOCS}/conditional-drawdown-at-risk/`},
        ulcerIndex: {docsPath: `${DOCS}/ulcer-index/`},
    };
</script>

{#snippet measure(label: string, value: string, testId: string, docsPath?: string, period?: {from: string; to: string})}
    <!-- One detail row, the same in every card (F8): the label on the left, the value on the right; a text that does not fit scrolls
         instead of being cut. -->
    <div class="flex items-baseline justify-between gap-2 text-xs" data-testid={testId} data-from={period?.from} data-to={period?.to}>
        <span class="flex min-w-0 flex-1 items-center gap-1">
            <span use:scrollOnOverflow class="{overflowScrollTextClass} text-lf-muted">{label}</span>
            {#if docsPath}
                <a class="shrink-0 text-lf-muted hover:text-lf-link" href="/mkdocs/{docsPath}" target="_blank" rel="noopener noreferrer" aria-label={label} data-testid="{testId}-docs">&#9432;</a>
            {/if}
        </span>
        <span use:scrollOnOverflow class="{overflowScrollTextClass} max-w-[65%] shrink-0 text-right font-medium text-lf-secondary tabular-nums" data-testid="{testId}-value">{value}</span>
    </div>
{/snippet}

<div class="space-y-4" data-testid="risk-l1">
    {#if loading && rows.length === 0}
        <div data-testid="risk-l1-loading">
            <RiskCardGrid>
                {#each [0, 1, 2, 3] as placeholder (placeholder)}
                    <RiskMetricCard label={'\u00A0'} value={'\u2014'} caption={'\u00A0'} loading testId="risk-l1-card-skeleton-{placeholder}" />
                {/each}
            </RiskCardGrid>
        </div>
    {:else if rows.length === 0}
        <p class="text-sm text-lf-muted" data-testid="risk-l1-empty">{$t('risk.states.unavailable')}</p>
    {:else}
        <div data-testid="risk-l1-cards">
            <RiskCardGrid>
                {#each rows as row (row.id)}
                    <RiskMetricCard layout="figure" label={$t(`risk.levels.l1.rows.${row.id}`)} technicalName={subtitle(row.id)} value={lossPercent(row.loss)} caption={rowCaption(row)} sentiment="negative" docsPath={DOC_PATHS[row.id]} testId="risk-l1-card-{row.id}">
                        {#snippet submetrics()}
                            <!-- Every card has the same shape (F8, 06/11/2026): which one it was, then the figures that refine the card's
                                 own. The day: the worst day seen and its date. The month: the worst 30 days really lived through and their
                                 days. The worst fall: from the peak to the trough, how long it lasted, what it takes to recover, and the
                                 two tail measures. -->
                            {#if row.id === 'day' && tails.worstRealization !== null}
                                {@render measure($t('risk.levels.l1.tails.worstRealization'), lossPercent(tails.worstRealization), 'risk-l1-worst-realization', TAIL_DOCS.worstRealization.docsPath)}
                                {#if tails.worstRealizationDate}
                                    {@render measure($t('risk.levels.l1.when'), formatDay(tails.worstRealizationDate), 'risk-l1-worst-realization-date')}
                                {/if}
                            {/if}
                            {#if row.id === 'month' && row.worstSeen !== null}
                                {@render measure($t('risk.levels.l1.tails.worstMonth'), lossPercent(row.worstSeen), 'risk-l1-worst-month')}
                            {/if}
                            {#if row.id !== 'day' && row.period}
                                {@render measure($t('risk.levels.l1.when'), formatDayRange(row.period.from, row.period.to), `risk-l1-period-${row.id}`, undefined, row.period)}
                            {/if}
                            {#if row.durationDays != null}
                                {@render measure($t('risk.levels.l1.duration'), $t('risk.levels.l1.daysCount', {values: {days: row.durationDays}}), `risk-l1-duration-${row.id}`)}
                            {/if}
                            {#if row.recoveryDate}
                                <!-- CF-6b: the day the worst fall got back to its peak; no line while it is still open. -->
                                {@render measure($t('risk.levels.l1.recoveredOn'), formatDay(row.recoveryDate), `risk-l1-recovered-${row.id}`)}
                            {/if}
                            {#if row.requiredRecovery != null}
                                <!-- The number that teaches the asymmetry: a 50% fall needs a +100% rise, not a +50% one. -->
                                {@render measure($t('risk.levels.l1.requiredRecovery'), gainPercent(row.requiredRecovery), `risk-l1-recovery-${row.id}`)}
                            {/if}
                            {#if row.id === 'worst' && tails.drawdownAtRisk !== null}
                                {@render measure($t('risk.levels.l1.tails.drawdownAtRisk', {values: {confidence: confidenceLabel}}), lossPercent(tails.drawdownAtRisk), 'risk-l1-drawdown-at-risk', TAIL_DOCS.drawdownAtRisk.docsPath)}
                            {/if}
                            {#if row.id === 'worst' && tails.conditionalDrawdownAtRisk !== null}
                                {@render measure($t('risk.levels.l1.tails.conditionalDrawdownAtRisk'), lossPercent(tails.conditionalDrawdownAtRisk), 'risk-l1-conditional-drawdown-at-risk', TAIL_DOCS.conditionalDrawdownAtRisk.docsPath)}
                            {/if}
                            {#if row.id === 'worst' && tails.ulcerIndex !== null}
                                {@render measure($t('risk.levels.l1.tails.ulcerIndex'), formatPercent(tails.ulcerIndex, {scale: 100, signed: false, digits: 2}), 'risk-l1-ulcer', TAIL_DOCS.ulcerIndex.docsPath)}
                            {/if}
                        {/snippet}
                    </RiskMetricCard>
                {/each}

                {#if current}
                    <RiskMetricCard
                        layout="figure"
                        label={$t('risk.levels.l1.currentDrawdown')}
                        technicalName={$t('risk.levels.l1.technical.current')}
                        value={lossPercent(current.loss)}
                        caption={caption(sameFallToday(lossMoney(current.loss)))}
                        sentiment="negative"
                        docsPath="{DOCS}/current-drawdown/"
                        testId="risk-l1-card-current"
                    >
                        {#snippet submetrics()}
                            {#if current.peakDate}
                                {@render measure($t('risk.levels.l1.since'), formatDay(current.peakDate), 'risk-l1-current-since')}
                            {/if}
                            {#if current.requiredRecovery != null}
                                {@render measure($t('risk.levels.l1.requiredRecovery'), gainPercent(current.requiredRecovery), 'risk-l1-current-recovery')}
                            {/if}
                        {/snippet}
                    </RiskMetricCard>
                {/if}
            </RiskCardGrid>
        </div>

        <UnderwaterChart points={underwater} />

        <ReturnHistogram {histogram} />
    {/if}
</div>
