# 🎞️ Animation basics

The shared animation settings of the ECharts charts, and the rules that keep a transition possible: the chart container
stays in the DOM, and the old data stays on screen while the new data loads. Numbers and KPI bars animate outside
ECharts.

---

## ⚙️ Configuration {: #configuration-reference }

`lib/components/charts/echartsAnimationConfig.ts` holds the settings and helpers:

```text
echartsAnimationConfig.ts          ← Centralized config + helpers
├── CHART_ANIMATION_CONFIG         ← Timing/easing settings
├── CHART_SET_OPTION_OPTS          ← setOption flags (notMerge/replaceMerge)
└── namedPoint(date, value)        ← Named data point for shift animation
```

```typescript
// echartsAnimationConfig.ts
export const CHART_ANIMATION_CONFIG = {
    animation: true,
    animationDuration: 600,        // New elements enter
    animationDurationUpdate: 800,  // Existing elements update
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicOut',
};

export const CHART_SET_OPTION_OPTS = {
    notMerge: false,               // Enable diffing against previous state
    replaceMerge: ['series'],      // Replace series (matched by name) with animation
};
```

`namedPoint` and its use are in [Dashboard charts](dashboard-charts.md#shift-animation).

## 🧱 DOM persistence {: #dom-persistence }

Chart containers must **never** be destroyed between data updates. If the DOM element is destroyed, the ECharts
instance is lost and must be recreated from scratch, which rules out any transition animation.

```svelte
<!-- ✗ WRONG: container destroyed when loading changes -->
{#if loading}
    <Skeleton />
{:else}
    <div bind:this={chartContainer}></div>
{/if}

<!-- ✓ CORRECT: container always present, skeleton as overlay -->
<div class="relative">
    {#if loading}
        <div class="absolute inset-0 z-10"><Skeleton /></div>
    {/if}
    <div bind:this={chartContainer} class:invisible={loading}></div>
</div>
```

## ♻️ Stale-while-revalidate {: #stale-while-revalidate-pattern }

Dashboard loading states never blank the screen on later visits. In `lib/features/portfolio-view/PortfolioOverviewTab.svelte`
(and `PortfolioPositionsTab.svelte`) the loading flag is true only while no data exists yet:

```typescript
// summaryLoading only true when NO data exists yet
const summaryLoading = $derived(snapshot.reportLoading && !snapshot.summary);
```

When the user changes period:

1. the old data stays visible (`summaryLoading` is false, because the summary is not null);
2. the backend fetch runs in the background;
3. the new data arrives, reactive updates run, and the charts animate to the new values.

## 🔢 Numeric values (TweenedValue) {: #numeric-values-tweenedvalue }

`lib/components/ui/TweenedValue.svelte` interpolates between numbers:

```svelte
<TweenedValue value={navHeroAmt} format={(v) => formatCurrencyAmountPlain(v, displayCurrency, {showSign: false})} />
```

- It uses Svelte's `tweened()` store with `cubicOut` easing.
- Default duration: 900ms (`duration` prop). With `prefers-reduced-motion` the value jumps (read at each change).
- `loading` shows a skeleton pulse instead of the number.
- It is mounted by `KpiSection` (hero values), `KpiMetricBar` (when `numericValue` is set), `KpiDivergingFlowBar`,
  `RiskMetricCard`, `CurrencyAmount`, `AllocationPanel`, `AllocationBaseTiles` and `AllocationResults`.

A value counts up from 0 when it first appears. A view that already knows its figures, served from the page cache,
calls `setTweenHydration(isHydrated)` during its init: every `TweenedValue` below it that mounts while `isHydrated()` is
true starts at its value, and still tweens on later changes. Three views set it:

- `PortfolioView` (Dashboard and Broker detail): `() => summary !== null`;
- `PortfolioAllocationTab`: `() => true`;
- `RiskLevelsPanel`: `() => controller.hydratedFromCache`.

## 📊 KPI bars (CSS transitions) {: #kpi-bars-css-transitions }

Both bars live in `lib/components/ui/display/` (see [Display blocks](../core-ui/atoms.md#display-blocks)):

- `KpiMetricBar`: bar width and marker position animate via `duration-700` transitions; its value tweens over 700 ms.
- `KpiDivergingFlowBar`: the left and right bars animate independently (`transition-all duration-700`).
- Colour changes: `transition-colors duration-300`.
