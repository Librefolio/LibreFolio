<!-- A failure inside a preview body, above the fallback it announces. -->
<script lang="ts">
    import {AlertCircle} from 'lucide-svelte';

    let {message}: {message: string} = $props();
</script>

<div class="preview-inline-error">
    <AlertCircle size={18} />
    <span>{message}</span>
</div>

<style>
    .preview-inline-error {
        display: flex;
        align-items: center;
        justify-content: flex-start;
        gap: 0.75rem;
        padding-block: 1.25rem;
        padding-inline: 0;
        color: var(--lf-warning);
    }
</style>
