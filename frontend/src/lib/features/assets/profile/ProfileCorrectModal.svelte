<!--
  ProfileCorrectModal — «Correggi» of one row of «Storia del dato» (PF-M2): the value of the row and the day it is true
  from. A row written by hand (or from before the profile) is changed in place; a source's row is never rewritten: the
  correction is a row by hand on the same day, which the window says. The value is edited as «Modifica i dati» edits it,
  by the voice's shape; a coupon schedule only moves its day. «Salva» is on only for a change the light checks accept
  (`profileCorrection`); the host writes it (`onsave`).

  It publishes `data-row-id` and `data-source`.

  Pattern: Svelte 5 Runes, ModalBase, colour roles only.
-->
<script lang="ts">
    import {Pencil} from 'lucide-svelte';
    import {untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {Button, CloseButton} from '$lib/components/ui/button';
    import SingleDatePicker from '$lib/components/ui/date/SingleDatePicker.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import DistributionEditor from '$lib/components/ui/input/DistributionEditor.svelte';
    import Switch from '$lib/components/ui/input/Switch.svelte';
    import CountrySearchSelect from '$lib/components/ui/select/CountrySearchSelect.svelte';
    import CurrencySearchSelect from '$lib/components/ui/select/CurrencySearchSelect.svelte';
    import SimpleSelect from '$lib/components/ui/select/SimpleSelect.svelte';
    import {correctionDraft, correctionOf, type CorrectionDraft, type CorrectionFields} from './profileCorrection';
    import type {ProfileChange} from './profileChanges';
    import type {ProfileVoice} from './profileStore';
    import ProfileVoiceLabel from './ProfileVoiceLabel.svelte';

    interface Props {
        voice: ProfileVoice;
        row: ProfileChange;
        assetName: string;
        /** Who wrote the row, as the page names it. */
        sourceName: string;
        zIndex?: number;
        onsave: (fields: CorrectionFields) => Promise<void>;
        onclose: () => void;
    }

    let {voice, row, assetName, sourceName, zIndex = 70, onsave, onclose}: Props = $props();

    /** The window is mounted for one row: its draft starts from it once. */
    let draft = $state<CorrectionDraft>(untrack(() => correctionDraft(row, voice)));
    let dateValid = $state(true);
    let saving = $state(false);

    const fromSource = $derived(row.source !== 'user' && row.source !== 'legacy');
    const correction = $derived(correctionOf(draft, row, voice));
    const savable = $derived(dateValid && correction.kind === 'changed');
    const unit = $derived(voice.shape === 'percentage' ? '%' : voice.unit ? $t(`assets.profile.units.${voice.unit}`) : '');
    const label = $derived($t(`assets.profile.voices.${voice.key}`));
    const signed = $derived(voice.sign !== 'non_negative' && voice.sign !== 'positive');
    const fieldClass = 'w-full min-w-0 rounded-lg border border-lf-input bg-lf-field px-3 py-2 text-sm text-lf-primary focus:outline-none focus:ring-2 focus:ring-lf-focus';

    function type(input: string): void {
        draft = {...draft, row: {...draft.row, input}};
    }

    function typeAmount(patch: {amount?: string | null; currency?: string | null}): void {
        draft = {...draft, row: {...draft.row, amount: {amount: null, currency: null, ...draft.row.amount, ...patch}}};
    }

    async function save(): Promise<void> {
        if (!savable || saving || correction.kind !== 'changed') return;
        saving = true;
        try {
            await onsave(correction.fields);
        } finally {
            saving = false;
        }
    }
</script>

<ModalBase open={true} maxWidth="md" allowOverflow={true} onRequestClose={onclose} {zIndex} testId="profile-correct-modal" labelledBy="profile-correct-title">
    <div class="flex max-h-[90vh] flex-col text-lf-primary" data-testid="profile-correct" data-row-id={row.id} data-source={row.source}>
        <header class="flex items-center justify-between gap-3 border-b border-lf-subtle px-4 py-4 sm:px-6">
            <h2 id="profile-correct-title" class="flex min-w-0 items-center gap-2 truncate text-lg font-semibold text-lf-primary">
                <Pencil size={16} aria-hidden="true" />
                {$t('assets.profile.changes.correct')}
                <span class="truncate text-sm font-normal text-lf-muted">· <ProfileVoiceLabel voiceKey={voice.key} {label} size={14} class="align-middle" /> · {assetName}</span>
            </h2>
            <CloseButton onclick={onclose} data-testid="profile-correct-x" />
        </header>

        <div class="space-y-4 overflow-y-auto px-4 py-4 sm:px-6">
            <div class="space-y-1">
                <span class="block text-xs font-medium text-lf-secondary">{$t('assets.profile.correct.value')}</span>
                {#if draft.row.emptied}
                    <p class="text-sm italic text-lf-muted">{$t('assets.profile.edit.stateEmptied')}</p>
                {:else if voice.shape === 'table'}
                    <p class="text-sm text-lf-muted" data-testid="profile-correct-readonly">{$t('assets.profile.correct.scheduleReadOnly', {values: {action: $t('assets.profile.tab.editData')}})}</p>
                {:else if draft.weights}
                    <DistributionEditor kind={voice.map_keys === 'sector' ? 'sector' : 'geographic'} value={draft.weights} onchange={(weights) => (draft = {...draft, weights})} hasProvider={false} zIndex={zIndex + 5} />
                {:else if voice.shape === 'choice'}
                    <SimpleSelect value={draft.row.input} options={(voice.choices ?? []).map((code) => ({value: code, label: $t(`assets.profile.choices.${voice.key}.${code}`)}))} placeholder={$t('common.select')} ariaLabel={label} testId="profile-correct-value" onchange={type} />
                {:else if voice.shape === 'currency'}
                    <CurrencySearchSelect value={draft.row.input} placeholder={$t('common.select')} ariaLabel={label} testId="profile-correct-value" onchange={type} />
                {:else if voice.shape === 'country'}
                    <CountrySearchSelect value={draft.row.input} placeholder={$t('common.select')} ariaLabel={label} testId="profile-correct-value" onchange={type} />
                {:else if voice.shape === 'date'}
                    <SingleDatePicker value={draft.row.input} label="" ariaLabel={label} inputStyle allowFuture testid="profile-correct-value" onchange={type} />
                {:else if voice.shape === 'amount'}
                    <div class="flex items-center gap-2">
                        <ExactDecimalInput value={draft.row.amount?.amount ?? ''} maxIntegerDigits={18} allowNegative={signed} ariaLabel={label} testid="profile-correct-value" onchange={(amount) => typeAmount({amount})} />
                        <div class="w-40 shrink-0">
                            <CurrencySearchSelect value={draft.row.amount?.currency ?? ''} compact ariaLabel={`${label} · ${$t('common.currency')}`} testId="profile-correct-currency" onchange={(currency) => typeAmount({currency: currency || null})} />
                        </div>
                    </div>
                {:else if voice.shape === 'number' || voice.shape === 'percentage'}
                    <div class="flex items-center gap-2">
                        <ExactDecimalInput value={draft.row.input} maxIntegerDigits={18} allowNegative={signed} ariaLabel={label} testid="profile-correct-value" onchange={type} />
                        {#if unit}<span class="shrink-0 text-sm text-lf-muted">{unit}</span>{/if}
                    </div>
                {:else if voice.key === 'description'}
                    <textarea rows="4" class={fieldClass} value={draft.row.input} aria-label={label} data-testid="profile-correct-value" oninput={(event) => type(event.currentTarget.value)}></textarea>
                {:else}
                    <input type="text" autocomplete="off" class={fieldClass} value={draft.row.input} aria-label={label} data-testid="profile-correct-value" oninput={(event) => type(event.currentTarget.value)} />
                {/if}
                {#if correction.kind === 'invalid' && dateValid}
                    <p class="text-xs text-lf-danger" data-testid="profile-correct-invalid">{$t('assets.profile.correct.valueInvalid')}</p>
                {/if}
                {#if voice.shape !== 'table'}
                    <div class="flex items-center gap-2 pt-1">
                        <Switch checked={draft.row.emptied} size="sm" label={$t('assets.profile.edit.leaveEmpty')} testId="profile-correct-empty" onchange={(emptied) => (draft = {...draft, row: {...draft.row, emptied}})} />
                        <span class="text-xs text-lf-secondary" aria-hidden="true">{$t('assets.profile.edit.leaveEmpty')}</span>
                    </div>
                {/if}
            </div>

            <div class="space-y-1">
                <span class="block text-xs font-medium text-lf-secondary">{$t('assets.profile.edit.columnSince')}</span>
                <SingleDatePicker value={draft.since} label="" ariaLabel={$t('assets.profile.edit.columnSince')} inputStyle testid="profile-correct-since" onchange={(since) => (draft = {...draft, since})} onvaliditychange={({valid}) => (dateValid = valid)} />
                <p class="text-xs text-lf-muted">{$t('assets.profile.correct.sinceHint')}</p>
            </div>

            {#if fromSource}
                <div data-testid="profile-correct-source-note">
                    <InfoBanner variant="info" message={$t('assets.profile.correct.sourceRowNote', {values: {source: sourceName}})} />
                </div>
            {/if}
        </div>

        <footer class="flex justify-end gap-2 border-t border-lf-subtle bg-lf-panel px-4 py-3 sm:px-6">
            <Button label={$t('common.cancel')} onclick={onclose} data-testid="profile-correct-cancel" />
            <Button label={$t('common.save')} variant="primary" disabled={!savable} busy={saving} onclick={save} data-testid="profile-correct-save" />
        </footer>
    </div>
</ModalBase>
