# 📅 Date Picker Components

Date selection components built on a shared `CalendarMonth` grid.

```mermaid
graph LR
    CAL["CalendarMonth<br/><small>Monthly grid · Keyboard nav<br/>Locale-aware · Highlights</small>"]
    CAL --> SDP["SingleDatePicker<br/><small>Single date dropdown</small>"]
    CAL --> DRP["DateRangePicker<br/><small>Start/end range with presets</small>"]

    SDP -.->|used by| DE["DataEditor"]
    SDP -.->|used by| BF["BrokerForm"]
    SDP -.->|used by| TFM["TransactionFormModal"]
    SDP -.->|used by| ECM["EventCreateMiniModal"]
    SDP -.->|used by| SIE["ScheduledInvestmentEditor"]
    SDP -.->|used by| BDM["BoundaryDateModal"]
    DRP -.->|used by| PG["Page toolbars<br/><small>Dashboard · Broker detail<br/>FX list · FX detail<br/>Assets list · Asset detail</small>"]
    DRP -.->|used by| MP["MeasurePanel"]
    DRP -.->|used by| DTF["DataTableColumnFilter"]
    DRP -.->|used by| CDR["CellDateRange"]
    DRP -.->|used by| L4R["L4Replay · L4Simulation"]

    class CAL,SDP,DRP lf-main
```

---

## 📅 CalendarMonth {: #calendarmonth }

A **monthly calendar grid** component — the visual building block for date pickers.

- Displays a single month with day cells
- Highlights today, selected date, and date range
- Keyboard navigation within the grid
- Locale-aware (week starts on Monday for most locales)
- The pending day (`highlights.pending`, the day of a first click in `DateRangePicker`) cannot be
  chosen again: it is a `disabled` button with the not-allowed cursor, as a future day is. Its
  colour and its `data-state` stay those of the pending day.
- The click handler refuses the pending day too, as it refuses `disabledDates`: a dispatched click
  (what Testing Library's `fireEvent.click` sends in jsdom) still reaches a disabled button's
  handlers. `SingleDatePicker` never sets `pending`, so its grid is unaffected.

**Used by**: `SingleDatePicker`, `DateRangePicker`.

---

## 📆 SingleDatePicker {: #singledatepicker }

A **single-date picker** dropdown with calendar.

- Opens a `CalendarMonth` in a dropdown
- Manual text input with date parsing
- Month/year navigation with arrows
- Formats date according to locale

**Used by**:

- [DataEditor](data-editor.md) — the date of an added row; the dates already in the series are
  disabled
- [BrokerForm](../features/brokers/forms.md#brokerform) — **Account Opened**, never in the future
- [TransactionFormModal](../features/transaction-form.md) — the transaction date and, for a pair,
  the **To** side's own date
- EventCreateMiniModal — the date of an asset event created inline from the
  [transaction form](../features/transaction-form.md)
- [ScheduledInvestmentEditor](../../../backend/assets/provider_scheduled_investment.md) — the date
  of each event row of the schedule (its `ScheduleEventsTable`)
- BoundaryDateModal — the boundary date(s) that ScheduledInvestmentEditor asks for when it deletes
  or splits a period

---

## 📅 DateRangePicker {: #daterangepicker }

A **date range picker** with start and end dates.

- Two `CalendarMonth` grids side by side (current + next month)
- Visual highlight of selected range
- Quick presets: **1W**, **1M**, **3M**, **6M**, **1Y**, **2Y**, **YTD** and **MAX**, plus a custom window (an amount
  and a granularity). A caller leaves some out with `excludePresets`, or all of them with `showPresets={false}`.
- **3Y**, **5Y**, **10Y** (`durationFillPresets`) and **MTD**, **QTD**, **WTD** (`periodFillPresets`) fill the toolbar
  only when a JS measurement finds room to spare, never at the cost of an extra line
- Start and end date text inputs
- `bind:customWindow` holds the length of the custom badge, `bind:drafting` says a hand edit is under way: a page whose
  badge [follows the day](../../state/app-state.md) binds both, with `bind:activePreset`

**Used by**:

- **Page toolbars** — the period of the Dashboard, broker detail, FX list, FX detail, Assets list
  and asset detail pages ([Pages](../../pages/index.md))
- [MeasurePanel](../charts/measure-mode.md#measure-mode) — the two dates of a measure, without presets, while
  its row is expanded
- [DataTableColumnFilter](data-table/columns.md#date-filter) — the filter of a `date` column, where either
  end may stay blank
- CellDateRange — the **Period** cell of each row in ScheduledInvestmentEditor's period table
  ([Scheduled Investment Provider](../../../backend/assets/provider_scheduled_investment.md))
- [L4Replay](../features/risk-lab/lab-sections.md#replay) — the replay period, with quick ranges but no `MAX`
- L4Simulation — the history period the simulation draws from, with quick ranges but no `MAX`

### 🚫 No range of a single day {: #no-single-day-range }

A range always spans two different days: every way into the picker refuses an end on the other
end's day. The comparison is between real dates only: a blank end, or a `min`/`max` sentinel, never
matches a date.

- **Calendar.** The first click leaves its day pending (`pendingDate`, handed to both grids as
  `highlights.pending`, which [disables it](#calendarmonth)). `handleDayClick` ignores a second
  click on that day: nothing is published, the calendar stays open and the day stays pending.
- **Calendar, next click.** The next *different* day clicked closes the range, sorted.
  `handleDayHover` previews the range from the pending day to the day under the pointer, and
  nothing while the pointer is on the pending day itself.
- **Typed date.** `isAcceptableDate(which, iso)` is the calendar's ceiling (`isSelectableDate`: no
  future day unless `allowFuture`) plus "not the other end's day". A date equal to the other end is
  refused like a typed future date: it stays in its field, turns red once armed (blur or Enter,
  `data-invalid="true"`), and nothing is published.
- **Typed date, then the other end.** The refused date is applied as soon as the other end moves to
  another day: `applyRangeDate` takes the waiting date (`waitingTypedDate`) together with the new
  one, as a pair, and the usual swap orders the two dates the user wrote. Typing «From» as the old
  «To», then a new «To», applies both at once.
- **↑/↓ on a field.** A step that would land on the other end's day goes one day further in the
  same direction, and the swap still applies. When that further day is a future day the picker
  refuses, the step does nothing.

**Open ends.** A date typed while the other end is blank, or holds the `min`/`max` sentinel of
**MAX** («All»), leaves that end as it is.

| Range before | Date typed | Published | Meaning |
|---|---|---|---|
| `('', '')` | «From» X | `(X, '')` | from X on |
| `('', '')` | «To» X | `('', X)` | up to X |
| `('min', 'max')` | «From» X | `(X, 'max')` | from X to today |
| `('min', 'max')` | «To» X | `('min', X)` | from the first data up to X |

A blank end is the open range of a [date column filter](data-table/columns.md#date-filter). The pages
resolve the sentinels through `resolveDateSentinel` (`lib/stores/dateRangeStore.svelte.ts`), then
the first date of their data for `min`.

The cases are pinned in `DateRangePicker.test.ts` and `CalendarMonth.test.ts` (the describes
tagged `Y-N65`, «no range of a single day»).

??? info "Ranges of one day already saved"

    A stored range of one day still loads and works as it is: the page period in
    `sessionStorage` (`librefolio_dateRange`) or in the URL (`?start=&end=`), a table filter in the
    URL, a scheduled-investment period. The picker only refuses to make a new one.
