<!--
  CellDateRangeStub — test-only stand-in for CellDateRange (Vitest + jsdom).

  The real cell embeds a DateRangePicker, which has its own component tests; driving two calendars from the
  ScheduledInvestmentEditor's spec would test the picker through a second component. What the editor owns is what it
  does with the range the cell reports, so the stub is one text field: a `change` carrying `start|end` calls
  `onchange(start, end)` as the cell does when the user picks a range.

  The dates the editor passes are published as data attributes, so a spec finds a period by its own start date.

  Lives under `src/__tests__/`, excluded from coverage like every other harness here.
-->
<script lang="ts">
    interface Props {
        start: string;
        end: string;
        isLateInterest?: boolean;
        onchange?: (start: string, end: string) => void;
    }

    let {start, end, isLateInterest = false, onchange}: Props = $props();

    function report(text: string): void {
        const [newStart, newEnd] = text.split('|');
        onchange?.(newStart, newEnd);
    }
</script>

<input type="text" aria-label="celldr-stub" data-testid={isLateInterest ? 'celldr-stub-late' : 'celldr-stub'} data-start={start} data-end={end} onchange={(event) => report(event.currentTarget.value)} />
