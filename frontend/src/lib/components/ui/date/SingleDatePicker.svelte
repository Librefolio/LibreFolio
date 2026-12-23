<!--
  SingleDatePicker — Single-date field: type it, or pick it from the calendar.

  The calendar icon opens a popover with one CalendarMonth (single click = select
  and close). The date itself is a text field, because reaching a date far from
  today through month arrows is slow and a user who already knows the date should
  simply be able to write it. Typed input accepts both orders and all three
  separators (see `parseTypedDate`); anything unreadable is refused: the text stays
  on screen, marked invalid, while `value` keeps the previous date — a parent that
  must not act on that date listens to `onvaliditychange`.

  Used by: DataEditor (new row date editing), transaction form, broker form.
-->
<script lang="ts">
    import {onDestroy} from 'svelte';
    import {todayIso} from '$lib/utils/dateOnly';
    import {Calendar, X} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CalendarMonth from './CalendarMonth.svelte';
    import {parseTypedDate} from '$lib/utils/core/parseTypedDate';
    import {isOutsideClick} from '$lib/utils/core/clickOutside';
    import {followSize, followViewport, placeOnScreen} from '$lib/utils/layout/anchoredPanel';
    import {dateArrowStep, resetDateArrowHold} from '$lib/utils/core/dateArrowStep';

    // =========================================================================
    // i18n
    // =========================================================================

    const WEEKDAY_KEYS = ['datePicker.weekdays.mo', 'datePicker.weekdays.tu', 'datePicker.weekdays.we', 'datePicker.weekdays.th', 'datePicker.weekdays.fr', 'datePicker.weekdays.sa', 'datePicker.weekdays.su'];

    const MONTH_KEYS = [
        'datePicker.months.january',
        'datePicker.months.february',
        'datePicker.months.march',
        'datePicker.months.april',
        'datePicker.months.may',
        'datePicker.months.june',
        'datePicker.months.july',
        'datePicker.months.august',
        'datePicker.months.september',
        'datePicker.months.october',
        'datePicker.months.november',
        'datePicker.months.december',
    ];

    let weekdayLabels: string[] = $derived(WEEKDAY_KEYS.map((k) => $_(k)));
    let monthLabels: string[] = $derived(MONTH_KEYS.map((k) => $_(k)));

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** Selected date (ISO YYYY-MM-DD) */
        value: string;
        /** Label displayed next to the icon: «Date» in the user's language when absent, none when empty (`""`). */
        label?: string;
        /** The field's accessible name, for a caller whose visible label is outside the picker. */
        ariaLabel?: string;
        /** Compact mode (smaller text) */
        compact?: boolean;
        /** Render the trigger as a full-width input-style control matching
         *  SearchSelect (`w-full px-3 py-2 text-sm`). Useful when used inside
         *  a DataTable cell or grid alongside other selectors (Bugfix-3 §U13). */
        inputStyle?: boolean;
        /** Called when user selects a date */
        onchange: (date: string) => void;
        /** Set of dates that cannot be selected */
        disabledDates?: Set<string>;
        /** Allow selecting future dates (default: false) */
        allowFuture?: boolean;
        /** Disable both the field and the calendar. */
        disabled?: boolean;
        /** Allow an existing value to be cleared. */
        clearable?: boolean;
        /** Test id for E2E targeting. */
        testid?: string;
        /**
         * Called with `{valid: false}` while the field holds text the picker refuses and the user has left it — the
         * moment the field turns red — and with `{valid: true}` otherwise. It reports once on mount and then on every
         * change; a picker that unmounts while refusing reports `{valid: true}` once more, so a parent never keeps
         * the complaint of a field that is gone. The refused text never reaches `value`: a parent that ignores this
         * keeps the previous date while the screen shows another (V-37).
         */
        onvaliditychange?: (state: {valid: boolean}) => void;
    }

    let {value = $bindable(''), label, ariaLabel, compact = false, inputStyle = false, onchange, disabledDates, allowFuture = false, disabled = false, clearable = false, testid, onvaliditychange}: Props = $props();

    /**
     * Prefix for the structural test ids. `testid` names the *input*, which is what a
     * caller cares about; the trigger and the popover derive from it so two pickers on
     * the same screen stay distinguishable. Without a caller-supplied id they fall back
     * to a shared default — fine for a screen that only has one.
     */
    let tid = $derived(testid ?? 'single-date-picker');
    let fieldLabel = $derived(label ?? $_('common.date'));
    /** The icons keep today's sizes: 12 px in a compact field, 14 px otherwise. */
    let iconSize = $derived<'xs' | 'sm'>(compact && !inputStyle ? 'xs' : 'sm');
    /** Gives back the icon button's own padding (`p-1` for xs, `p-1.5` for sm): the field keeps its height. */
    let iconMargin = $derived(iconSize === 'xs' ? '-m-1' : '-m-1.5');

    // =========================================================================
    // State
    // =========================================================================

    let calendarOpen = $state(false);
    let calYear = $state(new Date().getFullYear());
    let calMonth = $state(new Date().getMonth());
    let inputEl = $state<HTMLInputElement | null>(null);
    let triggerEl: HTMLElement | null = $state(null);
    let popoverStyle = $state('');
    /** The open calendar's panel, measured to keep it on screen. */
    let calendarPanelEl: HTMLElement | null = $state(null);
    /** What the user is typing. `null` means the field just shows `value`. */
    let typed = $state<string | null>(null);

    let shown = $derived(typed ?? value ?? '');
    let typedIso = $derived(typed === null ? null : parseTypedDate(typed));
    /** The raw fact: the text does not read as a date this picker would accept. */
    let typedUnparseable = $derived(typed !== null && typed.trim() !== '' && !isSelectable(typedIso));
    /**
     * A half-typed date is not a mistake, it is a date in progress: `2024-08-0` fails to
     * parse for exactly as long as it takes to press one more key. Complaining on every
     * keystroke painted the field red for the whole time the user was typing it
     * *correctly* — from `2` all the way to the last digit.
     *
     * So the complaint is armed only when the user leaves the value as it stands: blur,
     * or Enter. It is disarmed again the moment they resume editing, because at that
     * point the text is in progress once more.
     */
    let validationArmed = $state(false);
    let typedInvalid = $derived(validationArmed && typedUnparseable);
    /** What the calendar highlights: the date being typed as soon as it reads as one. */
    let previewIso = $derived(isSelectable(typedIso) ? typedIso : value);

    $effect(() => {
        inputEl?.setCustomValidity(typedUnparseable ? $_('datePicker.invalidDate') : '');
    });

    /** The validity last reported to `onvaliditychange`; `null` until the first report. Not reactive on purpose. */
    let reportedValid: boolean | null = null;
    $effect(() => {
        const valid = !typedInvalid;
        if (valid === reportedValid) return;
        reportedValid = valid;
        onvaliditychange?.({valid});
    });
    onDestroy(() => {
        if (reportedValid === false) onvaliditychange?.({valid: true});
    });

    // =========================================================================
    // Helpers
    // =========================================================================

    /**
     * The same gates the calendar applies to a day cell, applied to a typed date:
     * a field that accepts what the calendar greys out would be a way around the rule.
     */
    function isSelectable(iso: string | null): iso is string {
        if (!iso) return false;
        if (disabledDates?.has(iso)) return false;
        if (!allowFuture && iso > todayIso()) return false;
        return true;
    }

    /**
     * Reads what the user typed.
     *
     * Text the picker will not accept is *kept on screen* instead of being discarded.
     * Throwing it away silently put the previous value back with no explanation, so
     * "I mistyped" and "I typed a date this field refuses" looked identical — nothing
     * on screen said which. Now the refused text stays, and the caller arms the
     * warning, so leaving the field is where the user finds out.
     *
     * Escape remains the way to abandon an edit, and an empty field is read as exactly
     * that: nothing was refused, so the stored value comes back.
     */
    function commitTyped() {
        if (typed === null) return;
        if (typed.trim() === '') {
            if (clearable && value !== '') {
                value = '';
                onchange('');
            }
            typed = null;
            validationArmed = false;
            return;
        }
        const parsed = parseTypedDate(typed);
        if (isSelectable(parsed)) {
            if (parsed !== value) {
                value = parsed;
                onchange(parsed);
            }
            typed = null;
            return;
        }
    }

    function clearValue(event: MouseEvent) {
        event.stopPropagation();
        if (disabled || !clearable || value === '') return;
        value = '';
        typed = null;
        validationArmed = false;
        closeCalendar();
        onchange('');
    }

    /** The calendar's size for its placement: 280 px wide (`w-[280px]`), counted 330 high; the measured height counts when it is larger. */
    const CALENDAR = {width: 280, height: 330};

    /**
     * The placement engine (FS-P3): 4 px under the field, or over it when the room below (less 8 px) is under the
     * calendar's height and the room above is larger; its left edge on the field's, 4 px from both side edges. Always all
     * on screen, 8 px from the top and bottom edges (`placeOnScreen`, FM-5c).
     */
    function updatePopoverPosition() {
        if (!triggerEl) return;
        popoverStyle = `${placeOnScreen(triggerEl, calendarPanelEl, CALENDAR, {gap: 4, margin: 8, crossMargin: 4})} z-index: 9999;`;
    }

    function openCalendar() {
        if (disabled) return;
        const anchor = previewIso || value;
        if (anchor) {
            const [y, m] = anchor.split('-').map(Number);
            calYear = y;
            calMonth = m - 1;
        } else {
            const now = new Date();
            calYear = now.getFullYear();
            calMonth = now.getMonth();
        }
        // Positioned *before* it is shown: the popover is `position: fixed` only once
        // `popoverStyle` is set, so opening first would paint one frame in the document
        // flow, on top of the field. The frame after is for anything that moved since.
        updatePopoverPosition();
        calendarOpen = true;
        requestAnimationFrame(updatePopoverPosition);
    }

    function closeCalendar() {
        calendarOpen = false;
    }

    // Follow the field on scroll (needed when embedded inside another fixed popover) and resize.
    // Close once a scroll takes the field out of the viewport.
    $effect(() => {
        if (!calendarOpen || !triggerEl) return;
        return followViewport((event) => {
            const rect = triggerEl!.getBoundingClientRect();
            if (event?.type === 'scroll' && (rect.bottom < 0 || rect.top > window.innerHeight)) {
                closeCalendar();
            } else {
                updatePopoverPosition();
            }
        });
    });

    $effect(() => {
        if (!calendarPanelEl) return;
        return followSize(calendarPanelEl, updatePopoverPosition);
    });

    function handleDayClick(iso: string) {
        value = iso;
        typed = null;
        calendarOpen = false;
        onchange(iso);
    }

    /**
     * Typing is the fast path, but the calendar is what tells the user *which* date they
     * actually wrote — "07/08" reads differently to everyone. It follows along, so a
     * misread is visible before it is committed.
     */
    function syncCalendarToTyped() {
        if (!calendarOpen || !isSelectable(typedIso)) return;
        const [y, m] = typedIso.split('-').map(Number);
        calYear = y;
        calMonth = m - 1;
    }

    /**
     * Arrow keys step the date, accelerating while held: day, then month, then year,
     * then tens and hundreds of years. Reaching a birth date or a decade-old boundary
     * through the month arrows of the calendar is otherwise a long click session.
     */
    function stepDate(e: KeyboardEvent) {
        const next = dateArrowStep(e, isSelectable(typedIso) ? typedIso : value || null, todayIso());
        if (next === null) return false;
        // The same ceiling the calendar enforces: arrows are a stepper, and a stepper
        // stops at its bound instead of walking past it into an invalid state.
        typed = !allowFuture && next > todayIso() ? todayIso() : next;
        syncCalendarToTyped();
        if (!calendarOpen) openCalendar();
        return true;
    }

    function handleInputKeydown(e: KeyboardEvent) {
        if (stepDate(e)) return;
        if (e.key === 'Enter') {
            e.preventDefault();
            // Enter commits and puts the calendar away; pressing it again asks for it back,
            // which is the only way to reopen it without leaving and re-entering the field.
            if (calendarOpen) {
                // Enter says "this is my answer", so an answer that does not read as a
                // date is now worth complaining about — same moment as leaving the field.
                validationArmed = true;
                commitTyped();
                closeCalendar();
            } else {
                openCalendar();
            }
        } else if (e.key === 'Escape') {
            typed = null;
            validationArmed = false;
        }
    }

    function handleClickOutside(e: MouseEvent) {
        // The isConnected guard (target detached before the click — a nested
        // SimpleSelect option removed on mousedown) now lives in isOutsideClick.
        // The list of the month select is the calendar's too, though moved to the document body.
        if (isOutsideClick(e.target, (el) => !!el.closest('.sdp-popover') || !!el.closest('.sdp-trigger') || !!el.closest('[data-simpleselect-dropdown]'))) {
            closeCalendar();
        }
    }

    // Close on click outside — use mousedown in capture phase to avoid stopPropagation issues
    $effect(() => {
        if (!calendarOpen) return;
        const handler = (e: MouseEvent) => handleClickOutside(e);
        document.addEventListener('mousedown', handler, true);
        return () => document.removeEventListener('mousedown', handler, true);
    });

    function handleKeydown(e: KeyboardEvent) {
        if (e.key === 'Escape' && calendarOpen) closeCalendar();
    }

    // Navigation
    function prevMonth() {
        if (calMonth === 0) {
            calMonth = 11;
            calYear--;
        } else {
            calMonth--;
        }
    }

    function nextMonth() {
        if (calMonth === 11) {
            calMonth = 0;
            calYear++;
        } else {
            calMonth++;
        }
    }

    function setMonth(m: number) {
        calMonth = m;
    }

    function setYear(y: number) {
        calYear = y;
    }

    function goToToday() {
        const now = new Date();
        calYear = now.getFullYear();
        calMonth = now.getMonth();
    }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<svelte:window onkeydown={handleKeydown} />

<div class="relative sdp-trigger text-lf-primary {inputStyle ? 'block w-full' : 'inline-block'}" data-testid="{tid}-root" data-open={calendarOpen ? 'true' : 'false'} data-invalid={typedInvalid ? 'true' : 'false'}>
    <!-- The date is typed, not only picked: the calendar is one click away but is
         the slow path for anything more than a few months from today. -->
    <div
        bind:this={triggerEl}
        class="flex items-center gap-1.5 rounded-lg border bg-lf-field transition-colors {inputStyle ? 'w-full px-3 py-2 text-sm' : compact ? 'px-2 py-1' : 'px-2.5 py-1.5'} {typedInvalid
            ? 'border-lf-danger'
            : calendarOpen
              ? 'border-lf-focus ring-1 ring-lf-focus'
              : 'border-lf-input hover:border-lf-input-hover'} {disabled ? 'opacity-60' : ''}"
    >
        <!-- The icons sit inside the field (C9, dense). The calendar keeps its link colour and the size of the bare icon:
             the `link` variant has no padding. -->
        <Button
            variant="link"
            size={iconSize}
            dense
            icon={Calendar}
            display="icon"
            label={$_('datePicker.openCalendar')}
            {disabled}
            aria-expanded={calendarOpen}
            onclick={(e) => {
                e.stopPropagation();
                if (calendarOpen) closeCalendar();
                else openCalendar();
            }}
            data-testid="{tid}-calendar-button"
        />
        {#if fieldLabel}<span class="flex-shrink-0 text-[10px] font-medium tracking-wide text-lf-muted uppercase">{fieldLabel}</span>{/if}
        <input
            bind:this={inputEl}
            type="text"
            inputmode="numeric"
            autocomplete="off"
            spellcheck="false"
            aria-label={ariaLabel}
            {disabled}
            class="min-w-0 flex-1 border-none bg-transparent font-mono outline-none placeholder:text-lf-placeholder {inputStyle ? 'text-sm' : compact ? 'text-[11px]' : 'text-xs'} {typedInvalid ? 'text-lf-danger' : 'text-lf-primary'}"
            style={inputStyle ? undefined : 'width: 6.5rem'}
            value={shown}
            placeholder="YYYY-MM-DD"
            title={$_('datePicker.formatHint')}
            data-testid={testid}
            oninput={(e) => {
                typed = e.currentTarget.value;
                // Editing resumed: whatever is on screen is in progress again.
                validationArmed = false;
                syncCalendarToTyped();
            }}
            onblur={() => {
                resetDateArrowHold();
                validationArmed = true;
                commitTyped();
            }}
            oninvalid={() => {
                validationArmed = true;
            }}
            onkeyup={resetDateArrowHold}
            onkeydown={handleInputKeydown}
            onfocus={openCalendar}
            onclick={(e) => {
                e.stopPropagation();
                // Clicking the field still opens the calendar: the input is an addition to
                // the picker, not a replacement, and the click means "I want to set a date".
                if (!calendarOpen) openCalendar();
            }}
        />
        {#if clearable && shown}
            <span class="flex shrink-0 {iconMargin}">
                <Button variant="ghost" size={iconSize} dense icon={X} display="icon" label={$_('common.clear')} {disabled} onclick={clearValue} data-testid="{tid}-clear" />
            </span>
        {/if}
    </div>

    {#if calendarOpen}
        <div bind:this={calendarPanelEl} class="sdp-popover bg-lf-card rounded-xl shadow-2xl shadow-lf-shadow border border-lf-raised p-4 w-[280px] overflow-y-auto" style={popoverStyle} data-testid="{tid}-popover">
            <CalendarMonth year={calYear} month={calMonth} {weekdayLabels} {monthLabels} onDayClick={handleDayClick} onPrevMonth={prevMonth} onNextMonth={nextMonth} onSetMonth={setMonth} onSetYear={setYear} onGoToToday={goToToday} highlights={{selected: previewIso}} {disabledDates} {allowFuture} />
        </div>
    {/if}
</div>
