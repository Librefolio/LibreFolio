<!--
  ProfileSearchCell — the value of a currency voice (`fund_currency`) or of a country voice (`fund_domicile`,
  `issuer_country`) in the «Modifica i dati» table: the app's `CurrencySearchSelect` or `CountrySearchSelect`,
  searchable, with the flags (87 FIX-1, FIX-1b). A click inside stays in the cell, as in the voice selector beside it:
  the row is not chosen by it.
-->
<script lang="ts">
    import CurrencySearchSelect from '$lib/components/ui/select/CurrencySearchSelect.svelte';
    import CountrySearchSelect from '$lib/components/ui/select/CountrySearchSelect.svelte';

    interface Props {
        kind: 'currency' | 'country';
        /** The currency code or the country's ISO3 code, '' while none is chosen. */
        value: string;
        placeholder?: string;
        ariaLabel?: string;
        testId: string;
        onchange: (code: string) => void;
    }

    let {kind, value, placeholder = '', ariaLabel, testId, onchange}: Props = $props();
</script>

<!-- svelte-ignore a11y_click_events_have_key_events -->
<!-- svelte-ignore a11y_no_static_element_interactions -->
<div class="w-full min-w-[7.5rem]" onclick={(event) => event.stopPropagation()}>
    {#if kind === 'currency'}
        <CurrencySearchSelect {value} {placeholder} {ariaLabel} {testId} compact dropdownPosition="auto" {onchange} />
    {:else}
        <CountrySearchSelect {value} {placeholder} {ariaLabel} {testId} compact dropdownPosition="auto" {onchange} />
    {/if}
</div>
