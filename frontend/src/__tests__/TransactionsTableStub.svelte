<!--
  Stand-in for TransactionsTable in component tests of what sits around it: the table needs the whole column and filter
  machinery, and a test of its container asks only whether it is drawn, and with how many rows.
-->
<script lang="ts">
    interface Props {
        mainRows?: unknown[];
        // The real table takes more props; a stand-in ignores them.
        [key: string]: unknown;
    }

    let {mainRows = []}: Props = $props();
</script>

<div data-testid="stub-transactions-table" data-rows={mainRows.length}></div>
