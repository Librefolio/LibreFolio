<!--
  EventReconciliationRowButton.svelte — the action of one row in «Relink events» (plan 77, SEL-C, A4).

  A light button with the same icon and word as the bar's action (Q-SEL-3): «Link», «Create event», «Choose event». On a
  phone only the icon shows, and the name stays the word. Drawn by `DataTable` as a `custom` cell, in the column pinned
  on the right. The standard `Button` (85 BTN-4): `iconOnly` is the window's own phone switch, the one that also narrows
  the column, so the icon-only button is square and fits it.
  Uses Svelte 5 runes.
-->
<script lang="ts">
    import type {Component} from 'svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Props {
        icon: Component<{size?: number; class?: string}>;
        label: string;
        testId: string;
        disabled?: boolean;
        /** Below 640 px (the window's `phone`): the icon alone, the word stays the name. */
        iconOnly?: boolean;
        onClick: () => void;
    }

    let {icon, label, testId, disabled = false, iconOnly = false, onClick}: Props = $props();
</script>

<Button
    {label}
    {icon}
    display={iconOnly ? 'icon' : 'icon-text'}
    variant="secondary"
    size="sm"
    compact
    {disabled}
    data-testid={testId}
    onclick={(event) => {
        event.stopPropagation();
        onClick();
    }}
/>
