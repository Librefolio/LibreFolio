<!--
  DateRangePicker — Unified date range picker with custom dual-calendar popover.

  Features:
  - "Flight-style" From/To display fields in a single unified component
  - Click to open custom dual-calendar popover with SEMI-INDEPENDENT columns
    (each column has its own month/year selector, auto-swap if out of order)
  - Click any two dates → min is "from", max is "to"
  - Quick-select preset buttons: 1W, 1M, 1Y, Custom (inline editable badge) — standard segment Buttons (85 BTN-2d, C16),
    each its own pill in the spread row (a ButtonGroup would join them and break the measured one-row/two-row fill)
  - Custom window: number + granularity (days/weeks/months/years) going backwards from today
  - All presets compute "from today backwards"
  - i18n for weekdays and month names
  - Dark mode support
  - Emits change event with {start, end} dates

  Used by: FX list page, FX detail page, transaction filters, etc.
-->
<script lang="ts">
    import {addDays, todayIso} from '$lib/utils/dateOnly';
    import {tick, untrack} from 'svelte';
    import {Calendar} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import type {CalendarHighlights} from './CalendarMonth.svelte';
    import {createCalendarPair} from './calendarPair.svelte';
    import {computeCustomStart, computeStartDate, matchPreset, type CustomWindow} from './datePresets';
    import DateRangeCalendarPopover from './DateRangeCalendarPopover.svelte';
    import DateRangePresets from './DateRangePresets.svelte';
    import {attachLayoutDebugExtra, type LayoutMode} from '$lib/utils/layout/responsiveLayout.svelte';
    import {parseTypedDate} from '$lib/utils/core/parseTypedDate';
    import {isOutsideClick} from '$lib/utils/core/clickOutside';
    import {dismissOnOutsideClick, followSize, followViewport, placeOnScreen} from '$lib/utils/layout/anchoredPanel';
    import {dateArrowStep, resetDateArrowHold} from '$lib/utils/core/dateArrowStep';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    // =========================================================================
    // Types
    // =========================================================================

    export type QuickPreset = '1W' | '1M' | '3M' | '6M' | 'WTD' | 'MTD' | 'QTD' | 'YTD' | '1Y' | '2Y' | '3Y' | '5Y' | '10Y' | 'MAX';
    export type Granularity = 'days' | 'weeks' | 'months' | 'years';
    /** Which end of the range a typed field drives. */
    export type RangeField = 'start' | 'end';

    interface Props {
        /** Start date (ISO YYYY-MM-DD) */
        start: string;
        /** End date (ISO YYYY-MM-DD) */
        end: string;
        /** Active preset (if any) */
        activePreset?: QuickPreset | 'custom' | null;
        /** Show quick presets */
        showPresets?: boolean;
        /** Show custom window input */
        showCustomWindow?: boolean;
        /** Quick presets to leave out (e.g. MAX where its «all history» sentinel has no period to resolve to). Default: none. */
        excludePresets?: readonly QuickPreset[];
        /** Extra classes for the frame around the two date fields, appended to its own (e.g. an explicit height). */
        fieldsClass?: string;
        /** Show date input fields (From/To) — set false to show only presets */
        showDateFields?: boolean;
        /** Compact mode (smaller text, tighter spacing) */
        compact?: boolean;
        /** Show From/To stacked vertically instead of side by side */
        stacked?: boolean;
        /** Portal calendar popover to document.body (fixes z-index inside tables with overflow) */
        usePortal?: boolean;
        /** Allow selecting future dates (default: false) */
        allowFuture?: boolean;
        /** Root alignment: 'center' (default, unchanged) or 'start' (left-justified — for use inside a page toolbar where the whole block shouldn't float centered) */
        align?: 'center' | 'start';
        /** Max width in px for the align='start' toolbar layout WHEN the picker is in 1-row mode
         *  (default 740 — user-tuned value, was Tailwind's max-w-2xl/672 originally). Starting
         *  value only — becomes a live reactive knob internally (see debugName). Ignored when
         *  the picker is in 2-row mode (see `maxWidthTwoRow` below). */
        maxWidth?: number;
        /** Max width in px for the align='start' toolbar layout WHEN the picker is in 2-row mode
         *  (Round 10.1 — default 390, user-tuned). A single shared `maxWidth` looked fine for 1
         *  row but produced an ugly, overly-wide 2-row layout (each row much wider than its own
         *  content needs, huge `justify-between` gaps) — the 2 row-modes need their own,
         *  independently tunable cap. Only applies when `isSingleRow` is false (i.e. `layoutMode`
         *  is anything other than `'oneRow'`, or no `layoutMode` prop is used AND the internal
         *  content itself doesn't fit in `maxWidth`'s single-row budget).
         *  ⚠️ Round 13 invariant: MUST be >= the page's own `thresholds.oneColumn` value — the
         *  narrowest tier (`oneColumn`) can still present a container as wide as that threshold
         *  (it's the unconditional fallback below `stackFilters`, not its own banded tier — see
         *  responsiveLayout.svelte.ts), so a smaller `maxWidthTwoRow` artificially caps the picker
         *  (and the "Centro" content mirroring it via `effectiveMaxWidth`) narrower than the space
         *  actually available, wasting it. Pages with `oneColumn` > 390 (the default) MUST pass an
         *  explicit `maxWidthTwoRow` >= that threshold (see the 5 pages that do this today). */
        maxWidthTwoRow?: number;
        /** Current PageToolbar layoutMode (Round 10) — when provided, DIRECTLY controls whether
         *  the picker renders 1 row or 2 internal rows: 'oneRow' → 1 row, everything else → 2 rows.
         *  This is a deterministic, threshold-driven decision (via the page's `oneRow` threshold
         *  in PageToolbar), NOT autonomous content measurement — the whole point is giving the
         *  page/thresholds full control over the whole row, per explicit user request. Omit to
         *  default to 1-row (matches the pre-Round-10 default when no toolbar context exists). */
        layoutMode?: LayoutMode;
        /** Registers a live-tunable {maxWidth, maxWidthTwoRow} config on window.__lfLayouts.<debugName>.pickerConfig for console tuning (e.g. window.__lfLayouts.dashboard.pickerConfig.maxWidthTwoRow = 420) — no resize needed, recomputes immediately. Omit to skip registration. */
        debugName?: string;
        /** Optional read-out of the picker's OWN currently-applied max-width (740/maxWidth in
         *  1-row mode, 390/maxWidthTwoRow in 2-row mode) — lets a page mirror this exact value
         *  onto its own "Center" content (e.g. currency/broker row) so both stay pixel-aligned
         *  when `filtersStacked`, including while live-tuning `pickerConfig` from the console. */
        effectiveMaxWidth?: number;
        /** The length of one's own the custom badge stands for: the one it opens on, then each one applied, written before `onchange`. */
        customWindow?: CustomWindow;
        /** Read-out: a hand edit is under way (a typed date, a first day clicked), and the dates must not change under it. */
        drafting?: boolean;
        /** Called when dates change */
        onchange?: (start: string, end: string) => void;
    }

    let {
        start = $bindable(''),
        end = $bindable(''),
        activePreset = $bindable(null),
        showPresets = true,
        showCustomWindow = true,
        excludePresets = [],
        fieldsClass = '',
        showDateFields = true,
        compact = false,
        stacked = false,
        usePortal = false,
        allowFuture = false,
        align = 'center',
        maxWidth: initialMaxWidth = 740,
        maxWidthTwoRow: initialMaxWidthTwoRow = 390,
        layoutMode,
        debugName,
        // Non-undefined fallback (390 = maxWidthTwoRow default) is REQUIRED: Svelte 5 forbids
        // `bind:key={undefined}` when `key` has ANY declared fallback (even `undefined` itself)
        // — the parent's bound variable must never START as undefined, or it crashes at mount
        // with props_invalid_value. Matches PageToolbar's layoutMode/isStacked/showActionLabels
        // pattern, which all use real (non-undefined) fallbacks for the same reason.
        effectiveMaxWidth: effectiveMaxWidthOut = $bindable(390),
        customWindow = $bindable({amount: 3, granularity: 'years'}),
        drafting = $bindable(false),
        onchange,
    }: Props = $props();

    // Reactive config — mutating pickerConfig.maxWidth/maxWidthTwoRow (typically from the console
    // debug registry) resizes the picker immediately: the style binding below re-renders, the
    // browser reflows, and the ResizeObserver of the presets' row (DateRangePresets) picks up the new width on
    // its own. untrack(): both are prop-seeded initial values, not meant to track the prop
    // reactively afterward (same pattern used for thresholds/layoutDebugName in PageToolbar).
    let pickerConfig = $state({maxWidth: untrack(() => initialMaxWidth), maxWidthTwoRow: untrack(() => initialMaxWidthTwoRow)});
    const debugNameSnapshot = untrack(() => debugName);
    if (debugNameSnapshot) attachLayoutDebugExtra(debugNameSnapshot, {pickerConfig});

    // =========================================================================
    // State
    // =========================================================================

    // What the badge's editor holds: `customWindow` is the length applied.
    let customAmount = $state(untrack(() => customWindow.amount));
    let customGranularity: Granularity = $state(untrack(() => customWindow.granularity));
    let customEditing = $state(false);

    // Calendar popover state
    let calendarOpen = $state(false);
    let pendingDate: string | null = $state(null);
    let hoveredDate: string | null = $state(null);
    let triggerEl: HTMLDivElement | null = $state(null);

    /** What the user is typing in each field. `null` means the field just shows the range. */
    let typedStart = $state<string | null>(null);
    let typedEnd = $state<string | null>(null);
    let focusedField = $state<RangeField | null>(null);
    /**
     * Validation is armed on the way out of a field, not while typing in it. Blur and
     * Enter arm; `oninput` disarms; Escape and an abandoned edit reset. So a field is
     * only ever red for a value the user has walked away from, never mid-keystroke.
     */
    let startArmed = $state(false);
    let endArmed = $state(false);
    /**
     * A range being edited by hand, not yet handed to the caller. `start`/`end` are
     * bound props and pages run their fetches off them, so writing every intermediate
     * date there would fire one report request per keystroke. The draft holds the
     * range while it is being built; only the flush publishes it.
     */
    let draftStart = $state<string | null>(null);
    let draftEnd = $state<string | null>(null);
    /** True while a swap is moving focus itself, so the blur is not read as "user left". */
    let swapFollowing = false;
    let startInputEl: HTMLInputElement | null = $state(null);
    let endInputEl: HTMLInputElement | null = $state(null);
    $effect(() => {
        drafting = [typedStart, typedEnd, draftStart, draftEnd, pendingDate].some((draft) => draft !== null);
    });
    let popoverStyle = $state('');
    /** The open calendar's panel, measured to keep it on screen. */
    let calendarPanelEl: HTMLElement | null = $state(null);

    /** The two months of the open calendar, each with its own navigation. */
    const calendar = createCalendarPair();

    // =========================================================================
    // i18n Weekdays and Months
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

    // Pre-compute translated strings at top-level (Svelte 5 doesn't allow $_ inside snippets)
    let weekdayLabels: string[] = $derived(WEEKDAY_KEYS.map((k) => $_(k)));
    let monthLabels: string[] = $derived(MONTH_KEYS.map((k) => $_(k)));

    // Auto-detect which preset matches the current start/end dates (see matchPreset), so that badges
    // highlight correctly even when dates come from URL params.
    let effectivePreset = $derived(activePreset || matchPreset(start, end));

    // =========================================================================
    // Calendar click logic
    // =========================================================================

    function handleDayClick(iso: string) {
        // A second click on the pending day would close a range of one day: it is ignored, the day stays pending.
        if (iso === pendingDate) return;
        if (pendingDate === null) {
            pendingDate = iso;
        } else {
            const d1 = pendingDate;
            const d2 = iso;
            const newStart = d1 <= d2 ? d1 : d2;
            const newEnd = d1 <= d2 ? d2 : d1;
            start = newStart;
            end = newEnd;
            activePreset = null;
            pendingDate = null;
            hoveredDate = null;
            calendarOpen = false;
            discardDraft();
            onchange?.(newStart, newEnd);
        }
    }

    /** The preview follows the pointer from the pending day, but the pending day itself previews no range of one day. */
    function handleDayHover(iso: string) {
        if (!pendingDate) return;
        hoveredDate = iso === pendingDate ? null : iso;
    }

    /** Whether to use single-column layout (viewport too narrow for dual) */
    let singleColumn = $state(false);

    /**
     * The placement engine (FS-P3). Two months side by side (560 px, counted 380 high), or stacked (280 px, counted 420
     * high) when the viewport is under 576 px; the measured height counts when it is larger. 8 px from the fields and
     * from every viewport edge; under the fields, or over them when the room below is under that height and above is
     * larger; the left edge on the fields', slid back to stay inside.
     *
     * Always all on screen (FM-5b), a phone on its side included: over the fields if it must, and scrolling inside on a
     * screen shorter than itself (`placeOnScreen`). On the layer of the app's other floating panels, so the list of its
     * month select, later in the page, is drawn over it (FM-5c).
     */
    function updatePopoverPosition() {
        if (!triggerEl) return;
        const vw = window.innerWidth;
        const DUAL_W = 560;
        const MARGIN = 8;

        // Determine if single-column layout is needed
        singleColumn = vw < DUAL_W + MARGIN * 2;
        const counted = singleColumn ? {width: Math.min(280, vw - 16), height: 420} : {width: DUAL_W, height: 380};
        popoverStyle = `${placeOnScreen(triggerEl, calendarPanelEl, counted, {gap: MARGIN, margin: MARGIN})} width: ${counted.width}px; z-index: 9999;`;
    }

    function openCalendar() {
        const openStart = draftStart ?? start;
        const openEnd = draftEnd ?? end;
        calendar.openOn(openStart, openEnd);
        pendingDate = null;
        hoveredDate = null;
        calendarOpen = true;
        requestAnimationFrame(updatePopoverPosition);
    }

    function closeCalendar() {
        calendarOpen = false;
        pendingDate = null;
        hoveredDate = null;
        flushTypedRange();
    }

    /** The calendar, or the list of its month select, which is moved to the document body (`SimpleSelect`). */
    function inCalendar(el: Element): boolean {
        return !!el.closest('.drp-popover') || !!el.closest('[data-simpleselect-dropdown]');
    }

    // Follow the fields on scroll — embedded inside another fixed popover that repositions on scroll (e.g.
    // DataTableColumnFilter), or in a scrolled page or table — and on resize. Close once a scroll takes the fields
    // out of the viewport.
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

    // The panel's height is known only once drawn at its width, and changes while it is open: the line for the second
    // date, one column or two when a phone turns.
    $effect(() => {
        if (!calendarPanelEl) return;
        return followSize(calendarPanelEl, updatePopoverPosition);
    });

    // Moved to the document body (`usePortal`), the calendar had a full-screen backdrop that took the click outside and
    // kept it from anything under it (a table row, a modal's backdrop). The same, without the backdrop (FS-P3).
    $effect(() => {
        if (!calendarOpen || !usePortal) return;
        return dismissOnOutsideClick(inCalendar, () => {
            closeCalendar();
            customEditing = false;
        });
    });

    let isSingleRow = $derived(!layoutMode || layoutMode === 'oneRow');
    // Round 10.1: the picker's own max-width cap is different for 1-row vs 2-row — a single
    // shared cap looked fine on 1 row but made 2-row layouts look stretched/empty (each row much
    // wider than its own content, huge justify-between gaps). Switches automatically whenever
    // `isSingleRow` flips (e.g. crossing the `oneRow` PageToolbar threshold), no extra wiring
    // needed — the ResizeObserver of the presets' row picks up the new width on its own.
    let effectiveMaxWidth = $derived(isSingleRow ? pickerConfig.maxWidth : pickerConfig.maxWidthTwoRow);
    // Mirror onto the optional bindable prop — same one-way-export pattern as PageToolbar's
    // layoutMode/isStacked/showActionLabels (see PageToolbar.svelte). Lets a page apply this
    // EXACT value to its own "Center" content so both stay pixel-aligned, including live.
    $effect(() => {
        effectiveMaxWidthOut = effectiveMaxWidth;
    });

    function handleClickOutside(e: MouseEvent) {
        // The isConnected guard (target detached before the click — a nested
        // SimpleSelect option removed on mousedown) now lives in isOutsideClick.
        if (isOutsideClick(e.target, (el) => inCalendar(el) || !!el.closest('.drp-trigger'))) {
            closeCalendar();
            customEditing = false;
        }
    }

    function handleKeydown(e: KeyboardEvent) {
        if (e.key === 'Escape') {
            if (calendarOpen) closeCalendar();
            if (customEditing) customEditing = false;
        }
    }

    // =========================================================================
    // Handlers
    // =========================================================================

    function handlePresetClick(preset: QuickPreset) {
        activePreset = preset;
        customEditing = false;
        discardDraft();
        if (preset === 'MAX') {
            start = 'min';
            end = 'max';
            onchange?.('min', 'max');
        } else {
            const newStart = computeStartDate(preset);
            const newEnd = todayIso();
            start = newStart;
            end = newEnd;
            onchange?.(newStart, newEnd);
        }
    }

    function handleCustomApply() {
        activePreset = 'custom';
        customWindow = {amount: customAmount, granularity: customGranularity};
        const newStart = computeCustomStart(customAmount, customGranularity);
        const newEnd = todayIso();
        start = newStart;
        end = newEnd;
        discardDraft();
        onchange?.(newStart, newEnd);
    }

    // =========================================================================
    // Typed date fields
    //
    // The range is also a pair of text fields, for the same reason the single picker
    // is one: walking a calendar back to a date years away is slow, and a user who
    // already knows the date should be able to write it. Tab moves between the two,
    // the arrows step them, and driving one past the other swaps the pair rather than
    // refusing the edit.
    // =========================================================================

    let typedStartIso = $derived(typedStart === null ? null : parseTypedDate(typedStart));
    let typedEndIso = $derived(typedEnd === null ? null : parseTypedDate(typedEnd));
    let startUnparseable = $derived(typedStart !== null && typedStart.trim() !== '' && !isAcceptableDate('start', typedStartIso));
    let endUnparseable = $derived(typedEnd !== null && typedEnd.trim() !== '' && !isAcceptableDate('end', typedEndIso));
    // A field is invalid only once its validation is armed — i.e. once the user has
    // left it (blur/Enter). Half a date is unreadable too, and flagging it red while
    // it is still being typed correctly is noise, not help.
    let startInvalid = $derived(startArmed && startUnparseable);
    let endInvalid = $derived(endArmed && endUnparseable);

    /** The same ceiling the calendar applies, applied to what is typed. */
    function isSelectableDate(iso: string | null): iso is string {
        if (!iso) return false;
        if (!allowFuture && iso > todayIso()) return false;
        return true;
    }

    function otherField(which: RangeField): RangeField {
        return which === 'start' ? 'end' : 'start';
    }

    /**
     * Whether a typed or stepped date can go into a field: within the ceiling, and not the
     * other end's day. A range of one day is refused like a future date, as the calendar
     * refuses a second click on its pending day.
     */
    function isAcceptableDate(which: RangeField, iso: string | null): iso is string {
        return isSelectableDate(iso) && iso !== fieldIso(otherField(which));
    }

    /** A field's end as it stands: a date, '' (blank), or the `min`/`max` sentinel. */
    function fieldValue(which: RangeField): string {
        return which === 'start' ? (draftStart ?? start) : (draftEnd ?? end);
    }

    /** A concrete date, or '' for the `min`/`max` sentinels and blanks. */
    function concreteIso(value: string): string {
        return !value || value === 'min' || value === 'max' ? '' : value;
    }

    /** A concrete date for a field, or '' for the `min`/`max` sentinels and blanks. */
    function fieldIso(which: RangeField): string {
        return concreteIso(fieldValue(which));
    }

    /**
     * The date left typed in a field because it was the other end's day, or null. Only a
     * date the user has walked away from (armed) and the ceiling allows: anything else is
     * not waiting for the other end to move.
     */
    function waitingTypedDate(which: RangeField): string | null {
        const typed = which === 'start' ? typedStart : typedEnd;
        const armed = which === 'start' ? startArmed : endArmed;
        if (typed === null || !armed) return null;
        const parsed = parseTypedDate(typed);
        return isSelectableDate(parsed) ? parsed : null;
    }

    /**
     * What a field shows. Focused, it shows the ISO date, because that is what can be
     * edited — "08 Aug 2024" is not something anyone can usefully type over. Blurred,
     * it goes back to the formatted date the rest of the app reads.
     */
    function fieldText(which: RangeField): string {
        const typed = which === 'start' ? typedStart : typedEnd;
        if (typed !== null) return typed;
        if (focusedField === which) return fieldIso(which);
        const draft = which === 'start' ? draftStart : draftEnd;
        return displayDate(draft ?? (which === 'start' ? start : end));
    }

    /**
     * Writes one end of the range, swapping the pair when the user drives it past the
     * other. A start after its end is not a range, and refusing the edit would be the
     * worse answer: the user has said where they want that date, they simply reached
     * it from the other field. Returns whether the swap happened.
     *
     * A blank other end, or a `min`/`max` sentinel, stays as it is: an open range, from or
     * up to the date. Only two real dates swap.
     */
    function applyRangeDate(which: RangeField, iso: string): boolean {
        const other = otherField(which);
        // A date typed in the other field and refused only because it was this field's
        // day goes in now that the two differ — with this one, as a pair, so the swap
        // orders the two dates the user wrote.
        const waiting = waitingTypedDate(other);
        const takeWaiting = waiting !== null && waiting !== iso;
        if (takeWaiting) {
            if (other === 'start') typedStart = null;
            else typedEnd = null;
        }
        const otherValue = takeWaiting ? waiting : fieldValue(other);
        let nextStart = which === 'start' ? iso : otherValue;
        let nextEnd = which === 'end' ? iso : otherValue;
        let swapped = false;
        if (concreteIso(nextStart) && concreteIso(nextEnd) && nextStart > nextEnd) {
            [nextStart, nextEnd] = [nextEnd, nextStart];
            swapped = true;
        }
        draftStart = nextStart;
        draftEnd = nextEnd;
        syncCalendarToRange();
        return swapped;
    }

    /** Publishes a typed/stepped range, once the user has finished building it. */
    function flushTypedRange() {
        if (draftStart === null && draftEnd === null) return;
        const nextStart = draftStart ?? start;
        const nextEnd = draftEnd ?? end;
        draftStart = null;
        draftEnd = null;
        if (nextStart === start && nextEnd === end) return;
        start = nextStart;
        end = nextEnd;
        activePreset = null;
        onchange?.(nextStart, nextEnd);
    }

    /** Drops a draft that a preset or a calendar click has just made irrelevant, along
     *  with any half-typed text and its armed warning — those belong to the same edit
     *  the click or preset has just superseded. */
    function discardDraft() {
        draftStart = null;
        draftEnd = null;
        typedStart = null;
        typedEnd = null;
        startArmed = false;
        endArmed = false;
    }

    /** Moves both calendar halves onto the range, so the months follow the text. */
    function syncCalendarToRange() {
        calendar.followRange(fieldIso('start'), fieldIso('end'));
    }

    /** Applies a date and, when the swap moved it to the other field, follows it there. */
    async function applyAndFollow(which: RangeField, iso: string) {
        if (!applyRangeDate(which, iso)) return;
        const other: RangeField = which === 'start' ? 'end' : 'start';
        typedStart = null;
        typedEnd = null;
        focusedField = other;
        await tick();
        const el = other === 'start' ? startInputEl : endInputEl;
        // The blur this focus() causes is ours, not the user leaving the picker.
        swapFollowing = true;
        el?.focus();
        el?.setSelectionRange(el.value.length, el.value.length);
        swapFollowing = false;
    }

    function commitTypedField(which: RangeField, follow = true) {
        const typed = which === 'start' ? typedStart : typedEnd;
        if (typed === null) return;
        const parsed = parseTypedDate(typed);
        if (isAcceptableDate(which, parsed)) {
            // Accepted: clear the scratch text and let the committed value take over.
            if (which === 'start') typedStart = null;
            else typedEnd = null;
            if (follow) void applyAndFollow(which, parsed);
            else applyRangeDate(which, parsed);
        } else if (typed.trim() === '') {
            // Emptied: read as "never mind", so the stored value comes back.
            if (which === 'start') typedStart = null;
            else typedEnd = null;
        }
        // Otherwise the text is unreadable but not empty: leave it on screen, where the
        // armed warning turns it red, instead of silently reverting to the old value and
        // making "I mistyped" indistinguishable from "the field rejected my date".
    }

    function handleFieldKeydown(e: KeyboardEvent, which: RangeField) {
        const typedIso = which === 'start' ? typedStartIso : typedEndIso;
        const stepped = dateArrowStep(e, isSelectableDate(typedIso) ? typedIso : fieldIso(which) || null, todayIso());
        if (stepped !== null) {
            // Arrows are a stepper, and a stepper stops at its bound rather than
            // walking past it into a date the calendar would grey out.
            let next = !allowFuture && stepped > todayIso() ? todayIso() : stepped;
            // Nor does it stop on the other end's day, a range of one day: it goes one day
            // further the same way, and the swap still applies. When that day is a future
            // the picker refuses, the step does nothing.
            if (next === fieldIso(otherField(which))) {
                next = addDays(next, e.key === 'ArrowUp' ? 1 : -1);
                if (!isSelectableDate(next)) return;
            }
            void applyAndFollow(which, next);
            return;
        }
        if (e.key === 'Enter') {
            e.preventDefault();
            // Enter toggles: it closes a calendar that is open (applying what was
            // typed), and reopens it from the same field without reaching for the mouse.
            if (!calendarOpen) {
                openCalendar();
                return;
            }
            // Enter means "done": apply and close, without chasing the caret into the
            // other field when the value swapped. Arm first, so an unreadable value is
            // flagged on the spot rather than dropped.
            if (which === 'start') startArmed = true;
            else endArmed = true;
            commitTypedField(which, false);
            closeCalendar();
        } else if (e.key === 'Escape') {
            // Escape abandons the whole hand edit — text, draft and the armed warning.
            discardDraft();
        }
    }

    function handleFieldFocus(which: RangeField) {
        focusedField = which;
        if (!calendarOpen) openCalendar();
    }

    async function handleFieldBlur(e: FocusEvent, which: RangeField) {
        resetDateArrowHold();
        // Leaving the field arms its validation: from here a still-unreadable value is a
        // mistake worth flagging, where mid-edit it was simply unfinished.
        if (which === 'start') startArmed = true;
        else endArmed = true;
        commitTypedField(which, false);
        if (focusedField === which) focusedField = null;
        if (swapFollowing) return;
        // Moving between the two halves is still "inside the picker": the range is
        // published when focus leaves the component altogether, not on every hop.
        // `relatedTarget` is what receives focus, and it is the only reliable answer
        // during blur — `document.activeElement` is still <body> at this point.
        if (insidePicker(e.relatedTarget as HTMLElement | null)) return;
        await tick();
        if (insidePicker(document.activeElement as HTMLElement | null)) return;
        flushTypedRange();
    }

    function insidePicker(el: HTMLElement | null): boolean {
        return !!el?.closest && !!(el.closest('.drp-trigger') || el.closest('.drp-popover'));
    }

    function displayDate(iso: string): string {
        if (!iso) return '—';
        // "min" is the MAX/"All" sentinel, pending resolution to a concrete date
        // by the controller (once the real earliest date is known from backend data).
        if (iso === 'min') return $_('datePicker.resolvingStart');
        // "max" should never persist (controllers resolve it to today immediately),
        // kept only as a defensive fallback.
        if (iso === 'max') return displayDate(todayIso());
        if (compact) return iso; // YYYY-MM-DD — fits narrow cells
        const d = new Date(iso + 'T00:00:00');
        return d.toLocaleDateString(uiLocale(), {day: '2-digit', month: 'short', year: 'numeric'});
    }

    /** Highlights object for CalendarMonth instances */
    let calHighlights: CalendarHighlights = $derived.by(() => {
        const s = draftStart ?? start;
        const e = draftEnd ?? end;
        return {
            rangeStart: s === 'min' ? undefined : s || undefined,
            rangeEnd: e === 'max' ? undefined : e || undefined,
            pending: pendingDate ?? undefined,
            hovered: hoveredDate ?? undefined,
        };
    });
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<svelte:window onclick={handleClickOutside} onkeydown={handleKeydown} />

<div class="relative flex flex-col gap-1.5 text-lf-primary {align === 'start' ? 'grow self-stretch items-stretch' : 'items-center'}" style={align === 'start' ? `max-width: ${effectiveMaxWidth}px` : ''} data-testid="date-range-picker-root" data-open={calendarOpen ? 'true' : 'false'}>
    <!-- Rendered even with `showPresets` false: in align='start' mode it also holds the hidden clones it measures. -->
    <DateRangePresets {align} {isSingleRow} {layoutMode} {showPresets} {showCustomWindow} {excludePresets} {effectivePreset} bind:customAmount bind:customGranularity bind:customEditing onPreset={handlePresetClick} onCustomApply={handleCustomApply} />

    {#if showDateFields}
        <div class="relative drp-trigger w-full">
            <!-- A pair of text fields rather than a button: the calendar is still one
                 click away, but a known date should not have to be navigated to. -->
            <div
                bind:this={triggerEl}
                class="w-full flex {stacked ? 'flex-col' : ''} items-center gap-0 bg-lf-field rounded-xl border overflow-hidden transition-colors {compact ? '' : 'shadow-sm'} {calendarOpen ? 'ring-1 ring-lf-focus border-lf-focus' : 'border-lf-input hover:border-lf-input-hover'} {fieldsClass}"
            >
                <!-- A label, so the padding around the field is part of the field. -->
                <label class="{stacked ? 'w-full' : 'flex-1'} flex items-center gap-1 whitespace-nowrap overflow-hidden {compact ? 'px-1.5 py-1' : 'px-3 py-2'}">
                    <Calendar size={compact ? 11 : 14} class="text-lf-link flex-shrink-0" />
                    <span class="text-[9px] font-medium text-lf-muted uppercase tracking-wide flex-shrink-0">{$_('datePicker.from')}</span>
                    <input
                        bind:this={startInputEl}
                        type="text"
                        inputmode="numeric"
                        autocomplete="off"
                        spellcheck="false"
                        class="zoom-guard-exempt min-w-0 flex-1 border-none bg-transparent p-0 font-mono {compact ? 'text-[10px]' : 'text-xs'} outline-none {startInvalid ? 'text-lf-danger' : 'text-lf-primary'}"
                        value={fieldText('start')}
                        title={$_('datePicker.formatHint')}
                        data-testid="date-range-input-start"
                        data-invalid={startInvalid ? 'true' : 'false'}
                        oninput={(e) => {
                            typedStart = e.currentTarget.value;
                            startArmed = false;
                        }}
                        onfocus={() => handleFieldFocus('start')}
                        onblur={(e) => handleFieldBlur(e, 'start')}
                        onkeyup={resetDateArrowHold}
                        onkeydown={(e) => handleFieldKeydown(e, 'start')}
                        onclick={(e) => e.stopPropagation()}
                    />
                </label>
                {#if stacked}
                    <span class="block w-full h-px bg-lf-subtle flex-shrink-0"></span>
                {:else}
                    <span class="block w-px h-6 bg-lf-subtle flex-shrink-0"></span>
                {/if}
                <!-- A label, so the padding around the field is part of the field. -->
                <label class="{stacked ? 'w-full' : 'flex-1'} flex items-center gap-1 whitespace-nowrap overflow-hidden {compact ? 'px-1.5 py-1' : 'px-3 py-2'}">
                    <Calendar size={compact ? 11 : 14} class="text-lf-link flex-shrink-0" />
                    <span class="text-[9px] font-medium text-lf-muted uppercase tracking-wide flex-shrink-0">{$_('datePicker.to')}</span>
                    <input
                        bind:this={endInputEl}
                        type="text"
                        inputmode="numeric"
                        autocomplete="off"
                        spellcheck="false"
                        class="zoom-guard-exempt min-w-0 flex-1 border-none bg-transparent p-0 font-mono {compact ? 'text-[10px]' : 'text-xs'} outline-none {endInvalid ? 'text-lf-danger' : 'text-lf-primary'}"
                        value={fieldText('end')}
                        title={$_('datePicker.formatHint')}
                        data-testid="date-range-input-end"
                        data-invalid={endInvalid ? 'true' : 'false'}
                        oninput={(e) => {
                            typedEnd = e.currentTarget.value;
                            endArmed = false;
                        }}
                        onfocus={() => handleFieldFocus('end')}
                        onblur={(e) => handleFieldBlur(e, 'end')}
                        onkeyup={resetDateArrowHold}
                        onkeydown={(e) => handleFieldKeydown(e, 'end')}
                        onclick={(e) => e.stopPropagation()}
                    />
                </label>
            </div>

            {#if calendarOpen}
                <DateRangeCalendarPopover
                    pair={calendar}
                    {weekdayLabels}
                    {monthLabels}
                    highlights={calHighlights}
                    {allowFuture}
                    {singleColumn}
                    {popoverStyle}
                    bind:panelEl={calendarPanelEl}
                    {usePortal}
                    awaitingSecondDate={pendingDate !== null}
                    onDayClick={handleDayClick}
                    onDayHover={handleDayHover}
                />
            {/if}
        </div>
    {/if}
</div>
