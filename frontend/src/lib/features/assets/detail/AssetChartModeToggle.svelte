<!--
  AssetChartModeToggle — the two primary modes of the asset chart: prices, and the rolling return of the
  calendar view. Svelte 5 runes.
-->
<script module lang="ts">
    export type AssetChartPrimaryMode = 'price' | 'calendar-return';
</script>

<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {CalendarSync, ChartLine} from 'lucide-svelte';
    import {Button, ButtonGroup} from '$lib/components/ui/button';

    interface Props {
        primaryMode: AssetChartPrimaryMode;
        onselect: (mode: AssetChartPrimaryMode) => void;
        /** The first part of every test id: the asset detail's own, or `fx` on the pair detail (X5-F1). */
        idPrefix?: string;
    }

    let {primaryMode, onselect, idPrefix = 'asset'}: Props = $props();
</script>

<!-- The glyphs go in `leading`, not `icon`: each keeps its own test id (the specs read the shape it draws). -->
{#snippet priceGlyph()}<ChartLine size={14} data-testid={`${idPrefix}-chart-primary-price-icon`} />{/snippet}
<!-- The rolling-return icon of the list cards and of the Chart Settings (developer decision V-8b). -->
{#snippet calendarGlyph()}<CalendarSync size={14} data-testid={`${idPrefix}-chart-primary-calendar-return-icon`} />{/snippet}
<ButtonGroup label={$t('assets.chartView')}>
    <Button label={$t('assetDetail.pricesTab')} leading={priceGlyph} size="sm" compact pressed={primaryMode === 'price'} data-testid={`${idPrefix}-chart-primary-price`} onclick={() => onselect('price')} />
    <Button label={$t('signals.riskRollingReturn.name')} leading={calendarGlyph} size="sm" compact pressed={primaryMode === 'calendar-return'} data-testid={`${idPrefix}-chart-primary-calendar-return`} onclick={() => onselect('calendar-return')} />
</ButtonGroup>
