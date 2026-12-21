<!--
  UserLimitPageStub — test-only stand-in for UserLimitPage (Vitest + jsdom).

  `layout.gate.test.ts` asks which page the `(app)` layout loaded; a testid of its own keeps the account-limit page apart
  from the instance block page. What the real page says is `UserLimitPage.test.ts`.

  Lives under `src/__tests__/`, excluded from coverage like every other harness here.
-->
<script lang="ts">
    let {onlogout}: {onlogout: () => void} = $props();
</script>

<button type="button" aria-label="user-limit-page-stub" data-testid="user-limit-page-stub" onclick={onlogout}></button>
