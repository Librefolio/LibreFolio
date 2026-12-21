<!--
  ScheduleEventsTable — the asset events of a scheduled investment (INTEREST payouts, PRICE_ADJUSTMENT write-downs,
  MATURITY_SETTLEMENT), edited in a small table. The editor owns the list: every change hands it back whole.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {todayIso as todayISO} from '$lib/utils/dateOnly';
    import {Plus, X, CalendarClock} from 'lucide-svelte';
    import {Button} from '$lib/components/ui/button';
    import {SimpleSelect} from '$lib/components/ui/select';
    import SingleDatePicker from '$lib/components/ui/date/SingleDatePicker.svelte';
    import {generateUUID} from '$lib/utils/core/uuid';
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import {decimalDigitCounts, exceedsSignificantDigits, normalizeDecimalInput, NO_DECIMAL_CAP, REAL_SIGNIFICANT_DIGITS} from '$lib/utils/core/parseDecimalInput';
    import {floatDecimalText} from '$lib/utils/core/formatFixed';
    import type {AssetEventRow} from './scheduleSerialization';

    // These event types are embedded in provider_params JSON and not exposed as
    // top-level OpenAPI schemas, so they cannot be auto-generated via api-sync.
    // Source of truth: backend/app/schemas/prices.py → FAAssetEventPoint.type
    const EVENT_TYPE_OPTIONS = [
        {value: 'INTEREST', labelKey: 'assets.schedule.eventType.INTEREST'},
        {value: 'PRICE_ADJUSTMENT', labelKey: 'assets.schedule.eventType.PRICE_ADJUSTMENT'},
        {value: 'MATURITY_SETTLEMENT', labelKey: 'assets.schedule.eventType.MATURITY_SETTLEMENT'},
    ];

    interface Props {
        events: AssetEventRow[];
        /** The schedule's currency: a new event takes it. */
        currency: string;
        /** Proposed as the value of an event that becomes a maturity settlement. */
        initialValue: number;
        onchange: (events: AssetEventRow[]) => void;
        disabled?: boolean;
        readonly?: boolean;
    }

    let {events, currency, initialValue, onchange, disabled = false, readonly = false}: Props = $props();

    /** Event type options for SimpleSelect (pre-translated) */
    let eventTypeSelectOptions = $derived(EVENT_TYPE_OPTIONS.map((o) => ({value: o.value, label: $t(o.labelKey)})));

    function handleAddEvent(): void {
        onchange([
            ...events,
            {
                id: generateUUID(),
                date: todayISO(),
                type: 'INTEREST',
                value: '0',
                currency,
                notes: '',
            },
        ]);
    }

    function handleDeleteEvent(index: number): void {
        onchange(events.filter((_, i) => i !== index));
    }

    /** The events whose typed value is past the significant digits the backend stores (DF-8h-6b), by id: refused, said under the field. */
    let refusedEventValues: Record<string, boolean> = $state({});

    /**
     * A typed event value, as the field writes it (the locale's comma, group separators): normalized to a canonical
     * decimal first. A half-typed or empty text waits (the payload keeps the last decimal); past 15 significant digits
     * the value is refused, said under the field; else it is sent as that decimal.
     */
    function handleEventValueInput(index: number, id: string, typed: string): void {
        const normalized = normalizeDecimalInput(typed);
        if (decimalDigitCounts(normalized) === null) return;
        const refused = exceedsSignificantDigits(normalized, REAL_SIGNIFICANT_DIGITS);
        refusedEventValues = {...refusedEventValues, [id]: refused};
        if (!refused) handleEventFieldChange(index, 'value', normalized);
    }

    function handleEventFieldChange(index: number, field: keyof AssetEventRow, val: any): void {
        const next = events.map((e, i) => {
            if (i !== index) return e;
            const updated = {...e, [field]: val};
            // Pre-fill value with initialValue when switching to MATURITY_SETTLEMENT
            if (field === 'type' && val === 'MATURITY_SETTLEMENT') {
                updated.value = floatDecimalText(initialValue) ?? '0';
                // the value is replaced: a refusal of the text typed before no longer applies
                if (refusedEventValues[e.id]) refusedEventValues = {...refusedEventValues, [e.id]: false};
            }
            return updated;
        });
        onchange(next);
    }
</script>

<!-- Asset Events Section -->
<div class="space-y-2">
    <div class="flex items-center justify-between">
        <div class="flex items-center gap-1.5">
            <CalendarClock size={14} class="text-lf-muted" />
            <span class="text-xs font-medium text-lf-muted">{$t('assets.schedule.assetEvents')}</span>
        </div>
        {#if !readonly && !disabled}
            <Button label={$t('assets.schedule.addEvent')} icon={Plus} display="auto" hideWordBelow="sm" size="xs" data-testid="schedule-add-event" onclick={handleAddEvent} />
        {/if}
    </div>
    {#if events.length > 0}
        <div class="border border-lf-subtle rounded-lg overflow-hidden">
            <table class="w-full text-xs">
                <thead class="bg-lf-panel">
                    <tr>
                        <th class="px-2 py-1.5 text-left font-medium text-lf-muted">{$t('common.date')}</th>
                        <th class="px-2 py-1.5 text-left font-medium text-lf-muted">{$t('common.type')}</th>
                        <th class="px-2 py-1.5 text-left font-medium text-lf-muted">{$t('common.value')}</th>
                        <th class="px-2 py-1.5 text-left font-medium text-lf-muted">{$t('common.notes')}</th>
                        <th class="px-2 py-1.5 w-8"></th>
                    </tr>
                </thead>
                <tbody>
                    {#each events as evt, idx}
                        <tr class="border-t border-lf-subtle" data-testid="schedule-event-row" data-event-index={idx}>
                            <td class="px-2 py-1">
                                <SingleDatePicker value={evt.date} label="" compact={true} allowFuture={true} onchange={(d) => handleEventFieldChange(idx, 'date', d)} />
                            </td>
                            <td class="px-2 py-1 min-w-[130px]">
                                <SimpleSelect value={evt.type} options={eventTypeSelectOptions} compact={true} onchange={(v) => handleEventFieldChange(idx, 'type', v)} />
                            </td>
                            <td class="px-2 py-1">
                                <!-- DF-8h-6b: an exact decimal, every decimal place within 15 significant digits, kept as text -->
                                <ExactDecimalInput
                                    value={evt.value}
                                    testid="schedule-event-value-{idx}"
                                    step={evt.type === 'MATURITY_SETTLEMENT' ? '100' : '0.01'}
                                    maxIntegerDigits={15}
                                    maxFractionDigits={NO_DECIMAL_CAP}
                                    allowNegative
                                    externalInvalid={refusedEventValues[evt.id] === true}
                                    ariaErrormessage={refusedEventValues[evt.id] ? `schedule-event-value-significant-error-${idx}` : undefined}
                                    onchange={(typed) => handleEventValueInput(idx, evt.id, typed)}
                                    disabled={disabled || readonly}
                                    className="!rounded !px-1 !py-0.5 text-xs"
                                />
                                {#if refusedEventValues[evt.id]}
                                    <p id="schedule-event-value-significant-error-{idx}" class="mt-0.5 text-[10px] text-lf-danger" data-testid="schedule-event-value-significant-error-{idx}">
                                        {$t('transactions.errors.significantDigitsExceeded', {values: {max: REAL_SIGNIFICANT_DIGITS}})}
                                    </p>
                                {/if}
                            </td>
                            <td class="px-2 py-1">
                                <input
                                    type="text"
                                    data-testid="schedule-event-notes-{idx}"
                                    value={evt.notes}
                                    placeholder="optional"
                                    oninput={(e) => handleEventFieldChange(idx, 'notes', e.currentTarget.value)}
                                    disabled={disabled || readonly}
                                    class="w-full px-1 py-0.5 text-xs border border-lf-input hover:border-lf-input-hover rounded
                                           bg-lf-field text-lf-primary placeholder:text-lf-placeholder
                                           disabled:opacity-50"
                                />
                            </td>
                            <td class="px-2 py-1">
                                {#if !readonly && !disabled}
                                    <Button label={$t('common.remove')} icon={X} display="icon" variant="danger" size="sm" data-testid="schedule-event-delete-{idx}" onclick={() => handleDeleteEvent(idx)} />
                                {/if}
                            </td>
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>
    {:else}
        <div class="text-xs text-lf-muted italic pl-1">
            {$t('assets.schedule.noEvents')}
        </div>
    {/if}
</div>
