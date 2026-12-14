<!--
  TxTypeIconCell — transaction type icon with smart navigation:
  - Desktop: double-click opens the MkDocs doc page (a mouse shortcut: the same guide is the row menu's «type guide»
    item, so the icon is an image named by its `alt`, not a control of its own; 85 BTN-3, D15/D6). The keyboard reaches
    the type's name through the Tooltip's trigger.
  - Touch: a tap only shows the tooltip; a long press is the row's (its menu), and the guide is an item of that menu
    (85 BTN-0d).
  - Single click: only shows the tooltip (no navigation).
  - Linked charges (project 66, F5): `↳` before the icon of a charge; after a parent's icon the badge «N charges», a
    `Button` while the table folds (the table catches its click through `data-tx-charges-badge`, in the capture phase:
    the Button has no `onclick` of its own), a label otherwise.

  Replaces the plain `<a href>` which opened the doc on every tap/click.
-->
<script lang="ts">
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Props {
        iconUrl: string;
        label: string;
        docUrl: string;
        txId: number;
        /** A charge linked to a parent: `↳` before the icon. */
        isCharge?: boolean;
        /** A parent's charges: the badge after the icon; `interactive` while the table folds them. */
        charges?: {label: string; expanded: boolean; interactive: boolean} | null;
    }

    let {iconUrl, label, docUrl, txId, isCharge = false, charges = null}: Props = $props();

    function openDoc() {
        window.open(docUrl, '_blank', 'noopener,noreferrer');
    }

    function handleDblClick(e: MouseEvent) {
        e.preventDefault();
        e.stopPropagation();
        openDoc();
    }
</script>

<!-- One flex line, so the arrow, the icon and the badge share a centre: as inline boxes they sit on the text baseline. -->
<span class="inline-flex items-center align-middle"
    >{#if isCharge}<span class="mr-1.5 ml-1 text-base leading-none text-lf-muted" data-testid="tx-charge-arrow-{txId}" aria-hidden="true">↳</span>{/if}<Tooltip text={label} position="top">
        <!-- svelte-ignore a11y_no_static_element_interactions -->
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <span class="tx-type-icon-link" data-testid="tx-type-icon-{txId}" ondblclick={handleDblClick}>
            <img src={iconUrl} alt={label} class="tx-type-icon" />
        </span>
    </Tooltip>{#if charges}{#if charges.interactive}<Button label={charges.label} variant="secondary" size="xs" pill dense class="ml-1" expanded={charges.expanded} data-tx-charges-badge={txId} data-testid="tx-charges-badge-{txId}" data-expanded={charges.expanded ? 'true' : 'false'} />{:else}<span
                class="ml-1 inline-flex items-center whitespace-nowrap rounded-full bg-lf-neutral px-2 text-[11px] font-medium leading-5 text-lf-secondary"
                data-testid="tx-charges-badge-{txId}"
                data-expanded="false">{charges.label}</span
            >{/if}{/if}</span
>
