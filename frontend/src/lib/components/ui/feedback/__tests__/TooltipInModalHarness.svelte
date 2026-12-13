<!--
  Test harness for Tooltip.test.ts (85 BTN-9, group 2): a help inside an app dialog, to read what Escape does to the
  dialog when a help is open. ModalBase as the app's dialogs open it (`onRequestClose` passed through, so the spec reads
  the request), holding the two helps of the base: a plain `Tooltip` around an icon (`label` names it) and a standard
  `Button` whose help is `pressable`'s, and an explaining text (`use:pressable` with `explainOnly`, as a table head that
  does not sort), and an action inside an `interactiveChild` Tooltip (the «Copy ▾» of a selection bar): its click acts
  (`tim-action-count`). The ids are the harness's own (`tim-*`).
-->
<script lang="ts">
    import {Info, Pencil} from 'lucide-svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {pressable} from '$lib/components/ui/button/pressable.svelte';
    import Tooltip from '../Tooltip.svelte';

    let presses = $state(0);
    let {onRequestClose = () => {}, label = 'About Leverage'}: {onRequestClose?: () => void; label?: string} = $props();
</script>

<ModalBase open={true} {onRequestClose} testId="tim-modal" noTransition={true}>
    <div data-testid="tim-body">
        <Tooltip text="Borrowing to buy more than the cash allows." {label} testId="tim-help">
            <Info size={14} />
        </Tooltip>
        <Button label="Edit" icon={Pencil} display="icon" help="Change the values." data-testid="tim-button" />
        <Tooltip text="Copies the rows." interactiveChild>
            <button type="button" data-testid="tim-action" onclick={() => presses++}>Copy</button>
        </Tooltip>
        <span data-testid="tim-action-count">{presses}</span>
        <button type="button" data-testid="tim-explain" use:pressable={{label: 'Rate', help: 'What the rate counts.', wordVisible: () => true, explainOnly: true}}>Rate</button>
    </div>
</ModalBase>
