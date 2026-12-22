<!--
  PersonalDataExport — «Your data» in Profile, above the account's deletion (release 1.5, lot PV-X1): one sentence and the
  button that downloads the user's own data as a ZIP. A press asks the server whether a download may start now: one at a
  time, and one every five minutes. When it may, the browser follows a plain link, so the ZIP goes to the disk while the
  server makes it, never through the page's memory; when it may not, the reason and the wait are said under the sentence.
  Svelte 5 runes.
-->
<script lang="ts">
    import {Download} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import {debug} from '$lib/debug';
    import {notify} from '$lib/stores/app/notify.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    const EXPORT_URL = '/api/v1/my-data/export';

    let checking = $state(false);
    /** Why the last press started nothing: a download is running, or the last one is too recent. */
    let refused = $state<{reason: 'running' | 'recent'; minutes: number} | null>(null);

    async function download() {
        if (checking) return;
        checking = true;
        refused = null;
        try {
            const status = await zodiosApi.get_my_data_export_status_api_v1_my_data_export_status_get();
            if (!status.available) {
                refused = {reason: status.reason === 'running' ? 'running' : 'recent', minutes: Math.ceil(status.retry_after / 60)};
                notify({name: 'settings.profile.data.refused', detail: {reason: refused.reason}});
                return;
            }
            const link = document.createElement('a');
            link.href = EXPORT_URL;
            link.download = ''; // the server names the file
            document.body.appendChild(link);
            link.click();
            link.remove();
            notify({name: 'settings.profile.data.started', detail: {}, toast: {variant: 'info', message: $_('settings.myData.started')}});
        } catch (error) {
            debug.error('PersonalDataExport', 'status read failed', error);
            notify({name: 'settings.profile.data.failed', detail: {}, toast: {variant: 'error', message: $_('settings.myData.failed')}});
        } finally {
            checking = false;
        }
    }
</script>

<div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between py-4 border-b border-lf-subtle gap-3" data-testid="personal-data-export" data-refused={refused?.reason ?? ''}>
    <div class="flex-1 min-w-0">
        <div class="text-sm font-medium text-lf-secondary">{$_('settings.myData.title')}</div>
        <p class="text-xs text-lf-muted mt-1">{$_('settings.myData.description')}</p>
        <div role="status">
            {#if refused}
                <p class="text-xs text-lf-warning mt-1" data-testid="personal-data-export-refused" data-minutes={refused.minutes}>{$_(`settings.myData.${refused.reason}`, {values: {minutes: refused.minutes}})}</p>
            {/if}
        </div>
    </div>
    <Button label={$_('settings.myData.action')} icon={Download} class="w-full sm:w-auto" busy={checking} onclick={download} data-testid="personal-data-export-button" />
</div>
