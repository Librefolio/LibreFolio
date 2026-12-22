<!--
  BrokerFilterSelect — the broker multi-select of the portfolio view's toolbar (Y6-7, delivery 2, checkpoint 9e; moved out of
  `PortfolioView.svelte`, markup and `data-testid`s kept).

  With one broker selected the label is that broker's name, of any length: the trigger shrinks and truncates it instead of
  pushing out of the bar (the full name stays in the DOM). The menu is `fixed`, placed by the placement engine as the
  toolbars' fixed dropdown (`FIXED_DROPDOWN`), so the toolbar's own overflow never clips it; an outside click closes it,
  a resize or a scroll moves it.

  It owns nothing of the selection: it shows `selectedIds` and tells the view the next set through `onselect`.
  The brokers are options of a multi-select list (`role="option"` + `aria-selected`, as `CheckMenu`).
-->
<script lang="ts">
    import {Check, ChevronDown} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import {Button} from '$lib/components/ui/button';
    import {getBrokerRole} from '$lib/stores/reference/brokerStore';
    import {getRoleIcon, getRoleIconColor} from '$lib/utils/broker/brokerRoleHelpers';
    import {isOutsideClick} from '$lib/utils/core/clickOutside';
    import {followViewport, placeAgainst} from '$lib/utils/layout/anchoredPanel';
    import {FIXED_DROPDOWN, UNMEASURED_PANEL} from '$lib/utils/layout/dropdownPosition';
    import type {BrokerLike} from '$lib/utils/broker/brokerColors';

    interface Props {
        brokers: BrokerLike[];
        selectedIds: number[];
        /** Some but not all brokers are selected: the trigger is highlighted and says which. */
        active: boolean;
        onselect: (ids: number[]) => void;
    }

    let {brokers, selectedIds, active, onselect}: Props = $props();

    let open = $state(false);
    let triggerEl = $state<HTMLButtonElement | null>(null);
    let panelEl = $state<HTMLDivElement | null>(null);
    let position = $state({left: 8, top: 8});

    /** Broker filter trigger label — follows assets-page type-filter pattern (no separate badge). */
    const label = $derived(active ? (selectedIds.length === 1 ? (brokers.find((b) => b.id === selectedIds[0])?.name ?? String(selectedIds[0])) : `${$_('brokers.title')} (${selectedIds.length})`) : $_('dashboard.allBrokers'));

    function toggleBroker(id: number) {
        onselect(selectedIds.includes(id) ? selectedIds.filter((x) => x !== id) : [...selectedIds, id]);
    }

    // Placed once the panel is rendered (so it is measured), then again on every resize and scroll
    $effect(() => {
        if (!open || !triggerEl || !panelEl) return;
        const anchor = triggerEl;
        const panel = panelEl;
        const place = () => {
            position = placeAgainst(anchor, panel, FIXED_DROPDOWN, UNMEASURED_PANEL);
        };
        place();
        return followViewport(place);
    });

    // A click outside the trigger and the panel closes the menu (the AI Export menu has its own)
    $effect(() => {
        if (!open) return;
        const handleDocumentClick = (e: MouseEvent) => {
            if (isOutsideClick(e.target, (el) => !!triggerEl?.contains(el) || !!panelEl?.contains(el))) open = false;
        };
        document.addEventListener('click', handleDocumentClick);
        return () => document.removeEventListener('click', handleDocumentClick);
    });
</script>

<div class="relative min-w-0">
    <button
        bind:this={triggerEl}
        class="flex items-center gap-1.5 min-w-0 max-w-full px-3 py-1.5 text-xs font-medium rounded-lg border transition-colors whitespace-nowrap
                       {active ? 'bg-lf-selected text-lf-link border-lf-focus' : 'bg-lf-card text-lf-secondary border-lf-input hover:bg-lf-hover'}"
        onclick={() => (open = !open)}
        data-testid="broker-filter-trigger"
    >
        <span class="truncate">{label}</span>
        <ChevronDown size={12} class="shrink-0 transition-transform {open ? 'rotate-180' : ''}" aria-hidden="true" />
    </button>

    {#if open}
        <div bind:this={panelEl} class="fixed z-50 w-56 bg-lf-card border border-lf-raised rounded-lg shadow-lg shadow-lf-shadow overflow-hidden" style:left={`${position.left}px`} style:top={`${position.top}px`} data-broker-filter-panel>
            <!-- Select All / Deselect All -->
            <div class="flex gap-2 px-2.5 py-2 border-b border-lf-subtle">
                <Button size="xs" class="flex-1" label={$_('common.selectAll')} onclick={() => onselect(brokers.map((b) => b.id))} />
                <Button size="xs" class="flex-1" label={$_('common.clearAll')} onclick={() => onselect([])} />
            </div>
            <!-- Broker list -->
            <div class="max-h-52 overflow-y-auto mx-2.5 my-2 space-y-0.5" role="listbox" aria-multiselectable="true" aria-label={$_('brokers.title')}>
                {#each brokers as broker (broker.id)}
                    {@const isSelected = selectedIds.includes(broker.id)}
                    {@const role = getBrokerRole(broker.id)}
                    {@const RoleIcon = role ? getRoleIcon(role) : null}
                    <button
                        type="button"
                        class="flex items-center gap-2 w-full px-2 py-1.5 text-left text-[13px] rounded hover:bg-lf-hover transition-colors {isSelected ? 'text-lf-link' : 'text-lf-secondary'}"
                        role="option"
                        aria-selected={isSelected}
                        onclick={() => toggleBroker(broker.id)}
                        data-testid="broker-filter-item-{broker.id}"
                    >
                        <BrokerIcon brokerId={broker.id} iconUrl={broker.icon_url} portalIconUrl={broker.portal_icon_url} pluginCode={broker.default_import_plugin} altText={broker.name} size={16} />
                        <span class="flex-1 truncate">{broker.name}</span>
                        {#if RoleIcon}
                            <RoleIcon size={14} class={getRoleIconColor(role)} />
                        {/if}
                        {#if isSelected}
                            <Check size={14} class="text-lf-link flex-shrink-0" aria-hidden="true" />
                        {/if}
                    </button>
                {/each}
            </div>
        </div>
    {/if}
</div>
