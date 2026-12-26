<script lang="ts">
    /**
     * A round through the provider that carries a secret (an invitation, an administrator's link) or belongs to a
     * session (Profile): it starts with a POST, so nothing of it sits in an address, and the browser leaves for the
     * page the server answers.
     */
    import {LogIn} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import type {Component} from 'svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {leaveFor} from './addressBar';

    interface Props {
        label: string;
        /** The only way on the page is its main action; beside a form it is the second one. */
        primary: boolean;
        start: () => Promise<{authorization_url: string}>;
        onrefused: (error: unknown) => void;
        testId: string;
        /** `lg` as the sign-in pages' buttons; `md` inside the app. */
        size?: 'md' | 'lg';
        // eslint-disable-next-line @typescript-eslint/no-explicit-any -- lucide-svelte icons are legacy class components
        icon?: Component<any> | (new (...args: any[]) => any);
        disabled?: boolean;
        /** The id of the form this button submits; the form's own submit then calls `begin()`, so Enter does too. */
        form?: string;
        /** Size and position only. */
        class?: string;
        busy?: boolean;
    }

    let {label, primary, start, onrefused, testId, size = 'lg', icon = LogIn, disabled = false, form, class: className = '', busy = $bindable(false)}: Props = $props();

    export async function begin(): Promise<void> {
        if (busy || disabled) return;
        busy = true;
        try {
            // Busy until the page is gone: a second tap would start a second round
            leaveFor((await start()).authorization_url);
        } catch (error) {
            busy = false;
            onrefused(error);
        }
    }
</script>

<!-- «Back» from the provider may bring this page out of the browser's memory, as it was left: busy -->
<svelte:window
    onpageshow={(event) => {
        if (event.persisted) busy = false;
    }}
/>

<Button {label} {icon} variant={primary ? 'primary' : 'secondary'} {size} wrap {disabled} {busy} busyLabel={$_('common.loading')} type={form ? 'submit' : 'button'} {form} onclick={form ? undefined : begin} class={className} data-testid={testId} />
