<!--
  DataTableCheckbox — the tick of a DataTable: the head's «select the page» and each row's own (FS-E11). A button with the
  checkbox role (85 BTN-3 D10): `aria-checked` says the state to a reader, «mixed» for a partial one, and `data-state`
  publishes it to the tests without reading the icon's class.
-->
<script lang="ts">
    import {Check} from 'lucide-svelte';

    interface Props {
        state: 'checked' | 'partial' | 'unchecked';
        label: string;
        testid: string;
        onclick: (event: MouseEvent) => void;
    }

    let {state, label, testid, onclick}: Props = $props();
</script>

<button type="button" role="checkbox" class="checkbox-btn" aria-checked={state === 'checked' ? 'true' : state === 'partial' ? 'mixed' : 'false'} aria-label={label} data-testid={testid} data-state={state} {onclick}>
    {#if state === 'checked'}
        <Check size={16} class="check-icon checked" />
    {:else if state === 'partial'}
        <Check size={16} class="check-icon partial" />
    {:else}
        <span class="check-box"></span>
    {/if}
</button>

<style>
    .checkbox-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        border: none;
        border-radius: 4px;
        background: transparent;
        cursor: pointer;
        margin: 0 auto;
    }

    .check-box {
        display: block;
        width: 16px;
        height: 16px;
        border: 1px solid var(--lf-border-input);
        border-radius: 3px;
        background: var(--lf-surface-field);
    }

    :global(.check-icon) {
        color: var(--lf-checked);
    }

    :global(.check-icon.checked) {
        color: var(--lf-checked);
    }

    :global(.check-icon.partial) {
        color: var(--lf-text-muted);
    }
</style>
