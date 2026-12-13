<!--
  AssetBulkEditModal — «Modifica N asset», step 1 «Campi» (lane 65, mockup-AB-v5).

  The selected assets are changed together: each field starts as «Leave as is» and shows what the assets hold now, with
  counts; a touched field takes the «modified» chip and its own Undo, the header has an Undo-all. Three zones, in this
  order: Other details (icon on the left, the user's URL on the right), Classification (the type), Price and status
  (units per single price, Active, Benchmark). Only the fields that are touched are sent, and for each asset only the
  ones that change for it (`assetBulkEdit.ts`).

  «Verify now» (F4) sends the draft payload to `POST /assets/validate` and shows the answer on top: the blocks (red)
  before the warnings (amber), grouped by code (`assetBulkVerify.ts`). «Remove from the edit» takes the assets of a
  group out of this edit (the selection of the page is not touched); «That's fine» closes the warnings, which do not
  come back and never stop the save. A field a block points at takes the chip «blocked». Any change of the draft or of
  the selection discards the answer: it was about something else.

  «Continue to summary» runs the same check by itself and moves to step 2 (`data-step="summary"`): the banners stay on
  top, then the numbers and the table before → after (`AssetBulkSummary.svelte`). A block does not stop the way there;
  it turns «Save» off. «Back» returns to the fields as they were. «Save N assets» sends `PATCH /assets` with the same
  payload, all or nothing: `committed=false` (or a failed call) keeps the modal on the summary with the red banner and
  the issues; `committed=true` shows the toast and calls `onsaved`. The modal then STAYS OPEN on the summary with the green
  «Saved» check in the footer («Cancel» becomes «Close», «Save» is off) and keeps the summary of what was saved, even when
  the owner reloads the assets (it never closes the modal and keeps the page selection, so the same assets can be edited
  again): «Back», or any change, takes the check away.

  Published state for the tests: `data-step` on the root, `data-modified` (the count of touched fields),
  `data-verify` (`idle`, `running`, `done`, `failed`), `data-blocked` (the count of blocking groups), `data-saving`, `data-saved`, `data-state`
  (`leave`, `yes`, `no`) on the three-state controls, `data-modified` and `data-blocked` on each field.
  Svelte 5 runes.
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Ban, Check, Trash2, Undo, Upload} from 'lucide-svelte';
    import {Button, CloseButton} from '$lib/components/ui/button';
    import {zodiosApi} from '$lib/api';
    import {notify} from '$lib/stores/app/notify.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {AssetTypeSelect} from '$lib/components/ui/select';
    import ImagePickerWrapper from '$lib/components/ui/media/ImagePickerWrapper.svelte';
    import TransactionResultBanner from '$lib/features/transactions/bulk/TransactionResultBanner.svelte';
    import AssetIcon from '../AssetIcon.svelte';
    import AssetBulkSummary from './AssetBulkSummary.svelte';
    import {extractErrorMessage} from '$lib/utils/trySave';
    import {assetTypeBadgeClass, getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import {FIELD_LABEL_KEYS, buildBulkPatch, hasChanges, summarizeChanges, summarizeCurrent, touchedFields, validateQuoteBase, type BulkAsset, type BulkDraft, type BulkFieldKey, type BulkPatchItem, type ChangeSummary, type ValueCounts} from './assetBulkEdit';
    import {affectedIds, hasBlocks, organizeVerify, type VerifyGroup, type VerifyView} from './assetBulkVerify';
    import {patchIssueMessage, type AssetPatchAnswer} from '../assetPatchResult';

    type Tri = 'leave' | 'yes' | 'no';
    const TRI_OPTIONS: readonly Tri[] = ['leave', 'yes', 'no'];

    interface Props {
        open?: boolean;
        /** The selected assets, in the order of the selection. */
        assets: BulkAsset[];
        zIndex?: number;
        onclose?: () => void;
        /** The save went through (`committed=true`) and the toast is shown: the owner closes the modal, reloads the list, clears its selection. */
        onsaved?: (saved: {ids: number[]; fields: BulkFieldKey[]; count: number}) => void;
    }

    let {open = false, assets, zIndex = 50, onclose, onsaved}: Props = $props();

    /** Selected assets shown as chips before «Show all». */
    const CHIPS_SHOWN = 4;

    let step = $state<'fields' | 'summary'>('fields');
    // What the user chose; '' and 'leave' are «Leave as is».
    let iconUrl = $state('');
    let userUrl = $state('');
    // «Remove» is a choice of its own (U7): the removal and a chosen value never stand together.
    let clearIcon = $state(false);
    let clearUserUrl = $state(false);
    let assetType = $state('');
    let quoteBaseInput = $state('');
    let active = $state<Tri>('leave');
    let benchmark = $state<Tri>('leave');
    let showAllSelected = $state(false);
    let showImagePicker = $state(false);
    // «Remove from the edit»: assets taken out of this edit (the page's selection stays as it is).
    let removedIds = $state<number[]>([]);
    // «Verify now»: the answer organised for the banners, or null (nothing checked, or the answer went stale).
    let verify = $state<VerifyView | null>(null);
    let verifyRun = $state<'idle' | 'running' | 'done' | 'failed'>('idle');
    let verifyError = $state('');
    let warningsAccepted = $state(false);
    let verifyToken = 0;
    // «Save N assets»: in flight, and why it did not go through ('' = no refusal to show).
    let saving = $state(false);
    // The last save went through: the check in the footer and the summary of what was saved, until something changes.
    let saved = $state(false);
    let savedSummary = $state<ChangeSummary | null>(null);
    let saveFailure = $state<'' | 'refused' | 'error'>('');
    let saveError = $state('');

    function triValue(choice: Tri): boolean | null {
        return choice === 'leave' ? null : choice === 'yes';
    }

    let quoteCheck = $derived(validateQuoteBase(quoteBaseInput));
    let draft = $derived<BulkDraft>({
        icon_url: iconUrl || null,
        user_url: userUrl,
        clear_icon: clearIcon,
        clear_user_url: clearUserUrl,
        asset_type: assetType || null,
        quote_base_quantity: quoteCheck === 'ok' ? Number(quoteBaseInput.trim()) : null,
        active: triValue(active),
        is_benchmark: triValue(benchmark),
    });
    let selection = $derived(assets.filter((asset) => !removedIds.includes(asset.id)));
    let current = $derived(summarizeCurrent(selection));
    let touched = $derived(touchedFields(draft));
    let summary = $derived(summarizeChanges(selection, draft));
    // After a save the owner reloads the assets, which then hold the new values: the summary keeps what was saved.
    let shownSummary = $derived(saved && savedSummary ? savedSummary : summary);
    // A unit that is typed but not valid keeps «Continue» off: otherwise another touched field would turn it on and the
    // typed unit would be dropped without a word.
    let canContinue = $derived(hasChanges(selection, draft) && (quoteCheck === 'empty' || quoteCheck === 'ok'));
    let quoteBaseError = $derived(quoteCheck === 'notInteger' ? 'assets.modal.quoteBaseInteger' : quoteCheck === 'belowOne' ? 'assets.modal.quoteBaseMin' : '');
    // The unit shows its chip as soon as something is typed, valid or not.
    let modifiedCount = $derived(touched.length + (quoteCheck !== 'empty' && quoteCheck !== 'ok' ? 1 : 0));

    // The chips follow the whole selection: an asset taken out of the edit stays visible, struck through (mockup v5, 5a).
    let shownSelected = $derived(showAllSelected ? assets : assets.slice(0, CHIPS_SHOWN));
    let urlPlaceholder = $derived(current.user_url.distinct + (current.user_url.empty > 0 ? 1 : 0) > 1 ? $t('assets.bulkEdit.leaveDifferent') : $t('assets.bulkEdit.leave'));
    let typePlaceholder = $derived(current.asset_type.distinct > 1 ? $t('assets.bulkEdit.leaveDifferent') : $t('assets.bulkEdit.leave'));

    // The answer of the check is about one draft of one selection: any change discards it.
    // A check made for exactly this key (the summary re-checks by itself after an asset is removed) is not discarded.
    let verifyKey = $derived(JSON.stringify([draft, selection.map((asset) => asset.id)]));
    let verifyingKey = '';
    $effect(() => {
        const key = verifyKey;
        untrack(() => {
            if (key !== verifyingKey) discardVerify();
        });
    });

    let blockedCount = $derived(verify ? verify.blocks.length : 0);
    let warningGroups = $derived(verify && !warningsAccepted ? verify.warnings : []);
    let warnedIds = $derived(warningGroups.flatMap((group) => affectedIds(group)));
    let blockedIds = $derived(verify ? verify.blocks.flatMap((group) => affectedIds(group)) : []);
    // «Save» is on only on the summary, with something to save, after a check with no block, and not while saving.
    let canSave = $derived(step === 'summary' && summary.changing > 0 && verifyRun === 'done' && !(verify && hasBlocks(verify)) && !saving && !saved);

    function discardVerify() {
        verifyToken++;
        verifyingKey = '';
        verify = null;
        verifyRun = 'idle';
        verifyError = '';
        warningsAccepted = false;
        saveFailure = '';
        saveError = '';
        saved = false;
        savedSummary = null;
    }

    // Every opening starts clean.
    let wasOpen = false;
    $effect(() => {
        if (open && !wasOpen) resetAll();
        wasOpen = open;
    });

    function resetAll() {
        step = 'fields';
        iconUrl = '';
        userUrl = '';
        clearIcon = false;
        clearUserUrl = false;
        assetType = '';
        quoteBaseInput = '';
        active = 'leave';
        benchmark = 'leave';
        showAllSelected = false;
        showImagePicker = false;
        removedIds = [];
        saving = false;
        discardVerify();
    }

    function resetField(field: BulkFieldKey) {
        if (field === 'icon_url') {
            iconUrl = '';
            clearIcon = false;
        } else if (field === 'user_url') {
            userUrl = '';
            clearUserUrl = false;
        } else if (field === 'asset_type') assetType = '';
        else if (field === 'quote_base_quantity') quoteBaseInput = '';
        else if (field === 'active') active = 'leave';
        else benchmark = 'leave';
    }

    function isModified(field: BulkFieldKey): boolean {
        return field === 'quote_base_quantity' ? quoteBaseInput.trim() !== '' : touched.includes(field);
    }

    function impactOf(field: BulkFieldKey) {
        return summary.fields.find((entry) => entry.field === field) ?? null;
    }

    function handleClose() {
        onclose?.();
    }

    /** «Verify now»: the payload of the draft goes to `POST /assets/validate`, which never writes. True when the answer came. */
    async function runVerify(): Promise<boolean> {
        const token = ++verifyToken;
        verifyingKey = verifyKey;
        verifyRun = 'running';
        verifyError = '';
        try {
            const answer = (await zodiosApi.validate_assets_patch_api_v1_assets_validate_post(buildBulkPatch(selection, draft) as never)) as AssetPatchAnswer;
            if (token !== verifyToken) return false; // the draft changed while the check ran: that answer is about another one
            verify = organizeVerify(answer, selection);
            verifyRun = 'done';
            return true;
        } catch (err: unknown) {
            if (token !== verifyToken) return false;
            verify = null;
            verifyError = extractErrorMessage(err, 'unknown error');
            verifyRun = 'failed';
            return false;
        }
    }

    async function handleVerify() {
        if (!canContinue || verifyRun === 'running') return;
        await runVerify();
    }

    /** «Continue to summary»: the same check runs by itself; a block does not stop the way there, it turns «Save» off. */
    async function handleContinue() {
        if (!canContinue || verifyRun === 'running') return;
        if (await runVerify()) step = 'summary';
    }

    function handleBack() {
        if (saving) return;
        saved = false;
        savedSummary = null;
        step = 'fields';
    }

    /** «Save N assets»: `PATCH /assets`, all or nothing. */
    async function handleSave() {
        if (!canSave) return;
        const items = buildBulkPatch(selection, draft);
        const fields = [...summary.touched];
        saving = true;
        saveFailure = '';
        saveError = '';
        try {
            const answer = (await zodiosApi.patch_assets_bulk_api_v1_assets_patch(items as never)) as AssetPatchAnswer;
            if (answer.committed === true) {
                const ids = items.map((item) => item.asset_id);
                notify({
                    name: 'asset.bulk.saved',
                    detail: {count: ids.length, fields},
                    toast: {variant: 'success', message: $t('assets.bulkEdit.savedToast', {values: {count: ids.length, fields: fields.map((field) => $t(FIELD_LABEL_KEYS[field])).join(', ')}})},
                });
                // The modal stays open: the check says it went through, and the summary stays as it was saved.
                savedSummary = summary;
                saved = true;
                onsaved?.({ids, fields, count: ids.length});
                return;
            }
            // Nothing was saved: the issues of the refusal go to the banners, the summary stays.
            verify = organizeVerify(answer, selection);
            verifyRun = 'done';
            saveFailure = 'refused';
        } catch (err: unknown) {
            saveError = extractErrorMessage(err, 'unknown error');
            saveFailure = 'error';
        } finally {
            saving = false;
        }
    }

    function removeFromEdit(ids: number[]) {
        removedIds = [...removedIds, ...ids.filter((id) => !removedIds.includes(id))];
        saveFailure = '';
        saveError = '';
        if (step !== 'summary') return;
        // On the summary the answer cannot be left stale: check the rest again, or go back when nothing is left to change.
        if (hasChanges(selection, draft)) void runVerify();
        else step = 'fields';
    }

    function blockedOf(field: BulkFieldKey): number {
        return verify?.blockedFields[field] ?? 0;
    }

    function paramText(group: VerifyGroup, entryIndex: number, key: string): string {
        const params = group.entries[entryIndex].issue.params;
        const value = params && typeof params === 'object' ? (params as Record<string, unknown>)[key] : undefined;
        return typeof value === 'string' || typeof value === 'number' ? String(value) : '';
    }

    function typeLabel(type: unknown): string {
        const code = typeof type === 'string' ? type : '';
        return code ? $t(`assets.types.${code}`) : '';
    }

    function toggleClearIcon() {
        clearIcon = !clearIcon;
        if (clearIcon) iconUrl = '';
    }

    function toggleClearUserUrl() {
        clearUserUrl = !clearUserUrl;
        if (clearUserUrl) userUrl = '';
    }

    function handleIconChange(url: string) {
        iconUrl = url || '';
        if (iconUrl) clearIcon = false;
        showImagePicker = false;
    }

    function triLabel(choice: Tri): string {
        // The «leave» segment of a three-state control says the state in one short word (81 U45); the long sentence stays on the text fields' placeholders.
        return choice === 'leave' ? $t('assets.bulkEdit.triLeave') : choice === 'yes' ? $t('assets.bulkEdit.yes') : $t('assets.bulkEdit.no');
    }

    function flagLabel(value: boolean): string {
        return value ? $t('assets.bulkEdit.yes') : $t('assets.bulkEdit.no');
    }
</script>

{#snippet fieldHead(field: BulkFieldKey, label: string, forId?: string, labelId?: string)}
    <div class="mb-1 flex min-h-[22px] flex-wrap items-center gap-1.5">
        {#if forId}
            <label for={forId} class="text-sm font-medium text-lf-primary">{label}</label>
        {:else}
            <span id={labelId} class="text-sm font-medium text-lf-primary">{label}</span>
        {/if}
        {#if blockedOf(field) > 0}
            <span class="rounded px-1.5 py-0.5 text-[10px] font-medium bg-lf-danger-soft text-lf-danger-on-soft" data-testid="asset-bulk-{field}-blocked">{$t('assets.bulkEdit.blocked')}</span>
        {/if}
        {#if isModified(field)}
            <span class="rounded px-1.5 py-0.5 text-[10px] font-medium bg-lf-selected text-lf-link" data-testid="asset-bulk-{field}-chip">{$t('assets.bulkEdit.modified')}</span>
        {/if}
    </div>
{/snippet}

<!-- The Undo of a field sits on the row of its control (the slot is kept when nothing is touched, so the controls do not move). -->
{#snippet undoSlot(field: BulkFieldKey)}
    <span class="flex h-[30px] w-[30px] shrink-0 items-center justify-center">
        {#if isModified(field)}
            <Button label={$t('common.undo')} icon={Undo} display="icon" variant="ghost-strong" size="sm" data-testid="asset-bulk-reset-{field}" onclick={() => resetField(field)} />
        {/if}
    </span>
{/snippet}

{#snippet impactLine(field: BulkFieldKey)}
    {@const impact = impactOf(field)}
    {#if blockedOf(field) > 0}
        <p class="mt-1 text-[11px] text-lf-danger" data-testid="asset-bulk-{field}-blocked-line" data-blocked={blockedOf(field)}>
            {$t('assets.bulkEdit.blockedFor', {values: {count: blockedOf(field), total: selection.length}})}
        </p>
    {/if}
    {#if impact}
        <p class="mt-1 text-[11px] text-lf-muted" data-testid="asset-bulk-{field}-impact" data-changing={impact.changing} data-total={impact.total}>
            {$t('assets.bulkEdit.changesFor', {values: {changing: impact.changing, total: impact.total}})}{#if impact.alreadyIds.length > 0 && impact.changing > 0}
                · {$t(impact.after === null ? 'assets.bulkEdit.alreadyWithout' : 'assets.bulkEdit.alreadyHave', {values: {already: impact.alreadyIds.length}})}{/if}
        </p>
    {/if}
{/snippet}

{#snippet moreCount(counts: ValueCounts<unknown>)}
    {#if counts.more > 0}
        <span class="text-lf-muted" data-testid="asset-bulk-now-more">{$t('assets.bulkEdit.more', {values: {count: counts.more}})}</span>
    {/if}
{/snippet}

{#snippet nowFlags(field: 'active' | 'is_benchmark', counts: ValueCounts<boolean>)}
    <p class="text-[11px] text-lf-muted" data-testid="asset-bulk-{field}-now">
        {$t('assets.bulkEdit.now')}
        {#each counts.shown as group (group.value)}
            <span class="text-lf-secondary">{flagLabel(group.value)} ×{group.count}</span>{' '}
        {/each}
        {@render moreCount(counts)}
    </p>
{/snippet}

<!-- The «leave» segment takes twice the room of «Yes» and «No» (81 U45): its word is the longest, theirs the shortest. -->
{#snippet triState(field: 'active' | 'is_benchmark', labelId: string, value: Tri, set: (next: Tri) => void)}
    <div role="radiogroup" aria-labelledby={labelId} class="inline-flex w-full overflow-hidden rounded-lg border border-lf-input" data-testid="asset-bulk-{field}" data-state={value} data-modified={value !== 'leave' ? 'true' : 'false'}>
        {#each TRI_OPTIONS as option (option)}
            <button
                type="button"
                role="radio"
                aria-checked={value === option}
                data-testid="asset-bulk-{field}-{option}"
                class="min-w-0 {option === 'leave' ? 'flex-[2]' : 'flex-1'} truncate px-2 py-1.5 text-xs font-medium transition-colors focus-visible:outline-lf-focus {value === option ? 'bg-lf-checked text-lf-on-checked' : 'bg-lf-field text-lf-secondary hover:bg-lf-hover'}"
                onclick={() => set(option)}
            >
                {triLabel(option)}
            </button>
        {/each}
    </div>
{/snippet}

{#snippet removeButton(label: string, tone: 'block' | 'warning', testId: string, ids: number[])}
    <Button {label} variant="chip" tone={tone === 'block' ? 'danger' : 'warning'} size="sm" compact data-testid={testId} onclick={() => removeFromEdit(ids)} />
{/snippet}

{#snippet verifyBanners()}
    {#if saveFailure}
        <TransactionResultBanner variant="error" title={$t('assets.bulkEdit.saveFailedTitle')} subtitle={saveFailure === 'error' ? saveError : $t('assets.bulkEdit.saveFailedBody')} testId="asset-bulk-save-failed" />
    {/if}
    {#if verifyRun === 'failed'}
        <TransactionResultBanner variant="error" title={$t('assets.bulkEdit.verifyFailed')} subtitle={verifyError} testId="asset-bulk-verify-failed" />
    {/if}
    {#if verify}
        {#each verify.blocks as group (group.code)}
            {@const ids = affectedIds(group)}
            <TransactionResultBanner
                variant="error"
                title={group.code === 'indexWithTransactions' ? $t('assets.bulkEdit.blockIndexTitle') : $t('assets.bulkEdit.blockOtherTitle')}
                subtitle={group.code === 'indexWithTransactions' ? $t('assets.bulkEdit.blockIndexBody', {values: {count: ids.length}}) : $t('assets.bulkEdit.blockOtherBody')}
                testId="asset-bulk-block-{group.code}"
            >
                <ul class="list-disc space-y-0.5 pl-4 text-sm" data-testid="asset-bulk-block-{group.code}-rows">
                    {#each group.entries as entry, at (entry.assetId + ':' + at)}
                        <li data-asset-id={entry.assetId}>
                            {#if group.code === 'indexWithTransactions'}
                                {$t('assets.bulkEdit.blockIndexRow', {values: {name: entry.name, count: Number(paramText(group, at, 'tx_count')) || 0}})}
                            {:else}
                                {entry.name}: {patchIssueMessage(entry.issue, $t)}
                            {/if}
                        </li>
                    {/each}
                </ul>
                <div class="mt-2">{@render removeButton($t('assets.bulkEdit.removeBlocked', {values: {count: ids.length}}), 'block', `asset-bulk-block-${group.code}-remove`, ids)}</div>
            </TransactionResultBanner>
        {/each}
        {#each warningGroups as group (group.code)}
            {@const ids = affectedIds(group)}
            <TransactionResultBanner
                variant="warning"
                title={group.code === 'assetFamilyChange' ? $t('assets.bulkEdit.warnFamilyTitle', {values: {count: ids.length}}) : $t('assets.bulkEdit.warnOtherTitle')}
                subtitle={group.code === 'assetFamilyChange' ? $t('assets.bulkEdit.warnFamilyNote') : ''}
                testId="asset-bulk-warning-{group.code}"
            >
                <ul class="list-disc space-y-0.5 pl-4 text-sm" data-testid="asset-bulk-warning-{group.code}-rows">
                    {#each group.entries as entry, at (entry.assetId + ':' + at)}
                        <li data-asset-id={entry.assetId}>
                            {#if group.code === 'assetFamilyChange'}
                                {$t('assets.bulkEdit.warnFamilyRow', {values: {name: entry.name, from: typeLabel(paramText(group, at, 'from')), to: typeLabel(paramText(group, at, 'to'))}})}
                            {:else}
                                {entry.name}: {patchIssueMessage(entry.issue, $t)}
                            {/if}
                        </li>
                    {/each}
                </ul>
                <div class="mt-2 flex flex-wrap gap-2">
                    {@render removeButton($t('assets.bulkEdit.removeFromEdit'), 'warning', `asset-bulk-warning-${group.code}-remove`, ids)}
                    <Button label={$t('assets.bulkEdit.warnOk')} variant="chip" tone="warning" size="sm" compact data-testid="asset-bulk-warning-{group.code}-ok" onclick={() => (warningsAccepted = true)} />
                </div>
            </TransactionResultBanner>
        {/each}
    {/if}
{/snippet}

<ModalBase {open} maxWidth="4xl" allowOverflow={true} onRequestClose={handleClose} {zIndex} testId="asset-bulk-edit-modal" labelledBy="asset-bulk-edit-title">
    <div class="flex max-h-[90vh] flex-col" data-testid="asset-bulk-edit" data-step={step} data-modified={modifiedCount} data-selected={selection.length} data-verify={verifyRun} data-blocked={blockedCount} data-saving={saving} data-saved={saved}>
        <!-- Header -->
        <div class="flex shrink-0 items-start justify-between gap-3 border-b border-lf-subtle px-6 py-4">
            <div class="min-w-0">
                <h2 id="asset-bulk-edit-title" class="text-lg font-semibold text-lf-primary" data-testid="asset-bulk-title">{$t(step === 'summary' ? 'assets.bulkEdit.titleSummary' : 'assets.bulkEdit.title', {values: {count: selection.length}})}</h2>
                <p class="mt-0.5 text-sm text-lf-muted" data-testid="asset-bulk-subtitle">
                    {#if step === 'summary'}
                        {$t('assets.bulkEdit.subtitleSummary')}
                    {:else if modifiedCount > 0}
                        {$t('assets.bulkEdit.subtitleChanged', {values: {fields: modifiedCount, assets: summary.changing}})}
                    {:else}
                        {$t('assets.bulkEdit.subtitle')}
                    {/if}
                </p>
            </div>
            <div class="flex shrink-0 items-center gap-2">
                {#if modifiedCount > 0 && step === 'fields'}
                    <Button label={$t('common.undoAll')} icon={Undo} display="icon" variant="ghost-strong" data-testid="asset-bulk-reset-all" onclick={resetAll} />
                {/if}
                <CloseButton data-testid="asset-bulk-close" onclick={handleClose} />
            </div>
        </div>

        <!-- Body -->
        <!-- The body scrolls (wheel, touch, keyboard) with the bar hidden: the shared `scrollbar-hidden` of app.css. A scrollable region the keyboard can reach and scroll (tab stop, focus ring). -->
        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div class="scrollbar-hidden min-h-0 flex-1 space-y-5 overflow-y-auto px-6 py-4 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-lf-focus" role="region" aria-labelledby="asset-bulk-edit-title" tabindex="0" data-testid="asset-bulk-body">
            <!-- Steps -->
            <ol class="flex items-center gap-3 text-xs font-medium" data-testid="asset-bulk-steps">
                <li class="flex items-center gap-1.5 {step === 'fields' ? 'text-lf-primary' : 'text-lf-muted'}" data-testid="asset-bulk-step-fields" data-active={step === 'fields'}>
                    <span class="flex h-5 w-5 items-center justify-center rounded-full text-[11px] {step === 'fields' ? 'bg-lf-checked text-lf-on-checked' : 'bg-lf-neutral text-lf-muted'}">{step === 'fields' ? '1' : '✓'}</span>
                    {$t('assets.bulkEdit.stepFields')}
                </li>
                <li class="flex items-center gap-1.5 {step === 'summary' ? 'text-lf-primary' : 'text-lf-muted'}" data-testid="asset-bulk-step-summary" data-active={step === 'summary'}>
                    <span class="flex h-5 w-5 items-center justify-center rounded-full text-[11px] {step === 'summary' ? 'bg-lf-checked text-lf-on-checked' : 'bg-lf-neutral text-lf-muted'}">2</span>
                    {$t('assets.bulkEdit.stepSummary')}
                </li>
            </ol>

            <!-- «Verify now»: the blocks first, the warnings after; nothing at all when the check finds nothing -->
            <div class="space-y-2" data-testid="asset-bulk-verify-banners">
                {#if !saved}
                    {@render verifyBanners()}
                {/if}
            </div>

            {#if step === 'fields'}
                <!-- Selected assets -->
                <div data-testid="asset-bulk-selected">
                    <div class="mb-1.5 flex items-center gap-2">
                        <span class="text-xs font-semibold uppercase tracking-wider text-lf-muted">{$t('assets.bulkEdit.selected', {values: {count: selection.length}})}</span>
                        {#if assets.length > CHIPS_SHOWN}
                            <Button label={showAllSelected ? $t('assets.bulkEdit.showLess') : $t('assets.bulkEdit.showAll')} variant="link" size="sm" expanded={showAllSelected} data-testid="asset-bulk-selected-toggle" onclick={() => (showAllSelected = !showAllSelected)} />
                        {/if}
                    </div>
                    <div class="flex flex-wrap gap-1.5">
                        {#each shownSelected as asset (asset.id)}
                            <span
                                class="inline-flex max-w-[16rem] items-center rounded-full bg-lf-panel px-2.5 py-0.5 text-xs {removedIds.includes(asset.id) ? 'text-lf-muted line-through' : 'text-lf-secondary'}"
                                data-testid="asset-bulk-selected-chip"
                                data-asset-id={asset.id}
                                data-removed={removedIds.includes(asset.id) ? 'true' : 'false'}
                            >
                                <span class="truncate">{asset.display_name}</span>
                            </span>
                        {/each}
                        {#if !showAllSelected && assets.length > CHIPS_SHOWN}
                            <span class="inline-flex items-center rounded-full bg-lf-panel px-2.5 py-0.5 text-xs text-lf-muted" data-testid="asset-bulk-selected-more">{$t('assets.bulkEdit.more', {values: {count: assets.length - CHIPS_SHOWN}})}</span>
                        {/if}
                    </div>
                </div>

                <!-- Zone: Details and classification. One grid: the icon on the left over two rows, User URL and Type stacked on
                     the right on one column; in every field the label row, then the control (with its Undo), then «Now» under it.
                     The icon block (label, round button, «Remove icon», «Now») is centred on one axis, and on a wide window in the
                     middle of the two rows beside it (81 U44); on a phone it sits above the fields, centred in the window. -->
                <section class="rounded-xl border border-lf-subtle bg-lf-card p-4" data-testid="asset-bulk-zone-details">
                    <h3 class="mb-3 text-xs font-semibold uppercase tracking-wider text-lf-muted">{$t('assets.bulkEdit.zoneDetails')}</h3>
                    <div class="grid grid-cols-1 gap-x-6 gap-y-4 sm:grid-cols-[minmax(0,14rem)_minmax(0,1fr)]">
                        <div class="flex flex-col items-center text-center sm:row-span-2 sm:self-center" data-testid="asset-bulk-field-icon_url" data-modified={isModified('icon_url') ? 'true' : 'false'}>
                            <div class="w-full [&>div]:justify-center">{@render fieldHead('icon_url', $t('common.icon'), undefined, 'asset-bulk-icon-label')}</div>
                            <!-- The round button is the block's centre: its Undo hangs beside it, out of the flow, so it does not push it off the axis -->
                            <div class="relative flex items-center justify-center">
                                <!-- An avatar in a ghost pill (BTN-5d): the picture, its hover veil and the dashed ring of «no icon» are
                                     the button's `leading`, a 64 px disc of their own; the button carries the name and the behaviour. -->
                                <Button label={$t('assets.bulkEdit.iconPick')} display="icon" variant="ghost" pill class="h-16 w-16" data-testid="asset-bulk-icon-pick" onclick={() => (showImagePicker = true)}>
                                    {#snippet leading()}
                                        <span class="group relative flex h-16 w-16 shrink-0 items-center justify-center rounded-full {iconUrl ? '' : 'border-2 border-dashed border-lf-input text-lf-muted hover:border-lf-input-hover'}">
                                            {#if iconUrl}
                                                <AssetIcon {iconUrl} size="lg" />
                                                <span class="absolute inset-0 flex items-center justify-center rounded-full bg-lf-overlay opacity-0 transition-opacity group-hover:opacity-100">
                                                    <Upload class="text-lf-on-overlay" size={16} />
                                                </span>
                                            {:else if clearIcon}
                                                <Ban size={20} />
                                            {:else}
                                                <Upload size={20} />
                                            {/if}
                                        </span>
                                    {/snippet}
                                </Button>
                                <span class="absolute left-full top-1/2 ml-2 -translate-y-1/2">{@render undoSlot('icon_url')}</span>
                            </div>
                            {#if current.icon.with > 0}
                                <Button label={$t('assets.bulkEdit.removeIcon')} icon={Trash2} pressed={clearIcon} tone="danger" size="sm" compact class="mt-2" data-testid="asset-bulk-icon-remove" onclick={toggleClearIcon} />
                            {/if}
                            <p class="mt-1 text-[11px] text-lf-muted" data-testid="asset-bulk-icon_url-now">
                                {$t('assets.bulkEdit.now')}
                                {$t('assets.bulkEdit.nowIcon', {values: {withIcon: current.icon.with, without: current.icon.without}})}
                            </p>
                            {@render impactLine('icon_url')}
                        </div>
                        <div data-testid="asset-bulk-field-user_url" data-modified={isModified('user_url') ? 'true' : 'false'}>
                            {@render fieldHead('user_url', $t('assets.provider.userUrl'), 'asset-bulk-user-url')}
                            <div class="flex items-center gap-2">
                                <input
                                    id="asset-bulk-user-url"
                                    type="text"
                                    bind:value={userUrl}
                                    disabled={clearUserUrl}
                                    placeholder={clearUserUrl ? $t('assets.bulkEdit.toBeRemoved') : urlPlaceholder}
                                    data-testid="asset-bulk-user-url"
                                    class="min-w-0 flex-1 rounded-lg border border-lf-input bg-lf-field px-3 py-2 text-sm text-lf-primary placeholder:text-lf-placeholder hover:border-lf-input-hover focus:border-lf-focus focus:outline-none focus:ring-2 focus:ring-lf-focus/50 disabled:cursor-not-allowed disabled:opacity-60"
                                />
                                {#if current.user_url.distinct > 0}
                                    <Button label={$t('assets.bulkEdit.removeUrl')} icon={Trash2} pressed={clearUserUrl} tone="danger" size="sm" data-testid="asset-bulk-user-url-remove" onclick={toggleClearUserUrl} />
                                {/if}
                                {@render undoSlot('user_url')}
                            </div>
                            <p class="mt-1 text-[11px] text-lf-muted" data-testid="asset-bulk-user_url-now">
                                {$t('assets.bulkEdit.now')}
                                {$t('assets.bulkEdit.nowUrl', {values: {distinct: current.user_url.distinct, empty: current.user_url.empty}})}
                            </p>
                            {@render impactLine('user_url')}
                        </div>
                        <div class={blockedOf('asset_type') > 0 ? 'rounded-lg border border-lf-danger p-2' : ''} data-testid="asset-bulk-field-asset_type" data-modified={isModified('asset_type') ? 'true' : 'false'} data-blocked={blockedOf('asset_type')}>
                            {@render fieldHead('asset_type', $t('common.type'), undefined, 'asset-bulk-type-label')}
                            <div class="flex items-center gap-2">
                                <div class="min-w-0 flex-1">
                                    <AssetTypeSelect bind:value={assetType} testId="asset-bulk-type" placeholder={typePlaceholder} />
                                </div>
                                {@render undoSlot('asset_type')}
                            </div>
                            <p class="mt-1 flex flex-wrap items-center gap-1 text-[11px] text-lf-muted" data-testid="asset-bulk-asset_type-now">
                                {$t('assets.bulkEdit.now')}
                                {#each current.asset_type.shown as group (group.value)}
                                    <span class="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-medium {assetTypeBadgeClass(group.value)}" data-testid="asset-bulk-now-type" data-asset-type={group.value}>
                                        <img src={getAssetTypeIconUrl(group.value)} alt="" class="h-3.5 w-3.5 object-contain" />
                                        {$t(`assets.types.${group.value}`)} ×{group.count}
                                    </span>
                                {/each}
                                {@render moreCount(current.asset_type)}
                            </p>
                            {@render impactLine('asset_type')}
                        </div>
                    </div>
                </section>

                <!-- Zone: Price and status -->
                <section class="rounded-xl border border-lf-subtle bg-lf-card p-4" data-testid="asset-bulk-zone-price">
                    <h3 class="mb-3 text-xs font-semibold uppercase tracking-wider text-lf-muted">{$t('assets.bulkEdit.zonePrice')}</h3>
                    <div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
                        <div data-testid="asset-bulk-field-quote_base_quantity" data-modified={isModified('quote_base_quantity') ? 'true' : 'false'}>
                            {@render fieldHead('quote_base_quantity', $t('assets.modal.quoteBaseQuantity'), 'asset-bulk-quote-base')}
                            <div class="flex items-center gap-2">
                                <input
                                    id="asset-bulk-quote-base"
                                    type="text"
                                    inputmode="numeric"
                                    bind:value={quoteBaseInput}
                                    placeholder={$t('assets.bulkEdit.leave')}
                                    aria-invalid={quoteBaseError !== ''}
                                    data-testid="asset-bulk-quote-base"
                                    class="min-w-0 flex-1 rounded-lg border bg-lf-field px-3 py-2 text-sm text-lf-primary placeholder:text-lf-placeholder focus:outline-none focus:ring-2 {quoteBaseError
                                        ? 'border-lf-danger focus:ring-lf-danger/50'
                                        : 'border-lf-input hover:border-lf-input-hover focus:border-lf-focus focus:ring-lf-focus/50'}"
                                />
                                {@render undoSlot('quote_base_quantity')}
                            </div>
                            {#if quoteBaseError}
                                <p class="mt-1 text-[11px] text-lf-danger" data-testid="asset-bulk-quote-base-error">{$t(quoteBaseError)}</p>
                            {/if}
                            <p class="mt-1 text-[11px] text-lf-muted" data-testid="asset-bulk-quote_base_quantity-now">
                                {$t('assets.bulkEdit.now')}
                                {#each current.quote_base_quantity.shown as group (group.value)}
                                    <span class="text-lf-secondary">{group.value} ×{group.count}</span>{' '}
                                {/each}
                                {@render moreCount(current.quote_base_quantity)}
                            </p>
                            {@render impactLine('quote_base_quantity')}
                        </div>
                        <div data-testid="asset-bulk-field-active" data-modified={isModified('active') ? 'true' : 'false'}>
                            {@render fieldHead('active', $t('common.active'), undefined, 'asset-bulk-active-label')}
                            <div class="flex items-center gap-2">
                                <div class="min-w-0 flex-1">{@render triState('active', 'asset-bulk-active-label', active, (next) => (active = next))}</div>
                                {@render undoSlot('active')}
                            </div>
                            <div class="mt-1">{@render nowFlags('active', current.active)}</div>
                            {@render impactLine('active')}
                        </div>
                        <div data-testid="asset-bulk-field-is_benchmark" data-modified={isModified('is_benchmark') ? 'true' : 'false'}>
                            {@render fieldHead('is_benchmark', $t('assets.modal.benchmark'), undefined, 'asset-bulk-benchmark-label')}
                            <div class="flex items-center gap-2">
                                <div class="min-w-0 flex-1">{@render triState('is_benchmark', 'asset-bulk-benchmark-label', benchmark, (next) => (benchmark = next))}</div>
                                {@render undoSlot('is_benchmark')}
                            </div>
                            <div class="mt-1">{@render nowFlags('is_benchmark', current.is_benchmark)}</div>
                            {@render impactLine('is_benchmark')}
                        </div>
                    </div>
                </section>
            {:else}
                <AssetBulkSummary summary={shownSummary} warnedIds={saved ? [] : warnedIds} blockedIds={saved ? [] : blockedIds} />
            {/if}
        </div>

        <!-- Footer -->
        {#if step === 'fields'}
            <div class="flex shrink-0 flex-wrap items-center justify-between gap-3 border-t border-lf-subtle px-6 py-4" data-testid="asset-bulk-footer-fields">
                <div class="flex items-center gap-2">
                    <Button label={$t('transactions.validate.now')} variant="ghost-strong" disabled={!canContinue} busy={verifyRun === 'running'} data-testid="asset-bulk-verify" onclick={handleVerify}>
                        {#snippet leading()}⚡{/snippet}
                    </Button>
                    {#if verifyRun === 'running'}
                        <span class="text-[11px] text-lf-muted" data-testid="asset-bulk-verifying">{$t('transactions.validate.validating')}</span>
                    {/if}
                </div>
                <div class="flex flex-wrap items-center justify-end gap-3">
                    <Button label={$t('common.cancel')} data-testid="asset-bulk-cancel" onclick={handleClose} />
                    <Button label={$t('assets.bulkEdit.continue')} variant="primary" disabled={!canContinue || verifyRun === 'running'} data-testid="asset-bulk-continue" onclick={handleContinue} />
                </div>
            </div>
        {:else}
            <div class="flex shrink-0 flex-wrap items-center justify-between gap-3 border-t border-lf-subtle px-6 py-4" data-testid="asset-bulk-footer-summary">
                <Button label={$t('common.back')} variant="ghost-strong" disabled={saving} data-testid="asset-bulk-back" onclick={handleBack} />
                <div class="flex flex-wrap items-center justify-end gap-3">
                    {#if saved}
                        <span class="inline-flex items-center gap-1.5 text-sm font-medium text-lf-success" role="status" data-testid="asset-bulk-saved">
                            <Check size={16} aria-hidden="true" />
                            {$t('assets.bulkEdit.saved')}
                        </span>
                    {/if}
                    <Button label={saved ? $t('common.close') : $t('common.cancel')} disabled={saving} data-testid="asset-bulk-cancel" onclick={handleClose} />
                    <Button label={$t('assets.bulkEdit.save', {values: {count: summary.changing}})} variant="primary" disabled={!canSave} busy={saving} data-testid="asset-bulk-save" onclick={handleSave} />
                </div>
            </div>
        {/if}
    </div>
</ModalBase>

<ImagePickerWrapper open={showImagePicker} preset="asset-icon" title={$t('uploads.selectIcon')} initialUrl={iconUrl} circularPreview={false} filterImages={true} onchange={handleIconChange} oncancel={() => (showImagePicker = false)} zIndex={zIndex + 20} />
