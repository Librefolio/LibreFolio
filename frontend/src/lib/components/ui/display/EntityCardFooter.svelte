<!--
  EntityCardFooter — the actions at the foot of a card that stands for one thing of a list (an asset, a currency pair):
  settings, sync and reload on the left; merge, where the thing has one, and delete on the right.

  The card says what each button asks and, for the sync, why it is off or that it is running. A click stops here: the card
  around these buttons is itself clickable (it opens the thing), and a button must not.
-->
<script lang="ts">
    import {Merge, RefreshCw, RotateCw, Settings, Trash2} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {_ as t} from '$lib/i18n';

    interface Action {
        label: string;
        testId?: string;
        onclick: () => void;
    }

    interface SyncAction extends Action {
        /** Why the sync is off; without it, it is on. `reasonCode` is published only while it is off. */
        reason?: string;
        reasonCode: string;
        busy?: boolean;
        /** Published as `data-syncing`, for a card that says a sync is running without turning its button busy. */
        syncing?: boolean;
    }

    interface Props {
        settings: Omit<Action, 'label'>;
        sync: SyncAction;
        onrefresh: () => void;
        merge?: Action;
        remove: Action;
    }

    let {settings, sync, onrefresh, merge, remove}: Props = $props();

    function only(action: () => void) {
        return (event: MouseEvent) => {
            event.stopPropagation();
            action();
        };
    }
</script>

<div class="px-4 py-2.5 flex items-center justify-between border-t border-lf-subtle">
    <div class="flex items-center gap-0.5">
        <Button label={$t('chartSettings.title')} icon={Settings} display="icon" variant="ghost" size="sm" data-testid={settings.testId} onclick={only(settings.onclick)} />
        <!-- Off with its reason: it shows at the first tap, and the click stops there too, so the card does not open. -->
        <Button label={sync.label} icon={RotateCw} display="icon" variant="ghost" size="sm" reason={sync.reason} reasonCode={sync.reasonCode} busy={sync.busy} data-testid={sync.testId} data-syncing={sync.syncing} onclick={only(sync.onclick)} />
        <Button label={$t('common.refresh')} icon={RefreshCw} display="icon" variant="ghost" size="sm" onclick={only(onrefresh)} />
    </div>
    <div class="flex items-center gap-0.5">
        {#if merge}
            <Button label={merge.label} icon={Merge} display="icon" variant="ghost" size="sm" data-testid={merge.testId} onclick={only(merge.onclick)} />
        {/if}
        <Button label={remove.label} icon={Trash2} display="icon" variant="danger" size="sm" data-testid={remove.testId} onclick={only(remove.onclick)} />
    </div>
</div>
