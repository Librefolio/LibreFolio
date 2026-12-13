<!--
  Test harness for Button.test.ts (85, testlist 02/12 item 2.6): a hand-written option row with `use:pressable` and a
  dynamic `class` — as the rows of SearchSelect and AssetPickerPanel, whose highlight rewrites the class at every move
  — and a plain element without the behaviour, the control case. Under `__tests__`: no production scan reads it.
-->
<script lang="ts">
    import {pressable} from '../pressable.svelte';

    let {highlighted = false}: {highlighted?: boolean} = $props();
</script>

<div role="listbox" aria-label="Probe">
    <button type="button" role="option" aria-selected={highlighted} class="w-full px-2 {highlighted ? 'probe-highlighted' : 'probe-idle'}" use:pressable={{label: 'Row', wordVisible: () => true}} data-testid="probe-press-row">Row</button>
</div>
<span data-testid="probe-plain">Plain</span>
