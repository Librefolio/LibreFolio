<!--
  ProfileCurrencyCell — the value of a currency voice (`fund_currency`) in the «Modifica i dati» table: the app's
  `CurrencySearchSelect`, searchable by code, name, symbol and country, with the flags (87 FIX-1). A click inside stays
  in the cell, as in the voice selector beside it: the row is not chosen by it.
-->
<script lang="ts">
    import CurrencySearchSelect from '$lib/components/ui/select/CurrencySearchSelect.svelte';

    interface Props {
        /** The currency code, '' while none is chosen. */
        value: string;
        placeholder?: string;
        ariaLabel?: string;
        testId: string;
        onchange: (code: string) => void;
    }

    let {value, placeholder = '', ariaLabel, testId, onchange}: Props = $props();
</script>

<!-- svelte-ignore a11y_click_events_have_key_events -->
<!-- svelte-ignore a11y_no_static_element_interactions -->
<div class="w-full min-w-[7.5rem]" onclick={(event) => event.stopPropagation()}>
    <CurrencySearchSelect {value} {placeholder} {ariaLabel} {testId} compact dropdownPosition="auto" {onchange} />
</div>
