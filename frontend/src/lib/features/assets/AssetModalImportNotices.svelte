<!--
  AssetModalImportNotices — the broker-import advisories of the asset being created (AssetModal, wizard create
  context): one amber banner per kind, purely informational.
  Svelte 5 runes.
-->
<script lang="ts">
    import {isTranslated} from '$lib/utils/core/translateOr';
    import {AlertTriangle} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import type {GroupedNotice} from './assetFormState';

    interface Props {
        /** Advisories grouped by kind (`groupImportNotices`). */
        groups: GroupedNotice[];
    }

    let {groups}: Props = $props();
</script>

<div class="space-y-2" data-testid="asset-import-notices">
    {#each groups as group (group.kind)}
        {@const _key = `assets.modal.importNotices.kind.${group.kind}`}
        {@const _label = $t(_key)}
        <div class="rounded-lg border border-lf-warning-line bg-lf-warning-soft px-3 py-2.5 space-y-1.5" data-testid="asset-import-notice">
            <div class="flex items-center gap-2 text-xs font-semibold text-lf-warning-on-soft">
                <AlertTriangle size={14} class="shrink-0 text-lf-warning" aria-hidden="true" />
                <span>{isTranslated(_label, _key) ? _label : $t('assets.modal.importNotices.kind.generic')}</span>
            </div>
            <ul class="list-disc list-inside space-y-0.5 text-xs text-lf-warning-on-soft">
                {#each group.reasons as item}
                    {@const _reasonKey = item.code ? `assets.modal.importNotices.reasons.${item.code}` : null}
                    {@const _reasonText = _reasonKey ? $t(_reasonKey) : null}
                    <li>{_reasonKey && isTranslated(_reasonText ?? '', _reasonKey) ? _reasonText : item.reason}</li>
                {/each}
            </ul>
            <p class="text-[11px] text-lf-warning-on-soft">{$t('assets.modal.importNotices.intro')}</p>
        </div>
    {/each}
</div>
