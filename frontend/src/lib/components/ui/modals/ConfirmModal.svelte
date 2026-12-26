<!--
  ConfirmModal - Generic confirmation modal for destructive actions

  Features:
  - Customizable title, message, buttons
  - Optional collapsible list of items (e.g., files to delete)
  - Danger variant for destructive actions
  - Dark mode support
  - Uses ModalBase for consistent modal behavior
  - The standard buttons (85 BTN-2a): the ✕ is `CloseButton` (named «Close» in the user's language, D12); the confirm
    button publishes its tone in `data-tone` (`danger`, `warning`, `primary`), so a test reads the tone, never a class.
  - 66 DLG-2: `lead`, a block drawn before the message (an empty `message` draws no paragraph); `confirmIcon`, an icon on
    the confirm button. With `extraAction` (three buttons) the footer (`confirm-modal-footer`) follows `buttonsFit`: on
    one row when the buttons fit, the third apart on the left (`data-layout="row"`); in a column when they do not, each
    as wide as the window, «Cancel» first and the most destructive last, in the DOM too (`data-layout="column"`). Two
    buttons: the footer of before, no layout.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {t} from '$lib/i18n';
    import {tick, type Component} from 'svelte';
    import {AlertTriangle, Check, XCircle} from 'lucide-svelte';
    import {fade} from 'svelte/transition';
    import {buttonsFit, columnOrder, type ButtonsLayout, type ButtonTone} from '$lib/actions/buttonsFit';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';

    interface Props {
        /** Whether modal is open */
        open: boolean;
        /** Modal title */
        title: string;
        /** Main message */
        message: string;
        /** Optional description rendered below message (e.g., warning text) */
        description?: string;
        /** Render the description in italics (e.g. an alternative-route hint) */
        descriptionItalic?: boolean;
        /** Optional list of items to show (collapsible) */
        items?: string[];
        /** Label for the list section */
        itemsLabel?: string;
        /** Confirm button text */
        confirmText?: string;
        /** Cancel button text */
        cancelText?: string;
        /** Danger mode (red confirm button) */
        danger?: boolean;
        /** Warning mode (amber confirm button — for non-destructive but attention-worthy actions) */
        warning?: boolean;
        /** Called on confirm */
        onConfirm: () => void;
        /** Called on cancel/close */
        onCancel: () => void;
        /** Z-index for stacking (default 60 = above first-level modals) */
        zIndex?: number;
        /** Operation results to display after action completes (replaces message+items when present) */
        results?: {
            label: string;
            success: boolean;
            detail?: string;
            action?: {href: string; label: string; testId?: string};
        }[];
        /**
         * Identifies *which* confirmation is on screen. ConfirmModal is generic, so
         * without this every confirm looks alike to a test and the only way to tell
         * them apart is the localized text — which the project forbids as a selector.
         */
        testId?: string;
        /** The test ids of the two buttons, for a confirmation whose own are already known by name. */
        confirmTestId?: string;
        cancelTestId?: string;
        /** Optional content under the message, always open: what the user must read before confirming (a list of changes). */
        details?: Snippet;
        /** An optional third button, the look of the buttons that delete (66 TL-15): «Delete…» beside «Cancel» and the confirm.
         *  `tone: 'primary'` when it is the way forward instead (66 FIX-1: «Apply and go» beside «Discard»). */
        extraAction?: {label: string; onclick: () => void; testId: string; tone?: 'danger' | 'primary'};
        /** `data-*` attributes on the header beside `testId`: which variant of a confirmation is on screen (66 TL-15). */
        headerData?: Record<`data-${string}`, string | undefined>;
        /** A block drawn before the message (66 DLG-2): what the confirmation is about, read first. */
        lead?: Snippet;
        /** An icon on the confirm button (66 DLG-2: `Unlink` on «Unlink»). */
        // eslint-disable-next-line @typescript-eslint/no-explicit-any -- lucide-svelte icons are legacy class components
        confirmIcon?: Component<any> | (new (...args: any[]) => any);
    }

    let {
        open,
        title,
        message,
        description = '',
        descriptionItalic = false,
        items = [],
        itemsLabel = '',
        confirmText = $t('common.confirm'),
        cancelText = $t('common.cancel'),
        danger = false,
        warning = false,
        onConfirm,
        onCancel,
        zIndex = 60,
        results = [],
        testId = '',
        confirmTestId = 'confirm-modal-confirm',
        cancelTestId = 'confirm-modal-cancel',
        details,
        extraAction,
        headerData = {},
        lead,
        confirmIcon,
    }: Props = $props();

    // Auto-show items if there's only 1 (no need for toggle)
    let showItems = $state(false);

    // Reactive: if items.length === 1, always show
    let shouldShowItems = $derived(items.length === 1 || showItems);
    let hasResults = $derived(results.length > 0);
    /** The confirm button's tone: its look and, for the tests, `data-tone`. */
    let tone = $derived<'danger' | 'warning' | 'primary'>(danger ? 'danger' : warning ? 'warning' : 'primary');

    // 66 DLG-2: the three-button footer, on one row or in a column (`buttonsFit`), the order in the DOM following it.
    type FooterButton = {id: 'extra' | 'cancel' | 'confirm'; tone: ButtonTone};
    let layout = $state<ButtonsLayout>('row');
    let footerEl = $state<HTMLElement | null>(null);
    let footerButtons = $derived.by<FooterButton[]>(() => {
        const row: FooterButton[] = [
            {id: 'extra', tone: extraAction?.tone === 'primary' ? 'primary' : 'danger'},
            {id: 'cancel', tone: 'cancel'},
            {id: 'confirm', tone},
        ];
        return layout === 'column' ? columnOrder(row) : row;
    });
    /** A button that had the focus keeps it when the footer changes its order. */
    function onLayout(next: ButtonsLayout) {
        const active = document.activeElement;
        layout = next;
        if (active instanceof HTMLElement && footerEl?.contains(active)) void tick().then(() => active.focus({preventScroll: true}));
    }
</script>

<!-- The confirm button, one markup for the footers that confirm. Top level on purpose: a snippet written inside <ModalBase> is one of its props. -->
{#snippet confirmButton()}
    <Button label={confirmText} icon={confirmIcon} variant={tone === 'danger' ? 'danger-solid' : tone === 'warning' ? 'warning' : 'primary'} onclick={onConfirm} data-testid={confirmTestId} data-tone={tone} />
{/snippet}

<ModalBase maxWidth="max-w-md" onRequestClose={onCancel} {open} {zIndex}>
    <!-- Header -->
    <div class="modal-header" data-testid={testId || undefined} {...headerData}>
        {#if danger}
            <AlertTriangle class="text-lf-danger" size={24} />
        {:else if warning}
            <AlertTriangle class="text-lf-warning" size={24} />
        {/if}
        <h2 class="modal-title">{title}</h2>
        <CloseButton onclick={onCancel} />
    </div>

    <!-- Body -->
    <div class="modal-body">
        {#if hasResults}
            <!-- Results mode: show ✅/❌ per-item results -->
            <ul class="results-list">
                {#each results as r}
                    <li class="result-item">
                        {#if r.success}
                            <Check size={14} class="text-lf-success shrink-0" />
                        {:else}
                            <XCircle size={14} class="text-lf-danger shrink-0" />
                        {/if}
                        <span class="result-label">{r.label}</span>
                        {#if r.detail}
                            <span class="result-detail" data-testid={r.action?.testId ? `${r.action.testId}-detail` : undefined}>— {r.detail}</span>
                        {/if}
                        {#if r.action}
                            <a class="result-action" data-testid={r.action.testId} href={r.action.href}>{r.action.label}</a>
                        {/if}
                    </li>
                {/each}
            </ul>
        {:else}
            {#if lead}
                {@render lead()}
            {/if}
            {#if message}
                <p class="message" class:message-after-lead={lead} data-testid="confirm-modal-message">{message}</p>
            {/if}
            {#if description}
                <p class="description" class:italic={descriptionItalic}>{description}</p>
            {/if}
            {#if details}
                {@render details()}
            {/if}

            {#if items.length > 0}
                <div class="items-section">
                    {#if items.length > 1}
                        <!-- The panel strip stays on a wrapper: a Button takes no colour in `class` (85 BTN). -->
                        <div class="bg-lf-panel">
                            <Button label={itemsLabel || `${items.length} ${$t('table.items', {values: {count: items.length}})}`} variant="ghost" spread class="w-full" expanded={shouldShowItems} onclick={() => (showItems = !showItems)} />
                        </div>
                    {/if}

                    {#if shouldShowItems}
                        <ul class="items-list" transition:fade={{duration: 100}}>
                            {#each items as item}
                                <li class="item">{item}</li>
                            {/each}
                        </ul>
                    {/if}
                </div>
            {/if}
        {/if}
    </div>

    <!-- Footer -->
    {#if hasResults}
        <div class="modal-footer" data-testid="confirm-modal-footer">
            <Button label={$t('common.close')} variant="primary" onclick={onCancel} data-testid="confirm-modal-close" />
        </div>
    {:else if extraAction}
        <div bind:this={footerEl} class="modal-footer" data-testid="confirm-modal-footer" data-layout={layout} use:buttonsFit={{onchange: onLayout, key: [extraAction.label, cancelText, confirmText].join('|')}}>
            {#each footerButtons as button (button.id)}
                {#if button.id === 'extra'}
                    <Button label={extraAction.label} variant={extraAction.tone === 'primary' ? 'primary' : 'danger-solid'} class={layout === 'row' ? 'me-auto' : ''} onclick={extraAction.onclick} data-testid={extraAction.testId} data-tone={extraAction.tone ?? 'danger'} />
                {:else if button.id === 'cancel'}
                    <Button label={cancelText} variant="secondary" onclick={onCancel} data-testid={cancelTestId} />
                {:else}
                    {@render confirmButton()}
                {/if}
            {/each}
        </div>
    {:else}
        <div class="modal-footer" data-testid="confirm-modal-footer">
            <Button label={cancelText} variant="secondary" onclick={onCancel} data-testid={cancelTestId} />
            {@render confirmButton()}
        </div>
    {/if}
</ModalBase>

<style>
    /* No backdrop styles needed — handled by ModalBase. The colours are the roles of lib/theme/tokens.css, the same
       in both themes by name: no `.dark` rule. */

    .modal-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 1rem 1.25rem;
        border-bottom: 1px solid var(--lf-border-subtle);
    }

    .modal-title {
        flex: 1;
        font-size: 1.125rem;
        font-weight: 600;
        color: var(--lf-text-primary);
        margin: 0;
    }

    .modal-body {
        padding: 1.25rem;
        overflow-y: auto;
    }

    .message {
        color: var(--lf-text-secondary);
        line-height: 1.6;
        margin: 0;
    }

    .message-after-lead {
        margin-top: 0.75rem;
    }

    .description {
        color: var(--lf-text-muted);
        font-size: 0.8125rem;
        line-height: 1.5;
        margin: 0.5rem 0 0;
    }

    .results-list {
        list-style: none;
        margin: 0;
        padding: 0;
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    .result-item {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 0.8125rem;
        color: var(--lf-text-primary);
    }

    .result-label {
        font-weight: 500;
    }

    .result-detail {
        color: var(--lf-text-muted);
        font-size: 0.75rem;
    }

    .result-action {
        margin-left: auto;
        color: var(--lf-link);
        font-size: 0.75rem;
        font-weight: 500;
        white-space: nowrap;
    }

    .items-section {
        margin-top: 1rem;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 8px;
        overflow: hidden;
    }

    /* On a panel the hover is `neutral` (open question 3), where the muted text falls under 4.5:1: secondary. */

    .items-list {
        list-style: none;
        margin: 0;
        padding: 0.5rem 0;
        max-height: 200px;
        overflow-y: auto;
        background: var(--lf-surface-field);
    }

    .item {
        padding: 0.375rem 0.875rem;
        font-size: 0.8125rem;
        color: var(--lf-text-secondary);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .modal-footer {
        display: flex;
        flex-wrap: wrap;
        justify-content: flex-end;
        gap: 0.75rem;
        padding: 1rem 1.25rem;
        border-top: 1px solid var(--lf-border-subtle);
    }

    /* 66 DLG-2: three buttons that do not fit on one row (`buttonsFit`) go in a column, each as wide as the window. On a
       row the third stands apart on the left (`me-auto` on it): a different way out from the two that close the window. */
    .modal-footer[data-layout='row'] {
        flex-wrap: nowrap;
    }

    .modal-footer[data-layout='column'] {
        flex-direction: column;
        flex-wrap: nowrap;
        align-items: stretch;
        /* The gap stays the row's: the measure reads it, and a different one could flip the layout back. */
    }
</style>
