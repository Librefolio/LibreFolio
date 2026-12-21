<!--
  The filters of the Assets list, the 2×2 block beside the date range: search and Active/Inactive on the first row,
  currency, types and reset on the second.

  It only draws them and says what was picked. The page owns the values (it writes them into the address and narrows the
  list with them), and the typed search too: its pause before filtering has to outlive this block, which leaves the page
  on the correlation tab.
-->
<script lang="ts">
    import {Search} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import {Button, ButtonGroup, CloseButton} from '$lib/components/ui/button';
    import {CurrencySearchSelect} from '$lib/components/ui/select';
    import CheckMenu from '$lib/components/ui/select/CheckMenu.svelte';
    import {guideAnchor} from '$lib/features/onboarding/guideAnchors.svelte';
    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import type {LayoutMode} from '$lib/utils/layout/responsiveLayout.svelte';

    interface Props {
        layoutMode: LayoutMode;
        filtersStacked: boolean;
        /** The date picker's own two-row width: stacked under it, the block is capped to the same pixels. */
        maxWidth: number;
        /** What is typed in the search box; `onsearchinput` hands it over as it is typed. */
        search: string;
        onsearchinput: (event: Event) => void;
        showActive: boolean;
        showInactive: boolean;
        /** The currencies the listed assets have. */
        configuredCurrencies: string[];
        currencies: Set<string>;
        /** The asset types with at least one asset, in the order they are offered. */
        availableTypes: readonly string[];
        typeCounts: Record<string, number>;
        types: Set<string>;
        canReset: boolean;
        onreset: () => void;
    }

    let {layoutMode, filtersStacked, maxWidth, search, onsearchinput, showActive = $bindable(), showInactive = $bindable(), configuredCurrencies, currencies = $bindable(), availableTypes, typeCounts, types = $bindable(), canReset, onreset}: Props = $props();

    /** In oneColumn (phones) the four filters share each row instead of keeping their 176/160 px: two of them no longer fit
     *  side by side below a ~314 px bar. */
    let filterWidthClass = $derived(layoutMode === 'oneColumn' ? 'flex-1 min-w-0' : 'w-44 min-w-[160px]');
    /** The Active/Inactive pill never goes below its two labels: where half the row is too narrow for them (Spanish below
     *  ~370 px, English and French at 320–330 px), it takes its own width and Search gives up the rest. */
    let pillWidthClass = $derived(layoutMode === 'oneColumn' ? 'flex-1 min-w-max' : 'w-44 min-w-[160px]');

    let typeItems = $derived(availableTypes.map((type) => ({value: type, label: $t(`assets.types.${type}`) || type, iconUrl: getAssetTypeIconUrl(type), count: typeCounts[type] ?? 0})));

    function toggleType(type: string): void {
        const next = new Set(types);
        if (next.has(type)) next.delete(type);
        else next.add(type);
        types = next;
    }
</script>

<!-- BESIDE the picker (denseRow only) / inline (oneRow) / stacked+justified BELOW the picker (stackFilters+oneColumn —
     start-aligned, capped to the picker's own width via maxWidth, matching the dashboard/brokerDetail/fxList
     "giustificata" pattern). Round 13: each ROW individually needs its own w-full+justify-around too — the OUTER
     wrapper's cap alone doesn't distribute space to children that don't ALSO stretch to it. -->
<div class="flex gap-2 {layoutMode === 'oneRow' ? 'flex-row items-center flex-wrap' : filtersStacked ? 'flex-col items-start w-full' : 'flex-col'}" style={filtersStacked && maxWidth ? `max-width: ${maxWidth}px` : ''} use:guideAnchor={'asset.page.filters'} data-testid="asset-page-filters">
    <!-- Row 1: Search + Active -->
    <div class="flex items-center gap-2 {filtersStacked ? 'w-full justify-around' : ''}">
        <!-- Search — Round 14: min-w bumped (was a flat w-44/176px that felt too cramped) so it stays comfortably
             readable even under pressure. -->
        <div class="relative {filterWidthClass}">
            <Search class="absolute left-2.5 top-1/2 -translate-y-1/2 text-lf-muted" size={14} />
            <input
                class="w-full pl-8 pr-3 py-1.5 text-sm border border-lf-input rounded-lg bg-lf-field text-lf-primary placeholder:text-lf-placeholder hover:border-lf-input-hover focus:ring-1 focus:ring-lf-focus focus:border-lf-focus"
                data-testid="assets-search-input"
                oninput={onsearchinput}
                placeholder={$t('assets.searchPlaceholder')}
                type="text"
                value={search}
            />
        </div>

        <!-- Tri-state Active/Inactive segmented toggle (I-bis #20). Both pressed OR both unpressed → show all (None
             filter server-side, no filter client-side). Only-one pressed → filter to that state. Round 15: fixed w-44
             (matches Search above and the Currency filter below, once swapped) + flex-1 buttons so the pill splits evenly
             and lines up as a column with Row 2 in every language. On phones (oneColumn) it shares the row with Search and
             keeps that column only while its labels fit half the row (lot 51, R-1). -->
        <ButtonGroup label={$t('common.status')} class={pillWidthClass} data-testid="assets-active-filter">
            <Button label={$t('assets.showActive')} size="sm" class="flex-1" pressed={showActive} data-testid="assets-active-toggle" onclick={() => (showActive = !showActive)} />
            <Button label={$t('assets.showInactive')} size="sm" class="flex-1" pressed={showInactive} tone="warning" data-testid="assets-inactive-toggle" onclick={() => (showInactive = !showInactive)} />
        </ButtonGroup>
    </div>

    <!-- Row 2: Currency dropdown + Type multi-select + Reset. Round 15: swapped order (Currency first, Type second) and
         both given the SAME explicit widths as their Row 1 counterparts (w-44, matching Search then Toggle above) so the
         two rows line up as a clean 2-column grid instead of drifting out of alignment. -->
    <div class="flex items-center gap-2 {filtersStacked ? 'w-full justify-around' : ''}">
        <!-- Currency Filter (D10 — CurrencySearchSelect, adds to Set). w-44 matches Search above (was w-36) so column 1
             lines up across rows. -->
        <div class={filterWidthClass}>
            <CurrencySearchSelect
                allowedCurrencies={configuredCurrencies}
                includeAll={true}
                maxVisibleItems={6}
                onchange={(v) => {
                    if (v && !currencies.has(v)) {
                        currencies = new Set([...currencies, v]);
                    }
                }}
                placeholder={$t('common.allCurrencies')}
                value=""
            />
        </div>

        <!-- Type multi-checkbox menu (D9). w-44 on the wrapper matches the Active/Inactive toggle above (was
             content-sized min-w-0) — but a <button>'s own width:auto does NOT fill a plain block parent the way a <div>
             does (unlike e.g. the Search <input> above, which already needs its own explicit w-full for the same reason)
             — w-full here makes the VISIBLE button (border/background) actually reach the wrapper's 176px, not just the
             invisible wrapper box. `spread` (85) then puts the word at the left and the chevron at the right edge instead
             of leaving them bunched. The panel floats (`fixed`): PageToolbar's card has `overflow-hidden`, which would
             clip it. -->
        <div class={filterWidthClass}>
            <CheckMenu
                label={$t('common.type')}
                items={typeItems}
                selected={[...types]}
                ontoggle={toggleType}
                onclear={() => (types = new Set())}
                clearLabel={$t('common.clearAll')}
                selectAll={{label: $t('common.selectAll'), onclick: () => (types = new Set(availableTypes))}}
                testId="assets-type-filter"
                optionTestId="assets-type-filter-option"
                rootClass="relative block w-full"
                floating
                width={224}
            >
                {#snippet trigger({open, toggle})}
                    <Button label={types.size > 0 ? `${$t('common.type')} (${types.size})` : $t('assets.allTypes')} size="sm" truncate expanded={open} spread class="w-full" data-testid="assets-type-filter" onclick={toggle} />
                {/snippet}
            </CheckMenu>
        </div>

        <!-- Reset filters -->
        {#if canReset}
            <CloseButton label={$t('fx.filter.resetFilters')} size="sm" onclick={onreset} />
        {/if}
    </div>
</div>
