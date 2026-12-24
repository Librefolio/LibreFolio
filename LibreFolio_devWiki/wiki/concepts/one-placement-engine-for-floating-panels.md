---
title: "One placement engine for menus, selects, calendars and tooltips"
category: concept
status: stable
date: 2026-12-24
tags: [frontend, components, popover, dropdown, calendar, phone, z-index, release-1.5]
related: [problems/select-list-under-the-sticky-table-header, problems/popover-pointerdown-swallows-click, problems/modal-layers-escape-and-backdrop, problems/tooltip-unplaced-body-holds-pointer, sources/release15-frontend-2026-12]
---

# Concept: one placement engine for floating panels

## Definition

Some fifteen components each computed where their panel goes. In 1.5 the geometry became one pure function,
`anchoredPlacement(anchor, panel, viewport, options)`: rectangles in, numbers out. The differences between components are
parameters: the side, how it may flip (`none`, `fit`, `room`), the distance from the edges on each axis, whether the main
axis is clamped, and `roomStep`, for a list that counts its room in whole rows.

`anchoredPanel.ts` is the DOM side: `placeAgainst` measures and asks the engine, `placeOnScreen` gives the style of a panel
that must always be whole on screen (the two calendars), and `followSize` and its siblings place it again when it grows or
the page scrolls.

Being pure, the geometry is tested with numbers: jsdom has no layout, so a component test cannot see a wrong place.

## Rules

- A new floating panel calls the engine; it does not work out its own place.
- On a phone, `window.innerWidth` can grow with a panel that hangs past the edge, so a panel measured against it still looks
  inside. Measure against the layout viewport, as `SelectPopover` does.
- **No full-screen backdrop to catch the click outside**: use `isOutsideClick`. A backdrop swallows the first click on
  whatever is under it.
- The CSS popover and anchor positioning, once widely available, come in here and nowhere else.

## The two calendar defects it brought out

- **Cut on a phone**: a calendar opened where there was no room and part of it stayed off screen. `placeOnScreen` moves it
  back to 8 px from the edge, over its anchor if it must, and lets it scroll when it is taller than the screen.
- **Choosing a month closed the calendar.** The month list is a `SimpleSelect`, whose list is moved to `<body>`
  ([[problems/select-list-under-the-sticky-table-header]]). To the calendar, a click there was a click outside. The calendar
  also sat on a higher layer and covered the list. Now it counts the list as its own and shares the layer of the other
  panels.

**The general form**: when a component is moved to `<body>`, each parent that tests «is this click mine?» by containment
must learn about it, and layers must be compared again as siblings.

## Where It Applies

`SimpleSelect`, `SearchSelect`, `SelectPopover`, `TreeSelect`, the asset picker, the date pickers, the table's filters and
column menu, context menus, `Tooltip`, the AI Export menu.

## Examples

`DateRangePicker.svelte` (`inCalendar`), `SelectPopover.svelte` (kept inside a phone screen).

## Source files

| Role | Path |
|------|------|
| The engine | `frontend/src/lib/utils/layout/anchoredPlacement.ts` |
| Its DOM side | `frontend/src/lib/utils/layout/anchoredPanel.ts` |
| Click outside | `frontend/src/lib/utils/core/clickOutside.ts` |
| Range calendar | `frontend/src/lib/components/ui/date/DateRangePicker.svelte` |
| Single calendar | `frontend/src/lib/components/ui/date/SingleDatePicker.svelte` |
| The month list's tests | `frontend/src/lib/components/ui/date/calendarMonthList.test.ts` |
| Shared popover of the selects | `frontend/src/lib/components/ui/select/SelectPopover.svelte` |
