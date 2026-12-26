<!--
  ProfileCoupons — the «Cedole» card of a bond's profile (plan PF, PF-C4): the coupon calendar per 100 of nominal, seen
  from the page's period (PF-D40, PF-D41).

  - Mounted by the type of the asset (a bond), not by the voices read for the period: the calendar reads today's profile
    (PF-D39), so it can be there where the period's «Dettagli» are empty.
  - It reads `POST /assets/coupons/query` for the page's period (`profileReadRange`), again on a new period or a new
    `refreshKey` (the page bumps it after anything that writes the profile); an older answer that arrives late is dropped.
  - Without a calendar it says which voices are missing and offers «Modifica i dati» (`onedit`); with a calendar whose
    amounts lack a voice (PF-D45), one line says so, with the same button.
  - Without an interest start date (`past_known` false) a line under the calendar says so (PF-D60): from which day the
    coupons are listed when the first stored price decided it (`data-from`), or that the past ones are not listed. The
    button is one: beside the line of the amounts when it is there.
  - When «a» is not today, a line under the title says the days and «next» are counted from it.
  - It publishes its outcome on the root: `data-status` (loading, ready, missing, failed) and `data-busy`.
  - Nothing is masked: an amount per 100 of nominal is the bond's own term, the same for every holder.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {Pencil} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import CouponCalendar from '$lib/features/coupon-calendar/CouponCalendar.svelte';
    import {queryCouponCalendars, type CouponCalendarData} from '$lib/features/coupon-calendar/couponCalendarApi';
    import {one} from '$lib/features/coupon-calendar/widened';
    import {profileReadRange, type PagePeriod} from './profileTabState';

    interface Props {
        assetId: number;
        period: PagePeriod;
        refreshKey?: number;
        /** «Modifica i dati»; without it, no button. */
        onedit?: () => void;
    }

    let {assetId, period, refreshKey = 0, onedit}: Props = $props();

    type Status = 'loading' | 'ready' | 'missing' | 'failed';

    interface Loaded {
        calendar: CouponCalendarData | null;
        missing: string[];
        /** «da» of the read («Tutti»: `null`), kept with its answer: a newer period does not move an older calendar. */
        from: string | null;
        today: string;
        reference: string;
    }

    let status = $state<Status>('loading');
    let loaded = $state<Loaded | null>(null);
    /** The read whose answer counts: an older one that arrives late is dropped. */
    let ticket = 0;

    $effect(() => {
        const range = profileReadRange(period);
        const id = assetId;
        const from = period.all ? null : period.start;
        void refreshKey;
        const mine = ++ticket;
        status = 'loading';
        queryCouponCalendars([id], range).then(
            (response) => {
                if (mine !== ticket) return;
                const item = response.items.find((entry) => entry.asset_id === id);
                if (!item || item.error) {
                    loaded = null;
                    status = 'failed';
                    return;
                }
                const calendar = one(item.calendar);
                loaded = {calendar, missing: [...(item.missing ?? [])], from, today: response.today, reference: response.reference};
                status = calendar ? 'ready' : 'missing';
            },
            () => {
                if (mine !== ticket) return;
                loaded = null;
                status = 'failed';
            },
        );
    });

    const view = $derived(loaded ? {from: loaded.from, to: loaded.reference} : null);
    const amountsMissing = $derived(loaded?.calendar?.amounts_missing ?? []);
    const listedFrom = $derived(loaded?.calendar ? one(loaded.calendar.listed_from_first_price) : null);

    function voices(keys: readonly string[]): string {
        return keys.map((key) => $t(`assets.profile.voices.${key}`)).join(', ');
    }
</script>

{#snippet editButton()}
    {#if onedit}<Button label={$t('assets.profile.tab.editData')} icon={Pencil} variant="secondary" size="xs" data-testid="asset-profile-coupons-edit" onclick={onedit} />{/if}
{/snippet}

<section class="flex flex-col gap-3 rounded-xl border border-lf-subtle bg-lf-card p-4 text-lf-primary shadow-sm shadow-lf-shadow-card" data-testid="asset-profile-coupons" data-status={status} data-busy={status === 'loading' ? 'true' : 'false'} aria-busy={status === 'loading'}>
    <div class="flex flex-col gap-0.5">
        <h3 class="text-xs font-semibold uppercase tracking-wide text-lf-muted">{$t('assets.profile.coupons.title')}</h3>
        {#if status === 'ready' && loaded && loaded.reference !== loaded.today}
            <p class="text-xs text-lf-secondary" data-testid="asset-profile-coupons-ref-note">{$t('assets.profile.coupons.referenceNote', {values: {date: formatDay(loaded.reference)}})}</p>
        {/if}
    </div>
    {#if status === 'failed'}
        <p class="text-sm text-lf-danger" data-testid="asset-profile-coupons-failed">{$t('assets.profile.coupons.loadFailed')}</p>
    {:else if status === 'missing' && loaded}
        <div class="flex flex-wrap items-center gap-2">
            <p class="text-sm text-lf-secondary" data-testid="asset-profile-coupons-missing" data-missing={loaded.missing.join(',')}>{$t('assets.profile.coupons.missing', {values: {voices: voices(loaded.missing)}})}</p>
            {@render editButton()}
        </div>
    {:else if loaded?.calendar && view}
        {#if amountsMissing.length > 0}
            <div class="flex flex-wrap items-center gap-2">
                <p class="text-sm text-lf-secondary" data-testid="asset-profile-coupons-amounts-missing" data-missing={amountsMissing.join(',')}>{$t('assets.profile.coupons.amountsMissing', {values: {voices: voices(amountsMissing)}})}</p>
                {@render editButton()}
            </div>
        {/if}
        {#key loaded}
            <CouponCalendar {assetId} calendar={loaded.calendar} {view} today={loaded.today} />
        {/key}
        {#if !loaded.calendar.past_known}
            <div class="flex flex-wrap items-center gap-2">
                <p class="text-sm text-lf-secondary" data-testid="asset-profile-coupons-past-unknown" data-from={listedFrom ?? ''}>
                    {listedFrom ? $t('assets.profile.coupons.listedFromFirstPrice', {values: {date: formatDay(listedFrom)}}) : $t('assets.profile.coupons.pastNotListed')}
                </p>
                {#if amountsMissing.length === 0}{@render editButton()}{/if}
            </div>
        {/if}
    {/if}
</section>
