<!--
  PortfolioOverviewTab — the Overview tab of the portfolio view: KPIs, cash balances, the growth chart and the allocation,
  and at the bottom the bonds' coupon calendar (PF-C6).

  Moved whole out of `PortfolioView.svelte` (Y6-7, delivery 2): markup and `data-testid`s are the view's, unchanged.
  It shows what the data controller holds (`snapshot`) and owns no request: the candles are asked through `onRequestPnlCandles`,
  which the view wraps in its page-busy key and reads the snapshot in, so the chart's effect depends on the candles on screen.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {Wallet} from 'lucide-svelte';
    import {currentLanguage} from '$lib/stores/app/language';
    import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
    import AllocationPanel from '$lib/features/dashboard/AllocationPanel.svelte';
    import GrowthChart from '$lib/features/dashboard/GrowthChart.svelte';
    import KpiSection from '$lib/features/dashboard/KpiSection.svelte';
    import PortfolioCouponsCard from '$lib/features/coupon-calendar/PortfolioCouponsCard.svelte';
    import {hasCouponCard} from '$lib/features/coupon-calendar/portfolioCoupons';
    import type {GrowthOperationsRead} from '$lib/features/dashboard/growthOperations.svelte';
    import type {PortfolioDataState} from './portfolioData';

    interface Props {
        /** What the data controller holds for the scope on screen. */
        snapshot: PortfolioDataState;
        /** The currency the figures are in (the one the last answer was asked in). */
        displayCurrency: string;
        /** The brokers the allocation is for. */
        brokerIds: number[] | undefined;
        /** The chart asks for the synthetic P&L candles when the user first opens that submode. */
        onRequestPnlCandles: () => void;
        /** The operations marked on the growth chart, and how the chart asks for them. */
        operations?: GrowthOperationsRead;
        onRequestOperations?: (retry: boolean) => void;
        /** The tab's test ids: the Dashboard's and a broker's pages keep their own (`portfolioScopeProfile`). */
        testIds: {overviewTab: string; cashBalances: string; cashBalance: string};
        /** Opens the Allocation tab (the «Analyze →» link of the Allocation card). */
        onAnalyzeAllocation?: () => void;
    }

    let {snapshot, displayCurrency, brokerIds, onRequestPnlCandles, operations, onRequestOperations, testIds, onAnalyzeAllocation}: Props = $props();

    const summaryLoading = $derived(snapshot.reportLoading && !snapshot.summary);
    const historyLoading = $derived(snapshot.reportLoading && snapshot.history.length === 0);
</script>

<div class="space-y-4" data-testid={testIds.overviewTab}>
    <KpiSection summary={snapshot.summary} history={snapshot.history} loading={summaryLoading} {displayCurrency} />

    <!-- Cash Balances — same position as broker detail (right after the KPIs), using
         summary.cash_balances which already aggregates by currency across all brokers
         in scope (all accessible brokers, or the broker-filter subset if active). -->
    <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle p-4" data-testid={testIds.cashBalances}>
        <div class="flex items-center space-x-2 text-lf-secondary mb-4">
            <Wallet size={20} />
            <h2 class="font-semibold">{$_('brokers.cashBalances')}</h2>
        </div>

        {#if snapshot.summary?.cash_balances && snapshot.summary.cash_balances.length > 0}
            <div class="flex flex-wrap gap-2">
                <!-- Keyed by currency: the chips are sorted by size, so a refresh can reorder them, and each amount moves from its
                     own chip's figure (`CurrencyAmount` tweened), never from another currency's (ANIM). -->
                {#each [...snapshot.summary.cash_balances].sort((a, b) => parseFloat(b.amount) - parseFloat(a.amount)) as balance (balance.code)}
                    <span class="inline-flex items-center px-3 py-1.5 bg-lf-panel rounded-lg text-sm font-medium text-lf-primary tabular-nums" data-testid={testIds.cashBalance} data-currency={balance.code}>
                        <!-- One piece of the flex chip: as pieces of its row, the amount and its currency lose their spaces. -->
                        <span class="whitespace-nowrap"><CurrencyAmount amount={parseFloat(balance.amount)} code={balance.code} options={{sensitivity: 'personal'}} tweened /></span>
                    </span>
                {/each}
            </div>
        {:else}
            <p class="text-lf-muted text-sm italic py-4 text-center">{$_('brokers.noCashBalances')}</p>
        {/if}
    </div>

    <!-- ── Charts Row ── -->
    <div class="grid grid-cols-1 lg:grid-cols-5 gap-4">
        <!-- Growth Chart — 3/5 -->
        <div class="lg:col-span-3">
            <GrowthChart
                history={snapshot.history}
                range={snapshot.range}
                mwrrLine={snapshot.mwrrLine}
                brokerPnlHistory={snapshot.brokerPnlHistory}
                pnlCandles={snapshot.pnlCandles}
                {onRequestPnlCandles}
                {operations}
                {onRequestOperations}
                incomeHistory={snapshot.incomeHistory}
                costHistory={snapshot.costHistory}
                depositHistory={snapshot.depositHistory}
                acquisitionFunding={snapshot.acquisitionFunding}
                loading={historyLoading}
                pnlCandlesLoading={snapshot.pnlCandlesLoading}
                baseCurrency={displayCurrency}
            />
        </div>

        <!-- Allocation Panel — 2/5 -->
        <AllocationPanel summary={snapshot.summary} loading={summaryLoading} {displayCurrency} {brokerIds} currentLanguage={$currentLanguage} allocationHistory={snapshot.allocationHistory} onAnalyze={onAnalyzeAllocation} />
    </div>

    <!-- The bonds' coupon calendar (PF-C6), at the bottom: only when the report holds a bond in scope (PF-D19). -->
    {#if hasCouponCard(snapshot.couponCalendar)}
        <PortfolioCouponsCard calendar={snapshot.couponCalendar} />
    {/if}
</div>
