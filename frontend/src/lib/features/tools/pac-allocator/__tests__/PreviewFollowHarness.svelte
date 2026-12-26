<!--
  A step with the preview following the draft, as in `PlannerShell` (its effect, the same lines): a test can then see what
  reaches the step by itself, after the step writes into the draft. The step is the Assets one, or `child` with `extra`
  as its other props.
-->
<script lang="ts">
    import {untrack, type Component} from 'svelte';
    import type {PlannerDraft} from '../planner/draft.svelte';
    import type {PlannerPreview} from '../planner/preview.svelte';
    import AssetsStep from '../planner/steps/AssetsStep.svelte';

    let {draft, accountGeneration, preview, child = AssetsStep, extra = {}}: {draft: PlannerDraft; accountGeneration: number; preview: PlannerPreview; child?: Component<any>; extra?: Record<string, unknown>} = $props();

    // Read once, while the wrapper is created: a test mounts one step.
    const Child = untrack(() => child);

    $effect(() => {
        void draft.previewFingerprint;
        untrack(() => preview.schedule(draft));
    });
</script>

<Child {draft} {accountGeneration} {preview} {...extra} />
