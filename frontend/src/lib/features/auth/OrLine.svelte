<script lang="ts">
    /** The line between two ways in: «or», with a rule on each side. */
    import {_} from '$lib/i18n';

    interface Props {
        testId?: string;
    }

    let {testId}: Props = $props();
</script>

<div class="flex items-center gap-3 text-xs text-lf-muted" data-testid={testId}>
    <span class="flex-1 border-t border-lf-subtle"></span>
    {$_('auth.oidc.or')}
    <span class="flex-1 border-t border-lf-subtle"></span>
</div>
