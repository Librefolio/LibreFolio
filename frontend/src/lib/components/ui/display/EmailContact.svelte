<!--
  EmailContact — one e-mail address as a `mailto:` link plus a button that copies it.

  Shared by the "ask your administrator" dialog and the broker sharing panel, so a person who cannot change a list
  can still see whom to write to. An empty, null or undefined address draws nothing at all.

  The address is cut with an ellipsis only on screen (`truncate`): the link, the visible text and the clipboard
  always hold the whole address. `testIdPrefix` gives the two test ids `{prefix}-mailto` and `{prefix}-copy`.
-->
<script lang="ts">
    import {onDestroy} from 'svelte';
    import {_} from '$lib/i18n';
    import {Check, Copy, Mail} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {writeTextToClipboard} from '$lib/utils/clipboard';

    interface Props {
        email: string | null | undefined;
        testIdPrefix: string;
    }

    let {email, testIdPrefix}: Props = $props();

    /** How long the copy button shows its success state. */
    const COPIED_MS = 1500;

    let copied = $state(false);
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function copyEmail() {
        if (!email) return;
        try {
            await writeTextToClipboard(email);
            toasts.success($_('common.emailCopied'));
            copied = true;
            clearTimeout(timer);
            timer = setTimeout(() => (copied = false), COPIED_MS);
        } catch {
            toasts.error($_('common.error'));
        }
    }

    onDestroy(() => clearTimeout(timer));
</script>

{#if email}
    <div class="flex min-w-0 items-center gap-1.5">
        <a href="mailto:{email}" class="inline-flex min-w-0 items-center gap-1 text-xs text-lf-link hover:underline" data-testid="{testIdPrefix}-mailto">
            <Mail size={12} class="shrink-0" />
            <span class="truncate">{email}</span>
        </a>
        <Button label={$_('common.copyEmail')} icon={copied ? Check : Copy} display="icon" variant="ghost" size="xs" dense tone={copied ? 'success' : undefined} onclick={copyEmail} data-testid="{testIdPrefix}-copy" />
    </div>
{/if}
