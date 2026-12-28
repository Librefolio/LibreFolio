<!--
  PortfolioCouponsCell — one cell of the holder's coupon table (plan PF, PF-C6): the date with the «next» pill, the bond, the
  state, the days from «a», the amount per 100 (each part of the day with its own amount, never a sum), your nominal, the
  expected gross and the collected (the net under it when taxes are linked). Every cell publishes what it shows on a stable handle
  (`data-in-period`, `data-days`, `data-state`, `data-parts`, `data-known`, `data-net`), so a test never reads the translated text.

  - The bond is the asset as our tables draw it (`AssetNameLabel`, its icon from the catalogue); the state is a table badge.
  - The loyalty bonus counts only the nominal held from the issue (PF-C8): when it is not the day's, the bonus says it.
  - The amounts «per te» and the nominal are personal: `CurrencyAmount` (`personal`) and `maskableQuantity`; per 100 is public.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import DataTableCellContent from '$lib/components/table/DataTableCellContent.svelte';
    import type {BadgeCell} from '$lib/components/table/types';
    import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
    import AssetNameLabel from '$lib/features/assets/AssetNameLabel.svelte';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {assetStoreVersion, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {maskableQuantity} from '$lib/utils/privacy/maskable';
    import {daysWords, inPeriod} from './couponCalendar';
    import {formatPer100} from './couponFormat';
    import type {MineRow} from './portfolioCoupons';

    export type PortfolioCouponsColumn = 'date' | 'days' | 'bond' | 'per100' | 'nominal' | 'expected' | 'collected' | 'state';

    interface Props {
        row: MineRow;
        column: PortfolioCouponsColumn;
        referenceIsToday: boolean;
    }

    let {row, column, referenceIsToday}: Props = $props();

    const days = $derived(daysWords(row.daysFromReference, referenceIsToday));
    const single = $derived(row.parts.length === 1 && row.parts[0].kind === 'coupon');
    /** A nominal as text, masked while privacy is on (read here, so a switch redraws it). */
    function nominalWords(nominal: string): string {
        void isPrivacyEnabled();
        return maskableQuantity(Number(nominal).toLocaleString(uiLocale(), {maximumFractionDigits: 2}));
    }
    const nominalText = $derived(row.nominal === null ? '—' : nominalWords(row.nominal));
    const loyaltyNominalText = $derived(row.loyaltyNominal === null ? null : nominalWords(row.loyaltyNominal));
    const STATE_BADGE: Record<MineRow['state'], BadgeCell['variant']> = {
        collected: 'success',
        notRecorded: 'warning',
        expected: 'info',
        dateOnly: 'default',
    };
    /** The catalogue's row, for the icon; every row of this calendar is a bond. */
    const asset = $derived.by(() => {
        void $assetStoreVersion;
        return getAssetInfo(row.assetId);
    });
</script>

{#if column === 'date'}
    <span class="inline-flex items-center gap-2 whitespace-nowrap" data-in-period={inPeriod(row)}>
        <span>{formatDay(row.payDate)}</span>
        {#if row.isNext}
            <span class="rounded-full border border-lf-info-line bg-lf-info-soft px-2 py-px text-xs font-medium text-lf-info-on-soft" data-testid="portfolio-coupons-next-pill-{row.id}">{$t('couponCalendar.nextPill')}</span>
        {/if}
    </span>
{:else if column === 'days'}
    <span class="whitespace-nowrap text-lf-secondary" data-testid="portfolio-coupons-days-{row.id}" data-days={row.daysFromReference}>{$t(days.key, {values: {count: days.count}})}</span>
{:else if column === 'bond'}
    <span class="flex min-w-0" data-testid="portfolio-coupons-asset-{row.id}">
        <AssetNameLabel label={row.bondName} iconUrl={asset?.icon_url} assetType={asset?.asset_type ?? 'BOND'} />
    </span>
{:else if column === 'per100'}
    <span class="inline-flex flex-col tabular-nums" data-testid="portfolio-coupons-per100-{row.id}" data-known={row.per100Known ? 'true' : 'false'} data-parts={row.parts.map((part) => part.kind).join(',')}>
        {#each row.parts as part (part.kind)}
            {@const ownNominal = part.kind === 'loyalty_bonus' ? loyaltyNominalText : null}
            <!-- The bonus with its own nominal is a sentence: it wraps in a fixed width, or the column would be as wide as it. -->
            <span class="{ownNominal === null ? 'whitespace-nowrap' : 'w-44 whitespace-normal'} {single ? '' : 'text-xs'}">
                {#if ownNominal !== null}
                    <span class="text-lf-muted" data-testid="portfolio-coupons-loyalty-nominal-{row.id}">{$t('couponCalendar.mine.loyaltyPart', {values: {nominal: ownNominal}})}</span>
                {:else if !single}
                    <span class="text-lf-muted">{$t(`couponCalendar.parts.${part.kind}`)}</span>
                {/if}
                {#if part.per100 === null}
                    <span class="italic text-lf-muted">{$t('couponCalendar.toBeFixed')}</span>
                {:else}
                    {formatPer100(part.per100)}
                {/if}
            </span>
        {/each}
    </span>
{:else if column === 'nominal'}
    <span class="whitespace-nowrap text-sm tabular-nums text-lf-secondary" data-testid="portfolio-coupons-nominal-{row.id}">{nominalText}</span>
{:else if column === 'expected'}
    <span class="whitespace-nowrap tabular-nums" data-testid="portfolio-coupons-expected-{row.id}">
        {#if row.expected === null}—{:else}<CurrencyAmount amount={Number(row.expected)} code={row.currency} options={{sensitivity: 'personal'}} />{/if}
    </span>
{:else if column === 'collected'}
    <span class="inline-flex flex-col items-end tabular-nums" data-testid="portfolio-coupons-collected-{row.id}" data-net={row.collected !== null && row.collectedNet !== null ? 'true' : 'false'}>
        {#if row.collected === null}
            <span>—</span>
        {:else}
            <span class="whitespace-nowrap"><CurrencyAmount amount={Number(row.collected)} code={row.currency} options={{sensitivity: 'personal'}} /></span>
            {#if row.collectedNet !== null}
                <span class="whitespace-nowrap text-xs text-lf-muted">{$t('couponCalendar.mine.net')} <CurrencyAmount amount={Number(row.collectedNet)} code={row.currency} options={{sensitivity: 'personal'}} /></span>
            {/if}
        {/if}
    </span>
{:else}
    <span class="whitespace-nowrap" data-testid="portfolio-coupons-state-{row.id}" data-state={row.state}>
        <DataTableCellContent cellContent={{type: 'badge', text: $t(`couponCalendar.mine.state.${row.state}`), variant: STATE_BADGE[row.state]}} />
    </span>
{/if}
